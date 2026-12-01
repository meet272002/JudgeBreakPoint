"""Actual abrupt subprocess exit/restart plus synthetic projection rebuild."""
import argparse,json,os,subprocess,sys,time
from .workloads import STATE,DOCS,create_fixture
from Scripts.common import atomic_jsonl,read_jsonl
from Scripts.scheduling import Scheduler,status
from Scripts.quota import QuotaGovernor

def worker(phase):
    directory=STATE/'process-recovery';directory.mkdir(parents=True,exist_ok=True)
    ledger=read_jsonl(directory/'attempts.jsonl')[0] if (directory/'attempts.jsonl').exists() else []
    jobs=[dict(job_id='first',model='SIM',dependencies=[]),dict(job_id='second',model='SIM',dependencies=['first']),dict(job_id='child',model='SIM',dependencies=['second'])]
    governor=QuotaGovernor({'SIM':dict(rpm=60000,rpd=100,tpm=1000000,tpd=1000000)},clock=lambda:100.,sleep=lambda _:None)
    def prepare(job,values):return dict(logical_key=job['job_id'],params=dict(model='SIM',messages=[],max_completion_tokens=1))
    def execute(job,values,p):
        ledger.append(dict(logical_request_fingerprint=job['job_id'],status='STARTED_OUTCOME_UNKNOWN' if phase=='interrupt' and job['job_id']=='second' else 'RESPONSE_RECEIVED'))
        atomic_jsonl(directory/'attempts.jsonl',ledger)
        if phase=='interrupt' and job['job_id']=='second':os._exit(23)
        return dict(synthetic=True,job_id=job['job_id'])
    s=Scheduler(directory/'checkpoint.json',jobs,governor,prepare,execute,ledger=lambda:ledger,total_limit=6);s.run()
    atomic_jsonl(directory/'final.json',[status(s.path)])

def verify():
    first=subprocess.run([sys.executable,'-B','-m','benchmarks.task11.recovery','--worker','interrupt'],timeout=20)
    assert first.returncode==23
    second=subprocess.run([sys.executable,'-B','-m','benchmarks.task11.recovery','--worker','resume'],timeout=20);assert second.returncode==0
    directory=STATE/'process-recovery';value=json.loads((directory/'final.json').read_text());ledger=read_jsonl(directory/'attempts.jsonl')[0]
    assert value['completed']==1 and value['unknown']==1 and value['blocked']==1 and len(ledger)==2
    # Rebuild the projection from the same deterministic fixture, with full rows
    # compared and integrity checked. Never use accepted historical databases.
    a,ident,_=create_fixture(STATE/'rebuild-a.sqlite3',200);b,_,_=create_fixture(STATE/'rebuild-b.sqlite3',200)
    assert a.evaluations(ident,limit=200)==b.evaluations(ident,limit=200)
    assert b.integrity()['integrity_check']=='ok'
    result=dict(status='PASS',actual_abrupt_exit_code=23,resume_exit_code=0,successful_jobs_preserved=1,unknown_jobs_not_retried=1,dependent_jobs_blocked=1,total_attempts=2,duplicate_successes=0,synthetic_projection_rebuild_exact_records=200,scope='Abrupt subprocess interruption with unknown dispatch; successful result reused, unknown retained without fabricated success.',hosted_calls=0)
    (DOCS/'recovery.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--worker',choices=['interrupt','resume']);a=p.parse_args()
    worker(a.worker) if a.worker else verify()
