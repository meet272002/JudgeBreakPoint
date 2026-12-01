"""SQLite projection invariants; no network, inference or historical mutation."""
from copy import deepcopy
import json
import sqlite3
import pytest
from backend.config import Settings
from backend.repository import Repository, HISTORICAL
from Scripts.common import ContractError


@pytest.fixture(scope='module')
def repo(tmp_path_factory):
    r=Repository(Settings(state_dir=tmp_path_factory.mktemp('sqlite')))
    r.projection.import_all()
    return r


def test_versioned_schema_and_foreign_keys(repo):
    report=repo.db.integrity()
    assert report['schema_version']==1 and report['journal_mode']=='wal'
    assert report['integrity_check']=='ok' and report['foreign_key_errors']==[]
    with repo.db.connection() as con:
        assert con.execute('PRAGMA foreign_keys').fetchone()[0]==1
        assert con.execute('PRAGMA busy_timeout').fetchone()[0]==2000
        assert con.execute('SELECT count(*) FROM schema_migrations').fetchone()[0]==1


@pytest.mark.parametrize('identifier,count',[('task04a',10),('task04b',198),('task05',200)])
def test_exact_historical_equivalence(repo,identifier,count):
    file_rows=repo.projection.catalog().rows(identifier)
    stored=repo.db.evaluations(identifier,limit=1000)
    assert stored['total']==count
    expected={r['judge_request_fingerprint']:r for r in file_rows}
    for row in stored['items']:
        # Public projection preserves complete merged values and identity fields.
        assert row==expected[row['judge_request_fingerprint']]
    metadata=repo.db.payload('experiments',identifier)
    assert metadata['canonical']==(identifier=='task05') and metadata['read_only']


def test_idempotent_second_import_and_interrupted_rebuild(repo):
    before=repo.db.counts()
    repo.projection.import_all()
    assert repo.db.counts()==before
    with pytest.raises(InterruptedError):repo.projection.import_all(rebuild=True,fail_after=1)
    assert repo.db.counts()==before
    assert repo.db.evaluations('task05')['total']==200


def test_backup_restore_and_rebuild(repo):
    before=repo.db.counts();backup=repo.state/'committed.backup.sqlite3'
    repo.db.backup(backup)
    with repo.db.transaction() as con:con.execute("DELETE FROM metrics WHERE experiment_id='task05'")
    # Registered read-only research snapshots extend the catalog. Deleting one
    # experiment's metric must remove exactly one row, regardless of catalog size.
    assert repo.db.counts()['metrics']==before['metrics']-1
    repo.db.restore(backup)
    assert repo.db.counts()==before
    repo.projection.import_all(rebuild=True)
    assert repo.db.counts()==before
    assert repo.db.integrity()['foreign_key_errors']==[]


def test_constraints_and_transaction_rollback(repo):
    before=repo.db.counts()
    with pytest.raises(sqlite3.IntegrityError),repo.db.transaction() as con:
        con.execute("DELETE FROM metrics WHERE experiment_id='task05'")
        con.execute("INSERT INTO attempts VALUES('missing',1,'key','SUCCEEDED','{}')")
    assert repo.db.counts()==before
    with pytest.raises(sqlite3.IntegrityError),repo.db.transaction() as con:
        con.execute('INSERT INTO evaluations SELECT * FROM evaluations LIMIT 1')
    with pytest.raises(sqlite3.IntegrityError),repo.db.transaction() as con:
        con.execute("UPDATE evaluations SET signed_disagreement=0.99 WHERE experiment_id='task05'")


