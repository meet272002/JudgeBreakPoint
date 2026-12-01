"""Bounded real scheduler/merge/projection; deterministic simulated providers."""
import argparse,json,os,time
from collections import Counter
from .workloads import STATE,DOCS,stages,create_fixture
from Scripts.common import atomic_jsonl,serialized
from Scripts.scheduling import Scheduler,status
from Scripts.quota import QuotaGovernor
from Scripts.merge_results import merge
from Scripts.analysis.statistics import summarize
import psutil

def run(target,seconds=45):
    n=target//3; directory=STATE/f'pipeline_{target}'
    if directory.exists():raise ValueError('new benchmark state required')
    directory.mkdir(parents=True);ticks=[0.];waits=[0.];service=[0.];ledger=[]
    jobs=[]
    for i in range(n):
        jobs.extend([dict(job_id=f'C{i}',model='SIM_CANDIDATE',dependencies=[],max_attempts=2,index=i,role='candidate'),dict(job_id=f'J{i}a',model='SIM_JUDGE',dependencies=[f'C{i}'],max_attempts=2,index=i,role='judge',judge=0),dict(job_id=f'J{i}b',model='SIM_JUDGE',dependencies=[f'C{i}'],max_attempts=2,index=i,role='judge',judge=1),dict(job_id=f'S{i}',dependencies=[f'C{i}'],index=i,role='similarity')])
    def sleep(value):ticks[0]+=value;waits[0]+=value
    governor=QuotaGovernor({m:dict(rpm=60,tpm=100000,rpd=1000000,tpd=1000000000) for m in ['SIM_CANDIDATE','SIM_JUDGE']},clock=lambda:ticks[0],sleep=sleep)
    started=time.perf_counter();prepare_seconds=[0.];execute_seconds=[0.];checkpoint=[0.,0]
    def prepare(job,values):
        if time.perf_counter()-started>seconds:raise KeyboardInterrupt('bounded software deadline')
        return dict(logical_key=job['job_id'],params=dict(model=job.get('model'),messages=[],max_completion_tokens=1))
    def execute(job,values,p):
        begin=time.perf_counter()
        if job.get('model'):
            reserved=governor.prepare(p['params']);ticks[0]+=.25;service[0]+=.25
            row=dict(logical_request_fingerprint=job['job_id'],status='RESPONSE_RECEIVED',attempt_number=len(ledger)+1,synthetic=True);ledger.append(row)
            with (directory/'attempts.jsonl').open('a',encoding='utf-8') as stream:stream.write(serialized(row)+'\n');stream.flush();os.fsync(stream.fileno())
            governor.finish(job['model'],reserved,{'total_tokens':10})
        c,j,s=stages(job['index']);value=c if job['role']=='candidate' else j[job['judge']] if job['role']=='judge' else s
        execute_seconds[0]+=time.perf_counter()-begin
        return value
    init=time.perf_counter();scheduler=Scheduler(directory/'checkpoint.json',jobs,governor,prepare,execute,ledger=lambda:ledger,total_limit=target*2);initialization=time.perf_counter()-init
    original=scheduler.save
    def save():
        t=time.perf_counter();original();checkpoint[0]+=time.perf_counter()-t;checkpoint[1]+=1
    scheduler.save=save;interrupted=False
    try:scheduler.run()
    except KeyboardInterrupt:interrupted=True;scheduler.save()
    wall=time.perf_counter()-started
    complete=[i for i in range(n) if all(k in scheduler.results for k in [f'C{i}',f'J{i}a',f'J{i}b',f'S{i}'])]
    merged=[];merge_seconds=analysis_seconds=0.;db_seconds=0.
    if complete:
        atomic_jsonl(directory/'judges.jsonl',[scheduler.results[f'J{i}{j}'] for i in complete for j in ['a','b']]);atomic_jsonl(directory/'similarity.jsonl',[scheduler.results[f'S{i}'] for i in complete])
        t=time.perf_counter();merged,accounting=merge(directory/'judges.jsonl',directory/'similarity.jsonl',directory/'merged.jsonl',all_evaluators=True);merge_seconds=time.perf_counter()-t
        for r in merged:r['embedding_configuration_id']='synthetic'
        t=time.perf_counter();summary=summarize(merged,repetitions=20);analysis_seconds=time.perf_counter()-t
        atomic_jsonl(directory/'summary.json',[summary])
        from backend.sqlite_store import Store
        store=Store(directory/'projection.sqlite3')
        t=time.perf_counter()
        with store.transaction() as con:
            con.execute('INSERT INTO experiments VALUES(?,?,?,?,?,?,?,?,?,?)',('api_pipeline',None,'synthetic','MOCK','EXPLORATORY_UNREVIEWED',0,0,'{}','synthetic','synthetic'));store.insert_evaluations(con,'api_pipeline','MOCK',merged)
        db_seconds=time.perf_counter()-t
    counts=status(scheduler.path);success=Counter(r['logical_request_fingerprint'] for r in ledger if r['status']=='RESPONSE_RECEIVED')
    result=dict(target_completions=target,planned_completions=n*3,planned_candidates=n,planned_judges=2*n,planned_semantics=n,planned_jobs=len(jobs),status='BOUNDED_STOP' if interrupted else 'COMPLETED',completed_provider_completions=len(ledger),completed_jobs=counts['completed'],failed_jobs=counts['failed'],unknown_jobs=counts['unknown'],pending_jobs=counts['pending'],blocked_jobs=counts['blocked'],duplicate_successful_jobs=sum(v-1 for v in success.values()),complete_cases=len(complete),merged_records=len(merged),wall_seconds=wall,initialization_seconds=initialization,checkpoint_seconds=checkpoint[0],checkpoint_publications=checkpoint[1],execute_callback_seconds=execute_seconds[0],scheduler_other_seconds=max(0,wall-initialization-checkpoint[0]-execute_seconds[0]),simulated_provider_service_seconds=service[0],simulated_quota_wait_seconds=waits[0],simulated_elapsed_seconds=ticks[0],merge_seconds=merge_seconds,analysis_seconds=analysis_seconds,database_import_seconds=db_seconds,storage_bytes=sum(p.stat().st_size for p in directory.rglob('*') if p.is_file()),checkpoint_bytes=scheduler.path.stat().st_size,peak_rss_bytes=psutil.Process().memory_info().peak_wset if os.name=='nt' else psutil.Process().memory_info().rss,software_completions_per_second=len(ledger)/wall,synthetic=True,hosted_calls=0)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--target',type=int,required=True);p.add_argument('--seconds',type=float,default=45);a=p.parse_args();DOCS.mkdir(parents=True,exist_ok=True)
    result=run(a.target,a.seconds);(DOCS/f'pipeline_{a.target}.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
