"""Deterministic simulated scheduling only; never calls a live provider."""
import argparse
from collections import Counter
from pathlib import Path
import time
from .common import atomic_jsonl
from .quota import QuotaGovernor
from .scheduling import Scheduler


def benchmark(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    jobs=[dict(job_id='A'+str(i),model='SIM_A',dependencies=[],max_attempts=2) for i in range(5)]+[dict(job_id='B'+str(i),model='SIM_B',dependencies=[],max_attempts=2) for i in range(10)]+[dict(job_id='DEPENDENT',model='SIM_B',dependencies=['A0'],max_attempts=2)]
    results={}
    for policy in ('blocking_fifo','ready_selection'):
        ticks=[0.];ledger=[];done={};waited=[0.];attempts=Counter()
        def sleep(value):ticks[0]+=value;waited[0]+=value
        limits={m:dict(rpm=60,rpd=1000,tpm=6000,tpd=200000) for m in ('SIM_A','SIM_B')}
        governor=QuotaGovernor(limits,clock=lambda:ticks[0],sleep=sleep);governor.state['SIM_A']['cooldown']=30
        def prepare(job,values):return dict(logical_key=job['job_id'],params=dict(model=job['model'],messages=[dict(role='user',content='SIMULATED scheduling job')],max_completion_tokens=1))
        def execute(job,values,prepared):
            reserved=governor.prepare(prepared['params']);attempts[job['job_id']]+=1
            record=dict(logical_request_fingerprint=job['job_id'],status='STARTED_OUTCOME_UNKNOWN');ledger.append(record)
            if job['job_id']=='A0' and attempts['A0']==1:
                ticks[0]+=.1;record.update(status='REQUEST_FAILED',http_status=429)
                governor.finish(job['model'],reserved,headers={'retry-after':'10','x-ratelimit-reset-tokens':'10s'},rate_limited=True)
                raise RuntimeError('SIMULATED_RATE_LIMIT')
            ticks[0]+=1;record['status']='RESPONSE_RECEIVED';governor.finish(job['model'],reserved,{'total_tokens':10})
            return dict(job_id=job['job_id'],SIMULATION_ONLY=True)
        wall=time.perf_counter()
        if policy=='ready_selection':
            scheduler=Scheduler(output/policy/'checkpoint.json',jobs,governor,prepare,execute,ledger=lambda:ledger,total_limit=32)
            scheduler.run();done=scheduler.results
        else:
            for job in jobs:
                if any(d not in done for d in job['dependencies']):continue
                for attempt in range(2):
                    try:done[job['job_id']]=execute(job,done,prepare(job,done));break
                    except RuntimeError:pass
                atomic_jsonl(output/policy/'checkpoint.json',[dict(SIMULATION_ONLY=True,completed=list(done))])
        overhead=time.perf_counter()-wall
        results[policy]=dict(simulated_completion_seconds=ticks[0],simulated_quota_wait_seconds=waited[0],measured_scheduler_overhead_seconds=overhead,completed_jobs=len(done),retried_jobs=sum(v>1 for v in attempts.values()),provider_attempts=len(ledger),duplicate_successful_jobs=sum(v>1 for v in Counter(r['logical_request_fingerprint'] for r in ledger if r['status']=='RESPONSE_RECEIVED').values()),failed_jobs=0,unresolved_jobs=len(jobs)-len(done))
    report=dict(label='SIMULATED SCHEDULER BENCHMARK - NOT LIVE GROQ THROUGHPUT',same_job_arrivals='All 16 jobs released at simulated t=0, with one explicit dependency.',same_constraints='SIM_A initially cools down 30s; same RPM/TPM/RPD/TPD; one deterministic A0 HTTP-429 event with 10s reset; same 1s successful service times.',results=results,simulated_time_ratio=results['blocking_fifo']['simulated_completion_seconds']/results['ready_selection']['simulated_completion_seconds'],interpretation='Simulation demonstrates head-of-line waiting avoidance. It is not a measured live-provider speedup.')
    atomic_jsonl(output/'summary.json',[report]);return report


if __name__=='__main__':
    import json
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True)
    print(json.dumps(benchmark(parser.parse_args().output),indent=2))
