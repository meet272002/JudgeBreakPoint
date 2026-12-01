"""Deterministic child-process termination at durable boundaries; no network."""
import argparse,collections,json,os,sqlite3,subprocess,sys,time
from pathlib import Path
from types import SimpleNamespace
from Scripts.common import ROOT,atomic_jsonl,read_jsonl
from Scripts.attempt_budget import BudgetedClient,invoke_worker
from Scripts.scheduling import Scheduler,status
from Scripts.checkpoints import database,read_checkpoint
from Scripts.quota import QuotaGovernor

STATE=ROOT/'.local-tmp/task11b/recovery';DOCS=ROOT/'docs/task11b'

def worker(path,phase):
    path=Path(path);path.mkdir(parents=True,exist_ok=True);witness=path/'mock_dispatches.jsonl'
    seen=read_jsonl(witness)[0] if witness.exists() else []
    client=None
    def wire(**params):
        key=client.rows[-1]['logical_request_fingerprint'];seen.append(dict(key=key,synthetic=True));atomic_jsonl(witness,seen)
        if phase=='after_dispatch' and key=='second':os._exit(23)
        return SimpleNamespace(usage=None,model='MOCK_ONLY')
    raw=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=wire)))
    client=BudgetedClient(raw,path/'provider_attempts.jsonl','a'*64,6,2)
    persist=client.persist
    def save(record):
        if phase=='torn_journal' and record['logical_request_fingerprint']=='second' and record['status']=='STARTED_OUTCOME_UNKNOWN':
            with client.journal.events.open('ab') as f:f.write(b'{"sequence":');f.flush();os.fsync(f.fileno())
            os._exit(23)
        persist(record)
        if phase=='after_reservation' and record['logical_request_fingerprint']=='second' and record['status']=='STARTED_OUTCOME_UNKNOWN':os._exit(23)
    client.persist=save
    jobs=[dict(job_id='first',model='A',dependencies=[]),dict(job_id='second',model='A',dependencies=['first']),dict(job_id='child',model='B',dependencies=['second'])]
    g=QuotaGovernor({m:dict(rpm=60,rpd=100,tpm=10000,tpd=100000) for m in ['A','B']},clock=lambda:0.,sleep=lambda _:None)
    def prepare(job,values):return dict(logical_key=job['job_id'],params=dict(model=job['model'],messages=[],max_completion_tokens=1))
    def execute(job,values,p):invoke_worker(p['logical_key'],lambda _:client.create(**p['params']),{});return dict(job_id=job['job_id'],synthetic=True)
    s=Scheduler(path/'checkpoint.json',jobs,g,prepare,execute,ledger=lambda:client.rows,total_limit=6)
    publish=s._publish_result
    def result(row,value):
        publish(row,value)
        if phase=='after_response' and row['job_id']=='second':os._exit(23)
    s._publish_result=result
    commit=s.store._commit
    def transaction():
        if phase=='during_transaction' and s.rows['second']['state']=='RUNNING':os._exit(23)
        commit()
    s.store._commit=transaction;s.run()
    if phase=='compaction':
        reader=sqlite3.connect(database(s.path));reader.execute('BEGIN');reader.execute('SELECT * FROM jobs').fetchall()
        s.save();s.store.con.execute('PRAGMA busy_timeout=30000');atomic_jsonl(path/'compacting.json',[dict(stage='Blocked WAL checkpoint with reader snapshot',synthetic=True)])
        s.store.compact();reader.close()
    atomic_jsonl(path/'final.json',[dict(status(s.path),attempts=len(client.rows),mock_dispatches=len(seen),duplicates=sum(max(0,n-1) for n in collections.Counter(r['key'] for r in seen).values()))]);s.close()

def verify():
    STATE.mkdir(parents=True,exist_ok=True);results=[]
    for phase in ['after_reservation','after_dispatch','after_response','during_transaction','torn_journal','compaction']:
        path=STATE/phase
        if path.exists():raise ValueError('new recovery state required')
        args=[sys.executable,'-B','-m','benchmarks.task11b.recovery','--worker',str(path)]
        process=subprocess.Popen(args+['--phase',phase],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if phase=='compaction':
            deadline=time.monotonic()+15
            while not (path/'compacting.json').exists() and process.poll() is None and time.monotonic()<deadline:time.sleep(.01)
            assert (path/'compacting.json').exists();time.sleep(.05);process.kill()
        _,error=process.communicate(timeout=20);assert process.returncode!=0,(phase,error.decode(errors='replace'))
        state=read_checkpoint(path/'checkpoint.json')
        if phase=='torn_journal':
            resumed=subprocess.run(args+['--phase','resume'],capture_output=True,timeout=15);assert resumed.returncode!=0
            assert len(read_jsonl(path/'mock_dispatches.jsonl')[0])==1
            results.append(dict(phase=phase,status='PASS_FAIL_CLOSED',completed=sum(r['state']=='SUCCEEDED' for r in state['jobs']),additional_dispatches=0));continue
        resumed=subprocess.run(args+['--phase','resume'],capture_output=True,timeout=15);assert resumed.returncode==0,resumed.stderr.decode(errors='replace')
        final=json.loads((path/'final.json').read_text());assert final['duplicates']==0
        if phase in ['after_reservation','after_dispatch']:assert final['completed']==1 and final['unknown']==1 and final['blocked']==1 and final['attempts']==2
        else:assert final['completed']==3 and final['attempts']==3
        results.append(dict(phase=phase,status='PASS',**final))
    evidence=dict(status='PASS',scope='Actual process exit/kill, filesystem fsync and SQLite WAL/FULL; no simulated power loss',compaction_scope='Killed while TRUNCATE checkpoint was blocked by a reader; no claim about power-loss atomicity',scenarios=results,hosted_calls=0)
    (DOCS/'PROCESS_RECOVERY.json').write_text(json.dumps(evidence,indent=2)+'\n');print(json.dumps(evidence,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--worker');p.add_argument('--phase');a=p.parse_args();worker(a.worker,a.phase) if a.worker else verify()
