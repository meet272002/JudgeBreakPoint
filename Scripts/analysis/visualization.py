"""Headless 300-DPI PNG and SVG figures with explicit eligibility manifest."""
from pathlib import Path
import textwrap

WATERMARK='SYNTHETIC TEST DATA â€” NOT EXPERIMENTAL RESULTS'
CATALOG={
 '01_judge_raw':'Judge score versus raw cosine', '02_judge_normalized':'Judge score versus normalized similarity',
 '03_absolute_histogram':'Absolute disagreement histogram', '04_disagreement_ecdf':'Disagreement empirical CDF',
 '05_signed_distribution':'Signed disagreement distribution', '06_candidate_comparison':'Candidate disagreement comparison',
 '07_judge_configuration':'Judge configuration comparison', '08_domain':'Domain disagreement',
 '09_subreddit':'Subreddit disagreement', '10_threshold_sensitivity':'Threshold sensitivity',
 '11_candidate_high_gap':'High-gap rate by candidate configuration', '12_rubric':'Judge rubric score distributions',
 '13_correlation_matrix':'Score correlation matrix', '14_latency':'Candidate/judge latency distributions',
 '15_latency_disagreement':'Judge latency versus disagreement', '16_failure_coverage':'Provided-artifact failure and coverage',
 '17_ordered_condition':'Validated ordered-condition threshold curve', '18_matched_candidates':'Matched-case candidate disagreement difference'}


