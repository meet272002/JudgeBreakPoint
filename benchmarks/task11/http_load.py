"""Bounded loopback HTTP measurements against isolated synthetic SQL fixtures."""
import argparse,concurrent.futures,json,os,statistics,time,urllib.request
from .workloads import STATE,DOCS,create_fixture

PORT=8011
def seed():
    directory=STATE/'http';directory.mkdir(parents=True,exist_ok=True)
    records=[]
    for n in [200,10000,50000]:
        store,ident,timing=create_fixture(directory/'projection.sqlite3',n);records.append(timing)
    return records

def db_probe(label):
    from backend.sqlite_store import Store
    store=Store(STATE/'http/projection.sqlite3');result=[]
    for n in [200,10000,50000]:
        ident=f'api_synthetic_{n}'
        for offset in [0,n//2,n-100]:
            samples=[]
            for _ in range(5):
                t=time.perf_counter();r=store.evaluations(ident,offset,100);samples.append((time.perf_counter()-t)*1000);assert r['total']==n and len(r['items'])==100
            result.append(dict(records=n,offset=offset,median_ms=statistics.median(samples),samples_ms=samples))
    with store.connection() as con:
        query="SELECT payload FROM evaluations WHERE experiment_id=? AND absolute_disagreement BETWEEN ? AND ? ORDER BY case_id,candidate_model,judge_model,judge_fingerprint LIMIT ? OFFSET ?" if label=='before' else "SELECT payload FROM evaluations WHERE rowid IN (SELECT rowid FROM evaluations WHERE experiment_id=? AND absolute_disagreement BETWEEN ? AND ? ORDER BY case_id,candidate_model,judge_model,judge_fingerprint LIMIT ? OFFSET ?) ORDER BY case_id,candidate_model,judge_model,judge_fingerprint"
        plans=[dict(row) for row in con.execute('EXPLAIN QUERY PLAN '+query,('api_synthetic_50000',0,1,100,49900))]
    report=dict(label=label,pages=result,query_plan=plans)
    (DOCS/f'database_{label}.json').write_text(json.dumps(report,indent=2)+'\n');return report

def request(path):
    t=time.perf_counter()
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{PORT}/api/v1'+path,timeout=15) as response:data=json.load(response)
        return dict(path=path,ms=(time.perf_counter()-t)*1000,status=200,items=len(data.get('items',[])),total=data.get('total'))
    except Exception as exc:return dict(path=path,ms=(time.perf_counter()-t)*1000,status=0,error=type(exc).__name__)

def load():
    import numpy as np,psutil,threading
    server=psutil.Process(int((STATE/'http/server.pid').read_text()));peaks=[];stop=threading.Event()
    def monitor():
        while not stop.wait(.02):peaks.append(server.memory_info().rss)
    monitor_thread=threading.Thread(target=monitor);monitor_thread.start()
    raw=[];groups=[]
    for n in [200,10000,50000]:
        prefix=f'/experiments/api_synthetic_{n}'
        paths=['/experiments?limit=100',prefix+'/results?limit=100&offset=0',prefix+f'/results?limit=100&offset={n//2}',prefix+f'/results?limit=100&offset={n-100}',prefix+'/results?limit=100&candidate=SIM_CANDIDATE_0',prefix+'/results?limit=100&judge=SIM_JUDGE_1',prefix+'/results?limit=100&disagreement_min=0.2&disagreement_max=0.4',prefix+'/metrics',prefix+'/status']
        for concurrency in [1,5,10,25]:
            # At least two rounds per reader, same fixed query mixture.
            requests=[paths[i%len(paths)] for i in range(max(36,concurrency*2))]
            start=time.perf_counter()
            with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:values=list(pool.map(request,requests))
            wall=time.perf_counter()-start
            for row in values:row.update(records=n,concurrency=concurrency)
            raw.extend(values);a=[v['ms'] for v in values]
            groups.append(dict(records=n,concurrency=concurrency,requests=len(values),wall_seconds=wall,median_ms=float(np.median(a)),p95_ms=float(np.quantile(a,.95)),p99_ms=float(np.quantile(a,.99)),requests_per_second=len(values)/wall,error_rate=sum(r['status']!=200 for r in values)/len(values)))
    stop.set();monitor_thread.join()
    (DOCS/'http_memory.json').write_text(json.dumps(dict(sampled_peak_server_rss_bytes=max(peaks),samples=len(peaks),interval_seconds=.02,server_process_lifetime_peak_rss_bytes=server.memory_info().peak_wset if os.name=='nt' else None),indent=2)+'\n')
    (DOCS/'http_requests.json').write_text(json.dumps(raw,indent=2)+'\n')
    (DOCS/'http_summary.json').write_text(json.dumps(groups,indent=2)+'\n');print(json.dumps(groups,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['seed','before','after','load']);a=p.parse_args();DOCS.mkdir(parents=True,exist_ok=True)
    if a.command=='seed':
        result=seed();(DOCS/'database_seed.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
    elif a.command in ['before','after']:print(json.dumps(db_probe(a.command),indent=2))
    else:load()
