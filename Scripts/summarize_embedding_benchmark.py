"""Consolidate actual TASK06 measurements, accuracy evidence and PNG/SVG plots."""
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import statistics
from .benchmark_embeddings import ROOT, SOURCE, read_rows, write_json
from .common import ContractError


def accuracy(scores, baseline, judges):
    mapping={r['pair_id']:r['cosine'] for r in scores}
    if len(mapping)!=len(scores):raise ContractError('duplicate accuracy pair identity')
    common=set(mapping)&set(baseline)
    diffs=[abs(mapping[key]-baseline[key]) for key in common]
    ds=[];changes=0;compared=0
    for row in judges:
        key=row['candidate_request_fingerprint']
        if key not in common:continue
        before=abs(row['judge_score']-(baseline[key]+1)/2)
        after=abs(row['judge_score']-(mapping[key]+1)/2)
        ds.append(abs(after-before));changes+=(before>.2)!=(after>.2);compared+=1
    return dict(pairs_compared=len(common),missing_pairs=len(set(baseline)-set(mapping)),
        unexpected_pairs=len(set(mapping)-set(baseline)),max_absolute_cosine_difference=max(diffs,default=None),
        mean_absolute_cosine_difference=statistics.mean(diffs) if diffs else None,
        mismatched_pairs_at_fp32_tolerance=sum(x>2e-6 for x in diffs),fp32_absolute_tolerance=2e-6,
        max_normalized_similarity_difference=max(diffs,default=0)/2,
        max_signed_disagreement_difference=max(diffs,default=0)/2,
        max_absolute_disagreement_difference=max(ds,default=None),judge_rows_compared=compared,
        provisional_high_gap_threshold=.2,provisional_high_gap_classification_changes=changes)


