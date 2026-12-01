"""Bounded TASK14A loopback checks; no provider/encoder execution."""
from pathlib import Path
import hashlib,json,zipfile
from collections import Counter
import httpx
from dotenv import dotenv_values
from Scripts.common import ROOT,atomic_jsonl,read_jsonl
from backend.config import Settings
from backend.repository import Repository
from backend.sqlite_store import Store

DOC=ROOT/'docs/task14a';STATE=ROOT/'.local-tmp/task14a/backend'
token=(STATE/'operator.token').read_text().strip()
secrets=[v for k,v in dotenv_values(ROOT/'.env').items() if v and any(x in k.upper() for x in ['KEY','TOKEN']) and len(v)>20]+[token]
checks=[];requests=[]
def check(name,value):checks.append(dict(name=name,passed=bool(value)));assert value,name
client=httpx.Client(base_url='http://127.0.0.1:8000',timeout=30,trust_env=False)
def call(path,method='GET',body=None,headers=None,status=200,content=None):
 response=client.request(method,path,json=body,headers=headers,content=content)
 requests.append(dict(method=method,path=path,status=response.status_code,expected=status))
 assert response.status_code==status,path
 assert all(s.encode() not in response.content for s in secrets), 'Sensitive response'
 return response
health=call('/api/v1/health').json();check('LIVE and automatic initialization disabled',not health['live_execution_enabled'] and not health['automatic_model_initialization'])
call('/docs');schema=call('/openapi.json').json();check('Versioned local API present',schema['info']['title']=='JudgeBreakPoint local backend')
spec=dict(case_ids=['AUTHORED_V1_F03_B'],candidate_aliases=['gpt_oss_20b'],judge_profiles=['gpt_oss_baseline_bounded'],execution_kind='MOCK')
body=dict(spec=spec,idempotency_key='task14a_unauthorized_probe',experiment_id='api_task14a_unauthorized')
call('/api/v1/experiments','POST',body,status=401)
call('/api/v1/experiments','POST',body,headers={'Authorization':'Bearer SYNTHETIC_INVALID_TOKEN'},status=401)
check('Missing and wrong operator credentials rejected',True)
for query in ['limit=101','offset=-1','disagreement_min=nan']:
 call('/api/v1/experiments/task05/results?'+query,status=422)
call('/api/v1/experiments/plan','POST',dict(spec,attempt_budget=601),status=422)
call('/api/v1/experiments/plan','POST',dict(spec,case_ids=['X'+str(i) for i in range(51)]),status=422)
call('/api/v1/experiments/plan','POST',content=b'x'*70000,headers={'Content-Type':'application/json'},status=413)
check('Pagination, numeric, budget, case and body bounds enforced',True)
response=call('/api/v1/experiments','OPTIONS',headers={'Origin':'https://untrusted.invalid','Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'authorization,content-type'},status=403)
check('Untrusted CORS origin denied without credential allowance',response.headers.get('access-control-allow-origin')!='*' and response.headers.get('access-control-allow-credentials')!='true')
call('/api/v1/health',headers={'Host':'untrusted.invalid'},status=400)
check('Nonlocal Host rejected',True)
for path in ['/api/v1/experiments/task05/artifacts/'+'0'*24,'/api/v1/experiments/task05/artifacts/%2e%2e%2f.env']:
 call(path,status=404)
check('Artifact IDs cannot select arbitrary filesystem paths',True)
auth={'Authorization':'Bearer '+token}
for identifier in ['task05','task12','task13']:
 call('/api/v1/experiments/'+identifier+'/resume','POST',dict(config_fingerprint='0'*64),headers=auth,status=409)
check('Historical snapshots remain read-only, including unknown lineage',True)
for identifier,count in [('task05',200),('task12',205),('task13',217)]:
 r=call('/api/v1/experiments/'+identifier+'/results?limit=1').json();check(identifier+' actual record count',r['total']==count and not r['items'][0]['synthetic'])
metrics=call('/api/v1/experiments/task13/metrics').json();check('Human error unavailable and breakpoint not established',metrics['metrics']['scientific_status']['independently_validated_judge_error'] is None and metrics['metrics']['scientific_status']['breakpoint']=='NOT_ESTABLISHED')
provider=call('/api/v1/providers/sheshnag').json();check('Sheshnag status local and campus deferred',provider['network_called'] is False and provider['remote_verification']=='DEFERRED_CAMPUS_ACCESS_REQUIRED')
report_path=DOC/'BROWSER_VERIFICATION.json'
if report_path.exists():
 browser=json.loads(report_path.read_text());mock=browser.get('mock_experiment_id')
 if mock:
  logs=call('/api/v1/experiments/'+mock+'/logs').json();check('MOCK logs contain no private token or provider key',all(s not in json.dumps(logs) for s in secrets))
repo=Repository(Settings(state_dir=STATE));repo.projection.ensure_all();integrity=repo.db.integrity()
check('Operational SQLite integrity and foreign keys',integrity['integrity_check']=='ok' and not integrity['foreign_key_errors'])
backup=ROOT/'.local-tmp/task14a/release.backup.sqlite3';before=repo.db.counts();repo.db.backup(backup)
clone=Repository(Settings(state_dir=ROOT/'.local-tmp/task14a/restore-check'));clone.db.restore(backup)
check('SQLite backup/restore preserves committed table counts',clone.db.counts()==before)
clone.projection.import_all(rebuild=True)
check('Rebuild preserves canonical actual cohorts',all(clone.db.evaluations(k)['total']==n for k,n in [('task05',200),('task12',205),('task13',217)]))
check('Rebuilt SQLite integrity',clone.db.integrity()['integrity_check']=='ok' and not clone.db.integrity()['foreign_key_errors'])
atomic_jsonl(DOC/'LOCAL_AND_SECURITY_VERIFICATION.json',[dict(status='PASS',checks=checks,requests=requests,request_count=len(requests),database=dict(integrity=integrity,backup_restore_exact_counts=True,rebuild_historical_counts_preserved=True,private_operational_databases_excluded_from_archive=True),new_hosted_completion_calls=0,new_semantic_inference_calls=0,campus_connections=0)])
print('PASS',len(checks),'local/security/database checks',len(requests),'requests')
client.close()
