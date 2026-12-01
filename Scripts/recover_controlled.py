"""TASK13 allowlisted recovery of never-dispatched, independent judge jobs.

The original global unknown-outcome guard is unchanged. This separate version
cannot retry its unknown job: only keys with zero original reservations qualify.
The complete historical ledger is copied, charged, and remains an immutable
prefix. New unknown outcomes stop this recovery slice. No semantic inference.
"""
import argparse
from collections import Counter
from pathlib import Path
import shutil,time
from .common import ROOT,ContractError,atomic_jsonl,read_jsonl,result_contract,strict_loads,utc_now
from .identity import fingerprint,judge_identity,base_result
from .controlled_experiment import OUT as SOURCE,PROFILES,live_gate,sha

OUT=ROOT/'experiment_runs/task13_controlled_recovery_v1'
DOC=ROOT/'docs/task13'


def plan(source=SOURCE):
    from .checkpoints import read_checkpoint
    from . import run_judge
    from .provider_capabilities import judge_profile
    config=strict_loads((source/'configuration.json').read_text())
    ledger,rejects=read_jsonl(source/'provider_attempts.jsonl')
    if rejects or len(ledger)!=210:raise ContractError('original 210-attempt history required')
    counts=Counter(r['logical_request_fingerprint'] for r in ledger)
    unknown={r['logical_request_fingerprint'] for r in ledger if 'UNKNOWN' in r['status']}
    checkpoint=read_checkpoint(source/'checkpoint.json');old={r['job_id']:r for r in checkpoint['jobs']}
    cases={c['case_id']:c for c in read_jsonl(source/'selected_cases.jsonl')[0]}
    done={r['request_fingerprint'] for p in PROFILES for r in read_jsonl(source/(p+'.judge.jsonl'))[0]}
    jobs={}
    for candidate in read_jsonl(source/'candidate.jsonl')[0]:
        result_contract(candidate,'candidate');case=cases[candidate['case_id']]
        for profile in PROFILES:
            model,params=judge_profile(profile)
            ident=judge_identity(case,candidate,model,run_judge.SYSTEM_PROMPT+'\n'+run_judge.USER_TEMPLATE,
                run_judge.JUDGE_PROMPT_VERSION,params,run_judge.RESPONSE_FORMAT)
            key=ident['request_fingerprint']
            if key in done or key in unknown:continue
            if key not in old or counts[key] or old[key]['state']!='EXHAUSTED':raise ContractError('recovery target not provably undispatched')
            job=dict(job_id=key,model=model,dependencies=[],max_attempts=2,role='judge',config_sha256=fingerprint(config))
            spec=fingerprint(dict(job={k:v for k,v in job.items() if k!='max_attempts'},dependencies={}))
            if old[key]['spec_sha256']!=spec:raise ContractError('original job specification changed')
            base=dict(base_result(case,candidate),**ident,judge_model=model,judge_profile=profile,
                judge_prompt_version=run_judge.JUDGE_PROMPT_VERSION,judge_generation_config=params,
                same_model_as_candidate=False,same_model_as_reference_generator=False)
            wire=dict(model=model,messages=run_judge.judge_messages(case['narrative'],case['question'],case['reference_answer'],candidate['model_response']),response_format=run_judge.RESPONSE_FORMAT,**params)
            jobs[key]=dict(job=job,base=base,params=wire)
    if len(jobs)!=12 or len(unknown)!=1 or unknown&set(jobs):raise ContractError('exactly 12 independent unsent jobs and one excluded unknown required')
    return config,ledger,jobs,unknown


