import json
from copy import deepcopy
from pathlib import Path
import pytest
from Scripts.common import ContractError,atomic_jsonl
from Scripts.identity import fingerprint,text_hash
from Scripts.merge_results import merge


def inputs(tmp_path,judges,sims):
    j=tmp_path/'synthetic_judges.jsonl';s=tmp_path/'synthetic_similarities.jsonl';o=tmp_path/'synthetic_merged.jsonl'
    atomic_jsonl(j,judges);atomic_jsonl(s,sims)
    return j,s,o


def report(output):return json.loads(Path(str(output)+'.reconciliation.json').read_text())


def reseal(row):
    row['request_fingerprint']=row['request_payload_sha256']=fingerprint(row['request_payload'])
    return row


def test_merge_arithmetic_original_evidence(judge_row,similarity_row,tmp_path):
    paths=inputs(tmp_path,[judge_row],[similarity_row])
    rows,counts=merge(*paths)
    row=rows[0]
    assert row['judge_score']==.8 and row['raw_cosine_similarity']==.2
    assert row['normalized_similarity']==.6
    assert row['absolute_disagreement']==pytest.approx(.2) and row['signed_disagreement']==pytest.approx(.2)
    assert row['disagreement_direction']=='judge_above_semantic'
    assert 'judge_bias_direction' not in row
    assert counts['judge']['input_rows']==counts['judge']['matched_unique_rows']==1


@pytest.mark.parametrize('bad',[True,-.1,1.01,float('nan'),float('inf')])
def test_invalid_judge_score_prevents_publication(bad,judge_row,similarity_row,tmp_path):
    judge_row['overall_score']=bad
    # Deliberately write malformed/nonstandard synthetic JSON through json.dumps,
    # bypassing the production strict writer solely to test rejection.
    j,s,o=inputs(tmp_path,[],[similarity_row]);j.write_text(json.dumps(judge_row)+'\n')
    o.write_text('SYNTHETIC original')
    with pytest.raises(ContractError):merge(j,s,o)
    assert o.read_text()=='SYNTHETIC original'
    assert report(o)['judge']['invalid_rows']==1


def test_exact_duplicates_deduplicated(judge_row,similarity_row,tmp_path):
    rows,counts=merge(*inputs(tmp_path,[judge_row,judge_row],[similarity_row,similarity_row]))
    assert len(rows)==1
    assert counts['judge']['exact_duplicate_rows']==counts['similarity']['exact_duplicate_rows']==1


def test_conflicting_judge_duplicate_rejected(judge_row,similarity_row,tmp_path):
    j,s,o=inputs(tmp_path,[judge_row,dict(judge_row,overall_score=.1)],[similarity_row])
    with pytest.raises(ContractError):merge(j,s,o)
    assert report(o)['judge']['conflicting_duplicate_rows']==2 and not o.exists()


def test_conflicting_similarity_duplicate_rejected(judge_row,similarity_row,tmp_path):
    j,s,o=inputs(tmp_path,[judge_row],[similarity_row,dict(similarity_row,cosine_similarity=.9)])
    with pytest.raises(ContractError):merge(j,s,o)
    assert report(o)['similarity']['conflicting_duplicate_rows']==2


def test_changed_hash_and_zero_match_fail(judge_row,similarity_row,tmp_path):
    similarity_row['candidate_response_sha256']=text_hash('SYNTHETIC changed answer')
    similarity_row['request_payload']['candidate_response_sha256']=similarity_row['candidate_response_sha256']
    reseal(similarity_row)
    j,s,o=inputs(tmp_path,[judge_row],[similarity_row])
    with pytest.raises(ContractError):merge(j,s,o,allow_partial=True)
    counts=report(o)
    assert counts['judge']['unmatched_rows']==counts['similarity']['unmatched_rows']==1
    assert counts['successful_merged_rows']==0 and not o.exists()


def test_multiple_evaluators_require_explicit_choice(judge_row,similarity_row,tmp_path):
    other=deepcopy(similarity_row)
    other['embedding_model']='SYNTHETIC_OTHER_ENCODER'
    other['request_payload']['embedding_model']=other['embedding_model'];reseal(other)
    paths=inputs(tmp_path,[judge_row],[similarity_row,other])
    with pytest.raises(ContractError):merge(*paths)
    assert report(paths[2])['ambiguous_keys']==1
    rows,counts=merge(*paths,embedding_model='SYNTHETIC_ENCODER')
    assert len(rows)==1 and counts['similarity']['excluded_rows']==1
    rows,counts=merge(*paths,all_evaluators=True)
    assert len(rows)==2 and counts['similarity']['matched_unique_rows']==2


def test_multiple_judges_explicit_pairing(judge_row,similarity_row,tmp_path):
    other=deepcopy(judge_row);other['judge_model']='SYNTHETIC_JUDGE_2'
    other['request_payload']['model']=other['judge_model'];reseal(other)
    rows,counts=merge(*inputs(tmp_path,[judge_row,other],[similarity_row]),all_evaluators=True)
    assert len(rows)==2 and len({r['judge_request_fingerprint'] for r in rows})==2


def test_failed_invalid_and_unmatched_accounting_partial(judge_row,similarity_row,tmp_path):
    missing=deepcopy(judge_row);missing['case_id']='SYNTHETIC_UNMATCHED'
    failed=dict(judge_row,status='failed',error_code='SYNTHETIC_FAILURE')
    j,s,o=inputs(tmp_path,[judge_row,missing,failed],[similarity_row])
    with j.open('a') as f:f.write('[]\n')
    with pytest.raises(ContractError):merge(j,s,o)
    rows,counts=merge(j,s,o,allow_partial=True)
    stats=counts['judge']
    assert len(rows)==1 and stats['failed_rows']==1 and stats['invalid_rows']==1 and stats['unmatched_rows']==1
    assert stats['input_rows']==sum(stats[k] for k in ['valid_rows','failed_rows','invalid_rows','exact_duplicate_rows','conflicting_duplicate_rows','excluded_rows'])


def test_mismatched_context_never_joined(judge_row,similarity_row,tmp_path):
    similarity_row['context_fingerprint']=text_hash('SYNTHETIC other context')
    similarity_row['request_payload']['context_fingerprint']=similarity_row['context_fingerprint'];reseal(similarity_row)
    with pytest.raises(ContractError):merge(*inputs(tmp_path,[judge_row],[similarity_row]))
