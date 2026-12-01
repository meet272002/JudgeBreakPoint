"""Preserve legacy case IDs and add stable content/source identity."""
import argparse
from pathlib import Path
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent));__package__='Scripts'
from .common import ROOT,ContractError,atomic_jsonl,case_contract,check_output_policy,entrypoint,load_input,output_options,project_path,publish_ledger,text
from .identity import case_identity
from .dataset.schema import metadata_payload
from .dataset.classification import question_proposal
DEFAULT_INPUT=ROOT/'data/processed/reddit_title_body_processed.jsonl'
DEFAULT_OUTPUT=ROOT/'data/cases/reddit_cases.jsonl'


def build_case(record,index):
    case_id=record.get('case_id',f'reddit_{index:05d}')
    text(case_id,'case_id')
    row=dict(case_id=case_id,legacy_case_id=case_id,source=record.get('source','reddit'),
        source_id=record.get('source_id',''),subreddit=record.get('subreddit',''),domain=record.get('domain','other'),
        narrative=text(record.get('text'),'text'),question='Analyze the situation and identify the most important factors that should influence the decision.',
        reference_answer='')
    row.update(metadata_payload(record))
    for key in ('source_group_id','normalized_duplicate_group','source_dataset','preprocessing_version','title_length','body_length','language_status'):
        if key in record:row[key]=record[key]
    row.update(question_proposal(row['question']))
    row['case_fingerprint']=case_identity(row)
    case_contract(row)
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=DEFAULT_INPUT);p.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    output_options(p);args=p.parse_args()
    output=check_output_policy(args,[args.input])
    def validate_processed(row):
        text(row.get('text'),'text')
        build_case(row,1)
    rows=load_input(project_path(args.input),output,validate_processed)
    cases=[build_case(row,index) for index,row in enumerate(rows[:args.limit],1)]
    if len({r['case_id'] for r in cases})!=len(cases) or len({r['case_fingerprint'] for r in cases})!=len(cases):
        publish_ledger(output,[dict(code='duplicate_case_identity',status='rejected')])
        raise ContractError('duplicate case identity')
    atomic_jsonl(output,cases)
    print(f'Published {len(cases)} cases; labels require human review.',flush=True)


if __name__=='__main__':sys.exit(entrypoint(main))
