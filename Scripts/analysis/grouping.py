"""Compatible evaluator partitions, cautious metadata groups and paired contrasts."""
from collections import defaultdict
from .statistics import summarize, describe, cluster_intervals

GROUP_FIELDS = ('candidate_model','candidate_configuration','judge_model','judge_configuration',
                'embedding_model','domain','subreddit','reasoning_type','difficulty','response_length_category',
                'reference_model','same_model_as_candidate','same_model_as_reference_generator','same_family')


def partition_key(row):
    return (row.get('experiment_id') or 'UNKNOWN',row['judge_configuration'],row['embedding_configuration_id'])


def partitions(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[partition_key(row)].append(row)
    return groups


def groups(rows,delta,min_samples,repetitions,seed):
    tables = {field:[] for field in GROUP_FIELDS}
    for partition, subset in sorted(partitions(rows).items()):
        for field in GROUP_FIELDS:
            buckets = defaultdict(list)
            for row in subset:
                value = row.get(field)
                # Family relationships require explicit metadata, never model-name heuristics.
                if field=='same_family':
                    cf,jf = row.get('candidate_model_family'),row.get('judge_model_family')
                    value = cf==jf if cf and jf else None
                if value is None or value=='':
                    continue
                if not isinstance(value,(str,int,float,bool)):
                    continue
                buckets[str(value)].append(row)
            for label, observations in sorted(buckets.items()):
                stats = summarize(observations,delta,repetitions,seed)
                warnings=[]
                if not all(r.get('judge_prompt_sha256') and r.get('candidate_prompt_sha256') and isinstance(r.get('embedding_configuration'),dict) for r in observations):
                    warnings.append('CONFIGURATION_PROVENANCE_INCOMPLETE: grouping uses recorded merged settings only')
                if stats['n_cases']<min_samples:
                    warnings.append('INSUFFICIENT_CASES: exploratory only')
                if field in ('difficulty','reasoning_type'):
                    if len(buckets)<2 or label.lower() in ('1','general_reasoning','other','unknown'):
                        warnings.append('CONSTANT_OR_PLACEHOLDER_LABEL: unsupported scientific comparison')
                    if not all(r.get('labels_validated') is True for r in observations):
                        warnings.append('UNVALIDATED_LABELS: exploratory only')
                if label.lower() in ('other','unknown','none'):
                    warnings.append('UNKNOWN_OR_PLACEHOLDER_METADATA')
                tables[field].append(dict(partition=list(partition),group=label,
                    n=stats['n_evaluations'],n_cases=stats['n_cases'],
                    mean_judge=stats['metrics']['judge_score']['mean'],mean_raw_cosine=stats['metrics']['raw_cosine_similarity']['mean'],
                    mean_normalized_similarity=stats['metrics']['normalized_similarity']['mean'],
                    mean_disagreement=stats['metrics']['absolute_disagreement']['mean'],median_disagreement=stats['metrics']['absolute_disagreement']['median'],
                    p95_disagreement=stats['metrics']['absolute_disagreement']['p95'],
                    mean_signed_disagreement=stats['metrics']['signed_disagreement']['mean'],
                    high_gap_rate=stats['high_disagreement']['rate'],uncertainty=stats['uncertainty'],warnings=warnings))
    return tables


def matched_comparisons(rows,min_samples=5,repetitions=200,seed=635):
    from itertools import combinations
    results=[]
    for partition, subset in sorted(partitions(rows).items()):
        candidates=defaultdict(lambda:defaultdict(list))
        for row in subset:
            case=(row['case_fingerprint'],row['context_fingerprint'],row['reference_answer_sha256'])
            candidates[(row['candidate_model'],row['candidate_configuration'])][case].append(row['absolute_disagreement'])
        for a,b in combinations(sorted(candidates),2):
            shared=sorted(set(candidates[a]) & set(candidates[b]))
            differences=[sum(candidates[a][c])/len(candidates[a][c])-sum(candidates[b][c])/len(candidates[b][c]) for c in shared]
            # Collapse repeated evaluations within the same case/context first.
            pseudo=[dict(case_fingerprint=c[0],absolute_disagreement=d) for c,d in zip(shared,differences)]
            n_cases=len({c[0] for c in shared})
            results.append(dict(partition=list(partition),candidate_a=a[0],configuration_a=a[1],candidate_b=b[0],configuration_b=b[1],
                n_matched_contexts=len(shared),n_matched_cases=n_cases,
                excluded_contexts_a=len(set(candidates[a])-set(shared)),excluded_contexts_b=len(set(candidates[b])-set(shared)),
                mean_difference_a_minus_b=describe(differences)['mean'],
                difference_ci=cluster_intervals(pseudo,0,repetitions,seed)['mean_disagreement_ci'],
                status='EXPLORATORY_MATCHED' if n_cases>=min_samples else 'INSUFFICIENT_DATA',
                interpretation='Difference in disagreement, not a difference in correctness.'))
    return results
