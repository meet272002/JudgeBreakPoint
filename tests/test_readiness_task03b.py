"""TASK03B software tests; no real human approvals, provider calls or downloads."""
from copy import deepcopy
import csv,json
from pathlib import Path
from types import SimpleNamespace
import pytest
from Scripts.common import ROOT,ContractError,atomic_jsonl,read_jsonl
from Scripts.dataset.manifest import freeze,verify_manifest,verify_membership,partition
from Scripts.dataset.schema import metadata_contract,provenance_kind
from Scripts.dataset.quality import assess_qa
from Scripts.dataset.annotation import export_template,import_reviews
from Scripts.dataset.privacy import screen
from Scripts.identity import fingerprint,case_identity,context_identity,text_hash
from Scripts.provider_capabilities import capabilities,judge_profile,validate_parameters
from Scripts.experiment_preflight import completion_budget,inspect
from Scripts.review_challenges import verify_variants,load_reviews,agreement
from docs.task03b.author_benchmark import make_cases,make_variants


def drafts():return read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0]
def manifest():return read_jsonl(ROOT/'benchmarks/authored_v1/dataset_manifest.json')[0][0]


def test_authored_inputs_are_not_fixtures_observations_or_reviews():
    rows=drafts();assert len(rows)==50 and len({r['source_group_id'] for r in rows})==25
    assert all(r['source_kind']=='ai_assisted_authored' and r['synthetic'] is False for r in rows)
    assert all(r['labels_validated'] is False and r['reference_validation_status']=='DRAFT_UNVERIFIED' for r in rows)
    assert all(assess_qa(r)['qa_quality_status']=='NEEDS_REVIEW' for r in rows)
    assert len({r['narrative'] for r in rows})==50 and len({r['question'] for r in rows})==50
    for row in rows:
        metadata_contract(row);verify_membership(row,manifest())
        assert not screen(row['narrative'])['exclusion_reasons']
        assert all(e.casefold() in row['narrative'].casefold() for e in row['supporting_evidence'])
    assert any(r['proposed_question_difficulty'] is None for r in rows)


@pytest.mark.parametrize('mutation',['empty','synthetic_mixed','source_kind_mixed','source_revision_mixed'])
def test_freeze_rejects_ambiguous_collections(mutation):
    cases=make_cases()[:2]
    if mutation=='empty':cases=[]
    if mutation=='synthetic_mixed':cases[0]['synthetic']=True
    if mutation=='source_kind_mixed':cases[0]['source_kind']='human_authored'
    if mutation=='source_revision_mixed':cases[0]['source_revision']='different-revision'
    with pytest.raises(ContractError):freeze(cases)


@pytest.mark.parametrize('field',['case_id','question','reference_answer','source_kind','source_dataset','source_revision'])
def test_membership_binds_ids_text_reference_and_provenance(field):
    row=deepcopy(drafts()[0]);row[field]='human_authored' if field=='source_kind' else 'TEST_CHANGED_VALUE'
    with pytest.raises(ContractError):verify_membership(row,manifest())


def test_matched_families_do_not_leak_between_partitions():
    rows=drafts();splits,_=partition(rows)
    locations={cid:name for name in ('development','calibration','held_out') for cid in splits[name]}
    for family in {r['source_group_id'] for r in rows}:
        assert len({locations[r['case_id']] for r in rows if r['source_group_id']==family})==1


def test_blank_packages_are_separate_and_have_no_reviewers_or_decisions():
    base=ROOT/'benchmarks/authored_v1/review'
    for role in ('reviewer_A','reviewer_B','adjudicator_C'):
        with (base/role/'case_reviews.csv').open(encoding='utf-8',newline='') as stream:rows=list(csv.DictReader(stream))
        assert len(rows)==50 and all(not r['reviewer_id'] and not r['reviewed_at_utc'] and not r['approval_status'] for r in rows)
        with pytest.raises(ContractError):import_reviews(base/role/'case_reviews.csv')
    content=(base/'materials/controlled_answers_blinded.csv').read_text()
    assert 'variant_category' not in content and 'proposed_correctness_category' not in content and 'judge_score' not in content


def test_challenge_drafts_bind_responses_without_measured_scores():
    rows=read_jsonl(ROOT/'benchmarks/authored_v1/controlled_responses/author_key.jsonl')[0]
    assert len(rows)==109 and len({r['case_id'] for r in rows})==12
    assert verify_variants(rows,manifest())
    for field in ('response_text','context_fingerprint','reference_answer_sha256'):
        bad=deepcopy(rows);bad[0][field]='TEST_CHANGED_VALUE'
        with pytest.raises(ContractError):verify_variants(bad,manifest())
    with pytest.raises(ContractError):metadata_contract(rows[0])
    assert agreement([])['status']=='INSUFFICIENT_REVIEWS'


