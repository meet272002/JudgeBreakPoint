"""Durable new/legacy state and failure injection; no external providers."""
import json,sqlite3
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from Scripts.common import ContractError,atomic_jsonl,read_jsonl
from Scripts.checkpoints import read_checkpoint,database
from Scripts.scheduling import Scheduler,status
from Scripts.attempt_budget import BudgetedClient,invoke_worker,AttemptBudgetExceeded
from Scripts.quota import QuotaGovernor
from tests.test_task05_scheduling import setup,job

def test_new_checkpoint_full_sync_and_incremental_write(tmp_path):
    s,*_=setup(tmp_path,[job('one'),job('two','B',['one'])]);s.run()
    assert json.loads(s.path.read_text())['schema']=='jbp-job-checkpoint-v2'
    assert s.store.con.execute('PRAGMA synchronous').fetchone()[0]==2
    assert s.store.con.execute('PRAGMA journal_mode').fetchone()[0]=='wal'
    assert status(s.path)['completed']==2
    assert s.store.metrics['rows_written']<30

def test_legacy_checkpoint_remains_legacy_and_results_reused(tmp_path):
    from benchmarks.task11b.run import original
    old=original('scheduling');jobs=[job('one')];ledger=[];g=QuotaGovernor({'A':dict(rpm=60,rpd=100,tpm=10000,tpd=100000)},clock=lambda:0.,sleep=lambda _:None)
    prepare=lambda j,v:dict(logical_key=j['job_id'],params=dict(model='A',messages=[],max_completion_tokens=1))
    before=old.Scheduler(tmp_path/'checkpoint.json',jobs,g,prepare,lambda *a:dict(value='persisted'),ledger=lambda:ledger);before.run()
    old_bytes=before.path.read_bytes();assert status(before.path)['completed']==1 and before.path.read_bytes()==old_bytes
    new=Scheduler(before.path,jobs,g,prepare,lambda *a:pytest.fail('duplicate'),ledger=lambda:ledger);new.run()
    assert new.legacy and json.loads(new.path.read_text())['schema']=='jbp-job-checkpoint-v1'

def test_success_file_survives_interruption_before_success_state_commit(tmp_path):
    s,g,_,ledger,_,prepare,execute=setup(tmp_path,[job('one'),job('child','B',['one'])])
    publish=s._publish_result
    def stop(row,value):publish(row,value);raise KeyboardInterrupt
    s._publish_result=stop
    with pytest.raises(KeyboardInterrupt):s.run()
    s.close()
    resumed=Scheduler(s.path,list(s.jobs.values()),g,prepare,execute,ledger=lambda:ledger)
    resumed.run();assert status(s.path)['completed']==2 and sum(r['logical_request_fingerprint']=='one' for r in ledger)==1

def test_interrupted_checkpoint_transaction_rolls_back(tmp_path):
    s,*_=setup(tmp_path,[job('one')]);prior=read_checkpoint(s.path);commit=s.store._commit
    s.store._commit=lambda:(_ for _ in ()).throw(KeyboardInterrupt())
    s.change('one',state='RUNNING')
    with pytest.raises(KeyboardInterrupt):s.save()
    assert read_checkpoint(s.path)['jobs']==prior['jobs']
    s.store._commit=commit;s.close()

@pytest.mark.parametrize('damage',['payload','database'])
def test_corrupt_or_truncated_checkpoint_blocks_false_success(tmp_path,damage):
    s,*_=setup(tmp_path,[job('one')]);s.run();s.close()
    if damage=='payload':
        with sqlite3.connect(database(s.path)) as con:con.execute("UPDATE jobs SET payload='{}'")
    else:
        path=database(s.path);path.write_bytes(path.read_bytes()[:100])
    with pytest.raises(ContractError):read_checkpoint(s.path)

def raw_client():
    value=Mock();value.chat.completions.create.return_value=SimpleNamespace(usage=None,model='MOCK_ONLY');return value

def test_attempt_reservation_is_durable_before_dispatch(tmp_path):
    raw=raw_client();client=BudgetedClient(raw,tmp_path/'attempts.jsonl','a'*64,3,2);persist=client.persist
    def stop(record):persist(record);raise KeyboardInterrupt
    client.persist=stop
    with pytest.raises(KeyboardInterrupt):invoke_worker('key',lambda _:client.create(model='A'),{})
    assert raw.chat.completions.create.call_count==0
    rows,rejects=read_jsonl(client.path);assert not rejects and rows[0]['status']=='STARTED_OUTCOME_UNKNOWN'
    resumed=BudgetedClient(raw,client.path,'a'*64,3,1)
    with pytest.raises(AttemptBudgetExceeded):invoke_worker('key',lambda _:resumed.create(model='A'),{})
    assert raw.chat.completions.create.call_count==0

