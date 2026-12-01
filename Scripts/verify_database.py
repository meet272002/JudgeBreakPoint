"""Bounded TASK08 database evidence. Synthetic rows never enter operational storage."""
import json
import math
from pathlib import Path
import statistics
import time
from .common import ROOT, serialized
from backend.config import Settings
from backend.repository import Repository, Files, HISTORICAL
from backend.sqlite_store import Store


def timing(call,repetitions=9):
    values=[]
    for _ in range(repetitions):
        start=time.perf_counter();call();values.append((time.perf_counter()-start)*1000)
    return dict(median_ms=statistics.median(values),p95_ms=sorted(values)[math.ceil(.95*len(values))-1],samples_ms=values)


def performance(scratch):
    results=[]
    for count in [200,10000,50000]:
        store=Store(scratch/f'synthetic_{count}.sqlite3')
        rows=[dict(case_id=f'SYNTHETIC_{i:06}',candidate_model=f'SYNTHETIC_C{i%2}',judge_model=f'SYNTHETIC_J{i%3}',
            candidate_request_fingerprint=f'candidate_{i}',judge_request_fingerprint=f'judge_{i}',similarity_request_fingerprint=f'similarity_{i}',
            domain=f'SYNTHETIC_D{i%5}',reasoning_type=f'SYNTHETIC_R{i%4}',raw_cosine_similarity=.5,judge_score=.8,
            normalized_similarity=.75,absolute_disagreement=.8-.75,signed_disagreement=.8-.75,synthetic=True,execution_mode='SYNTHETIC') for i in range(count)]
        start=time.perf_counter()
        with store.transaction() as con:
            con.execute("INSERT INTO experiments VALUES('synthetic',NULL,'SYNTHETIC_CONFIG','SYNTHETIC','SYNTHETIC',0,1,'{}','synthetic','synthetic')")
            store.insert_evaluations(con,'synthetic','SYNTHETIC',rows)
        duration=time.perf_counter()-start
        queries=dict(first_page=lambda:store.evaluations('synthetic',limit=25),
            deep_page=lambda:store.evaluations('synthetic',offset=count-25,limit=25),
            model_filter=lambda:store.evaluations('synthetic',candidate='SYNTHETIC_C0',judge='SYNTHETIC_J0',limit=25),
            domain_reasoning_range=lambda:store.evaluations('synthetic',domain='SYNTHETIC_D0',reasoning='SYNTHETIC_R0',lower=.01,upper=.1,limit=25))
        measured={name:timing(call) for name,call in queries.items()}
        path=scratch/f'synthetic_{count}.jsonl'
        path.write_text(''.join(serialized(r)+'\n' for r in rows),encoding='utf-8')
        comparison={}
        if path.stat().st_size<=8*1024*1024:
            files=Files()
            def old_page(fresh):
                values=files.read(path,True,fresh=fresh)
                return sorted(values,key=lambda r:(r['case_id'],r['candidate_model'],r['judge_model'],r['judge_request_fingerprint']))[:25]
            assert old_page(True)==queries['first_page']()['items']
            comparison=dict(fresh_parse_sort_page=timing(lambda:old_page(True),5),warm_cached_sort_page=timing(lambda:old_page(False),5))
        else:comparison=dict(skipped='Exceeds the existing file repository 8 MiB read contract; no unlimited-file baseline invented.')
        with store.connection() as con:
            con.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            plan=[tuple(r) for r in con.execute("EXPLAIN QUERY PLAN SELECT payload FROM evaluations WHERE experiment_id=? AND candidate_model=? AND judge_model=? ORDER BY case_id,candidate_model,judge_model,judge_fingerprint LIMIT 25",('synthetic','SYNTHETIC_C0','SYNTHETIC_J0'))]
        results.append(dict(record_count=count,provenance='SYNTHETIC_DATABASE_ONLY_NO_INFERENCE',import_seconds=duration,
            database_bytes=store.path.stat().st_size,source_file_bytes=path.stat().st_size,queries=measured,old_file_comparison=comparison,query_plan=plan))
    return results


def main():
    scratch=ROOT/'.local-tmp/task08/evidence'
    scratch.mkdir(parents=True,exist_ok=False)
    repo=Repository(Settings(state_dir=scratch/'historical'))
    start=time.perf_counter();first=repo.projection.import_all();first_seconds=time.perf_counter()-start
    start=time.perf_counter();second=repo.projection.import_all();second_seconds=time.perf_counter()-start
    assert first==second
    exact={}
    for identifier in HISTORICAL:
        source=repo.projection.catalog().rows(identifier)
        stored=repo.db.evaluations(identifier,limit=1000)['items']
        index={r['judge_request_fingerprint']:r for r in source}
        assert all(index[r['judge_request_fingerprint']]==r for r in stored) and len(stored)==len(source)
        exact[identifier]=dict(records=len(stored),all_merged_fields_exact=True,
            role_counts={t:None for t in []},config_fingerprint=repo.db.record('experiments',identifier)['config_fingerprint'])
        with repo.db.connection() as con:
            exact[identifier]['role_counts']={t:con.execute(f'SELECT count(*) FROM {t} WHERE experiment_id=?',(identifier,)).fetchone()[0] for t in ['candidate_outputs','judge_evaluations','semantic_comparisons','jobs','attempts']}
    try:repo.projection.import_all(rebuild=True,fail_after=1)
    except InterruptedError:pass
    else:raise AssertionError('interruption not raised')
    assert repo.db.integrity()==first
    backup=scratch/'snapshot.backup.sqlite3';repo.db.backup(backup)
    with repo.db.transaction() as con:con.execute("DELETE FROM metrics WHERE experiment_id='task05'")
    repo.db.restore(backup);assert repo.db.integrity()==first
    rebuilt=repo.projection.import_all(rebuild=True);assert rebuilt==first
    # One final preservation check reuses the accepted TASK07 hash manifest.
    import hashlib
    preservation=json.loads((ROOT/'docs/task07/PRESERVATION_BEFORE.json').read_text())
    hashes=preservation['historical_sha256']
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==sha for p,sha in hashes.items())
    provider_expected=preservation['provider_integration_sha256']
    provider_actual=hashlib.sha256((ROOT/'Scripts/api.py').read_bytes()).hexdigest()
    assert provider_actual==provider_expected
    output=dict(status='PASS',integrity=first,schema_table_count_including_migrations=13,historical_snapshots=exact,
        import_idempotent=True,first_import_seconds=first_seconds,second_import_seconds=second_seconds,
        interrupted_import_rollback='PASS',backup_restore='PASS',transactional_rebuild='PASS',
        historical_files_preserved=len(hashes),provider_api_sha256=provider_actual,
        inference_calls=0,dependencies_added=0,live_execution_enabled=False,performance=performance(scratch),
        limitations=['Synthetic retrieval is not inference throughput.','Warm local single-process queries; nine repetitions, no concurrent stress test.',
            'Files/ledgers/checkpoints are authoritative; SQLite is a rebuildable query projection.',
            'Read signatures use size/mtime; use explicit import/rebuild for forensic revalidation.',
            'References remain unreviewed; disagreement does not establish judge failure.'])
    path=ROOT/'docs/task08/DATABASE_MEASUREMENTS.json';path.write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in output.items() if k not in {'performance','historical_snapshots'}},indent=2))


if __name__=='__main__':main()
