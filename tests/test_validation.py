import json
import pytest
from Scripts.common import (ContractError,atomic_jsonl,case_contract,load_input,read_jsonl,
                            score,strict_loads,text,result_contract)


@pytest.mark.parametrize('value',[None,True,False,'0.5',float('nan'),float('inf'),-float('inf'),-.1,1.1])
def test_invalid_judge_scores(value):
    with pytest.raises(ContractError):score(value,'score')


@pytest.mark.parametrize('value',[-1.01,1.01,float('nan'),True])
def test_invalid_cosine_scores(value):
    with pytest.raises(ContractError):score(value,'cosine',-1,1)


@pytest.mark.parametrize('value',[None,'','  ','None',3,True])
def test_nonempty_string_contract(value):
    with pytest.raises(ContractError):text(value,'id')


@pytest.mark.parametrize('line',['[]','null','3','{bad','{"a":NaN}','{"a":Infinity}','{"a":1e999}','{"a":1,"a":2}'])
def test_strict_json_object(line):
    with pytest.raises((ValueError,TypeError)):strict_loads(line)


def test_invalid_record_ledger_redacts_content(tmp_path):
    source=tmp_path/'synthetic.jsonl';output=tmp_path/'output.jsonl'
    source.write_text('{"secret":"PRIVATE narrative",bad}\n[]\n\n{"ok":1}\n')
    with pytest.raises(ContractError):load_input(source,output)
    ledger=tmp_path/'output.jsonl.rejects.jsonl'
    assert len(ledger.read_text().splitlines())==3
    assert 'PRIVATE' not in ledger.read_text() and 'secret' not in ledger.read_text()
    assert not output.exists()


def test_duplicate_cases_rejected(case,tmp_path):
    source=tmp_path/'synthetic.jsonl';output=tmp_path/'out.jsonl'
    atomic_jsonl(source,[case,case])
    with pytest.raises(ContractError):load_input(source,output,case_contract,unique='case_id')
    assert 'duplicate_identity' in (tmp_path/'out.jsonl.rejects.jsonl').read_text()


def test_strict_serialization_preserves_original(tmp_path):
    output=tmp_path/'out.jsonl';output.write_text('SYNTHETIC original')
    with pytest.raises(ValueError):atomic_jsonl(output,[{'x':float('nan')}])
    assert output.read_text()=='SYNTHETIC original'


def test_failed_atomic_replace_preserves_original(tmp_path,monkeypatch):
    import Scripts.common as common
    output=tmp_path/'out.jsonl';output.write_text('SYNTHETIC original')
    def fail(*args):raise OSError('SYNTHETIC disk failure')
    monkeypatch.setattr(common.os,'replace',fail)
    with pytest.raises(OSError):atomic_jsonl(output,[{'ok':1}])
    assert output.read_text()=='SYNTHETIC original'
    assert list(tmp_path.iterdir())==[output]


def test_fingerprint_tampering_rejected(candidate):
    candidate['request_payload']['model']='SYNTHETIC_CHANGED'
    with pytest.raises(ContractError):result_contract(candidate,'candidate')


def test_response_hash_tampering_rejected(candidate):
    candidate['model_response']='SYNTHETIC changed answer'
    with pytest.raises(ContractError):result_contract(candidate,'candidate')


def test_legacy_result_not_valid_cache(tmp_path):
    from Scripts.common import existing_results
    path=tmp_path/'legacy.jsonl'
    atomic_jsonl(path,[dict(case_id='SYNTHETIC',candidate_model='SYNTHETIC_MODEL',status='success',model_response='legacy')])
    with pytest.raises(ContractError):existing_results(path,'candidate')


def test_corrupt_diagnostic_ledger_not_overwritten(tmp_path):
    from Scripts.common import publish_ledger
    output=tmp_path/'synthetic_output.jsonl';ledger=tmp_path/'synthetic_output.jsonl.rejects.jsonl'
    ledger.write_text('SYNTHETIC corrupt original ledger')
    with pytest.raises(ContractError):publish_ledger(output,[dict(code='new_error')])
    assert ledger.read_text()=='SYNTHETIC corrupt original ledger'


def test_preprocessing_synthetic_filters_and_source_preservation(tmp_path):
    from Scripts.preprocess_data import preprocess
    from types import SimpleNamespace
    source=tmp_path/'synthetic_raw.jsonl';output=tmp_path/'synthetic_processed.jsonl'
    row=dict(id='SYNTHETIC_SOURCE',title='SYNTHETIC valid title',body='SYNTHETIC narrative body. '*4,subreddit='synthetic')
    atomic_jsonl(source,[row,row,dict(row,title='tiny')]);original=source.read_bytes()
    result=preprocess(SimpleNamespace(input=source,output=output,overwrite=False,allow_replace=False,limit=None))
    assert len(result)==1 and result[0]['source_id']=='SYNTHETIC_SOURCE'
    assert source.read_bytes()==original
    assert len(read_jsonl(tmp_path/'synthetic_processed.jsonl.filters.jsonl')[0])==2


def test_generated_case_stable_identity_preserves_legacy_ids():
    from Scripts.generate_cases import build_case
    processed=dict(source='synthetic',source_id='SYNTHETIC_SOURCE',text='SYNTHETIC narrative')
    first=build_case(processed,1);second=build_case(processed,22)
    assert first['case_id']!=second['case_id'] and first['case_fingerprint']==second['case_fingerprint']
    assert first['legacy_case_id']==first['case_id']
