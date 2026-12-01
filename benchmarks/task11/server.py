"""Benchmark-only application. Isolated synthetic projection; LIVE disabled."""
import json,time
from .workloads import STATE
from Scripts.common import ROOT,serialized,atomic_jsonl
from Scripts.identity import fingerprint
from backend.main import create_app
from backend.config import Settings
from backend.services import provenance
from fastapi.staticfiles import StaticFiles

app=create_app(Settings(state_dir=STATE/'http',live_enabled=False))
repo=app.state.repo
import os
(STATE/'http/server.pid').write_text(str(os.getpid()))
# Benchmark fixtures are already SQL publications, not authoritative historical
# imports. This adapter never visits/rebuilds any accepted historical directory.
repo.projection.ensure=lambda identifier:None
repo.projection.ensure_all=lambda:None
repo.projection.ensure_dataset=lambda:None
repo.projection.ensure_benchmark=lambda:None
with repo.db.transaction() as con:
    if not con.execute("SELECT id FROM datasets WHERE id='authored_v1'").fetchone():
        metadata=dict(dataset_id='authored_v1',manifest_id='TASK11_SYNTHETIC_ONLY',case_count=50,domain_coverage={'synthetic':50},reasoning_coverage={'synthetic':50},review_status='SYNTHETIC_ONLY',source_kind='synthetic',source_revision='task11')
        con.execute('INSERT INTO datasets VALUES(?,?,?,?,?)',('authored_v1','TASK11_SYNTHETIC_ONLY',serialized(metadata),'synthetic','synthetic'))
        for i in range(50):
            row=dict(case_id=f'SYNTHETIC_{i:06}',narrative=f'Synthetic narrative {i}',question='Synthetic question?',reference_answer='Synthetic answer.',domain='synthetic',reasoning_type='synthetic',source_kind='synthetic',review_status='SYNTHETIC_ONLY')
            con.execute('INSERT INTO cases VALUES(?,?,?,?,?,?,?)',('authored_v1',row['case_id'],fingerprint(row),None,'synthetic','synthetic',serialized(row)))
        # Read the accepted report, never rerun its benchmark.
        benchmark=dict(benchmark_id='task06',measurements=json.loads((ROOT/'docs/task06/BENCHMARK_RESULTS.json').read_text()),provenance={'kind':'REUSED_ACCEPTED_REPORT'})
        con.execute('INSERT INTO benchmarks VALUES(?,?,?,?)',('task06',serialized(benchmark),'synthetic','synthetic'))
for n in [200,10000,50000]:
    ident=f'api_synthetic_{n}';directory=repo.directory(ident)
    config=dict(spec=dict(execution_kind='MOCK',experiment_mode='EXPLORATORY_UNREVIEWED'))
    atomic_jsonl(directory/'definition.json',[dict(configuration=config,config_fingerprint=fingerprint(config))])
    atomic_jsonl(directory/'state.json',[dict(status='COMPLETED')])
    atomic_jsonl(directory/'checkpoint.json',[dict(schema='jbp-job-checkpoint-v1',jobs=[],counts={},quota_wait_seconds=0)])

@app.post('/benchmark/foreground')
async def synthetic_foreground():
    import anyio
    from Scripts.scheduling import Scheduler
    from Scripts.quota import QuotaGovernor
    ident='api_synthetic_200';directory=repo.directory(ident);clock=[0.];ledger=[]
    jobs=[dict(job_id=f'foreground_{i}',model='SIM',dependencies=[] if i==0 else [f'foreground_{i-1}'],max_attempts=2) for i in range(20)]
    governor=QuotaGovernor({'SIM':dict(rpm=60000,rpd=100000,tpm=1000000,tpd=10000000)},clock=lambda:clock[0],sleep=lambda n:clock.__setitem__(0,clock[0]+n))
    def prepare(job,values):return dict(logical_key=job['job_id'],params=dict(model='SIM',messages=[],max_completion_tokens=1))
    def execute(job,values,p):
        time.sleep(.08);clock[0]+=.1;ledger.append(dict(logical_request_fingerprint=job['job_id'],status='RESPONSE_RECEIVED'))
        atomic_jsonl(directory/'mock_provider_attempts.jsonl',ledger);return dict(synthetic=True)
    def run():
        app.state.execution.active=ident;atomic_jsonl(directory/'state.json',[dict(status='RUNNING')])
        try:
            s=Scheduler(directory/'checkpoint.json',jobs,governor,prepare,execute,ledger=lambda:ledger,total_limit=20);s.run();return dict(completed=len(s.results),attempts=len(ledger),synthetic=True)
        finally:app.state.execution.active=None;atomic_jsonl(directory/'state.json',[dict(status='COMPLETED')])
    return await anyio.to_thread.run_sync(run)

app.mount('/',StaticFiles(directory=str(ROOT/'frontend/dist'),html=True),name='dashboard')
