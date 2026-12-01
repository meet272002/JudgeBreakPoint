"""Prompt-derived planning estimates, never model-context-sized quota claims."""
import json
from . import run_models,run_judge


def request_tokens(body):
    # One UTF-8 byte per token plus chat/schema overhead is deliberately more
    # conservative than Sheshnag's documented 3 bytes/token estimator. This
    # is not an exact model tokenizer. Actual provider usage is retained.
    return 128+sum(8+len(m['content'].encode('utf-8')) for m in body['messages'])+len(json.dumps(body.get('response_format',{}),ensure_ascii=False).encode('utf-8'))+body['max_tokens']


def estimate_budget(cases,candidates,judges):
    candidate=sum(request_tokens(dict(messages=run_models.candidate_messages(c['narrative'],c['question']),max_tokens=512)) for c in cases)
    # Unknown candidate text is provisioned at four bytes/output token. Before
    # judge dispatch the ACTUAL rendered wire must fit this allowance; a longer
    # output stops safely, never silently under-reserves downstream work.
    judge=sum(request_tokens(dict(messages=run_judge.judge_messages(c['narrative'],c['question'],c['reference_answer'],'X'*(512*4)),max_tokens=1024,response_format=run_judge.RESPONSE_FORMAT)) for c in cases)
    nominal=candidate*candidates+judge*candidates*judges
    return dict(estimator='utf8-byte-per-token-plus-128-and-schema; actual-wire-checked',candidate_answer_provision_bytes=2048,candidate_group_tokens=candidate,judge_group_tokens=judge,nominal_tokens=nominal,nominal_requests=len(cases)*candidates*(1+judges),upstream_attempt_allowance=3,application_retries=0,reserved_tokens=nominal*3,reserved_requests=len(cases)*candidates*(1+judges)*3,remaining_institutional_quota='UNKNOWN_SERVER_ENFORCED')
