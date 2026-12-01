import pytest
from Scripts.analysis.statistics import describe,correlations,cluster_intervals,summarize
from Scripts.analysis.validation import validate_rows
from Scripts.analysis.grouping import groups,matched_comparisons,partitions
from Scripts.analysis.agreement import anomalies,threshold_sensitivity
from tests.fixtures.synthetic.generate import rows


def observations(n=40,multiple=False):return validate_rows(rows(n,multiple_evaluators=multiple),synthetic=True)[0]


def test_summary_quantiles_and_sample_std():
    s=describe([0,1,2,3])
    assert s['mean']==s['median']==1.5 and s['p25']==.75 and s['p75']==2.25
    assert s['p90']==pytest.approx(2.7) and s['p95']==pytest.approx(2.85)
    assert s['std']==pytest.approx((5/3)**.5) and s['n']==4


def test_small_sample_and_constant_correlations_are_null():
    assert describe([])['mean'] is None and describe([1])['std'] is None
    assert correlations([1],[2])['pearson'] is None
    assert correlations([1,1,1],[1,2,3])['spearman'] is None


def test_known_pearson_spearman():
    s=correlations([1,2,3],[3,2,1])
    assert s['pearson']==pytest.approx(-1) and s['spearman']==pytest.approx(-1)


def test_threshold_strict_boundary_and_signed_gap():
    obs=observations(2)
    obs[0]['absolute_disagreement']=.25;obs[1]['absolute_disagreement']=.5
    sensitivity=threshold_sensitivity(obs,[.25],20,42)
    total=next(r for r in sensitivity if r['candidate_configuration']=='ALL_WITHIN_PARTITION')
    assert total['qualifying_evaluations']==1 and total['high_gap_rate']==.5
    summary=summarize(obs,.25,20,42)
    assert summary['metrics']['signed_disagreement']['n']==2
    assert summary['agreement_categories']['within_disagreement_tolerance']['n_evaluations']==1
    assert sum(v['n_evaluations'] for v in summary['agreement_categories'].values())==2


def test_seeded_bootstrap_reproducible():
    obs=observations()
    assert cluster_intervals(obs,.2,100,5)==cluster_intervals(obs,.2,100,5)


def test_cluster_resampling_preserves_shared_case_dependence():
    a=[dict(case_fingerprint='SYNTHETIC_A',absolute_disagreement=0),dict(case_fingerprint='SYNTHETIC_B',absolute_disagreement=1)]
    repeated=[dict(r) for r in a for _ in range(40)]
    original=cluster_intervals(a,.2,100,5);rep=cluster_intervals(repeated,.2,100,5)
    assert rep['n_cases']==2 and rep['n_rows']==80
    assert rep['mean_disagreement_ci']==original['mean_disagreement_ci']
    assert rep['high_gap_rate_ci']==original['high_gap_rate_ci']


def test_group_counts_and_placeholder_warning():
    obs=observations()
    tables=groups(obs,.2,3,10,1)
    assert sum(r['n'] for r in tables['candidate_model'])==40
    assert any('PLACEHOLDER' in w for r in tables['difficulty'] for w in r['warnings'])


def test_unvalidated_family_is_not_guessed():
    obs=observations()
    for r in obs:r.pop('candidate_model_family');r.pop('judge_model_family')
    assert groups(obs,.2,3,0,1)['same_family']==[]


def test_compatible_partitions_and_matched_exclusions():
    obs=observations(160,True)
    assert len(partitions(obs))>1
    subset=observations(40)
    result=matched_comparisons(subset[:-1],3,20,1)[0]
    assert result['n_matched_cases']==19 and result['excluded_contexts_a']+result['excluded_contexts_b']==1
    assert result['mean_difference_a_minus_b'] is not None


def test_anomaly_ranking_top_k_and_privacy():
    records=anomalies(observations(),.2,3)
    assert len(records)==3 and records[0]['absolute_disagreement']>=records[-1]['absolute_disagreement']
    assert all(r['independent_human_review_status']=='NOT_REVIEWED' for r in records)
    assert not any('narrative' in r for r in records)
