"""Anomaly triage and threshold sensitivity, never correctness labels."""
from .grouping import partitions
from .statistics import cluster_intervals

DEFAULT_THRESHOLDS=(.05,.10,.15,.20,.25,.30,.40,.50)
ANOMALY_FIELDS=('case_id','case_fingerprint','context_fingerprint','candidate_model','candidate_configuration',
                'judge_model','judge_configuration','embedding_model','embedding_configuration_id',
                'candidate_request_fingerprint','judge_request_fingerprint','similarity_request_fingerprint',
                'candidate_response_sha256','reference_answer_sha256','judge_score','raw_cosine_similarity',
                'normalized_similarity','absolute_disagreement','signed_disagreement','disagreement_direction',
                'reference_model','reference_prompt_version','experiment_id','synthetic')


def anomalies(rows,delta=.2,top_k=50):
    ordered=sorted((r for r in rows if r['absolute_disagreement']>delta),
                   key=lambda r:(-r['absolute_disagreement'],r['case_fingerprint'],r['candidate_model'],r['judge_request_fingerprint']))
    return [dict({key:row.get(key) for key in ANOMALY_FIELDS},
                 independent_human_review_status=row.get('independent_human_review_status','NOT_REVIEWED'),
                 review_category='judge_above_semantic' if row['signed_disagreement']>0 else 'judge_below_semantic' if row['signed_disagreement']<0 else 'aligned_numeric_edge')
            for row in ordered[:top_k]]


def threshold_sensitivity(rows,thresholds=DEFAULT_THRESHOLDS,repetitions=200,seed=635):
    results=[]
    for partition, observations in sorted(partitions(rows).items()):
        # Overall within each compatible evaluator partition, plus candidate strata.
        candidates=[None]+sorted({r['candidate_configuration'] for r in observations})
        for candidate in candidates:
            subset=[r for r in observations if candidate is None or r['candidate_configuration']==candidate]
            for delta in sorted(set(thresholds)):
                qualifying=[r for r in subset if r['absolute_disagreement']>delta]
                results.append(dict(partition=list(partition),candidate_configuration=candidate or 'ALL_WITHIN_PARTITION',
                    candidate_model=subset[0]['candidate_model'] if candidate else 'ALL_WITHIN_PARTITION',
                    threshold=delta,inequality='D > delta',n=len(subset),n_cases=len({r['case_fingerprint'] for r in subset}),
                    qualifying_evaluations=len(qualifying),qualifying_cases=len({r['case_fingerprint'] for r in qualifying}),
                    high_gap_rate=len(qualifying)/len(subset),
                    high_gap_rate_ci=cluster_intervals(subset,delta,repetitions,seed)['high_gap_rate_ci']))
    return results
