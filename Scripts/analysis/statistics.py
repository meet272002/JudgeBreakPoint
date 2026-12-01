"""Descriptive statistics and bounded-memory case-cluster percentile bootstrap."""
from collections import defaultdict

METRICS = ('judge_score','raw_cosine_similarity','normalized_similarity','absolute_disagreement','signed_disagreement')


def describe(values):
    import numpy as np
    a = np.asarray(values,dtype=float)
    n = len(a)
    if not n:
        return dict(n=0,mean=None,median=None,std=None,min=None,max=None,p25=None,p75=None,p90=None,p95=None,
                    unavailable_reason='no observations')
    q = np.quantile(a,[.25,.75,.9,.95],method='linear')
    return dict(n=n,mean=float(a.mean()),median=float(np.median(a)),std=float(a.std(ddof=1)) if n>1 else None,
                min=float(a.min()),max=float(a.max()),p25=float(q[0]),p75=float(q[1]),p90=float(q[2]),p95=float(q[3]),
                std_unavailable_reason='sample standard deviation needs at least two rows' if n<2 else None)


def correlations(x,y):
    import numpy as np
    from scipy.stats import rankdata
    n = len(x)
    reason = 'at least two paired rows required' if n<2 else 'constant scores' if len(set(x))<2 or len(set(y))<2 else None
    if reason:
        return dict(n=n,pearson=None,spearman=None,unavailable_reason=reason)
    return dict(n=n,pearson=float(np.corrcoef(x,y)[0,1]),
                spearman=float(np.corrcoef(rankdata(x),rankdata(y))[0,1]),unavailable_reason=None)


def cluster_intervals(rows,delta,repetitions=200,seed=635):
    import numpy as np
    clusters = defaultdict(lambda:[0.,0,0])
    for row in rows:
        values = clusters[row['case_fingerprint']]
        values[0] += row['absolute_disagreement']
        values[1] += row['absolute_disagreement']>delta
        values[2] += 1
    n = len(clusters)
    result = dict(n_rows=len(rows),n_cases=n,repetitions=repetitions,seed=seed,
                  method='case-cluster percentile bootstrap; row-weighted estimand; 95% CI',
                  mean_disagreement_ci=None,high_gap_rate_ci=None)
    if n<2 or repetitions<2:
        return dict(result,unavailable_reason='at least two cases and two bootstrap repetitions required')
    a = np.array([clusters[key] for key in sorted(clusters)],dtype=float)
    rng = np.random.default_rng(seed)
    means=[];rates=[]
    # A single draw at a time avoids B x N observation expansion.
    for _ in range(repetitions):
        draw = a[rng.integers(0,n,size=n)].sum(axis=0)
        means.append(draw[0]/draw[2]);rates.append(draw[1]/draw[2])
    return dict(result,mean_disagreement_ci=np.quantile(means,[.025,.975]).tolist(),
                high_gap_rate_ci=np.quantile(rates,[.025,.975]).tolist(),unavailable_reason=None)


def summarize(rows,delta=.2,repetitions=200,seed=635):
    result = dict(n_evaluations=len(rows),n_cases=len({r['case_fingerprint'] for r in rows}),
                  candidate_count=len({r['candidate_model'] for r in rows}),
                  judge_configuration_count=len({r['judge_configuration'] for r in rows}),
                  embedding_configuration_count=len({r['embedding_configuration_id'] for r in rows}),
                  metrics={key:describe([r[key] for r in rows]) for key in METRICS},
                  high_disagreement=dict(n=len(rows),count=sum(r['absolute_disagreement']>delta for r in rows),
                      rate=sum(r['absolute_disagreement']>delta for r in rows)/len(rows) if rows else None,
                      threshold=delta,inequality='D > delta',provisional=True),
                  direction_counts={key:sum(r['disagreement_direction']==key for r in rows) for key in
                                    ('judge_above_semantic','judge_below_semantic','aligned')})
    result['uncertainty'] = cluster_intervals(rows,delta,repetitions,seed)
    categories={
        'high_judge_above_semantic':[r for r in rows if r['absolute_disagreement']>delta and r['signed_disagreement']>0],
        'high_judge_below_semantic':[r for r in rows if r['absolute_disagreement']>delta and r['signed_disagreement']<0],
        'within_disagreement_tolerance':[r for r in rows if r['absolute_disagreement']<=delta],
        'high_gap_aligned_numeric_edge':[r for r in rows if r['absolute_disagreement']>delta and r['signed_disagreement']==0]}
    result['agreement_categories']={key:dict(n_evaluations=len(values),n_cases=len({r['case_fingerprint'] for r in values}))
                                    for key,values in categories.items()}
    result['correlations'] = {kind:correlations([r['judge_score'] for r in rows],[r[field] for r in rows])
                              for kind,field in [('judge_vs_raw_cosine','raw_cosine_similarity'),('judge_vs_normalized','normalized_similarity')]}
    return result
