"""Actual local OS-lock/accepted-checkpoint check, without executing any job."""
import argparse
import json
from pathlib import Path
import platform
from Scripts.common import ROOT
from Scripts.scheduling import status
from backend.execution import SingleWriter
from backend.repository import ApiError


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args();out=args.output.resolve()
    if out.exists() or not out.is_relative_to(ROOT):p.error('new project-local evidence required')
    path=ROOT/'.local-tmp/task10/posix-lock/execution.lock';a,b=SingleWriter(path),SingleWriter(path);blocked=False
    with a.acquire():
        try:
            with b.acquire():pass
        except ApiError as exc:blocked=exc.status==409 and exc.code=='EXECUTION_BUSY'
    assert blocked
    with b.acquire():pass
    checkpoint=status(ROOT/'experiment_runs/task05_recovery_v1/checkpoint.json')
    assert checkpoint['completed']==checkpoint['planned']==400 and checkpoint['failed']==checkpoint['unknown']==0
    result=dict(status='PASS',system=platform.system(),competing_writer_rejected=True,lock_released=True,accepted_checkpoint=checkpoint,executed_jobs=0,hosted_calls=0)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,indent=2))


if __name__=='__main__':main()
