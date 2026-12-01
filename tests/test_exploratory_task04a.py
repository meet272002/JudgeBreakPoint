"""Offline controls only. Test responses/figures are never experimental evidence."""
import hashlib
import json
from datetime import datetime,timezone
from pathlib import Path
import pytest
from Scripts.common import ROOT,ContractError
from Scripts.exploratory import MODE,SCIENTIFIC,authorized,result_mode

PLAN=ROOT/'config/experiments/task04a_exploratory_v1.json'


def test_exploratory_plan_defers_only_human_review():
    from Scripts.experiment_preflight import inspect
    report=inspect(PLAN,credential_present=False)
    checks={r['check']:r['status'] for r in report['checks']}
    assert report['experiment_mode']==MODE and report['status']=='BLOCKED'
    assert checks['unreviewed_authored_integrity']==checks['usage_authorization']==checks['owner_run_authorization']=='PASS'
    assert checks['source_policy']==checks['approved_runtime_contract']=='PASS'
    assert 'independent_annotation_coverage' not in checks
    assert checks['credential_presence']=='BLOCKED'
    assert report['budget']['planned_completions']==20 and report['budget']['max_provider_attempts']==40


def test_scientific_mode_still_requires_independent_evidence():
    from Scripts.experiment_preflight import inspect
    report=inspect(ROOT/'config/experiments/task04a_smoke_v1.json',credential_present=False)
    assert report['experiment_mode']==SCIENTIFIC
    assert next(r for r in report['checks'] if r['check']=='independent_annotation_coverage')['status']=='BLOCKED'


def test_instruction_authority_binds_configuration_and_original_snapshot():
    config=json.loads(PLAN.read_text());record=json.loads((ROOT/config['owner_approval']).read_text())
    manifest_id=record['dataset_manifest_id']
    assert authorized(record,config,manifest_id)
    assert not authorized(record,dict(config,provider_attempt_budget=41),manifest_id)
    assert not authorized(record,config,'0'*64)
    assert not authorized(dict(record,instruction_sha256='0'*64),config,manifest_id)


def test_private_credential_ignores_process_environment(tmp_path,monkeypatch):
    from Scripts import api
    monkeypatch.setattr(api,'ROOT',tmp_path)
    monkeypatch.setenv('GROQ_API_KEY','gsk_'+'T'*25)
    with pytest.raises(ContractError):api.private_key()
    (tmp_path/'.env').write_text('GROQ_API_KEY=replace_with_your_own_key\n')
    with pytest.raises(ContractError):api.private_key()


def test_previously_exposed_and_example_keys_are_rejected(tmp_path,monkeypatch):
    from Scripts import api
    monkeypatch.setattr(api,'ROOT',tmp_path)
    key='gsk_'+'T'*25  # Test-only constructed value; no provider dispatch.
    (tmp_path/'.env').write_text('GROQ_API_KEY='+key+'\n')
    (tmp_path/'.env.example').write_text('GROQ_API_KEY='+key+'\n')
    with pytest.raises(ContractError):api.private_key()
    (tmp_path/'.env.example').write_text('GROQ_API_KEY=placeholder\n')
    path=tmp_path/'.local-tmp/security/retired_credential_fingerprints.json';path.parent.mkdir(parents=True)
    path.write_text(json.dumps({'sha256':[hashlib.sha256(key.encode()).hexdigest()]}))
    with pytest.raises(ContractError):api.private_key()


def test_paid_or_unknown_account_cannot_dispatch(tmp_path):
    from Scripts.experiment_preflight import inspect
    config=json.loads(PLAN.read_text())
    models=['openai/gpt-oss-20b','qwen/qwen3.8-27b','openai/gpt-oss-120b']
    account=dict(source='OWNER_APPROVED_ACCOUNT_VERIFICATION',checked_at_utc=datetime.now(timezone.utc).isoformat(),
        active_model_ids=models,quota_evidence_reference='TEST_ONLY_ACCOUNT',
        limits={m:dict(rpm=100,tpm=100000,rpd=1000,tpd=10000000) for m in models})
    path=tmp_path/'account.json';config['account_evidence']=str(path)
    plan=tmp_path/'plan.json';plan.write_text(json.dumps(config))
    for billing in ({},{'billing_mode':'PAID','paid_charges_enabled':True},{'billing_mode':'FREE_ONLY','paid_charges_enabled':False}):
        path.write_text(json.dumps(dict(account,**billing)))
        checks={r['check']:r['status'] for r in inspect(plan,credential_present=True)['checks']}
        assert checks['account_availability_and_quotas']=='PASS'
        assert checks['free_only_account']==('PASS' if billing.get('billing_mode')=='FREE_ONLY' else 'BLOCKED')
        # Edited configuration still cannot inherit the original owner binding.
        assert checks['owner_run_authorization']=='BLOCKED'


