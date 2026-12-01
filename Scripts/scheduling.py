"""Single-writer dependency scheduler over existing durable provider accounting."""
from collections import Counter
import heapq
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
        from .checkpoints import read_checkpoint,manifest,Checkpoint
        previous=read_checkpoint(self.path) if self.path.exists() else {}
        self.legacy=self.path.exists() and manifest(self.path).get('schema')=='jbp-job-checkpoint-v1'
        self.dirty=set();self.store=None;self._ledger_id=None;self._ledger_seen=0;self.attempt_counts=Counter();self.attempt_rows={}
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
        if not self.legacy:self.store=Checkpoint(self.path,self.rows,self.wait_seconds)
        else:self.save()

    def _publish_result(self,row,value):
        atomic_jsonl(self.path.parent/'job_results'/(row['spec_sha256']+'.json'),[dict(job_id=row['job_id'],spec_sha256=row['spec_sha256'],value=value,value_sha256=fingerprint(value))])

    def change(self,key,**values):
        row=self.rows[key]
        if any(row.get(k)!=v for k,v in values.items()):row.update(values);self.dirty.add(key)

    def sync_attempts(self):
        rows=self.ledger()
        if id(rows)!=self._ledger_id or len(rows)<self._ledger_seen:
            self._ledger_id=id(rows);self._ledger_seen=0;self.attempt_counts.clear();self.attempt_rows.clear()
        for row in rows[self._ledger_seen:]:
            key=row['logical_request_fingerprint'];self.attempt_counts[key]+=1;self.attempt_rows.setdefault(key,[]).append(row)
        self._ledger_seen=len(rows)
        return rows

    def save(self):
        if self.store is not None:self.store.save(self.rows,self.dirty,self.wait_seconds);self.dirty.clear()
        else:atomic_jsonl(self.path,[dict(schema='jbp-job-checkpoint-v1',updated_at_utc=utc_now(),quota_wait_seconds=self.wait_seconds,jobs=list(self.rows.values()),counts=dict(Counter(r['state'] for r in self.rows.values())))])

    def close(self):
        if self.store is not None:self.store.close()

    def run(self):
        from .quota import QuotaGovernor,estimate_tokens
        from .execution_control import check
        position={key:i for i,key in enumerate(self.jobs)};children={key:[] for key in self.jobs};groups={};prepared={}
        for key,job in self.jobs.items():
            for parent in job.get('dependencies',[]):children[parent].append(key)
        def activate(key):
            row=self.rows[key];job=self.jobs[key]
            if row['state'] in ('SUCCEEDED','EXHAUSTED','UNKNOWN_OUTCOME') or key in prepared:return
            if any(self.rows[d]['state']!='SUCCEEDED' for d in job.get('dependencies',[])):
                self.change(key,state='BLOCKED_DEPENDENCY');return
            p=self.prepare(job,self.results);prepared[key]=p;self.change(key,logical_key=p['logical_key'],state='PENDING')
            # QuotaGovernor readiness depends only on model and reserved amount.
            # Other governor types receive one group per job, never this shortcut.
            group=('local',) if not job.get('model') else (p['params'].get('model'),estimate_tokens(p['params'])+p['params'].get('max_completion_tokens',0)) if type(self.governor) is QuotaGovernor else ('job',key)
            heapq.heappush(groups.setdefault(group,[]),(position[key],key))
        for key in self.jobs:activate(key)
        while True:
            check();self.sync_attempts();ready=[];delays=[]
            for queue in groups.values():
                while queue:
                    index,key=queue[0];row=self.rows[key];job=self.jobs[key];p=prepared[key];attempts=self.attempt_counts[p['logical_key']]
                    if row['state'] in ('SUCCEEDED','EXHAUSTED','UNKNOWN_OUTCOME'):heapq.heappop(queue);continue
                    if job.get('model') and (attempts>=job.get('max_attempts',2) or self._ledger_seen>=self.limit):
                        self.change(key,state='EXHAUSTED',reason='ATTEMPT_LIMIT');heapq.heappop(queue);continue
                    try:delay=self.governor.ready_in(p['params']) if job.get('model') else 0
                    except AttemptBudgetExceeded:
                        self.change(key,state='EXHAUSTED',reason='DAILY_QUOTA');heapq.heappop(queue);continue
                    self.change(key,state='READY' if delay<=.001 else 'RETRYABLE' if attempts else 'PENDING')
                    if delay<=.001:ready.append((index,key,p))
                    else:delays.append(delay)
                    break
            if not ready:
                self.save()
                if not delays:break
                before=self.governor.clock();self.governor.sleep(min(30,min(delays)));self.wait_seconds+=max(0,self.governor.clock()-before);continue
            _,key,p=min(ready,key=lambda r:r[0]);row=self.rows[key];job=self.jobs[key];logical=p['logical_key']
            self.change(key,state='RUNNING',started_at_utc=utc_now(),attempts_before=self.attempt_counts[logical]);self.save();before=self._ledger_seen
            try:
                value=self.execute(job,self.results,p)
                self._publish_result(row,value);self.results[key]=value;self.change(key,state='SUCCEEDED',ended_at_utc=utc_now())
            except BaseException as exc:
                self.sync_attempts();attempts=self.attempt_rows.get(logical,[])
                if not isinstance(exc,Exception):
                    self.change(key,state='UNKNOWN_OUTCOME' if self._ledger_seen>before else 'READY');self.save();raise
                unknown=any(r['status'] in ('STARTED_OUTCOME_UNKNOWN','INTERRUPTED_OUTCOME_UNKNOWN','REQUEST_OUTCOME_UNKNOWN') for r in attempts)
                self.change(key,state='UNKNOWN_OUTCOME' if unknown else 'RETRYABLE' if self._ledger_seen>before and len(attempts)<job.get('max_attempts',2) else 'EXHAUSTED',error_type=type(exc).__name__)
            self.save()
            if row['state']=='SUCCEEDED':
                for child in children[key]:activate(child)
        return dict(Counter(r['state'] for r in self.rows.values()))


def status(path):
    from .checkpoints import read_checkpoint
    value=read_checkpoint(path);counts=Counter(r['state'] for r in value['jobs'])
    return dict(planned=len(value['jobs']),completed=counts['SUCCEEDED'],pending=sum(counts[k] for k in ('PENDING','READY','RUNNING','RETRYABLE')),failed=counts['EXHAUSTED'],blocked=counts['BLOCKED_DEPENDENCY'],unknown=counts['UNKNOWN_OUTCOME'],states=dict(counts),quota_wait_seconds=value['quota_wait_seconds'])
