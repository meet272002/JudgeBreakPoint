"""Catalog/planning adapters; scientific business rules stay in Scripts."""
from collections import Counter
from copy import deepcopy
import hashlib
from pathlib import Path
from Scripts.common import ROOT, case_contract, utc_now
from Scripts.identity import fingerprint
from .repository import ApiError, HISTORICAL

LIMITATIONS=['References are unreviewed; human correctness labels unavailable.',
 'Normalized cosine is semantic similarity, not measured correctness.',
 'Disagreement is descriptive, not confirmed judge failure.',
 'Snapshots overlap; do not sum TASK04A/TASK04B/TASK05. TASK05 is canonical.']


def provenance(kind='ACTUAL',mode='EXPLORATORY_UNREVIEWED'):
    return dict(execution_kind=kind,experiment_mode=mode,synthetic=kind=='MOCK',
        reference_status='MOCK_ONLY' if kind=='MOCK' else 'DRAFT_UNVERIFIED',
        human_correctness_labels='UNAVAILABLE',validated_judge_failure=False,
        limitations=LIMITATIONS if kind!='MOCK' else ['Deterministic mocked provider/encoder outputs; not research evidence.'])


def page(items,offset,limit,**metadata):
    return dict(items=items[offset:offset+limit],total=len(items),offset=offset,limit=limit,**metadata)


