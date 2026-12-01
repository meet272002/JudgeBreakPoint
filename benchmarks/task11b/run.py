"""Bounded identical before/after pipeline with durable real attempt accounting."""
import argparse,collections,importlib.util,json,os,sys,time
import hashlib
from pathlib import Path
from types import SimpleNamespace
import psutil
import shutil
from Scripts import common
from Scripts.identity import fingerprint
from Scripts.quota import QuotaGovernor
from benchmarks.task11.workloads import stages

ROOT=common.ROOT;DOCS=ROOT/'docs/task11b';STATE=ROOT/'.local-tmp/task11b'

def original(name):
    spec=importlib.util.spec_from_file_location('Scripts._task11b_original_'+name,ROOT/f'benchmarks/task11b/original_{name}.py')
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module);return module

class Profile:
    def __init__(self,scheduler,budget):
        self.totals=collections.Counter();self.calls=collections.Counter();self.bytes=collections.Counter();self.category='other'
        self.old_serialized=common.serialized;self.old_sync=os.fsync;self.old_replace=os.replace
        self.old_scheduler_atomic=scheduler.atomic_jsonl;self.old_budget_atomic=budget.atomic_jsonl
        self.old_fingerprint=scheduler.fingerprint;self.old_read=Path.read_text
        from Scripts.checkpoints import Checkpoint
        self.checkpoint_class=Checkpoint;self.old_checkpoint_init=Checkpoint.__init__;self.checkpoint_initialization_seconds=0.
        def checkpoint_init(store,*args,**kwargs):
            t=time.perf_counter()
            try:return self.old_checkpoint_init(store,*args,**kwargs)
            finally:self.checkpoint_initialization_seconds+=time.perf_counter()-t
        def fp(value):
            t=time.perf_counter();result=self.old_fingerprint(value);self.totals['scheduler_hash_validation']+=time.perf_counter()-t;self.calls['scheduler_hash_validation']+=1;return result
        def read(path,*args,**kwargs):
            t=time.perf_counter();result=self.old_read(path,*args,**kwargs);self.totals['state_text_loading']+=time.perf_counter()-t;self.calls['state_text_loading']+=1;return result
        def serialized(value):
            t=time.perf_counter();result=self.old_serialized(value);self.totals[self.category+'_serialization']+=time.perf_counter()-t;return result
        def sync(fd):
            t=time.perf_counter();result=self.old_sync(fd);self.totals[self.category+'_python_fsync']+=time.perf_counter()-t;return result
        def replace(*args,**kwargs):
            t=time.perf_counter();result=self.old_replace(*args,**kwargs);self.totals[self.category+'_replace']+=time.perf_counter()-t;return result
        def atomic(path,rows):
            category='checkpoint' if Path(path).name=='checkpoint.json' else 'attempt' if Path(path).name=='provider_attempts.jsonl' else 'output'
            previous=self.category;self.category=category;t=time.perf_counter()
            try:return self.old_scheduler_atomic(path,rows)
            finally:
                self.totals[category+'_publication']+=time.perf_counter()-t;self.calls[category+'_publication']+=1
                if Path(path).exists():self.bytes[category]+=Path(path).stat().st_size
                self.category=previous
        common.serialized=serialized;os.fsync=sync;os.replace=replace;scheduler.atomic_jsonl=atomic;budget.atomic_jsonl=atomic
        scheduler.fingerprint=fp;Path.read_text=read
        Checkpoint.__init__=checkpoint_init
        self.scheduler,self.budget=scheduler,budget
    def close(self):
        common.serialized=self.old_serialized;os.fsync=self.old_sync;os.replace=self.old_replace
        self.scheduler.atomic_jsonl=self.old_scheduler_atomic;self.budget.atomic_jsonl=self.old_budget_atomic
        self.scheduler.fingerprint=self.old_fingerprint;Path.read_text=self.old_read
        self.checkpoint_class.__init__=self.old_checkpoint_init

