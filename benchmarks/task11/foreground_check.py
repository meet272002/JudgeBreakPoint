"""Read actual API status concurrently while a tracked MOCK request executes."""
import concurrent.futures,json,time,urllib.request
from .workloads import DOCS
from .http_load import request,PORT

def run():
    def foreground():
        r=urllib.request.Request(f'http://127.0.0.1:{PORT}/benchmark/foreground',method='POST',data=b'')
        with urllib.request.urlopen(r,timeout=20) as response:return json.load(response)
    statuses=[];start=time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        future=pool.submit(foreground)
        while not future.done() and time.perf_counter()-start<15:
            def status(_):
                with urllib.request.urlopen(f'http://127.0.0.1:{PORT}/api/v1/experiments/api_synthetic_200/status',timeout=5) as response:return json.load(response)
            statuses.extend(pool.map(status,range(5)));time.sleep(.05)
        result=future.result(timeout=5)
    active=[s for s in statuses if s['foreground_active']]
    assert active and result['completed']==20 and result['attempts']==20
    assert all(s['provenance']['synthetic'] for s in statuses)
    evidence=dict(status='PASS',completed_jobs=20,simulated_attempts=20,status_requests=len(statuses),active_status_observations=len(active),max_observed_attempts=max(s['attempts'] for s in active),wall_seconds=time.perf_counter()-start,foreground_request_tracked=True,concurrent_status_readers=5,hosted_calls=0)
    (DOCS/'foreground_status.json').write_text(json.dumps(evidence,indent=2)+'\n');print(json.dumps(evidence,indent=2))
if __name__=='__main__':run()
