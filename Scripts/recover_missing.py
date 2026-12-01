"""Exactly TASK05's separately authorized missing F03_B recovery; no history reset."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import time
from .common import ROOT,ContractError,atomic_jsonl,read_jsonl,result_contract,strict_loads,utc_now
from .identity import fingerprint,base_result,candidate_identity,judge_identity,similarity_identity,text_hash
from .attempt_budget import BudgetedClient,invoke_worker
from .quota import QuotaGovernor
from .scheduling import Scheduler,status
from .experiment_preflight import file_sha,runtime_contract

INSTRUCTION='ec006d45d3df868244f4aa7202c72dc92e23fbe92123f0075e15aebd8ca506bc'
CASE='AUTHORED_V1_F03_B'


def recover(config_path,execute=False):
    from . import run_models,run_judge,compute_similarity,analyze_results
    from .api import get_client,private_key
    from .provider_capabilities import judge_profile
    from .merge_results import merge
    c=strict_loads(Path(config_path).read_text());source=ROOT/c['source_run'];output=ROOT/c['output_dir']
    if not (c.get('protocol')=='TASK05_MISSING_F03_B_RECOVERY_V1' and c.get('case_id')==CASE and c.get('candidate_aliases')==['gpt_oss_20b','qwen_3_8_27b'] and c.get('judge_profiles')==['gpt_oss_baseline_bounded','qwen_independent_proposed'] and c.get('embedding_model')=='sentence-transformers/all-mpnet-base-v2' and c.get('embedding_revision')=='e8c3b32edf5434bc2275fc9bab85f82640a19130'):
        raise ContractError('exact accepted matrix and pinned encoder required')
    authority=strict_loads((ROOT/c['authorization']).read_text());account=strict_loads((ROOT/c['account_evidence']).read_text())
    if not (authority.get('source_type')=='EXPLICIT_PROJECT_OWNER_INSTRUCTION' and authority.get('instruction_sha256')==INSTRUCTION and authority.get('config_sha256')==fingerprint(c)
        and authority.get('case_id')==CASE and authority.get('candidate_model')=='qwen/qwen3.8-27b' and authority.get('new_attempt_limit')==c.get('new_attempt_limit')==6 and authority.get('additional_per_job_limit')==c.get('additional_per_job_limit')==2 and authority.get('free_only') is True):raise ContractError('exact TASK05 recovery authority required')
    if not (source==ROOT/'experiment_runs/task04b_expanded_v1' and output==ROOT/'experiment_runs/task05_recovery_v1' and c.get('runtime_contract_sha256')==runtime_contract(c)):raise ContractError('changed recovery source, output or model contract')
    age=(datetime.now(timezone.utc)-datetime.fromisoformat(account['checked_at_utc'])).total_seconds()
    if not (0<=age<86400 and account.get('billing_mode')=='FREE_ONLY' and account.get('paid_charges_enabled') is False and {'qwen/qwen3.8-27b','openai/gpt-oss-120b'}<=set(account.get('active_model_ids',[]))):raise ContractError('current verified free account evidence required')
    private_key()
    names=['selected_cases.jsonl','candidate.jsonl','gpt_oss_baseline_bounded.judge.jsonl','qwen_independent_proposed.judge.jsonl','similarity.jsonl','provider_attempts.jsonl']
    original_hashes={name:file_sha(source/name) for name in names}
    if c.get('source_sha256')!=original_hashes:raise ContractError('TASK04B snapshot changed; preserve original evidence')
    if not execute:return dict(status='READY',new_attempt_limit=6,additional_per_job_limit=2,source_preserved=True)
    output.mkdir(parents=True,exist_ok=True)
    context=dict(config_sha256=fingerprint(c),source_sha256=original_hashes,experiment_mode='EXPLORATORY_UNREVIEWED')
    context_path=output/'run_context.json'
    if context_path.exists() and strict_loads(context_path.read_text())!=context:raise ContractError('changed recovery context')
    atomic_jsonl(context_path,[context]);atomic_jsonl(output/'recovery_allowance.json',[dict(authority,original_failed_attempts=2,historical_ledger_sha256=original_hashes['provider_attempts.jsonl'],note='Separate allowance; original retry counts retained unchanged.')])
    cases=read_jsonl(source/'selected_cases.jsonl')[0];by_id={r['case_id']:r for r in cases};target=by_id[CASE]
    if any(r.get('experiment_mode')!='EXPLORATORY_UNREVIEWED' or r.get('labels_validated') is not False or r.get('synthetic') is not False for r in cases):raise ContractError('only original real exploratory inputs allowed')
    atomic_jsonl(output/'selected_cases.jsonl',cases)
    jobs=[];seeds={};builders={};roles={};cached_candidates={}
    raw={}
    for role,name in [('candidate','candidate.jsonl'),('gpt_oss_baseline_bounded','gpt_oss_baseline_bounded.judge.jsonl'),('qwen_independent_proposed','qwen_independent_proposed.judge.jsonl'),('similarity','similarity.jsonl')]:
        kind='judge' if role in c['judge_profiles'] else role
        rows,rejects=read_jsonl(source/name,lambda r:result_contract(r,kind))
        if rejects or len(rows)!=99:raise ContractError('invalid accepted source snapshot')
        raw[role]={r['request_fingerprint']:r for r in rows}
    def job_id(role,cid,alias):return role+':'+cid+':'+alias
    def plan(role,case,alias,parent=None):
        jid=job_id(role,case['case_id'],alias);config=run_models.CANDIDATE_MODELS[alias]
        model=config['model'] if role=='candidate' else judge_profile(role)[0] if role in c['judge_profiles'] else None
        definition=dict(case_fingerprint=case['case_fingerprint'],context_fingerprint=case['context_fingerprint'],reference_answer_sha256=text_hash(case['reference_answer']) if role!='candidate' else None,runtime_contract_sha256=c['runtime_contract_sha256'],role=role,alias=alias,embedding_revision=c['embedding_revision'] if role=='similarity' else None)
        jobs.append(dict(job_id=jid,model=model,dependencies=[parent] if parent else [],definition=definition,max_attempts=2));roles[jid]=role
        def build(results):
            candidate=results[parent] if parent else None;base=base_result(case,candidate)
            if role=='candidate':
                identity=candidate_identity(case,config,run_models.SYSTEM_PROMPT+'\n'+run_models.USER_TEMPLATE,run_models.PROMPT_VERSION)
                params=dict(model=config['model'],messages=run_models.candidate_messages(case['narrative'],case['question']),temperature=config['temperature'],max_completion_tokens=config['max_completion_tokens'],stream=False,**config.get('extra_params',{}))
                base.update(**identity,candidate_model=config['model'],candidate_model_alias=alias,candidate_request_fingerprint=identity['request_fingerprint'],prompt_version=run_models.PROMPT_VERSION,generation_config=config,temperature=config['temperature'],max_completion_tokens=config['max_completion_tokens'])
            elif role in c['judge_profiles']:
                judge,params_config=judge_profile(role)
                identity=judge_identity(case,candidate,judge,run_judge.SYSTEM_PROMPT+'\n'+run_judge.USER_TEMPLATE,run_judge.JUDGE_PROMPT_VERSION,params_config,run_judge.RESPONSE_FORMAT)
                params=dict(model=judge,messages=run_judge.judge_messages(case['narrative'],case['question'],case['reference_answer'],candidate['model_response']),response_format=run_judge.RESPONSE_FORMAT,**params_config)
                base.update(**identity,judge_model=judge,judge_prompt_version=run_judge.JUDGE_PROMPT_VERSION,judge_generation_config=params_config,same_model_as_candidate=judge==candidate['candidate_model'],same_model_as_reference_generator=judge==case.get('reference_model'))
            else:
                identity=similarity_identity(case,candidate,c['embedding_model'],c['embedding_revision']);params={}
                base.update(**identity,embedding_model=c['embedding_model'],embedding_revision=c['embedding_revision'])
            return dict(params=params,logical_key=identity['request_fingerprint'],base=base,case=case,candidate=candidate)
        builders[jid]=build
        if parent is None or parent in seeds:
            prepared=build(seeds);previous=raw[role].get(prepared['logical_key'])
            if previous is not None:seeds[jid]=previous
        return jid
    for case in cases:
        for alias in c['candidate_aliases']:
            parent=plan('candidate',case,alias)
            for role in c['judge_profiles']+['similarity']:plan(role,case,alias,parent)
    missing=[job for job in jobs if job['job_id'] not in seeds]
    if len(missing)!=4 or any(CASE not in j['job_id'] or not j['job_id'].endswith('qwen_3_8_27b') for j in missing):raise ContractError('recovery must contain exactly the one missing generation and its dependents')
    target_key=builders[job_id('candidate',CASE,'qwen_3_8_27b')](seeds)['logical_key']
    historical=[r for r in read_jsonl(source/'provider_attempts.jsonl')[0] if r['logical_request_fingerprint']==target_key]
    if len(historical)!=2 or any(r['status']!='REQUEST_FAILED' or r.get('http_status')!=429 for r in historical):raise ContractError('unexpected historical missing-job attempts; preserve for review')
    ledger_path=output/'provider_attempts.jsonl';ledger=read_jsonl(ledger_path)[0] if ledger_path.exists() else []
    governor=QuotaGovernor(account['limits'],ledger,account['used_before_run'])
    allowed=set();client=BudgetedClient(get_client(c['timeout_seconds'],require_private=True),ledger_path,fingerprint(c),6,2,governor,allowed_jobs=allowed)
    start=time.perf_counter();timings={};encoder=None
    def prepare(job,results):
        prepared=builders[job['job_id']](results)
        if job['model'] is not None:allowed.add(prepared['logical_key'])
        return prepared
    def execute_job(job,results,p):
        nonlocal encoder
        from .api import call
        role=roles[job['job_id']];t=time.perf_counter()
        if job['model'] is not None:
            validator=(lambda value:value) if role=='candidate' else run_judge.validate_result
            value,metrics=invoke_worker(p['logical_key'],lambda _:call(client,p['params'],validator,attempts=1,timeout=c['timeout_seconds']),{})
            result=dict(p['base'],**metrics)
            if role=='candidate':result.update(model_response=value,candidate_response_sha256=text_hash(value))
            else:result.update(value)
            kind='candidate' if role=='candidate' else 'judge'
        else:
            if encoder is None:
                os.environ['HF_HUB_CACHE']=str(ROOT/c['embedding_cache']);os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
                from sentence_transformers import SentenceTransformer
                loading=time.perf_counter();encoder=SentenceTransformer(c['embedding_model'],revision=c['embedding_revision'],device='cpu',local_files_only=True);timings['model_constructor_seconds']=time.perf_counter()-loading
            values=compute_similarity.process_batch([dict(reference_answer=p['case']['reference_answer'],candidate_response=p['candidate']['model_response'])],encoder)
            if values[0]['status']!='success':raise ContractError('missing semantic comparison failed')
            result=dict(p['base'],**values[0]);kind='similarity'
        result.update(status='success',error=None,timestamp_utc=utc_now());result_contract(result,kind)
        timings[job['job_id']]=time.perf_counter()-t;return result
    scheduler=Scheduler(output/'checkpoint.json',jobs,governor,prepare,execute_job,ledger=lambda:client.rows,total_limit=6,seeds=seeds)
    scheduler.run()
    published={}
    for role,name in [('candidate','candidate.jsonl'),('similarity','similarity.jsonl')]+[(r,r+'.judge.jsonl') for r in c['judge_profiles']]:
        rows=[scheduler.results[j['job_id']] for j in jobs if roles[j['job_id']]==role and j['job_id'] in scheduler.results];atomic_jsonl(output/name,rows);published[role]=len(rows)
    complete=all(row['state']=='SUCCEEDED' for row in scheduler.rows.values())
    if complete:
        merged_rows=[]
        for role in c['judge_profiles']:
            merged=output/(role+'.merged.jsonl');rows,_=merge(output/(role+'.judge.jsonl'),output/'similarity.jsonl',merged);merged_rows.extend(rows)
            analyze_results.run(analyze_results.parse_args(['--input',str(merged),'--reconciliation',str(merged)+'.reconciliation.json','--candidate-outputs',str(output/'candidate.jsonl'),'--judge-outputs',str(output/(role+'.judge.jsonl')),'--similarity-outputs',str(output/'similarity.jsonl'),'--output-dir',str(output/(role+'.analysis'))]+(['--overwrite','--allow-replace'] if (output/(role+'.analysis')).exists() else [])))
        atomic_jsonl(output/'all_judges.merged.jsonl',merged_rows)
        analyze_results.run(analyze_results.parse_args(['--input',str(output/'all_judges.merged.jsonl'),'--output-dir',str(output/'all_judges.analysis')]+(['--overwrite','--allow-replace'] if (output/'all_judges.analysis').exists() else [])))
        from .analysis.cross_judge import run
        run(output)
    if any(file_sha(source/name)!=digest for name,digest in original_hashes.items()):raise ContractError('original TASK04B evidence changed')
    receipt=dict(status='COMPLETED' if complete else 'PARTIAL',experiment_mode='EXPLORATORY_UNREVIEWED',additional_provider_attempts=len(client.rows),additional_successful_completions=sum(r['status']=='RESPONSE_RECEIVED' for r in client.rows),new_allowance=6,historical_attempts_preserved=True,original_source_sha256=original_hashes,published=published,checkpoint=status(output/'checkpoint.json'),wall_seconds=time.perf_counter()-start,quota_wait_seconds=scheduler.wait_seconds,provider_pacing_seconds=sum(r.get('pacing_seconds',0) for r in client.rows),network_wall_seconds=sum(r.get('wall_ms',0) for r in client.rows)/1000,token_usage=sum(r.get('token_usage',{}).get('total_tokens',0) for r in client.rows),timings=timings,merged_records=200 if complete else 198,reference_status='DRAFT_UNVERIFIED',human_H_labels='UNAVAILABLE')
    atomic_jsonl(output/'recovery_receipt.json',[receipt]);return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True);p.add_argument('--execute',action='store_true')
    a=p.parse_args();print(json.dumps(recover(a.config,a.execute),indent=2))


if __name__=='__main__':main()
