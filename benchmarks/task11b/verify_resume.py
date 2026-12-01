"""Verify full and bounded partial resume with no new provider dispatch."""
import hashlib,json,time
from types import SimpleNamespace
from Scripts.common import ROOT
from Scripts.identity import fingerprint
from Scripts.attempt_budget import BudgetedClient
from Scripts.quota import QuotaGovernor
from Scripts.scheduling import Scheduler,status

def verify(target):
    print('Validating saved workload '+str(target),flush=True)
    directory=ROOT/f'.local-tmp/task11b/optimized_{target}_r1';measured=json.loads((ROOT/f'docs/task11b/optimized_{target}_r1.json').read_text());jobs=[]
    for i in range(target//3):
        jobs.extend([dict(job_id=f'C{i}',model='SIM_CANDIDATE',dependencies=[],max_attempts=2,index=i,role='candidate'),dict(job_id=f'J{i}a',model='SIM_JUDGE',dependencies=[f'C{i}'],max_attempts=2,index=i,role='judge',judge=0),dict(job_id=f'J{i}b',model='SIM_JUDGE',dependencies=[f'C{i}'],max_attempts=2,index=i,role='judge',judge=1),dict(job_id=f'S{i}',dependencies=[f'C{i}'],index=i,role='similarity')])
    assert fingerprint(jobs)==measured['input_sha256'];path=directory/'provider_attempts.jsonl';events=path.with_name(path.name+'.events.jsonl');before=hashlib.sha256(events.read_bytes()).hexdigest()
    def forbidden(*args,**kwargs):raise AssertionError('Cached success must not regenerate')
    t=time.perf_counter();client=BudgetedClient(SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=forbidden))),path,measured['input_sha256'],target*2,2);ledger_load=time.perf_counter()-t
    print('Attempt journal validated in '+str(round(ledger_load,3))+' seconds',flush=True)
    governor=QuotaGovernor({m:dict(rpm=60,tpm=100000,rpd=1000000,tpd=1000000000) for m in ['SIM_CANDIDATE','SIM_JUDGE']},clock=lambda:0.,sleep=lambda _:None)
    def prepare(*args):raise KeyboardInterrupt('Read-only recovery boundary; no new job prepared')
    t=time.perf_counter();s=Scheduler(directory/'checkpoint.json',jobs,governor,prepare,forbidden,ledger=lambda:client.rows,total_limit=target*2);loading=time.perf_counter()-t
    assert len(s.results)==measured['completed_jobs'];t=time.perf_counter()
    if measured['status']=='COMPLETED':s.run()
    else:
        try:s.run()
        except KeyboardInterrupt:pass
    assert len(client.rows)==measured['provider_attempts'] and hashlib.sha256(events.read_bytes()).hexdigest()==before
    value=dict(target=target,status='PASS',loaded_successful_jobs=len(s.results),preserved_provider_attempts=len(client.rows),new_provider_dispatches=0,ledger_loading_seconds=ledger_load,checkpoint_result_validation_loading_seconds=loading,resume_boundary_seconds=time.perf_counter()-t,scope='Completed run reuses every success; bounded partial run loads exact successes then stops before new preparation')
    s.close();return value

if __name__=='__main__':
    import faulthandler
    faulthandler.dump_traceback_later(60,exit=True)
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--target',type=int,default=9999,choices=[9999,49998]);args=parser.parse_args()
    evidence=[verify(args.target)]
    (ROOT/'docs/task11b/RESUME_VERIFICATION.json').write_text(json.dumps(evidence,indent=2)+'\n');print(json.dumps(evidence,indent=2))
