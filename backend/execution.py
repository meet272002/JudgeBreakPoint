"""Request-owned foreground execution; never detached and never live by default."""
from contextlib import contextmanager
import os
from pathlib import Path
from threading import Event, Lock
from types import SimpleNamespace
import time
from Scripts.common import ROOT, atomic_jsonl, utc_now
from Scripts.identity import fingerprint
from Scripts.execution_control import scope, check, ExecutionStopped
from .repository import ApiError
from .services import provenance


class SingleWriter:
    def __init__(self,path):self.path=path;self.thread=Lock()

    @contextmanager
    def acquire(self):
        if not self.thread.acquire(blocking=False):raise ApiError(409,'EXECUTION_BUSY','Another foreground execution is active')
        file=None
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            file=self.path.open('a+b')
            # On Windows even reading an already-locked byte is denied. Inspect
            # file size without touching the region, then attempt the OS lock.
            if os.fstat(file.fileno()).st_size==0:file.write(b'0');file.flush()
            file.seek(0)
            try:
                if os.name=='nt':
                    import msvcrt
                    msvcrt.locking(file.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    import fcntl
                    fcntl.flock(file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError:raise ApiError(409,'EXECUTION_BUSY','Another foreground execution is active') from None
            yield
        finally:
            if file:file.close()  # OS releases a byte lock even after process interruption.
            self.thread.release()


class Execution:
    def __init__(self,repo,experiments):
        self.repo,self.experiments=repo,experiments
        self.writer=SingleWriter(repo.state/'execution.lock');self.active=None

    def log(self,identifier,event,**fields):
        kind=self.repo.definition(identifier)['configuration']['spec']['execution_kind']
        row=dict(timestamp_utc=utc_now(),experiment_id=identifier,event=event,execution_kind=kind,
                 **{k:v for k,v in fields.items() if k in {'status','attempts','reason'}})
        path=self.repo.directory(identifier)/'events.jsonl'
        with self.repo.lock:
            rows=self.repo.files.read(path,True,fresh=True)
            atomic_jsonl(path,rows+[row])
        import json
        # The Windows launcher can outlive its parent console/pipe. Durable
        # sanitized events are authoritative; a closed console must not strand
        # foreground state or change an already committed execution outcome.
        try:print(json.dumps(row),flush=True)
        except (OSError,ValueError):pass

    def status(self,identifier):
        if self.repo.historical(identifier):return dict(self.experiments.catalog.experiment(identifier),foreground_active=False)
        definition=self.repo.definition(identifier);directory=self.repo.directory(identifier)
        state=self.repo.files.read(directory/'state.json',fresh=True) or dict(status='PLANNED')
        # Files publish first. Reconciliation atomically refreshes the rebuildable
        # projection; a failed DB update never discards durable successes/attempts.
        output=directory if definition['configuration']['spec']['execution_kind']=='MOCK' else ROOT/'experiment_runs'/identifier
        checkpoint=self.repo.files.read(output/'checkpoint.json',fresh=True)
        if self.active==identifier:
            # Do not chase a multi-file snapshot while this worker publishes it.
            # Active progress uses bounded authoritative checkpoints/attempts;
            # final/idle reads reconcile first and use the persistent SQL index.
            from collections import Counter
            counts=dict(Counter(r['state'] for r in checkpoint['jobs'])) if checkpoint else {}
            ledger=self.repo.files.read(output/('mock_provider_attempts.jsonl' if definition['configuration']['spec']['execution_kind']=='MOCK' else 'provider_attempts.jsonl'),True,fresh=True)
            attempts=len(ledger)
            unknown=sum(r['status'] in {'STARTED_OUTCOME_UNKNOWN','INTERRUPTED_OUTCOME_UNKNOWN','REQUEST_OUTCOME_UNKNOWN'} for r in ledger)
        else:
            self.repo.projection.ensure(identifier)
            counts,attempts,unknown=self.repo.db.job_status(identifier)
        jobs=None if checkpoint is None else dict(planned=sum(counts.values()),completed=counts.get('SUCCEEDED',0),
            pending=sum(counts.get(k,0) for k in ('PENDING','READY','RUNNING','RETRYABLE')),
            failed=counts.get('EXHAUSTED',0),blocked=counts.get('BLOCKED_DEPENDENCY',0),unknown=counts.get('UNKNOWN_OUTCOME',0),
            states=counts,quota_wait_seconds=checkpoint['quota_wait_seconds'])
        return dict(experiment_id=identifier,config_fingerprint=definition['config_fingerprint'],
            lifecycle=state['status'],foreground_active=self.active==identifier,jobs=jobs,
            attempts=attempts,unknown_outcomes=unknown,
            quota_wait_scope='SIMULATED_FOR_MOCK' if definition['configuration']['spec']['execution_kind']=='MOCK' else 'ACTUAL_PROVIDER_GOVERNOR',
            recovery_required=state['status']=='RUNNING' and self.active!=identifier,
            provenance=provenance(definition['configuration']['spec']['execution_kind']))

    def authorize(self,identifier,request,resume):
        if self.repo.historical(identifier):raise ApiError(409,'READ_ONLY','Historical accepted experiments are read-only')
        d=self.repo.definition(identifier)
        if d['config_fingerprint']!=request.config_fingerprint:raise ApiError(409,'CONFIG_CHANGED','Execution fingerprint differs from the immutable plan')
        from .schemas import ExperimentSpec
        current=self.experiments.configuration(ExperimentSpec(**d['configuration']['spec']))
        if fingerprint(current)!=d['config_fingerprint']:raise ApiError(409,'INPUT_CHANGED','Inputs or runtime configuration changed; create a new experiment')
        state=self.repo.files.read(self.repo.directory(identifier)/'state.json',fresh=True)
        if state['status']=='UNKNOWN_OUTCOME':raise ApiError(409,'RECONCILIATION_REQUIRED','Unknown provider outcomes require explicit external reconciliation')
        if state['status']=='COMPLETED':return d,True
        if not resume and state['status']!='PLANNED':raise ApiError(409,'USE_RESUME','Use explicit resume for an interrupted or partial run')
        if resume and state['status']=='PLANNED':raise ApiError(409,'USE_RUN','Experiment has not started')
        if d['configuration']['spec']['execution_kind']=='LIVE':
            if not self.repo.settings.live_enabled:raise ApiError(403,'LIVE_DISABLED','Live execution is disabled by server configuration')
            self.live_profile(identifier,d)
        return d,False

    def live_profile(self,identifier,definition):
        p=definition['configuration']['spec'];path=self.repo.settings.live_profiles.get(p['authorization_profile'])
        if path is None:raise ApiError(409,'AUTHORIZATION_REQUIRED','A server-registered approved live profile is required')
        config=self.repo.files.read(path,fresh=True)
        if not config:raise ApiError(409,'AUTHORIZATION_REQUIRED','Approved live profile is unavailable')
        expected=ROOT/'experiment_runs'/identifier
        actual=(ROOT/config['output_dir']).resolve()
        if actual!=expected or identifier in {'task04a','task04b','task05'}:
            raise ApiError(409,'OUTPUT_PROTECTED','Live output must be a new API-owned experiment directory')
        for field in ['case_ids','candidate_aliases','judge_profiles','experiment_mode']:
            if config.get(field)!=p[field]:raise ApiError(409,'AUTHORIZATION_MISMATCH','Live profile does not match the API plan')
        import hashlib
        for field,source in [('cases','benchmarks/authored_v1/cases.jsonl'),('dataset_manifest','benchmarks/authored_v1/dataset_manifest.json')]:
            target=(ROOT/config.get(field,'')).resolve()
            if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest()!=definition['configuration']['input_sha256'][source]:
                raise ApiError(409,'AUTHORIZATION_MISMATCH','Live dataset differs from the immutable API plan')
        if config.get('provider_attempt_budget')!=p['attempt_budget'] or config.get('max_attempts')!=p['max_attempts']:
            raise ApiError(409,'AUTHORIZATION_MISMATCH','Live budget differs from the immutable plan')
        if config.get('protocol')!='TASK04B_EXPANDED_V1':
            raise ApiError(409,'QUOTA_ADAPTER_REQUIRED','Live API profiles must use the existing quota-governed expanded runner')
        return path,config

    def run(self,identifier,definition,control,resume):
        directory=self.repo.directory(identifier);self.active=identifier
        self.repo.write(directory/'state.json',dict(status='RUNNING',updated_at_utc=utc_now()))
        self.log(identifier,'EXECUTION_STARTED',status='RUNNING')
        lifecycle='FAILED';reason=None
        try:
            with scope(control):
                check()
                if definition['configuration']['spec']['execution_kind']=='MOCK':
                    lifecycle=self.mock(identifier,definition)
                else:
                    path,config=self.live_profile(identifier,definition)
                    ledger=self.repo.files.read(ROOT/config['output_dir']/'provider_attempts.jsonl',True,fresh=True)
                    if any(r['status'] in {'STARTED_OUTCOME_UNKNOWN','INTERRUPTED_OUTCOME_UNKNOWN','REQUEST_OUTCOME_UNKNOWN'} for r in ledger):
                        raise ApiError(409,'RECONCILIATION_REQUIRED','Unknown provider outcomes require reconciliation')
                    from Scripts.run_experiment import execute
                    report=execute(path,execute_requested=True,resume=resume)
                    lifecycle='COMPLETED' if str(report.get('status','')).startswith('COMPLETED') else 'PARTIAL'
        except ExecutionStopped:lifecycle='INTERRUPTED';reason=getattr(control,'reason','STOP_REQUESTED')
        except BaseException as exc:
            # Keep raw exception text/tracebacks out of responses and visible logs.
            if not isinstance(exc,Exception):lifecycle='INTERRUPTED'
            reason=exc.code if isinstance(exc,ApiError) else 'EXECUTION_FAILED'
        finally:
            p=directory/'mock_provider_attempts.jsonl'
            if definition['configuration']['spec']['execution_kind']=='LIVE':
                p=ROOT/'experiment_runs'/identifier/'provider_attempts.jsonl'
            rows=self.repo.files.read(p,True,fresh=True)
            if any(r['status'] in {'STARTED_OUTCOME_UNKNOWN','INTERRUPTED_OUTCOME_UNKNOWN','REQUEST_OUTCOME_UNKNOWN'} for r in rows):lifecycle='UNKNOWN_OUTCOME'
            self.repo.write(directory/'state.json',dict(status=lifecycle,reason=reason,updated_at_utc=utc_now()))
            try:self.log(identifier,'EXECUTION_FINISHED',status=lifecycle,attempts=len(rows),reason=reason)
            finally:self.active=None
        return self.status(identifier)

    def mock(self,identifier,definition):
        from Scripts.scheduling import Scheduler,status
        from Scripts.quota import QuotaGovernor
        from Scripts.attempt_budget import BudgetedClient,invoke_worker
        from Scripts.api import call
        d=self.repo.directory(identifier);spec=definition['configuration']['spec'];jobs=[]
        for cid in spec['case_ids']:
            for alias in spec['candidate_aliases']:
                parent=f'candidate:{cid}:{alias}';similarity=f'similarity:{cid}:{alias}'
                jobs.append(dict(job_id=parent,model=alias,dependencies=[],role='candidate',case_id=cid,alias=alias,max_attempts=spec['max_attempts']))
                jobs.append(dict(job_id=similarity,model=None,dependencies=[parent],role='similarity',case_id=cid,alias=alias,max_attempts=1))
                for judge in spec['judge_profiles']:
                    jobs.append(dict(job_id=f'judge:{cid}:{alias}:{judge}',model=judge,dependencies=[parent],role='judge',case_id=cid,alias=alias,judge=judge,max_attempts=spec['max_attempts']))
        for job in jobs:job['definition']=definition['config_fingerprint']
        ledger_path=d/'mock_provider_attempts.jsonl';prior=self.repo.files.read(ledger_path,True,fresh=True)
        ticks=[0.]
        def virtual_sleep(seconds):check();ticks[0]+=seconds
        limits={j['model']:dict(rpm=600000,tpm=1000000000,rpd=1000000,tpd=1000000000000) for j in jobs if j['model']}
        governor=QuotaGovernor(limits,prior,clock=lambda:ticks[0],sleep=virtual_sleep)
        client=None;first=fingerprint(dict(config=definition['config_fingerprint'],job=jobs[0]['job_id']))
        def wire(**params):
            time.sleep(spec['mock_step_seconds'])  # In-flight mock completes even on disconnect.
            key=client.rows[-1]['logical_request_fingerprint']
            number=sum(r['logical_request_fingerprint']==key for r in client.rows)
            if key==first and spec['mock_scenario']=='UNKNOWN_ONCE' and number==1:raise TimeoutError('MOCK_ONLY')
            if key==first and (spec['mock_scenario']=='EXHAUSTED' or spec['mock_scenario']=='RETRY_ONCE' and number==1):
                exc=RuntimeError('MOCK_ONLY');exc.status_code=429;exc.response=SimpleNamespace(headers={'retry-after':'0'})
                raise exc
            response=SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='MOCK_ONLY'),finish_reason='stop')],
                usage=SimpleNamespace(model_dump=lambda:dict(total_tokens=1)),model='MOCK_ONLY')
            return SimpleNamespace(headers={},parse=lambda:response)
        raw=SimpleNamespace(with_raw_response=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=wire))))
        client=BudgetedClient(raw,ledger_path,definition['config_fingerprint'],spec['attempt_budget'],spec['max_attempts'],governor)
        def prepare(job,results):
            check()
            return dict(logical_key=fingerprint(dict(config=definition['config_fingerprint'],job=job['job_id'])),
                params=dict(model=job['model'],messages=[dict(role='user',content='MOCK_ONLY')],max_completion_tokens=1))
        def execute(job,results,p):
            check()
            if job['model']:
                invoke_worker(p['logical_key'],lambda _:call(client,p['params'],lambda v:v,attempts=1),{})
            return dict(role=job['role'],job_id=job['job_id'],case_id=job['case_id'],alias=job['alias'],
                        judge=job.get('judge'),MOCK_ONLY=True)
        scheduler=Scheduler(d/'checkpoint.json',jobs,governor,prepare,execute,ledger=lambda:client.rows,total_limit=spec['attempt_budget'])
        try:scheduler.run()
        finally:
            result=[]
            for job in jobs:
                sid=f"similarity:{job['case_id']}:{job['alias']}"
                if job['role']!='judge' or job['job_id'] not in scheduler.results or sid not in scheduler.results:continue
                from Scripts.run_models import CANDIDATE_MODELS
                from Scripts.provider_capabilities import judge_profile
                from Scripts.merge_results import normalize_cosine
                cosine=.5;similarity=normalize_cosine(cosine);judge_score=.8
                row=dict(case_id=job['case_id'],case_fingerprint=fingerprint(job['case_id']),candidate_model=CANDIDATE_MODELS[job['alias']]['model'],
                    candidate_request_fingerprint=fingerprint('MOCK:'+job['case_id']+job['alias']),candidate_response_sha256=fingerprint('MOCK_ONLY'),
                    reference_answer_sha256=fingerprint('MOCK_REFERENCE'),similarity_request_fingerprint=fingerprint(sid),
                    judge_request_fingerprint=fingerprint(job['job_id']),judge_model=judge_profile(job['judge'])[0],
                    judge_configuration=job['judge'],embedding_configuration_id='MOCK_ENCODER',
                    raw_cosine_similarity=cosine,normalized_similarity=similarity,judge_score=judge_score,absolute_disagreement=abs(judge_score-similarity),
                    signed_disagreement=judge_score-similarity,disagreement_direction='judge_above_semantic',
                    execution_mode='MOCK',synthetic=True,experiment_mode=spec['experiment_mode'],domain='MOCK',reasoning_type='MOCK')
                result.append(row)
            atomic_jsonl(d/'results.jsonl',result)
            if result:
                from Scripts.analysis.statistics import summarize
                metrics=dict(summary=summarize(result,repetitions=0),provenance=provenance('MOCK'))
                if len(spec['judge_profiles'])==2:
                    from Scripts.analysis.cross_judge import compare
                    a,b=spec['judge_profiles'];metrics['cross_judge']=compare([r for r in result if r['judge_configuration']==a],[r for r in result if r['judge_configuration']==b])[0]
                self.repo.write(d/'metrics.json',metrics)
        counts=status(d/'checkpoint.json')
        if counts['unknown']:return 'UNKNOWN_OUTCOME'
        if counts['failed']:return 'EXHAUSTED'
        return 'COMPLETED' if counts['completed']==counts['planned'] else 'PARTIAL'
