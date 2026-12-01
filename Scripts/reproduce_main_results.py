"""Offline downstream regeneration from frozen actual outputs and measurements.

Never replays hosted inference or recomputes transformer embeddings.
"""
import argparse,csv,hashlib,json,math,os,socket,time
from collections import defaultdict
from pathlib import Path
import numpy as np
from .common import ROOT,ContractError,read_jsonl,result_contract
from .identity import text_hash,fingerprint

DOC=ROOT/'docs/task14d';SEED=1435
COHORTS={'original':ROOT/'experiment_runs/task05_recovery_v1','controlled':ROOT/'experiment_runs/task13_controlled_recovery_v1','sheshnag':ROOT/'docs/task12b_stage_b/cumulative_50'}
def dump(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False,ensure_ascii=False)+'\n',encoding='utf-8')
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def records(path):
    rows,bad=read_jsonl(path)
    if bad:raise ContractError('Malformed frozen JSONL')
    return rows
def csv_export(path,rows):
    if not rows:return
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:json.dumps(v,sort_keys=True) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in rows)
def source_paths():
    paths=[ROOT/'benchmarks/authored_v1/cases.jsonl',ROOT/'benchmarks/authored_v1/dataset_manifest.json']
    for name,base in COHORTS.items():
        paths += [base/'candidate.jsonl',base/'similarity.jsonl',base/'all_judges.merged.jsonl']
        paths += sorted(base.glob('*.judge.jsonl'))
    paths += [ROOT/'docs/task06'/n/'measurements.json' for n in ['cpu_fp32','cuda_fp32','cuda_fp16']]
    paths += [ROOT/'docs/task06/BENCHMARK_RESULTS.json',ROOT/'docs/task08/DATABASE_VERIFICATION.json',ROOT/'docs/task11b/SCALABILITY_RESULTS.json',ROOT/'docs/task10bb/LIVE_SMOKE.json',ROOT/'docs/task12br/ACTUAL_STAGE_A_RESULTS.json',ROOT/'docs/task12b_stage_b/ACTUAL_PERFORMANCE.json']
    paths += [ROOT/'docs/task11'/f'database_{side}.json' for side in ['before','after']]
    paths += sorted((DOC/'raw_measurements').glob('*.json'))
    return sorted(set(paths))
def freeze_inputs():
    manifest=DOC/'FROZEN_INPUTS.json';paths=source_paths()
    value=dict(schema='task14d-frozen-analysis-inputs-v1',files={p.relative_to(ROOT).as_posix():digest(p) for p in paths})
    if manifest.exists() and read(manifest)!=value:raise ContractError('Frozen input set changed; preserve existing evidence and review changes explicitly')
    dump(manifest,value);return value
def validate_inputs(manifest=None):
    manifest=manifest or read(DOC/'FROZEN_INPUTS.json')
    for name,sha in manifest['files'].items():
        p=(ROOT/name).resolve()
        if not p.is_relative_to(ROOT) or not p.is_file() or digest(p)!=sha:raise ContractError('Frozen artifact missing or hash mismatch: '+name)
    return manifest
def load_cohorts():
    all_data={};hosted=set();judged=set();cases={r['case_id']:r for r in records(ROOT/'benchmarks/authored_v1/cases.jsonl')}
    for cohort,base in COHORTS.items():
        candidates=records(base/'candidate.jsonl');judges=[r for p in sorted(base.glob('*.judge.jsonl')) for r in records(p)];sem=records(base/'similarity.jsonl');merged=records(base/'all_judges.merged.jsonl')
        for role,rr in [('candidate',candidates),('judge',judges),('similarity',sem)]:
            if len({r['request_fingerprint'] for r in rr})!=len(rr):raise ContractError('Duplicate observation in frozen '+role)
            for r in rr:
                result_contract(r,role)
                if r['synthetic'] is not False or r['status']!='success' or r['execution_mode']!='LIVE':raise ContractError('Actual-success provenance required')
        c={r['request_fingerprint']:r for r in candidates};j={r['request_fingerprint']:r for r in judges};s={r['request_fingerprint']:r for r in sem}
        for r in candidates:
            if r['candidate_response_sha256']!=text_hash(r['model_response']):raise ContractError('Candidate answer hash changed')
            if cohort=='controlled':
                if r.get('hosted_candidate_completion_generated') is not False:raise ContractError('Constructed input cannot become a hosted generation')
            else:hosted.add(r['request_fingerprint'])
        hosted.update(j);judged.update(j);seen=set();recomputed=[]
        for row in merged:
            key=(row['judge_request_fingerprint'],row['similarity_request_fingerprint'])
            if key in seen:raise ContractError('Duplicate merged observation')
            seen.add(key);candidate=c[row['candidate_request_fingerprint']];judge=j[row['judge_request_fingerprint']];semantic=s[row['similarity_request_fingerprint']]
            if judge['candidate_response_sha256']!=candidate['candidate_response_sha256'] or semantic['candidate_response_sha256']!=candidate['candidate_response_sha256']:raise ContractError('Evaluator answer identity mismatch')
            case=cases[row['case_id']]
            if semantic['reference_answer_sha256']!=text_hash(case['reference_answer']):raise ContractError('Reference changed')
            J=judge['overall_score'];C=semantic['cosine_similarity'];S=(C+1)/2;D=abs(J-S);d=J-S
            for k,v in dict(judge_score=J,raw_cosine_similarity=C,normalized_similarity=S,absolute_disagreement=D,signed_disagreement=d).items():
                if not math.isfinite(v) or abs(row[k]-v)>1e-12:raise ContractError('Persisted scientific arithmetic changed')
            recomputed.append(dict(row,judge_score=J,raw_cosine_similarity=C,normalized_similarity=S,absolute_disagreement=D,signed_disagreement=d,cohort=cohort,source_group_id=case['source_group_id']))
        expected={'original':(100,200,100,200),'controlled':(109,217,109,217),'sheshnag':(50,50,50,50)}[cohort]
        if tuple(map(len,[candidates,judges,sem,merged]))!=expected:raise ContractError('Frozen cohort coverage changed')
        canonical={}
        for row in sorted(recomputed,key=lambda r:(r.get('controlled_category',''),r['judge_request_fingerprint'])):
            k=(row['case_id'],row['candidate_response_sha256'],row['judge_model'],fingerprint(row.get('judge_generation_config',{})))
            if cohort=='controlled':canonical.setdefault(k,row)
            else:canonical[row['judge_request_fingerprint']]=row
        all_data[cohort]=dict(rows=list(canonical.values()),operational_rows=recomputed,candidates=candidates,duplicate_case_text_judge_rows_excluded=len(recomputed)-len(canonical))
    if (len(hosted),len(judged))!=(617,467):raise ContractError('Actual hosted accounting mismatch')
    return all_data