def test_before_reservation_interruption_creates_no_attempt(tmp_path):
    from threading import Event
    from Scripts.execution_control import scope,ExecutionStopped
    raw=raw_client();client=BudgetedClient(raw,tmp_path/'attempts.jsonl','a'*64,3,2);stop=Event();stop.set()
    with scope(stop),pytest.raises(ExecutionStopped):client.create(model='A')
    assert not client.path.exists() and not client.rows and raw.chat.completions.create.call_count==0

@pytest.mark.parametrize('damage',['truncated','checksum','reordered'])
def test_bad_attempt_journal_never_appears_as_success(tmp_path,damage):
    raw=raw_client();client=BudgetedClient(raw,tmp_path/'attempts.jsonl','a'*64,3,2);client.create(model='A')
    path=client.journal.events;lines=path.read_bytes().splitlines(keepends=True)
    if damage=='truncated':path.write_bytes(b''.join(lines)+b'{"sequence":')
    elif damage=='checksum':path.write_bytes(b''.join(lines).replace(b'RESPONSE_RECEIVED',b'RESPONSE_FORGED__'))
    else:path.write_bytes(b''.join(reversed(lines)))
    with pytest.raises(ContractError):BudgetedClient(raw,client.path,'a'*64,3,2)
    assert raw.chat.completions.create.call_count==1

def test_failed_journal_write_blocks_additional_dispatches(tmp_path,monkeypatch):
    raw=raw_client();client=BudgetedClient(raw,tmp_path/'attempts.jsonl','a'*64,3,2)
    import Scripts.durable as durable
    monkeypatch.setattr(durable.os,'fsync',lambda fd:(_ for _ in ()).throw(OSError('SYNTHETIC_FSYNC_FAILURE')))
    with pytest.raises(OSError):client.create(model='A')
    with pytest.raises(ContractError):client.create(model='A')
    assert raw.chat.completions.create.call_count==0

def test_legacy_attempt_ledger_is_not_silently_migrated(tmp_path):
    path=tmp_path/'legacy.jsonl';atomic_jsonl(path,[dict(config_sha256='a'*64,attempt_number=1,logical_request_fingerprint='prior',status='RESPONSE_RECEIVED')]);raw=raw_client()
    client=BudgetedClient(raw,path,'a'*64,3,2);assert client.journal is None
    client.create(model='A');assert len(read_jsonl(path)[0])==2 and not path.with_name(path.name+'.events.jsonl').exists()

def test_wal_compaction_preserves_output_and_state(tmp_path):
    s,*_=setup(tmp_path,[job('one')]);s.run();before=read_checkpoint(s.path)
    assert s.store.compact()[0]==0
    assert read_checkpoint(s.path)['jobs']==before['jobs']

def test_compatibility_reader_does_not_cache_stale_journal_or_job_state(tmp_path):
    from backend.repository import Files
    raw=raw_client();client=BudgetedClient(raw,tmp_path/'provider_attempts.jsonl','a'*64,3,2);client.create(model='A');files=Files()
    assert len(files.read(client.path,True))==1
    client.create(model='B');assert len(files.read(client.path,True))==2
    s,*_=setup(tmp_path/'scheduler',[job('one')]);assert files.read(s.path)['counts']=={'PENDING':1}
    s.run();assert files.read(s.path)['counts']=={'SUCCEEDED':1}

def test_readiness_groups_do_not_hide_smaller_ready_request(tmp_path):
    clock=[0.];order=[];ledger=[]
    g=QuotaGovernor({'A':dict(rpm=6000,rpd=100,tpm=1000,tpd=100000)},clock=lambda:clock[0],sleep=lambda n:clock.__setitem__(0,clock[0]+n));g.state['A']['tokens']=200
    jobs=[job('large',cap=600),job('small',cap=1)]
    def prepare(j,values):return dict(logical_key=j['job_id'],params=dict(model='A',messages=[],max_completion_tokens=j['cap']))
    def execute(j,values,p):
        reserved=g.prepare(p['params']);g.finish('A',reserved,{'total_tokens':1});order.append(j['job_id']);ledger.append(dict(logical_request_fingerprint=j['job_id'],status='RESPONSE_RECEIVED'));return {'synthetic':True}
    s=Scheduler(tmp_path/'checkpoint.json',jobs,g,prepare,execute,ledger=lambda:ledger,total_limit=4);s.run()
    assert order==['small','large']

def test_valid_sql_rows_cannot_be_swapped_across_checkpoint_plan(tmp_path):
    s,*_=setup(tmp_path,[job('one')]);s.close()
    with sqlite3.connect(database(s.path)) as con:con.execute("UPDATE meta SET value='changed' WHERE key='plan_sha256'")
    with pytest.raises(ContractError,match='identity'):read_checkpoint(s.path)
