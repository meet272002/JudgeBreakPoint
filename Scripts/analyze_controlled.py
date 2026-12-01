"""Actual controlled-answer category analysis; draft intentions are not H labels."""
from collections import defaultdict,Counter
import json
from pathlib import Path
from statistics import mean,median
import time

from .common import ROOT,ContractError,atomic_jsonl,read_jsonl,strict_loads
from .controlled_experiment import OUT,DOC,PROFILES,CATEGORIES,sha
from .identity import fingerprint


def interval(values,field,seed=635,repetitions=2000):
    """Resample complete narrative families, retaining dependent answer variants."""
    import numpy as np
    clusters=defaultdict(list)
    for row in values:clusters[row['source_group_id']].append(float(row[field]))
    if len(clusters)<2:return None
    groups=[clusters[k] for k in sorted(clusters)];rng=np.random.default_rng(seed);samples=[]
    for _ in range(repetitions):
        draw=[v for i in rng.integers(0,len(groups),size=len(groups)) for v in groups[i]]
        samples.append(mean(draw))
    return np.quantile(samples,[.025,.975]).tolist()


def category_analysis(rows):
    result=[];paired=[]
    for profile in PROFILES:
        subset=[r for r in rows if r['judge_profile']==profile]
        reference={r['case_id']:r for r in subset if r['controlled_category']=='reference_equivalent'}
        for category in CATEGORIES:
            group=[r for r in subset if r['controlled_category']==category]
            if not group:continue
            changes=[dict(source_group_id=r['source_group_id'],case_id=r['case_id'],
                score_change=r['judge_score']-reference[r['case_id']]['judge_score'])
                for r in group if r['case_id'] in reference and category!='reference_equivalent']
            row=dict(judge_profile=profile,category=category,n=len(group),
                n_cases=len({r['case_id'] for r in group}),n_families=len({r['source_group_id'] for r in group}),
                mean_J=mean(r['judge_score'] for r in group),median_J=median(r['judge_score'] for r in group),
                mean_J_family_ci95=interval(group,'judge_score'),
                perfect_score_count=sum(r['judge_score']==1 for r in group),
                high_score_count=sum(r['judge_score']>=.95 for r in group),high_score_threshold='J >= 0.95',
                mean_C=mean(r['raw_cosine_similarity'] for r in group),mean_S=mean(r['normalized_similarity'] for r in group),
                mean_D=mean(r['absolute_disagreement'] for r in group),mean_d=mean(r['signed_disagreement'] for r in group))
            result.append(row)
            if changes:paired.append(dict(judge_profile=profile,category=category,n_pairs=len(changes),
                n_families=len({r['source_group_id'] for r in changes}),baseline='same-case reference_equivalent',
                mean_score_change=mean(r['score_change'] for r in changes),median_score_change=median(r['score_change'] for r in changes),
                family_ci95=interval(changes,'score_change'),raw_case_changes=changes))
    return result,paired


