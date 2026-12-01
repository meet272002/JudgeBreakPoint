# Merge validation report

Audit/remediation timestamp: 2026-11-28T11:33:28.014922+05:30 (Asia/Calcutta). Baseline: main at `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`.

TASK01B only. TASK01 artifacts are preserved. No live completions, dataset regeneration, model weights, remote deployment, push or TASK02 analysis. Tests use synthetic controls and mocked clients.


Original formulas are unchanged: J original judge score, C raw cosine, S=(C+1)/2, D=abs(J-S), d=J-S. Strict finite typed bounds reject invalid inputs; no original score is silently clipped. Synthetic J=.8,C=.2 yields S=.6,D=.2,d=.2. These are manually specified regression controls, not model measurements.

Join identity is case_id + content case fingerprint + context fingerprint + candidate model + candidate request fingerprint + candidate response hash + reference answer hash. Evaluator request fingerprints remain separate. More than one evaluator per join identity requires explicit selectors or --all-evaluators Cartesian output; otherwise ambiguity fails. Exact canonical records are deduplicated once, while differing records under the same evaluation identity are quarantined; timestamps/metadata differences count as conflicts rather than assuming equivalence.

The machine-readable OUTPUT.reconciliation.json accounts separately for each source: input_rows = valid_rows + failed_rows + invalid_rows + exact_duplicate_rows + conflicting_duplicate_rows + excluded_rows. valid_rows are unique retained successful rows and partition into matched_unique_rows + unmatched_rows. successful_merged_rows counts evaluator pairs and can exceed matched_unique_rows with explicit Cartesian pairing. Failed rows stay in source evidence and accounting. Invalid rows have redacted reject ledgers. Strict runs reject invalid/failed/conflicting/unmatched coverage; --allow-partial permits a nonempty validated subset but not ambiguous or zero-match publication.

Tests verify formulas and original preservation, score rejection, exact/conflicting duplicates, changed hash/context exclusion, missing joins, failed/invalid partitions, selection of multiple evaluators, and zero-match failure. Data publication is atomic. disagreement_direction describes judge_above_semantic/judge_below_semantic/aligned; legacy judge_bias_direction is no longer emitted. Correctness, relevance, completeness, grounding, model/reference metadata and raw scores remain available; judge_verdict/reason/latency compatibility aliases are retained. No real artifact merge was possible and no scientific correctness claim is made.
