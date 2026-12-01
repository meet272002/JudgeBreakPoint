"""Administrative projection commands. All inference and provider access stay off."""
import argparse
import json
from pathlib import Path
from .config import Settings
from .repository import Repository
from .execution import SingleWriter


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['init','import','verify','backup','restore','rebuild','reconcile'])
    parser.add_argument('--state-dir',type=Path)
    parser.add_argument('--backup',type=Path)
    args=parser.parse_args()
    settings=Settings(state_dir=args.state_dir) if args.state_dir else Settings.from_env()
    repo=Repository(settings)
    if args.command in {'import','rebuild','reconcile','restore','backup'}:
        with SingleWriter(repo.state/'execution.lock').acquire():
            if args.command=='backup':
                if args.backup is None:parser.error('--backup required')
                repo.db.backup(args.backup)
            elif args.command=='restore':
                if args.backup is None:parser.error('--backup required')
                repo.db.restore(args.backup)
                # Restored DB may predate newer authoritative attempts/results.
                repo.projection.import_all()
            else:repo.projection.import_all(rebuild=args.command=='rebuild')
    result=repo.db.integrity()
    print(json.dumps(result,indent=2))
    return 0 if result['integrity_check']=='ok' and not result['foreign_key_errors'] else 1


if __name__=='__main__':raise SystemExit(main())
