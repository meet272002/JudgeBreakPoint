"""Software-only TASK04A safety checks. All review IDs and API responses here are test controls."""
import csv,json
from pathlib import Path
from unittest.mock import Mock
import pytest
from Scripts.common import ROOT,ContractError,read_jsonl,atomic_jsonl
from Scripts.identity import fingerprint
from Scripts.dataset.manifest import freeze,verify_membership
from Scripts.dataset.annotation import review_contract,agreement
from Scripts.attempt_budget import BudgetedClient,AttemptBudgetExceeded,invoke_worker


def test_five_draft_packet_binds_exact_inputs_without_human_claims():
    folder=ROOT/'docs/task04a/review_package'
    cases,rejects=read_jsonl(folder/'selected_drafts.jsonl');manifest=read_jsonl(folder/'review_content_manifest.json')[0][0]
    parent={r['case_id']:r for r in read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0]}
    assert not rejects and len(cases)==len({r['source_group_id'] for r in cases})==5
    assert len({r['domain'] for r in cases})==len({r['proposed_reasoning_type'] for r in cases})==5
    for case in cases:
        verify_membership(case,manifest)
        assert case['dataset_partition']==parent[case['case_id']]['dataset_partition']
        assert case['narrative']==parent[case['case_id']]['narrative'] and case['labels_validated'] is False
    core=manifest['core'];rebuilt=freeze(cases,dict(dataset=core['dataset'],revision=core['dataset_revision']),core['sampling'],core['preprocessing'])
    assert rebuilt['dataset_manifest_id']==manifest['dataset_manifest_id']
    assert manifest['actual_review_count']==0 and 'NOT_ACCEPTED' in manifest['review_status']
    for role in ('reviewer_A','reviewer_B','adjudication'):
        with (folder/(role+'.csv')).open(encoding='utf-8',newline='') as stream:rows=list(csv.DictReader(stream))
        assert len(rows)==5 and all(not r['reviewer_id'] and not r['reviewed_at_utc'] and not r['decision'] for r in rows)


def test_correction_cannot_be_approved_under_old_reference_hash():
    with (ROOT/'docs/task04a/review_package/reviewer_A.csv').open(encoding='utf-8',newline='') as stream:row=next(csv.DictReader(stream))
    row.update(reviewer_id='TEST_ONLY_REVIEWER',reviewed_at_utc='2026-01-01T00:00:00+00:00',suitability='SUITABLE',privacy_review_status='APPROVED',
        domain='technology',primary_reasoning_type='causal_reasoning',secondary_reasoning_types=[],difficulty_level=2,evidence_sufficiency='SUFFICIENT',
        grounding_status='SUPPORTED',rationale='TEST CONTROL ONLY',approval_status='APPROVED',synthetic=False,decision='ACCEPT',
        question_answerable='YES',reference_complete='YES',unsupported_claims_present='NO',proposed_difficulty_reasonable='YES',safe_for_external_api='YES')
    review_contract(row)
    row['suggested_reference_correction']='TEST CORRECTION REQUIRES NEW BINDING'
    with pytest.raises(ContractError):review_contract(row)
    row.update(decision='REVISE',approval_status='NEEDS_REVIEW',difficulty_level=None,primary_reasoning_type='unknown')
    review_contract(row)
    other=dict(row,reviewer_id='TEST_OTHER_REVIEWER')
    assert agreement([row,other],'difficulty_level',True)['n_pairs']==0


def test_global_attempt_limit_survives_resume_and_separate_roles(tmp_path,mock_client):
    path=tmp_path/'attempts.jsonl'
    client=BudgetedClient(mock_client,path,'a'*64,3,2)
    for model in ('TEST_CANDIDATE','TEST_CANDIDATE','TEST_JUDGE'):client.chat.completions.create(model=model,messages=[dict(role='user',content='TEST ONLY')])
    with pytest.raises(AttemptBudgetExceeded):client.chat.completions.create(model='TEST_EXTRA')
    resumed=BudgetedClient(mock_client,path,'a'*64,3,2)
    with pytest.raises(AttemptBudgetExceeded):resumed.chat.completions.create(model='TEST_EXTRA')
    assert mock_client.chat.completions.create.call_count==3 and len(read_jsonl(path)[0])==3
    with pytest.raises(ContractError):BudgetedClient(mock_client,path,'b'*64,3,2)


def test_uncertain_interrupted_attempt_consumes_retry_allowance(tmp_path,mock_client):
    path=tmp_path/'attempts.jsonl';mock_client.chat.completions.create.side_effect=KeyboardInterrupt
    client=BudgetedClient(mock_client,path,'a'*64,40,1)
    with pytest.raises(KeyboardInterrupt):client.chat.completions.create(model='TEST',messages=[])
    rows=read_jsonl(path)[0];assert rows[0]['status']=='INTERRUPTED_OUTCOME_UNKNOWN'
    resumed=BudgetedClient(mock_client,path,'a'*64,40,1)
    with pytest.raises(AttemptBudgetExceeded):resumed.chat.completions.create(model='TEST',messages=[])
    assert mock_client.chat.completions.create.call_count==1


