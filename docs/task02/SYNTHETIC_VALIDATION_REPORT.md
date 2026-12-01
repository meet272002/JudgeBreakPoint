# Synthetic validation

Completed evidence snapshot: 2026-11-28T12:17:54.901787+05:30 (Asia/Calcutta). Baseline commit `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`; working tree contains uncommitted prior remediation.

TASK02 only. All shown model-score distributions, crossings and fixture token/latency values are synthetic controls, not experimental LLM findings. Local analysis timings/memory are actual measurements. No API completions, dataset/model-weight downloads, CUDA retries, deployment, push or TASK03 work occurred.


All fixture files live in tests/fixtures/synthetic or explicitly labeled task02 benchmark scratch, never data/results. generate.py supplies deterministic valid controls, linked v2 candidate/judge/similarity payloads, two candidates, evaluator variants, repeated cases, both gap directions, alignment, placeholder metadata, documented synthetic ordered labels and no-crossing controls. edge_cases.jsonl intentionally contains duplicate/conflicting records, NaN, missing metadata, non-object JSON and an empty row; its README explicitly identifies invalid controls.

Multi-evaluator demo: 160 included synthetic evaluations; outcome INCOMPATIBLE_EVALUATOR_CONFIGURATIONS; 17 generated pairs and one explicit skip. Ordered demo: 80 included synthetic evaluations; outcome THRESHOLD_CROSSING_OBSERVED, crossing 2; 17 generated pairs and one explicit skip. Inputs and code hashes appear in each manifest. Reports do not claim real judge failure or correctness.

Full suite validates exact summaries/linear quantiles, threshold boundary, signed gaps, Pearson/Spearman edge cases, seeded cluster behavior, matched exclusions, configuration partitions, anomaly ranking, formula/identity/provenance errors, reconciliation consistency, privacy, output rollback, missing-artifact status, watermarks and linked upstream aggregation. The no-crossing test uses low-gap controlled pairs; constant-score correlations are null, not zero. Earlier audit scores were not regenerated or substituted.
