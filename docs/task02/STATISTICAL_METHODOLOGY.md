# Statistical methodology

Completed evidence snapshot: 2026-11-28T12:17:54.901787+05:30 (Asia/Calcutta). Baseline commit `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`; working tree contains uncommitted prior remediation.

TASK02 only. All shown model-score distributions, crossings and fixture token/latency values are synthetic controls, not experimental LLM findings. Local analysis timings/memory are actual measurements. No API completions, dataset/model-weight downloads, CUDA retries, deployment, push or TASK03 work occurred.


The preserved evidence is C=raw cosine, J=judge score, S=(C+1)/2, D=abs(J-S), d=J-S. No clipping or score repair occurs. Validation permits 1e-9 absolute arithmetic error; analysis retains source numeric values. High gap uses strict D>delta, with no tolerance applied to threshold comparison. Defaults delta=.20/alpha=.30 are provisional, not calibrated scientific constants.

Descriptions report row count, case count, configuration/model counts, mean, median, sample standard deviation (ddof=1), min/max and P25/P75/P90/P95 via NumPy's linear quantile definition. Empty estimates are null; one-row sample standard deviation is null with a reason. Pearson uses paired observed values; Spearman uses average tied ranks. Constant/insufficient correlations are null, never converted to zero. Correlation summaries retain raw-cosine and normalized-similarity analyses separately. No unvalidated accuracy metric or significance test is invented.

Uncertainty: deterministic NumPy RNG, sorted case clusters, seed 635 by default, 95% percentile case-cluster bootstrap. A draw samples whole content-case fingerprints with replacement and retains every observation belonging to the sampled case. Sums/counts are aggregated per cluster, avoiding a B×N expanded observation matrix. The estimand remains evaluation-row-weighted mean disagreement/high-gap rate; clustering adjusts uncertainty, not the estimand. Unequal case representation should be reviewed before research interpretation. Case-content variants sharing a historical source may require a future independently specified base-case clustering scheme.

Intervals cover mean disagreement, high-gap rate and paired mean differences; other descriptives/correlations are point summaries, not asserted interval estimates. At least two cases and two repetitions are needed for an interval. Default 200 repetitions are exploratory, demos use 100 and scalability uses 20; Monte Carlo precision and inferential coverage have not been calibrated. Small groups are explicitly exploratory. Future publication protocols must justify sampling, independent labels and uncertainty settings.

Groups are partitioned by experiment/judge/embedding configuration. Explicit --allow-pooling is required for an overall summary across incompatible partitions, which remains exploratory and does not relax breakpoint compatibility. Matched candidate comparisons require shared case/content/context/reference identities within compatible partitions and collapse repeated evaluations within context before paired subtraction. The difference is A's disagreement minus B's disagreement, not accuracy improvement. Unmatched exclusions and independent-case counts are reported.

No observational gap or point-estimate crossing establishes factual error, unfairness, bias, intent, causality or a universal judge failure threshold. Affine normalization changes comparison magnitudes and interpretation; it is not calibration or a correctness probability.