def test_identical_wire_judge_inputs_keep_distinct_logical_job_allowances(tmp_path,mock_client):
    client=BudgetedClient(mock_client,tmp_path/'attempts.jsonl','a'*64,4,1)
    work=lambda base:client.chat.completions.create(model='TEST_JUDGE',messages=[dict(role='user',content='IDENTICAL TEST INPUT')])
    invoke_worker('b'*64,work,{})
    invoke_worker('c'*64,work,{})
    assert mock_client.chat.completions.create.call_count==2
    with pytest.raises(AttemptBudgetExceeded):invoke_worker('b'*64,work,{})


def test_budget_exhaustion_is_not_retried_and_success_cache_survives(case,tmp_path,mock_client):
    from Scripts import run_models
    cases=tmp_path/'cases.jsonl';output=tmp_path/'candidate.jsonl'
    atomic_jsonl(cases,[case,dict(case,case_id='SYNTHETIC_SECOND',narrative='SYNTHETIC changed narrative')])
    args=run_models.parse_args(['--input',str(cases),'--output',str(output),'--models','gpt_oss_20b','--max-attempts','2'])
    ledger=tmp_path/'provider_attempts.jsonl';client=BudgetedClient(mock_client,ledger,'a'*64,1,2)
    with pytest.raises(AttemptBudgetExceeded):run_models.run(args,client)
    assert not output.exists() and mock_client.chat.completions.create.call_count==1
    cached=read_jsonl(Path(str(output)+'.attempts.jsonl'))[0]
    assert sum(r['status']=='success' for r in cached)==1
    with pytest.raises(AttemptBudgetExceeded):run_models.run(args,BudgetedClient(mock_client,ledger,'a'*64,1,2))
    assert mock_client.chat.completions.create.call_count==1


def test_task04a_contract_and_missing_review_gate(tmp_path):
    from Scripts.experiment_preflight import inspect,runtime_contract
    from Scripts.run_experiment import execute
    path=ROOT/'config/experiments/task04a_smoke_v1.json';config=json.loads(path.read_text())
    report=inspect(path,credential_present=False)
    assert report['status']=='BLOCKED'
    checks={r['check']:r['status'] for r in report['checks']}
    assert checks['task04a_exact_smoke_matrix']==checks['approved_runtime_contract']=='PASS'
    assert checks['accepted_five_case_snapshot']==checks['independent_annotation_coverage']=='BLOCKED'
    assert config['runtime_contract_sha256']==runtime_contract(config)
    with pytest.raises(ContractError):execute(path,True)
    assert not (ROOT/'experiment_runs/task04a_smoke_v1').exists()
    config['provider_attempt_budget']=41;p=tmp_path/'wrong_plan.json';p.write_text(json.dumps(config))
    assert next(r['status'] for r in inspect(p,credential_present=False)['checks'] if r['check']=='task04a_exact_smoke_matrix')=='BLOCKED'


def test_resume_refuses_changed_input_or_config(tmp_path,monkeypatch):
    from Scripts import experiment_preflight as pf
    config=json.loads((ROOT/'config/experiments/task04a_smoke_v1.json').read_text())
    output=tmp_path/'experiment_runs/smoke';output.mkdir(parents=True)
    cases=tmp_path/'cases.jsonl';cases.write_text('TEST CONTENT')
    manifest=tmp_path/'manifest.json';manifest.write_text('{}')
    config.update(output_dir=str(output),cases=str(cases),dataset_manifest=str(manifest))
    context=dict(config_sha256=fingerprint(config),cases_sha256=pf.file_sha(cases),manifest_sha256=pf.file_sha(manifest))
    atomic_jsonl(output/'run_context.json',[context]);path=tmp_path/'config.json';path.write_text(json.dumps(config))
    monkeypatch.setattr(pf,'ROOT',tmp_path)
    # The test root only supplies the unchanged blocked policy; it does not grant permissions.
    policy=tmp_path/'config/dataset';policy.mkdir(parents=True);(policy/'source_policy.json').write_text('{"status":"BLOCKED"}')
    report=pf.inspect(path,credential_present=False,resume=True)
    assert next(r['status'] for r in report['checks'] if r['check']=='output_safety')=='PASS'
    cases.write_text('TEST CHANGED CONTENT')
    assert next(r['status'] for r in pf.inspect(path,credential_present=False,resume=True)['checks'] if r['check']=='output_safety')=='BLOCKED'
