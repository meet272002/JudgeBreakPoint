# Breakpoint methodology

Completed evidence snapshot: 2026-11-28T12:17:54.901787+05:30 (Asia/Calcutta). Baseline commit `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`; working tree contains uncommitted prior remediation.

TASK02 only. All shown model-score distributions, crossings and fixture token/latency values are synthetic controls, not experimental LLM findings. Local analysis timings/memory are actual measurements. No API completions, dataset/model-weight downloads, CUDA retries, deployment, push or TASK03 work occurred.


For documented ordered condition k, R_delta(k) is the evaluation fraction D>delta. The exploratory candidate crossing is the first ordered eligible point with R_delta(k)>=alpha. Defaults .20/.30 are configurable and provisional. This is the given point-estimate rule; confidence intervals are displayed and not silently substituted for a different crossing rule.

Eligibility requires a condition JSON with field/order/definition and validated labels, or explicitly synthetic labels in synthetic mode; at least two unique ordered labels; all observed labels in that order; one compatible evaluator/experiment partition; known complete supplied-artifact coverage; minimum independent cases at every ordered point; and available case-cluster uncertainty. Missing ordered groups or inadequate samples produce INSUFFICIENT_DATA. Domain/subreddit are categorically unordered. Constant historical difficulty/reasoning placeholders produce UNVALIDATED_CONDITION_LABELS. Coverage of supplied inputs is not proof of completion of the full proposed experiment.

Supported outcomes: THRESHOLD_CROSSING_OBSERVED, NO_THRESHOLD_CROSSING, INSUFFICIENT_DATA, INVALID_CONDITION_LABELS, UNVALIDATED_CONDITION_LABELS and INCOMPATIBLE_EVALUATOR_CONFIGURATIONS. Metadata validation here is an explicit supplied attestation or synthetic control; it is not independent correctness validation.

The ordered synthetic control produces R=.20 at condition 1 and R=1 at condition 2, hence crossing=2 at alpha=.30. The separately constructed no-crossing control is tested. These are mathematical controls, not observations about any LLM. The multi-evaluator demo correctly refuses a crossing calculation. No genuine reliability breakpoint is reported; independent source/reference/correctness validation remains TASK03/TASK04 work.
