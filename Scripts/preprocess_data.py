"""Clean Reddit text with explicit filter/reject accounting."""
import argparse
from pathlib import Path
import re
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent));__package__='Scripts'
from .common import ROOT,ContractError,atomic_jsonl,check_output_policy,entrypoint,load_input,output_options,publish_ledger,text,optional_text,project_path
from .identity import fingerprint
MIN_TITLE_LENGTH=10
MIN_BODY_LENGTH=50
MAX_BODY_LENGTH=None
DEFAULT_INPUT=ROOT/'data/raw/reddit_raw.jsonl'
DEFAULT_OUTPUT=ROOT/'data/processed/reddit_title_body_processed.jsonl'


def clean_text(value):
    value=optional_text(value,'text')
    value=re.sub(r'http\S+|www\.\S+','',value)
    return re.sub(r'\s+',' ',value).strip()


def is_valid_record(title,body):
    invalid={'[deleted]','[removed]','deleted','removed'}
    return (len(title)>=MIN_TITLE_LENGTH and MIN_BODY_LENGTH<=len(body) and (MAX_BODY_LENGTH is None or len(body)<=MAX_BODY_LENGTH)
            and title.lower() not in invalid and body.lower() not in invalid)


def raw_contract(row):
    for field in ['title','body']:text(row.get(field),field)
    if 'subreddit' in row:optional_text(row['subreddit'],'subreddit')


def preprocess(args):
    from .dataset.processing import PreprocessingConfig,process_rows
    output=check_output_policy(args,[args.input])
    rows=load_input(project_path(args.input),output,raw_contract)
    config=PreprocessingConfig(getattr(args,'min_title',10),getattr(args,'min_body',50),getattr(args,'max_body',None))
    processed,summary,filtered=process_rows(rows[:args.limit],config,synthetic=getattr(args,'synthetic',False))
    publish_ledger(output,filtered,'filters')
    if not processed:raise ContractError('no processed records')
    atomic_jsonl(output,processed)
    atomic_jsonl(Path(str(output)+'.accounting.json'),[dict(summary,input_rows=len(rows),selected_rows=len(rows[:args.limit]),
        filtered_rows=len(filtered),output_rows=len(processed))])
    return processed


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=DEFAULT_INPUT);p.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    p.add_argument('--min-title',type=int,default=10);p.add_argument('--min-body',type=int,default=50)
    p.add_argument('--max-body',type=int,default=None);p.add_argument('--synthetic',action='store_true')
    output_options(p);preprocess(p.parse_args())


if __name__=='__main__':sys.exit(entrypoint(main))
