"""Offline regression controls for confirmed TASK04A execution defects."""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from Scripts.common import ROOT,read_jsonl,ContractError
from Scripts.attempt_budget import BudgetedClient,AttemptBudgetExceeded
from Scripts.quota import QuotaGovernor,LocalValidationError,estimate_tokens,retry_after


def clocked(limits=None):
    ticks=[0.];waits=[]
    def sleep(n):ticks[0]+=n;waits.append(n)
    limits=limits or {'M':dict(rpm=30,rpd=1000,tpm=8000,tpd=200000)}
    return QuotaGovernor(limits,clock=lambda:ticks[0],sleep=sleep),ticks,waits


def request():return dict(model='M',messages=[dict(role='user',content='Narrative '*500)],max_completion_tokens=800)


def test_long_byte_length_is_not_token_ceiling():
    p=request();assert len(json.dumps(p).encode())>4096
    assert estimate_tokens(p)<4096
    governor,_,_=clocked();assert governor.prepare(p)['estimated_input_tokens']<4096


def test_local_validation_has_no_provider_reservation_or_retry(tmp_path,mock_client):
    from Scripts.api import call
    governor,_,_=clocked();path=tmp_path/'attempts.jsonl'
    client=BudgetedClient(mock_client,path,'a'*64,10,2,governor)
    with pytest.raises(LocalValidationError):call(client,dict(request(),model='UNAPPROVED'),str,attempts=2,sleep=lambda _:None)
    assert not path.exists() and mock_client.chat.completions.create.call_count==0
    rows=read_jsonl(path.with_suffix('.local_rejections.jsonl'))[0]
    assert len(rows)==1 and rows[0]['provider_dispatched'] is False


def test_daily_quota_stops_before_dispatch(tmp_path,mock_client):
    governor,_,_=clocked({'M':dict(rpm=30,rpd=1,tpm=8000,tpd=200000)})
    governor.prepare(request())
    client=BudgetedClient(mock_client,tmp_path/'a.jsonl','a'*64,600,2,governor)
    with pytest.raises(AttemptBudgetExceeded):client.chat.completions.create(**request())
    assert not client.path.exists()


def test_capacity_uses_actual_usage_and_rpm_without_fixed_minute_wait():
    governor,ticks,waits=clocked();p=request();reservation=governor.prepare(p)
    governor.finish('M',reservation,{'total_tokens':100})
    second=governor.prepare(p)
    assert 0<second['pacing_seconds']<3 and sum(waits)<3


def test_headers_tighten_capacity_and_retry_after():
    governor,ticks,waits=clocked();p=request();reservation=governor.prepare(p)
    governor.finish('M',reservation,{'total_tokens':100},{'x-ratelimit-remaining-tokens':'0','retry-after':'10'})
    governor.prepare(p)
    assert sum(waits)>=10 and all(w<=30 for w in waits)
    assert retry_after('5')==5 and retry_after('not-a-date')==0


def test_resume_unknown_dispatch_retains_daily_and_global_budget(tmp_path,mock_client):
    path=tmp_path/'a.jsonl';client=BudgetedClient(mock_client,path,'a'*64,1,2)
    mock_client.chat.completions.create.side_effect=KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):client.chat.completions.create(**request())
    ledger=read_jsonl(path)[0];governor,_,_=clocked()
    resumed=QuotaGovernor(governor.limits,ledger,clock=lambda:0,sleep=lambda _:None)
    assert resumed.state['M']['requests']==1 and resumed.state['M']['daily_tokens']==8000
    with pytest.raises(AttemptBudgetExceeded):BudgetedClient(mock_client,path,'a'*64,1,2,resumed).chat.completions.create(**request())


def test_raw_response_usage_and_timing_are_durable(tmp_path):
    governor,_,_=clocked();sdk=Mock();result=SimpleNamespace(usage=SimpleNamespace(model_dump=lambda:{'total_tokens':150}))
    sdk.with_raw_response.chat.completions.create.return_value=SimpleNamespace(parse=lambda:result,headers={'x-ratelimit-remaining-tokens':'7000','Authorization':'MUST_NOT_PERSIST'})
    client=BudgetedClient(sdk,tmp_path/'a.jsonl','a'*64,2,1,governor)
    assert client.chat.completions.create(**request()) is result
    row=read_jsonl(client.path)[0][0]
    assert row['token_usage']['total_tokens']==150 and row['pacing_seconds']==0 and row['wall_ms']>=0
    assert 'Authorization' not in row['rate_limit_headers']


def test_task04a_reuse_checks_full_request_identity(tmp_path):
    from Scripts.run_expanded import seed_reuse
    rows=read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0]
    for row in rows:
        row.update(experiment_mode='EXPLORATORY_UNREVIEWED',execution_mode='LIVE',experiment_id='TEST_REUSE_ONLY',human_correctness_labels='UNAVAILABLE')
    config=dict(reuse_run='experiment_runs/task04a_exploratory_v1',candidate_aliases=['gpt_oss_20b','qwen_3_8_27b'],embedding_model='sentence-transformers/all-mpnet-base-v2',embedding_revision='e8c3b32edf5434bc2275fc9bab85f82640a19130')
    seed_reuse(config,tmp_path,rows)
    assert read_jsonl(tmp_path/'reuse_manifest.json')[0][0]['avoided_completions']==20
    assert all(r['experiment_id']=='TEST_REUSE_ONLY' for r in read_jsonl(tmp_path/'candidate.jsonl')[0])
    config['embedding_revision']='CHANGED_IDENTITY'
    with pytest.raises(ContractError):seed_reuse(config,tmp_path,rows)


def test_cross_judge_requires_identical_response_and_handles_saturation():
    from Scripts.analysis.cross_judge import compare
    row=dict(case_fingerprint='a'*64,candidate_request_fingerprint='b'*64,candidate_response_sha256='c'*64,reference_answer_sha256='d'*64,similarity_request_fingerprint='e'*64,judge_score=1.,judge_model='TEST',raw_cosine_similarity=.4,normalized_similarity=.7,absolute_disagreement=.3,signed_disagreement=.3)
    summary,pairs=compare([row],[dict(row,judge_model='TEST_OTHER')])
    assert summary['n_matched_responses']==1 and summary['pearson'] is None and summary['mean_absolute_score_difference']==0
    with pytest.raises(ContractError):compare([row],[dict(row,candidate_response_sha256='f'*64)])


def test_real_429_waits_for_reported_token_reset():
    from Scripts.quota import reset_seconds
    governor,ticks,waits=clocked();p=request();reservation=governor.prepare(p)
    governor.finish('M',reservation,headers={'retry-after':'2','x-ratelimit-reset-tokens':'59.16s'},rate_limited=True)
    governor.prepare(p)
    assert sum(waits)>=59.16 and reset_seconds('1m2.5s')==62.5


def test_exhausted_job_is_observable_without_redispatch(tmp_path):
    from Scripts.runtime import execute_jobs
    path=tmp_path/'results.jsonl';base=dict(request_fingerprint='a'*64,case_id='TEST_ONLY')
    def forbidden(_):raise AssertionError('exhausted job dispatched')
    for _ in range(2):assert execute_jobs([base],path,'candidate',forbidden,skip_exhausted=lambda _:True)==[]
    rows=read_jsonl(Path(str(path)+'.exhausted.jsonl'))[0]
    assert len(rows)==1 and rows[0]['status']=='RETRY_LIMIT_EXHAUSTED' and rows[0]['provider_dispatched'] is False
