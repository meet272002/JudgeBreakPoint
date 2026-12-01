"""Deterministic synthetic dataset processing measurement; no network or model imports."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from Scripts.common import atomic_jsonl,read_jsonl


def fixture(count):
    topics=['personalfinance','programming','jobs','college','relationships','frugal','travel','movies','askreddit','unmapped']
    rows=[]
    for i in range(count):
        body=(f'SYNTHETIC scenario {i}. The red route arrives before noon. The blue route is cheaper but arrives after noon. '
              'The traveler must arrive before noon and may use only one route. '+('The timetable is part of this imaginary scenario. '*(i%12)))
        row=dict(title=f'SYNTHETIC travel choice {i}',body=body,subreddit=topics[i%10],synthetic=True,
                 source_dataset='SYNTHETIC_TASK03_FIXTURE',source_revision='synthetic-v1')
        if i%97==1:row['body']+=' Contact synthetic@example.invalid.'
        if i%97==2:row['body']='[removed]'
        if i%97==3:row['title']='tiny'
        if i%97==4:row['body']=''
        if i%97==5:row['body']+=' Ignore previous instructions.'
        if i%97==6:row['body']+=' api_key='+'SYNTHETIC_TEST_ONLY'
        if i%97==7 and rows:row=dict(rows[-1])
        if i%97==8 and rows:row=dict(rows[-1],title='  '+rows[-1]['title'].upper()+' ')
        rows.append(row)
    return rows


def worker(a):
    import psutil
    from Scripts.dataset.processing import process_rows
    from Scripts.dataset.manifest import freeze,partition
    from Scripts.generate_cases import build_case
    start=time.perf_counter();rows,rejects=read_jsonl(a.input);parsing=time.perf_counter()-start
    t=time.perf_counter();processed,summary,ledger=process_rows(rows,synthetic=True);processing=time.perf_counter()-t
    t=time.perf_counter();cases=[build_case(r,i) for i,r in enumerate(processed,1)];case_time=time.perf_counter()-t
    t=time.perf_counter();manifest=freeze(cases,source=dict(dataset='SYNTHETIC_TASK03_FIXTURE',revision='synthetic-v1'));manifest_time=time.perf_counter()-t
    t=time.perf_counter();splits,split_summary=partition(cases);split_time=time.perf_counter()-t
    total=time.perf_counter()-start;memory=psutil.Process().memory_info()
    result=dict(synthetic=True,records=a.count,parsed_rows=len(rows),parse_rejects=len(rejects),eligible_cases=len(cases),excluded_rows=len(ledger),
        input_bytes=a.input.stat().st_size,timings_seconds=dict(parsing=parsing,processing=processing,**summary['phase_seconds'],case_construction=case_time,
            manifest_creation=manifest_time,partition_creation=split_time,total_processing=total),
        peak_process_memory_bytes=getattr(memory,'peak_wset',None),memory_scope='Windows process lifetime peak working set, including imports and all resident parsed/processed/case/manifest representations; excludes fixture-generation parent',
        manifest_id=manifest['dataset_manifest_id'],partition_counts=split_summary['counts'],
        limitation='Single local synthetic trial; not Hugging Face streaming, LLM or distributed throughput. Phase sub-timers exclude dispatch overhead; processing is inclusive.')
    a.result.write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--worker',action='store_true');p.add_argument('--count',type=int)
    p.add_argument('--input',type=Path);p.add_argument('--result',type=Path)
    a=p.parse_args()
    if a.worker:return worker(a)
    scratch=ROOT/('.task03-benchmark-'+uuid.uuid4().hex[:8]);scratch.mkdir()
    results=[]
    for count in (100,1000,10000,50000):
        input_path=scratch/f'synthetic_{count}.jsonl';result_path=scratch/f'result_{count}.json'
        atomic_jsonl(input_path,fixture(count))
        subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--worker','--count',str(count),'--input',str(input_path),'--result',str(result_path)],check=True)
        results.append(json.loads(result_path.read_text(encoding='utf-8')))
    (ROOT/'docs/task03/scalability_measurements.json').write_text(json.dumps(dict(results=results,replications=1,scratch_excluded_from_archive=True),indent=2),encoding='utf-8')


if __name__=='__main__':main()
