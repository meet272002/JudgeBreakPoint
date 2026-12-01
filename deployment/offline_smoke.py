"""Actual offline SQLite/dataset/merge/recovery smoke; stdlib only, no inference."""
import argparse
import json
from pathlib import Path
import platform
import sys
from Scripts.common import ROOT
from backend.config import Settings
from backend.repository import Repository


def run(state):
    repo=Repository(Settings(state_dir=state))
    first=repo.projection.import_all();second=repo.projection.import_all()
    assert first==second and first['integrity_check']=='ok' and not first['foreign_key_errors']
    counts={identifier:repo.db.evaluations(identifier)['total'] for identifier in ['task04a','task04b','task05']}
    assert counts=={'task04a':10,'task04b':198,'task05':200}
    source=repo.projection.catalog().rows('task05')
    stored=repo.db.evaluations('task05',limit=1000)['items']
    assert {r['judge_request_fingerprint']:r for r in source}=={r['judge_request_fingerprint']:r for r in stored}
    from Scripts.merge_results import merge
    merged=state/'offline-merged.jsonl'
    merge(ROOT/'experiment_runs/task05_recovery_v1/gpt_oss_baseline_bounded.judge.jsonl',ROOT/'experiment_runs/task05_recovery_v1/similarity.jsonl',merged)
    rows=[json.loads(line) for line in merged.read_text().splitlines()]
    expected={r['judge_request_fingerprint']:r for r in source}
    fields=['case_id','candidate_request_fingerprint','judge_score','raw_cosine_similarity','normalized_similarity','absolute_disagreement','signed_disagreement']
    assert len(rows)==100 and all(all(r[k]==expected[r['judge_request_fingerprint']][k] for k in fields) for r in rows)
    backup=state/'smoke.backup.sqlite3';repo.db.backup(backup)
    with repo.db.transaction() as con:con.execute("DELETE FROM metrics WHERE experiment_id='task05'")
    repo.db.restore(backup);assert repo.db.integrity()==first
    return dict(status='PASS',system=platform.system(),python=platform.python_version(),
        dataset_cases=first['counts']['cases'],historical_counts=counts,canonical_records_exact=200,
        offline_remerged_records=100,idempotent_import=True,integrity=first,backup_restore=True,
        scope='Local offline validation/import/merge/SQLite recovery; no model or provider execution',hosted_calls=0)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--state-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    state=args.state_dir.resolve();output=args.output.resolve()
    if state.exists() or not state.is_relative_to(ROOT/'.local-tmp') or not output.is_relative_to(ROOT) or output.exists():p.error('new private state and project-local evidence paths required')
    result=run(state);output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,indent=2))


if __name__=='__main__':main()
