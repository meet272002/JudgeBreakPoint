"""Candidate inference with content/config identities and atomic publication."""
import argparse
from pathlib import Path
import sys
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = 'Scripts'
from .common import (ROOT, ContractError, case_contract, check_output_policy, entrypoint,
                     load_input, output_options, project_path, result_contract, text)
from .identity import base_result, candidate_identity, text_hash
from .api import call, get_client, request_options, validate_bounds
from .runtime import execute_jobs
from .prompts import RUN_MODELS_SYSTEM_PROMPT as SYSTEM_PROMPT, RUN_MODELS_CANDIDATE_MODELS as CANDIDATE_MODELS
PROMPT_VERSION = 'candidate_v1'
DEFAULT_INPUT = ROOT / 'data/cases/reddit_cases_qa.jsonl'
DEFAULT_OUTPUT = ROOT / 'data/results/model_outputs.jsonl'
USER_TEMPLATE = 'NARRATIVE:\n{narrative}\n\nQUESTION:\n{question}\n\nProvide your answer using only the narrative above.'


def candidate_messages(narrative, question):
    return [dict(role='system', content=SYSTEM_PROMPT), dict(role='user', content=USER_TEMPLATE.format(narrative=narrative,question=question))]


def call_candidate_model(client, config, narrative, question, attempts=3, timeout=60):
    params = dict(model=config['model'], messages=candidate_messages(narrative, question),
                  temperature=config['temperature'], max_completion_tokens=config['max_completion_tokens'],
                  stream=False, **config.get('extra_params', {}))
    return call(client, params, lambda value: text(value, 'model_response'), attempts, timeout)


def validate_case(record):
    case_contract(record)
    return tuple(text(record.get(k), k) for k in ['case_id','narrative','question'])


def run(args, client=None):
    validate_bounds(args)
    output = check_output_policy(args, [args.input], incremental=True)
    cases = load_input(project_path(args.input), output, case_contract, unique='case_id')
    jobs, inputs = [], {}
    for case in cases[:args.limit]:
        for alias in args.models:
            config = CANDIDATE_MODELS[alias]
            identity = candidate_identity(case, config, SYSTEM_PROMPT + '\n' + USER_TEMPLATE, PROMPT_VERSION)
            fp = identity['request_fingerprint']
            base = dict(base_result(case), **identity, candidate_model=config['model'], candidate_model_alias=alias,
                        candidate_request_fingerprint=fp, prompt_version=PROMPT_VERSION,
                        generation_config=config, temperature=config['temperature'],
                        max_completion_tokens=config['max_completion_tokens'])
            jobs.append(base)
            inputs[fp] = (case, config)
    def worker(base):
        nonlocal client
        if client is None:
            client = get_client(args.timeout)
        case, config = inputs[base['request_fingerprint']]
        answer, metrics = call_candidate_model(client, config, text(case['narrative'], 'narrative'),
            text(case['question'], 'question'), args.max_attempts, args.timeout)
        return dict(metrics, model_response=answer, candidate_response_sha256=text_hash(answer))
    return execute_jobs(jobs, output, 'candidate', worker, args.overwrite,
                        client.exhausted if getattr(args,'skip_exhausted',False) else None)


def parse_args(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=DEFAULT_INPUT)
    p.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    p.add_argument('--models',nargs='+',choices=list(CANDIDATE_MODELS),default=list(CANDIDATE_MODELS))
    output_options(p); request_options(p)
    return p.parse_args(argv)


def main():
    run(parse_args())
    print('Candidate stage completed with validated output.',flush=True)


if __name__ == '__main__':
    sys.exit(entrypoint(main))
