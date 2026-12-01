"""Foreground fail-fast runner. Select stages explicitly; inspect --dry-run first."""
import argparse
import importlib.util
from pathlib import Path
import subprocess
import sys
from Scripts.common import ROOT,ContractError,case_contract,entrypoint,load_input,result_contract,score,text,utc_now
STAGES={
 'get_data':('data/raw/reddit_raw.jsonl',None),
 'preprocess_data':('data/processed/reddit_title_body_processed.jsonl','data/raw/reddit_raw.jsonl'),
 'generate_cases':('data/cases/reddit_cases.jsonl','data/processed/reddit_title_body_processed.jsonl'),
 'generate_qa':('data/cases/reddit_cases_qa.jsonl','data/cases/reddit_cases.jsonl'),
 'run_models':('data/results/model_outputs.jsonl','data/cases/reddit_cases_qa.jsonl'),
 'run_judge':('data/results/judge_outputs.jsonl','data/results/model_outputs.jsonl'),
 'compute_similarity':('data/results/similarity_scores.jsonl','data/results/model_outputs.jsonl'),
 'merge_results':('data/results/merged_results.jsonl','data/results/judge_outputs.jsonl')}
EXTERNAL={'get_data','generate_qa','run_models','run_judge'}


def verify_output(stage,path):
    validator=None
    kind={'run_models':'candidate','run_judge':'judge','compute_similarity':'similarity'}.get(stage)
    if kind:validator=lambda row:result_contract(row,kind)
    elif stage in ['generate_cases','generate_qa']:validator=lambda row:case_contract(row,reference=stage=='generate_qa')
    elif stage=='get_data':
        from Scripts.preprocess_data import raw_contract
        validator=raw_contract
    elif stage=='preprocess_data':validator=lambda row:text(row.get('text'),'text')
    elif stage=='merge_results':
        def validator(row):
            text(row.get('case_id'),'case_id')
            if row.get('status')!='success':raise ContractError('invalid merged status')
            score(row.get('judge_score'),'judge_score')
            score(row.get('raw_cosine_similarity'),'raw_cosine_similarity',-1,1)
            for field in ['normalized_similarity','absolute_disagreement']:score(row.get(field),field)
            score(row.get('signed_disagreement'),'signed_disagreement',-1,1)
    rows=load_input(path,path,validator)
    if kind and any(r['status']!='success' for r in rows):raise ContractError('required stage contains failed rows')
    return rows


def run_stages(stages,allow_external=False,dry_run=False,runner=None):
    runner=runner or subprocess.run
    for stage in stages:
        if stage not in STAGES:raise ContractError('unknown stage')
        if stage in EXTERNAL and not allow_external and not dry_run:
            raise ContractError('external stages require explicit --allow-external')
    for stage in stages:
        output,input_path=STAGES[stage]
        command=[sys.executable,'-u',str(ROOT/'Scripts'/f'{stage}.py')]
        if stage=='get_data':command.append('--allow-network')
        if dry_run:
            print(f'DRY RUN {stage}: {command}; cwd={ROOT}',flush=True);continue
        if input_path and not (ROOT/input_path).is_file():raise ContractError('missing stage input')
        print(f'{utc_now()} START {stage}',flush=True)
        try:
            result=runner(command,cwd=ROOT,check=False)
        except OSError:
            print(f'{utc_now()} END {stage} launch failed',flush=True)
            raise ContractError('stage launch failed') from None
        print(f'{utc_now()} END {stage} exit={result.returncode}',flush=True)
        if result.returncode:raise ContractError('upstream stage failed; downstream stopped')
        verify_output(stage,ROOT/output)
    if not dry_run:print('Selected pipeline stages completed with validated required outputs.',flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stages',nargs='+',required=True,choices=list(STAGES))
    p.add_argument('--allow-external',action='store_true')
    p.add_argument('--dry-run',action='store_true')
    args=p.parse_args()
    if sys.prefix==sys.base_prefix and not args.dry_run:raise ContractError('run with project virtual environment interpreter')
    if len(set(args.stages))!=len(args.stages):raise ContractError('duplicate stage selection')
    run_stages(args.stages,args.allow_external,args.dry_run)


if __name__=='__main__':sys.exit(entrypoint(main))