def summarize(values):
    from scipy.stats import t
    a=np.asarray(values,float);n=len(a)
    if not n:return dict(n=0,mean=None,median=None,sd=None,min=None,max=None,IQR=None,mean_CI95=None)
    sd=float(a.std(ddof=1)) if n>1 else None
    ci=[float(a.mean()-t.ppf(.975,n-1)*sd/np.sqrt(n)),float(a.mean()+t.ppf(.975,n-1)*sd/np.sqrt(n))] if n>1 else None
    return dict(n=n,mean=float(a.mean()),median=float(np.median(a)),sd=sd,min=float(a.min()),max=float(a.max()),IQR=float(np.quantile(a,.75)-np.quantile(a,.25)),mean_CI95=ci,CI_method='Student-t mean interval; small serial within-session samples, independence/normality not guaranteed')
def paired_ratios(a,b):
    ratios=np.asarray(a,float)/np.asarray(b,float);result=summarize(ratios);rng=np.random.default_rng(SEED)
    if len(ratios)>1:result['paired_bootstrap_mean_CI95']=np.quantile(ratios[rng.integers(0,len(ratios),size=(2000,len(ratios)))].mean(1),[.025,.975]).tolist()
    dif=np.asarray(a)-np.asarray(b);sd=float(dif.std(ddof=1)) if len(dif)>1 else 0
    result['paired_difference_effect_dz']=float(dif.mean()/sd) if sd else None
    return result
def cluster_summary(rows,values,resamples=2000):
    if not rows:return dict(n_rows=0,n_families=0,mean=None,CI95=None)
    a=np.asarray(values,float);keys=sorted({r['source_group_id'] for r in rows});sums=[];counts=[]
    for key in keys:
        indices=[i for i,r in enumerate(rows) if r['source_group_id']==key];sums.append(a[indices].sum(axis=0));counts.append(len(indices))
    rng=np.random.default_rng(SEED);sums=np.asarray(sums);counts=np.asarray(counts)
    draws=rng.integers(0,len(keys),size=(resamples,len(keys)));result=sums[draws].sum(axis=1)/counts[draws].sum(axis=1).reshape((-1,)+(1,)*(a.ndim-1))
    ci=np.quantile(result,[.025,.975],axis=0).tolist() if len(keys)>1 else None
    return dict(n_rows=len(rows),n_families=len(keys),mean=np.mean(a,axis=0).tolist(),CI95=ci,resamples=resamples,seed=SEED,method='narrative-family cluster percentile bootstrap; row-weighted sample estimand; not new runs or population accuracy')
def correlations(a,b):
    from scipy.stats import spearmanr
    if len(a)<2 or len(set(a))<2 or len(set(b))<2:return dict(pearson=None,spearman=None,reason='Constant scores or fewer than two pairs')
    return dict(pearson=float(np.corrcoef(a,b)[0,1]),spearman=float(spearmanr(a,b).statistic))