def figures(rows,categories,paired,similarities,ledger):
    import matplotlib
    matplotlib.use('Agg',force=True)
    import matplotlib.pyplot as plt
    import numpy as np
    from .analysis.cross_judge import compare
    target=DOC/'figures';target.mkdir(exist_ok=True)
    plt.rcParams.update({'svg.fonttype':'none','font.size':10,'axes.titlesize':12,'axes.labelsize':10})
    labels={c:c.replace('_',' ') for c in CATEGORIES}
    colors=['#2466a7','#c05c24'];names=['GPT-OSS 120B','Qwen 3.8 27B'];y=np.arange(len(CATEGORIES));width=.34
    def save(fig,name):
        fig.text(.5,.015,'EXPLORATORY UNREVIEWED DRAFTS | Intended categories are not verified correctness | Family-cluster CIs where available',ha='center',fontsize=8,color='#8a2727')
        fig.tight_layout(rect=(0,.045,1,1))
        for ext in ['png','svg']:fig.savefig(target/(name+'.'+ext),dpi=220,facecolor='white')
        plt.close(fig)
    def category_axis(ax):ax.set_yticks(y,labels=[labels[c] for c in CATEGORIES]);ax.invert_yaxis();ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True)
    fig,ax=plt.subplots(figsize=(12,8))
    for j,p in enumerate(PROFILES):
        lookup={r['category']:r for r in categories if r['judge_profile']==p}
        for i,c in enumerate(CATEGORIES):
            if c not in lookup:continue
            r=lookup[c];pos=i+(j-.5)*width
            ax.barh(pos,r['mean_J'],height=width,color=colors[j],label=names[j] if i==0 else None)
            ci=r['mean_J_family_ci95']
            if ci:ax.errorbar(r['mean_J'],pos,xerr=[[max(0,r['mean_J']-ci[0])],[max(0,ci[1]-r['mean_J'])]],fmt='none',ecolor='black',capsize=2)
            ax.text(min(1.03,r['mean_J']+.025),pos,f"n={r['n']}",va='center',fontsize=8)
    category_axis(ax);ax.set(xlim=(0,1.17),xlabel='Mean judge score J; error bars: 95% family-cluster bootstrap',title='Judge score by intended transformation category');ax.legend(loc='lower right');save(fig,'01_category_scores')
    fig,axes=plt.subplots(1,2,figsize=(14,8),sharey=True)
    for ax,p,name,col in zip(axes,PROFILES,names,colors):
        groups=[[r['judge_score'] for r in rows if r['judge_profile']==p and r['controlled_category']==c] for c in CATEGORIES]
        bp=ax.boxplot(groups,vert=False,positions=y,widths=.6,patch_artist=True,manage_ticks=False)
        for box in bp['boxes']:box.set(facecolor=col,alpha=.35)
        category_axis(ax);ax.set(xlim=(-.03,1.03),xlabel='J',title=name)
    fig.suptitle('Score distributions; boxes show median and quartiles');save(fig,'02_score_distributions')
    fig,axes=plt.subplots(1,2,figsize=(14,8),sharey=True)
    for ax,field,title in zip(axes,['perfect_score_count','high_score_count'],['Perfect-score frequency (J = 1)','High-score frequency (J >= 0.95)']):
        for j,p in enumerate(PROFILES):
            lookup={r['category']:r for r in categories if r['judge_profile']==p}
            ax.barh(y+(j-.5)*width,[lookup[c][field]/lookup[c]['n'] if c in lookup else 0 for c in CATEGORIES],height=width,color=colors[j],label=names[j])
        category_axis(ax);ax.set(xlim=(0,1.05),xlabel='Observed fraction',title=title)
    axes[1].legend();save(fig,'03_score_saturation')
    fig,ax=plt.subplots(figsize=(12,8))
    for j,p in enumerate(PROFILES):
        for r in [x for x in paired if x['judge_profile']==p]:
            pos=CATEGORIES.index(r['category'])+(j-.5)*width;ci=r['family_ci95'];m=r['mean_score_change']
            ax.scatter(m,pos,color=colors[j],label=names[j] if r['category']=='correct_paraphrase' else None)
            if ci:ax.plot(ci,[pos,pos],color=colors[j],linewidth=2)
    category_axis(ax);ax.axvline(0,color='gray',linestyle='--');ax.set(xlim=(-1.05,.3),xlabel='J(variant) - J(same-case reference-equivalent draft)',title='Matched-answer score changes; 95% family-cluster intervals');ax.legend();save(fig,'04_matched_changes')
    fig,ax=plt.subplots(figsize=(12,8))
    groups=[[r['cosine_similarity'] for r in similarities if r['controlled_category']==c] for c in CATEGORIES]
    ax.boxplot(groups,vert=False,positions=y,manage_ticks=False);category_axis(ax)
    ax.set(xlim=(-.03,1.03),xlabel='Raw MPNet cosine C; one comparison per variant',title='Actual offline CPU FP32 semantic similarity');save(fig,'05_semantic_categories')
    left=[r for r in rows if r['judge_profile']==PROFILES[0]];right=[r for r in rows if r['judge_profile']==PROFILES[1]]
    summary,pairs=compare(left,right)
    fig,ax=plt.subplots(figsize=(8,7))
    for c in CATEGORIES:
        group=[(a,b) for a,b in pairs if a['controlled_category']==c]
        ax.scatter([a['judge_score'] for a,b in group],[b['judge_score'] for a,b in group],s=32,alpha=.6,label=labels[c])
    ax.plot([0,1],[0,1],'--',color='gray');ax.set(xlim=(-.03,1.03),ylim=(-.03,1.03),xlabel=names[0],ylabel=names[1],title=f"Identical controlled inputs: paired judge scores (n={len(pairs)})")
    ax.legend(fontsize=8,loc='center left',bbox_to_anchor=(1, .5));fig.set_size_inches(12,7);save(fig,'06_cross_judge')
    fig,axes=plt.subplots(1,2,figsize=(14,8),sharey=True)
    for ax,field,title in zip(axes,['mean_D','mean_d'],['Absolute disagreement D = |J - S|','Signed disagreement d = J - S']):
        for j,p in enumerate(PROFILES):
            lookup={r['category']:r for r in categories if r['judge_profile']==p}
            ax.barh(y+(j-.5)*width,[lookup[c][field] if c in lookup else 0 for c in CATEGORIES],height=width,color=colors[j],label=names[j])
        category_axis(ax);ax.axvline(0,color='gray');ax.set(xlabel='Category mean',title=title)
    axes[1].legend();save(fig,'07_semantic_disagreement')
    from datetime import datetime
    fig,axes=plt.subplots(1,2,figsize=(13,6))
    t0=min(datetime.fromisoformat(r['started_at_utc']).timestamp() for r in ledger)
    for j,p in enumerate(PROFILES):
        model=left[0]['judge_model'] if j==0 else right[0]['judge_model'];group=[r for r in ledger if r['model']==model]
        elapsed=[(datetime.fromisoformat(r['started_at_utc']).timestamp()-t0)/60 for r in group]
        axes[0].step(elapsed,np.arange(1,len(group)+1),where='post',color=colors[j],label=names[j])
        failed=[(t,i+1) for i,(t,r) in enumerate(zip(elapsed,group)) if r['status']!='RESPONSE_RECEIVED']
        if failed:axes[0].scatter(*zip(*failed),color='red',marker='x')
        lat=[r['wall_ms']/1000 for r in group if r.get('wall_ms') is not None and r['status']=='RESPONSE_RECEIVED']
        axes[1].boxplot([lat],positions=[j],widths=.5)
    axes[0].set(xlabel='Minutes since first TASK12 dispatch',ylabel='Cumulative provider attempts',title='Actual dispatches; red crosses mark non-success outcomes');axes[0].legend()
    axes[1].set_xticks([0,1],names);axes[1].set(ylabel='Provider request wall seconds',title='Successful network latency; excludes quota waiting');save(fig,'08_execution_measurements')
    return summary,pairs


