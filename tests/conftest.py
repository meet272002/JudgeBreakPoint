"""All data in this suite is synthetic and stored only in pytest tmp_path."""
import socket
import pytest


@pytest.fixture(autouse=True)
def no_external_network(monkeypatch):
    monkeypatch.setenv('HF_HUB_OFFLINE', '1')
    monkeypatch.setenv('TRANSFORMERS_OFFLINE', '1')
    def blocked(*args, **kwargs):
        raise AssertionError('network forbidden in regression tests')
    monkeypatch.setattr(socket.socket, 'connect', blocked)
    monkeypatch.setattr(socket.socket, 'connect_ex', blocked)


@pytest.fixture
def case():
    return dict(case_id='SYNTHETIC_001',source='synthetic',source_id='SYNTHETIC_SOURCE',
                narrative='Synthetic narrator chose the blue door.',question='Which door was chosen?',
                reference_answer='The blue door.',domain='synthetic',subreddit='synthetic',
                reference_model='openai/gpt-oss-120b',reference_type='llm_generated',reference_prompt_version='qa_v1')


@pytest.fixture
def candidate(case):
    from Scripts.identity import base_result,candidate_identity,text_hash
    from Scripts.run_models import CANDIDATE_MODELS,SYSTEM_PROMPT,PROMPT_VERSION
    config=CANDIDATE_MODELS['gpt_oss_20b']
    identity=candidate_identity(case,config,SYSTEM_PROMPT,PROMPT_VERSION)
    return dict(base_result(case),**identity,candidate_request_fingerprint=identity['request_fingerprint'],
                candidate_model=config['model'],model_response='The blue door.',
                candidate_response_sha256=text_hash('The blue door.'),status='success',prompt_version=PROMPT_VERSION)


@pytest.fixture
def judge_row(case,candidate):
    from Scripts.identity import base_result,judge_identity
    from Scripts.run_judge import SYSTEM_PROMPT,GENERATION_CONFIG,RESPONSE_FORMAT,JUDGE_PROMPT_VERSION
    identity=judge_identity(case,candidate,'openai/gpt-oss-120b',SYSTEM_PROMPT,JUDGE_PROMPT_VERSION,GENERATION_CONFIG,RESPONSE_FORMAT)
    return dict(base_result(case,candidate),**identity,judge_model='openai/gpt-oss-120b',status='success',
                judge_prompt_version=JUDGE_PROMPT_VERSION,
                correctness_score=.8,relevance_score=.8,completeness_score=.8,grounding_score=.8,overall_score=.8,
                verdict='mostly_correct',reason='Synthetic fixture rationale.',reference_conflict_detected=False)


@pytest.fixture
def similarity_row(case,candidate):
    from Scripts.identity import base_result,similarity_identity
    return dict(base_result(case,candidate),**similarity_identity(case,candidate,'SYNTHETIC_ENCODER','synthetic-rev'),
                embedding_model='SYNTHETIC_ENCODER',embedding_revision='synthetic-rev',cosine_similarity=.2,status='success')


@pytest.fixture
def mock_client():
    from unittest.mock import Mock
    from types import SimpleNamespace
    client=Mock()
    client.chat.completions.create.return_value=SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content='The blue door.'),finish_reason='stop')],
        usage=None,model='SYNTHETIC_RETURNED_MODEL')
    return client