def figures(rows,tables,sensitivity,breakpoint,coverage,matched,output,synthetic=False,min_samples=5):
    import matplotlib
    matplotlib.use('Agg',force=True)
    import matplotlib.pyplot as plt
    import numpy as np
    from .grouping import partitions
    from .statistics import METRICS,correlations
    plt.rcParams.update({'figure.facecolor':'white','axes.facecolor':'white','font.size':10,
                         'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    output=Path(output)
    for ext in ('png','svg'):(output/ext).mkdir(parents=True,exist_ok=True)
    from Scripts.exploratory import MODE,result_mode
    mode=result_mode(rows)
    exploratory=mode==MODE
    manifest=[]
    partition_groups=partitions(rows)
    primary_key=sorted(partition_groups)[0]
    primary=partition_groups[primary_key]
    for name,title in CATALOG.items():
        fig,ax=plt.subplots(figsize=(8,5.4))
        reason=None;scope='first sorted compatible evaluator/experiment partition'
        subset=primary
        scope_n=len(subset);scope_cases=len({r['case_fingerprint'] for r in subset})
        if name in ('01_judge_raw','02_judge_normalized'):
            field='raw_cosine_similarity' if name=='01_judge_raw' else 'normalized_similarity'
            x=[r[field] for r in subset];y=[r['judge_score'] for r in subset]
            if len(x)>3000:
                density=ax.hexbin(x,y,gridsize=45,mincnt=1,cmap='Blues');fig.colorbar(density,ax=ax,label='Evaluation count')
            else:ax.scatter(x,y,s=14,alpha=.5,color='#31688e')
            ax.set(xlabel=field.replace('_',' '),ylabel='Judge score',xlim=(-1,1) if field=='raw_cosine_similarity' else (0,1),ylim=(0,1))
        elif name in ('03_absolute_histogram','05_signed_distribution'):
            signed=name=='05_signed_distribution'
            field='signed_disagreement' if signed else 'absolute_disagreement'
            ax.hist([r[field] for r in subset],bins=np.linspace(-1 if signed else 0,1,31),color='#31688e',edgecolor='white')
            ax.set(xlabel='Signed disagreement' if signed else 'Absolute disagreement',ylabel='Evaluation count',xlim=(-1,1) if signed else (0,1))
        elif name=='04_disagreement_ecdf':
            x=np.sort([r['absolute_disagreement'] for r in subset])
            ax.step(x,np.arange(1,len(x)+1)/len(x),where='post',color='#31688e')
            ax.set(xlabel='Absolute disagreement',ylabel='Empirical cumulative probability',xlim=(0,1),ylim=(0,1))
        elif name in ('06_candidate_comparison','07_judge_configuration','08_domain','09_subreddit','11_candidate_high_gap'):
            field={'06_candidate_comparison':'candidate_model','07_judge_configuration':'judge_configuration',
                   '08_domain':'domain','09_subreddit':'subreddit','11_candidate_high_gap':'candidate_configuration'}[name]
            data=[r for r in tables[field] if r['n_cases']>=min_samples and
                  (field not in ('domain','subreddit') or r['group'].lower() not in ('unknown','other'))]
            if name=='07_judge_configuration':
                data=[r for r in data if r['partition'][0]==primary_key[0] and r['partition'][2]==primary_key[2]]
                scope='Descriptive separate judge configurations; fixed experiment and embedding; no pooled inference'
            else:data=[r for r in data if tuple(r['partition'])==primary_key]
            if not data:reason='No eligible metadata groups with minimum independent cases.'
            elif name=='07_judge_configuration' and len(data)<2:reason='Only one judge configuration; comparison unavailable.'
            else:
                data=sorted(data,key=lambda r:(-r['n'],r['group']))[:12]
                high=name=='11_candidate_high_gap'
                vals=[r['high_gap_rate' if high else 'mean_disagreement'] for r in data]
                labels=[]
                for group in data:
                    label=group['group']
                    if field in ('judge_configuration','candidate_configuration'):
                        model_field='judge_model' if field=='judge_configuration' else 'candidate_model'
                        names=sorted({r[model_field] for r in rows if r.get(field)==label})
                        label='/'.join(names)+'\ncfg '+label[:10]
                    labels.append('\n'.join(textwrap.wrap(label,25))+f"\n(n={group['n']}; cases={group['n_cases']})")
                ax.barh(range(len(data)),vals,color='#31688e')
                for i,row in enumerate(data):
                    interval=row['uncertainty']['high_gap_rate_ci' if high else 'mean_disagreement_ci']
                    if interval:ax.plot(interval,[i,i],color='#d17a22',linewidth=2)
                ax.set(yticks=range(len(data)),yticklabels=labels,xlim=(0,1),xlabel='High-gap rate' if high else 'Mean absolute disagreement')
                fig.set_size_inches(9,max(5.4,len(data)*.65))
                scope_n=sum(r['n'] for r in data)
                scope_cases=None  # subgroup case sets can overlap; do not sum them
                scope+='; top 12 eligible groups by count if more are available (full tables retained)'
        elif name=='10_threshold_sensitivity':
            for config in sorted({r['candidate_configuration'] for r in sensitivity if tuple(r['partition'])==primary_key and r['candidate_configuration']!='ALL_WITHIN_PARTITION'}):
                data=[r for r in sensitivity if tuple(r['partition'])==primary_key and r['candidate_configuration']==config]
                ax.plot([r['threshold'] for r in data],[r['high_gap_rate'] for r in data],marker='o',label=data[0]['candidate_model']+' '+config[:6])
                if all(r['high_gap_rate_ci'] for r in data):
                    ax.fill_between([r['threshold'] for r in data],[r['high_gap_rate_ci'][0] for r in data],[r['high_gap_rate_ci'][1] for r in data],alpha=.12)
            ax.set(xlabel='Provisional disagreement threshold delta (D > delta)',ylabel='High-gap rate',xlim=(0,1),ylim=(0,1));ax.legend(fontsize=8)
        elif name=='12_rubric':
            fields=['correctness_score','relevance_score','completeness_score','grounding_score']
            found=False
            for field in fields:
                values=[r[field] for r in subset if r.get(field) is not None]
                if values:ax.hist(values,bins=np.linspace(0,1,16),histtype='step',label=f'{field} n={len(values)}');found=True
            if not found:reason='Rubric scores unavailable.'
            else:ax.set(xlabel='Rubric score',ylabel='Evaluation count',xlim=(0,1));ax.legend(fontsize=8)
        elif name=='13_correlation_matrix':
            matrix=np.full((len(METRICS),len(METRICS)),np.nan)
            for i,a in enumerate(METRICS):
                for j,b in enumerate(METRICS):matrix[i,j]=correlations([r[a] for r in subset],[r[b] for r in subset])['pearson'] or (0 if len({r[a] for r in subset})>1 and len({r[b] for r in subset})>1 else np.nan)
            im=ax.imshow(np.ma.masked_invalid(matrix),vmin=-1,vmax=1,cmap='RdBu_r');fig.colorbar(im,ax=ax,label='Pearson correlation')
            labels=[m.replace('_','\n') for m in METRICS]
            ax.set(xticks=range(len(METRICS)),yticks=range(len(METRICS)),xticklabels=labels,yticklabels=labels)
            for i in range(len(METRICS)):
                for j in range(len(METRICS)):ax.text(j,i,'undefined' if np.isnan(matrix[i,j]) else f'{matrix[i,j]:.2f}',ha='center',va='center',fontsize=8)
        elif name=='14_latency':
            found=False
            for label,field,identity in [('Candidate','candidate_latency_ms','candidate_request_fingerprint'),('Judge','judge_latency_ms','judge_request_fingerprint')]:
                unique={r[identity]:r[field] for r in rows if isinstance(r.get(field),(int,float)) and not isinstance(r.get(field),bool) and np.isfinite(r[field]) and r[field]>=0}
                if unique:ax.hist(list(unique.values()),bins=25,histtype='step',label=f'{label} n={len(unique)}');found=True
            scope='Unique request timings across supplied configurations; descriptive only'
            if not found:reason='Measured candidate/judge latency unavailable.'
            else:ax.set(xlabel='Recorded request latency (ms)',ylabel='Unique request count',xlim=(0,None));ax.legend()
        elif name=='15_latency_disagreement':
            timed=[r for r in subset if isinstance(r.get('judge_latency_ms'),(int,float)) and not isinstance(r.get('judge_latency_ms'),bool) and np.isfinite(r['judge_latency_ms']) and r['judge_latency_ms']>=0]
            if not timed:reason='No valid paired judge latency measurements.'
            else:
                if len(timed)>3000:ax.hexbin([r['judge_latency_ms'] for r in timed],[r['absolute_disagreement'] for r in timed],gridsize=45,mincnt=1,cmap='Blues')
                else:ax.scatter([r['judge_latency_ms'] for r in timed],[r['absolute_disagreement'] for r in timed],s=14,alpha=.5)
                ax.set(xlabel='Recorded judge request latency (ms)',ylabel='Absolute disagreement',xlim=(0,None),ylim=(0,1))
        elif name=='16_failure_coverage':
            scope='Supplied-artifact reconciliation only; not a planned-job success rate'
            if coverage['status']!='KNOWN':reason='Coverage denominator unavailable; successful rows cannot imply success rate.'
            else:
                labels=['Matched judge rows','Unmatched evaluation rows','Failed evaluation rows','Invalid/conflicting rows']
                values=[coverage['reconciliation']['judge']['matched_unique_rows'],coverage['missing_upstream_results'],coverage['failed_upstream_rows'],coverage['invalid_upstream_rows']]
                ax.barh(labels,values,color='#31688e');ax.set(xlabel='Rows (different populations explicitly named)',xlim=(0,None))
        elif name=='17_ordered_condition':
            if breakpoint['status'] not in ('THRESHOLD_CROSSING_OBSERVED','NO_THRESHOLD_CROSSING'):reason=breakpoint['status']
            else:
                points=breakpoint['points'];x=list(range(len(points)))
                ax.plot(x,[p['high_gap_rate'] for p in points],marker='o',color='#31688e')
                ax.fill_between(x,[p['high_gap_rate_ci'][0] for p in points],[p['high_gap_rate_ci'][1] for p in points],alpha=.15)
                ax.axhline(breakpoint['alpha'],linestyle='--',color='#d17a22',label='Provisional alpha')
                ax.set(xticks=x,xticklabels=[str(p['condition']) for p in points],xlabel=breakpoint['condition_spec']['field'],ylabel='High-gap rate',ylim=(0,1));ax.legend()
                scope='One eligible configuration partition; exploratory ordered-condition metric crossing'
        elif name=='18_matched_candidates':
            data=[r for r in matched if r['status']=='EXPLORATORY_MATCHED' and tuple(r['partition'])==primary_key][:12]
            if not data:reason='Insufficient compatible matched cases.'
            else:
                ax.barh(range(len(data)),[r['mean_difference_a_minus_b'] for r in data],color='#31688e')
                ax.axvline(0,color='black',linewidth=.8)
                for i,r in enumerate(data):
                    if r['difference_ci']:ax.plot(r['difference_ci'],[i,i],color='#d17a22')
                labels=['\n'.join(textwrap.wrap(r['candidate_a'],24))+'\nminus\n'+'\n'.join(textwrap.wrap(r['candidate_b'],24))+f"\ncases={r['n_matched_cases']}" for r in data]
                ax.set(yticks=range(len(data)),yticklabels=labels,xlabel='Matched-case mean disagreement difference',xlim=(-1,1))
                fig.set_size_inches(9,5.4)
        if reason:
            plt.close(fig);manifest.append(dict(id=name,title=title,status='SKIPPED',experiment_mode=mode,reason=reason));continue
        count_label=f'Evaluations n={scope_n}'+(f', cases={scope_cases}' if scope_cases is not None else '; case counts shown per group')
        ax.set_title('\n'.join(textwrap.wrap(title,53))+'\n'+count_label,fontsize=11)
        ax.grid(alpha=.15)
        if exploratory:fig.text(.5,.015,'EXPLORATORY - UNREVIEWED REFERENCES; NO HUMAN H LABELS',ha='center',fontsize=8,color='#a52424',weight='bold')
        if synthetic:fig.text(.5,.015,WATERMARK,ha='center',fontsize=9,color='#a52424',weight='bold')
        fig.tight_layout(rect=(0,.055,1,1))
        for ext in ('png','svg'):fig.savefig(output/ext/(name+'.'+ext),dpi=300,facecolor='white')
        plt.close(fig)
        manifest.append(dict(id=name,title=title,status='GENERATED',scope=scope,
                             png='figures/png/'+name+'.png',svg='figures/svg/'+name+'.svg',synthetic_watermark=synthetic,experiment_mode=mode,exploratory_watermark=exploratory))
    return manifest
