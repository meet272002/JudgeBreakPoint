"""Loopback portable deployment smoke. MOCK is opt-in; never hosted inference."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.request
from Scripts.common import ROOT


def verify(port,output,execute_mock=False,resume_existing=False):
    if not 1024<=port<=65535:raise ValueError('invalid local port')
    output=output.resolve()
    if not output.is_relative_to(ROOT/'docs/task10') or output.exists():raise ValueError('new TASK10 evidence path required')
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));checks=[];requests=[]
    token=None
    if execute_mock or resume_existing:token=(ROOT/'.local-tmp/backend/operator.token').read_text().strip()
    def check(name,value):checks.append(dict(name=name,passed=bool(value)));assert value,name
    def call(path,body=None,auth=False,statuses=(200,)):
        headers={'Content-Type':'application/json'}
        if auth:headers['Authorization']='Bearer '+token
        req=urllib.request.Request(f'http://127.0.0.1:{port}'+path,data=None if body is None else json.dumps(body).encode(),headers=headers)
        start=time.perf_counter()
        try:
            with opener.open(req,timeout=60) as response:code=response.status;content=response.read();ctype=response.headers.get('Content-Type','')
        except urllib.error.HTTPError as response:code=response.code;content=response.read();ctype=response.headers.get('Content-Type','')
        requests.append(dict(path=path,status=code,bytes=len(content),ms=(time.perf_counter()-start)*1000));check('HTTP '+path,code in statuses)
        return json.loads(content) if 'json' in ctype else content
    health=call('/api/v1/health');check('Live disabled and no model initialization',not health['live_execution_enabled'] and not health['transformer_library_imported'])
    identifier='api_portable_task10'
    if not resume_existing:
        index=call('/');check('Production dashboard served',b'JudgeBreakPoint' in index)
        build=json.loads((ROOT/'docs/task09/FRONTEND_VERIFICATION.json').read_text())
        for record in build['build_files']:
            path=record['path'];content=call('/'+path);check('Verified static build '+path,hashlib.sha256(content).hexdigest()==record['sha256'])
        call('/.env',statuses=(404,));call('/.local-tmp/backend/operator.token',statuses=(404,))
        call('/api/v1/experiments',{},statuses=(401,))
        metadata=call('/api/v1/experiments?limit=100');check('Separate canonical snapshot',metadata['canonical_experiment']=='task05' and metadata['overlapping_snapshots'])
        a=call('/api/v1/experiments/task05/results?limit=100');b=call('/api/v1/experiments/task05/results?limit=100&offset=100')
        source={r['judge_request_fingerprint']:r for r in (json.loads(line) for line in (ROOT/'experiment_runs/task05_recovery_v1/all_judges.merged.jsonl').read_text().splitlines())}
        rows=a['items']+b['items'];check('Canonical 200 API rows exact',len(rows)==200 and all(all(source[r['judge_request_fingerprint']][k]==v for k,v in r.items()) for r in rows))
        db=call('/api/v1/database');check('SQLite integrity/WAL',db['integrity_check']=='ok' and db['journal_mode']=='wal' and db['foreign_key_errors']==[])
    mock=None
    if execute_mock or resume_existing:
        if execute_mock:
            spec=dict(case_ids=['AUTHORED_V1_F03_B'],candidate_aliases=['gpt_oss_20b'],judge_profiles=['gpt_oss_baseline_bounded'],execution_kind='MOCK')
            plan=call('/api/v1/experiments/plan',spec);check('Offline plan nominal two completions',plan['expected_completions']==2 and not plan['auto_execution'])
            created=call('/api/v1/experiments',dict(experiment_id=identifier,idempotency_key=identifier,spec=spec),True,(200,201))
            call(f'/api/v1/experiments/{identifier}/run',dict(config_fingerprint=created['config_fingerprint']),True)
        else:created=call(f'/api/v1/experiments/{identifier}')
        done=call(f'/api/v1/experiments/{identifier}/status');check('Durable successful MOCK jobs',done['lifecycle']=='COMPLETED' and done['attempts']==2 and done['jobs']['completed']==3)
        resumed=call(f'/api/v1/experiments/{identifier}/resume',dict(config_fingerprint=created['config_fingerprint']),True)
        check('Resume reuses successes and budgets',resumed['already_completed'] and resumed['attempts']==2)
        logs=call(f'/api/v1/experiments/{identifier}/logs?limit=20');check('Sanitized foreground logs',any(r['event']=='EXECUTION_FINISHED' for r in logs['items']) and all('request_payload' not in r and 'operator_token' not in r for r in logs['items']))
        mock=dict(experiment_id=identifier,lifecycle=done['lifecycle'],attempts=done['attempts'],completed_jobs=done['jobs']['completed'],already_completed_resume=True)
    result=dict(status='PASS',scope='Actual local Windows portable HTTP process; not WSL web runtime or Sheshnag',port=port,
        checks=checks,passed=len(checks),HTTP_requests=requests,mock=mock,resume_after_restart=resume_existing,hosted_calls=0)
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['checks','HTTP_requests']},indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8000);p.add_argument('--output',type=Path,required=True);g=p.add_mutually_exclusive_group();g.add_argument('--execute-mock',action='store_true');g.add_argument('--resume-existing',action='store_true');a=p.parse_args();verify(a.port,a.output,a.execute_mock,a.resume_existing)


if __name__=='__main__':main()