def run(variant,completions,repeat,seconds):
    if variant=='original':scheduler_module=original('scheduling');budget_module=original('attempt_budget')
    else:
        import Scripts.scheduling as scheduler_module
        import Scripts.attempt_budget as budget_module
    directory=STATE/f'{variant}_{completions}_r{repeat}';directory.mkdir(parents=True,exist_ok=False)
    n=completions//3;ticks=[0.];waits=[0.];service=[0.];dispatches=collections.Counter();jobs=[]
    for i in range(n):
        jobs.extend([dict(job_id=f'C{i}',model='SIM_CANDIDATE',dependencies=[],max_attempts=2,index=i,role='candidate'),dict(job_id=f'J{i}a',model='SIM_JUDGE',dependencies=[f'C{i}'],max_attempts=2,index=i,role='judge',judge=0),dict(job_id=f'J{i}b',model='SIM_JUDGE',dependencies=[f'C{i}'],max_attempts=2,index=i,role='judge',judge=1),dict(job_id=f'S{i}',dependencies=[f'C{i}'],index=i,role='similarity')])
    input_hash=fingerprint(jobs)
    def sleep(value):ticks[0]+=value;waits[0]+=value
    governor=QuotaGovernor({m:dict(rpm=60,tpm=100000,rpd=1000000,tpd=1000000000) for m in ['SIM_CANDIDATE','SIM_JUDGE']},clock=lambda:ticks[0],sleep=sleep)
    client=None
    def wire(**params):
        key=client.rows[-1]['logical_request_fingerprint'];dispatches[key]+=1;ticks[0]+=.25;service[0]+=.25
        value=SimpleNamespace(usage=SimpleNamespace(model_dump=lambda:{'total_tokens':10}),choices=[],model='SIMULATED')
        return SimpleNamespace(headers={},parse=lambda:value)
    raw=SimpleNamespace(with_raw_response=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=wire))))
    wall_start=time.perf_counter();profile=Profile(scheduler_module,budget_module)
    client=budget_module.BudgetedClient(raw,directory/'provider_attempts.jsonl',input_hash,completions*2,2,governor)
    callback=[0.];prepare_calls=[0];prepared_seconds=[0.]
    def bound():
        if time.perf_counter()-wall_start>seconds or psutil.Process().memory_info().rss>2*1024**3 or shutil.disk_usage(directory).free<2*1024**3:raise KeyboardInterrupt('Bounded software resource limit')
    def prepare(job,values):
        bound()
        t=time.perf_counter();prepare_calls[0]+=1
        p=dict(logical_key=job['job_id'],params=dict(model=job.get('model'),messages=[],max_completion_tokens=1));prepared_seconds[0]+=time.perf_counter()-t;return p
    def execute(job,values,p):
        bound()
        t=time.perf_counter()
        if job.get('model'):budget_module.invoke_worker(p['logical_key'],lambda _:client.chat.completions.create(**p['params']),{})
        c,j,s=stages(job['index']);value=c if job['role']=='candidate' else j[job['judge']] if job['role']=='judge' else s
        callback[0]+=time.perf_counter()-t;return value
    t=time.perf_counter();scheduler=scheduler_module.Scheduler(directory/'checkpoint.json',jobs,governor,prepare,execute,ledger=lambda:client.rows,total_limit=completions*2);init=time.perf_counter()-t
    stopped=False
    try:scheduler.run()
    except KeyboardInterrupt:stopped=True;scheduler.save()
    scheduling_wall=time.perf_counter()-wall_start
    profile.close();timing=dict(profile.totals)
    completed=collections.Counter(jobs_by['role'] for key,jobs_by in scheduler.jobs.items() if scheduler.rows[key]['state']=='SUCCEEDED')
    state=collections.Counter(r['state'] for r in scheduler.rows.values())
    measured=dict(variant=variant,requested_completions=completions,repeat=repeat,input_sha256=input_hash,planned_candidates=n,planned_judges=2*n,planned_semantics=n,planned_jobs=4*n,completed_candidates=completed['candidate'],completed_judges=completed['judge'],completed_semantics=completed['similarity'],completed_completions=completed['candidate']+completed['judge'],completed_jobs=state['SUCCEEDED'],failed_jobs=state['EXHAUSTED'],unknown_jobs=state['UNKNOWN_OUTCOME'],pending_jobs=sum(state[k] for k in ['PENDING','READY','RUNNING','RETRYABLE']),blocked_jobs=state['BLOCKED_DEPENDENCY'],duplicate_successes=sum(max(0,c-1) for c in dispatches.values()),provider_attempts=len(client.rows),scheduling_wall_seconds=scheduling_wall,initialization_seconds=init,callback_seconds=callback[0],prepare_calls=prepare_calls[0],prepare_seconds=prepared_seconds[0],components_seconds=timing,atomic_publications=dict(profile.calls),serialized_publication_bytes=dict(profile.bytes),simulated_service_seconds=service[0],simulated_quota_wait_seconds=waits[0],simulated_elapsed_seconds=ticks[0],software_completions_per_second=(completed['candidate']+completed['judge'])/scheduling_wall,stopped=stopped,synthetic=True,hosted_calls=0)
    measured['harness_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    measured['incremental_checkpoint']=dict(scheduler.store.metrics) if getattr(scheduler,'store',None) else None
    measured['attempt_journal']=dict(client.journal.metrics) if getattr(client,'journal',None) else None
    measured['checkpoint_store_initialization_seconds']=profile.checkpoint_initialization_seconds
    # Write strict stage inputs, release scheduler values before merge to bound RSS.
    complete=[i for i in range(n) if all(k in scheduler.results for k in [f'C{i}',f'J{i}a',f'J{i}b',f'S{i}'])]
    if complete:
        common.atomic_jsonl(directory/'judges.jsonl',(scheduler.results[f'J{i}{j}'] for i in complete for j in ['a','b']))
        common.atomic_jsonl(directory/'similarity.jsonl',(scheduler.results[f'S{i}'] for i in complete))
    scheduler.results.clear()
    if complete:
        from Scripts.merge_results import merge
        t=time.perf_counter();merged,reconciliation=merge(directory/'judges.jsonl',directory/'similarity.jsonl',directory/'merged.jsonl',all_evaluators=True);measured['merge_seconds']=time.perf_counter()-t
        for r in merged:r.update(embedding_configuration_id='synthetic',execution_mode='MOCK')
        from Scripts.analysis.statistics import summarize
        t=time.perf_counter();summary=summarize(merged,repetitions=20);measured['analysis_seconds']=time.perf_counter()-t
        common.atomic_jsonl(directory/'summary.json',[summary])
        from backend.sqlite_store import Store
        store=Store(directory/'projection.sqlite3');t=time.perf_counter()
        with store.transaction() as con:
            con.execute('INSERT INTO experiments VALUES(?,?,?,?,?,?,?,?,?,?)',('api_pipeline',None,input_hash,'MOCK','SCIENTIFIC_VALIDATION',0,0,'{}','synthetic','synthetic'));store.insert_evaluations(con,'api_pipeline','MOCK',merged)
        measured.update(database_seconds=time.perf_counter()-t,merged_records=len(merged),database_records=store.evaluations('api_pipeline',limit=1)['total'])
    measured.update(end_to_end_wall_seconds=time.perf_counter()-wall_start,peak_rss_bytes=psutil.Process().memory_info().peak_wset,storage_bytes=sum(p.stat().st_size for p in directory.rglob('*') if p.is_file()),status='BOUNDED_STOP' if stopped else 'COMPLETED')
    for object in [scheduler,client]:
        close=getattr(object,'close',None)
        if close:close()
    DOCS.mkdir(parents=True,exist_ok=True);(DOCS/f'{variant}_{completions}_r{repeat}.json').write_text(json.dumps(measured,indent=2)+'\n')
    print(json.dumps(measured,indent=2));return measured

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--variant',choices=['original','optimized'],required=True);p.add_argument('--completions',type=int,required=True,choices=[99,999,9999,49998]);p.add_argument('--repeat',type=int,default=1);p.add_argument('--seconds',type=float,default=180);a=p.parse_args();run(a.variant,a.completions,a.repeat,a.seconds)