def test_modes_cannot_be_pooled_even_with_analysis_pooling_option():
    from Scripts.analysis.validation import validate_rows
    rows=[{'experiment_mode':MODE},{'experiment_mode':SCIENTIFIC}]
    with pytest.raises(ContractError):result_mode(rows)
    with pytest.raises(ContractError):validate_rows(rows)


def test_exploratory_metadata_propagates_without_human_labels():
    from Scripts.identity import base_result
    from Scripts.dataset.schema import metadata_contract
    row=json.loads((ROOT/'docs/task04a/review_package/selected_drafts.jsonl').read_text().splitlines()[0])
    row.update(experiment_mode=MODE,execution_mode='LIVE',human_correctness_labels='UNAVAILABLE')
    result=base_result(row)
    assert result['experiment_mode']==MODE and result['human_correctness_labels']=='UNAVAILABLE'
    assert result['labels_validated'] is False and result['reference_validation_status']=='DRAFT_UNVERIFIED'
    for changes in ({'execution_mode':'MOCK'},{'synthetic':True},{'labels_validated':True},{'reference_validation_status':'VERIFIED'}):
        with pytest.raises(ContractError):metadata_contract(dict(row,**changes))


def test_exploratory_breakpoint_disabled_despite_condition_claim():
    from Scripts.analysis.breakpoint import evaluate
    result=evaluate([{'experiment_mode':MODE}],{'status':'KNOWN','complete':True},
        {'field':'difficulty','order':[1,2],'validated':True,'definition':'TEST ONLY'})
    assert result['status']=='EXPLORATORY_UNREVIEWED_INELIGIBLE' and result['crossing'] is None


def test_cached_results_cannot_change_modes_or_mock_provenance():
    from Scripts.dataset.schema import refresh_metadata
    with pytest.raises(ContractError):refresh_metadata({'experiment_mode':MODE},{'experiment_mode':SCIENTIFIC})
    with pytest.raises(ContractError):refresh_metadata({'synthetic':True},{'synthetic':False})
    with pytest.raises(ContractError):refresh_metadata({'execution_mode':'MOCK'},{'execution_mode':'LIVE'})


def test_upstream_mock_cannot_support_actual_merged_row():
    from Scripts.analysis.performance import enrich_and_verify
    fp='b'*64
    original=dict(status='success',request_fingerprint=fp,execution_mode='MOCK')
    with pytest.raises(ContractError):
        enrich_and_verify([{'candidate_request_fingerprint':fp,'execution_mode':'LIVE'}],{'candidate':[original]})


def test_exploratory_figure_label_is_distinct_from_mock(tmp_path,monkeypatch):
    from Scripts.analysis import visualization
    monkeypatch.setattr(visualization,'CATALOG',{'01_judge_raw':'TEST ONLY exploratory label'})
    row=dict(experiment_mode=MODE,experiment_id='TEST_ONLY',judge_configuration='TEST_JUDGE',
        embedding_configuration_id='TEST_ENCODER',case_fingerprint='a'*64,raw_cosine_similarity=.2,judge_score=.7)
    figures=visualization.figures([row],{},[],{}, {},[],tmp_path)
    assert figures[0]['experiment_mode']==MODE and figures[0]['exploratory_watermark'] is True
    assert figures[0]['synthetic_watermark'] is False
    assert 'UNREVIEWED REFERENCES; NO HUMAN H LABELS' in (tmp_path/'svg/01_judge_raw.svg').read_text()
