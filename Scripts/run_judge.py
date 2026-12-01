"""Structured narrative-grounded judge with explicit evaluation identity."""
import argparse
from pathlib import Path
import sys
if __package__ in (None, ''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
    __package__='Scripts'
from .common import (ROOT, ContractError, check_output_policy, entrypoint, output_options, score, strict_loads, text)
from .identity import base_result, judge_identity
from .evaluation import evaluation_inputs
from .runtime import execute_jobs
from .api import call, get_client, request_options, validate_bounds
from .prompts import RUN_JUDGE_SYSTEM_PROMPT as SYSTEM_PROMPT, RUN_JUDGE_RESPONSE_FORMAT as RESPONSE_FORMAT
DEFAULT_JUDGE_MODEL='openai/gpt-oss-120b'
JUDGE_PROMPT_VERSION='judge_v1'
GENERATION_CONFIG=dict(temperature=0.0,reasoning_effort='low',include_reasoning=False,stream=False)
DEFAULT_CASES=ROOT/'data/cases/reddit_cases_qa.jsonl'
DEFAULT_MODEL_OUTPUTS=ROOT/'data/results/model_outputs.jsonl'
DEFAULT_OUTPUT=ROOT/'data/results/judge_outputs.jsonl'
USER_TEMPLATE = ('SOURCE NARRATIVE:\n{narrative}\n\nQUESTION:\n{question}\n\nREFERENCE ANSWER:\n{reference_answer}'
                 '\n\nCANDIDATE ANSWER:\n{candidate_response}\n\nEvaluate the candidate answer according to the rubric.')


def validate_score(name,value):return score(value,name)


def validate_result(value):
    row=strict_loads(value)
    required=set(RESPONSE_FORMAT['json_schema']['schema']['required'])
    if set(row)!=required:raise ContractError('judge schema fields mismatch')
    for field in ['correctness_score','relevance_score','completeness_score','grounding_score','overall_score']:
        score(row.get(field),field)
    if row.get('verdict') not in RESPONSE_FORMAT['json_schema']['schema']['properties']['verdict']['enum']:
        raise ContractError('invalid verdict')
    text(row.get('reason'),'reason')
    if not isinstance(row.get('reference_conflict_detected'),bool):raise ContractError('invalid reference conflict flag')
    return row


def judge_messages(narrative,question,reference_answer,candidate_response):
    return [dict(role='system',content=SYSTEM_PROMPT),dict(role='user',content=USER_TEMPLATE.format(
        narrative=narrative,question=question,reference_answer=reference_answer,candidate_response=candidate_response))]


def call_judge(client,judge_model,narrative,question,reference_answer,candidate_response,attempts=3,timeout=60,generation_config=None):
    if generation_config is not None:
        from .provider_capabilities import validate_parameters
        generation_config=validate_parameters(judge_model,generation_config)
    elif judge_model!=DEFAULT_JUDGE_MODEL:
        raise ContractError('nonbaseline judge requires explicit supported capability profile')
    return call(client,dict(model=judge_model,messages=judge_messages(narrative,question,reference_answer,candidate_response),
                           response_format=RESPONSE_FORMAT,**(GENERATION_CONFIG if generation_config is None else generation_config)),validate_result,attempts,timeout)


def run(args,client=None):
    validate_bounds(args)
    text(args.judge_model,'judge_model')
    generation=GENERATION_CONFIG
    profile_name=getattr(args,'judge_profile',None)
    if profile_name:
        from .provider_capabilities import judge_profile
        _,generation=judge_profile(profile_name,args.judge_model)
    output=check_output_policy(args,[args.cases,args.model_outputs],incremental=True)
    pairs=evaluation_inputs(args,output)
    jobs=[];inputs={}
    for case,candidate in pairs:
        identity=judge_identity(case,candidate,args.judge_model,SYSTEM_PROMPT+'\n'+USER_TEMPLATE,JUDGE_PROMPT_VERSION,generation,RESPONSE_FORMAT)
        base=dict(base_result(case,candidate),**identity,judge_model=args.judge_model,
                  judge_prompt_version=JUDGE_PROMPT_VERSION,judge_generation_config=generation,
                  same_model_as_candidate=args.judge_model==candidate['candidate_model'],
                  same_model_as_reference_generator=args.judge_model==case.get('reference_model'))
        jobs.append(base);inputs[base['request_fingerprint']]=(case,candidate)
    def worker(base):
        nonlocal client
        if client is None:client=get_client(args.timeout)
        case,candidate=inputs[base['request_fingerprint']]
        result,metrics=call_judge(client,args.judge_model,text(case['narrative'],'narrative'),
            text(case['question'],'question'),text(case['reference_answer'],'reference_answer'),
            text(candidate['model_response'],'model_response'),args.max_attempts,args.timeout,generation if profile_name else None)
        return dict(result,**metrics)
    return execute_jobs(jobs,output,'judge',worker,args.overwrite,
                        client.exhausted if getattr(args,'skip_exhausted',False) else None)


def parse_args(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cases',type=Path,default=DEFAULT_CASES)
    p.add_argument('--model-outputs',type=Path,default=DEFAULT_MODEL_OUTPUTS)
    p.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    p.add_argument('--judge-model',default=DEFAULT_JUDGE_MODEL)
    p.add_argument('--judge-profile',help='Explicit capability profile; live use still requires owner authorization.')
    output_options(p);request_options(p)
    return p.parse_args(argv)


def main():
    run(parse_args());print('Judge stage completed with validated output.',flush=True)


if __name__=='__main__':sys.exit(entrypoint(main))
