"""Mock providers and deterministic clocks only. No live failure injection."""
from pathlib import Path
import json
import pytest
from Scripts.common import ContractError,atomic_jsonl,read_jsonl
from Scripts.scheduling import Scheduler,status
from Scripts.quota import QuotaGovernor,LocalValidationError
from Scripts.attempt_budget import BudgetedClient,AttemptBudgetExceeded,invoke_worker


def setup(tmp_path,jobs,fail=None,limit=20,limits=None):
    clock=[0.];ledger=[];order=[]
    def sleep(n):clock[0]+=n
    governor=QuotaGovernor(limits or {m:dict(rpm=60,tpm=10000,rpd=100,tpd=100000) for m in ('A','B')},clock=lambda:clock[0],sleep=sleep)
    def prepare(job,values):return dict(logical_key=job['job_id'],params=dict(model=job['model'],messages=[],max_completion_tokens=1))
    def execute(job,values,p):
        if fail and fail(job,ledger)=='BEFORE':raise KeyboardInterrupt
        governor.prepare(p['params']);r=dict(logical_request_fingerprint=job['job_id'],status='STARTED_OUTCOME_UNKNOWN');ledger.append(r);order.append(job['job_id'])
        outcome=fail(job,ledger) if fail else None
        if outcome=='UNKNOWN':raise KeyboardInterrupt
        if outcome=='FAIL':r['status']='REQUEST_FAILED';raise RuntimeError('MOCK_FAILURE')
        r['status']='RESPONSE_RECEIVED';clock[0]+=1;return dict(value=job['job_id'])
    scheduler=Scheduler(tmp_path/'checkpoint.json',jobs,governor,prepare,execute,ledger=lambda:ledger,total_limit=limit)
    return scheduler,governor,clock,ledger,order,prepare,execute


def job(key,model='A',deps=(),**extra):return dict(job_id=key,model=model,dependencies=list(deps),max_attempts=2,**extra)


def test_ready_other_model_runs_during_cooldown(tmp_path):
    s,g,t,ledger,order,_,_=setup(tmp_path,[job('blocked'),job('ready','B')]);g.state['A']['cooldown']=10
    s.run();assert order==['ready','blocked'] and t[0]==11 and s.wait_seconds==9


def test_shared_model_roles_share_readiness(tmp_path):
    s,g,t,ledger,order,_,_=setup(tmp_path,[job('candidate'),job('judge',deps=['candidate'])]);g.limits['A']['rpm']=6
    s.run();assert order==['candidate','judge'] and t[0]>=11


def test_dependency_failure_remains_blocked(tmp_path):
    s,g,t,ledger,order,_,_=setup(tmp_path,[job('parent'),job('child','B',['parent'])],fail=lambda j,l:'FAIL')
    s.run();assert s.rows['parent']['state']=='EXHAUSTED' and s.rows['child']['state']=='BLOCKED_DEPENDENCY' and len(ledger)==2


def test_before_dispatch_interruption_does_not_consume_attempt(tmp_path):
    s,g,t,ledger,order,prepare,_=setup(tmp_path,[job('one')],fail=lambda j,l:'BEFORE')
    with pytest.raises(KeyboardInterrupt):s.run()
    assert not ledger and s.rows['one']['state']=='READY'


def test_after_dispatch_unknown_is_not_success_or_auto_retry(tmp_path):
    s,g,t,ledger,order,prepare,execute=setup(tmp_path,[job('one'),job('dependent','B',['one'])],fail=lambda j,l:'UNKNOWN')
    with pytest.raises(KeyboardInterrupt):s.run()
    resumed=Scheduler(s.path,list(s.jobs.values()),g,prepare,execute,ledger=lambda:ledger,total_limit=20)
    resumed.run();assert len(ledger)==1 and resumed.rows['one']['state']=='UNKNOWN_OUTCOME' and resumed.rows['dependent']['state']=='BLOCKED_DEPENDENCY'


def test_partial_success_resume_prevents_duplicate_dispatch(tmp_path):
    s,g,t,ledger,order,prepare,execute=setup(tmp_path,[job('one'),job('two','B')]);s.run()
    resumed=Scheduler(s.path,list(s.jobs.values()),g,prepare,lambda *a:pytest.fail('duplicate dispatch'),ledger=lambda:ledger)
    resumed.run();assert len(ledger)==2 and status(s.path)['completed']==2


def test_resume_after_partial_interruption_preserves_success(tmp_path):
    jobs=[job('one'),job('two','B')]
    s,g,t,ledger,order,prepare,_=setup(tmp_path,jobs,fail=lambda j,l:'BEFORE' if j['job_id']=='two' else None)
    with pytest.raises(KeyboardInterrupt):s.run()
    assert list(s.results)==['one'] and len(ledger)==1
    def finish(j,values,p):
        ledger.append(dict(logical_request_fingerprint=j['job_id'],status='RESPONSE_RECEIVED'));return {'value':j['job_id']}
    resumed=Scheduler(s.path,jobs,g,prepare,finish,ledger=lambda:ledger);resumed.run()
    assert len(ledger)==2 and status(s.path)['completed']==2


def test_tampered_success_result_is_rejected_without_regeneration(tmp_path):
    s,g,t,ledger,order,prepare,execute=setup(tmp_path,[job('one')]);s.run()
    path=next((tmp_path/'job_results').glob('*.json'));value=json.loads(path.read_text());value['value']={'value':'CHANGED'};path.write_text(json.dumps(value))
    with pytest.raises(ContractError):Scheduler(s.path,[job('one')],g,prepare,execute,ledger=lambda:ledger)
    assert len(ledger)==1


