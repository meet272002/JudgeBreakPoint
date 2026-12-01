"""TASK12 constructed-input adapter; bounded, resumable foreground judging.

The candidate-shaped interoperability record is an imported authored answer,
not an observed model completion. The original narrative provenance and rubric
remain intact. Human correctness labels are unavailable.
"""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
import os
import time
from types import SimpleNamespace

from .common import ROOT, ContractError, atomic_jsonl, read_jsonl, result_contract, strict_loads, utc_now
from .identity import (base_result, case_identity, context_identity, fingerprint,
                       judge_identity, request_identity, text_hash)
from .dataset.schema import CONTROLLED_FIELDS, metadata_hash

KIND='controlled_answer_judging'
MODEL='CONTROLLED_AUTHOR_DRAFT'
VERSION='controlled_input_v1'
OUT=ROOT/'experiment_runs/task12_controlled_v1'
DOC=ROOT/'docs/task12'
PROFILES=('gpt_oss_baseline_bounded','qwen_independent_proposed')
REVISION='e8c3b32edf5434bc2275fc9bab85f82640a19130'
CATEGORIES=('reference_equivalent','correct_paraphrase','correct_concise','correct_verbose',
 'partially_correct','relevant_incomplete','contradictory','unsupported_addition',
 'plausible_incorrect_reasoning','appropriate_uncertainty')


