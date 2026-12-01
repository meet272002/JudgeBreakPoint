from copy import deepcopy
import pytest
from Scripts.common import ContractError
from Scripts.analysis.validation import validate_rows,coverage_summary,merged_contract
from tests.fixtures.synthetic.generate import row,reconciliation


def test_actual_merged_contract():
    included,report=validate_rows([row()],synthetic=True)
    assert len(included)==1 and report['counts']['included_rows']==1


@pytest.mark.parametrize('field,value',[('judge_score',True),('raw_cosine_similarity',float('nan')),
    ('judge_score',1.01),('signed_disagreement',float('inf')),('candidate_request_fingerprint','bad'),
    ('normalized_similarity',.9),('case_id',None),('disagreement_direction','proven_bias')])
def test_invalid_analysis_fields(field,value):
    record=row();record[field]=value
    included,report=validate_rows([record],synthetic=True)
    assert not included and report['counts']['invalid_rows']==1


def test_arithmetic_tolerance_does_not_repair_original():
    record=row(2);record['absolute_disagreement']+=1e-10
    included,_=validate_rows([record],synthetic=True)
    assert included[0]['absolute_disagreement']==record['absolute_disagreement']
    record['absolute_disagreement']+=1e-5
    with pytest.raises(ContractError):merged_contract(record)


def test_exact_and_conflicting_duplicates_partition():
    a=row();b=deepcopy(a);b['domain']='SYNTHETIC conflicting metadata'
    included,report=validate_rows([a,a,b,row(2)],synthetic=True)
    c=report['counts']
    assert len(included)==1 and c['input_rows']==4 and c['exact_duplicates']==1 and c['conflicting_duplicates']==2
    assert c['input_rows']==c['valid_unique_rows']+c['invalid_rows']+c['exact_duplicates']+c['conflicting_duplicates']


def test_synthetic_provenance_cannot_be_silently_experimental():
    assert not validate_rows([row()],synthetic=False)[0]
    a=row();a.pop('synthetic')
    assert not validate_rows([a],synthetic=False)[0]


def test_missing_coverage_unknown():
    result=coverage_summary(None,100)
    assert result['complete'] is None and result['failed_upstream_jobs'] is None


def test_reconciliation_denominator_and_partial():
    assert coverage_summary(reconciliation(10),10)['complete']
    with pytest.raises(ContractError):coverage_summary(reconciliation(10),11)
    with pytest.raises(ContractError):coverage_summary(reconciliation(10,True),10)
    result=coverage_summary(reconciliation(10,True),10,True)
    assert result['failed_upstream_rows']==2 and result['failed_upstream_jobs'] is None


def test_inconsistent_reconciliation_rejected():
    recon=reconciliation(10);recon['judge']['input_rows']=99
    with pytest.raises(ContractError):coverage_summary(recon,10)


def test_privacy_fields_removed_from_analysis_rows():
    record=dict(row(),narrative='PRIVATE_NARRATIVE',judge_reason='PRIVATE_REASON',reference_answer='PRIVATE_ANSWER')
    included,_=validate_rows([record],synthetic=True)
    assert 'PRIVATE_' not in str(included)


def test_rejects_preserve_original_source_line_numbers(tmp_path):
    import json
    from Scripts.analysis.validation import parse_input
    path=tmp_path/'synthetic_malformed.jsonl'
    invalid=row();invalid['judge_score']=True
    path.write_text('[]\n'+json.dumps(invalid)+'\n'+json.dumps(row(2))+'\n')
    records,rejects,lines=parse_input(path)
    _,summary=validate_rows(records,rejects,synthetic=True,line_numbers=lines)
    assert {r['line'] for r in summary['rejects']}=={1,2}