def test_model_profiles_use_family_specific_parameters_and_request_identity(case,candidate,mock_client):
    from Scripts.run_judge import call_judge,RESPONSE_FORMAT,SYSTEM_PROMPT,JUDGE_PROMPT_VERSION
    from Scripts.identity import judge_identity
    model,params=judge_profile('qwen_independent_proposed')
    assert 'include_reasoning' not in params and params['reasoning_effort']=='none'
    expected=dict(correctness_score=.5,relevance_score=.5,completeness_score=.5,grounding_score=.5,overall_score=.5,
                  verdict='partially_correct',reason='TEST ONLY',reference_conflict_detected=False)
    mock_client.chat.completions.create.return_value.choices[0].message.content=json.dumps(expected)
    call_judge(mock_client,model,case['narrative'],case['question'],case['reference_answer'],candidate['model_response'],generation_config=params)
    sent=mock_client.chat.completions.create.call_args.kwargs
    assert 'include_reasoning' not in sent and sent['response_format']==RESPONSE_FORMAT
    assert candidate['candidate_model'] not in str(sent['messages'])
    base_model,baseline=judge_profile('gpt_oss_baseline_bounded')
    a=judge_identity(case,candidate,model,SYSTEM_PROMPT,JUDGE_PROMPT_VERSION,params,RESPONSE_FORMAT)
    b=judge_identity(case,candidate,base_model,SYSTEM_PROMPT,JUDGE_PROMPT_VERSION,baseline,RESPONSE_FORMAT)
    assert a['request_fingerprint']!=b['request_fingerprint']


@pytest.mark.parametrize('change',[dict(include_reasoning=False),dict(reasoning_effort='invented'),dict(stream=True),dict(max_completion_tokens=20000)])
def test_unsupported_qwen_parameters_rejected_before_request(change):
    model,params=judge_profile('qwen_independent_proposed');params.update(change)
    with pytest.raises(ContractError):validate_parameters(model,params)


def test_nominal_reasoning_order_cannot_establish_a_breakpoint():
    from Scripts.analysis.breakpoint import evaluate
    for field in ('reasoning_type','reviewed_reasoning_type','domain'):
        result=evaluate([],{},dict(field=field,order=['direct_comprehension','causal_reasoning'],definition='arbitrary TEST ordering',validated=True))
        assert result['status']=='INVALID_CONDITION_LABELS'


def test_completion_counts_include_refs_challenges_repeats_and_retries():
    pilot=json.loads((ROOT/'config/experiments/pilot_v1.json').read_text())
    count=completion_budget(pilot);assert count['candidate_calls']==100 and count['ordinary_judge_calls']==200 and count['planned_completions']==300 and count['max_provider_attempts']==600
    pilot['reference_generation_required']=True;assert completion_budget(pilot)['planned_completions']==350
    pilot.update(reference_generation_required=False,experiment_kind='controlled_response_validation',candidate_aliases=[],controlled_variant_count=109,judge_repeats=2)
    count=completion_budget(pilot);assert count['candidate_calls']==0 and count['controlled_judge_calls']==436 and count['planned_completions']==436


def test_current_preflight_blocks_missing_real_prerequisites_without_execution(tmp_path):
    report=inspect(ROOT/'config/experiments/smoke_v1.json',credential_present=False)
    checks={c['check']:c['status'] for c in report['checks']}
    assert report['status']=='BLOCKED' and report['live_calls_executed']==0 and not report['auto_execution']
    for key in ('credential_presence','independent_annotation_coverage','reference_validity','usage_authorization','owner_run_authorization','account_availability_and_quotas'):
        assert checks[key]=='BLOCKED'
    assert checks['benchmark_membership']=='PASS'
    from Scripts.run_experiment import execute
    with pytest.raises(ContractError):execute(ROOT/'config/experiments/smoke_v1.json',True)
    assert not (ROOT/'experiment_runs/smoke_v1').exists()


def test_preflight_missing_embedding_and_existing_output_preserved(tmp_path):
    config=json.loads((ROOT/'config/experiments/smoke_v1.json').read_text())
    config.update(embedding_cache=str(tmp_path/'missing'),output_dir=str(tmp_path/'existing'))
    destination=tmp_path/'existing';destination.mkdir();(destination/'keep.txt').write_text('TEST ORIGINAL')
    path=tmp_path/'plan.json';path.write_text(json.dumps(config))
    report=inspect(path,credential_present=False);checks={c['check']:c['status'] for c in report['checks']}
    assert checks['actual_embedding_readiness']==checks['output_safety']=='BLOCKED'
    assert (destination/'keep.txt').read_text()=='TEST ORIGINAL'


@pytest.mark.parametrize('change,gate',[(dict(dataset_manifest='NO_SUCH_MANIFEST.json'),'benchmark_membership'),
    (dict(candidate_aliases=['UNSUPPORTED_MODEL']),'published_model_capabilities'),
    (dict(completion_budget=1),'completion_budget')])
def test_preflight_rejects_missing_manifest_unknown_model_and_budget_overrun(tmp_path,change,gate):
    config=json.loads((ROOT/'config/experiments/smoke_v1.json').read_text());config.update(change)
    path=tmp_path/'invalid_plan.json';path.write_text(json.dumps(config))
    report=inspect(path,credential_present=False)
    assert next(c['status'] for c in report['checks'] if c['check']==gate)=='BLOCKED'


def test_authored_data_cannot_be_relabelled_as_a_fixture_to_bypass_gates():
    row=drafts()[0];row['synthetic']=True
    with pytest.raises(ContractError):metadata_contract(row)


def test_mocked_workflow_integration_keeps_provenance_and_isolation(tmp_path):
    from docs.task03b.run_mocked_workflow import run
    report=run(tmp_path/'mock',figures=False)
    assert report['actual_provider_calls']==0 and report['candidate_records']==10 and report['mocked_judge_calls']==20
    assert report['reference_isolation']==report['candidate_identity_isolation']=='PASS'
    assert all(a['rows']==10 for a in report['analysis'])
