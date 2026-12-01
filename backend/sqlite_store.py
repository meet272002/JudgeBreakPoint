"""Small, connection-per-operation SQLite projection. No ORM or extra dependencies."""
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
from Scripts.common import ROOT, serialized, utc_now, ContractError

TABLES=('datasets','cases','experiments','candidate_outputs','judge_evaluations','semantic_comparisons','evaluations','jobs','attempts','metrics','artifacts','benchmarks')


class Store:
    def __init__(self,path):
        self.path=Path(path).resolve()
        if not self.path.is_relative_to(ROOT/'.local-tmp'):raise ValueError('operational SQLite files belong under .local-tmp')
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connection() as con:
            self.journal_mode=con.execute('PRAGMA journal_mode=WAL').fetchone()[0]
            version=con.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0,1):raise ContractError('unsupported database schema version')
            if version==0:
                schema=Path(__file__).with_name('schema.sql').read_text()
                try:con.executescript('BEGIN IMMEDIATE;\n'+schema+"\nINSERT INTO schema_migrations VALUES(1,datetime('now')); PRAGMA user_version=1; COMMIT;")
                except BaseException:con.rollback();raise
            # Cover pagination predicates in source order. Deep OFFSET pages
            # can skip index entries without fetching every preceding JSON row.
            # Additive and idempotent for existing schema-v1 projections.
            con.execute('CREATE INDEX IF NOT EXISTS evaluations_page ON evaluations(experiment_id,case_id,candidate_model,judge_model,judge_fingerprint,absolute_disagreement,domain,reasoning)')

    @contextmanager
    def connection(self):
        con=sqlite3.connect(self.path,timeout=2,isolation_level=None)
        con.row_factory=sqlite3.Row
        con.execute('PRAGMA foreign_keys=ON');con.execute('PRAGMA busy_timeout=2000')
        try:yield con
        finally:con.close()

    @contextmanager
    def transaction(self):
        with self.connection() as con:
            con.execute('BEGIN IMMEDIATE')
            try:yield con;con.commit()
            except BaseException:con.rollback();raise

    def record(self,table,identifier):
        if table not in {'datasets','experiments','benchmarks','metrics'}:raise ValueError('invalid table')
        column='experiment_id' if table=='metrics' else 'id'
        with self.connection() as con:
            row=con.execute(f'SELECT * FROM {table} WHERE {column}=?',(identifier,)).fetchone()
            return dict(row) if row else None

    def payload(self,table,identifier):
        row=self.record(table,identifier)
        return json.loads(row['payload']) if row else None

    def cases(self,dataset,offset=0,limit=100,domain=None,reasoning=None):
        where=['dataset_id=?'];params=[dataset]
        for column,value in [('domain',domain),('reasoning',reasoning)]:
            if value is not None:where.append(column+'=?');params.append(value)
        return self._page('cases',' AND '.join(where),params,'case_id',offset,limit)

    def evaluations(self,identifier,offset=0,limit=100,candidate=None,judge=None,domain=None,reasoning=None,lower=0,upper=1):
        where=['experiment_id=?','absolute_disagreement BETWEEN ? AND ?'];params=[identifier,lower,upper]
        for column,value in [('candidate_model',candidate),('judge_model',judge),('domain',domain),('reasoning',reasoning)]:
            if value is not None:where.append(column+'=?');params.append(value)
        return self._page('evaluations',' AND '.join(where),params,'case_id,candidate_model,judge_model,judge_fingerprint',offset,limit)

    def _page(self,table,where,params,order,offset,limit):
        with self.connection() as con:
            # One read transaction makes count and page mutually consistent under WAL.
            con.execute('BEGIN')
            total=con.execute(f'SELECT count(*) FROM {table} WHERE {where}',params).fetchone()[0]
            if table=='evaluations':
                # Page compact index entries first, then fetch only this page's
                # payloads. Preserve ordering and the same count/read snapshot.
                rows=con.execute(f'SELECT payload FROM evaluations WHERE rowid IN (SELECT rowid FROM evaluations WHERE {where} ORDER BY {order} LIMIT ? OFFSET ?) ORDER BY {order}',params+[limit,offset]).fetchall()
            else:
                rows=con.execute(f'SELECT payload FROM {table} WHERE {where} ORDER BY {order} LIMIT ? OFFSET ?',params+[limit,offset]).fetchall()
            return dict(items=[json.loads(r[0]) for r in rows],total=total,offset=offset,limit=limit)

    def experiments(self,offset=0,limit=100):
        return self._page('experiments',"kind IN ('ACTUAL','MOCK')",[],'read_only DESC,id',offset,limit)

    def job_status(self,identifier):
        with self.connection() as con:
            counts={r[0]:r[1] for r in con.execute('SELECT state,count(*) FROM jobs WHERE experiment_id=? GROUP BY state',(identifier,))}
            attempts=con.execute('SELECT count(*) FROM attempts WHERE experiment_id=?',(identifier,)).fetchone()[0]
            unknown=con.execute("SELECT count(*) FROM attempts WHERE experiment_id=? AND status IN ('STARTED_OUTCOME_UNKNOWN','REQUEST_OUTCOME_UNKNOWN','INTERRUPTED_OUTCOME_UNKNOWN')",(identifier,)).fetchone()[0]
        return counts,attempts,unknown

    def counts(self):
        with self.connection() as con:return {t:con.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in TABLES}

    def integrity(self):
        with self.connection() as con:
            return dict(integrity_check=con.execute('PRAGMA integrity_check').fetchone()[0],
                foreign_key_errors=[tuple(r) for r in con.execute('PRAGMA foreign_key_check')],schema_version=con.execute('PRAGMA user_version').fetchone()[0],
                journal_mode=con.execute('PRAGMA journal_mode').fetchone()[0],counts=self.counts())

    def backup(self,destination):
        dest=Path(destination).resolve()
        if dest.exists() or not dest.is_relative_to(ROOT/'.local-tmp'):raise ValueError('new private backup path required')
        dest.parent.mkdir(parents=True,exist_ok=True)
        with self.connection() as source:
            target=sqlite3.connect(dest)
            try:source.backup(target)
            finally:target.close()

    def restore(self,backup):
        # Caller holds the execution writer lock. The backup API copies a committed
        # database snapshot; subsequent reconciliation handles newer file ledgers.
        path=Path(backup).resolve()
        if path==self.path or not path.is_relative_to(ROOT/'.local-tmp'):raise ValueError('private backup path required')
        source=sqlite3.connect(f'{path.as_uri()}?mode=ro',uri=True,timeout=2)
        try:
            if source.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or source.execute('PRAGMA user_version').fetchone()[0]!=1 or source.execute('PRAGMA foreign_key_check').fetchall():raise ContractError('invalid backup')
            with self.connection() as target:source.backup(target)
        finally:source.close()

    def apply_dataset(self,con,bundle):
        old=con.execute('SELECT manifest_id FROM datasets WHERE id=?',(bundle['id'],)).fetchone()
        if old and old[0]!=bundle['manifest_id']:raise ContractError('dataset manifest identity changed')
        con.execute('INSERT INTO datasets VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET manifest_id=excluded.manifest_id,payload=excluded.payload,signature=excluded.signature,source_digest=excluded.source_digest',
            (bundle['id'],bundle['manifest_id'],serialized(bundle['metadata']),bundle['signature'],bundle['digest']))
        con.executemany('INSERT INTO cases VALUES(?,?,?,?,?,?,?) ON CONFLICT(dataset_id,case_id) DO UPDATE SET payload=excluded.payload,domain=excluded.domain,reasoning=excluded.reasoning',[(bundle['id'],r['case_id'],r['case_fingerprint'],r.get('reference_answer_sha256'),r.get('domain'),r.get('reasoning_type'),serialized(r)) for r in bundle['cases']])

    def apply_experiment(self,con,b):
        old=con.execute('SELECT config_fingerprint FROM experiments WHERE id=?',(b['id'],)).fetchone()
        if old and old[0]!=b['config']:raise ContractError('immutable experiment configuration changed')
        # Explicit child deletion order avoids breaking foreign keys during refresh.
        for table in ['evaluations','judge_evaluations','semantic_comparisons','candidate_outputs','jobs','attempts','metrics','artifacts']:
            con.execute(f'DELETE FROM {table} WHERE experiment_id=?',(b['id'],))
        con.execute('INSERT INTO experiments VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,signature=excluded.signature,source_digest=excluded.source_digest',
            (b['id'],b.get('dataset','authored_v1'),b['config'],b['kind'],b['mode'],int(b['metadata']['canonical']),int(b['metadata']['read_only']),serialized(b['metadata']),b['signature'],b['digest']))
        for r in b['candidate']:
            con.execute('INSERT INTO candidate_outputs VALUES(?,?,?,?,?,?,?)',(b['id'],r['request_fingerprint'],b['dataset'],r['case_id'],r['candidate_model'],r['candidate_response_sha256'],serialized(r)))
        for table,role in [('judge_evaluations','judge'),('semantic_comparisons','similarity')]:
            con.executemany(f'INSERT INTO {table} VALUES(?,?,?,?,?)',[(b['id'],r['request_fingerprint'],r['candidate_request_fingerprint'],r['request_payload_sha256'],serialized(r)) for r in b[role]])
        self.insert_evaluations(con,b['id'],b['kind'],b['evaluations'])
        con.executemany('INSERT INTO jobs VALUES(?,?,?,?,?)',[(b['id'],r['job_id'],r['state'],r.get('spec_sha256'),serialized(r)) for r in b['jobs']])
        con.executemany('INSERT INTO attempts VALUES(?,?,?,?,?)',[(b['id'],r['attempt_number'],r['logical_request_fingerprint'],r['status'],serialized(r)) for r in b['attempts']])
        con.execute('INSERT INTO metrics VALUES(?,?)',(b['id'],serialized(b['metrics'])))
        con.executemany('INSERT INTO artifacts VALUES(?,?,?)',[(b['id'],k,serialized(v)) for k,v in b['artifacts'].items()])

    def insert_evaluations(self,con,identifier,kind,rows):
        con.executemany('INSERT INTO evaluations VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',[
            (identifier,kind,r['judge_request_fingerprint'],r['similarity_request_fingerprint'],
             r['candidate_request_fingerprint'] if kind=='ACTUAL' else None,r['judge_request_fingerprint'] if kind=='ACTUAL' else None,
             r['similarity_request_fingerprint'] if kind=='ACTUAL' else None,r['case_id'],r['candidate_model'],r['judge_model'],
             r.get('domain'),r.get('reasoning_type'),r['raw_cosine_similarity'],r['judge_score'],r['normalized_similarity'],
             r['absolute_disagreement'],r['signed_disagreement'],serialized(r)) for r in rows])
