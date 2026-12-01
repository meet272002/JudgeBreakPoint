"""TASK04B bounded foreground batches using existing inference, cache and analysis."""
import os
import time
from pathlib import Path
from types import SimpleNamespace
from .common import ROOT,ContractError,atomic_jsonl,read_jsonl,result_contract,project_path,strict_loads,utc_now
from .identity import fingerprint,base_result,candidate_identity,judge_identity,similarity_identity
from .dataset.schema import refresh_metadata
from .experiment_preflight import file_sha


def seed_reuse(config,output,cases):
    from . import run_models,run_judge
    from .provider_capabilities import judge_profile
    source=project_path(config['reuse_run']);by_id={r['case_id']:r for r in cases};counts={};hashes={}
    definitions=[('candidate','candidate.jsonl'),('judge','gpt_oss_baseline_bounded.judge.jsonl'),('similarity','similarity.jsonl')]
    candidates={}
    for role,name in definitions:
        path=source/name;rows,rejects=read_jsonl(path,lambda r:result_contract(r,role))
        if rejects:raise ContractError('invalid reuse source')
        selected=[]
        for row in rows:
            if row['status']!='success' or row['case_id'] not in by_id:continue
            case=by_id[row['case_id']];candidate=candidates.get(row.get('candidate_request_fingerprint'))
            if role=='candidate':
                alias=row['candidate_model_alias'];params=run_models.CANDIDATE_MODELS[alias]
                if alias not in config['candidate_aliases']:continue
                expected=candidate_identity(case,params,run_models.SYSTEM_PROMPT+'\n'+run_models.USER_TEMPLATE,run_models.PROMPT_VERSION)
                base=base_result(case)
            else:
                if candidate is None:raise ContractError('reuse requires matching candidate response')
                base=base_result(case,candidate)
                if role=='judge':
                    model,params=judge_profile('gpt_oss_baseline_bounded')
                    expected=judge_identity(case,candidate,model,run_judge.SYSTEM_PROMPT+'\n'+run_judge.USER_TEMPLATE,run_judge.JUDGE_PROMPT_VERSION,params,run_judge.RESPONSE_FORMAT)
                else:expected=similarity_identity(case,candidate,config['embedding_model'],config['embedding_revision'])
            if row['request_fingerprint']!=expected['request_fingerprint']:raise ContractError('reuse scientific identity mismatch')
            current=refresh_metadata(row,base);result_contract(current,role);selected.append(current)
            if role=='candidate':candidates[current['request_fingerprint']]=current
        atomic_jsonl(output/name,selected);counts[role]=len(selected);hashes[name]=file_sha(path)
    if counts!=dict(candidate=10,judge=10,similarity=10):raise ContractError('expected exact valid TASK04A reuse')
    atomic_jsonl(output/'reuse_manifest.json',[dict(source_run=str(source),source_sha256=hashes,matching_reused_rows=counts,avoided_completions=20,avoided_semantic_comparisons=10)])


def promote_successes(output,name,role):
    """Publish validated successful pending jobs after a clean quota stop."""
    by_key={}
    for path in (output/name,output/(name+'.attempts.jsonl')):
        if not path.exists():continue
        rows,rejects=read_jsonl(path,lambda r:result_contract(r,role))
        if rejects:raise ContractError('invalid checkpoint results')
        for row in rows:
            if row['status']=='success':by_key[row['request_fingerprint']]=row
    if by_key:atomic_jsonl(output/name,list(by_key.values()))


