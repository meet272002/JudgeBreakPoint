# JudgeBreakPoint analysis report

## 1. Experiment identification

SYNTHETIC TEST DATA — NOT EXPERIMENTAL RESULTS

Analysis ID: `f621dce61f294aef98727026f09f01aa`. Status: COMPLETED.

## 2. Input provenance

Input hashes, source-code hashes, dependency versions, seed and configuration are recorded in manifest.json. Original inputs are unchanged.

## 3. Dataset and evaluation coverage

Coverage: KNOWN; complete supplied-artifact coverage: True. Planned workload denominator is not inferred from merged successes. See coverage_summary.json.

## 4. Model and evaluator configurations

Statistics are partitioned by experiment, judge configuration and embedding configuration. Request identity and evaluator configuration identity are different. Unknown revisions and incomplete recorded configuration remain limitations.

## 5. Summary statistics

Included evaluations: 80; independent case clusters: 40. See summary.json and tables/. Descriptive statistics use evaluation rows; uncertainty resamples entire cases.

## 6. Agreement and disagreement

C is raw cosine; J is original judge score; S=(C+1)/2; D=|J-S|; d=J-S. Affine normalization aligns ranges but is not calibration. Semantic similarity is not factual correctness.

## 7. Group comparisons

Per-group sample/case counts, uncertainty and metadata warnings are in tables/. Matched comparisons use shared case/context/reference identities and compatible evaluators. Differences concern disagreement, not accuracy.

## 8. Statistical uncertainty

Seeded 95% percentile bootstrap resamples case clusters, retaining all within-case evaluations. Correlations for constant/insufficient samples are null with reasons. Intervals are exploratory; clustered rows are not treated as independent.

## 9. Threshold sensitivity

High gap uses strict D > delta. Defaults delta=.20 and alpha=.30 are provisional and unvalidated. Sensitivity curves are not a threshold-selection justification.

## 10. Anomaly review

48 top-ranked high-gap records exported for independent review. No narrative, private answer, or judge rationale is printed in the default report. Above/below-semantic labels are not false-positive/false-negative labels.

## 11. Breakpoint eligibility

Outcome: THRESHOLD_CROSSING_OBSERVED. Reason: Observed point-estimate rule; interval uncertainty is reported, not used as an unapproved crossing rule.. A point-estimate crossing is exploratory and never establishes a judge-reliability breakpoint without independent correctness validation.

## 12. Operational performance

performance_summary.json separates observed jobs, retries, token usage and measured latency scopes. Throughput requires an explicit valid wall-clock execution window. Amortized embedding time is not exact request latency. Missing measurements and pricing remain unavailable.

## 13. Failure accounting

validation_summary.json partitions invalid/exact/conflicting/unique/included/excluded observations. coverage_summary.json records supplied reconciliation. Failed upstream jobs remain visible; missing coverage is unknown, not zero.

## 14. Research limitations

Generated references may be wrong; default reference generator and judge share a model. Placeholder difficulty/reasoning metadata cannot support an ordinal breakpoint. Model revisions may be unknown. No universal breaking point, model accuracy, causal effect, remote throughput or completed 50,000-completion experiment is established.

## 15. Reproducibility

This output includes 17 generated figure pairs and 1 explicitly skipped figure types. All synthetic images carry a visible watermark. No external model or dataset was downloaded by analysis.
