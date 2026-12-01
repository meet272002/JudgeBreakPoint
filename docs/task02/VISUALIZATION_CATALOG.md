# Visualization catalog

Completed evidence snapshot: 2026-11-28T12:17:54.901787+05:30 (Asia/Calcutta). Baseline commit `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`; working tree contains uncommitted prior remediation.

TASK02 only. All shown model-score distributions, crossings and fixture token/latency values are synthetic controls, not experimental LLM findings. Local analysis timings/memory are actual measurements. No API completions, dataset/model-weight downloads, CUDA retries, deployment, push or TASK03 work occurred.

| ID | Figure | Multi-evaluator synthetic demo | Ordered synthetic demo |
| --- | --- | --- | --- |
| 01_judge_raw | Judge score versus raw cosine | GENERATED | GENERATED |
| 02_judge_normalized | Judge score versus normalized similarity | GENERATED | GENERATED |
| 03_absolute_histogram | Absolute disagreement histogram | GENERATED | GENERATED |
| 04_disagreement_ecdf | Disagreement empirical CDF | GENERATED | GENERATED |
| 05_signed_distribution | Signed disagreement distribution | GENERATED | GENERATED |
| 06_candidate_comparison | Candidate disagreement comparison | GENERATED | GENERATED |
| 07_judge_configuration | Judge configuration comparison | GENERATED | SKIPPED: Only one judge configuration; comparison unavailable. |
| 08_domain | Domain disagreement | GENERATED | GENERATED |
| 09_subreddit | Subreddit disagreement | GENERATED | GENERATED |
| 10_threshold_sensitivity | Threshold sensitivity | GENERATED | GENERATED |
| 11_candidate_high_gap | High-gap rate by candidate configuration | GENERATED | GENERATED |
| 12_rubric | Judge rubric score distributions | GENERATED | GENERATED |
| 13_correlation_matrix | Score correlation matrix | GENERATED | GENERATED |
| 14_latency | Candidate/judge latency distributions | GENERATED | GENERATED |
| 15_latency_disagreement | Judge latency versus disagreement | GENERATED | GENERATED |
| 16_failure_coverage | Provided-artifact failure and coverage | GENERATED | GENERATED |
| 17_ordered_condition | Validated ordered-condition threshold curve | SKIPPED: INCOMPATIBLE_EVALUATOR_CONFIGURATIONS | GENERATED |
| 18_matched_candidates | Matched-case candidate disagreement difference | GENERATED | GENERATED |

There are 17 generated PNG/SVG pairs in each final demo (34 pairs total); all 18 requested figure types are generated across the two demos. Each demo explicitly skips one incompatible/unavailable comparison. No missing real-data figures were invented. Every synthetic PNG/SVG visibly states SYNTHETIC TEST DATA — NOT EXPERIMENTAL RESULTS. PNG is 300 DPI, SVG retains text, Agg is noninteractive, backgrounds are white, palette restrained, axes use natural score limits, and error bars/bands use the stated cluster intervals. Constant correlation entries are labeled undefined.

Dense scatters (>3,000 observations) use hexbin counts, not an undisclosed subsample. Most figures show the first sorted compatible partition, explicitly recorded in the figure manifest; full tables retain every partition. Configuration comparisons juxtapose separate groups rather than pool inference. Long names wrap and hashes shorten only visually; complete IDs stay in tables. Eligible category displays show at most 12 groups by count with that scope recorded. Zero-centered paired-difference plots use [-1,1]. Unmatched/failed coverage is not mislabeled accuracy.

PNG files for judge configuration, paired comparison and ordered threshold were visually inspected. Full hashes initially crowded labels; labels were refined and final demos regenerated, with prior snapshots retained outside the review archive. Skips and scope are machine-readable in each figures/figure_manifest.json. SVG watermark checks and PNG generation are regression-tested.