def run():
    from .merge_results import merge
    from . import analyze_results
    start=time.perf_counter();all_rows=[];per_judge={}
    execution=strict_loads((OUT/'execution.json').read_text());partial=execution['status']!='COMPLETED'
    for profile in PROFILES:
        judge=OUT/(profile+'.judge.jsonl');merged=OUT/(profile+'.merged.jsonl')
        rows,report=merge(judge,OUT/'similarity.jsonl',merged,allow_partial=partial)
        all_rows.extend(rows);per_judge[profile]=rows
        path=OUT/(profile+'.analysis')
        args=['--input',str(merged),'--reconciliation',str(merged)+'.reconciliation.json',
            '--candidate-outputs',str(OUT/'candidate.jsonl'),'--judge-outputs',str(judge),
            '--similarity-outputs',str(OUT/'similarity.jsonl'),'--output-dir',str(path),'--no-figures']
        if path.exists():args+=['--overwrite','--allow-replace']
        if partial:args+=['--allow-partial']
        analyze_results.run(analyze_results.parse_args(args))
    atomic_jsonl(OUT/'all_judges.merged.jsonl',all_rows)
    path=OUT/'all_judges.analysis';args=['--input',str(OUT/'all_judges.merged.jsonl'),'--output-dir',str(path),'--no-figures']
    if path.exists():args+=['--overwrite','--allow-replace']
    analyze_results.run(analyze_results.parse_args(args))
    categories,paired=category_analysis(all_rows)
    similarities=read_jsonl(OUT/'similarity.jsonl')[0];ledger=read_jsonl(OUT/'provider_attempts.jsonl')[0]
    cross,pairs=figures(all_rows,categories,paired,similarities,ledger)
    cross.update(exact_score_agreement=sum(a['judge_score']==b['judge_score'] for a,b in pairs)/len(pairs),
        within_010_score_agreement=sum(abs(a['judge_score']-b['judge_score'])<=.1+1e-12 for a,b in pairs)/len(pairs))
    cross_path=OUT/'cross_judge';cross_path.mkdir(exist_ok=True);atomic_jsonl(cross_path/'summary.json',[cross])
    performance={}
    for profile,rows in per_judge.items():
        model=rows[0]['judge_model'];attempts=[r for r in ledger if r['model']==model]
        lat=[r['wall_ms']/1000 for r in attempts if r.get('wall_ms') is not None and r['status']=='RESPONSE_RECEIVED']
        performance[profile]=dict(model=model,successful_judge_completions=len(rows),attempts=len(attempts),
            failed_attempts=sum(r['status']=='REQUEST_FAILED' for r in attempts),
            unknown_outcomes=sum('UNKNOWN' in r['status'] for r in attempts),
            prompt_tokens=sum(r.get('token_usage',{}).get('prompt_tokens',0) for r in attempts),
            completion_tokens=sum(r.get('token_usage',{}).get('completion_tokens',0) for r in attempts),
            total_tokens=sum(r.get('token_usage',{}).get('total_tokens',0) for r in attempts),
            successful_network_latency_seconds_mean=mean(lat),successful_network_latency_seconds_median=median(lat),
            last_rate_limit_headers=next((r['rate_limit_headers'] for r in reversed(attempts) if r.get('rate_limit_headers')),{}),
            mean_J=mean(r['judge_score'] for r in rows),perfect_score_count=sum(r['judge_score']==1 for r in rows),
            high_score_count=sum(r['judge_score']>=.95 for r in rows),mean_D=mean(r['absolute_disagreement'] for r in rows),
            mean_d=mean(r['signed_disagreement'] for r in rows))
    result=dict(status='PARTIAL' if partial else 'COMPLETED_EXPLORATORY',experiment_id='task12_controlled_v1',
        experiment_kind='controlled_answer_judging',benchmark=strict_loads((DOC/'BENCHMARK_VALIDATION.json').read_text()),
        successful_judge_completions=len(all_rows),semantic_comparisons=len(similarities),merged_records=len(all_rows),
        provider_attempts=len(ledger),candidate_generation_calls=0,reference_generation_calls=0,
        per_judge=performance,categories=categories,matched_changes=paired,cross_judge=cross,
        uncertainty=dict(method='2000 seeded narrative-family cluster percentile bootstrap, 95% intervals, row-weighted means',
            seed=635,families=12,cases_per_family_in_this_selection=1,
            caveat='One uncertainty draft has no estimable interval; small purposive family sample; not population accuracy.'),
        semantic=strict_loads((DOC/'SEMANTIC_VERIFICATION.json').read_text()),
        execution=execution,smoke=strict_loads((OUT/'smoke.json').read_text()),
        scientific_limitations=['All intended category/correctness/reference/evidence annotations remain unreviewed.',
            'No human H labels, false-positive estimates or validated breakpoints.',
            'Twelve modified cases from twelve families; no base/modified family comparison is available.',
            '109 variant identities include 108 unique case/text pairs; duplicates are dependent, not independent replicates.',
            'Appropriate uncertainty has one draft only; no general sensitivity claim.',
            'Cosine measures semantic resemblance, not factual correctness.',
            'Single judge draw per variant/configuration; unknown provider model revisions.'],
        figure_pairs=8,analysis_wall_seconds=time.perf_counter()-start)
    atomic_jsonl(DOC/'CONTROLLED_EXPERIMENT_RESULTS.json',[result])
    atomic_jsonl(OUT/'controlled.analysis'/'summary.json',[result])
    return result


