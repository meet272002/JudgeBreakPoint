"""Single-writer dependency scheduler over existing durable provider accounting."""
from collections import Counter
from pathlib import Path
import time
from .common import ContractError,atomic_jsonl,strict_loads,utc_now
from .identity import fingerprint
from .attempt_budget import AttemptBudgetExceeded

STATES={'PENDING','READY','RUNNING','SUCCEEDED','RETRYABLE','EXHAUSTED','BLOCKED_DEPENDENCY','UNKNOWN_OUTCOME'}


class Scheduler:
    def __init__(self,path,jobs,governor,prepare,execute,ledger=lambda:(),total_limit=6,seeds=None):
        self.path=Path(path);self.governor=governor;self.prepare=prepare;self.execute=execute;self.ledger=ledger;self.limit=total_limit
        self.jobs={j['job_id']:dict(j) for j in jobs}
        if len(self.jobs)!=len(jobs):raise ContractError('duplicate planned job')
        hashes={};visiting=set()
        def digest(key):
            if key not in self.jobs or key in visiting:raise ContractError('unknown dependency or cycle')
            if key in hashes:return hashes[key]
            visiting.add(key);job=self.jobs[key]
            hashes[key]=fingerprint(dict(job={k:v for k,v in job.items() if k not in ('max_attempts','priority')},dependencies={d:digest(d) for d in job.get('dependencies',[])}));visiting.remove(key);return hashes[key]
        for key in self.jobs:digest(key)
        previous=strict_loads(self.path.read_text()) if self.path.exists() else {}
        if previous and (previous.get('schema')!='jbp-job-checkpoint-v1' or any(r.get('state') not in STATES for r in previous.get('jobs',[])) or len({r.get('job_id') for r in previous.get('jobs',[])})!=len(previous.get('jobs',[]))):
            raise ContractError('invalid checkpoint schema, state or duplicate job')
        self.rows={};self.results={};self.wait_seconds=previous.get('quota_wait_seconds',0.)
        old={r['job_id']:r for r in previous.get('jobs',[])}
        for key,job in self.jobs.items():
            row=old.get(key,{})
            if row.get('spec_sha256')!=hashes[key]:row={}
            row=dict(row,job_id=key,spec_sha256=hashes[key],state=row.get('state','PENDING'))
            result_path=self.path.parent/'job_results'/(hashes[key]+'.json')
            if result_path.exists():
                result=strict_loads(result_path.read_text())
                if result['spec_sha256']!=hashes[key] or result['job_id']!=key or fingerprint(result['value'])!=result['value_sha256']:raise ContractError('changed job result checkpoint')
                self.results[key]=result['value'];row['state']='SUCCEEDED'
            elif key in (seeds or {}):
                self.results[key]=seeds[key];self._publish_result(row,seeds[key]);row['state']='SUCCEEDED'
            elif row['state']=='SUCCEEDED':raise ContractError('successful checkpoint result missing; preserve for reconciliation')
            elif row['state']=='RUNNING':
                attempts=[r for r in ledger() if r['logical_request_fingerprint']==row.get('logical_key')]
                row['state']='UNKNOWN_OUTCOME' if len(attempts)>row.get('attempts_before',0) else 'RETRYABLE' if attempts else 'PENDING'
            self.rows[key]=row
        self.save()

    def _publish_result(self,row,value):
        atomic_jsonl(self.path.parent/'job_results'/(row['spec_sha256']+'.json'),[dict(job_id=row['job_id'],spec_sha256=row['spec_sha256'],value=value,value_sha256=fingerprint(value))])

    def save(self):
        atomic_jsonl(self.path,[dict(schema='jbp-job-checkpoint-v1',updated_at_utc=utc_now(),quota_wait_seconds=self.wait_seconds,jobs=list(self.rows.values()),counts=dict(Counter(r['state'] for r in self.rows.values())))])

    def run(self):
        while True:
            ready=[];delays=[]
            for key,job in self.jobs.items():
                row=self.rows[key]
                if row['state'] in ('SUCCEEDED','EXHAUSTED','UNKNOWN_OUTCOME'):continue
                dependencies=job.get('dependencies',[])
                if any(self.rows[d]['state']!='SUCCEEDED' for d in dependencies):
                    row['state']='BLOCKED_DEPENDENCY';continue
                prepared=self.prepare(job,self.results);logical=prepared['logical_key'];row['logical_key']=logical
                attempts=[r for r in self.ledger() if r['logical_request_fingerprint']==logical]
                if job.get('model') and (len(attempts)>=job.get('max_attempts',2) or len(self.ledger())>=self.limit):
                    row.update(state='EXHAUSTED',reason='ATTEMPT_LIMIT');continue
                try:delay=self.governor.ready_in(prepared['params']) if job.get('model') else 0
                except AttemptBudgetExceeded:row.update(state='EXHAUSTED',reason='DAILY_QUOTA');continue
                row['state']='READY' if delay<=.001 else ('RETRYABLE' if attempts else 'PENDING')
                if delay<=.001:ready.append((key,prepared))
                else:delays.append(delay)
            self.save()
            if not ready:
                if not delays:break
                before=self.governor.clock();self.governor.sleep(min(30,min(delays)));self.wait_seconds+=max(0,self.governor.clock()-before);continue
            key,prepared=ready[0];row=self.rows[key];job=self.jobs[key]
            row.update(state='RUNNING',started_at_utc=utc_now(),attempts_before=sum(r['logical_request_fingerprint']==prepared['logical_key'] for r in self.ledger()));self.save()
            before=len(self.ledger())
            try:
                value=self.execute(job,self.results,prepared)
                self._publish_result(row,value);self.results[key]=value;row.update(state='SUCCEEDED',ended_at_utc=utc_now())
            except BaseException as exc:
                attempts=[r for r in self.ledger() if r['logical_request_fingerprint']==prepared['logical_key']]
                if not isinstance(exc,Exception):
                    row['state']='UNKNOWN_OUTCOME' if len(self.ledger())>before else 'READY';self.save();raise
                unknown=any(r['status'] in ('STARTED_OUTCOME_UNKNOWN','INTERRUPTED_OUTCOME_UNKNOWN','REQUEST_OUTCOME_UNKNOWN') for r in attempts)
                row.update(state='UNKNOWN_OUTCOME' if unknown else 'RETRYABLE' if len(self.ledger())>before and len(attempts)<job.get('max_attempts',2) else 'EXHAUSTED',error_type=type(exc).__name__)
            self.save()
        return dict(Counter(r['state'] for r in self.rows.values()))


def status(path):
    value=strict_loads(Path(path).read_text());counts=Counter(r['state'] for r in value['jobs'])
    return dict(planned=len(value['jobs']),completed=counts['SUCCEEDED'],pending=sum(counts[k] for k in ('PENDING','READY','RUNNING','RETRYABLE')),failed=counts['EXHAUSTED'],blocked=counts['BLOCKED_DEPENDENCY'],unknown=counts['UNKNOWN_OUTCOME'],states=dict(counts),quota_wait_seconds=value['quota_wait_seconds'])
