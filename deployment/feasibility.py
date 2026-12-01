"""Analytical planning from existing actual artifacts; never executes a workload."""
from collections import defaultdict
import argparse
import json
import math
from pathlib import Path
from statistics import mean
from Scripts.common import ROOT


def analyze():
    run=ROOT/'experiment_runs/task05_recovery_v1'
    files={'candidate':run/'candidate.jsonl','judge_baseline':run/'gpt_oss_baseline_bounded.judge.jsonl','judge_independent':run/'qwen_independent_proposed.judge.jsonl'}
    rows=[]
    for role,path in files.items():
        rows += [dict(r,planning_role=role) for r in (json.loads(line) for line in path.read_text(encoding='utf-8').splitlines())]
    assert len(rows)==300 and len({r['request_fingerprint'] for r in rows})==300 and all(r['status']=='success' and r['execution_mode']=='LIVE' for r in rows)
    cases=len({r['case_id'] for r in rows});by_model=defaultdict(list)
    for r in rows:by_model[r.get('judge_model') or r['candidate_model']].append(r)
    observed={}
    for model,items in by_model.items():
        tokens=[r['token_usage']['total_tokens'] for r in items if isinstance(r.get('token_usage'),dict) and isinstance(r['token_usage'].get('total_tokens'),(int,float))]
        latencies=[r['latency_ms'] for r in items if isinstance(r.get('latency_ms'),(int,float))]
        observed[model]=dict(successful_requests=len(items),token_observations=len(tokens),total_tokens=sum(tokens),mean_tokens=mean(tokens) if tokens else None,
            latency_observations=len(latencies),mean_latency_ms=mean(latencies) if latencies else None,
            roles={role:sum(r['planning_role']==role for r in items) for role in files})
    limits=dict(RPM=30,RPD=1000,TPM=8000,TPD=200000)
    scenarios=[]
    for name,n in [('50000_total_completion_cap',50000//6),('50000_candidate_completions',25000),('50000_merged_evaluations',12500)]:
        counts=dict(cases=n,candidate_generations=n*2,judge_evaluations=n*4,reference_generations=0,semantic_comparisons=n*2,
            provider_dispatches_no_retry=n*6,merged_records=n*4,pipeline_jobs=n*8)
        projected={model:dict(calls=int(n*o['successful_requests']/cases),estimated_success_tokens=n*o['total_tokens']/cases,
            service_seconds=n*o['successful_requests']/cases*o['mean_latency_ms']/1000 if o['mean_latency_ms'] else None) for model,o in observed.items()}
        max_calls=max(r['calls'] for r in projected.values());max_tokens=max(r['estimated_success_tokens'] for r in projected.values())
        counts.update(extra_reference_generations_if_required=n,dispatches_with_new_reference_per_case=n*7,
            max_attempts_if_cap_two=n*12,hypothetical_10pct_additional_attempts=math.ceil(n*6*.1))
        scenarios.append(dict(name=name,counts=counts,per_model=projected,
            request_only_daily_windows=math.ceil(max_calls/limits['RPD']),mean_token_daily_windows=math.ceil(max_tokens/limits['TPD']),
            request_only_minute_lower_bound=max_calls/limits['RPM'],mean_token_minute_lower_bound=max_tokens/limits['TPM'],
            historical_latency_serial_service_hours=sum(r['service_seconds'] or 0 for r in projected.values())/3600,
            bounded_50_case_runs=math.ceil(n/50),notes=['Daily windows are quota allocations, not an elapsed-time guarantee; resets and other organization usage are unknown.',
                'Future token and latency estimates assume the historical model/role mixture and prompt lengths; not a forecast or approval.']))
    bench=json.loads((ROOT/'docs/task06/BENCHMARK_RESULTS.json').read_text())
    gpu=next(r for r in bench['best_measured_configurations'] if r['device']=='cuda' and r['precision']=='fp32')
    cpu=next(r for r in bench['configurations'] if r['device']=='cpu' and r['method']=='paired')
    for scenario in scenarios:
        n=scenario['counts']['cases'];pairs=scenario['counts']['semantic_comparisons']
        scenario['conditional_laptop_embedding_seconds']=dict(cpu_paired=pairs/cpu['median_pairs_per_second'],gpu_fp32=pairs/gpu['median_pairs_per_second'])
    checkpoint=run/'checkpoint.json';jobfiles=list((run/'job_results').glob('*.json'))
    structured=list(files.values())+[run/'similarity.jsonl',run/'all_judges.merged.jsonl',checkpoint,run/'provider_attempts.jsonl']+jobfiles
    total_bytes=sum(p.stat().st_size for p in structured)
    for scenario in scenarios:
        n=scenario['counts']['cases'];scenario['conditional_storage_bytes']=dict(structured_artifacts=math.ceil(total_bytes*n/cases),checkpoint=math.ceil(checkpoint.stat().st_size*n/cases))
    database=ROOT/'.local-tmp/task10/wsl-offline/projection.sqlite3'
    db_bytes=database.stat().st_size if database.is_file() else None
    for scenario in scenarios:
        scenario['conditional_storage_bytes']['sqlite_at_observed_snapshot_density']=math.ceil(db_bytes*scenario['counts']['merged_records']/408) if db_bytes else None
    return dict(status='PLANNING_ONLY_NOT_EXECUTED',source_snapshot='TASK05 canonical; overlapping earlier snapshots not added',historical_successful_completions=300,
        historical_roles=dict(candidate=100,judge=200,reference=0,semantic_comparisons_not_hosted=100),observed=observed,
        historical_structured_bytes=total_bytes,historical_checkpoint_bytes=checkpoint.stat().st_size,historical_job_result_files=len(jobfiles),
        historical_sqlite_bytes=db_bytes,historical_sqlite_scope='Local Linux projection of 408 overlapping historical evaluations, role/job/metric/artifact metadata; density extrapolation only',
        public_limits_assumed=limits,limits_source='https://console.groq.com/docs/rate-limits',checked_date='2026-11-30',current_account_verified=False,
        scenarios=scenarios,independent_observations_available=50,
        limitations=['No 50000-completion workload, hosted call, paid upgrade or local LLM inference executed.',
            'Existing 50 cases cannot become thousands of independent observations by repetition. New data/review/repetition protocol is required.',
            'Organization/model bucket sharing, available quota, reset times, failures and billed/reasoning token behavior require actual account evidence.',
            'Historical success tokens exclude failed-attempt usage; 10 percent retry overhead and cap-two are planning scenarios only.',
            'Storage extrapolation excludes figures, SQLite indexes/WAL/backup headroom, new prompts, weights and caches.',
            'Embedding projection uses the laptop actual 100-pair transformer measurements, not cached/tensor 50000-pair tests, and is not remote performance.',
            'Current API caps 50 cases/600 attempts; charts cap 5000 rows; file adapter reads cap 8 MiB. Use authorized bounded runs; no unbounded launch exists.'])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args();target=args.output.resolve()
    if not target.is_relative_to(ROOT) or target.exists():p.error('new project-local evidence required')
    result=analyze();target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(historical_successes=result['historical_successful_completions'],observed=result['observed'],scenarios=[dict(name=s['name'],counts=s['counts'],request_daily_windows=s['request_only_daily_windows'],token_daily_windows=s['mean_token_daily_windows'],embeddings=s['conditional_laptop_embedding_seconds'],storage=s['conditional_storage_bytes']) for s in result['scenarios']]),indent=2))


if __name__=='__main__':main()
