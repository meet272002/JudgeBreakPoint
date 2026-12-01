"""Bounded real localhost HTTP verification. Only MOCK experiments are created/run."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import http.client
import json
from pathlib import Path
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from .common import ROOT


def verify(port,token_file,output):
    if not 1024<=port<=65535:raise ValueError('invalid localhost port')
    output=output.resolve()
    if not output.is_relative_to(ROOT/'docs/task07') or output.exists():raise ValueError('new TASK07 evidence path required')
    token=token_file.read_text(encoding='utf-8').strip()
    base=f'http://127.0.0.1:{port}';opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    checks=[];requests=[];responses=[];stamp=uuid.uuid4().hex[:10]
    def check(name,condition):
        checks.append(dict(check=name,passed=bool(condition)))
        if not condition:raise AssertionError(name)
    def request(path,method='GET',body=None,authorized=False,expected=200):
        headers={'Content-Type':'application/json'}
        if authorized:headers['Authorization']='Bearer '+token
        data=json.dumps(body).encode() if body is not None else None
        req=urllib.request.Request(base+path,data=data,method=method,headers=headers)
        start=time.perf_counter()
        try:
            with opener.open(req,timeout=60) as r:code=r.status;content=r.read();rh=dict(r.headers)
        except urllib.error.HTTPError as r:code=r.code;content=r.read();rh=dict(r.headers)
        elapsed=1000*(time.perf_counter()-start)
        requests.append(dict(method=method,path=path,status=code,expected_status=expected,latency_ms=elapsed,response_bytes=len(content)))
        responses.append(content)
        check(f'{method} {path} -> {expected}',code in ((expected,) if isinstance(expected,int) else expected))
        return json.loads(content) if 'json' in {k.lower():v for k,v in rh.items()}.get('content-type','') else content
    prefix='/api/v1'
    spec=dict(case_ids=['AUTHORED_V1_F03_B'],candidate_aliases=['gpt_oss_20b'],judge_profiles=['gpt_oss_baseline_bounded'],execution_kind='MOCK')
    def create(label,**changes):
        return request(prefix+'/experiments','POST',dict(spec=dict(spec,**changes),experiment_id='api_http_'+stamp+'_'+label,
            idempotency_key='http_'+stamp+'_'+label),True,201)
    def execute(d,action='run',expected=200,**extra):
        return request(prefix+'/experiments/'+d['experiment_id']+'/'+action,'POST',dict(config_fingerprint=d['config_fingerprint'],**extra),True,expected)
    report={}
    try:
        health=request(prefix+'/health')
        check('startup does not import transformer library',not health['transformer_library_imported'])
        check('server live disabled',health['live_execution_enabled'] is False)
        request('/docs');schema=request('/openapi.json')
        (output.parent/'openapi.json').write_text(json.dumps(schema,indent=2)+'\n',encoding='utf-8')
        request(prefix+'/system');models=request(prefix+'/models')
        check('configured models not account-verified',models['account_verified'] is False)
        request(prefix+'/datasets');request(prefix+'/datasets/authored_v1')
        data=request(prefix+'/datasets/authored_v1/cases?limit=1')
        check('actual narrative retrieval',data['total']==50 and bool(data['items'][0]['narrative']))
        listed=request(prefix+'/experiments')
        check('canonical snapshot not pooled',listed['canonical_experiment']=='task05' and listed['overlapping_snapshots'])
        expected_counts={'task04a':10,'task04b':198,'task05':200}
        for identifier,count in expected_counts.items():
            d=request(prefix+'/experiments/'+identifier)
            check(identifier+' historical counts',d['counts']['evaluation_records']==count and d['read_only'])
        a=request(prefix+'/experiments/task05/results?limit=100')
        b=request(prefix+'/experiments/task05/results?limit=100&offset=100')
        rows=a['items']+b['items'];source=[json.loads(x) for x in (ROOT/'experiment_runs/task05_recovery_v1/all_judges.merged.jsonl').read_text().splitlines()]
        index={r['judge_request_fingerprint']:r for r in source}
        check('200 exact actual scientific records',len(rows)==len(index)==200 and len({r['judge_request_fingerprint'] for r in rows})==200)
        check('all returned C/J/S/D/d match source',all(all(r[k]==index[r['judge_request_fingerprint']][k] for k in
            ['judge_score','raw_cosine_similarity','normalized_similarity','absolute_disagreement','signed_disagreement']) for r in rows))
        request(prefix+'/experiments/task05/results?candidate=gpt_oss_20b&judge=gpt_oss_baseline_bounded&limit=5')
        query=urllib.parse.urlencode(dict(domain=rows[0]['domain'],reasoning=rows[0]['reasoning_type'],disagreement_min=0,disagreement_max=.5,limit=5))
        request(prefix+'/experiments/task05/results?'+query)
        metrics=request(prefix+'/experiments/task05/metrics')
        check('saved research/cross-judge metrics',not metrics['computed_on_request'] and metrics['metrics']['cross_judge']['n_matched_responses']==100)
        artifacts=request(prefix+'/experiments/task05/artifacts?limit=1');request(artifacts['items'][0]['url'])
        request(prefix+'/benchmarks');benchmark=request(prefix+'/benchmarks/task06')
        check('GPU benchmark matches accepted source',benchmark['measurements']==json.loads((ROOT/'docs/task06/BENCHMARK_RESULTS.json').read_text()))
        figures=request(prefix+'/benchmarks/task06/artifacts?limit=1');request(figures['items'][0]['url'])
        plan=request(prefix+'/experiments/plan','POST',spec)
        check('planning has no execution',plan['auto_execution'] is False and plan['expected_completions']==2)
        request(prefix+'/experiments','POST',dict(spec=spec,idempotency_key='unauthorized'),False,401)
        d=create('success');done=execute(d)
        check('mock foreground completed',done['lifecycle']=='COMPLETED' and done['attempts']==2)
        check('completed execution is idempotent',execute(d)['already_completed'])
        request(prefix+'/experiments/'+d['experiment_id']+'/logs')
        retry=create('retry',mock_scenario='RETRY_ONCE')
        check('durable mock retry accounting',execute(retry)['attempts']==3)
        unknown=create('unknown',mock_scenario='UNKNOWN_ONCE')
        check('unknown outcome blocks dependencies',execute(unknown)['lifecycle']=='UNKNOWN_OUTCOME')
        execute(unknown,'resume',409)
        check('unknown not retried',request(prefix+'/experiments/'+unknown['experiment_id']+'/status')['attempts']==1)
        exhausted=create('exhausted',mock_scenario='EXHAUSTED')
        check('exhausted mock budget',execute(exhausted)['lifecycle']=='EXHAUSTED')
        deadline=create('deadline',mock_step_seconds=.25)
        execute(deadline,expected=408,max_runtime_seconds=.1)
        before=request(prefix+'/experiments/'+deadline['experiment_id']+'/status')
        check('deadline preserves known dispatched result',before['lifecycle']=='INTERRUPTED' and before['attempts']==1 and before['unknown_outcomes']==0)
        check('resume avoids duplicate success',execute(deadline,'resume')['attempts']==2)
        concurrent=create('concurrent',mock_step_seconds=.25);other=create('conflict')
        with ThreadPoolExecutor(max_workers=1) as pool:
            running=pool.submit(execute,concurrent)
            for _ in range(100):
                state=request(prefix+'/experiments/'+concurrent['experiment_id']+'/status')
                if state['foreground_active']:break
                time.sleep(.01)
            check('status accessible during foreground execution',state['foreground_active'])
            execute(other,expected=409)
            for _ in range(10):request(prefix+'/experiments/'+concurrent['experiment_id']+'/status')
            check('tracked foreground worker finishes',running.result()['lifecycle']=='COMPLETED')
        disconnected=create('disconnect',mock_step_seconds=.25)
        conn=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
        path=prefix+'/experiments/'+disconnected['experiment_id']+'/run'
        conn.request('POST',path,body=json.dumps(dict(config_fingerprint=disconnected['config_fingerprint'])),
            headers={'Content-Type':'application/json','Authorization':'Bearer '+token})
        time.sleep(.1);conn.close()
        for _ in range(200):
            state=request(prefix+'/experiments/'+disconnected['experiment_id']+'/status')
            if state['lifecycle'] not in {'PLANNED','RUNNING'}:break
            time.sleep(.02)
        check('client disconnect tracked until bounded in-flight completion',state['lifecycle']=='INTERRUPTED' and state['attempts']==1 and state['unknown_outcomes']==0)
        check('disconnected run explicitly resumes',execute(disconnected,'resume')['attempts']==2)
        live=create('live_blocked',execution_kind='LIVE');execute(live,expected=403)
        request(prefix+'/experiments/task05/run','POST',dict(config_fingerprint='0'*64),True,409)
        request(prefix+'/experiments/plan','POST',dict(spec,experiment_mode='SCIENTIFIC_VALIDATION'),False,409)
        request(prefix+'/experiments/plan','POST',dict(spec,private_key='DO_NOT_ECHO'),False,422)
        request(prefix+'/experiments/task05/results?limit=101',expected=422)
        request(prefix+'/experiments/task05/results?disagreement_min=.9&disagreement_max=.1',expected=422)
        request(prefix+'/datasets/%2e%2e%2f.env',expected=(404,422))
        request(prefix+'/experiments/task05/artifacts/%2e%2e%2f.env',expected=(404,422))
        check('operator token never appears in bodies',all(token.encode() not in x for x in responses))
        from dotenv import dotenv_values
        private_values=[v.encode() for k,v in dotenv_values(ROOT/'.env').items() if v and len(v)>20 and ('KEY' in k or 'TOKEN' in k)]
        check('credential exclusion in HTTP responses',all(all(v not in body for v in private_values) for body in responses))
        paths=[prefix+'/health',prefix+'/datasets',prefix+'/experiments/task05/results?limit=10',prefix+'/experiments/task05/metrics',prefix+'/benchmarks/task06']
        start=len(requests)
        for _ in range(5):
            for path in paths:request(path)
        timed=requests[start:];latencies=sorted(r['latency_ms'] for r in timed)
        report.update(status='PASS',actual_local_HTTP=True,in_process_TestClient=False,base_url=base,
            endpoint_count=sum(len(v) for v in schema['paths'].values()),actual_records=dict(task04a=10,task04b=198,task05=200,canonical='task05',overlap_not_summed=True),
            performance=dict(kind='BOUNDED_WARM_READ_ONLY_HTTP',request_count=len(timed),successful_requests=sum(r['status']==200 for r in timed),
                failed_requests=sum(r['status']!=200 for r in timed),median_latency_ms=statistics.median(latencies),
                p95_latency_ms=latencies[max(0,__import__('math').ceil(.95*len(latencies))-1)],
                total_response_bytes=sum(r['response_bytes'] for r in timed),minimum_response_bytes=min(r['response_bytes'] for r in timed),
                maximum_response_bytes=max(r['response_bytes'] for r in timed)),
            additional_LLM_completions=0,live_enabled=False,foreground_disconnect_verified=True,
            concurrent_execution_rejected=True,unknown_outcome_retry_rejected=True,
            limitation='Mocked inference over real localhost HTTP; live dispatch deliberately not exercised. No inference throughput claim.')
    finally:
        report.update(checks=checks,HTTP_requests=requests,checks_passed=sum(c['passed'] for c in checks),checks_failed=sum(not c['passed'] for c in checks))
        output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in {'checks','HTTP_requests'}},indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8000)
    parser.add_argument('--token-file',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=ROOT/'docs/task07/HTTP_VERIFICATION.json')
    args=parser.parse_args();verify(args.port,args.token_file,args.output)


if __name__=='__main__':main()
