"""Offline analysis and explicitly synthetic human-review fixture checks."""
import json,copy
from pathlib import Path
import pytest
import numpy as np
from Scripts.common import ContractError
from Scripts import reproduce_main_results as analysis
from Scripts import human_validation_task14d as human

def test_recomputed_frozen_counts_and_controlled_aliases():
    d=analysis.load_cohorts()
    assert [len(d[k]['operational_rows']) for k in ['original','controlled','sheshnag']]==[200,217,50]
    assert len(d['controlled']['rows'])==215 and d['controlled']['duplicate_case_text_judge_rows_excluded']==2

def test_missing_and_corrupt_artifacts_fail_closed(tmp_path,monkeypatch):
    monkeypatch.setattr(analysis,'ROOT',tmp_path);p=tmp_path/'source.json';p.write_text('{}')
    manifest={'files':{'source.json':analysis.digest(p)}};analysis.validate_inputs(manifest)
    p.write_text('{"changed":true}')
    with pytest.raises(ContractError,match='hash mismatch'):analysis.validate_inputs(manifest)
    p.unlink()
    with pytest.raises(ContractError):analysis.validate_inputs(manifest)

def test_duplicate_provider_observation_is_rejected(monkeypatch):
    original=analysis.records
    def duplicate(p):
        rr=original(p)
        return rr+[rr[0]] if p==analysis.COHORTS['original']/'candidate.jsonl' else rr
    monkeypatch.setattr(analysis,'records',duplicate)
    with pytest.raises(ContractError,match='Duplicate observation'):analysis.load_cohorts()

def test_intervals_and_pairing_have_known_numerical_values():
    s=analysis.summarize([1,2,3,4,5]);assert s['mean']==3 and s['sd']==pytest.approx(np.sqrt(2.5)) and s['n']==5
    assert analysis.summarize([4])['mean_CI95'] is None
    p=analysis.paired_ratios([2,4,6,8,10],[1,2,3,4,5]);assert p['mean']==2 and p['paired_bootstrap_mean_CI95']==[2,2]

def test_family_bootstrap_resamples_families_not_variants():
    rr=[{'source_group_id':'A'}]*10+[{'source_group_id':'B'}]*10
    s=analysis.cluster_summary(rr,[0]*10+[1]*10,resamples=1000)
    assert s['n_families']==2 and s['mean']==.5 and s['CI95']==[0,1]

def synthetic_review():
    row={k:'' for k in human.FIELDS};row.update(review_id='SYNTHETIC_1',rubric_version=human.RUBRIC,narrative='Synthetic blue door story',question='Which door?',draft_reference='Blue',candidate_answer='Blue',confidence='4',supporting_explanation='Synthetic fixture evidence only.',reference_assessment='supported',reference_evidence='The synthetic story states blue.',reviewer_id='SYNTHETIC_A',reviewed_at_utc='2026-12-01T10:00:00+00:00',independence_attestation='YES')
    for k in human.SCORES:row[k]='.75'
    return row

def test_human_validation_checks_missing_duplicate_invalid_and_rubric():
    r=synthetic_review();expected={r['review_id']:dict(r)};rr,who=human.validate([r],expected);assert rr[r['review_id']]['H']==.75
    for bad in [[],[r,r],[dict(r,correctness='')],[dict(r,correctness='1.1')],[dict(r,rubric_version='OTHER')],[dict(r,independence_attestation='NO')],[dict(r,narrative='changed')]]:
        with pytest.raises(ContractError):human.validate(bad,expected)

def test_blank_genuine_templates_have_zero_labels_and_xlsx_matches_csv():
    expected=json.loads((human.BASE/'review_items.json').read_text(encoding='utf-8'))
    for name in ['REVIEWER_A','REVIEWER_B','ADJUDICATION']:
        x=human.read_sheet(human.BASE/(name+'.xlsx'));c=human.read_sheet(human.BASE/(name+'.csv'))
        assert len(x)==len(c)==48 and {r['review_id'] for r in x}=={r['review_id'] for r in expected}
        assert all(not str(r.get(k,'')).strip() for r in x for k in human.SCORES)
        with pytest.raises(ContractError,match='Missing human score'):human.validate(x,{r['review_id']:r for r in expected})

def test_no_human_labels_leave_scientific_status_pending():
    assert analysis.human_metrics([])['status']=='HUMAN_VALIDATION_PENDING'
    assert analysis.human_metrics([])['breakpoint']=='NOT_ESTABLISHED'

def test_genuine_adjudication_subset_can_be_validated_without_inventing_missing():
    r=synthetic_review();expected={r['review_id']:r,'SYNTHETIC_2':dict(r,review_id='SYNTHETIC_2')}
    assert len(human.validate([r],expected,allow_subset=True)[0])==1
    with pytest.raises(ContractError):human.validate([r],expected)