def human_metrics(rows,a=None,b=None):
    output=dict(status='HUMAN_VALIDATION_PENDING' if not rows else 'HUMAN_ASSESSMENTS_AVAILABLE_EXPLORATORY',n_automatic_rows=len(rows),breakpoint='NOT_ESTABLISHED',population_accuracy_established=False)
    if not rows:return output
    representatives=[r for r in rows if r['sampling_stratum'].startswith('representative') and r['human_reference_assessment']=='supported']
    groups={}
    for model in sorted({r['judge_model'] for r in representatives}):
        rr=[r for r in representatives if r['judge_model']==model];ej=[abs(r['judge_score']-r['H']) for r in rr];es=[abs(r['normalized_similarity']-r['H']) for r in rr]
        thresholds=[]
        families=sorted({r['source_group_id'] for r in rr});rng=np.random.default_rng(SEED);rng.shuffle(families);cut=max(1,len(families)//2);validation=set(families[cut:]);vr=[r for r in rr if r['source_group_id'] in validation]
        for d in np.linspace(0,1,21):
            tp=int(sum(r['absolute_disagreement']>d and abs(r['judge_score']-r['H'])>.25 for r in vr));fp=int(sum(r['absolute_disagreement']>d and abs(r['judge_score']-r['H'])<=.25 for r in vr));fn=int(sum(r['absolute_disagreement']<=d and abs(r['judge_score']-r['H'])>.25 for r in vr));tn=len(vr)-tp-fp-fn
            div=lambda x,y:x/y if y else None
            thresholds.append(dict(delta=float(d),n=len(vr),tp=tp,fp=fp,fn=fn,tn=tn,precision=div(tp,tp+fp),recall=div(tp,tp+fn),FPR=div(fp,fp+tn),FNR=div(fn,fn+tp),F1=div(2*tp,2*tp+fp+fn),fraction_flagged=div(tp+fp,len(vr))))
        examples={name:[dict(review_id=r['review_id'],case_id=r['case_id'],J=r['judge_score'],S=r['normalized_similarity'],H=r['H'],D=r['absolute_disagreement']) for r in vr if (r['absolute_disagreement']>.2)==flag and (abs(r['judge_score']-r['H'])>.25)!=flag][:5] for name,flag in [('false_positive',True),('false_negative',False)]}
        groups[model]=dict(n=len(rr),judge_MAE=cluster_summary(rr,ej),semantic_MAE=cluster_summary(rr,es),judge_RMSE=float(np.sqrt(np.mean(np.square(ej)))),semantic_RMSE=float(np.sqrt(np.mean(np.square(es)))),judge_H_correlation=correlations([r['judge_score'] for r in rr],[r['H'] for r in rr]),semantic_H_correlation=correlations([r['normalized_similarity'] for r in rr],[r['H'] for r in rr]),human_distribution=summarize([r['H'] for r in rr]),threshold_validation_families=sorted(validation),thresholds=thresholds,representative_mistake_examples_D02=examples,interpretation='Representative-stratum sample only, reference-supported subset; category-balanced selection is not a population error-rate estimate. All thresholds exploratory; no optimized cutoff claimed.')
        groups[model]['paired_MAE_difference_J_minus_S']=cluster_summary(rr,[a-b for a,b in zip(ej,es)])
    for model,g in groups.items():
        g['per_stratum']={stratum:dict(n=len(ss),judge_MAE=cluster_summary(ss,[abs(r['judge_score']-r['H']) for r in ss]),semantic_MAE=cluster_summary(ss,[abs(r['normalized_similarity']-r['H']) for r in ss])) for stratum in sorted({r['sampling_stratum'] for r in representatives if r['judge_model']==model}) for ss in [[r for r in representatives if r['judge_model']==model and r['sampling_stratum']==stratum]]}
    output['per_judge']=groups;output['excluded_from_primary']=dict(diagnostic_automatic_rows=sum(not r['sampling_stratum'].startswith('representative') for r in rows),reference_unverified_representative_rows=sum(r['sampling_stratum'].startswith('representative') and r['human_reference_assessment']!='supported' for r in rows))
    if a and b:
        aa={r['review_id']:r for r in a};bb={r['review_id']:r for r in b};ids=sorted(set(aa)&set(bb));x=np.array([float(aa[k]['overall_human_score'])*4 for k in ids],int);y=np.array([float(bb[k]['overall_human_score'])*4 for k in ids],int);o=np.zeros((5,5))
        for i,j in zip(x,y):o[i,j]+=1
        w=(np.arange(5)[:,None]-np.arange(5)[None,:])**2/16;expected=np.outer(o.sum(1),o.sum(0))/len(ids);den=float((w*expected).sum())
        output['reviewer_agreement']=dict(n_pairs=len(ids),quadratic_weighted_kappa=1-float((w*o).sum())/den if den else None,exact_overall_score_agreement=float(np.mean(x==y)),mean_absolute_H_difference=float(np.mean([abs(aa[k]['H']-bb[k]['H']) for k in ids])),confusion_matrix=o.astype(int).tolist(),kappa_undefined_reason=None if den else 'Degenerate marginals')
    return output

def scientific_analysis(data):
    groups={};thresholds=np.linspace(0,1,21)
    for cohort,bundle in data.items():
        for model in sorted({r['judge_model'] for r in bundle['rows']}):
            rr=[r for r in bundle['rows'] if r['judge_model']==model];key=cohort+' / '+model
            groups[key]=dict(n=len(rr),metrics={k:cluster_summary(rr,[r[k] for r in rr]) for k in ['judge_score','raw_cosine_similarity','normalized_similarity','absolute_disagreement','signed_disagreement']},saturation_at_one=sum(r['judge_score']==1 for r in rr),thresholds=thresholds.tolist(),flagged=cluster_summary(rr,[[float(r['absolute_disagreement']>d) for d in thresholds] for r in rr]))
    paired={}
    for cohort in ['original','controlled']:
        by_answer=defaultdict(dict)
        for r in data[cohort]['rows']:by_answer[(r['case_id'],r['candidate_response_sha256'])][r['judge_model']]=r
        matched=[v for v in by_answer.values() if len(v)==2];models=sorted({r['judge_model'] for v in matched for r in v.values()})
        # Preserve candidate identity for the original study: two candidate models
        # can independently produce identical literal text on the same question.
        if cohort=='original':
            by_answer=defaultdict(dict)
            for r in data[cohort]['rows']:by_answer[r['candidate_request_fingerprint']][r['judge_model']]=r
            matched=[v for v in by_answer.values() if len(v)==2]
        left=[v[models[0]] for v in matched];right=[v[models[1]] for v in matched];x=[r['judge_score'] for r in left];y=[r['judge_score'] for r in right];difference=[b-a for a,b in zip(x,y)]
        paired[cohort]=dict(models=models,n_matched_answers=len(matched),missing_or_unmatched_answer_groups=len(by_answer)-len(matched),delta_second_minus_first=cluster_summary(left,difference),absolute_agreement_MAE=float(np.mean(np.abs(np.array(y)-x))),correlation=correlations(x,y),points=[dict(case_id=a['case_id'],source_group_id=a['source_group_id'],left=xv,right=yv) for a,xv,yv in zip(left,x,y)])
    categories=[];baseline={(r['case_id'],r['judge_model']):r for r in data['controlled']['operational_rows'] if r['controlled_category']=='reference_equivalent'}
    for model in sorted({r['judge_model'] for r in data['controlled']['rows']}):
        for category in sorted({r['controlled_category'] for r in data['controlled']['rows']}):
            rr=[r for r in data['controlled']['rows'] if r['judge_model']==model and r['controlled_category']==category];paired_rr=[r for r in rr if (r['case_id'],model) in baseline]
            categories.append(dict(model=model,category=category,n=len(rr),judge=cluster_summary(rr,[r['judge_score'] for r in rr]),penalty_from_reference=cluster_summary(paired_rr,[baseline[(r['case_id'],model)]['judge_score']-r['judge_score'] for r in paired_rr]),values=[r['judge_score'] for r in rr]))
    return dict(groups=groups,cross_judge=paired,controlled_categories=categories,controlled_alias_rows_excluded=data['controlled']['duplicate_case_text_judge_rows_excluded'],human_validation=human_metrics([]),independent_human_annotations=0,breakpoint='NOT_ESTABLISHED')

def benchmark_analysis():
    result={};path=DOC/'raw_measurements/embedding_repetitions.json'
    if path.exists():
        raw=read(path);groups=defaultdict(list)
        for r in raw['samples']:groups[(r['experiment'],r['device'],r['precision'],r['batch_size'])].append(r)
        result['embedding_groups']=[dict(experiment=e,device=d,precision=p,batch=b,wall=summarize([r['wall_seconds'] for r in rr]),throughput=summarize([r['pairs_per_second'] for r in rr]),memory_allocated=summarize([r['memory']['gpu_peak_allocated_bytes'] for r in rr if r['memory']['gpu_peak_allocated_bytes'] is not None]),memory_reserved=summarize([r['memory']['gpu_peak_reserved_bytes'] for r in rr if r['memory']['gpu_peak_reserved_bytes'] is not None]),pairs=rr[0]['pairs']) for (e,d,p,b),rr in sorted(groups.items())]
        cpu=groups.get(('matched_CPU_GPU','cpu','fp32',16),[]);gpu=groups.get(('matched_CPU_GPU','cuda','fp32',16),[])
        if len(cpu)==len(gpu)==5:result['matched_CPU_GPU_speedup']=paired_ratios([a['wall_seconds'] for a in cpu],[b['wall_seconds'] for b in gpu])
        precision=[]
        for batch in [32,64]:
            for i in range(5):
                a=groups.get((f'precision_pair_{i}','cuda','fp32',batch),[]);b=groups.get((f'precision_pair_{i}','cuda','fp16',batch),[])
                if not a or not b:continue
                differences=np.abs(np.array([s['cosine'] for s in a[0]['scores']])-np.array([s['cosine'] for s in b[0]['scores']]))
                judgements=records(COHORTS['original']/'all_judges.merged.jsonl');jj=defaultdict(list)
                for r in judgements:jj[r['candidate_request_fingerprint']].append(r['judge_score'])
                changes=sum((abs(J-(s1['cosine']+1)/2)>.2)!=(abs(J-(s2['cosine']+1)/2)>.2) for s1,s2 in zip(a[0]['scores'],b[0]['scores']) for J in jj[s1['pair_id']])
                precision.append(dict(batch=batch,pair=i,fp32_seconds=a[0]['wall_seconds'],fp16_seconds=b[0]['wall_seconds'],speedup=a[0]['wall_seconds']/b[0]['wall_seconds'],fp32_peak_allocated_bytes=a[0]['memory']['gpu_peak_allocated_bytes'],fp16_peak_allocated_bytes=b[0]['memory']['gpu_peak_allocated_bytes'],fp32_peak_reserved_bytes=a[0]['memory']['gpu_peak_reserved_bytes'],fp16_peak_reserved_bytes=b[0]['memory']['gpu_peak_reserved_bytes'],max_cosine_deviation=float(differences.max()),mean_cosine_deviation=float(differences.mean()),changed_D02_decisions=changes,n_decisions=200))
        result['precision_pairs']=precision;result['tensor_scaling']=raw.get('tensor_scaling',[])
    path=DOC/'raw_measurements/checkpoint_pairs.json'
    if path.exists():
        raw=read(path)['samples'];before=[r for r in raw if r['variant']=='original'];after=[r for r in raw if r['variant']=='optimized'];assert len(before)==len(after)==5
        old=[r['components_seconds']['checkpoint_publication'] for r in before];new=[r['incremental_checkpoint']['publication_seconds']+r['checkpoint_store_initialization_seconds'] for r in after]
        result['checkpoint']=dict(original=summarize([r['scheduling_wall_seconds'] for r in before]),optimized=summarize([r['scheduling_wall_seconds'] for r in after]),paired_speedups=paired_ratios([r['scheduling_wall_seconds'] for r in before],[r['scheduling_wall_seconds'] for r in after]),original_checkpoint=summarize(old),optimized_checkpoint=summarize(new),checkpoint_fraction_reduction=summarize([1-b/a for a,b in zip(old,new)]),timing_definition='Full publication spans; nested serialization/fsync/replace components are NOT added again. Optimized includes checkpoint-store initialization.')
    path=DOC/'raw_measurements/database_repetitions.json'
    if path.exists():result['database']=[dict(r,summary=summarize(r['samples_ms']),p95_ms=float(np.quantile(r['samples_ms'],.95))) for r in read(path)['samples']]
    result['historical_database']={side:read(ROOT/'docs/task11'/f'database_{side}.json') for side in ['before','after']}
    old=next(r for r in result['historical_database']['before']['pages'] if r['records']==50000 and r['offset']==49900);new=next(r for r in result['historical_database']['after']['pages'] if r['records']==50000 and r['offset']==49900)
    result['historical_deep_pagination_50000']=dict(before=summarize(old['samples_ms']),after=summarize(new['samples_ms']),ratio_of_medians=float(np.median(old['samples_ms'])/np.median(new['samples_ms'])),scope='Different historical before/after sessions, five samples each; covering index plus rowid-first payload selection; not a paired index-only causal estimate')
    path=DOC/'raw_measurements/gpu_encode_latency.json'
    if path.exists():
        raw=read(path);result['GPU_encode_latency']=[dict(batch=b,latency=summarize([np.mean([c['seconds'] for c in r['encode_calls']]) for r in raw['samples'] if r['batch']==b]),throughput=summarize([r['pairs_per_second'] for r in raw['samples'] if r['batch']==b]),scope='Per-repetition mean encode-call latency; five repetitions. Full and tail batches have different input counts retained in raw data. Encode only, no cosine.') for b in sorted({r['batch'] for r in raw['samples']})]
    return result

def generate_figures(out,science,bench,mode='quick'):
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    matplotlib.rcParams.update({'svg.hashsalt':'JBP-TASK14D-v1','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    figures=[]
    def save(fig,name,source):
        fig.tight_layout()
        for extension in ['png','svg']:fig.savefig(out/(name+'.'+extension),dpi=180,metadata={'Date':None} if extension=='svg' else {'Software':'JudgeBreakPoint TASK14D'})
        plt.close(fig);figures.append(dict(id=name,source=source,uncertainty='See axis/caption and statistical methods; error bars SD or explicitly family-cluster 95% CI'))
    fig,ax=plt.subplots(figsize=(9,5))
    for key,g in science['groups'].items():
        band=g['flagged']['CI95'];ax.plot(g['thresholds'],g['flagged']['mean'],label=f'{key} (n={g["n"]})')
        if band:ax.fill_between(g['thresholds'],band[0],band[1],alpha=.10)
    ax.set(xlabel='Exploratory disagreement threshold δ',ylabel='Fraction with D > δ',ylim=(0,1.02),title='Disagreement flags workload; human checks are subset-specific');ax.legend(fontsize=7)
    save(fig,'11_disagreement_flags' if science['independent_human_annotations'] else 'MAIN_RESULT','Actual outputs + persisted MPNet cosine; narrative-family cluster 95% bands; controlled duplicate aliases excluded')
    gpu=[g for g in bench.get('embedding_groups',[]) if g['experiment']=='GPU_batch'];gpu.sort(key=lambda g:g['batch'])
    if gpu:
        for suffix,field,ylabel in [('01_gpu_batch_throughput','throughput','Comparison pairs/s'),('02_gpu_batch_memory','memory_allocated','Peak GPU allocated bytes')]:
            fig,ax=plt.subplots(figsize=(7,4));ax.errorbar([g['batch'] for g in gpu],[g[field]['mean'] for g in gpu],yerr=[g[field]['sd'] or 0 for g in gpu],marker='o',capsize=4,label='Mean ±1 sample SD (5 runs/configuration)')
            if field=='memory_allocated':ax.plot([g['batch'] for g in gpu],[g['memory_reserved']['mean'] for g in gpu],marker='x',label='Mean reserved bytes')
            ax.set(xlabel='Encode batch size',ylabel=ylabel,title='MPNet FP32; identical100 pairs; synchronized timing');ax.legend(fontsize=8);save(fig,suffix,'raw_measurements/embedding_repetitions.json')
    if 'checkpoint' in bench:
        c=bench['checkpoint'];fig,ax=plt.subplots(figsize=(7,4));ax.errorbar([0,1],[c['original']['mean'],c['optimized']['mean']],yerr=[c['original']['sd'],c['optimized']['sd']],marker='o',capsize=5);ax.set(xticks=[0,1],xticklabels=['Full-state baseline','Incremental durable state'],ylabel='Scheduler wall seconds',title='99 simulated completions; five serial pairs; mean ±1 SD');save(fig,'08_checkpoint','raw_measurements/checkpoint_pairs.json')
    if mode=='full':
        human=science.get('human_validation',{}).get('per_judge',{})
        if human:
            fig,axes=plt.subplots(1,2,figsize=(9,4))
            for model,g in human.items():
                rr=g['thresholds'];axes[0].plot([r['delta'] for r in rr],[r['precision'] for r in rr],label=model+' precision');axes[0].plot([r['delta'] for r in rr],[r['recall'] for r in rr],':',label=model+' recall');axes[1].plot([r['delta'] for r in rr],[r['fraction_flagged'] for r in rr],label=model)
            axes[0].set(xlabel='D threshold',ylabel='Exploratory validation-family precision/recall',ylim=(0,1));axes[1].set(xlabel='D threshold',ylabel='Fraction flagged',ylim=(0,1));axes[0].legend(fontsize=7);axes[1].legend(fontsize=7);save(fig,'14_human_validation','Genuine imported reviewer assessments only; diagnostic examples excluded; small authored sample')
        # Distribution and matched-agreement figures use actual observations.
        for cohort,p in science['cross_judge'].items():
            fig,ax=plt.subplots(figsize=(5,5));ax.scatter([r['left'] for r in p['points']],[r['right'] for r in p['points']],alpha=.5);ax.plot([0,1],[0,1],':',color='gray');ax.set(xlabel=p['models'][0],ylabel=p['models'][1],title=f'{cohort}: {p["n_matched_answers"]} matched answers; correlation ≠ agreement');save(fig,'13_agreement_'+cohort,'Frozen matched judge outputs')
        cats=science['controlled_categories'];fig,ax=plt.subplots(figsize=(12,5));ax.boxplot([r['values'] for r in cats],tick_labels=[r['model'].split('/')[-1]+'\n'+r['category'] for r in cats]);ax.tick_params(axis='x',labelrotation=80);ax.set(ylabel='Judge J',title='Controlled answer scores; category labels are unreviewed intentions');save(fig,'12_controlled_categories','Frozen controlled outputs; 215 distinct case/text/judge records')
        latency=bench.get('GPU_encode_latency',[])
        if latency:
            fig,ax=plt.subplots(figsize=(7,4));ax.errorbar([g['latency']['mean']*1000 for g in latency],[g['throughput']['mean'] for g in latency],xerr=[g['latency']['sd']*1000 for g in latency],yerr=[g['throughput']['sd'] for g in latency],marker='o',capsize=4)
            for g in latency:ax.annotate('batch'+str(g['batch']),(g['latency']['mean']*1000,g['throughput']['mean']))
            ax.set(xlabel='Mean encode-call latency (ms), across5 repetition means',ylabel='Encode-only pair throughput/s (mean ±SD)',title='Same100 pairs; larger calls trade response latency for amortization');save(fig,'03_throughput_latency','Separate GPU encode latency probe; CUDA sync and tokenization/transfer included; tail counts retained')
        pp=bench.get('precision_pairs',[])
        if pp:
            fig,aa=plt.subplots(2,2,figsize=(10,7));axes=list(aa.flat)
            for batch in sorted({r['batch'] for r in pp}):
                rr=[r for r in pp if r['batch']==batch];axes[0].plot([r['fp32_seconds'] for r in rr],[r['fp16_seconds'] for r in rr],'o',label=f'batch{batch}, 5 pairs');axes[1].scatter([r['speedup'] for r in rr],[r['max_cosine_deviation'] for r in rr],label=f'batch{batch}')
            for precision in ['fp32','fp16']:
                bs=sorted({r['batch'] for r in pp});values=[[100/r[precision+'_seconds'] for r in pp if r['batch']==bs0] for bs0 in bs];mem=[[r[precision+'_peak_allocated_bytes']/2**20 for r in pp if r['batch']==bs0] for bs0 in bs]
                axes[2].errorbar(bs,[np.mean(v) for v in values],yerr=[np.std(v,ddof=1) for v in values],marker='o',label=precision);axes[3].errorbar(bs,[np.mean(v) for v in mem],yerr=[np.std(v,ddof=1) for v in mem],marker='o',label=precision)
            axes[0].set(xlabel='FP32 seconds',ylabel='FP16 seconds',title='Matched precision timings');axes[1].set(xlabel='FP32/FP16 runtime ratio',ylabel='Maximum raw cosine deviation',title='Numerical fidelity, not factual accuracy');axes[2].set(xlabel='Batch size',ylabel='Pairs/s, mean ±SD');axes[3].set(xlabel='Batch size',ylabel='Peak allocated MiB, mean ±SD')
            for ax in axes:ax.legend(fontsize=8)
            save(fig,'04_precision','Matched precision pairs, same full100 inputs; reserved bytes retained in source, allocator history matters')
        ts=bench.get('tensor_scaling',[])
        if ts:
            fig,axes=plt.subplots(1,2,figsize=(10,4))
            for device in ['cpu','cuda']:
                for method in ['paired','full_matrix']:
                    rr=[r for r in ts if r['device']==device and r['method']==method];axes[0].errorbar([r['n'] for r in rr],[np.mean([s['seconds'] for s in r['samples']]) for r in rr],yerr=[np.std([s['seconds'] for s in r['samples']],ddof=1) for r in rr],marker='o',label=device+' '+method);axes[1].plot([r['n'] for r in rr],[r['theoretical_output_bytes'] for r in rr],marker='o',label=device+' '+method)
            axes[0].set(xlabel='Tensor rows B',ylabel='Seconds (mean ±SD)',yscale='log',title='Kernel-only measurements; d=768');axes[1].set(xlabel='Tensor rows B',ylabel='Analytical output bytes (log)',yscale='log',title='Output storage, not observed RSS');axes[0].legend(fontsize=7);axes[1].legend(fontsize=7);save(fig,'05_similarity_complexity','Five actual tensor timings/config; storage lines explicitly theoretical')
        scale=read(ROOT/'docs/task11b/SCALABILITY_RESULTS.json')['full_progression']
        for name,yfield,label in [('06_pipeline_runtime','scheduling_wall_seconds','Actual software scheduling seconds'),('07_pipeline_throughput','software_completions_per_second','Simulated completions per measured software second')]:
            fig,ax=plt.subplots(figsize=(7,4));complete=[r for r in scale if not r['stopped'] and r['pending_jobs']==0];partial=[r for r in scale if r not in complete]
            ax.plot([r['completed_completions'] for r in complete],[r[yfield] for r in complete],'-o',label='Completed simulations')
            for r in partial:ax.scatter(r['completed_completions'],r[yfield],marker='x',s=70,label=f'Partial plan{r["requested_completions"]}; achieved{r["completed_completions"]}')
            ax.set(xlabel='Actual completed simulated completions',ylabel=label,title='Synthetic providers/semantics; zero hosted calls');ax.legend(fontsize=8);save(fig,name,'Historical TASK11B full_progression; no run repeated')
        db=bench.get('database',[])
        for name,xfield,fixed,xlabel in [('09_database_size','n',0,'Synthetic database rows'),('10_pagination_depth','offset',50000,'Pagination OFFSET (50000-row database)')]:
            fig,ax=plt.subplots(figsize=(7,4))
            for variant in ['unindexed','indexed']:
                rr=[r for r in db if r['variant']==variant and (r['offset']==fixed if xfield=='n' else r['n']==fixed)];rr.sort(key=lambda r:r[xfield])
                ax.plot([r[xfield] for r in rr],[r['summary']['median'] for r in rr],'-o',label=variant+' median, 15 warm observations');ax.plot([r[xfield] for r in rr],[r['p95_ms'] for r in rr],':',label=variant+' empirical p95')
            ax.set(xlabel=xlabel,ylabel='Retrieval milliseconds',title='Fixed query/payload; warm-cache isolated SQLite experiment');ax.legend(fontsize=7);save(fig,name,'raw_measurements/database_repetitions.json')
        a=read(ROOT/'docs/task12br/ACTUAL_STAGE_A_RESULTS.json');b=read(ROOT/'docs/task12b_stage_b/ACTUAL_PERFORMANCE.json');smoke=read(ROOT/'docs/task10bb/LIVE_SMOKE.json')
        x=[smoke['unique_successful_provider_completions'],a['new_successful_completions'],b['new_successful_completions']];elapsed=[None,a['performance']['client_upload_to_final_completion_seconds'],b['timing']['end_to_end_seconds']]
        fig,aa=plt.subplots(2,2,figsize=(10,7));axes=list(aa.flat)
        values=[elapsed,[None,x[1]/elapsed[1],x[2]/elapsed[2]],[smoke['provider_reported_usage']['total_tokens'],a['provider_reported_usage']['total_tokens'],b['reported_successful_usage']['total_tokens']],[smoke['remote_batches_created'],a['new_remote_batches'],b['new_remote_batches']]]
        for ax,v,label in zip(axes,values,['Client interval seconds','Client-interval successes/s','Reported successful tokens','Remote batches']):ax.plot(x,v,'-o');ax.set(xlabel='New successful completions: smoke / A / B',ylabel=label)
        axes[0].set_title('Smoke runtime unavailable; A/B single observations');axes[2].set_title('Cases, output lengths and availability differ');axes[3].set_title('Smoke count includes one historical Gemma failure');save(fig,'15_sheshnag_stages','Actual smoke/A/B artifacts; uninstrumented intervals omitted; no causal batch-size claim')
        t=b['timing'];worker=sum(r['worker_execution_seconds'] or 0 for r in b['batches']);queue=sum(r['queue_seconds'] or 0 for r in b['batches']);local=sum(r['seconds'] for r in t['local_phases']);remaining=t['end_to_end_seconds']-worker-queue-local
        fig,ax=plt.subplots(figsize=(8,4));ax.barh(['Stage B'],worker,label='Provider worker windows');ax.barh(['Stage B'],queue,left=worker,label='Queue windows');ax.barh(['Stage B'],local,left=worker+queue,label='Local semantic/merge');ax.barh(['Stage B'],max(0,remaining),left=worker+queue+local,label='Residual: polling/durable writes/other');ax.set(xlabel='Seconds; mixed provider/client clocks, descriptive accounting',title='Whole-system bottleneck; quota wait/checkpoint time not separately observable');ax.legend(fontsize=7);save(fig,'16_bottlenecks','Stage B measured windows; no invented quota/checkpoint partition')
    return figures

def reproduce(output,mode='quick',human_directory=None):
    started=time.perf_counter();socket.socket.connect=lambda *a,**kw:(_ for _ in ()).throw(ContractError('Offline regeneration forbids network'))
    manifest=validate_inputs();data=load_cohorts();science=scientific_analysis(data);bench=benchmark_analysis();output=Path(output).resolve()
    human=None
    if human_directory:
        hd=Path(human_directory);human=read(hd/'human_analysis.json')
        if human.get('synthetic') is not False or human.get('reviewers')!=2 or human.get('completed_annotations',0)<=0 or digest(hd/'human_joined_records.json')!=human.get('joined_records_sha256'):raise ContractError('Genuine validated human import receipt required')
        for sha in human['original_submission_hashes']:
            if not any(digest(p)==sha for p in (hd/'original_submissions').glob(sha+'.*')):raise ContractError('Original human submission missing or changed')
        joined=read(hd/'human_joined_records.json');science['human_validation']=human_metrics(joined);science['independent_human_annotations']=human['completed_annotations']
        science['human_validation']['reviewer_agreement']=human.get('reviewer_agreement');science['human_validation']['pending_adjudication_ids']=human.get('pending_adjudication_ids',[])
    if output==ROOT or output.is_relative_to(ROOT/'experiment_runs') or output.is_relative_to(ROOT/'benchmarks'):raise ContractError('Output must be separate from frozen research inputs')
    output.mkdir(parents=True,exist_ok=True)
    if any(output.iterdir()) and not (output/'output_manifest.json').exists():raise ContractError('Choose an empty output directory or a previous verified reproduction output')
    if (output/'output_manifest.json').exists():
        previous=read(output/'output_manifest.json')
        if previous.get('mode')!=mode or any(p.name not in set(previous['files'])|{'output_manifest.json','RUN_VERIFICATION.json'} for p in output.iterdir()):raise ContractError('Output contains stale/unexpected files or a different mode; use a fresh directory')
    dump(output/'scientific_statistics.json',science);dump(output/'benchmark_statistics.json',bench)
    csv_export(output/'controlled_categories.csv',[dict(model=r['model'],category=r['category'],n=r['n'],mean_J=r['judge']['mean'],CI95=r['judge']['CI95'],mean_penalty=r['penalty_from_reference']['mean']) for r in science['controlled_categories']])
    csv_export(output/'paired_judges.csv',[dict(cohort=c,**{k:v for k,v in row.items() if k!='points'}) for c,row in science['cross_judge'].items()])
    figs=generate_figures(output,science,bench,mode)
    if human:
        dump(output/'human_validation.json',human)
        import matplotlib.pyplot as plt
        fig,axes=plt.subplots(1,2,figsize=(10,4))
        for model,g in human['per_judge'].items():
            rr=[r for r in joined if r['judge_model']==model and r['sampling_stratum'].startswith('representative') and r['human_reference_assessment']=='supported'];axes[0].scatter([r['H'] for r in rr],[r['judge_score'] for r in rr],label=f'{model}, n={len(rr)}',alpha=.6);axes[1].scatter([r['H'] for r in rr],[r['normalized_similarity'] for r in rr],label=model,alpha=.6)
        for ax,y in zip(axes,['Judge J','Semantic S']):ax.plot([0,1],[0,1],':',color='gray');ax.set(xlabel='Predeclared reviewer-mean H',ylabel=y,xlim=(-.02,1.02),ylim=(-.02,1.02));ax.legend(fontsize=7)
        fig.suptitle('Resolved representative subset; six disputed items remain excluded');fig.tight_layout()
        for extension in ['png','svg']:fig.savefig(output/('MAIN_RESULT.'+extension),dpi=180,metadata={'Date':None} if extension=='svg' else {'Software':'JudgeBreakPoint TASK14D'})
        plt.close(fig);figs.append(dict(id='MAIN_RESULT',source='Preserved genuine A/B assessments; consensus means explicitly not adjudication',uncertainty='Exploratory stratified subset; reference-supported and consensus-resolved items only'))
    result=dict(question='Does automatic semantic disagreement establish judge error?',finding='Disagreement flags investigation; a scientifically validated breakpoint remains unestablished.',actual_hosted_successes=617,actual_judge_evaluations=467,sheshnag_successes=100,mode='DOWNSTREAM_ANALYSIS; persisted actual similarities, no embedding recomputation or remote replay',human_validation=human['status'] if human else 'HUMAN_VALIDATION_PENDING',genuine_human_annotations=human['completed_annotations'] if human else 0,breakpoint='NOT_ESTABLISHED',groups=science['groups'],matched_CPU_GPU_speedup=bench.get('matched_CPU_GPU_speedup'),checkpoint=bench.get('checkpoint'),figures=figs)
    if human:
        better=sum(g['judge_MAE']['mean']<g['semantic_MAE']['mean'] for g in human['per_judge'].values())
        result['finding']=f"Judge MAE is lower than semantic MAE for {better}/{len(human['per_judge'])} evaluated configurations on the resolved representative subsets; no population accuracy or breakpoint is established."
        result['human_results']=human['per_judge'];result['reviewer_agreement']=human['reviewer_agreement'];result['pending_adjudication_ids']=human['pending_adjudication_ids']
    dump(output/'MAIN_RESULT.json',result);(output/'MAIN_RESULT.md').write_text('# Regenerated main result\n\n'+result['finding']+f"\n\n617 actual successful hosted completions;467 judges;100 Sheshnag successes. Genuine human annotations: {result['genuine_human_annotations']}. Human status: {result['human_validation']}. See scientific_statistics.json for family-cluster intervals and benchmark_statistics.json for real within-session observations. No new model inference was performed.\n",encoding='utf-8')
    validate_inputs(manifest)
    hashes={p.name:digest(p) for p in sorted(output.iterdir()) if p.is_file() and p.name not in {'output_manifest.json','RUN_VERIFICATION.json'}}
    dump(output/'output_manifest.json',dict(files=hashes,mode=mode,deterministic_scope='Numerical outputs and generated PNG/SVG; runtime sidecar excluded'))
    elapsed=time.perf_counter()-started;dump(output/'RUN_VERIFICATION.json',dict(status='PASS',seconds=elapsed,input_artifacts=len(manifest['files']),hosted_calls=0,embedding_recomputations=0,credentials_required=False,output_files=len(hashes),mode=mode))
    print(json.dumps(dict(status='PASS',validated_input_artifacts=len(manifest['files']),actual_hosted=617,judge_evaluations=467,primary_result=result['finding'],GPU_paired_speedup_mean=bench.get('matched_CPU_GPU_speedup',{}).get('mean'),checkpoint_paired_speedup_mean=bench.get('checkpoint',{}).get('paired_speedups',{}).get('mean'),historical_database_ratio_of_medians=bench.get('historical_deep_pagination_50000',{}).get('ratio_of_medians'),human_validation=result['human_validation'],breakpoint='NOT_ESTABLISHED',figures=len(figs),seconds=elapsed,output=str(output)),indent=2));return result
def main(argv=None):
    human_default=DOC/'HUMAN_VALIDATION/completed_analysis'
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=DOC/'reproduction_outputs');p.add_argument('--mode',choices=['quick','full'],default='quick');p.add_argument('--human-directory',type=Path,default=human_default if (human_default/'human_analysis.json').exists() else None);p.add_argument('--freeze-inputs',action='store_true');a=p.parse_args(argv)
    if a.freeze_inputs:freeze_inputs();print('Frozen artifact hashes recorded.');return 0
    reproduce(a.output,a.mode,a.human_directory);return 0
if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as exc:
        print(json.dumps(dict(status='FAIL',error=str(exc) if isinstance(exc,ContractError) else type(exc).__name__,hosted_calls=0)));raise SystemExit(2)
