"""Consolidate actual measurements and six research figure pairs; no workloads."""
import ast,csv,hashlib,json,platform,statistics,sys,xml.etree.ElementTree as ET,zipfile
from pathlib import Path
from Scripts.common import ROOT
DOCS=ROOT/'docs/task11b'
def load(name):return json.loads((DOCS/name).read_text())
def main():
    original=[load(f'original_99_r{i}.json') for i in [5,6]];optimized=[load(f'optimized_99_r{i}.json') for i in [5,6]]
    comparison=original+optimized
    assert len({r['input_sha256'] for r in comparison})==len({r['harness_sha256'] for r in comparison})==1
    assert all(r['completed_jobs']==132 and r['provider_attempts']==99 and r['duplicate_successes']==r['unknown_jobs']==r['failed_jobs']==0 and r['simulated_elapsed_seconds']==65.5 for r in comparison)
    median=lambda rows,key:statistics.median(r[key] for r in rows)
    before=median(original,'scheduling_wall_seconds');after=median(optimized,'scheduling_wall_seconds')
    cp_before=statistics.median(r['components_seconds']['checkpoint_publication'] for r in original)
    cp_after=statistics.median(r['incremental_checkpoint']['publication_seconds']+r['checkpoint_store_initialization_seconds'] for r in optimized)
    progression=[optimized[-1],load('optimized_999_r1.json'),load('optimized_9999_r1.json'),load('optimized_49998_r1.json')]
    assert all(r['status']=='COMPLETED' and r['pending_jobs']==r['blocked_jobs']==0 for r in progression[:3])
    last=progression[-1];assert last['completed_jobs']+last['pending_jobs']+last['blocked_jobs']==66664 and last['status']=='BOUNDED_STOP'
    assert load('PROCESS_RECOVERY.json')['status']=='PASS' and load('HTTP_VERIFICATION.json')['status']=='PASS'
    reg=ET.parse(DOCS/'regression.xml').getroot();suite=reg.find('testsuite');assert suite.get('tests')=='430' and suite.get('failures')==suite.get('errors')=='0' and suite.get('skipped')=='1'
    identities=lambda doc:{(r.get('classname'),r.get('name')) for r in doc.iter('testcase')}
    assert identities(ET.parse(ROOT/'docs/task10b/regression.xml').getroot())<=identities(reg)
    with zipfile.ZipFile(ROOT.parent/'JudgeBreakPoint_TASK10B_REVIEW.zip') as z:
        old=json.loads(z.read('REVIEW_CONTENTS.json'))['files'];old_common=z.read('Scripts/common.py').decode()
    index={r['path']:r for r in old};protected=[r for r in old if r['path'].startswith(('experiment_runs/','benchmarks/authored_v1/'))]
    unchanged=['Scripts/sheshnag.py','Scripts/sheshnag_cli.py','Scripts/sheshnag_experiment.py','Scripts/prompts.py','Scripts/api.py','Scripts/run_models.py','Scripts/run_judge.py','Scripts/compute_similarity.py','Scripts/merge_results.py','Scripts/identity.py','backend/schema.sql','requirements-lock-windows-cpu.txt','frontend/package-lock.json']
    unchanged += [r['path'] for r in old if r['path'].startswith('frontend/src/')]
    for r in protected+[index[name] for name in unchanged]:assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
    assert hashlib.sha256((ROOT/'benchmarks/task11b/original_scheduling.py').read_bytes()).hexdigest()==index['Scripts/scheduling.py']['sha256']
    assert hashlib.sha256((ROOT/'benchmarks/task11b/original_attempt_budget.py').read_bytes()).hexdigest()==index['Scripts/attempt_budget.py']['sha256']
    def functions(source):return {n.name:ast.get_source_segment(source,n) for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)}
    old_funcs=functions(old_common);new_funcs=functions((ROOT/'Scripts/common.py').read_text())
    for name in ['serialized','atomic_jsonl','case_contract','result_contract','validate_identity']:assert old_funcs[name]==new_funcs[name]
    frontend=json.loads((ROOT/'docs/task10b/frontend_build.json').read_text())
    for r in frontend['build_files']:assert hashlib.sha256((ROOT/'frontend/dist'/r['path']).read_bytes()).hexdigest()==r['sha256']
    result=dict(task='TASK11B',status='COMPLETED_PRIMARY_TARGETS_LARGEST_BOUNDED',primary_targets_completed=True,largest_fully_completed_completions=9999,hosted_LLM_calls=0,institution_connections=0,
        controlled_comparison=dict(repeats=[5,6],method='Serial separate processes, alternated order, no concurrent benchmark/recovery/regression worker; identical harness/input/dependencies/mock/quota/failure-free pattern and filesystem',original_scheduler_median_seconds=before,optimized_scheduler_median_seconds=after,scheduler_speedup=before/after,original_end_to_end_median_seconds=median(original,'end_to_end_wall_seconds'),optimized_end_to_end_median_seconds=median(optimized,'end_to_end_wall_seconds'),checkpoint_before_median_seconds=cp_before,checkpoint_after_median_seconds=cp_after,checkpoint_reduction_fraction=1-cp_after/cp_before,original_completions_per_second=99/before,optimized_completions_per_second=99/after,both_sync_each_attempt_reservation_and_outcome=True,both_atomic_fsynced_result_files=True,sqlite_sync='WAL + synchronous=FULL; commit timing includes C-level synchronization, not separately instrumented fsync',pilot_exclusions='Repeats 1–4 retained as profiling/development data, some with overlapping verification I/O; not included in controlled medians.'),
        full_progression=progression,root_profile=load('original_99_r1.json'),process_recovery=load('PROCESS_RECOVERY.json'),resume=load('RESUME_VERIFICATION.json'),http=load('HTTP_VERIFICATION.json'),
        verification=dict(backend_passed=429,backend_skipped=1,backend_cases=430,all_413_prior_cases_preserved=True,regression_runs=1,regression_seconds=float(suite.get('time')),targeted_prior_cases_passed=81,new_durability_cases_passed=17,frontend_tests_passed=14,frontend_reused=True,frontend_build_reused_and_hash_verified=True,frontend_source_unchanged=True,sheshnag_source_unchanged=True,protected_historical_files=len(protected),unchanged_critical_sources=unchanged,unchanged_common_scientific_and_atomic_functions=['serialized','atomic_jsonl','case_contract','result_contract','validate_identity']),
        environment=dict(platform=platform.platform(),python=platform.python_version(),filesystem='Project-local B:/MLSE NTFS workspace; same location before/after'),
        remaining_limitations=['49,998 plan stopped at 180-second scheduling bound; 6,728 provider-like outputs and 10,092 core successes, not a completed 49,998 experiment.','Bulk reload of the 66,664-job partial plan was stopped when per-result file opens/validation became slow. Saved state/results remain private and preserved; no new dispatch was permitted.','Full 9,999 run reload passed: 13,332 successful cached jobs, 9,999 preserved attempts, zero new dispatches.','Process interruption/rollback/corruption/blocked WAL compaction tested; no hardware power-loss guarantee.','Corrupt/truncated attempt journals fail closed and require explicit operator reconciliation; they are not silently repaired.','Legacy v1 checkpoints/ledgers remain writable in their original full-snapshot format; new files use v2. No historical migration was performed.','Readiness grouping applies only to exact QuotaGovernor model/reservation-amount equivalence; other governors fall back to individual groups.','Some progressive runs overlapped bounded test/recovery activity; only repeats 5/6 support controlled speedup. Few sizes/repetitions do not establish asymptotic complexity.','Reported stage wall excludes interpreter startup and final connection-close/report printing; SQLite FULL commits are durable before those boundaries.','RSS is process-lifetime peak including imports/analysis. Storage includes working files and live WAL before close, not archive size.','Append-only attempt journals retain both reservation/outcome events and are capped at 256 MiB; no unsafe journal truncation/compaction is performed.','Per-result atomic fsync/replace, per-attempt fsync and SQLite commits remain measurable bottlenecks; initialization/cache validation also grows with planned size.','Synthetic semantic outputs are not transformer inference; simulated quota/provider time is not physical elapsed time.','Large database HTTP benchmarks, GPU benchmarks and all Sheshnag remote operations were not repeated.'])
    (DOCS/'SCALABILITY_RESULTS.json').write_text(json.dumps(result,indent=2)+'\n')
    all_runs=[load(p.name) for p in sorted(DOCS.glob('*_r*.json'))]
    def flatten(row,prefix=''):
        out={}
        for k,v in row.items():
            key=prefix+k
            if isinstance(v,dict):out.update(flatten(v,key+'.'))
            else:out[key]=v
        return out
    flat=[flatten(r) for r in all_runs];fields=list(dict.fromkeys(k for r in flat for k in r))
    with (DOCS/'RAW_MEASUREMENTS.csv').open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(flat)
    (DOCS/'RAW_MEASUREMENTS.json').write_text(json.dumps(all_runs,indent=2)+'\n')
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    folder=DOCS/'figures';folder.mkdir(exist_ok=True)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':160})
    def save(fig,name):
        fig.suptitle('TASK11B • ACTUAL LOCAL SOFTWARE • MOCK PROVIDERS / SYNTHETIC SEMANTICS',fontsize=9,color='#555555');fig.tight_layout(rect=(0,0,1,.94))
        for ext in ['png','svg']:fig.savefig(folder/(name+'.'+ext),bbox_inches='tight')
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4.5));ax.bar(['Original','Optimized'],[before,after],color=['#8497ae','#277f9e']);ax.set(ylabel='Scheduler wall seconds',title=f'99 completions / 132 jobs • median of two serial runs • {before/after:.2f}×')
    for i,rows in enumerate([original,optimized]):ax.scatter([i]*2,[r['scheduling_wall_seconds'] for r in rows],c='black',s=25)
    save(fig,'01_controlled_runtime')
    fig,axes=plt.subplots(1,2,figsize=(10,4.5));axes[0].bar(['Original full\ncheckpoint','Incremental\nWAL/FULL'],[cp_before,cp_after],color=['#8497ae','#277f9e']);axes[0].set(ylabel='Measured publication seconds',title='Includes checkpoint initialization')
    old_attempt=statistics.median(r['components_seconds']['attempt_publication'] for r in original);new_attempt=statistics.median(r['attempt_journal']['publication_seconds'] for r in optimized)
    axes[1].bar(['Full ledger\nrewrite','Fsynced\nevents'],[old_attempt,new_attempt],color=['#8497ae','#277f9e']);axes[1].set(ylabel='Measured publication seconds',title='198 durable reservation/outcome writes');save(fig,'02_persistence_cost')
    full=progression[:3];x=[r['completed_completions'] for r in full]
    fig,ax=plt.subplots(figsize=(8,4.5));ax.plot(x,[r['scheduling_wall_seconds'] for r in full],marker='o',label='Scheduler');ax.plot(x,[r['end_to_end_wall_seconds'] for r in full],marker='s',label='Through database projection');ax.set(xscale='log',yscale='log',xlabel='Fully completed simulated provider outputs',ylabel='Actual wall seconds',title='Completed matrices only • trend is not a complexity proof');ax.legend();save(fig,'03_runtime_scaling')
    fig,ax=plt.subplots(figsize=(8,4.5));ax.plot(x,[r['software_completions_per_second'] for r in full],marker='o',label='Fully complete');ax.scatter([last['requested_completions']],[last['software_completions_per_second']],marker='x',s=90,color='#b67427',label='49,998 plan: only 6,728 outputs completed');ax.set(xscale='log',xlabel='Planned simulated provider outputs',ylabel='Completed outputs / scheduler wall second',title='Throughput retains all required dispatch/result synchronization');ax.legend(fontsize=8);save(fig,'04_throughput')
    fig,axes=plt.subplots(1,2,figsize=(10,4.5));labels=['99','999','9,999','49,998\npartial']
    axes[0].bar(labels,[r['peak_rss_bytes']/1048576 for r in progression]);axes[0].set(ylabel='Process lifetime peak RSS MiB',title='Includes imports and summary analysis')
    axes[1].bar(labels,[r['storage_bytes']/1048576 for r in progression]);axes[1].set(ylabel='Working storage MiB',title='Full planned state; WAL before connection close');save(fig,'05_memory_storage')
    fig,axes=plt.subplots(1,2,figsize=(10,4.5));axes[0].bar(['Success','Pending','Blocked','Failed','Unknown'],[10092,16666,39906,0,0]);axes[0].set(ylabel='Core jobs',title='49,998 plan • 180-second scheduling bound');axes[0].tick_params(axis='x',labelrotation=20)
    axes[1].bar(['Reservation','Dispatch','Response','SQL write','Torn event','Compaction'],[1]*6,color='#277f9e');axes[1].set(ylim=(0,1.2),yticks=[0,1],yticklabels=['','Passed'],title='Six actual process-interruption scenarios');axes[1].tick_params(axis='x',labelrotation=35);save(fig,'06_outcomes_recovery')
    print(json.dumps(dict(status=result['status'],before_seconds=before,after_seconds=after,speedup=before/after,checkpoint_before=cp_before,checkpoint_after=cp_after,checkpoint_reduction_percent=100*(1-cp_after/cp_before),peak_full_9999_MiB=progression[2]['peak_rss_bytes']/1048576,peak_largest_MiB=last['peak_rss_bytes']/1048576,figure_pairs=6),indent=2))
if __name__=='__main__':main()
