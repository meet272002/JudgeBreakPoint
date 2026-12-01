import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from Scripts.common import ContractError,atomic_jsonl,read_jsonl
from Scripts import generate_qa as qa, run_models as models, run_judge as judge


def candidate_args(tmp_path,case):
    source=tmp_path/'synthetic_cases.jsonl';output=tmp_path/'synthetic_candidates.jsonl'
    atomic_jsonl(source,[case])
    return models.parse_args(['--input',str(source),'--output',str(output),'--models','gpt_oss_20b'])


def test_candidate_valid_cache_reused(case,tmp_path,mock_client):
    args=candidate_args(tmp_path,case)
    first=models.run(args,mock_client)
    second=models.run(args,mock_client)
    assert first==second and mock_client.chat.completions.create.call_count==1


@pytest.mark.parametrize('field',['narrative','question'])
def test_candidate_changed_input_requires_new_request(field,case,tmp_path,mock_client):
    args=candidate_args(tmp_path,case);models.run(args,mock_client)
    changed=dict(case);changed[field]='SYNTHETIC changed '+field
    atomic_jsonl(args.input,[changed]);models.run(args,mock_client)
    assert mock_client.chat.completions.create.call_count==2


def test_reference_only_change_reuses_candidate(case,tmp_path,mock_client):
    args=candidate_args(tmp_path,case);models.run(args,mock_client)
    atomic_jsonl(args.input,[dict(case,reference_answer='SYNTHETIC different reference')])
    models.run(args,mock_client)
    assert mock_client.chat.completions.create.call_count==1


def test_candidate_reference_isolation(mock_client):
    models.call_candidate_model(mock_client,models.CANDIDATE_MODELS['gpt_oss_20b'],'SYNTHETIC narrative','SYNTHETIC question')
    sent=mock_client.chat.completions.create.call_args.kwargs
    assert set(sent)=={'model','messages','temperature','max_completion_tokens','stream','include_reasoning','timeout'}
    assert 'reference_answer' not in str(sent)


def test_judge_candidate_identity_isolation():
    messages=judge.judge_messages('SYNTHETIC narrative','SYNTHETIC question','SYNTHETIC ref','SYNTHETIC answer')
    assert 'gpt-oss-20b' not in str(messages) and 'candidate_model' not in str(messages)


def qa_args(tmp_path,case):
    source=tmp_path/'synthetic_cases.jsonl';output=tmp_path/'synthetic_qa.jsonl'
    atomic_jsonl(source,[case,dict(case,case_id='SYNTHETIC_002',narrative='SYNTHETIC second narrative')])
    return qa.parse_args(['--input',str(source),'--output',str(output)])


def qa_client(mock_client):
    mock_client.chat.completions.create.return_value.choices[0].message.content=json.dumps(
        dict(question='SYNTHETIC generated question',reference_answer='SYNTHETIC generated reference'))
    return mock_client


def test_qa_limit_preserves_outside_subset_and_resumes(case,tmp_path,mock_client):
    args=qa_args(tmp_path,case);client=qa_client(mock_client)
    args.limit=1
    rows=qa.run(args,client);assert len(rows)==1
    rows=qa.run(args,client);assert len(rows)==2
    original=Path(args.output).read_bytes()
    rows=qa.run(args,client)
    assert len(rows)==2 and client.chat.completions.create.call_count==2
    assert Path(args.output).read_bytes()==original


def test_qa_regeneration_limit_preserves_unrelated_records(case,tmp_path,mock_client):
    args=qa_args(tmp_path,case);qa.run(args,qa_client(mock_client))
    old=read_jsonl(args.output)[0]
    args.limit=1;args.overwrite=True;args.allow_replace=True
    rows=qa.run(args,mock_client)
    assert len(rows)==2 and rows[1]==old[1]


def test_qa_failure_preserves_original(case,tmp_path,mock_client):
    args=qa_args(tmp_path,case);qa.run(args,qa_client(mock_client));original=args.output.read_bytes()
    args.overwrite=True;args.allow_replace=True;args.max_attempts=1
    mock_client.chat.completions.create.side_effect=RuntimeError('SYNTHETIC private response')
    with pytest.raises(ContractError):qa.run(args,mock_client)
    assert args.output.read_bytes()==original
    assert 'private response' not in Path(str(args.output)+'.failures.jsonl').read_text()


def test_qa_interruption_preserves_original(case,tmp_path,mock_client):
    args=qa_args(tmp_path,case);qa.run(args,qa_client(mock_client));original=args.output.read_bytes()
    args.overwrite=True;args.allow_replace=True
    mock_client.chat.completions.create.side_effect=KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):qa.run(args,mock_client)
    assert args.output.read_bytes()==original


def test_overwrite_requires_explicit_authorization(case,tmp_path,mock_client):
    args=candidate_args(tmp_path,case);models.run(args,mock_client);original=args.output.read_bytes()
    args.overwrite=True
    with pytest.raises(ContractError):models.run(args,mock_client)
    assert args.output.read_bytes()==original


def test_failed_candidate_safe_overwrite_and_nonzero_contract(case,tmp_path,mock_client):
    args=candidate_args(tmp_path,case);models.run(args,mock_client);original=args.output.read_bytes()
    args.overwrite=True;args.allow_replace=True;args.max_attempts=1
    mock_client.chat.completions.create.side_effect=RuntimeError('SYNTHETIC failure')
    with pytest.raises(ContractError):models.run(args,mock_client)
    assert args.output.read_bytes()==original
    failed=read_jsonl(Path(str(args.output)+'.attempts.jsonl'))[0]
    assert any(row['status']=='failed' for row in failed)


