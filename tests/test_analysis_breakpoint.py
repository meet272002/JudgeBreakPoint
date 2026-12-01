from copy import deepcopy
from Scripts.analysis.breakpoint import evaluate
from Scripts.analysis.validation import validate_rows,coverage_summary
from tests.fixtures.synthetic.generate import rows,reconciliation,CONDITION_SPEC


def fixture(crossing=True,multiple=False):
    return validate_rows(rows(80,crossing,multiple),synthetic=True)[0],coverage_summary(reconciliation(80),80)


def test_synthetic_positive_crossing():
    obs,cov=fixture()
    result=evaluate(obs,cov,CONDITION_SPEC,min_samples=5,repetitions=30,synthetic=True)
    assert result['status']=='THRESHOLD_CROSSING_OBSERVED' and result['crossing']==2
    assert 'never' in result['interpretation']


def test_synthetic_no_crossing():
    obs,cov=fixture(False)
    assert evaluate(obs,cov,CONDITION_SPEC,min_samples=5,repetitions=30,synthetic=True)['status']=='NO_THRESHOLD_CROSSING'


def test_no_coverage_blocks_breakpoint():
    obs,_=fixture()
    assert evaluate(obs,coverage_summary(None,80),CONDITION_SPEC,repetitions=20,synthetic=True)['status']=='INSUFFICIENT_DATA'


def test_unordered_or_ambiguous_conditions_invalid():
    obs,cov=fixture()
    for spec in [dict(CONDITION_SPEC,field='domain'),dict(CONDITION_SPEC,order=[1,1]),dict(CONDITION_SPEC,order=[1])]:
        assert evaluate(obs,cov,spec,synthetic=True)['status']=='INVALID_CONDITION_LABELS'


def test_placeholder_difficulty_is_not_a_breakpoint():
    obs,cov=fixture()
    assert evaluate(obs,cov,dict(CONDITION_SPEC,field='difficulty'),synthetic=True)['status']=='UNVALIDATED_CONDITION_LABELS'


def test_unvalidated_experimental_labels_block():
    obs,cov=fixture()
    assert evaluate(obs,cov,CONDITION_SPEC,synthetic=False)['status']=='UNVALIDATED_CONDITION_LABELS'


def test_small_groups_and_no_uncertainty_block():
    obs,cov=fixture()
    assert evaluate(obs,cov,CONDITION_SPEC,min_samples=100,repetitions=20,synthetic=True)['status']=='INSUFFICIENT_DATA'
    assert evaluate(obs,cov,CONDITION_SPEC,repetitions=0,synthetic=True)['status']=='INSUFFICIENT_DATA'


def test_incompatible_evaluators_block():
    obs,cov=fixture(multiple=True)
    assert evaluate(obs,cov,CONDITION_SPEC,synthetic=True)['status']=='INCOMPATIBLE_EVALUATOR_CONFIGURATIONS'
