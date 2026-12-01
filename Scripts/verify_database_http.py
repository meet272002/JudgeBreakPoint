"""Focused real localhost HTTP compatibility checks for TASK08. MOCK only."""
import argparse
import json
import statistics
import time
import urllib.request
import urllib.parse
import uuid
from .common import ROOT


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8000)
    args=parser.parse_args()
    if not 1024<=args.port<=65535:raise ValueError('invalid local port')
    token=(ROOT/'.local-tmp/backend/operator.token').read_text().strip()
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    requests=[];checks=[];prefix='/api/v1'
    def check(name,passed):
        checks.append(dict(check=name,passed=bool(passed)))
        assert passed,name
    def request(path,body=None,expected=200):
        headers={'Content-Type':'application/json'}
        if body is not None:headers['Authorization']='Bearer '+token
        req=urllib.request.Request(f'http://127.0.0.1:{args.port}'+path,data=None if body is None else json.dumps(body).encode(),headers=headers)
        start=time.perf_counter()
        with opener.open(req,timeout=60) as response:
            data=json.load(response);code=response.status
        requests.append(dict(path=path,method=req.get_method(),status=code,latency_ms=(time.perf_counter()-start)*1000))
        check(path+' HTTP status',code==expected)
        return data
    health=request(prefix+'/health');check('live disabled',not health['live_execution_enabled'])
    schema=request('/openapi.json')
    previous=json.loads((ROOT/'docs/task07/openapi.json').read_text())
    operations=lambda s:{(p,m) for p,v in s['paths'].items() for m in v if m in {'get','post','put','delete','patch'}}
    check('all 22 REST operations preserved',operations(schema)==operations(previous) and len(operations(schema))==22)
    check('OpenAPI contracts unchanged',schema==previous)
    request(prefix+'/datasets');request(prefix+'/datasets/authored_v1')
    cases=request(prefix+'/datasets/authored_v1/cases?limit=2&offset=1');check('dataset page',len(cases['items'])==2 and cases['total']==50)
    case=cases['items'][0]
    request(prefix+'/datasets/authored_v1/cases?'+urllib.parse.urlencode(dict(domain=case['domain'],reasoning=case['reasoning_type'],limit=2)))
    listed=request(prefix+'/experiments');check('snapshots separate',listed['overlapping_snapshots'] and listed['canonical_experiment']=='task05')
    for identifier,n in [('task04a',10),('task04b',198),('task05',200)]:
        metadata=request(prefix+'/experiments/'+identifier);check(identifier+' count',metadata['counts']['evaluation_records']==n)
    pages=[request(prefix+f'/experiments/task05/results?limit=100&offset={o}') for o in (0,100)]
    actual=pages[0]['items']+pages[1]['items']
    source=[json.loads(line) for line in (ROOT/'experiment_runs/task05_recovery_v1/all_judges.merged.jsonl').read_text().splitlines()]
    source.sort(key=lambda r:(r['case_id'],r['candidate_model'],r['judge_model'],r['judge_request_fingerprint']))
    check('all 200 returned rows exactly match source and stable order',len(actual)==200 and all(all(r[k]==source[i][k] for k in r) for i,r in enumerate(actual)))
    for query in [dict(candidate='gpt_oss_20b',judge='gpt_oss_baseline_bounded'),dict(domain=actual[0]['domain'],reasoning=actual[0]['reasoning_type'],disagreement_min=.1,disagreement_max=.9),dict(candidate="' OR 1=1 --")]:
        data=request(prefix+'/experiments/task05/results?'+urllib.parse.urlencode(dict(query,limit=5)))
        if 'OR' in query.get('candidate',''):check('injection treated as literal',data['total']==0)
    metrics=request(prefix+'/experiments/task05/metrics');check('saved metrics',not metrics['computed_on_request'])
    request(prefix+'/experiments/task05/status');request(prefix+'/benchmarks/task06')
    identifier='api_task08_http_'+uuid.uuid4().hex[:10]
    spec=dict(case_ids=['AUTHORED_V1_F03_B'],candidate_aliases=['gpt_oss_20b'],judge_profiles=['gpt_oss_baseline_bounded'],execution_kind='MOCK')
    created=request(prefix+'/experiments',dict(experiment_id=identifier,idempotency_key=identifier,spec=spec),201)
    path=prefix+'/experiments/'+identifier
    done=request(path+'/run',dict(config_fingerprint=created['config_fingerprint']))
    check('mock foreground completed',done['lifecycle']=='COMPLETED' and done['attempts']==2 and done['jobs']['completed']==3)
    status=request(path+'/status');check('persisted job/attempt status',status['attempts']==2 and status['jobs']['completed']==3)
    result=request(path+'/results');check('mock provenance remains separate',result['total']==1 and result['items'][0]['synthetic'])
    resumed=request(path+'/resume',dict(config_fingerprint=created['config_fingerprint']))
    check('completed resume does not repeat attempts',resumed['already_completed'] and resumed['attempts']==2)
    latency=[]
    for _ in range(9):
        request(prefix+'/experiments/task05/results?limit=25&offset=25');latency.append(requests[-1]['latency_ms'])
    output=dict(status='PASS',checks=checks,checks_passed=len(checks),requests=requests,request_count=len(requests),
        warm_result_latency_ms=dict(median=statistics.median(latency),p95=max(latency),samples=latency),
        LLM_completion_calls=0,live_enabled=False,mock_experiment_id=identifier,OpenAPI_unchanged=True)
    (ROOT/'docs/task08/HTTP_VERIFICATION.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in output.items() if k not in {'checks','requests'}},indent=2))


if __name__=='__main__':main()
