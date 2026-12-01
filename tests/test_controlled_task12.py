"""Controlled inputs remain distinguishable and cannot bypass scientific guards."""
from copy import deepcopy
import json
import pytest
from Scripts import controlled_experiment as c
from Scripts.common import ROOT,ContractError,read_jsonl,result_contract
from Scripts.identity import base_result,fingerprint,judge_identity
from Scripts.dataset.schema import metadata_hash,metadata_contract


@pytest.fixture
def sources():
    return (read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0],
            read_jsonl(ROOT/'benchmarks/authored_v1/controlled_responses/author_key.jsonl')[0])


def adapted(sources):
    cases,variants=sources
    case=deepcopy(next(x for x in cases if x['case_id']==variants[0]['case_id']))
    case.update(experiment_mode='EXPLORATORY_UNREVIEWED',execution_mode='LIVE',human_correctness_labels='UNAVAILABLE')
    return case,c.import_answer(case,variants[0])


def test_all_109_drafts_validate_without_human_labels(sources):
    good,bad=c.validate_sources(*sources)
    assert len(good)==109 and not bad
    assert len({x['case_id'] for x in good})==12
    assert len({(x['case_id'],x['response_sha256']) for x in good})==108
    assert all(x['correctness_validated'] is False for x in good)


@pytest.mark.parametrize('field,value',[('response_sha256','0'*64),('context_fingerprint','0'*64),
 ('reference_answer_sha256','0'*64),('source_kind','observed_model_response'),
 ('correctness_validated',True),('variant_category','invented_category')])
def test_excludes_stale_or_forged_variants(sources,field,value):
    cases,variants=deepcopy(sources);variants[0][field]=value
    good,bad=c.validate_sources(cases,variants)
    assert len(good)==108 and len(bad)==1


def test_import_is_explicitly_not_generated_and_metadata_propagates(sources):
    case,row=adapted(sources)
    result_contract(row,'candidate')
    assert row['hosted_candidate_completion_generated'] is False
    assert row['source_kind']=='ai_assisted_authored'
    assert row['response_source_kind']=='constructed_challenge_response'
    downstream=base_result(case,row)
    assert downstream['controlled_variant_id']==row['controlled_variant_id']
    assert downstream['analysis_metadata_sha256']==metadata_hash(downstream)


def test_variant_tampering_rejected_even_if_metadata_hash_refreshed(sources):
    _,row=adapted(sources);row['controlled_variant_id']='forged'
    row['analysis_metadata_sha256']=metadata_hash(row)
    with pytest.raises(ContractError,match='source binding'):result_contract(row,'candidate')


def test_raw_constructed_response_still_rejected(sources):
    with pytest.raises(ContractError,match='separate challenge adapter'):metadata_contract(sources[1][0])


def test_no_identity_collision_for_duplicate_text_categories(sources):
    cases,variants=sources
    from collections import Counter
    counts=Counter((v['case_id'],v['response_sha256']) for v in variants)
    identity=next(key for key,n in counts.items() if n==2)
    dupe=[v for v in variants if (v['case_id'],v['response_sha256'])==identity]
    assert len(dupe)==2
    case=deepcopy(next(x for x in cases if x['case_id']==dupe[0]['case_id']))
    case.update(experiment_mode='EXPLORATORY_UNREVIEWED',human_correctness_labels='UNAVAILABLE')
    a,b=[c.import_answer(case,v) for v in dupe]
    assert a['candidate_response_sha256']==b['candidate_response_sha256']
    assert a['request_fingerprint']!=b['request_fingerprint']


def test_prepare_does_not_dispatch_or_rewrite_frozen_inputs(tmp_path,monkeypatch):
    monkeypatch.setattr(c,'OUT',tmp_path/'run');monkeypatch.setattr(c,'DOC',tmp_path/'docs')
    config,report=c.prepare();again,_=c.prepare()
    assert config==again and config['candidate_generation_calls']==config['reference_generation_calls']==0
    assert report['smoke_variants']==12 and len(config['judge_profiles'])==2
    assert config['provider_attempt_budget']==436


