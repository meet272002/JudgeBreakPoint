# Experiment identity specification

Audit/remediation timestamp: 2026-11-28T11:33:28.014922+05:30 (Asia/Calcutta). Baseline: main at `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`.

TASK01B only. TASK01 artifacts are preserved. No live completions, dataset regeneration, model weights, remote deployment, push or TASK02 analysis. Tests use synthetic controls and mocked clients.


identity.py hashes canonical sorted strict JSON using SHA-256. Case normalization is NFC, line-ending normalization and trimming; interior whitespace is preserved. Legacy sequential case_id remains, while case_fingerprint hashes source identity/subreddit and normalized narrative. Where no upstream source ID exists, preprocessing records a deterministic raw-content/source hash, without pretending it is an actual Reddit post ID. context_fingerprint includes case identity plus narrative and question.

Candidate request identity includes case/context, narrative/question hashes, candidate model, full configured generation settings, schema version, prompt version and both system/user-template hash. References are excluded. Judge identity includes context, candidate request, candidate/reference hashes, judge model, complete system/user-template hash, rubric schema and generation config. Similarity identity includes context/candidate request, both answer hashes, embedding model/revision and preprocessing/encoding/metric settings. This avoids metadata loss when different candidate requests happen to produce the same answer. Evaluator identity is explicit in merged outputs.

Unknown hosted model revisions are null; known embedding revisions can be passed with --revision. The system guarantees cache equivalence of recorded requests, not that an unversioned provider model is immutable. Use a fresh output namespace after suspected upstream changes. Full immutable run/replicate management remains later infrastructure; deliberate repeated stochastic requests must use a fresh output destination or explicit replacement, not be represented as the same independent replicate.

Cache payload hashes are recomputed; success status and typed result contracts are required. Matching complete requests reuse valid output or pending attempt successes; failed attempts are retried. Legacy cache data without complete identities is refused, preserved and requires separate output or an independently justified migration from original inputs/configuration. Migration is not attempted because real historical artifacts are absent.

Regression evidence includes candidate input/config/template changes, reference-only candidate reuse, distinct judge/embedding models and revisions, changed-reference judge/similarity re-evaluation, valid-cache reuse and tampered-cache rejection. No raw reference is passed to candidate requests or identity functions.