class Catalog:
    def __init__(self,repo,file_only=False):self.repo,self.file_only=repo,file_only

    def cases(self,validate=False):
        if not self.file_only and not validate:
            self.repo.projection.ensure_dataset()
            return self.repo.db.cases('authored_v1',limit=50)['items']
        f=self.repo.files
        rows=f.read(ROOT/'benchmarks/authored_v1/cases.jsonl',True)
        if validate:
            from Scripts.dataset.manifest import verify_manifest,verify_membership
            manifest=f.read(ROOT/'benchmarks/authored_v1/dataset_manifest.json')
            verify_manifest(manifest)
            for row in rows:case_contract(row);verify_membership(row,manifest)
        return rows

    def dataset(self,identifier):
        if identifier!='authored_v1':raise ApiError(404,'NOT_FOUND','Dataset not found')
        if not self.file_only:
            self.repo.projection.ensure_dataset()
            return self.repo.db.payload('datasets',identifier)
        manifest=self.repo.files.read(ROOT/'benchmarks/authored_v1/dataset_manifest.json')
        rows=self.cases()
        return dict(dataset_id=identifier,manifest_id=manifest['dataset_manifest_id'],case_count=len(rows),
            source_kind=manifest['core']['source_kind'],source_revision=manifest['core']['dataset_revision'],
            review_status=manifest['review_status'],domain_coverage=dict(Counter(r.get('domain','UNKNOWN') for r in rows)),
            reasoning_coverage=dict(Counter(r.get('reasoning_type','UNKNOWN') for r in rows)),
            provenance=provenance(),scientific_validation_ready=False,reddit_acquisition='BLOCKED')

    def models(self):
        from Scripts.run_models import CANDIDATE_MODELS
        from Scripts.provider_capabilities import capabilities,judge_profile
        caps=capabilities()
        return dict(candidate_configurations=deepcopy(CANDIDATE_MODELS),
            judge_profiles={name:dict(model=judge_profile(name)[0],parameters=judge_profile(name)[1]) for name in caps['judge_profiles']},
            account_verified=False,availability='Configured offline catalog only; not a current account availability/price/quota guarantee.',
            embedding=dict(model='sentence-transformers/all-mpnet-base-v2',revision='e8c3b32edf5434bc2275fc9bab85f82640a19130',
                           device=self.repo.settings.embedding_device,lazy=True,precision='fp32'))

    def rows(self,identifier):
        if not self.file_only:
            self.repo.projection.ensure(identifier)
            return self.repo.db.evaluations(identifier,limit=100000)['items']
        path=self.repo.historical(identifier)
        if path:
            meta=HISTORICAL.get(identifier,dict(merged='all_judges.merged.jsonl'))
            merged=path/meta['merged']
            if merged.exists():return self.repo.files.read(merged,True)
            # TASK04B has separate judge snapshots on some accepted exports.
            return [r for p in sorted(path.glob('*.merged.jsonl')) for r in self.repo.files.read(p,True)]
        definition=self.repo.definition(identifier)
        if definition['configuration']['spec']['execution_kind']=='LIVE':
            path=ROOT/'experiment_runs'/identifier
            combined=path/'all_judges.merged.jsonl'
            return self.repo.files.read(combined,True) if combined.exists() else [r for p in sorted(path.glob('*.merged.jsonl')) for r in self.repo.files.read(p,True)]
        return self.repo.files.read(self.repo.directory(identifier)/'results.jsonl',True)

    def experiment(self,identifier):
        if not self.file_only:
            self.repo.projection.ensure(identifier)
            return self.repo.db.payload('experiments',identifier)
        path=self.repo.historical(identifier)
        if path:
            if self.repo.registered_run(identifier):return self.repo.files.read(path/'registration.json')['metadata']
            meta=HISTORICAL[identifier];rows=self.rows(identifier)
            return dict(experiment_id=identifier,status=meta['status'],read_only=True,canonical=meta['canonical'],
                counts=dict(cases=len({r['case_id'] for r in rows}),candidate_responses=len(self.repo.files.read(path/'candidate.jsonl',True)),
                    semantic_comparisons=len(self.repo.files.read(path/'similarity.jsonl',True)),evaluation_records=len(rows)),
                provenance=provenance())
        definition=self.repo.definition(identifier)
        state=self.repo.files.read(self.repo.directory(identifier)/'state.json') or {'status':'PLANNED'}
        return dict(experiment_id=identifier,config_fingerprint=definition['config_fingerprint'],
            spec=definition['configuration']['spec'],status=state['status'],read_only=False,canonical=False,
            created_at_utc=definition['created_at_utc'],provenance=provenance(definition['configuration']['spec']['execution_kind'],
                definition['configuration']['spec']['experiment_mode']))

    def experiments(self):
        if not self.file_only:
            self.repo.projection.ensure_all()
            return self.repo.db.experiments(limit=100000)['items']
        ids=list(HISTORICAL)+self.repo.registered_ids()
        if self.repo.state.exists():ids += sorted(p.name for p in self.repo.state.glob('api_*') if (p/'definition.json').is_file())
        return [self.experiment(identifier) for identifier in ids]

    def metrics(self,identifier):
        if not self.file_only:
            self.repo.projection.ensure(identifier)
            return self.repo.db.payload('metrics',identifier)
        path=self.repo.historical(identifier)
        if path:
            result={}
            for name in ['summary','coverage_summary','performance_summary','correlation_summary','breakpoint_summary']:
                value=self.repo.files.read(path/'all_judges.analysis'/(name+'.json'))
                if value is None:
                    value=self.repo.files.read(path/'gpt_oss_baseline_bounded.analysis'/(name+'.json'))
                result[name]=value
            result['cross_judge']=self.repo.files.read(path/'cross_judge/summary.json')
            result['scientific_status']=self.repo.files.read(path/'all_judges.analysis/scientific_status.json')
            if not result['summary']:
                # Saved per-judge analyses stay separate; no request-time recomputation/pooling.
                result['per_judge']={p.name:self.repo.files.read(p/'summary.json') for p in sorted(path.glob('*.analysis'))}
            registered=self.repo.registered_run(identifier)
            source=self.repo.files.read(path/'registration.json')['metadata']['provenance'] if registered else provenance()
            return dict(experiment_id=identifier,metrics=result,provenance=source,computed_on_request=False)
        definition=self.repo.definition(identifier)
        if definition['configuration']['spec']['execution_kind']=='LIVE':
            path=ROOT/'experiment_runs'/identifier
            return dict(experiment_id=identifier,metrics={p.name:self.repo.files.read(p/'summary.json') for p in sorted(path.glob('*.analysis'))},
                cross_judge=self.repo.files.read(path/'cross_judge/summary.json'),provenance=provenance(),computed_on_request=False)
        return dict(experiment_id=identifier,metrics=self.repo.files.read(self.repo.directory(identifier)/'metrics.json'),
            provenance=provenance(definition['configuration']['spec']['execution_kind']),computed_on_request=False)

    def benchmark(self,identifier):
        if identifier!='task06':raise ApiError(404,'NOT_FOUND','Benchmark not found')
        if not self.file_only:
            self.repo.projection.ensure_benchmark()
            return self.repo.db.payload('benchmarks',identifier)
        return dict(benchmark_id='task06',measurements=self.repo.files.read(ROOT/'docs/task06/BENCHMARK_RESULTS.json'),
            provenance=dict(kind='ACTUAL_HARDWARE_BENCHMARK',accepted_scientific_scores_replaced=False,
                limitations=['CPU repetitions/thread settings are limited; interrupted pilots excluded.',
                'FP16 is benchmark-only. Cached/scoring tensor workloads are not independent transformer inference.']))


