# Data validation contract

Audit/remediation timestamp: 2026-11-28T11:33:28.014922+05:30 (Asia/Calcutta). Baseline: main at `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`.

TASK01B only. TASK01 artifacts are preserved. No live completions, dataset regeneration, model weights, remote deployment, push or TASK02 analysis. Tests use synthetic controls and mocked clients.


Schema is jbp-v2 for generated results. common.py supplies strict JSON object parsing, duplicate-member rejection, recursive nonfinite serialization rejection (including overflow such as 1e999), required string validation, finite typed numeric bounds excluding bool, SHA-256 formatting, case/result/provenance identities and safe file handling. Strings are trimmed; null is never coerced to text. JSONL blank lines, malformed JSON, arrays/scalars and unknown result statuses are invalid and accounted for.

Cases require case_id/narrative and, for inference, question; evaluation also requires reference_answer. Known source/source_id/subreddit/domain fields must be strings when supplied. Stable content/source identity is derived rather than trusting a stale provided fingerprint. QA output requires complete strings, successful v2 request identity and a generated-content fingerprint; generated schemas are validated locally. Judge results require rubric fields and verdict/reason/conflict types, finite [0,1] scores. Similarity accepts finite [-1,1] cosine values; no tolerance/clipping is applied. Candidate successful response hashes are recomputed. Request payload fingerprints are recomputed, and row/evaluator/answer/context bindings checked.

Optional absent provenance remains null/unknown and is never invented. Historical rows lacking required full identity are refused as valid caches. They are not silently upgraded. Stable case IDs and legacy_case_id remain traceable. Duplicate case IDs at case-consuming stages fail preflight; exact evaluation duplicate records are deduplicated, conflicting duplicates quarantined by merge.

Required stages fail closed on invalid records and empty input. Reject ledgers retain line number/code/status without private narratives, raw record text or provider messages. Filtering has a separate intentional filter ledger; API/embedding failures have attempt ledgers and nonzero stage status. No invalid row is silently skipped. Strict writers use allow_nan=False and atomic publication. Tests cover parser, serialization, null/bool/nonfinite/range rejection, duplicate case IDs, fingerprint/response tampering and diagnostic redaction.