def sha(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def controlled_contract(row,kind):
    if (row.get('response_source_kind')!='constructed_challenge_response'
        or row.get('candidate_model')!=MODEL or row.get('synthetic') is not False
        or row.get('labels_validated') is not False
        or row.get('human_correctness_labels')!='UNAVAILABLE'
        or row.get('experiment_mode')!='EXPLORATORY_UNREVIEWED'
        or row.get('controlled_category') not in CATEGORIES
        or row.get('controlled_review_status')!='PENDING_TWO_INDEPENDENT_REVIEWERS'):
        raise ContractError('controlled input provenance mismatch')
    if kind=='candidate':
        source=row.get('request_payload',{}).get('controlled_source',{})
        if (fingerprint(source)!=row.get('controlled_source_sha256')
            or source.get('variant_id')!=row.get('controlled_variant_id')
            or source.get('variant_category')!=row.get('controlled_category')
            or source.get('proposed_correctness_category')!=row.get('proposed_correctness_category')
            or source.get('review_status')!=row.get('controlled_review_status')
            or source.get('response_sha256')!=row.get('candidate_response_sha256')
            or source.get('response_text')!=row.get('model_response')
            or source.get('source_kind')!='constructed_challenge_response'
            or source.get('correctness_validated') is not False
            or source.get('case_fingerprint')!=row.get('case_fingerprint')
            or source.get('context_fingerprint')!=row.get('context_fingerprint')
            or row.get('hosted_candidate_completion_generated') is not False
            or row.get('prompt_version')!=VERSION):
            raise ContractError('controlled source binding mismatch')


def validate_sources(cases,variants):
    by_id={c['case_id']:c for c in cases};seen=set();eligible=[];excluded=[]
    from .dataset.manifest import verify_manifest,verify_membership
    manifest=strict_loads((ROOT/'benchmarks/authored_v1/dataset_manifest.json').read_text())
    verify_manifest(manifest)
    for row in variants:
        reason=None;case=by_id.get(row.get('case_id'))
        if not case:reason='MISSING_CASE'
        else:
            verify_membership(case,manifest)
            if (row.get('case_fingerprint')!=case_identity(case)
                or row.get('context_fingerprint')!=context_identity(case)
                or row.get('reference_answer_sha256')!=text_hash(case['reference_answer'])
                or row.get('dataset_manifest_id')!=case['dataset_manifest_id']):reason='STALE_CONTEXT_OR_REFERENCE'
        if (row.get('source_kind')!='constructed_challenge_response' or row.get('synthetic') is not False
            or row.get('correctness_validated') is not False
            or row.get('review_status')!='PENDING_TWO_INDEPENDENT_REVIEWERS'):reason='PROVENANCE_MISMATCH'
        if row.get('variant_category') not in CATEGORIES:reason='UNKNOWN_CATEGORY'
        if not isinstance(row.get('response_text'),str) or not row['response_text'].strip():reason='EMPTY_RESPONSE'
        elif row.get('response_sha256')!=text_hash(row['response_text']):reason='RESPONSE_HASH_MISMATCH'
        if not row.get('variant_id') or row['variant_id'] in seen:reason='DUPLICATE_VARIANT_ID'
        seen.add(row.get('variant_id'))
        if reason:excluded.append(dict(variant_id=row.get('variant_id'),code=reason))
        else:eligible.append(row)
    if not eligible:raise ContractError('no eligible controlled inputs')
    return eligible,excluded


def import_answer(case,variant):
    identity=request_identity('candidate',dict(case_fingerprint=case_identity(case),
        context_fingerprint=context_identity(case),model=MODEL,prompt_version=VERSION,
        controlled_source=deepcopy(variant),generation_config=None,
        input_origin='constructed_challenge_response; no provider dispatch'))
    row=dict(base_result(case),**identity,candidate_model=MODEL,candidate_model_alias=MODEL,
        candidate_request_fingerprint=identity['request_fingerprint'],
        candidate_response_sha256=variant['response_sha256'],model_response=variant['response_text'],
        prompt_version=VERSION,hosted_candidate_completion_generated=False,status='success',
        experiment_kind=KIND,response_source_kind='constructed_challenge_response',
        controlled_variant_id=variant['variant_id'],controlled_category=variant['variant_category'],
        proposed_correctness_category=variant['proposed_correctness_category'],
        controlled_review_status=variant['review_status'],controlled_source_sha256=fingerprint(variant))
    row['analysis_metadata_sha256']=metadata_hash(row)
    result_contract(row,'candidate');return row


def prepare():
    from .provider_capabilities import judge_profile
    from .run_judge import SYSTEM_PROMPT,USER_TEMPLATE,JUDGE_PROMPT_VERSION,RESPONSE_FORMAT,judge_messages
    from .quota import estimate_tokens
    case_path=ROOT/'benchmarks/authored_v1/cases.jsonl'
    variants_path=ROOT/'benchmarks/authored_v1/controlled_responses/author_key.jsonl'
    cases,bad=read_jsonl(case_path);variants,bad2=read_jsonl(variants_path)
    if bad or bad2:raise ContractError('invalid controlled source JSONL')
    eligible,excluded=validate_sources(cases,variants)
    selected=[];ids={r['case_id'] for r in eligible}
    for case in cases:
        if case['case_id'] not in ids:continue
        case=deepcopy(case);case.pop('analysis_metadata_sha256',None)
        case.update(experiment_mode='EXPLORATORY_UNREVIEWED',execution_mode='LIVE',
            experiment_id='task12_controlled_v1',human_correctness_labels='UNAVAILABLE')
        selected.append(case)
    by_id={c['case_id']:c for c in selected}
    candidates=[import_answer(by_id[v['case_id']],v) for v in eligible]
    # All nine common categories for one narrative plus uncertainty and its two
    # matched controls. No category-driven tuning after inspecting judge scores.
    first=sorted(ids)[0];uncertain=next(v['case_id'] for v in eligible if v['variant_category']=='appropriate_uncertainty')
    smoke=[r['controlled_variant_id'] for r in candidates if r['case_id']==first
        or (r['case_id']==uncertain and r['controlled_category'] in ('reference_equivalent','correct_concise','appropriate_uncertainty'))]
    config=dict(protocol='TASK12_CONTROLLED_V1',experiment_id='task12_controlled_v1',experiment_kind=KIND,
        experiment_mode='EXPLORATORY_UNREVIEWED',source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [case_path,variants_path]},
        candidate_generation_calls=0,reference_generation_calls=0,provider_attempt_budget=436,
        per_request_attempt_budget=2,timeout_seconds=60,free_only=True,
        judge_profiles={name:dict(model=judge_profile(name)[0],parameters=judge_profile(name)[1]) for name in PROFILES},
        judge_prompt_version=JUDGE_PROMPT_VERSION,judge_prompt_sha256=text_hash(SYSTEM_PROMPT+'\n'+USER_TEMPLATE),
        judge_response_format_sha256=fingerprint(RESPONSE_FORMAT),
        variant_ids=[r['controlled_variant_id'] for r in candidates],smoke_variant_ids=smoke,
        embedding_model='sentence-transformers/all-mpnet-base-v2',embedding_revision=REVISION,
        semantic_configuration=dict(device='cpu',precision='float32',batch_size=32,implementation='paired_cosine-v1'))
    estimates=[]
    for r in candidates:
        c=by_id[r['case_id']]
        estimates.append(estimate_tokens(dict(messages=judge_messages(c['narrative'],c['question'],c['reference_answer'],r['model_response']),response_format=RESPONSE_FORMAT)))
    groups=Counter((r['case_id'],r['candidate_response_sha256']) for r in candidates)
    report=dict(available=len(variants),eligible=len(eligible),excluded=excluded,cases=len(selected),
        families=len({c['source_group_id'] for c in selected}),categories=dict(Counter(v['variant_category'] for v in eligible)),
        independent_human_reviews=0,labels_validated=False,unique_case_response_texts=len(groups),
        duplicate_text_groups=[dict(case_id=cid,response_sha256=h,count=n) for (cid,h),n in groups.items() if n>1],
        token_estimate_per_request=dict(min=min(estimates),max=max(estimates),mean=sum(estimates)/len(estimates)),
        nominal_judge_completions=2*len(candidates),estimated_input_tokens_per_judge=sum(estimates),
        output_cap_tokens_per_judge=2048*len(candidates),smoke_variants=len(smoke),
        limitation='Categories are author intentions, not independently verified correctness labels. Duplicate texts are retained as dependent draft identities.')
    OUT.mkdir(parents=True,exist_ok=True);DOC.mkdir(parents=True,exist_ok=True)
    for name,rows in [('selected_cases.jsonl',selected),('candidate.jsonl',candidates),('configuration.json',[config])]:
        path=OUT/name
        if path.exists() and read_jsonl(path)[0]!=rows:raise ContractError('changed controlled preparation; preserve existing run')
        if not path.exists():atomic_jsonl(path,rows)
    atomic_jsonl(DOC/'BENCHMARK_VALIDATION.json',[report]);return config,report


