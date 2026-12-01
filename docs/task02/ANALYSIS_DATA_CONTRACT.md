# Analysis data contract

Completed evidence snapshot: 2026-11-28T12:17:54.901787+05:30 (Asia/Calcutta). Baseline commit `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`; working tree contains uncommitted prior remediation.

TASK02 only. All shown model-score distributions, crossings and fixture token/latency values are synthetic controls, not experimental LLM findings. Local analysis timings/memory are actual measurements. No API completions, dataset/model-weight downloads, CUDA retries, deployment, push or TASK03 work occurred.


Required current merge fields: successful schema_version=jbp-v2, case_id/candidate_model/judge_model/embedding_model strings; valid lowercase SHA-256 case/context/candidate-request/candidate-response/reference-answer/judge-request/similarity-request identities; J,C,S,D,d and disagreement_direction. Judge range [0,1], cosine [-1,1], bounded derived fields; numeric bool/null/nonfinite values are invalid. Optional rubric scores are also validated. Known subgroup metadata must have suitable scalar types; oversized text cannot silently become a subgroup label. Arithmetic/direction inconsistencies beyond 1e-9 are rejected without modifying inputs.

Synthetic inputs require row synthetic=true plus --synthetic; synthetic source/case markers cannot silently be relabeled experimental. Ordinary user-supplied artifacts are not independently authenticated as historical experiments. Parsed objects retain original source-line positions for reject accounting. No private narrative, candidate/reference answer or judge rationale enters default report/anomaly exports.

Input partition: input_rows = valid_unique_rows + invalid_rows + exact_duplicates + conflicting_duplicates; valid_unique_rows = included_rows + excluded_rows. Whole canonical duplicates are counted once; different records with the same observation identity are quarantined. Default invalid/conflicting inputs fail; --allow-partial permits only a nonempty valid subset with explicit diagnostics. No auto-regeneration or silent repair is supported.

Merge reconciliation must be published, schema jbp-merge-accounting-v2, match input row count, and satisfy its input and match partitions. Missing reconciliation yields coverage UNKNOWN, with unavailable planned success/failure denominators. Partial reconciliation requires explicit --allow-partial. Its failed/unmatched counts are rows, not unique failed jobs or a full planned workload. Optional v2 upstream files validate original payload hashes and bind merged identity/score/model fields. Requested upstream evidence that does not match is an error, not an ignored optional input. Full configuration provenance cannot be reconstructed when upstream payloads/revisions are unavailable.

Optional metadata includes domain/subreddit/reasoning/difficulty/reference generator/model-family/response-length/condition labels. Missing, unknown, placeholder and small groups are reported. Current merge output omits some labels; analysis does not invent them. Response-length categories can be derived locally from supplied candidate answers (<100, 100–499, >=500 characters) without exporting text. Family relationships use explicit metadata only. Difficulty=1/general_reasoning are not validated scientific strata.

No input files or historical audit/test evidence were overwritten. Real artifacts remain unavailable; real_input_unavailable/ records an actual nonzero missing-input run and an UNAVAILABLE manifest with no statistical or visualization results.
