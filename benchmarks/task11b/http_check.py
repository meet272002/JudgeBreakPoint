"""Bounded actual localhost compatibility, MOCK foreground only."""
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,secrets,sqlite3,time
from pathlib import Path
import httpx
from Scripts.common import ROOT

STATE=ROOT/'.local-tmp/task11b/http';DOCS=ROOT/'docs/task11b';PORT=8013

def prepare():
    STATE.mkdir(parents=True,exist_ok=False)
    source=ROOT/'.local-tmp/backend/projection.sqlite3';target=STATE/'projection.sqlite3'
    old=sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True);new=sqlite3.connect(target)
    try:old.backup(new)
    finally:old.close();new.close()
    (STATE/'operator.token').write_text(secrets.token_hex(32));print('Prepared isolated SQL copy and private test token; no historical import or experiment executed.')

def verify():
    token=(STATE/'operator.token').read_text();checks=[];requests=[]
    client=httpx.Client(base_url=f'http://127.0.0.1:{PORT}/api/v1',trust_env=False,timeout=30)
    def call(path,body=None,auth=False):
        t=time.perf_counter();response=client.get(path) if body is None else client.post(path,json=body,headers={'Authorization':'Bearer '+token} if auth else {})
        requests.append(dict(path=path,status=response.status_code,ms=(time.perf_counter()-t)*1000));assert response.status_code in {200,201},response.status_code;return response.json()
    def check(name,ok):checks.append(dict(name=name,passed=bool(ok)));assert ok,name
    health=call('/health');check('LIVE disabled; no transformer startup',not health['live_execution_enabled'] and not health['automatic_model_initialization'])
    provider=call('/providers/sheshnag');check('Sheshnag information remains local and deferred',provider['network_called'] is False)
    rows=call('/experiments/task05/results?limit=100');check('Canonical 200 actual records preserved',rows['total']==200 and all(r['synthetic'] is False for r in rows['items']))
    spec=dict(case_ids=['AUTHORED_V1_F03_B'],candidate_aliases=['gpt_oss_20b'],judge_profiles=['gpt_oss_baseline_bounded'],execution_kind='MOCK',experiment_mode='EXPLORATORY_UNREVIEWED',max_attempts=2,mock_step_seconds=.12)
    value=call('/experiments',dict(experiment_id='api_checkpoint_task11b',spec=spec,idempotency_key='task11b-isolated-compatibility'),True);identifier=value['experiment_id'];payload=dict(config_fingerprint=value['config_fingerprint'],max_runtime_seconds=30)
    statuses=[]
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(call,f'/experiments/{identifier}/run',payload,True)
        while not future.done():statuses.append(call(f'/experiments/{identifier}/status'));time.sleep(.03)
        future.result()
    final=call(f'/experiments/{identifier}/status');check('New persistence completes three jobs/two attempts',final['jobs']['completed']==3 and final['attempts']==2)
    check('Foreground status remains queryable during execution',any(r['foreground_active'] for r in statuses))
    logs=call(f'/experiments/{identifier}/logs');check('Existing sanitized execution logs retained',bool(logs['items']) and token not in json.dumps(logs))
    result=call(f'/experiments/{identifier}/results');check('Result retrieval preserves synthetic provenance',result['total']==1 and result['items'][0]['synthetic'])
    call(f'/experiments/{identifier}/metrics')
    call(f'/experiments/{identifier}/resume',payload,True);resumed=call(f'/experiments/{identifier}/status');check('Completed resume repeats no successes/attempts',resumed['attempts']==2 and resumed['jobs']['completed']==3)
    directory=STATE/identifier
    check('Checkpoint v2 and attempt event journal used',json.loads((directory/'checkpoint.json').read_text())['schema']=='jbp-job-checkpoint-v2' and json.loads((directory/'mock_provider_attempts.jsonl').read_text())['schema']=='jbp-attempt-ledger-v2')
    data=dict(status='PASS',checks=checks,requests=requests,foreground_status_observations=len(statuses),final_status=final,hosted_calls=0,institution_calls=0,scope='Actual localhost HTTP against isolated SQL copy; one explicit MOCK execution and completed resume')
    (DOCS/'HTTP_VERIFICATION.json').write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(dict(status='PASS',checks=len(checks),requests=len(requests)),indent=2));client.close()

if __name__=='__main__':
    import sys
    prepare() if '--prepare' in sys.argv else verify()