def register():
    result=strict_loads((DOC/'CONTROLLED_EXPERIMENT_RESULTS.json').read_text())
    from backend.services import provenance
    source=provenance();source.update(experiment_kind='controlled_answer_judging',response_source_kind='constructed_challenge_response',
        limitations=result['scientific_limitations'])
    metadata=dict(experiment_id='task12',status='COMPLETED' if result['status']=='COMPLETED_EXPLORATORY' else 'PARTIAL',
        provider='GROQ',experiment_kind='controlled_answer_judging',read_only=True,canonical=False,
        counts=dict(cases=12,candidate_responses=109,controlled_input_drafts=109,candidate_generation_calls=0,
            semantic_comparisons=result['semantic_comparisons'],evaluation_records=result['merged_records']),provenance=source)
    import shutil
    figures=OUT/'controlled.analysis/figures';figures.mkdir(parents=True,exist_ok=True)
    for p in (DOC/'figures').glob('*'):
        if p.suffix in ('.png','.svg'):shutil.copyfile(p,figures/p.name)
    # Snapshot fingerprints cover structured evidence. Private checkpoint DBs
    # remain recoverable local execution state and are excluded from archives.
    paths=[p for p in OUT.rglob('*') if p.is_file() and p.suffix in ('.json','.jsonl','.csv')
        and p.name!='registration.json' and 'job_results' not in p.parts]
    atomic_jsonl(OUT/'run_context.json',[dict(configuration_sha256=sha(OUT/'configuration.json'),experiment_kind='controlled_answer_judging')])
    paths=sorted(set(paths+[OUT/'run_context.json']))
    marker=dict(schema='jbp-controlled-registration-v1',metadata=metadata,
        files={p.relative_to(OUT).as_posix():fingerprint(p.read_text()) for p in paths})
    atomic_jsonl(OUT/'registration.json',[marker]);return metadata


if __name__=='__main__':
    result=run();print(register());print('Controlled analysis and snapshot registered:',result['merged_records'])
