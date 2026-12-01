"""Explicitly authorized streaming acquisition; never downloads on import/help."""
import argparse
from pathlib import Path
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent));__package__='Scripts'
from .common import ROOT,ContractError,atomic_jsonl,check_output_policy,entrypoint,output_options,positive_int
DEFAULT_OUTPUT=ROOT/'data/pilots/task03/raw/reddit_raw.jsonl'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    p.add_argument('--samples',type=positive_int,default=10)
    from .dataset.acquisition import REVISION,FILES,acquire
    p.add_argument('--revision',default=REVISION)
    p.add_argument('--seed',type=int,default=635)
    p.add_argument('--shuffle-buffer',type=positive_int,default=128)
    p.add_argument('--max-scan',type=positive_int,default=5000)
    p.add_argument('--max-seconds',type=float,default=120)
    p.add_argument('--max-bytes',type=positive_int,default=20*1024*1024)
    p.add_argument('--source-files',nargs='+',choices=FILES,default=list(FILES))
    p.add_argument('--subreddits',nargs='*',default=[])
    p.add_argument('--domains',nargs='*',default=[])
    p.add_argument('--max-per-domain',type=positive_int)
    p.add_argument('--governance-approval',type=Path,help='Local reviewed usage decision; none is shipped or inferred.')
    p.add_argument('--allow-network',action='store_true',help='Explicitly authorize upstream dataset access.')
    output_options(p);args=p.parse_args()
    if args.limit:args.samples=min(args.samples,args.limit)
    manifest=acquire(args)
    print(f"Acquisition published {manifest['rows_written']} records.",flush=True)


if __name__=='__main__':sys.exit(entrypoint(main))
