from copy import deepcopy
from Scripts.identity import candidate_identity,judge_identity,similarity_identity
from Scripts.run_models import CANDIDATE_MODELS,SYSTEM_PROMPT,PROMPT_VERSION


def cfp(case,config=None,prompt=SYSTEM_PROMPT):
    return candidate_identity(case,config or CANDIDATE_MODELS['gpt_oss_20b'],prompt,PROMPT_VERSION)['request_fingerprint']


def test_identical_request_fingerprint(case):assert cfp(case)==cfp(deepcopy(case))


def test_changed_narrative(case):
    changed=dict(case,narrative='SYNTHETIC other narrative')
    assert cfp(case)!=cfp(changed)


def test_changed_question(case):assert cfp(case)!=cfp(dict(case,question='SYNTHETIC new question'))


def test_changed_candidate_configuration(case):
    config=deepcopy(CANDIDATE_MODELS['gpt_oss_20b']);config['temperature']=.7
    assert cfp(case)!=cfp(case,config)


def test_changed_candidate_prompt(case):assert cfp(case)!=cfp(case,prompt=SYSTEM_PROMPT+' modified')


def test_reference_does_not_affect_candidate(case):assert cfp(case)==cfp(dict(case,reference_answer='SYNTHETIC different reference'))


def test_judge_reference_prompt_and_model_invalidation(case,candidate):
    def fp(c=case,model='SYNTHETIC_JUDGE',prompt='SYNTHETIC_PROMPT'):
        return judge_identity(c,candidate,model,prompt,'v1',{}, {})['request_fingerprint']
    assert fp()!=fp(dict(case,reference_answer='SYNTHETIC changed reference'))
    assert fp()!=fp(model='SYNTHETIC_JUDGE_2')
    assert fp()!=fp(prompt='SYNTHETIC_PROMPT_2')


def test_similarity_reference_model_revision_invalidation(case,candidate):
    def fp(c=case,model='SYNTHETIC_EMBED',rev=None):return similarity_identity(c,candidate,model,rev)['request_fingerprint']
    assert fp()!=fp(dict(case,reference_answer='SYNTHETIC changed reference'))
    assert fp()!=fp(model='SYNTHETIC_OTHER')
    assert fp()!=fp(rev='known_revision')


def test_candidate_identity_has_no_reference(case):
    payload=candidate_identity(case,CANDIDATE_MODELS['gpt_oss_20b'],SYSTEM_PROMPT,PROMPT_VERSION)['request_payload']
    assert case['reference_answer'] not in str(payload)
    assert not any('reference' in key for key in payload)