@pytest.mark.parametrize('changed_field',['definition','model'])
def test_stale_inputs_invalidate_only_affected_descendants(tmp_path,changed_field):
    jobs=[job('parent',definition={'prompt':'old'}),job('child','B',['parent']),job('unaffected','B')]
    s,g,t,ledger,order,prepare,execute=setup(tmp_path,jobs);s.run()
    changed=[dict(jobs[0],**({'definition':{'prompt':'new'}} if changed_field=='definition' else {'model':'B'})),*jobs[1:]]
    resumed=Scheduler(s.path,changed,g,prepare,execute,ledger=lambda:ledger)
    assert resumed.rows['parent']['state']=='PENDING' and resumed.rows['child']['state']=='PENDING' and resumed.rows['unaffected']['state']=='SUCCEEDED'


def test_global_ceiling_blocks_dependent_without_extra_dispatch(tmp_path):
    s,g,t,ledger,order,_,_=setup(tmp_path,[job('one'),job('two','B'),job('three','B',['two'])],limit=1)
    s.run();assert len(ledger)==1 and s.rows['two']['state']=='EXHAUSTED' and s.rows['three']['state']=='BLOCKED_DEPENDENCY'


def test_daily_exhaustion_stops_locally(tmp_path):
    limits={m:dict(rpm=60,tpm=10000,rpd=1,tpd=100000) for m in ('A','B')}
    s,g,t,ledger,order,_,_=setup(tmp_path,[job('one'),job('two')],limits=limits);s.run()
    assert len(ledger)==1 and s.rows['two']['reason']=='DAILY_QUOTA'


def test_lower_effective_rate_is_evidence_bound_and_temporary(tmp_path):
    s,g,t,ledger,order,_,_=setup(tmp_path,[job('one')]);g.observe_limit('A','TPM',{'Limit':1000,'Requested':300},ttl=20)
    assert g.ready_in(dict(model='A',messages=[],max_completion_tokens=1))==18
    t[0]=21;r=g.prepare(dict(model='A',messages=[],max_completion_tokens=1))
    assert g.state['A']['next_request']==22


def test_recovery_allowance_is_scoped_and_keeps_historical_attempts(tmp_path,mock_client):
    historical=tmp_path/'historical.jsonl';atomic_jsonl(historical,[dict(logical_request_fingerprint='TARGET',attempt_number=1),dict(logical_request_fingerprint='TARGET',attempt_number=2)])
    original=historical.read_bytes();client=BudgetedClient(mock_client,tmp_path/'additional.jsonl','a'*64,6,2,allowed_jobs={'TARGET'})
    with pytest.raises(LocalValidationError):invoke_worker('OTHER',lambda _:client.chat.completions.create(model='A'),{})
    for _ in range(2):invoke_worker('TARGET',lambda _:client.chat.completions.create(model='A'),{})
    with pytest.raises(AttemptBudgetExceeded):invoke_worker('TARGET',lambda _:client.chat.completions.create(model='A'),{})
    assert historical.read_bytes()==original and mock_client.chat.completions.create.call_count==2


def test_transport_timeout_is_unknown_and_not_automatically_retried(tmp_path,mock_client):
    from Scripts.api import call
    from Scripts.attempt_budget import UnknownProviderOutcome
    mock_client.chat.completions.create.side_effect=TimeoutError('MOCK_TRANSPORT_TIMEOUT')
    client=BudgetedClient(mock_client,tmp_path/'dispatch.jsonl','a'*64,6,2)
    with pytest.raises(UnknownProviderOutcome):call(client,{'model':'A'},str,attempts=2,sleep=lambda _:pytest.fail('unknown outcome retried'))
    assert len(client.rows)==1 and client.rows[0]['status']=='REQUEST_OUTCOME_UNKNOWN' and mock_client.chat.completions.create.call_count==1


def test_cycles_and_duplicate_plans_are_rejected(tmp_path):
    with pytest.raises(ContractError):setup(tmp_path,[job('a',deps=['b']),job('b',deps=['a'])])
    with pytest.raises(ContractError):setup(tmp_path,[job('a'),job('a')])


def test_corrupt_checkpoint_state_fails_closed(tmp_path):
    s,g,t,ledger,order,prepare,execute=setup(tmp_path,[job('one')]);checkpoint=json.loads(s.path.read_text());checkpoint['jobs'][0]['state']='CORRUPTED';s.path.write_text(json.dumps(checkpoint))
    with pytest.raises(ContractError):Scheduler(s.path,[job('one')],g,prepare,execute,ledger=lambda:ledger)
    assert not ledger


def test_simulated_benchmark_is_identical_work_and_not_live(tmp_path):
    from Scripts.scheduler_benchmark import benchmark
    result=benchmark(tmp_path/'sim');old=result['results']['blocking_fifo'];new=result['results']['ready_selection']
    assert old['completed_jobs']==new['completed_jobs']==16 and old['retried_jobs']==new['retried_jobs']==1
    assert new['simulated_completion_seconds']<old['simulated_completion_seconds']
    assert new['duplicate_successful_jobs']==old['duplicate_successful_jobs']==0 and 'NOT LIVE' in result['label']