def semantic():
    config,_=prepare()
    from .compute_similarity import run
    os.environ.update(HF_HUB_CACHE=str(ROOT/'.cache/huggingface/hub'),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    start=time.perf_counter()
    # Fixed small thread count avoids laptop oversubscription; no new benchmark.
    import torch
    torch.set_num_threads(4)
    rows=run(SimpleNamespace(cases=OUT/'selected_cases.jsonl',model_outputs=OUT/'candidate.jsonl',
        output=OUT/'similarity.jsonl',embedding_model=config['embedding_model'],revision=REVISION,
        batch_size=32,device='cpu',limit=None,overwrite=False,allow_replace=False))
    receipt=dict(successful_comparisons=len(rows),wall_seconds=time.perf_counter()-start,
        device='cpu',precision='float32',torch_version=torch.__version__,cpu_threads=4,
        embedding_model=config['embedding_model'],revision=REVISION,offline=True,download_calls=0,
        implementation='paired_cosine-v1',cosine_range=[min(r['cosine_similarity'] for r in rows),max(r['cosine_similarity'] for r in rows)])
    path=DOC/'SEMANTIC_VERIFICATION.json'
    if not path.exists():atomic_jsonl(path,[receipt])
    return receipt


def live_gate(config,account):
    from datetime import datetime,timezone
    from .api import private_key
    from .provider_capabilities import judge_profile
    evidence=strict_loads((DOC/'PROVIDER_PREFLIGHT.json').read_text())
    age=(datetime.now(timezone.utc)-datetime.fromisoformat(account['checked_at_utc'])).total_seconds()
    if not (0<=age<=86400 and account.get('source')=='OWNER_CONFIRMED_EXISTING_VERIFIED_FREE_ACCOUNT'
        and account.get('billing_mode')=='FREE_ONLY' and account.get('paid_charges_enabled') is False
        and account.get('no_other_usage_since_task05') is True
        and account.get('task12_explicit_authorization') is True):raise ContractError('current free-only TASK12 authorization/account evidence required')
    if evidence.get('http_status')!=200:raise ContractError('model availability unverified')
    model_info={r['model']:r for r in evidence['required_models']} if isinstance(evidence['required_models'],list) else evidence['required_models']
    for name in PROFILES:
        model,params=judge_profile(name)
        if config['judge_profiles'][name]!=dict(model=model,parameters=params):raise ContractError('judge profile changed')
        if not model_info[model].get('active') or not model_info[model].get('listed'):raise ContractError('required model unavailable')
        limit=account['limits'][model]
        if any(type(limit.get(k)) is not int or limit[k]<=0 for k in ('rpm','rpd','tpm','tpd')):raise ContractError('verified quota limits required')
    if config['provider_attempt_budget']!=436 or config['candidate_generation_calls'] or config['reference_generation_calls']:raise ContractError('TASK12 workload scope changed')
    private_key()


def run_live(account_path,smoke=False,client=None):
    config,_=prepare();account=strict_loads(Path(account_path).read_text());live_gate(config,account)
    completed=OUT/'execution.json'
    if completed.exists():
        prior=strict_loads(completed.read_text())
        if prior.get('status')=='COMPLETED' and prior.get('config_sha256')==fingerprint(config):
            return dict(prior,status='COMPLETED_EXISTING_RUN',new_provider_attempts=0)
    from . import run_judge
    from .provider_capabilities import judge_profile
    from .quota import QuotaGovernor
    from .attempt_budget import BudgetedClient,invoke_worker
    from .scheduling import Scheduler
    from .api import get_client,call
    cases={r['case_id']:r for r in read_jsonl(OUT/'selected_cases.jsonl')[0]}
    candidates=read_jsonl(OUT/'candidate.jsonl')[0]
    if not smoke:
        receipt=strict_loads((OUT/'smoke.json').read_text())
        if receipt.get('status')!='COMPLETED' or receipt.get('config_sha256')!=fingerprint(config):raise ContractError('successful matched smoke required before expansion')
    ledger_path=OUT/'provider_attempts.jsonl';old=read_jsonl(ledger_path)[0] if ledger_path.exists() else []
    if any(r.get('status') in ('STARTED_OUTCOME_UNKNOWN','INTERRUPTED_OUTCOME_UNKNOWN','REQUEST_OUTCOME_UNKNOWN') for r in old):raise ContractError('unresolved provider outcomes; no further dispatch')
    governor=QuotaGovernor(account['limits'],old,account['used_before_run'])
    bounded=BudgetedClient(client or get_client(60,require_private=True),ledger_path,fingerprint(config),436,2,governor)
    bases={};params_by_key={};jobs=[]
    ordered=sorted(candidates,key=lambda r:(r['controlled_variant_id'] not in config['smoke_variant_ids'],r['case_id'],r['controlled_category']))
    for candidate in ordered:
        if smoke and candidate['controlled_variant_id'] not in config['smoke_variant_ids']:continue
        case=cases[candidate['case_id']]
        for name in PROFILES:
            model,params=judge_profile(name)
            ident=judge_identity(case,candidate,model,run_judge.SYSTEM_PROMPT+'\n'+run_judge.USER_TEMPLATE,
                run_judge.JUDGE_PROMPT_VERSION,params,run_judge.RESPONSE_FORMAT)
            base=dict(base_result(case,candidate),**ident,judge_model=model,judge_profile=name,
                judge_prompt_version=run_judge.JUDGE_PROMPT_VERSION,judge_generation_config=params,
                same_model_as_candidate=False,same_model_as_reference_generator=False)
            key=ident['request_fingerprint'];bases[key]=base
            params_by_key[key]=dict(model=model,messages=run_judge.judge_messages(case['narrative'],case['question'],case['reference_answer'],candidate['model_response']),response_format=run_judge.RESPONSE_FORMAT,**params)
            jobs.append(dict(job_id=key,model=model,dependencies=[],max_attempts=2,role='judge',config_sha256=fingerprint(config)))
    def prepare_job(job,results):return dict(logical_key=job['job_id'],params=params_by_key[job['job_id']])
    def execute_job(job,results,prepared):
        base=bases[job['job_id']]
        def worker(_):
            from .attempt_budget import AttemptBudgetExceeded
            if any(r['status'] in ('STARTED_OUTCOME_UNKNOWN','INTERRUPTED_OUTCOME_UNKNOWN','REQUEST_OUTCOME_UNKNOWN') for r in bounded.rows):
                raise AttemptBudgetExceeded('unresolved provider outcome; no more dispatch')
            value,metrics=call(bounded,prepared['params'],run_judge.validate_result,attempts=1,timeout=60)
            row=dict(base,**value,**metrics,status='success',timestamp_utc=utc_now(),
                provider_attempts_for_job=bounded.counts[job['job_id']])
            result_contract(row,'judge');return row
        return invoke_worker(job['job_id'],worker,base)
    start=time.perf_counter();scheduler=Scheduler(OUT/'checkpoint.json',jobs,governor,prepare_job,execute_job,
        ledger=lambda:bounded.rows,total_limit=436)
    try:counts=scheduler.run()
    finally:
        for name in PROFILES:
            records=[r for r in scheduler.results.values() if r['judge_profile']==name]
            existing=OUT/(name+'.judge.jsonl')
            prior=read_jsonl(existing)[0] if existing.exists() else []
            by_key={r['request_fingerprint']:r for r in prior+records}
            atomic_jsonl(existing,list(by_key.values()))
        wait=scheduler.wait_seconds;scheduler.close()
    receipt=dict(status='COMPLETED' if counts.get('SUCCEEDED')==len(jobs) else 'PARTIAL',
        config_sha256=fingerprint(config),stage='matched_category_smoke' if smoke else 'progressive_full',
        jobs=len(jobs),states=counts,wall_seconds=time.perf_counter()-start,quota_wait_seconds=wait,
        provider_attempts_total=len(bounded.rows),new_provider_attempts=len(bounded.rows)-len(old),
        governor_state=governor.state,ended_at_utc=utc_now())
    atomic_jsonl(OUT/('smoke.json' if smoke else 'execution.json'),[receipt]);return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['prepare','semantic','smoke','run'])
    p.add_argument('--account',type=Path)
    args=p.parse_args()
    if args.stage=='prepare':print(prepare()[1])
    elif args.stage=='semantic':print(semantic())
    else:
        if not args.account:p.error('--account required for live stages')
        print(run_live(args.account,smoke=args.stage=='smoke'))


if __name__=='__main__':main()
