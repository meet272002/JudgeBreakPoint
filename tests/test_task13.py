"""Offline narrow recovery and scientific eligibility; never external dispatch."""
from pathlib import Path
from types import SimpleNamespace as N
import json
import pytest
from Scripts import recover_controlled as r
from Scripts.common import ROOT,atomic_jsonl,read_jsonl,ContractError


def test_allowlist_is_exactly_twelve_never_dispatched_keys():
    config,history,jobs,unknown=r.plan()
    dispatched={x['logical_request_fingerprint'] for x in history}
    assert len(jobs)==12 and not set(jobs)&dispatched and not set(jobs)&unknown
    assert len(history)==210 and len(unknown)==1
    assert all(not x['job']['dependencies'] for x in jobs.values())


@pytest.fixture
def setup_recovery(tmp_path,monkeypatch):
    from Scripts import quota
    monkeypatch.setattr(r,'OUT',tmp_path/'run');monkeypatch.setattr(r,'DOC',tmp_path/'docs')
    monkeypatch.setattr(r,'live_gate',lambda *args:None)
    atomic_jsonl(r.DOC/'PROVIDER_PREFLIGHT.json',[dict(http_status=200,required_models={'mock':dict(listed=True,active=True)})])
    account=tmp_path/'account.json'
    # Verified production bounds; only the clock/client are mocked.
    atomic_jsonl(account,[dict(limits={m:dict(rpm=30,rpd=1000,tpm=8000,tpd=200000) for m in ['openai/gpt-oss-120b','qwen/qwen3.8-27b']},used_before_run={})])
    actual=quota.QuotaGovernor;clock=[0.]
    def sleep(n):clock[0]+=n
    monkeypatch.setattr(quota,'QuotaGovernor',lambda limits,ledger,used:actual(limits,ledger,used,clock=lambda:clock[0],sleep=sleep))
    return account


def mock_client(calls,fail=False):
    def create(**params):
        calls.append(params)
        if fail:raise ConnectionError('Mock only')
        value=dict(correctness_score=.5,relevance_score=.5,completeness_score=.5,grounding_score=.5,overall_score=.5,
            verdict='partially_correct',reason='Mock only',reference_conflict_detected=False)
        response=N(choices=[N(message=N(content=json.dumps(value)),finish_reason='stop')],
            usage=N(model_dump=lambda:dict(prompt_tokens=50,completion_tokens=50,total_tokens=100)),model=params['model'])
        return N(headers={},parse=lambda:response)
    return N(with_raw_response=N(chat=N(completions=N(create=create))))


def test_preserves_unknown_prefix_and_budget_and_reuses_successes(setup_recovery):
    calls=[];client=mock_client(calls)
    result=r.recover(setup_recovery,True,client)
    assert len(calls)==12 and result['cumulative_attempts']==222 and result['total_judge_evaluations']==217
    inherited=read_jsonl(r.SOURCE/'provider_attempts.jsonl')[0];current=read_jsonl(r.OUT/'provider_attempts.jsonl')[0]
    assert current[:210]==inherited and sum('UNKNOWN' in x['status'] for x in current)==1
    assert all(x['logical_request_fingerprint'] in result['allowed_jobs'] for x in current[210:])
    again=r.recover(setup_recovery,True,client)
    assert len(calls)==12 and again['new_attempts_this_invocation']==0


def test_new_unknown_stops_slice_and_never_retries(setup_recovery):
    calls=[]
    result=r.recover(setup_recovery,True,mock_client(calls,fail=True))
    assert len(calls)==1 and result['cumulative_attempts']==211
    with pytest.raises(ContractError,match='new unresolved'):r.recover(setup_recovery,True,mock_client(calls))
    assert len(calls)==1


def test_blinded_packet_preserves_133_identities_and_all_scores_blank(tmp_path,monkeypatch):
    from Scripts import task13_research as science
    monkeypatch.setattr(science,'DOC',tmp_path/'docs')
    report=science.review_package()
    assert report['total_items']==133 and report['controlled_identities']==109 and report['genuine_completed_annotations']==0
    folder=science.DOC/'human_review/reviewers'
    for name in ['REVIEWER_1','REVIEWER_2','ADJUDICATION']:
        rows,bad=read_jsonl(folder/(name+'.jsonl'));assert len(rows)==133 and not bad
        assert len({r['blind_id'] for r in rows})==133
        for row in rows:
            assert not {'judge_model','candidate_model','controlled_category','judge_score','cosine_similarity'}&set(row)
            assert all(v is None for k,v in row.items() if k not in {'blind_id','narrative','question','draft_reference','answer'})
        html=(folder/(name+'.html')).read_text()
        assert 'openai/gpt-oss' not in html and 'qwen/qwen' not in html


def test_threshold_boundary_and_family_dependence_are_explicit():
    from Scripts.task13_research import rates
    rows=[dict(source_group_id='one',absolute_disagreement=.2),dict(source_group_id='one',absolute_disagreement=.3)]
    result=rates(rows,lambda r:r['absolute_disagreement']>.2)
    assert result['count']==1 and result['rate']==.5 and result['family_ci95'] is None


def test_original_guard_and_historical_unknown_still_preserved():
    from Scripts.controlled_experiment import OUT
    rows,_=read_jsonl(OUT/'provider_attempts.jsonl')
    assert len(rows)==210 and sum('UNKNOWN' in r['status'] for r in rows)==1
