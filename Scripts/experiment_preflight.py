"""Read-only live-experiment gates; never initializes an API client or runs inference."""
import argparse
from datetime import datetime,timezone
import hashlib
import os
from pathlib import Path
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent));__package__='Scripts'
from .common import ROOT,ContractError,atomic_jsonl,case_contract,project_path,read_jsonl,strict_loads
from .dataset.annotation import verify_receipt
from .dataset.manifest import verify_manifest,verify_membership
from .dataset.schema import provenance_kind
from .identity import fingerprint
from .provider_capabilities import capabilities,judge_profile


def file_sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def runtime_contract(config):
    from . import run_models,run_judge
    return fingerprint(dict(candidates={name:run_models.CANDIDATE_MODELS[name] for name in config['candidate_aliases']},
        candidate_prompt=run_models.SYSTEM_PROMPT+'\n'+run_models.USER_TEMPLATE,
        judges={name:judge_profile(name) for name in config['judge_profiles']},
        judge_prompt=run_judge.SYSTEM_PROMPT+'\n'+run_judge.USER_TEMPLATE,judge_schema=run_judge.RESPONSE_FORMAT))


def completion_budget(config):
    ids=config.get('case_ids',[]);candidates=config.get('candidate_aliases',[]);judges=config.get('judge_profiles',[])
    for index,values in enumerate((ids,candidates,judges)):
        optional_empty=index==1 and config.get('experiment_kind')=='controlled_response_validation'
        if not isinstance(values,list) or not values and not optional_empty or len(set(values))!=len(values):raise ContractError('unique bounded case/model/judge lists required')
    repeats=config.get('judge_repeats',1);attempts=config.get('max_attempts',1)
    if type(repeats) is not int or not 1<=repeats<=3 or type(attempts) is not int or not 1<=attempts<=3:raise ContractError('bounded repeats/attempts required')
    n=len(ids);c=len(candidates);j=len(judges)
    refs=n if config.get('reference_generation_required') else 0
    ordinary=n*c*j*repeats;variants=config.get('controlled_variant_count',0)
    if type(variants) is not int or variants<0:raise ContractError('invalid controlled variant count')
    challenge=variants*j*repeats
    nominal=refs+n*c+ordinary+challenge
    return dict(cases=n,candidate_configurations=c,judge_configurations=j,reference_calls=refs,candidate_calls=n*c,
        ordinary_judge_calls=ordinary,controlled_judge_calls=challenge,planned_completions=nominal,max_provider_attempts=nominal*attempts,
        judge_repeats=repeats,max_attempts_per_request=attempts,counts_are_planned_not_executed=True)


def quota_plan(config):
    """Conservative planning allowance, never observed token use or a price quote."""
    from .run_models import CANDIDATE_MODELS
    planned={};n=len(config['case_ids']);attempts=config['max_attempts'];allowance=config.get('input_token_allowance',8192)
    if type(allowance) is not int or allowance<=0:raise ContractError('positive planning token allowance required')
    def add(model,calls,cap):
        item=planned.setdefault(model,dict(nominal_calls=0,max_provider_attempts=0,input_token_allowance_total=0,output_token_cap_total=0,max_single_request_allowance=0))
        item['nominal_calls']+=calls;item['max_provider_attempts']+=calls*attempts
        item['input_token_allowance_total']+=calls*attempts*allowance;item['output_token_cap_total']+=calls*attempts*cap
        item['max_single_request_allowance']=max(item['max_single_request_allowance'],allowance+cap)
    for alias in config['candidate_aliases']:
        candidate=CANDIDATE_MODELS[alias];add(candidate['model'],n,candidate['max_completion_tokens'])
    for name in config['judge_profiles']:
        model,params=judge_profile(name)
        calls=(n*len(config['candidate_aliases'])+config.get('controlled_variant_count',0))*config.get('judge_repeats',1)
        add(model,calls,params['max_completion_tokens'])
    prices=capabilities()['models']
    for model,item in planned.items():
        item['total_token_allowance']=item['input_token_allowance_total']+item['output_token_cap_total']
        item['estimated_usd_at_full_allowance']=(item['input_token_allowance_total']*prices[model]['published_input_usd_per_million']+
            item['output_token_cap_total']*prices[model]['published_output_usd_per_million'])/1e6
    return dict(per_model=planned,input_tokens_per_request_assumed=allowance,
        interpretation='Planning allowance only, includes every allowed retry at full input allowance and output cap. Actual input/reasoning tokens, prices, quotas and bills require observation; not a hard spend limit.')


