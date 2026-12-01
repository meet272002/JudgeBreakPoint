"""Incremental SQLite WAL/FULL job state; immutable v2 manifest, v1 reader."""
from collections import Counter
import json,sqlite3,time
from pathlib import Path
from .common import ContractError,atomic_jsonl,strict_loads,serialized,utc_now
from .identity import fingerprint

SCHEMA='jbp-job-checkpoint-v2'
STATES={'PENDING','READY','RUNNING','SUCCEEDED','RETRYABLE','EXHAUSTED','BLOCKED_DEPENDENCY','UNKNOWN_OUTCOME'}

def database(path):return Path(str(path)+'.sqlite3')
def manifest(path):
    value=strict_loads(Path(path).read_text())
    if value.get('schema')==SCHEMA:
        expected=value.pop('manifest_sha256',None)
        if value.get('database')!=database(path).name or fingerprint(value)!=expected:raise ContractError('checkpoint manifest changed')
        value['manifest_sha256']=expected
    return value

def connect(path,readonly=False):
    db=database(path)
    if db.is_symlink():raise ContractError('invalid checkpoint database path')
    return sqlite3.connect(f'{db.resolve().as_uri()}?mode=ro',uri=True,timeout=2) if readonly else sqlite3.connect(db,timeout=2)

def read_checkpoint(path):
    value=manifest(path)
    if value.get('schema')!=SCHEMA:return value
    try:
        with connect(path,True) as con:
            con.execute('BEGIN');meta=dict(con.execute('SELECT key,value FROM meta'));rows=[]
            for key,state,payload,digest in con.execute('SELECT id,state,payload,sha256 FROM jobs ORDER BY position'):
                row=strict_loads(payload)
                if row.get('job_id')!=key or row.get('state')!=state or state not in STATES or fingerprint(row)!=digest:raise ContractError('corrupt checkpoint job record')
                rows.append(row)
            if value.get('plan_sha256') and (meta.get('plan_sha256')!=value['plan_sha256'] or fingerprint({r['job_id']:r['spec_sha256'] for r in rows})!=value['plan_sha256']):raise ContractError('checkpoint database/manifest identity differs')
        return dict(schema='jbp-job-checkpoint-v1',jobs=rows,counts=dict(Counter(r['state'] for r in rows)),quota_wait_seconds=float(meta['quota_wait_seconds']),updated_at_utc=meta['updated_at_utc'])
    except (sqlite3.DatabaseError,KeyError):raise ContractError('checkpoint database invalid; preserve for recovery') from None

class Checkpoint:
    def __init__(self,path,rows,wait):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True);self.metrics=Counter();self.plan_sha256=fingerprint({key:r['spec_sha256'] for key,r in rows.items()})
        if not self.path.exists() and database(path).exists():raise ContractError('orphan checkpoint database; explicit recovery required')
        self.con=connect(path);self.con.execute('PRAGMA journal_mode=WAL');self.con.execute('PRAGMA synchronous=FULL');self.con.execute('PRAGMA busy_timeout=2000')
        self.con.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,position INTEGER NOT NULL,state TEXT NOT NULL,payload TEXT NOT NULL,sha256 TEXT NOT NULL)')
        self.con.execute('CREATE INDEX IF NOT EXISTS jobs_state ON jobs(state)');self.con.execute('CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)');self.con.commit()
        self.con.execute('BEGIN IMMEDIATE');self.con.execute('DELETE FROM jobs')
        try:
            for position,row in enumerate(rows.values()):self._put(row,position)
            self._meta(wait);self._commit()
        except BaseException:self.con.rollback();raise
        header=dict(schema=SCHEMA,database=database(path).name,plan_sha256=self.plan_sha256,jobs=list(rows.values()),state_source='SQLite WAL/FULL; jobs is an initialization manifest, not live state')
        header['manifest_sha256']=fingerprint(header);atomic_jsonl(path,[header])
    def _put(self,row,position=None):
        t=time.perf_counter();payload=serialized(row);digest=fingerprint(row);self.metrics['serialization_seconds']+=time.perf_counter()-t
        if position is None:self.con.execute('UPDATE jobs SET state=?,payload=?,sha256=? WHERE id=?',(row['state'],payload,digest,row['job_id']))
        else:self.con.execute('INSERT INTO jobs VALUES(?,?,?,?,?)',(row['job_id'],position,row['state'],payload,digest))
        self.metrics['rows_written']+=1;self.metrics['serialized_bytes']+=len(payload.encode())
    def _meta(self,wait):
        self.con.executemany('INSERT INTO meta VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',[('quota_wait_seconds',str(wait)),('updated_at_utc',utc_now()),('plan_sha256',self.plan_sha256)])
    def _commit(self):
        t=time.perf_counter();self.con.commit();self.metrics['commit_including_sync_seconds']+=time.perf_counter()-t;self.metrics['commits']+=1
    def save(self,rows,dirty,wait):
        t=time.perf_counter();self.con.execute('BEGIN IMMEDIATE')
        try:
            for key in dirty:self._put(rows[key])
            self._meta(wait);self._commit()
        except BaseException:self.con.rollback();raise
        self.metrics['publication_seconds']+=time.perf_counter()-t
    def compact(self):
        # SQLite's own atomic WAL checkpoint, never rewrite/delete files by hand.
        return self.con.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
    def close(self):self.con.close()