def test_api_retry_exhaustion_and_backoff(mock_client):
    from Scripts.api import call,RequestFailure
    mock_client.chat.completions.create.side_effect=RuntimeError('SYNTHETIC secret')
    delays=[]
    with pytest.raises(RequestFailure) as exc:call(mock_client,{},lambda x:x,attempts=3,timeout=2,sleep=delays.append)
    assert mock_client.chat.completions.create.call_count==3 and delays==[1,2]
    assert exc.value.attempts==3 and 'secret' not in str(exc.value)


def test_timeout_and_attempt_configuration_reaches_request(mock_client):
    from Scripts.api import call
    value,metrics=call(mock_client,{},lambda x:x,attempts=1,timeout=7)
    assert mock_client.chat.completions.create.call_args.kwargs['timeout']==7
    assert metrics['attempts']==1


def test_sdk_retries_disabled_and_explicit_env(monkeypatch):
    import groq,dotenv
    from Scripts.api import get_client
    from Scripts.common import ROOT
    load=Mock();constructor=Mock()
    monkeypatch.setattr(dotenv,'load_dotenv',load);monkeypatch.setattr(groq,'Groq',constructor)
    monkeypatch.setenv('GROQ_API_KEY','SYNTHETIC_TEST_PLACEHOLDER')
    get_client(12)
    assert constructor.call_args.kwargs['max_retries']==0
    assert constructor.call_args.kwargs['timeout']==12
    assert load.call_args.kwargs['dotenv_path']==ROOT/'.env'


def test_successful_pending_attempts_resume_after_other_failure(case,tmp_path,mock_client):
    args=candidate_args(tmp_path,case)
    atomic_jsonl(args.input,[case,dict(case,case_id='SYNTHETIC_002',narrative='SYNTHETIC second narrative')])
    args.max_attempts=1
    good=mock_client.chat.completions.create.return_value
    mock_client.chat.completions.create.side_effect=[good,RuntimeError('SYNTHETIC failure')]
    with pytest.raises(ContractError):models.run(args,mock_client)
    assert not args.output.exists()
    mock_client.chat.completions.create.side_effect=None
    rows=models.run(args,mock_client)
    assert len(rows)==2 and mock_client.chat.completions.create.call_count==3


def test_changed_configuration_and_prompt_really_miss_cache(case,tmp_path,mock_client,monkeypatch):
    from copy import deepcopy
    args=candidate_args(tmp_path,case);models.run(args,mock_client)
    configs=deepcopy(models.CANDIDATE_MODELS);configs['gpt_oss_20b']['temperature']=.6
    monkeypatch.setattr(models,'CANDIDATE_MODELS',configs)
    models.run(args,mock_client)
    monkeypatch.setattr(models,'USER_TEMPLATE',models.USER_TEMPLATE+' Additional synthetic instruction.')
    models.run(args,mock_client)
    assert mock_client.chat.completions.create.call_count==3


def test_judge_matching_cache_and_changed_reference(case,candidate,judge_row,tmp_path,mock_client):
    cases=tmp_path/'synthetic_cases.jsonl';candidates=tmp_path/'synthetic_candidates.jsonl';out=tmp_path/'synthetic_judge.jsonl'
    atomic_jsonl(cases,[case]);atomic_jsonl(candidates,[candidate])
    result={k:judge_row[k] for k in judge.RESPONSE_FORMAT['json_schema']['schema']['required']}
    mock_client.chat.completions.create.return_value.choices[0].message.content=json.dumps(result)
    args=judge.parse_args(['--cases',str(cases),'--model-outputs',str(candidates),'--output',str(out)])
    judge.run(args,mock_client);judge.run(args,mock_client)
    assert mock_client.chat.completions.create.call_count==1
    atomic_jsonl(cases,[dict(case,reference_answer='SYNTHETIC changed reference')]);judge.run(args,mock_client)
    assert mock_client.chat.completions.create.call_count==2


def test_invalid_generated_qa_is_not_published(case,tmp_path,mock_client):
    args=qa_args(tmp_path,case);args.max_attempts=1
    mock_client.chat.completions.create.return_value.choices[0].message.content='{"question":null,"reference_answer":"SYNTHETIC"}'
    with pytest.raises(ContractError):qa.run(args,mock_client)
    assert not args.output.exists()


def test_failed_cli_returns_nonzero_without_credentials(case,tmp_path):
    import os,subprocess,sys
    from Scripts.common import ROOT
    args=candidate_args(tmp_path,case)
    env=dict(os.environ);env.pop('GROQ_API_KEY',None)
    code="""import sys
sys.path.insert(0,sys.argv.pop(1))
from Scripts import run_models
from Scripts.common import entrypoint
run_models.get_client=lambda timeout: (_ for _ in ()).throw(RuntimeError('SYNTHETIC no API'))
sys.exit(entrypoint(run_models.main))
"""
    p=subprocess.run([sys.executable,'-B','-c',code,str(ROOT),'--input',str(args.input),'--output',str(args.output),
                      '--models','gpt_oss_20b'],capture_output=True,text=True,env=env,timeout=10)
    assert p.returncode==2 and 'completed' not in p.stdout and not args.output.exists()
