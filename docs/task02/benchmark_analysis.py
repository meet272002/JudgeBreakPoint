"""Authorized synthetic analysis benchmark; not an LLM-completion workload."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import platform
import subprocess
import sys
import time
import uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def worker(args):
    import psutil
    from Scripts.analyze_results import run,parse_args
    start=time.perf_counter()
    options=parse_args(['--input',str(args.input),'--reconciliation',str(args.input.parent/'reconciliation.json'),
        '--condition-spec',str(args.input.parent/'condition.json'),'--output-dir',str(args.output),
        '--synthetic','--min-samples','5','--bootstrap-repetitions',str(args.repetitions)])
    manifest=run(options)
    total=time.perf_counter()-start
    memory=psutil.Process().memory_info()
    result=dict(records=args.count,synthetic=True,bootstrap_repetitions=args.repetitions,
        timings_seconds=dict(manifest['timing_seconds'],total_wall_clock_analysis=total),
        peak_process_memory_bytes=getattr(memory,'peak_wset',None),
        memory_measurement='Windows process lifetime peak working set (includes imports); excludes fixture-generation parent' if hasattr(memory,'peak_wset') else 'Unavailable: no reliable peak field on this platform',
        output_bytes=sum(p.stat().st_size for p in args.output.rglob('*') if p.is_file()),
        input_bytes=args.input.stat().st_size,figure_counts=manifest['figure_counts'],
        interpretation='Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput.')
    args.result.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--worker',action='store_true');p.add_argument('--input',type=Path)
    p.add_argument('--output',type=Path);p.add_argument('--result',type=Path);p.add_argument('--count',type=int)
    p.add_argument('--repetitions',type=int,default=20)
    p.add_argument('--report-dir',type=Path,default=ROOT/'docs/task02/scalability')
    args=p.parse_args()
    if args.worker:return worker(args)
    import psutil
    from tests.fixtures.synthetic.generate import create
    base=ROOT/'.local-tmp'/('task02-synthetic-benchmark-'+uuid.uuid4().hex)
    report_dir=args.report_dir;report_dir.mkdir(parents=True,exist_ok=True)
    results=[]
    for count in [100,1000,10000,50000]:
        inputs=base/str(count)/'synthetic_inputs'
        create(inputs,count)
        output=base/str(count)/'synthetic_analysis'
        result_path=report_dir/f'benchmark_{count}.json'
        print(f'SYNTHETIC ANALYSIS BENCHMARK: {count} merged records',flush=True)
        subprocess.run([sys.executable,'-u',str(Path(__file__).resolve()),'--worker','--input',str(inputs/'merged.jsonl'),
            '--output',str(output),'--result',str(result_path),'--count',str(count),'--repetitions',str(args.repetitions)],cwd=ROOT,check=True)
        results.append(json.loads(result_path.read_text()))
    evidence=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),python=sys.version,platform=platform.platform(),
        cpu=platform.processor(),logical_cpus=psutil.cpu_count(),physical_cpus=psutil.cpu_count(logical=False),
        ram_bytes=psutil.virtual_memory().total,results=results,
        fixture_location=str(base),fixture_generation_excluded_from_analysis_timings=True)
    (report_dir/'benchmark_summary.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')


if __name__=='__main__':main()