def test_synthetic_human_math_kappa_and_error_are_calculated_only_in_fixture():
    rows=[];a=[];b=[]
    for i,h in enumerate([0,.25,.5,.75,1]):
        r=synthetic_review();r.update(review_id='SYNTHETIC_'+str(i),H=h,overall_human_score=h);a.append(r);b.append(dict(r))
        rows.append(dict(review_id=r['review_id'],case_id='SYNTHETIC_'+str(i),source_group_id='SYNTHETIC_F'+str(i),sampling_stratum='representative_fixture',human_reference_assessment='supported',judge_model='SYNTHETIC_JUDGE',judge_score=h,normalized_similarity=h,absolute_disagreement=0,H=h))
    s=analysis.human_metrics(rows,a,b);assert s['reviewer_agreement']['quadratic_weighted_kappa']==1
    assert s['per_judge']['SYNTHETIC_JUDGE']['judge_MAE']['mean']==0

def test_quick_regeneration_is_credential_free_and_deterministic(tmp_path,monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY',raising=False);monkeypatch.delenv('SHESHNAG_API_KEY',raising=False)
    a=tmp_path/'a';b=tmp_path/'b';ra=analysis.reproduce(a);rb=analysis.reproduce(b)
    assert ra==rb and ra['actual_hosted_successes']==617 and ra['genuine_human_annotations']==0
    assert analysis.read(a/'output_manifest.json')['files']==analysis.read(b/'output_manifest.json')['files']
    assert (a/'MAIN_RESULT.png').read_bytes().startswith(b'\x89PNG')
    (a/'UNEXPECTED.txt').write_text('Synthetic stale output')
    with pytest.raises(ContractError,match='stale'):analysis.reproduce(a)

def test_human_analysis_requires_genuine_preserved_receipt(tmp_path):
    d=tmp_path/'human';d.mkdir();analysis.dump(d/'human_analysis.json',{'synthetic':True,'reviewers':2,'completed_annotations':2})
    with pytest.raises(ContractError,match='Genuine validated'):analysis.reproduce(tmp_path/'result',human_directory=d)

def test_synthetic_import_preserves_submissions_without_creating_genuine_labels(tmp_path,monkeypatch):
    base=tmp_path/'human';base.mkdir();monkeypatch.setattr(human,'BASE',base)
    expected=[dict(synthetic_review(),review_id='SYNTHETIC_'+str(i)) for i in range(2)]
    human.dump(base/'review_items.json',expected)
    human.dump(base/'COORDINATOR_ONLY/selection.json',dict(items=[dict(review_id=r['review_id'],stratum='representative_fixture',automatic_records=[dict(judge_model='SYNTHETIC_JUDGE',judge_score=.75,normalized_similarity=.75,absolute_disagreement=0,source_group_id='SYNTHETIC_F'+str(i),case_id='SYNTHETIC_'+str(i))]) for i,r in enumerate(expected)]))
    a=base/'a.csv';b=base/'b.csv';human.write_csv(a,expected);human.write_csv(b,[dict(r,reviewer_id='SYNTHETIC_B') for r in expected]);before=a.read_bytes()
    result=human.run_import(a,b,base/'out',synthetic=True)
    assert result['synthetic'] is True and result['completed_annotations']==4 and result['reviewers']==2
    assert a.read_bytes()==before and len(list((base/'out/original_submissions').iterdir()))==2
    assert not (base/'HUMAN_VALIDATION_STATUS.json').exists()

def test_same_reviewer_cannot_impersonate_two_independent_reviews(tmp_path,monkeypatch):
    base=tmp_path/'human';base.mkdir();monkeypatch.setattr(human,'BASE',base);r=synthetic_review();human.dump(base/'review_items.json',[r]);a=base/'a.csv';human.write_csv(a,[r])
    with pytest.raises(ContractError,match='Two distinct'):human.run_import(a,a,base/'out',synthetic=True)
    assert not (base/'out').exists()

def test_explicit_anonymous_role_and_yes_spelling_do_not_change_scores():
    r=synthetic_review();r.pop('reviewer_id');r['independence_attestation']='Yes'
    expected={r['review_id']:dict(r)};validated,role=human.validate([r],expected,reviewer_role='SYNTHETIC_ROLE_A')
    assert role=='SYNTHETIC_ROLE_A' and validated[r['review_id']]['H']==.75 and 'reviewer_id' not in r
    with pytest.raises(ContractError):human.validate([r],expected)

def test_human_threshold_counts_are_json_serializable_python_numbers():
    rows=[dict(review_id='SYNTHETIC_'+str(i),case_id='SYNTHETIC_'+str(i),source_group_id='SYNTHETIC_F'+str(i),sampling_stratum='representative_fixture',human_reference_assessment='supported',judge_model='SYNTHETIC',judge_score=.8,normalized_similarity=.4,absolute_disagreement=.4,H=.5) for i in range(5)]
    data=analysis.human_metrics(rows);json.dumps(data,allow_nan=False)
    assert isinstance(data['per_judge']['SYNTHETIC']['thresholds'][0]['tp'],int)