def execute_expanded(config,report,resume=False):
    from . import run_models,run_judge,compute_similarity,analyze_results
    from .api import get_client
    from .attempt_budget import BudgetedClient,AttemptBudgetExceeded
    from .quota import QuotaGovernor
    from .provider_capabilities import judge_profile
    from .merge_results import merge
    output=project_path(config['output_dir']);started=time.perf_counter()
    context=dict(config_sha256=fingerprint(config),cases_sha256=file_sha(project_path(config['cases'])),manifest_sha256=file_sha(project_path(config['dataset_manifest'])))
    if resume:
        if strict_loads((output/'run_context.json').read_text())!=context:raise ContractError('changed expanded inputs')
    else:
        output.mkdir(parents=True,exist_ok=False);atomic_jsonl(output/'run_context.json',[context]);atomic_jsonl(output/'preflight.json',[report])
    original,rejects=read_jsonl(project_path(config['cases']));by_id={r['case_id']:r for r in original};cases=[]
    for cid in config['case_ids']:
        row=dict(by_id[cid]);row.pop('analysis_metadata_sha256',None)
        row.update(experiment_mode='EXPLORATORY_UNREVIEWED',execution_mode='LIVE',experiment_id=config['experiment_id'],human_correctness_labels='UNAVAILABLE');cases.append(row)
    case_path=output/'selected_cases.jsonl'
    if not resume:atomic_jsonl(case_path,cases);seed_reuse(config,output,cases)
    elif read_jsonl(case_path)[0]!=cases:raise ContractError('changed staged cases')
    receipt_path=output/'execution.json'
    prior=strict_loads(receipt_path.read_text()) if receipt_path.exists() else {}
    if prior.get('status')=='COMPLETED':return dict(status='COMPLETED_EXISTING_RUN',output_dir=str(output),new_provider_attempts=0)
    receipt=dict(experiment_mode='EXPLORATORY_UNREVIEWED',status='RUNNING',started_at_utc=prior.get('started_at_utc',utc_now()),stages=prior.get('stages',[]),previous_active_seconds=prior.get('active_seconds',0),completion_target=300,reused_completions=20,reused_semantic_comparisons=10)
    def save():
        receipt['active_seconds']=receipt['previous_active_seconds']+time.perf_counter()-started
        atomic_jsonl(receipt_path,[receipt])
    def stage(name,function,*args):
        t=time.perf_counter();entry=dict(stage=name,started_at_utc=utc_now(),status='RUNNING');receipt['stages'].append(entry);save()
        print('Stage',name,'starting',flush=True)
        try:value=function(*args);entry['status']='COMPLETED';return value
        except BaseException as exc:entry.update(status='FAILED',error_type=type(exc).__name__);raise
        finally:entry['wall_seconds']=time.perf_counter()-t;save()
    account=strict_loads(project_path(config['account_evidence']).read_text())
    ledger_path=output/'provider_attempts.jsonl';ledger=read_jsonl(ledger_path)[0] if ledger_path.exists() else []
    governor=QuotaGovernor(account['limits'],ledger,account.get('used_before_run'))
    client=BudgetedClient(get_client(config['timeout_seconds'],require_private=True),ledger_path,fingerprint(config),config['provider_attempt_budget'],config['max_attempts'],governor)
    common=dict(overwrite=False,allow_replace=False,timeout=config['timeout_seconds'],max_attempts=config['max_attempts'])
    candidate_path=output/'candidate.jsonl';judge_paths=[(name,output/(name+'.judge.jsonl')) for name in config['judge_profiles']]
    stop=None
    previous_end=5
    def dispatch(name,function,args,role):
        args.skip_exhausted=True
        try:return stage(name,function,args,client)
        except AttemptBudgetExceeded:raise
        except ContractError as exc:
            if not str(exc).startswith('required requests failed'):raise
            path=args.output
            failed=read_jsonl(Path(str(path)+'.attempts.jsonl'))[0]
            if any(r['status']=='failed' and r.get('error_code')!='RequestFailure' for r in failed):raise
            receipt.setdefault('failed_provider_stages',[]).append(name)
            promote_successes(output,path.name,role);save()
    try:
        for end in [5,15,25,35,45,50]:
            dispatch('candidates_through_'+str(end),run_models.run,SimpleNamespace(input=case_path,output=candidate_path,models=config['candidate_aliases'],limit=end,**common),'candidate')
            # The first five cached cases exercise the second judge before expansion.
            # Alternate small judge slices so one model's capacity refills while
            # the other is used; no parallel writers or unbounded concurrency.
            slices=[5] if end==5 else list(range(previous_end+2,end,2))+[end]
            for upto in slices:
                for name,path in judge_paths:
                    model,_=judge_profile(name)
                    dispatch(name+'_through_'+str(upto),run_judge.run,SimpleNamespace(cases=case_path,model_outputs=candidate_path,output=path,judge_model=model,judge_profile=name,limit=2*upto,**common),'judge')
            previous_end=end
    except (AttemptBudgetExceeded,ContractError) as exc:
        stop=type(exc).__name__;receipt.update(status='PARTIAL',stop_reason=stop);save()
    finally:
        promote_successes(output,'candidate.jsonl','candidate')
        for name,path in judge_paths:promote_successes(output,path.name,'judge')
    if len(read_jsonl(candidate_path)[0])<100 or any(not path.exists() or len(read_jsonl(path)[0])<100 for _,path in judge_paths):
        stop=stop or 'EXHAUSTED_PROVIDER_JOBS'
    os.environ['HF_HUB_CACHE']=str(project_path(config['embedding_cache']));os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    similarity=output/'similarity.jsonl'
    stage('similarity_cpu',compute_similarity.run,SimpleNamespace(cases=case_path,model_outputs=candidate_path,output=similarity,embedding_model=config['embedding_model'],revision=config['embedding_revision'],batch_size=16,device='cpu',limit=None,**common))
    all_merged=[]
    for name,path in judge_paths:
        if not path.exists():continue
        merged=output/(name+'.merged.jsonl');rows,_=merge(path,similarity,merged,allow_partial=bool(stop));all_merged.extend(rows)
        analysis=output/(name+'.analysis')
        options=['--input',str(merged),'--reconciliation',str(merged)+'.reconciliation.json','--candidate-outputs',str(candidate_path),'--judge-outputs',str(path),'--similarity-outputs',str(similarity),'--output-dir',str(analysis)]
        if stop:options+=['--allow-partial']
        if analysis.exists():options+=['--overwrite','--allow-replace']
        stage(name+'_analysis',analyze_results.run,analyze_results.parse_args(options))
    atomic_jsonl(output/'all_judges.merged.jsonl',all_merged)
    combined=output/'all_judges.analysis';options=['--input',str(output/'all_judges.merged.jsonl'),'--output-dir',str(combined)]
    if combined.exists():options+=['--overwrite','--allow-replace']
    stage('stratified_judge_comparison',analyze_results.run,analyze_results.parse_args(options))
    receipt.update(status='PARTIAL' if stop else 'COMPLETED',ended_at_utc=utc_now(),candidate_records=len(read_jsonl(candidate_path)[0]),similarity_records=len(read_jsonl(similarity)[0]),merged_records=len(all_merged),provider_reservations=len(client.rows),pacing_seconds=sum(r.get('pacing_seconds',0) for r in client.rows),network_wall_seconds=sum(r.get('wall_ms',0) for r in client.rows)/1000,token_usage=sum(r.get('token_usage',{}).get('total_tokens',0) for r in client.rows));save()
    return receipt