def inspect(config_path,credential_present=None,resume=False):
    config=strict_loads(Path(config_path).read_text(encoding='utf-8'));checks=[];limitations=[]
    from .exploratory import MODE,SCIENTIFIC,CASE_IDS,authorized
    mode=config.get('experiment_mode',SCIENTIFIC);exploratory=mode==MODE
    expanded=config.get('protocol')=='TASK04B_EXPANDED_V1'
    def check(name,passed,detail):checks.append(dict(check=name,status='PASS' if passed else 'BLOCKED',detail=detail));return passed
    def artifact(field):
        value=config.get(field)
        if not value:return None
        try:return strict_loads(project_path(value).read_text(encoding='utf-8'))
        except (OSError,ValueError,TypeError):return None
    def reviewed_time(record,field):
        try:
            timestamp=datetime.fromisoformat(record[field]);age=(datetime.now(timezone.utc)-timestamp).total_seconds()
            return timestamp.tzinfo is not None and 0<=age<=30*86400
        except (ValueError,TypeError,KeyError):return False
    check('experiment_mode',mode in (MODE,SCIENTIFIC),'Separate exploratory and scientific modes only.')
    if exploratory:
        check('exploratory_scope',(config.get('protocol')=='TASK04A_SMOKE_V1' and config.get('case_ids')==CASE_IDS) or (expanded and len(config.get('case_ids',[]))==50),
              'Only the five explicitly authorized authored drafts may use this exploratory adapter.')
        limitations.append('EXPLORATORY_UNREVIEWED: authored references remain DRAFT_UNVERIFIED; human H labels unavailable; no validated breakpoint claim.')
    try:budget=completion_budget(config)
    except (ValueError,TypeError):budget=None
    check('completion_budget',budget is not None and type(config.get('completion_budget')) is int and type(config.get('provider_attempt_budget')) is int
          and budget['planned_completions']<=config['completion_budget'] and budget['max_provider_attempts']<=config['provider_attempt_budget'],budget or 'Invalid bounded plan')
    check('timeout',type(config.get('timeout_seconds')) in (int,float) and 0<config['timeout_seconds']<=120,'Explicit timeout must be <=120 seconds.')
    if config.get('protocol')=='TASK04A_SMOKE_V1':
        bounded=(len(config.get('case_ids',[]))==5 and config.get('candidate_aliases')==['gpt_oss_20b','qwen_3_8_27b']
            and config.get('judge_profiles')==['gpt_oss_baseline_bounded'] and config.get('completion_budget')==20
            and config.get('provider_attempt_budget')==40 and config.get('max_attempts')==2)
        check('task04a_exact_smoke_matrix',bounded,'Five cases, two specified candidates, one baseline judge; 20 completions / 40 attempts only.')
        try:sealed=config.get('runtime_contract_sha256')==runtime_contract(config)
        except (KeyError,ValueError,TypeError):sealed=False
        check('approved_runtime_contract',sealed,'Configuration must bind the actual candidate/judge parameters, schemas and prompts.')
    if expanded:
        check('task04b_matrix',config.get('candidate_aliases')==['gpt_oss_20b','qwen_3_8_27b'] and config.get('judge_profiles')==['gpt_oss_baseline_bounded','qwen_independent_proposed'] and config.get('completion_budget')==300 and config.get('provider_attempt_budget')==600 and config.get('max_attempts')==2,'Explicit 50-case, two-candidate, two-judge free-only progressive workload; no challenges.')
        check('approved_runtime_contract',config.get('runtime_contract_sha256')==runtime_contract(config),'Actual prompts, schema and model parameters sealed.')
    check('experiment_scope',config.get('experiment_kind')=='ordinary_candidate_generation' and not config.get('controlled_variant_count')
          and config.get('judge_repeats',1)==1 and config.get('reference_generation_required') is False,
          'This first-run gate executes ordinary candidate generation once with reviewed authored references. Controlled/repeated runs need a separate approved adapter/configuration.')
    manifest=artifact('dataset_manifest');cases=[];selected=[]
    try:
        rows,rejects=read_jsonl(project_path(config['cases']),lambda r:case_contract(r,reference=True))
        if rejects or not rows or manifest is None:raise ContractError('missing valid benchmark/manifest')
        verify_manifest(manifest)
        for row in rows:verify_membership(row,manifest)
        if len({r['case_id'] for r in rows})!=len(rows):raise ContractError('duplicate cases')
        by_id={r['case_id']:r for r in rows};selected=[by_id[cid] for cid in config['case_ids']]
        kinds={provenance_kind(r) for r in rows}
        if len(kinds)!=1 or any(r.get('synthetic') or r.get('execution_mode')=='MOCK' for r in rows):raise ContractError('test/mixed data cannot authorize live work')
        if next(iter(kinds)) not in ('ai_assisted_authored','human_authored','external_dataset'):raise ContractError('explicit benchmark provenance required')
        cases=rows;check('benchmark_membership',True,dict(available_cases=len(cases),selected_cases=len(selected),source_kind=next(iter(kinds))))
    except (OSError,ValueError,TypeError,KeyError):check('benchmark_membership',False,'Missing/invalid benchmark, provenance or exact manifest/context/reference binding.')
    reviewed=sum(r.get('labels_validated') is True and verify_receipt(r) for r in selected)
    expected_manifest=manifest.get('dataset_manifest_id') if manifest else None
    if exploratory:
        check('unreviewed_authored_integrity',len(selected)==(50 if expanded else 5) and all(
            provenance_kind(r)=='ai_assisted_authored' and r.get('source_dataset')=='JBP_AI_ASSISTED_AUTHORED_V1'
            and r.get('labels_validated') is False and r.get('reference_validation_status')=='DRAFT_UNVERIFIED'
            and not r.get('label_evidence') and not r.get('annotation_provenance') for r in selected),
            'Original authored drafts only; human labels unavailable and references explicitly unverified.')
        check('usage_authorization',authorized(artifact('usage_authorization'),config,expected_manifest),
            'Explicit owner instruction permits this exact bounded, free-only exploratory external evaluation; not human review.')
    else:
        reviewed=sum(r.get('labels_validated') is True and verify_receipt(r) for r in selected)
        check('independent_annotation_coverage',bool(selected) and reviewed==len(selected),dict(reviewed_selected_cases=reviewed,required_selected_cases=len(config.get('case_ids',[]))))
        check('reference_validity',bool(selected) and all(r.get('reference_validation_status')=='INDEPENDENT_REVIEW_RECORDS_BOUND' and verify_receipt(r) for r in selected),
              'Every selected authored reference needs independently bound evidence; draft answers are not verified.')
        usage=artifact('usage_authorization')
        expected_manifest=manifest.get('dataset_manifest_id') if manifest else None
        check('usage_authorization',isinstance(usage,dict) and usage.get('status')=='APPROVED_FOR_SPECIFIED_EXTERNAL_EVALUATION'
              and usage.get('dataset_manifest_id')==expected_manifest and usage.get('reviewer_id') and reviewed_time(usage,'reviewed_at_utc')
              and usage.get('basis_reference') and usage.get('allows_external_api') is True,
              'Separate documented usage/rights decision required; authored drafting does not itself approve external transmission.')
        if config.get('protocol')=='TASK04A_SMOKE_V1':
            check('accepted_five_case_snapshot',bool(manifest) and manifest.get('review_status')=='ACCEPTED_FIVE_CASE_SMOKE_BENCHMARK'
                  and manifest.get('core',{}).get('eligible_case_count')==5 and reviewed==5,
                  'A draft content-binding packet is not an accepted five-case live benchmark.')
            check('owner_adoption_and_external_scope',bool(usage) and usage.get('adoption_approved') is True
                  and set(usage.get('case_ids',[]))==set(config.get('case_ids',[])),
                  'Owner must explicitly adopt these five reviewed authored cases and approve their external processing.')
    # Reddit remains blocked regardless of an edited synthetic flag or a generic decision.
    is_reddit=any('reddit' in str(r.get('source','')).lower() or 'reddit' in str(r.get('source_dataset','')).lower() for r in cases)
    is_reddit=is_reddit or bool(manifest and 'reddit' in str(manifest.get('core',{}).get('dataset','')).lower())
    source_policy=strict_loads((ROOT/'config/dataset/source_policy.json').read_text(encoding='utf-8'))
    check('source_policy',not is_reddit or source_policy.get('status') not in ('BLOCKED','BLOCKED_USAGE_BASIS_UNVERIFIED'),'Existing Reddit governance restriction retained.')
    profile_models=[];candidate_models=[]
    try:
        from .run_models import CANDIDATE_MODELS
        from .provider_capabilities import validate_parameters
        for alias in config['candidate_aliases']:
            candidate=CANDIDATE_MODELS[alias];candidate_models.append(candidate['model'])
            validate_parameters(candidate['model'],dict(temperature=candidate['temperature'],max_completion_tokens=candidate['max_completion_tokens'],
                stream=False,**candidate.get('extra_params',{})),strict_schema=False)
        profile_models=[judge_profile(name)[0] for name in config['judge_profiles']]
        published=capabilities()['models']
        if any(model not in published for model in candidate_models):raise ContractError('unverified candidate model')
        check('published_model_capabilities',True,dict(candidate_models=candidate_models,judge_models=profile_models))
    except (ValueError,KeyError,TypeError):check('published_model_capabilities',False,'Unknown model/capability profile.')
    if credential_present is None:
        if exploratory:
            from .api import private_key
            try:private_key();credential_present=True
            except (ValueError,OSError):credential_present=False
        else:
            from dotenv import dotenv_values
            credential_present=bool(os.environ.get('GROQ_API_KEY') or dotenv_values(ROOT/'.env').get('GROQ_API_KEY'))
    check('credential_presence',credential_present is True,'PRESENT' if credential_present else 'ABSENT; credential value is never reported.')
    account=artifact('account_evidence')
    try:
        timestamp=datetime.fromisoformat(account['checked_at_utc']);age=(datetime.now(timezone.utc)-timestamp).total_seconds()
        account_ok=timestamp.tzinfo is not None and 0<=age<=7*86400 and account['source']=='OWNER_APPROVED_ACCOUNT_VERIFICATION'
        account_ok=account_ok and set(candidate_models+profile_models)<=set(account['active_model_ids']) and bool(account.get('quota_evidence_reference'))
        for model in set(candidate_models+profile_models):
            limits=account['limits'][model]
            if any(type(limits.get(k)) is not int or limits[k]<=0 for k in ('rpm','tpm','rpd','tpd')):account_ok=False
    except (ValueError,KeyError,TypeError):account_ok=False
    check('account_availability_and_quotas',account_ok,'Dated <=7-day owner-approved account availability and RPM/TPM/RPD/TPD evidence required; public docs do not prove entitlement.')
    try:
        quota=quota_plan(config)
        adequate=account_ok and all(item['max_provider_attempts']<=account['limits'][model]['rpd']
            and item['total_token_allowance']<=account['limits'][model]['tpd']
            and item['max_single_request_allowance']<=account['limits'][model]['tpm'] for model,item in quota['per_model'].items())
    except (ValueError,TypeError,KeyError):quota=None;adequate=False
    if expanded:
        adequate=account_ok and quota is not None and all(item['max_single_request_allowance']<=account['limits'][model]['tpm'] and account['limits'][model]['rpd']>0 and account['limits'][model]['tpd']>=item['max_single_request_allowance'] for model,item in quota['per_model'].items())
        limitations.append('Expanded workload is progressive: full retry-plan token allowance may exceed daily quota. Permanent governor stops before insufficient remaining daily headroom; completion is not guaranteed by preflight.')
    check('planned_quota_capacity',adequate,'Daily request/token headroom and a single-request TPM allowance must cover the retry plan; RPM/TPM scheduling and shared-account traffic still require operator pacing.')
    if exploratory:
        check('free_only_account',account_ok and account.get('billing_mode')=='FREE_ONLY' and account.get('paid_charges_enabled') is False,
              'Authenticated account evidence must establish no paid charges; paid or unknown billing requires owner approval before dispatch.')
    embedding=artifact('embedding_readiness')
    try:
        revision=config['embedding_revision'];snapshot=project_path(config['embedding_cache'])/'models--sentence-transformers--all-mpnet-base-v2/snapshots'/revision
        embedding_ok=config.get('embedding_model')=='sentence-transformers/all-mpnet-base-v2' and embedding['status']=='READY_OFFLINE' and embedding['embedding_dimensions']==768 and embedding['selected_device']=='cpu'
        embedding_ok=embedding_ok and any(r['revision']==revision for r in embedding['cached_snapshots'])
        required=['model.safetensors','modules.json','1_Pooling/config.json','config.json','tokenizer.json','vocab.txt',
                  'tokenizer_config.json','special_tokens_map.json','sentence_bert_config.json','config_sentence_transformers.json']
        embedding_ok=embedding_ok and all((snapshot/f).is_file() for f in required)
        embedding_ok=embedding_ok and file_sha(snapshot/'model.safetensors')==config['embedding_weights_sha256']
    except (OSError,KeyError,TypeError):embedding_ok=False
    check('actual_embedding_readiness',embedding_ok,'Pinned local weights, required files and an actual offline CPU encoding receipt required.')
    try:
        output=project_path(config['output_dir'])
        safe=output.is_relative_to(ROOT/'experiment_runs') and output!=ROOT/'experiment_runs'
        output_ok=safe and not output.exists() and not resume
        if resume and safe and output.is_dir():
            context=strict_loads((output/'run_context.json').read_text(encoding='utf-8'))
            output_ok=(context['config_sha256']==fingerprint(config) and context['cases_sha256']==file_sha(project_path(config['cases']))
                and context['manifest_sha256']==file_sha(project_path(config['dataset_manifest'])))
    except (OSError,ValueError,KeyError,TypeError):output_ok=False
    check('output_safety',output_ok,'New child directory under experiment_runs only; existing outputs preserved.')
    approval=artifact('owner_approval');config_hash=fingerprint(config)
    if exploratory:
        check('owner_run_authorization',authorized(approval,config,expected_manifest),dict(config_sha256=config_hash,requirement='Exact instruction-bound exploratory budget.'))
    else:
        check('owner_run_authorization',isinstance(approval,dict) and approval.get('status')=='APPROVED_SPECIFIC_LIVE_RUN'
              and approval.get('config_sha256')==config_hash and approval.get('dataset_manifest_id')==expected_manifest
              and approval.get('owner_id') and reviewed_time(approval,'approved_at_utc') and approval.get('max_provider_attempts')==config.get('provider_attempt_budget'),
              dict(config_sha256=config_hash,requirement='Explicit owner authorization of this exact configuration and provider-attempt budget; embedding approval is separate.'))
    limitations.append('Difficulty ordering and judge-failure thresholds remain uncalibrated; public capabilities are not account-specific runtime guarantees.')
    return dict(status='BLOCKED' if any(c['status']=='BLOCKED' for c in checks) else 'READY WITH LIMITATIONS' if limitations else 'READY',
        experiment_mode=mode,reference_status='DRAFT_UNVERIFIED' if exploratory else 'REVIEW_REQUIRED',human_correctness_labels='UNAVAILABLE',
        primary_action='Configure a private replacement GROQ_API_KEY in root .env; account checks follow.' if exploratory and not credential_present else None,
        config_sha256=config_hash,checks=checks,limitations=limitations,budget=budget,quota_plan=quota,live_calls_executed=0,auto_execution=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise ContractError('existing preflight report preserved; select a new output')
    report=inspect(a.config);atomic_jsonl(a.output,[report]);print(report['status'])
    return 2 if report['status']=='BLOCKED' else 0


if __name__=='__main__':
    from .common import entrypoint
    sys.exit(entrypoint(main))