def test_authorization_fails_closed_without_current_free_confirmation():
    from Scripts.common import utc_now
    with pytest.raises(ContractError,match='free-only'):
        c.live_gate({},dict(checked_at_utc=utc_now(),source='unverified'))


def test_family_uncertainty_does_not_treat_repeated_rows_as_new_families():
    from Scripts.analyze_controlled import interval
    assert interval([dict(source_group_id='one',score=1)]*20,'score') is None
    ci=interval([dict(source_group_id='a',score=0)]*10+[dict(source_group_id='b',score=1)]*10,'score')
    assert ci==[0,1]


def test_controlled_registration_is_read_only_and_rejects_forged_metadata(tmp_path,monkeypatch):
    from backend.repository import Repository,ApiError,Files
    from backend import repository
    from Scripts.common import atomic_jsonl
    monkeypatch.setattr(repository,'ROOT',tmp_path)
    repo=object.__new__(Repository);repo.files=Files()
    assert repo.registered_run('task12') is None
    path=tmp_path/'experiment_runs/task12_controlled_v1/registration.json'
    meta=dict(experiment_id='task12',experiment_kind=c.KIND,read_only=True,canonical=False,provider='GROQ',status='COMPLETED')
    atomic_jsonl(path,[dict(schema='jbp-controlled-registration-v1',metadata=meta)])
    assert repo.registered_run('task12')==path.parent
    meta['canonical']=True
    atomic_jsonl(path,[dict(schema='jbp-controlled-registration-v1',metadata=meta)])
    with pytest.raises(ApiError,match='Invalid controlled'):repo.registered_run('task12')


def test_durable_smoke_expansion_and_completed_resume_dispatch_nothing(tmp_path,monkeypatch):
    """Mock-only temporary results; never research artifacts or a provider call."""
    from types import SimpleNamespace as N
    from Scripts.common import atomic_jsonl
    from Scripts import quota
    monkeypatch.setattr(c,'OUT',tmp_path/'run');monkeypatch.setattr(c,'DOC',tmp_path/'docs')
    monkeypatch.setattr(c,'live_gate',lambda *args:None)
    clock=[0.]
    actual=quota.QuotaGovernor
    def sleep(n):clock[0]+=n
    monkeypatch.setattr(quota,'QuotaGovernor',lambda limits,ledger,used:actual(limits,ledger,used,clock=lambda:clock[0],sleep=sleep))
    models=['openai/gpt-oss-120b','qwen/qwen3.8-27b']
    account=tmp_path/'account.json'
    atomic_jsonl(account,[dict(limits={m:dict(rpm=100000,rpd=100000,tpm=1000000,tpd=1000000000) for m in models},used_before_run={})])
    score=dict(correctness_score=.5,relevance_score=.5,completeness_score=.5,grounding_score=.5,overall_score=.5,
        verdict='partially_correct',reason='Mock test response only',reference_conflict_detected=False)
    calls=[]
    def create(**params):
        calls.append(params)
        response=N(choices=[N(message=N(content=json.dumps(score)),finish_reason='stop')],
            usage=N(model_dump=lambda:dict(prompt_tokens=50,completion_tokens=50,total_tokens=100)),model=params['model'])
        return N(headers={},parse=lambda:response)
    client=N(with_raw_response=N(chat=N(completions=N(create=create))))
    smoke=c.run_live(account,smoke=True,client=client)
    assert smoke['status']=='COMPLETED' and len(calls)==24
    full=c.run_live(account,client=client)
    assert full['status']=='COMPLETED' and len(calls)==218 and full['new_provider_attempts']==194
    again=c.run_live(account,client=client)
    assert again['new_provider_attempts']==0 and len(calls)==218