class Experiments:
    def __init__(self,repo,catalog):self.repo,self.catalog=repo,catalog

    def configuration(self,spec):
        if spec.authorization_profile and self.repo.settings.operator_token and self.repo.settings.operator_token in spec.authorization_profile:
            raise ApiError(422,'INVALID_PROFILE','Profile identifier cannot contain credentials')
        from Scripts.run_models import CANDIDATE_MODELS
        from Scripts.provider_capabilities import judge_profile
        from Scripts.experiment_preflight import completion_budget,runtime_contract
        rows=self.catalog.cases(validate=True);by_id={r['case_id']:r for r in rows}
        if not set(spec.case_ids)<=set(by_id):raise ApiError(422,'UNKNOWN_CASE','Selected cases are not in the dataset')
        if not set(spec.candidate_aliases)<=set(CANDIDATE_MODELS):raise ApiError(422,'UNKNOWN_MODEL','Candidate configuration is not registered')
        try:
            for name in spec.judge_profiles:judge_profile(name)
        except ValueError:raise ApiError(422,'UNKNOWN_JUDGE','Judge profile is not registered') from None
        if any('reddit' in str(by_id[cid].get('source_dataset','')).lower() for cid in spec.case_ids):
            raise ApiError(409,'SOURCE_BLOCKED','Source governance blocks acquisition/evaluation')
        if spec.experiment_mode=='SCIENTIFIC_VALIDATION':
            from Scripts.dataset.annotation import verify_receipt
            if not all(by_id[cid].get('labels_validated') is True and verify_receipt(by_id[cid]) for cid in spec.case_ids):
                raise ApiError(409,'REVIEW_REQUIRED','Scientific validation requires genuine bound independent reviews')
        payload=spec.model_dump()
        budget=completion_budget(dict(case_ids=spec.case_ids,candidate_aliases=spec.candidate_aliases,
            judge_profiles=spec.judge_profiles,max_attempts=spec.max_attempts))
        cap=spec.attempt_budget or min(600,budget['max_provider_attempts'])
        if cap<budget['planned_completions']:raise ApiError(422,'BUDGET_TOO_SMALL','Attempt budget must cover nominal completions')
        payload['attempt_budget']=cap
        live_hash=None
        if spec.authorization_profile in self.repo.settings.live_profiles:
            live=self.repo.settings.live_profiles[spec.authorization_profile]
            live_hash=hashlib.sha256(live.read_bytes()).hexdigest()
        files=['benchmarks/authored_v1/cases.jsonl','benchmarks/authored_v1/dataset_manifest.json']
        return dict(spec=payload,input_sha256={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in files},
            runtime_contract=runtime_contract(payload),live_profile_sha256=live_hash)

    def plan(self,spec):
        from Scripts.experiment_preflight import completion_budget,quota_plan
        configuration=self.configuration(spec);p=configuration['spec']
        budget=completion_budget(p);n=budget['candidate_calls'];j=budget['ordinary_judge_calls']
        estimates=quota_plan(dict(p,input_token_allowance=8192))
        # Catalog price snapshots can become stale: do not expose them as applicable costs.
        for item in estimates['per_model'].values():item.pop('estimated_usd_at_full_allowance',None)
        actual=self.repo.files.read(ROOT/'experiment_runs/task05_recovery_v1/candidate.jsonl',True)
        potential=sum(r['case_id'] in p['case_ids'] and r['candidate_model_alias'] in p['candidate_aliases'] for r in actual)
        return dict(config_fingerprint=fingerprint(configuration),selected_dataset=self.catalog.dataset(p['dataset_id']),
            selected_cases=p['case_ids'],candidate_configurations={k:self.catalog.models()['candidate_configurations'][k] for k in p['candidate_aliases']},
            judge_configurations={k:self.catalog.models()['judge_profiles'][k] for k in p['judge_profiles']},
            expected_completions=budget['planned_completions'],candidate_completions=n,judge_completions=j,
            semantic_comparisons=n,planned_evaluation_records=j,attempt_budget=p['attempt_budget'],
            per_job_attempt_limit=p['max_attempts'],token_planning_allowance=estimates,
            cache_reuse_eligibility=dict(potential_actual_candidates=potential,automatic_cross_snapshot_reuse=False,
                mock_may_reuse_actual=False,requirement='Exact scientific identities and explicit approved reuse plan required.'),
            execution_requirements=dict(live_enabled=self.repo.settings.live_enabled,
                live_profile_registered=spec.authorization_profile in self.repo.settings.live_profiles,
                provider_quota='Existing preflight/account/owner records and durable governor required for LIVE.',
                costs='No current account/cost verification performed; paid/unknown costs require owner approval.',
                mock='Local deterministic provider and encoder only; no hosted inference.'),
            auto_execution=False,provenance=provenance(spec.execution_kind,spec.experiment_mode))

    def create(self,request):
        configuration=self.configuration(request.spec);digest=fingerprint(configuration)
        identifier=request.experiment_id or 'api_'+digest[:24]
        if not identifier.startswith('api_'):raise ApiError(422,'RESERVED_ID','New experiment IDs must start with api_')
        if self.repo.settings.operator_token and self.repo.settings.operator_token in identifier:
            raise ApiError(422,'INVALID_ID','Identifier cannot contain credentials')
        with self.repo.lock:
            key=hashlib.sha256(request.idempotency_key.encode()).hexdigest()
            keypath=self.repo.state/'idempotency'/f'{key}.json'
            prior=self.repo.files.read(keypath,fresh=True)
            if prior:
                if prior['config_fingerprint']!=digest or prior['experiment_id']!=identifier:
                    raise ApiError(409,'IDEMPOTENCY_CONFLICT','Idempotency key is bound to another configuration')
                return self.catalog.experiment(identifier),False
            directory=self.repo.directory(identifier)
            if directory.exists():
                old=self.repo.definition(identifier)
                if old['config_fingerprint']!=digest:raise ApiError(409,'CONFIG_CONFLICT','Experiment ID already has an immutable configuration')
                created=False
            else:
                directory.mkdir(parents=True,exist_ok=False)
                self.repo.write(directory/'definition.json',dict(experiment_id=identifier,configuration=configuration,
                    config_fingerprint=digest,created_at_utc=utc_now()))
                self.repo.write(directory/'state.json',dict(status='PLANNED'))
                created=True
            self.repo.write(keypath,dict(experiment_id=identifier,config_fingerprint=digest))
            return self.catalog.experiment(identifier),created