def recover(account_path,execute=False,client=None):
    config,original,jobs,unknown=plan()
    report=dict(status='READY',source='task12',recovery='task13',original_attempts=210,
        eligible_never_dispatched_jobs=12,excluded_unknown_keys=sorted(unknown),allowed_jobs=sorted(jobs),
        total_original_attempt_ceiling=436,per_job_attempt_ceiling=2,
        explanation='Judge jobs depend only on immutable case/reference/answer, not another judge outcome. Exact original spec and zero reservations verified; original global guard not changed.')
    if not execute:return report
    live_gate(config,strict_loads(Path(account_path).read_text()))
    preflight=strict_loads((DOC/'PROVIDER_PREFLIGHT.json').read_text())
    if preflight.get('http_status')!=200 or not all(x.get('listed') and x.get('active') for x in preflight['required_models'].values()):raise ContractError('current required models unverified')
    from backend.execution import SingleWriter
    OUT.mkdir(parents=True,exist_ok=True)
    with SingleWriter(OUT/'execution.lock').acquire():
        names=['candidate.jsonl','selected_cases.jsonl','similarity.jsonl','configuration.json','checkpoint.json','checkpoint.json.sqlite3','provider_attempts.jsonl','provider_attempts.jsonl.events.jsonl']+[p+'.judge.jsonl' for p in PROFILES]
        source_hashes={n:sha(SOURCE/n) for n in names}
        context=dict(source_sha256=source_hashes,config_sha256=fingerprint(config),allowed_jobs=sorted(jobs),original_ceiling=436)
        path=OUT/'recovery_context.json'
        if path.exists() and strict_loads(path.read_text())!=context:raise ContractError('changed immutable recovery context')
        atomic_jsonl(path,[context])
        for n in ['candidate.jsonl','selected_cases.jsonl','similarity.jsonl','configuration.json','provider_attempts.jsonl','provider_attempts.jsonl.events.jsonl']:
            target=OUT/n
            if not target.exists():shutil.copyfile(SOURCE/n,target)
        ledger=read_jsonl(OUT/'provider_attempts.jsonl')[0]
        if ledger[:210]!=original or any('UNKNOWN' in r['status'] for r in ledger[210:]):raise ContractError('changed history or new unresolved recovery outcome; no dispatch')
        from .quota import QuotaGovernor
        from .attempt_budget import BudgetedClient,invoke_worker,AttemptBudgetExceeded
        from .scheduling import Scheduler
        from .api import get_client,call
        from .run_judge import validate_result
        account=strict_loads(Path(account_path).read_text())
        governor=QuotaGovernor(account['limits'],ledger,account['used_before_run'])
        bounded=BudgetedClient(client or get_client(45,require_private=True),OUT/'provider_attempts.jsonl',fingerprint(config),436,2,governor,allowed_jobs=set(jobs))
        def prepare(job,results):return dict(logical_key=job['job_id'],params=jobs[job['job_id']]['params'])
        def execute_job(job,results,p):
            if any('UNKNOWN' in r['status'] for r in bounded.rows[210:]):raise AttemptBudgetExceeded('new recovery outcome unknown; no further dispatch')
            def worker(_):
                value,metrics=call(bounded,p['params'],validate_result,attempts=1,timeout=45)
                row=dict(jobs[job['job_id']]['base'],**value,**metrics,status='success',timestamp_utc=utc_now(),
                    provider_attempts_for_job=bounded.counts[job['job_id']],recovery_version='task13')
                result_contract(row,'judge');return row
            return invoke_worker(job['job_id'],worker,{})
        start=time.perf_counter();before=len(bounded.rows)
        scheduler=Scheduler(OUT/'checkpoint.json',[r['job'] for r in jobs.values()],governor,prepare,execute_job,ledger=lambda:bounded.rows,total_limit=436)
        try:states=scheduler.run()
        finally:
            for profile in PROFILES:
                inherited=read_jsonl(SOURCE/(profile+'.judge.jsonl'))[0]
                fresh=[r for r in scheduler.results.values() if r['judge_profile']==profile]
                atomic_jsonl(OUT/(profile+'.judge.jsonl'),inherited+fresh)
            wait=scheduler.wait_seconds;scheduler.close()
        if any(sha(SOURCE/n)!=v for n,v in source_hashes.items()):raise ContractError('original TASK12 evidence changed')
        report.update(status='RECOVERED_UNDISPATCHED_UNKNOWN_PRESERVED' if states.get('SUCCEEDED')==12 else 'PARTIAL_RECOVERY',
            new_attempts=len(bounded.rows)-210,new_attempts_this_invocation=len(bounded.rows)-before,
            cumulative_attempts=len(bounded.rows),successful_recovery_jobs=states.get('SUCCEEDED',0),states=states,
            total_judge_evaluations=205+states.get('SUCCEEDED',0),unknown_outcomes_preserved=1,
            unknown_job_retried=False,wall_seconds=time.perf_counter()-start,quota_wait_seconds=wait,
            new_reported_tokens=sum(r.get('token_usage',{}).get('total_tokens',0) for r in bounded.rows[210:]),
            source_hashes_unchanged=True,semantic_inference_calls=0,ended_at_utc=utc_now())
        atomic_jsonl(OUT/'execution.json',[dict(report,config_sha256=fingerprint(config))])
        atomic_jsonl(DOC/'RECOVERY_EVIDENCE.json',[report]);return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--account',type=Path);p.add_argument('--execute',action='store_true')
    a=p.parse_args();print(recover(a.account,a.execute))


if __name__=='__main__':main()
