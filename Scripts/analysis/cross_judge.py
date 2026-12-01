"""Paired descriptive comparison on identical actual candidate responses."""
import json
from pathlib import Path
from statistics import mean
from Scripts.common import ContractError,read_jsonl


def compare(left,right):
    def index(rows):
        result={}
        for r in rows:
            key=tuple(r[k] for k in ('case_fingerprint','candidate_request_fingerprint','candidate_response_sha256','reference_answer_sha256','similarity_request_fingerprint'))
            if key in result:raise ContractError('duplicate paired judge observation')
            result[key]=r
        return result
    a=index(left);b=index(right);keys=sorted(a.keys()&b.keys())
    if not keys:raise ContractError('no identical responses available for judge comparison')
    from scipy.stats import pearsonr,spearmanr
    x=[a[k]['judge_score'] for k in keys];y=[b[k]['judge_score'] for k in keys]
    varied=len(set(x))>1 and len(set(y))>1 and len(x)>2
    return dict(experiment_mode='EXPLORATORY_UNREVIEWED',human_H_labels='UNAVAILABLE',interpretation='Paired descriptive agreement, not independently verified correctness.',n_matched_responses=len(keys),n_matched_cases=len({a[k]['case_fingerprint'] for k in keys}),unmatched_left=len(a)-len(keys),unmatched_right=len(b)-len(keys),
        mean_score_left=mean(x),mean_score_right=mean(y),mean_signed_score_right_minus_left=mean(v-u for u,v in zip(x,y)),mean_absolute_score_difference=mean(abs(v-u) for u,v in zip(x,y)),
        pearson=float(pearsonr(x,y).statistic) if varied else None,spearman=float(spearmanr(x,y).statistic) if varied else None,
        provisional_high_gap_binary_agreement=mean((a[k]['absolute_disagreement']>.2)==(b[k]['absolute_disagreement']>.2) for k in keys),
        judges=[dict(model=rows[0]['judge_model'],n=len(rows),mean_J=mean(r['judge_score'] for r in rows),mean_C=mean(r['raw_cosine_similarity'] for r in rows),mean_S=mean(r['normalized_similarity'] for r in rows),mean_D=mean(r['absolute_disagreement'] for r in rows),mean_d=mean(r['signed_disagreement'] for r in rows),high_gap_rate=sum(r['absolute_disagreement']>.2 for r in rows)/len(rows),score_at_least_095_rate=sum(r['judge_score']>=.95 for r in rows)/len(rows),score_exactly_one_rate=sum(r['judge_score']==1 for r in rows)/len(rows),same_model_as_candidate=sum(r.get('same_model_as_candidate') is True for r in rows)) for rows in (left,right)]),[(a[k],b[k]) for k in keys]


def run(run_dir):
    root=Path(run_dir);output=root/'cross_judge';output.mkdir(exist_ok=True)
    left=read_jsonl(root/'gpt_oss_baseline_bounded.merged.jsonl')[0];right=read_jsonl(root/'qwen_independent_proposed.merged.jsonl')[0]
    summary,pairs=compare(left,right)
    import matplotlib
    matplotlib.use('Agg',force=True)
    import matplotlib.pyplot as plt
    plt.rcParams['svg.fonttype']='none'
    fig,axes=plt.subplots(1,2,figsize=(12,5.5))
    for ax,field,title in zip(axes,('judge_score','absolute_disagreement'),('Paired judge scores','Paired absolute disagreement')):
        ax.scatter([a[field] for a,b in pairs],[b[field] for a,b in pairs],alpha=.5,s=20)
        ax.plot([0,1],[0,1],'--',color='gray',linewidth=1)
        ax.set(xlim=(0,1.02),ylim=(0,1.02),xlabel='GPT-OSS 120B',ylabel='Qwen 3.8 27B',title=title);ax.grid(alpha=.15)
    fig.suptitle(f"Identical responses n={len(pairs)}, cases={summary['n_matched_cases']}")
    fig.text(.5,.025,'EXPLORATORY - UNREVIEWED REFERENCES; NO HUMAN H LABELS',ha='center',color='#a52424',weight='bold',fontsize=9)
    fig.tight_layout(rect=(0,.075,1,.95))
    for ext in ('png','svg'):fig.savefig(output/('paired_judges.'+ext),dpi=300,facecolor='white')
    plt.close(fig)
    summary['figure']=dict(status='GENERATED',experiment_mode='EXPLORATORY_UNREVIEWED',png='paired_judges.png',svg='paired_judges.svg')
    (output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary
