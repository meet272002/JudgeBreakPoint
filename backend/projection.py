"""Idempotent, transactional import/reconciliation from authoritative files."""
import hashlib
import json
import math
from pathlib import Path
from threading import RLock
from Scripts.common import ROOT, ContractError, result_contract
from Scripts.identity import fingerprint, registered_text_fingerprint
from .repository import HISTORICAL, shared_bytes


def signature(paths):
    return fingerprint([(str(p),p.stat().st_size,p.stat().st_mtime_ns) for p in paths if p.is_file()])


def digest(paths):return fingerprint([(str(p),hashlib.sha256(shared_bytes(p)).hexdigest()) for p in paths if p.is_file()])


def public(row):
    # No request messages, approval records, auth headers or credential-bearing
    # configuration are needed in this query projection.
    denied={'request_payload','api_key','operator_token','authorization','GROQ_API_KEY','account_evidence','owner_approval','usage_authorization','annotation_provenance','label_evidence'}
    if isinstance(row,dict):return {k:public(v) for k,v in row.items() if k not in denied}
    if isinstance(row,list):return [public(v) for v in row]
    return row


class Projection:
    def __init__(self,repo):self.repo=repo;self.store=repo.db;self.lock=RLock()

    def catalog(self):
        from .services import Catalog
        return Catalog(self.repo,file_only=True)

    def dataset_bundle(self):
        catalog=self.catalog();rows=catalog.cases(validate=True)
        paths=[ROOT/'benchmarks/authored_v1/cases.jsonl',ROOT/'benchmarks/authored_v1/dataset_manifest.json']
        manifest=self.repo.files.read(paths[1])
        if len(rows)!=manifest['core']['eligible_case_count'] or {r['case_id'] for r in rows}!={r['case_id'] for r in manifest['core']['case_index']}:
            raise ContractError('dataset is incomplete or has duplicate cases')
        return dict(id='authored_v1',manifest_id=catalog.dataset('authored_v1')['manifest_id'],metadata=catalog.dataset('authored_v1'),
            cases=public(rows),signature=signature(paths),digest=digest(paths))

    def ensure_dataset(self):
        paths=[ROOT/'benchmarks/authored_v1/cases.jsonl',ROOT/'benchmarks/authored_v1/dataset_manifest.json']
        with self.lock:
            old=self.store.record('datasets','authored_v1')
            if old and old['signature']==signature(paths):return
            bundle=self.dataset_bundle()
            with self.store.transaction() as con:self.store.apply_dataset(con,bundle)

    def source_paths(self,identifier):
        root=self.repo.historical(identifier) or self.repo.directory(identifier)
        roots=[root]
        if identifier not in HISTORICAL and not self.repo.registered_run(identifier) and self.repo.definition(identifier)['configuration']['spec']['execution_kind']=='LIVE':roots.append(ROOT/'experiment_runs'/identifier)
        # The projection depends on structured publications, not figure bytes.
        # Avoid recursively stat-ing hundreds of immutable image/artifact files
        # on every page. Explicit import refreshes artifact metadata as well.
        paths=[]
        for source in roots:
            paths.extend(source.glob('*.json'))
            paths.extend(source.glob('*.jsonl'))
            paths.extend(p for p in source.glob('checkpoint.json.sqlite3*') if not p.name.endswith('-shm'))
            for analysis in source.glob('*.analysis'):paths.extend(analysis.glob('*.json'))
            paths.extend((source/'cross_judge').glob('*.json'))
        paths=sorted(set(paths))
        return root,paths

    def bundle(self,identifier,root,paths):
        catalog=self.catalog();registered=self.repo.registered_run(identifier);actual=identifier in HISTORICAL or bool(registered);meta=catalog.experiment(identifier)
        if registered:
            marker=self.repo.files.read(root/'registration.json')
            encodings=marker.get('release_text_hash_encodings',{});raw_hashes=marker.get('release_raw_sha256',{})
            if (encodings or raw_hashes) and (set(encodings)!=set(marker['files']) or set(raw_hashes)!=set(marker['files'])):raise ContractError('Incomplete release encoding/raw hash manifest')
            for name,expected in marker['files'].items():
                path=(root/name).resolve()
                if not path.is_relative_to(root.resolve()):raise ContractError('Registered provider files changed')
                if encodings:
                    raw=shared_bytes(path)
                    if hashlib.sha256(raw).hexdigest()!=raw_hashes[name] or registered_text_fingerprint(raw,encodings[name])!=expected:raise ContractError('Registered provider files changed')
                elif fingerprint(path.read_text())!=expected:raise ContractError('Registered provider files changed')
        configuration=self.repo.files.read(root/'run_context.json') if actual else self.repo.definition(identifier)
        conf=fingerprint(configuration) if actual else configuration['config_fingerprint']
        kind=('MOCK' if meta['provenance']['synthetic'] else 'ACTUAL') if registered else 'ACTUAL' if actual else configuration['configuration']['spec']['execution_kind']
        if kind=='LIVE':kind='ACTUAL'
        output=root if actual or kind!='ACTUAL' else ROOT/'experiment_runs'/identifier
        b=dict(id=identifier,dataset='authored_v1',config=conf,kind=kind,mode=meta['provenance']['experiment_mode'],metadata=meta,
            signature=signature(paths),digest=digest(paths),candidate=[],judge=[],similarity=[],evaluations=catalog.rows(identifier),
            jobs=[],attempts=[],metrics=catalog.metrics(identifier),artifacts={})
        if kind=='ACTUAL':
            files=[('candidate','candidate.jsonl'),('similarity','similarity.jsonl')]+[('judge',p.name) for p in sorted(output.glob('*.judge.jsonl'))]
            for role,name in files:
                rows=self.repo.files.read(output/name,True,fresh=True)
                for row in rows:
                    result_contract(row,role)
                    if row['status']!='success':raise ContractError('failed output is not a successful result projection')
                b[role].extend(rows)
            self.validate_actual(b)
        else:
            self.validate_values(b['evaluations'],kind)
        checkpoint=self.repo.files.read(output/'checkpoint.json',fresh=True)
        b['jobs']=public(checkpoint.get('jobs',[])) if checkpoint else []
        ledger=output/('provider_attempts.jsonl' if kind=='ACTUAL' else 'mock_provider_attempts.jsonl')
        fields={'attempt_number','logical_request_fingerprint','model','status','started_at_utc','ended_at_utc','http_status','error_category','reserved_tokens','estimated_input_tokens','token_usage','wall_ms'}
        b['attempts']=[{k:v for k,v in r.items() if k in fields} for r in self.repo.files.read(ledger,True,fresh=True)]
        for i,r in enumerate(b['attempts'],1):
            if r.get('attempt_number')!=i:raise ContractError('non-contiguous authoritative attempt ledger')
        b['artifacts']={k:{f:v[f] for f in ['name','relative_name','bytes']} for k,v in self.repo.artifact_catalog(identifier).items()}
        for role in ['candidate','judge','similarity','evaluations']:b[role]=public(b[role])
        return b

    def validate_values(self,rows,kind):
        seen=set()
        for r in rows:
            key=(r['judge_request_fingerprint'],r['similarity_request_fingerprint'])
            if key in seen:raise ContractError('duplicate merged scientific identity')
            seen.add(key)
            c,j,s,D,d=[r[k] for k in ['raw_cosine_similarity','judge_score','normalized_similarity','absolute_disagreement','signed_disagreement']]
            if not all(type(v) in {int,float} and math.isfinite(v) for v in [c,j,s,D,d]):raise ContractError('nonfinite evaluation')
            if not (-1<=c<=1 and 0<=j<=1 and s==(c+1)/2 and d==j-s and D==abs(d)):
                raise ContractError('incompatible C/J/S/D/d arithmetic; no repair performed')
            if kind=='ACTUAL' and (r.get('synthetic') is not False or r.get('execution_mode')!='LIVE'):raise ContractError('mixed actual provenance')
            if kind=='MOCK' and (r.get('synthetic') is not True or r.get('execution_mode')!='MOCK'):raise ContractError('mixed mocked provenance')

    def validate_actual(self,b):
        self.validate_values(b['evaluations'],'ACTUAL')
        cases={r['case_id']:r for r in self.catalog().cases()}
        candidates={r['request_fingerprint']:r for r in b['candidate']}
        judges={r['request_fingerprint']:r for r in b['judge']};similarities={r['request_fingerprint']:r for r in b['similarity']}
        if any(len({r['request_fingerprint'] for r in b[role]})!=len(b[role]) for role in ['candidate','judge','similarity']):raise ContractError('duplicate role identity')
        for role in ['candidate','judge','similarity']:
            for r in b[role]:
                case=cases.get(r['case_id'])
                if not case or r['case_fingerprint']!=case['case_fingerprint'] or r['context_fingerprint']!=case['context_fingerprint']:raise ContractError('case identity differs from dataset')
                if role!='candidate':
                    candidate=candidates.get(r['candidate_request_fingerprint'])
                    if not candidate or r['candidate_response_sha256']!=candidate['candidate_response_sha256'] or r['reference_answer_sha256']!=case['reference_answer_sha256']:raise ContractError('candidate/reference hash mismatch')
        for r in b['evaluations']:
            j=judges.get(r['judge_request_fingerprint']);s=similarities.get(r['similarity_request_fingerprint']);c=candidates.get(r['candidate_request_fingerprint'])
            if not j or not s or not c:raise ContractError('missing linked evaluator/candidate')
            for field in ['case_id','case_fingerprint','context_fingerprint','candidate_model','candidate_request_fingerprint','candidate_response_sha256','reference_answer_sha256']:
                if r.get(field)!=j.get(field) or r.get(field)!=s.get(field):raise ContractError('merged identity linkage mismatch')
            if r['judge_score']!=j['overall_score'] or r['raw_cosine_similarity']!=s['cosine_similarity'] or r['embedding_revision']!=s['embedding_revision'] or r['judge_model']!=j['judge_model']:raise ContractError('merged score/configuration mismatch')

    def ensure(self,identifier):
        self.ensure_dataset()
        with self.lock:
            for _ in range(3):
                root,paths=self.source_paths(identifier);sig=signature(paths)
                old=self.store.record('experiments',identifier)
                if old and old['signature']==sig:return
                bundle=self.bundle(identifier,root,paths)
                if signature(self.source_paths(identifier)[1])!=sig:continue
                if old and (identifier in HISTORICAL or self.repo.registered_run(identifier)) and old['source_digest']!=bundle['digest']:
                    raise ContractError('read-only historical source changed; explicit inspection/rebuild required')
                with self.store.transaction() as con:self.store.apply_experiment(con,bundle)
                return
            raise ContractError('files changing during reconciliation; retry status after publication')

    def ensure_benchmark(self):
        path=ROOT/'docs/task06/BENCHMARK_RESULTS.json';sig=signature([path]);old=self.store.record('benchmarks','task06')
        if old and old['signature']==sig:return
        data=self.catalog().benchmark('task06')
        with self.store.transaction() as con:
            con.execute('INSERT INTO benchmarks VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,signature=excluded.signature,source_digest=excluded.source_digest',
                ('task06',json.dumps(data),sig,digest([path])))

    def ensure_all(self):
        for identifier in HISTORICAL:self.ensure(identifier)
        for identifier in self.repo.registered_ids():self.ensure(identifier)
        if self.repo.state.exists():
            for p in sorted(self.repo.state.glob('api_*')):
                if (p/'definition.json').is_file():self.ensure(p.name)
        self.ensure_benchmark()

    def import_all(self,rebuild=False,fail_after=None):
        # Prepare/validate complete bundles before mutation; one DB transaction
        # publishes all imported snapshots. Interrupted imports leave old data intact.
        dataset=self.dataset_bundle();ids=list(HISTORICAL)+self.repo.registered_ids()
        ids += [p.name for p in sorted(self.repo.state.glob('api_*')) if (p/'definition.json').is_file()]
        bundles=[self.bundle(i,*self.source_paths(i)) for i in ids]
        for b in bundles:
            old=self.store.record('experiments',b['id'])
            if not rebuild and old and (b['id'] in HISTORICAL or self.repo.registered_run(b['id'])) and old['source_digest']!=b['digest']:
                raise ContractError('read-only historical source changed; explicit inspection/rebuild required')
            if b['signature']!=signature(self.source_paths(b['id'])[1]):raise ContractError('source changed during import; retry after publication')
        benchmark=self.catalog().benchmark('task06');bp=ROOT/'docs/task06/BENCHMARK_RESULTS.json'
        with self.store.transaction() as con:
            if rebuild:
                con.execute('DELETE FROM experiments');con.execute('DELETE FROM cases');con.execute('DELETE FROM datasets');con.execute('DELETE FROM benchmarks')
            self.store.apply_dataset(con,dataset)
            for n,b in enumerate(bundles,1):
                self.store.apply_experiment(con,b)
                if n==fail_after:raise InterruptedError('simulated interrupted import')
            con.execute('INSERT INTO benchmarks VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,signature=excluded.signature,source_digest=excluded.source_digest',
                ('task06',json.dumps(benchmark),signature([bp]),digest([bp])))
        return self.store.integrity()