def test_filters_pagination_injection_and_no_jsonl_scan(repo,monkeypatch):
    rows=sorted(repo.projection.catalog().rows('task05'),key=lambda r:(r['case_id'],r['candidate_model'],r['judge_model'],r['judge_request_fingerprint']))
    r=rows[0]
    def forbidden(*a,**kw):raise AssertionError('warm queries must not read whole files')
    monkeypatch.setattr(repo.files,'read',forbidden)
    repo.projection.ensure('task05')
    assert repo.db.evaluations('task05',offset=13,limit=7)['items']==rows[13:20]
    expected=[v for v in rows if v['candidate_model']==r['candidate_model'] and v['judge_model']==r['judge_model'] and v['domain']==r['domain'] and v['reasoning_type']==r['reasoning_type'] and .1<=v['absolute_disagreement']<=.9]
    result=repo.db.evaluations('task05',candidate=r['candidate_model'],judge=r['judge_model'],domain=r['domain'],reasoning=r['reasoning_type'],lower=.1,upper=.9)
    assert result['items']==expected
    assert repo.db.evaluations('task05',candidate="' OR 1=1 --")['total']==0
    assert repo.db.cases('authored_v1',domain="'; DROP TABLE cases;--")['total']==0
    assert repo.db.counts()['cases']==50


@pytest.mark.parametrize('field',['raw_cosine_similarity','judge_score','normalized_similarity','absolute_disagreement','signed_disagreement','candidate_response_sha256','reference_answer_sha256','case_id','embedding_revision','judge_model'])
def test_corrupt_actual_rejected(repo,field):
    bundle=repo.projection.bundle('task04a',*repo.projection.source_paths('task04a'))
    bad=deepcopy(bundle)
    bad['evaluations'][0][field]=.123 if field in {'raw_cosine_similarity','judge_score','normalized_similarity','absolute_disagreement','signed_disagreement'} else 'CORRUPT'
    with pytest.raises(ContractError):repo.projection.validate_actual(bad)


def test_configuration_immutable_and_secrets_omitted(repo):
    bundle=repo.projection.bundle('task04a',*repo.projection.source_paths('task04a'))
    bundle['config']='changed'
    with pytest.raises(ContractError),repo.db.transaction() as con:repo.db.apply_experiment(con,bundle)
    with repo.db.connection() as con:
        for table in ['candidate_outputs','judge_evaluations','semantic_comparisons']:
            for row in con.execute(f'SELECT payload FROM {table}'):
                assert 'request_payload' not in json.loads(row[0])


def test_stale_projection_reconciles_and_preserves_files(repo):
    # A committed backup/index may be older than files; signatures explicitly
    # invalidate projection snapshots, which can be rebuilt without rewriting files.
    digest=repo.db.record('experiments','task05')['source_digest']
    with repo.db.transaction() as con:con.execute("UPDATE experiments SET signature='STALE' WHERE id='task05'")
    repo.projection.ensure('task05')
    assert repo.db.record('experiments','task05')['signature']!='STALE'
    assert repo.db.record('experiments','task05')['source_digest']==digest


def test_reader_allows_atomic_publication(repo):
    from concurrent.futures import ThreadPoolExecutor
    from backend.repository import shared_bytes
    path=repo.state/'atomic.json'
    repo.write(path,{'version':0})
    def read_many():
        for _ in range(100):assert json.loads(shared_bytes(path))['version']>=0
    with ThreadPoolExecutor(max_workers=2) as pool:
        future=pool.submit(read_many)
        for i in range(25):repo.write(path,{'version':i})
        future.result()


@pytest.mark.parametrize('persistent',[False,True])
def test_bounded_publication_retry_preserves_old_file(repo,monkeypatch,persistent):
    import os
    from Scripts import common
    if os.name!='nt':pytest.skip('Windows sharing violation handling')
    path=repo.state/f'retry_{persistent}.json'
    repo.write(path,{'version':0})
    original=os.replace;attempts=[]
    def replace(source,target):
        attempts.append(1)
        if persistent or len(attempts)<3:
            exc=PermissionError('simulated sharing violation');exc.winerror=32;raise exc
        return original(source,target)
    monkeypatch.setattr(os,'replace',replace)
    monkeypatch.setattr(common.time,'sleep',lambda _:None)
    if persistent:
        with pytest.raises(PermissionError):repo.write(path,{'version':1})
        assert json.loads(path.read_text())=={'version':0} and len(attempts)==51
    else:
        repo.write(path,{'version':1})
        assert json.loads(path.read_text())=={'version':1} and len(attempts)==3
