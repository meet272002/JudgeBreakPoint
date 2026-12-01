"""Eligibility-gated exploratory metric crossing for an explicitly ordered condition."""
from .grouping import partitions
from .statistics import cluster_intervals


def evaluate(rows,coverage,spec=None,delta=.2,alpha=.3,min_samples=5,repetitions=200,seed=635,synthetic=False):
    result=dict(status='UNVALIDATED_CONDITION_LABELS',delta=delta,alpha=alpha,
                high_gap_inequality='D > delta',crossing_inequality='R_delta(k) >= alpha',
                provisional_parameters=True,condition_spec=spec,points=[],crossing=None,
                interpretation='Exploratory metric threshold crossing; never an independently validated judge failure.')
    from Scripts.exploratory import MODE
    if any(r.get('experiment_mode')==MODE for r in rows):
        return dict(result,status='EXPLORATORY_UNREVIEWED_INELIGIBLE',reason='Unreviewed authored references and unavailable H labels cannot support validated breakpoint claims.')
    if not spec:
        return dict(result,reason='No documented ordered condition supplied.')
    field=spec.get('field');order=spec.get('order',[])
    if field in ('domain','subreddit','reasoning_type','reviewed_reasoning_type','proposed_reasoning_type') or not isinstance(field,str) or not isinstance(order,list) or len(order)<2:
        return dict(result,status='INVALID_CONDITION_LABELS',reason='Condition must be meaningfully ordered, not domain/subreddit.')
    if any(not isinstance(x,(str,int,float)) or isinstance(x,bool) for x in order) or len({str(x) for x in order})!=len(order):
        return dict(result,status='INVALID_CONDITION_LABELS',reason='Ordering is ambiguous or duplicated.')
    if not spec.get('definition') or not (spec.get('validated') is True or synthetic and spec.get('synthetic') is True):
        return dict(result,reason='Documented validated labels or explicitly synthetic labels required.')
    if not synthetic:
        from Scripts.dataset.eligibility import verify_ordered_evidence
        if not verify_ordered_evidence(rows,spec):
            return dict(result,reason='Hash-bound real manifest, independent reviews and approved versioned condition ordering required; Boolean alone is insufficient.')
    elif spec.get('synthetic') is not True:
        return dict(result,reason='Synthetic conditions require explicit synthetic provenance.')
    observed={str(r.get(field)) for r in rows}
    if field in ('difficulty','reasoning_type') and (len(observed)<2 or observed<= {'1','general_reasoning','None','unknown'}):
        return dict(result,status='UNVALIDATED_CONDITION_LABELS',reason='Constant/placeholder labels cannot establish a breakpoint.')
    if not observed<=set(map(str,order)):
        return dict(result,status='INVALID_CONDITION_LABELS',reason='Observed labels not in documented ordering.')
    if len(partitions(rows))!=1:
        return dict(result,status='INCOMPATIBLE_EVALUATOR_CONFIGURATIONS',reason='Select one compatible evaluator/experiment partition.')
    if coverage.get('status')!='KNOWN' or coverage.get('complete') is not True:
        return dict(result,status='INSUFFICIENT_DATA',reason='Known complete supplied-artifact coverage required; planned experiment coverage remains separate.')
    points=[]
    for value in order:
        subset=[r for r in rows if str(r.get(field))==str(value)]
        n_cases=len({r['case_fingerprint'] for r in subset})
        ci=cluster_intervals(subset,delta,repetitions,seed)
        rate=sum(r['absolute_disagreement']>delta for r in subset)/len(subset) if subset else None
        points.append(dict(condition=value,n=len(subset),n_cases=n_cases,high_gap_rate=rate,
                           high_gap_rate_ci=ci['high_gap_rate_ci'],eligible=n_cases>=min_samples and ci['high_gap_rate_ci'] is not None))
    result['points']=points
    if any(not p['eligible'] for p in points):
        return dict(result,status='INSUFFICIENT_DATA',reason='Every ordered condition requires minimum independent cases and an uncertainty interval.')
    crossing=next((p['condition'] for p in points if p['high_gap_rate']>=alpha),None)
    return dict(result,status='THRESHOLD_CROSSING_OBSERVED' if crossing is not None else 'NO_THRESHOLD_CROSSING',crossing=crossing,
                reason='Observed point-estimate rule; interval uncertainty is reported, not used as an unapproved crossing rule.')