def run(output_root=None):
    out=Path(output_root or ROOT/'docs/task06').resolve()
    if not out.is_relative_to(ROOT/'docs'):raise ContractError('benchmark reports belong under docs')
    measurements=[json.loads(p.read_text()) for p in sorted(out.glob('*_fp*/measurements.json'))]
    if not measurements:raise ContractError('no actual benchmark measurements')
    rows=[r for data in measurements for r in data['results']]
    anchor=next(m['hardware']['comparison_anchor_batch'] for m in measurements if m['hardware']['device']=='cpu')
    cpu=next(r for r in rows if r['device']=='cpu' and r['method']=='original' and r['batch_size']==anchor and r['repetition']==0)
    baseline={r['pair_id']:r['cosine'] for r in cpu['scores']}
    judges=read_rows(SOURCE/'all_judges.merged.jsonl')
    groups=defaultdict(list)
    for row in rows:groups[(row['device'],row['precision'],row['method'],row['batch_size'])].append(row)
    aggregates=[]
    for (device,precision,method,batch),items in sorted(groups.items()):
        checks=[dict(repetition=r['repetition'],**accuracy(r['scores'],baseline,judges)) for r in items]
        agg=dict(device=device,precision=precision,method=method,batch_size=batch,repetitions=len(items),
            median_wall_seconds=statistics.median(r['wall_seconds'] for r in items),
            min_wall_seconds=min(r['wall_seconds'] for r in items),max_wall_seconds=max(r['wall_seconds'] for r in items),
            median_pairs_per_second=statistics.median(r['pairs_per_second'] for r in items),
            median_similarity_seconds=statistics.median(r['components']['similarity_seconds'] for r in items),
            median_components={k:statistics.median(r['components'][k] for r in items) for k in items[0]['components']},
            sampled_peak_rss_bytes=max(r['memory']['sampled_peak_rss_bytes'] for r in items),
            gpu_peak_allocated_bytes=max((r['memory']['gpu_peak_allocated_bytes'] or 0 for r in items),default=0) if device=='cuda' else None,
            gpu_peak_reserved_bytes=max((r['memory']['gpu_peak_reserved_bytes'] or 0 for r in items),default=0) if device=='cuda' else None,
            cache=items[0]['cache'],accuracy=accuracy(items[0]['scores'],baseline,judges),
            accuracy_by_repetition=checks,
            max_classification_changes_any_repetition=max(r['provisional_high_gap_classification_changes'] for r in checks),
            max_missing_pairs_any_repetition=max(r['missing_pairs'] for r in checks),
            worst_repetition_cosine_difference=max(r['max_absolute_cosine_difference'] for r in checks))
        aggregates.append(agg)
    accepted={r['candidate_request_fingerprint']:r['raw_cosine_similarity'] for r in judges}
    accepted_comparison=accuracy(cpu['scores'],accepted,judges)
    flat=[]
    for row in rows:
        record={k:v for k,v in row.items() if k not in {'components','memory','cache','scores'}}
        for section in ['components','memory','cache']:
            record.update({section+'_'+k:v for k,v in row[section].items()})
        flat.append(record)
    with (out/'raw_benchmark.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=sorted({k for r in flat for k in r}));w.writeheader();w.writerows(flat)
    summary=dict(task='TASK06',status='COMPLETED',LLM_calls=0,
        mode='PERFORMANCE_BENCHMARK_ONLY; EXPLORATORY_UNREVIEWED source; accepted science unchanged',
        workload=dict(pairs=100,references=50,candidates=100),precision_default='fp32',
        reference=f'CPU FP32 original pairwise, batch{anchor}, repetition0',comparison_anchor_batch=anchor,
        configurations=aggregates,hardware=[m['hardware'] for m in measurements],
        accepted_scientific_snapshot_comparison=accepted_comparison,
        tensor_scaling=[r for m in measurements for r in m['tensor_scaling']],
        cache_scaling=[dict(device=m['hardware']['device'],precision=m['hardware'].get('precision','fp32'),**r) for m in measurements for r in m['cache_scaling']],
        execution_limits=[dict(device=m['hardware']['device'],failures=m['failures']) for m in measurements],
        source_integrity=[dict(device=m['hardware']['device'],historical_files_unchanged=m['historical_files_unchanged']) for m in measurements],
        measurement_notes=[f'Three repetitions at matched anchor batch{anchor}; other repetition counts are explicit.',
            'CUDA component timings synchronized; instrumentation included in all configurations.',
            'CPU RSS peak is sampled at chunk boundaries; lifetime OS peak is separately recorded, not independent per configuration.',
            'Configured batch128 has at most100 pairs/texts per role in this100-pair workload.',
            'Cache byte counts measure vector payload; bounded Python metadata is not included.',
            'Time budgets are checked between complete100-pair trials; one trial can overrun the soft budget.',
            'Large workloads are repeated text warm-cache lookups or precomputed tensors, not new transformer responses.',
            'Reduced precision is optional and not adopted for accepted scientific measurements.'])
    summary['best_measured_configurations']=[min([r for r in aggregates if r['device']==device and r['precision']=='fp32'],key=lambda r:r['median_wall_seconds']) for device in sorted({r['device'] for r in aggregates})]
    if any(r['device']=='cpu' and r['repetitions']<3 for r in aggregates):
        summary['status']='COMPLETED_WITH_BOUNDED_CPU_MEASUREMENTS'
    plots(summary,out/'figures')
    summary['figures']=[str(p.relative_to(ROOT)) for p in sorted((out/'figures').glob('*'))]
    write_json(out/'BENCHMARK_RESULTS.json',summary)
    print(json.dumps(dict(status=summary['status'],configurations=len(aggregates),measured_runs=len(rows),figures=len(summary['figures']),
        best=[{k:r[k] for k in ['device','method','batch_size','repetitions','median_wall_seconds','median_pairs_per_second']} for r in summary['best_measured_configurations']]),indent=2))
    return summary


def plots(summary,dest):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    dest.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
        'figure.dpi':120,'savefig.dpi':180,'svg.fonttype':'none'})
    data=summary['configurations'];series=defaultdict(list)
    for row in data:series[(row['device'],row['precision'],row['method'])].append(row)
    def save(fig,name,title):
        fig.suptitle(title,fontsize=13)
        fig.text(.5,.012,'TASK06 actual measurements | existing 100 pairs | benchmark scores only',ha='center',fontsize=8,color='#555555')
        fig.tight_layout(rect=(0,.04,1,.95))
        for ext in ['png','svg']:fig.savefig(dest/f'{name}.{ext}')
        plt.close(fig)
    def label(key):return ' / '.join(key)
    for field,name,title,ylabel in [('median_wall_seconds','01_runtime_batch','Warm runtime versus batch size','Seconds / 100 pairs'),
        ('median_pairs_per_second','02_throughput_batch','Warm throughput versus batch size','Pairs / second')]:
        fig,ax=plt.subplots(figsize=(9,5))
        for key,values in series.items():
            values=sorted(values,key=lambda r:r['batch_size'])
            ax.plot([r['batch_size'] for r in values],[r[field] for r in values],'-o',label=label(key),markersize=4)
        ax.set(xlabel='Batch size',ylabel=ylabel,xscale='log',yscale='log');ax.grid(alpha=.2);ax.legend(fontsize=8)
        save(fig,name,title)
    anchor=summary['comparison_anchor_batch']
    anchors=[r for r in data if r['batch_size']==anchor]
    if any(r['device']=='cuda' for r in anchors):
        fig,ax=plt.subplots(figsize=(9,5));labels=[f"{r['device']} {r['precision']}\n{r['method']} (n={r['repetitions']})" for r in anchors]
        ax.bar(range(len(anchors)),[r['median_wall_seconds'] for r in anchors],color='#4477AA');ax.set_xticks(range(len(anchors)),labels,fontsize=8);ax.set(ylabel='Median seconds / 100 pairs')
        save(fig,'03_cpu_gpu',f'CPU versus CUDA at batch {anchor}')
    fig,axes=plt.subplots(1,2,figsize=(10,4.8))
    for key,values in series.items():
        values=sorted(values,key=lambda r:r['batch_size'])
        axes[0].plot([r['batch_size'] for r in values],[r['sampled_peak_rss_bytes']/2**30 for r in values],'-o',label=label(key),markersize=3)
        if key[0]=='cuda':axes[1].plot([r['batch_size'] for r in values],[r['gpu_peak_allocated_bytes']/2**30 for r in values],'-o',label=label(key),markersize=3)
    axes[0].set(xlabel='Batch size',ylabel='Sampled CPU RSS (GiB)');axes[1].set(xlabel='Batch size',ylabel='CUDA peak allocated (GiB)')
    for ax in axes:ax.grid(alpha=.2);ax.legend(fontsize=7)
    save(fig,'04_memory','Memory measurements (RSS sampling is not independent OS peak)')
    fig,ax=plt.subplots(figsize=(9,5))
    for key,values in series.items():
        values=sorted(values,key=lambda r:r['batch_size'])
        ax.plot([r['batch_size'] for r in values],[1000*r['median_similarity_seconds'] for r in values],'-o',label=label(key),markersize=3)
    ax.set(xlabel='Batch size',ylabel='Validated similarity wall time (ms / 100 pairs)',yscale='log');ax.legend(fontsize=8);ax.grid(alpha=.2)
    save(fig,'05_similarity','Original pairwise versus validated row-wise cosine')
    fig,ax=plt.subplots(figsize=(8,4.8));chosen=[r for r in anchors if r['device']=='cpu']
    x=list(range(len(chosen)));ax.bar(x,[r['cache']['encoded_texts'] for r in chosen],label='Actually encoded',color='#4477AA')
    ax.bar(x,[r['cache']['avoided_encoding_operations'] for r in chosen],bottom=[r['cache']['encoded_texts'] for r in chosen],label='Avoided encodings',color='#228833')
    ax.set_xticks(x,[r['method'] for r in chosen]);ax.set(ylabel='Text embeddings requested / 100 pairs');ax.legend()
    save(fig,'06_cache',f'Bounded embedding reuse at batch {anchor}')
    fig,axes=plt.subplots(1,2,figsize=(11,5))
    for ax,precision,title in zip(axes,['fp32','fp16'],['FP32 equivalence','Optional FP16 drift']):
        keys=[k for k in series if k[1]==precision]
        vals=[max(r['worst_repetition_cosine_difference'] for r in series[k]) for k in keys]
        ax.bar(range(len(vals)),vals,color='#4477AA')
        ax.set_xticks(range(len(vals)),[k[0]+' / '+k[2] for k in keys],rotation=20,ha='right',fontsize=8)
        ax.set(title=title,ylabel='Maximum absolute cosine deviation')
        if precision=='fp32':
            ax.axhline(2e-6,color='#CC6677',linestyle='--',label='FP32 tolerance 2e-6');ax.legend(fontsize=8)
    save(fig,'07_accuracy','Deviation from CPU FP32 original baseline (100 pairs)')
    fig,axes=plt.subplots(1,2,figsize=(11,5))
    for ax,device in zip(axes,['cpu','cuda']):
        subset=[r for r in anchors if r['device']==device];bottom=[0.]*len(subset)
        for part in ['tokenization_seconds','host_to_device_seconds','embedding_compute_seconds','similarity_seconds','device_to_host_seconds','other_seconds']:
            vals=[r['median_components'][part] for r in subset]
            ax.bar(range(len(subset)),vals,bottom=bottom,label=part.replace('_seconds','').replace('_',' '));bottom=[a+b for a,b in zip(bottom,vals)]
        ax.set_xticks(range(len(subset)),[f"{r['precision']}\n{r['method']}\nn={r['repetitions']}" for r in subset],fontsize=8)
        ax.set(title=device.upper(),ylabel='Median component seconds / 100 pairs')
        if device=='cuda' and bottom:
            ax.set_ylim(0,max(bottom)*1.65);ax.legend(fontsize=7,ncol=2,loc='upper center')
    save(fig,'08_components',f'Synchronized runtime components at batch {anchor}')
    fig,axes=plt.subplots(1,2,figsize=(11,5));scaling=defaultdict(list)
    for r in summary['tensor_scaling']:scaling[(r['device'],r['method'])].append(r)
    for key,values in scaling.items():
        axes[0].plot([r['pairs'] for r in values],[r['median_seconds'] for r in values],'-o',label=' / '.join(key),markersize=3)
    for device,precision in sorted({(r['device'],r['precision']) for r in summary['cache_scaling']}):
        values=[r for r in summary['cache_scaling'] if (r['device'],r['precision'])==(device,precision)]
        axes[1].plot([r['pairs'] for r in values],[r['median_seconds'] for r in values],'-o',label=device+' '+precision,markersize=3)
    axes[0].set(title='Precomputed repeated 768-d tensors',ylabel='Median seconds');axes[1].set(title='Repeated text / warm cache; no encoding')
    for ax in axes:ax.set(xlabel='Pairs',xscale='log',yscale='log');ax.legend(fontsize=7);ax.grid(alpha=.2)
    save(fig,'09_scalability','Scalability: measured tensor and cache workloads, not new responses')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root',type=Path,default=ROOT/'docs/task06')
    run(parser.parse_args().output_root)
