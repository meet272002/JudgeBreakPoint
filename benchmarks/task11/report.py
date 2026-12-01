"""Consolidate actual local synthetic measurements and six PNG/SVG pairs."""
import csv,hashlib,json,sys,xml.etree.ElementTree as ET,zipfile
from pathlib import Path
from .workloads import ROOT,STATE,DOCS

def load(name):return json.loads((DOCS/name).read_text())
def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    pipeline=[load(f'pipeline_{n}.json') for n in [100,1000]]
    for row in pipeline:
        checkpoint=json.loads((STATE/f"pipeline_{row['target_completions']}"/'checkpoint.json').read_text())
        for prefix,field in [('C','completed_candidates'),('J','completed_judges'),('S','completed_semantics')]:
            row[field]=sum(r['state']=='SUCCEEDED' and r['job_id'].startswith(prefix) for r in checkpoint['jobs'])
    http=load('http_summary.json');before=load('database_before.json');after=load('database_after.json')
    regression=ET.parse(DOCS/'regression.xml').getroot();suite=regression.find('testsuite')
    assert suite.get('tests')=='375' and suite.get('failures')==suite.get('errors')=='0' and suite.get('skipped')=='1'
    identities=lambda node:{(r.get('classname'),r.get('name')) for r in node.iter('testcase')}
    current=identities(regression)
    assert identities(ET.parse(ROOT/'docs/task09/regression_final.xml').getroot())<=current
    assert identities(ET.parse(ROOT/'docs/task10/targeted.xml').getroot())<=current
    # Verify canonical research bytes against the accepted archive, not reimport.
    with zipfile.ZipFile(ROOT.parent/'JudgeBreakPoint_TASK10_REVIEW.zip') as z:
        prior=json.loads(z.read('REVIEW_CONTENTS.json'))
    protected=[r for r in prior['files'] if r['path'].startswith('experiment_runs/') or r['path'].startswith('benchmarks/authored_v1/')]
    assert all(hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'] for r in protected)
    assert load('browser.json')['status']=='PASS'
    assert load('frontend_build.json')['exit_code']==load('frontend_tests.json')['exit_code']==0
    for rows,name in [(pipeline,'pipeline'),(http,'http_summary'),(load('http_requests.json'),'http_requests'),(before['pages'],'pagination_before'),(after['pages'],'pagination_after'),(load('database_seed.json'),'database_seed')]:
        fields=list(dict.fromkeys(k for r in rows for k,v in r.items() if not isinstance(v,(list,dict))))
        with (DOCS/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
    deferred=[dict(target_completions=n,planned_completions=(n//3)*3,planned_candidates=n//3,planned_judges=2*(n//3),planned_semantics=n//3,planned_jobs=4*(n//3),status='DEFERRED_LOCAL_PRACTICAL_LIMIT',executed=False,reason='999-completion matrix hit 45-second bound with 423 completions; full-checkpoint serialization and repeated scheduler scans dominate. Larger matrices not dispatched.') for n in [10000,50000]]
    result=dict(task='TASK11',status='PARTIAL',evidence='Actual local software timing with deterministic synthetic providers/encoders; NOT LLM inference',hosted_calls=0,sheshnag_connections=0,gpu_benchmarks=0,pipeline=pipeline,deferred_workloads=deferred,largest_fully_completed_matrix=dict(provider_completions=99,candidates=33,judges=66,semantic_jobs=33,total_jobs=132,failed=0,duplicate_successes=0),largest_bounded_execution=dict(provider_completions=423,total_jobs=634,complete_cases=105,merged_records=210,failed=0,duplicate_successes=0,pending=332,blocked=366),api=dict(requests=sum(r['requests'] for r in http),errors=0,summary=http,memory=load('http_memory.json'),scope='Actual loopback HTTP, real FastAPI routes/Store; preseeded synthetic projection adapter bypasses historical file reconciliation. 36 or 50 requests per cell; warm cache; not sustained capacity.'),database=dict(before=before,after=after,seed=load('database_seed.json'),seed_storage_scope='One isolated database after cumulative 200, 10,200 and 60,200 rows, before covering-index addition; values are whole database file sizes, not per-experiment estimates.',final_database_bytes=(STATE/'http/projection.sqlite3').stat().st_size,change='Additive evaluations_page covering index for schema-v1 and rowid subquery to fetch only selected page JSON payloads. API order/filter/count/read-transaction semantics preserved.',samples_per_page=5),recovery=load('recovery.json'),foreground_status=load('foreground_status.json'),dashboard=load('browser.json'),verification=dict(backend_passed=374,backend_skip=1,backend_cases=375,complete_regression_runs=1,seconds=float(suite.get('time')),all_369_prior_backend_and_deployment_cases_preserved=True,protected_historical_files_unchanged=len(protected),targeted_passed=24,frontend_tests_passed=12,frontend_typecheck='PASS',frontend_build=load('frontend_build.json'),frontend_tests=load('frontend_tests.json'),sandbox_process_retries='Node test runner/esbuild initially failed spawn EPERM; host-access retry passed. No dependency changes.'),limitations=['9999 and 49998 completion matrices not executed; 999 plan stopped after 423 outputs. Checkpoint preserved privately.','49,998 mocked completions are not claimed; no actual large-scale inference.','Time bound checked during preparation; initialization/save can extend nominal bound slightly.','Scheduler timing includes real atomic fsync checkpoints and a deterministic synthetic durable ledger, not BudgetedClient/network/provider tokenization or actual encoding. Callback service and governor waits use a simulated clock.','Summary analysis uses the existing summarize kernel and 20 bootstrap repetitions; not a complete scientific analysis or new judge failure evidence.','Process-lifetime RSS peaks include imports/analysis; API RSS sampled every 20ms. No isolated OS-wide memory measurement.','HTTP load uses preseeded SQL, bypasses historical projection refresh. Separate synthetic rebuild verifies exact rows; not a historical reimport.','Small five-sample pagination measurements are noisy; first-page gains are not established. OFFSET/count remain linear; 25 readers show contention.','Large aggregate charts explicitly refuse >5000 rows; server-wide aggregate charts for 50000 rows are not implemented. Explorer pagination remains functional.','Synthetic DB/state and private headless profiles stay isolated under .local-tmp; test server is stopped after verification.','Vite retains main-chunk size advisory; Starlette/httpx TestClient retains one deprecation warning.','No remote deployment, institutional hardware or hosted provider performance verified.'])
    (DOCS/'SCALABILITY_RESULTS.json').write_text(json.dumps(result,indent=2)+'\n')
    if '--consolidate-only' in sys.argv:
        print('Consolidated measurements; existing valid figures reused.');return
    figures=DOCS/'figures';figures.mkdir(exist_ok=True)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':140,'savefig.dpi':160})
    def save(fig,name):
        fig.suptitle('TASK11 • SYNTHETIC LOCAL SOFTWARE • NO LLM INFERENCE',fontsize=10,color='#555555')
        fig.tight_layout(rect=(0,0,1,.94))
        for suffix in ['png','svg']:fig.savefig(figures/(name+'.'+suffix),bbox_inches='tight')
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(8.5,4.8));bottom=np.zeros(2)
    for key,label in [('initialization_seconds','Initialization'),('checkpoint_seconds','Checkpoint publication'),('execute_callback_seconds','Synthetic callback + ledger'),('scheduler_other_seconds','Other scheduler')]:
        values=np.array([r[key] for r in pipeline]);ax.bar(['99/99 outputs\nComplete','423/999 outputs\nBounded stop'],values,bottom=bottom,label=label);bottom+=values
    ax.set_ylabel('Actual software wall seconds');ax.set_title('Scheduler cost decomposition (separate from simulated time)');ax.legend(fontsize=8);save(fig,'01_scheduler_cost')
    fig,ax=plt.subplots(figsize=(8.5,4.8));values=[r for r in http if r['records']==50000]
    for key,label in [('median_ms','Median'),('p95_ms','p95'),('p99_ms','p99')]:ax.plot([r['concurrency'] for r in values],[r[key] for r in values],marker='o',label=label)
    ax.set(xlabel='Concurrent localhost readers',ylabel='Measured request latency (ms)',title='50,000 synthetic evaluations • bounded mixed HTTP queries');ax.legend();save(fig,'02_api_latency')
    fig,ax=plt.subplots(figsize=(8.5,4.8))
    for n in [200,10000,50000]:
        values=[r for r in http if r['records']==n];ax.plot([r['concurrency'] for r in values],[r['requests_per_second'] for r in values],marker='o',label=f'{n:,} rows')
    ax.set(xlabel='Concurrent localhost readers',ylabel='Requests / actual wall second',title='Local HTTP throughput • 36–50 requests per cell');ax.legend();save(fig,'03_api_throughput')
    fig,ax=plt.subplots(figsize=(8.5,4.8));x=np.arange(3)
    for shift,data,label in [(-.18,before,'Before'),(.18,after,'Covering index + page payload fetch')]:
        values=[r for r in data['pages'] if r['records']==50000];med=np.array([r['median_ms'] for r in values]);q=np.array([np.quantile(r['samples_ms'],[.25,.75]) for r in values]);ax.bar(x+shift,med,.36,label=label,yerr=np.vstack((med-q[:,0],q[:,1]-med)),capsize=3)
    ax.set_xticks(x,['First • offset 0','Middle • offset 25,000','Deep • offset 49,900']);ax.set(ylabel='Median Store page time (ms)',title='50,000-row pagination • five samples, error bars show IQR');ax.legend(fontsize=8);save(fig,'04_pagination')
    fig,axes=plt.subplots(1,2,figsize=(10,4.8));seed=load('database_seed.json')
    axes[0].plot([200,10200,60200],[r['bytes']/1048576 for r in seed],marker='o');axes[0].set(xlabel='Cumulative synthetic evaluation rows',ylabel='Whole SQLite file MiB',title='Fixture growth before new index')
    memory=load('http_memory.json');axes[1].bar(['99 output\npipeline','423 output\nbounded','HTTP\nserver'],[pipeline[0]['peak_rss_bytes']/1048576,pipeline[1]['peak_rss_bytes']/1048576,memory['sampled_peak_server_rss_bytes']/1048576]);axes[1].set(ylabel='Process RSS MiB',title='Pipeline lifetime peaks; HTTP sampled peak');save(fig,'05_storage_memory')
    fig,axes=plt.subplots(1,2,figsize=(10,4.8))
    axes[0].bar(['99 matrix','999 matrix'],[99,999],color='#dddddd',label='Planned hosted-like outputs');axes[0].bar(['99 matrix','999 matrix'],[99,423],color='#317aab',label='Completed simulated outputs');axes[0].set(ylabel='Simulated completion count',title='Actual bounded coverage');axes[0].legend(fontsize=8)
    axes[1].bar(['Succeeded','Pending','Blocked','Failed','Duplicates'],[634,332,366,0,0],color=['#317aab','#cccccc','#dca34a','#a43b3b','#a43b3b']);axes[1].set(ylabel='Jobs in 1,332-job plan',title='999-output plan stopped safely');save(fig,'06_completion_coverage')
    print(json.dumps(dict(status='PARTIAL',figures=len(list(figures.glob('*.png'))),backend_passed=374,backend_skipped=1,protected_files=len(protected),http_requests=result['api']['requests']),indent=2))

if __name__=='__main__':main()
