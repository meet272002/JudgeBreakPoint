"""Incremental Q&A generation; limited runs preserve unrelated output."""
import argparse
from pathlib import Path
import sys
if __package__ in (None, ''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
    __package__='Scripts'
from .common import (ROOT, SCHEMA_VERSION, ContractError, atomic_jsonl, case_contract, check_output_policy,
                     entrypoint, load_input, output_options, project_path, publish_ledger, strict_loads, text,
                     validate_identity, utc_now)
from .identity import case_identity, qa_identity, fingerprint
from .api import call, get_client, request_options, validate_bounds
from .dataset.schema import metadata_payload
from .dataset.classification import question_proposal
from .dataset.quality import assess_qa
from .prompts import GENERATE_QA_SYSTEM_PROMPT as SYSTEM_PROMPT, GENERATE_QA_RESPONSE_FORMAT as RESPONSE_FORMAT
MODEL='openai/gpt-oss-120b'
PROMPT_VERSION='qa_v1'
GENERATION_CONFIG=dict(reasoning_effort='low', prompt_version=PROMPT_VERSION)
DEFAULT_INPUT=ROOT/'data/cases/reddit_cases.jsonl'
DEFAULT_OUTPUT=ROOT/'data/cases/reddit_cases_qa.jsonl'
USER_TEMPLATE = ('CASE ID: {case_id}\nDOMAIN: {domain}\nSUBREDDIT: {subreddit}\n\nNARRATIVE:\n{narrative}'
                 '\n\nGenerate one grounded reasoning question and its reference answer.')


def validate_case(row):
    case_contract(row,question=False)
    return row['case_id'],row['narrative']


def validate_generated(value):
    row=strict_loads(value)
    if set(row) != {'question','reference_answer'}:
        raise ContractError('unexpected QA fields')
    return {key:text(row.get(key),key) for key in ['question','reference_answer']}


def qa_contract(row):
    case_contract(row,reference=True)
    if row.get('schema_version') != SCHEMA_VERSION or row.get('status') != 'success':
        raise ContractError('QA output requires successful v2 identity')
    validate_identity(row)
    if row['request_payload'].get('role')!='qa' or row['request_payload'].get('schema_version')!=SCHEMA_VERSION:
        raise ContractError('invalid QA request provenance')
    if row.get('reference_model')!=row['request_payload'].get('model') or row.get('reference_prompt_version')!=PROMPT_VERSION:
        raise ContractError('invalid QA reference provenance')
    if row.get('qa_content_fingerprint') != fingerprint(dict(question=row['question'], reference_answer=row['reference_answer'])):
        raise ContractError('QA output content changed')


def generate_qa(client, record, attempts=3, timeout=60):
    user = USER_TEMPLATE.format(case_id=record['case_id'],domain=record.get('domain','unknown'),
                               subreddit=record.get('subreddit',''),narrative=text(record['narrative'],'narrative'))
    return call(client,dict(model=MODEL,messages=[dict(role='system',content=SYSTEM_PROMPT),dict(role='user',content=user)],
                            response_format=RESPONSE_FORMAT,reasoning_effort='low'),validate_generated,attempts,timeout)


def run(args,client=None):
    validate_bounds(args)
    output=check_output_policy(args,[args.input],incremental=True)
    cases=load_input(project_path(args.input),output,lambda row:case_contract(row,question=False),unique='case_id')
    existing=load_input(output,output,qa_contract,unique='case_id') if output.exists() else []
    by_id={row['case_id']:row for row in existing}
    selected=[]
    for case in cases:
        if args.limit is not None and len(selected)>=args.limit:
            break
        identity=qa_identity(case,MODEL,SYSTEM_PROMPT+'\n'+USER_TEMPLATE,GENERATION_CONFIG,RESPONSE_FORMAT)
        previous=by_id.get(case['case_id'])
        if previous and previous['request_fingerprint']==identity['request_fingerprint'] and not args.overwrite:
            # Refresh annotations without changing cached generated content or request identity.
            refreshed=dict(previous,**metadata_payload(case))
            refreshed.pop('analysis_metadata_sha256',None)
            if not refreshed.get('labels_validated'):
                refreshed.update(question_proposal(refreshed['question']))
            refreshed.update(assess_qa(refreshed))
            by_id[case['case_id']]=refreshed
            continue
        if previous and not (args.overwrite and args.allow_replace):
            raise ContractError('changed QA identity requires a new output or explicit replacement')
        if args.limit is None or len(selected)<args.limit:
            selected.append((case,identity))
    # No client initialization for an entirely cached run.
    new=[]
    failures=[]
    for case,identity in selected:
        try:
            if client is None:client=get_client(args.timeout)
            generated,metrics=generate_qa(client,case,args.max_attempts,args.timeout)
            row=dict(case,**generated,**identity,schema_version=SCHEMA_VERSION,
                     case_fingerprint=case_identity(case),legacy_case_id=case.get('legacy_case_id',case['case_id']),
                     reference_type='llm_generated',reference_model=MODEL,reference_prompt_version=PROMPT_VERSION,
                     human_verified=False,status='success',timestamp_utc=utc_now(),qa_metrics=metrics,
                     qa_content_fingerprint=fingerprint(generated))
            row.pop('qa_generation_error',None)
            row.pop('analysis_metadata_sha256',None)
            row.update(question_proposal(row['question']))
            row.update(assess_qa(row))
            qa_contract(row)
            new.append(row)
        except Exception as exc:
            failures.append(dict(request_fingerprint=identity['request_fingerprint'],status='failed',
                                 error_code=type(exc).__name__,timestamp_utc=utc_now()))
    if failures:
        publish_ledger(output,failures,'failures')
        # Pending successful generated QA remains available for explicit recovery;
        # no partial final snapshot replaces the original file.
        if new:publish_ledger(output,new,'pending')
        raise ContractError('QA work failed; final output preserved')
    for row in new:by_id[row['case_id']]=row
    if not by_id:raise ContractError('no complete QA output')
    rows=list(by_id.values())
    for row in rows:qa_contract(row)
    atomic_jsonl(output,rows)
    return rows


def parse_args(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=DEFAULT_INPUT)
    p.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    output_options(p);request_options(p)
    return p.parse_args(argv)


def main():
    run(parse_args())
    print('QA stage completed with validated output.',flush=True)


if __name__=='__main__':sys.exit(entrypoint(main))
