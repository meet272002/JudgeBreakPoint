# Regression test report

Audit/remediation timestamp: 2026-11-28T11:33:28.014922+05:30 (Asia/Calcutta). Baseline: main at `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`.

TASK01B only. TASK01 artifacts are preserved. No live completions, dataset regeneration, model weights, remote deployment, push or TASK02 analysis. Tests use synthetic controls and mocked clients.


Final isolated suite: **100 collected, 100 passed, 0 failed, 0 errors, 0 skipped**, measured pytest duration 16.999 seconds. Source: regression_tests.xml and the foreground command log. Earlier dependency-independent iterations were 71 and 75 passes with one SDK test explicitly deselected pending installation; these were interim checks, not the final full-suite result.

All required areas have executable regressions: strict JSONL and null/numeric checks; duplicate identities/conflicts; deterministic identity and invalidation; reference isolation; Q&A limit/regeneration/failure/interruption; atomic replacement and safe overwrite; reject/accounting partitions; formulas/hash/context joins; evaluator selection; zero-match failure; mocked API exhaustion, timeout and CLI propagation; encoding batch failure; foreground runner and empty/invalid outputs; cwd-independent paths; imports/help without clients/models/downloads. Network sockets are blocked in-process and imports run with Hugging Face offline flags. Help/import child tests use an empty temporary directory and no live workload.

Actual CPU tensors test normalized vector cosine. Device selection tests simulate CPU/CUDA/MPS branches; only the separate runtime tensor probe establishes actual device availability. No CUDA success is claimed. Mocks do not verify provider parameter support. No real model weights, private dataset or API key is needed. The original global timeout cause remains unproven; fresh-process isolated imports supply the current evidence.

## Before/after

| TASK01 area | Before | After |
| --- | --- | --- |
| Missing handover | BLOCKED | PASS: handover now supplied, read and reconciled |
| Global dependency conflicts/missing Groq | FAIL | Project venv runtime import and pip-check results below; global environment untouched |
| Embedding import/help timeout | FAIL >60s | Fresh-process import timing measured; all script help commands tested |
| Null/nonfinite/bool/range validation | FAIL | Strict shared validators; parametrized regression tests |
| Stale candidate cache | FAIL | Matching request reuse and changed narrative/question/config/prompt tests pass; reference-only candidate cache retained |
| Limited QA output truncation | FAIL | Incremental limit, selected regeneration, failure and interruption preservation tests |
| Clipped original scores | FAIL | Strict rejection with original final snapshot preserved; valid original values retained |
| Duplicate/unmatched/zero-match merge | FAIL | Exact dedup, conflict quarantine, coverage partitions, strict zero-match failure |
| Logical failures exit 0 | FAIL | CLI returns 2; runner stops downstream and validates nonempty typed output |
| Real artifact audit | BLOCKED | BLOCKED — no real data artifacts supplied |
| CUDA execution | Unavailable in global CPU torch | CPU fallback verified; CUDA wheel transfer timed out; no successful GPU tensor test |

## Collected test identifiers

- `test_device_selection_cpu_cuda_mps`
- `test_actual_cpu_normalized_cosine`
- `test_batch_encoding_failure_accounted`
- `test_batch_nonfinite_rejected`
- `test_embedding_stage_failure_preserves_final`
- `test_similarity_cache_reuse_and_reference_change`
- `test_runner_failure_stops_downstream`
- `test_runner_empty_required_output_fails`
- `test_runner_invalid_required_merged_output_fails`
- `test_runner_external_access_requires_flag`
- `test_help_from_another_directory_no_side_effects[get_data]`
- `test_help_from_another_directory_no_side_effects[preprocess_data]`
- `test_help_from_another_directory_no_side_effects[generate_cases]`
- `test_help_from_another_directory_no_side_effects[generate_qa]`
- `test_help_from_another_directory_no_side_effects[run_models]`
- `test_help_from_another_directory_no_side_effects[run_judge]`
- `test_help_from_another_directory_no_side_effects[compute_similarity]`
- `test_help_from_another_directory_no_side_effects[merge_results]`
- `test_imports_do_not_load_clients_models_or_touch_files`
- `test_root_relative_input_paths_independent_of_cwd`
- `test_identical_request_fingerprint`
- `test_changed_narrative`
- `test_changed_question`
- `test_changed_candidate_configuration`
- `test_changed_candidate_prompt`
- `test_reference_does_not_affect_candidate`
- `test_judge_reference_prompt_and_model_invalidation`
- `test_similarity_reference_model_revision_invalidation`
- `test_candidate_identity_has_no_reference`
- `test_merge_arithmetic_original_evidence`
- `test_invalid_judge_score_prevents_publication[True]`
- `test_invalid_judge_score_prevents_publication[-0.1]`
- `test_invalid_judge_score_prevents_publication[1.01]`
- `test_invalid_judge_score_prevents_publication[nan]`
- `test_invalid_judge_score_prevents_publication[inf]`
- `test_exact_duplicates_deduplicated`
- `test_conflicting_judge_duplicate_rejected`
- `test_conflicting_similarity_duplicate_rejected`
- `test_changed_hash_and_zero_match_fail`
- `test_multiple_evaluators_require_explicit_choice`
- `test_multiple_judges_explicit_pairing`
- `test_failed_invalid_and_unmatched_accounting_partial`
- `test_mismatched_context_never_joined`
- `test_candidate_valid_cache_reused`
- `test_candidate_changed_input_requires_new_request[narrative]`
- `test_candidate_changed_input_requires_new_request[question]`
- `test_reference_only_change_reuses_candidate`
- `test_candidate_reference_isolation`
- `test_judge_candidate_identity_isolation`
- `test_qa_limit_preserves_outside_subset_and_resumes`
- `test_qa_regeneration_limit_preserves_unrelated_records`
- `test_qa_failure_preserves_original`
- `test_qa_interruption_preserves_original`
- `test_overwrite_requires_explicit_authorization`
- `test_failed_candidate_safe_overwrite_and_nonzero_contract`
- `test_api_retry_exhaustion_and_backoff`
- `test_timeout_and_attempt_configuration_reaches_request`
- `test_sdk_retries_disabled_and_explicit_env`
- `test_successful_pending_attempts_resume_after_other_failure`
- `test_changed_configuration_and_prompt_really_miss_cache`
- `test_judge_matching_cache_and_changed_reference`
- `test_invalid_generated_qa_is_not_published`
- `test_failed_cli_returns_nonzero_without_credentials`
- `test_invalid_judge_scores[None]`
- `test_invalid_judge_scores[True]`
- `test_invalid_judge_scores[False]`
- `test_invalid_judge_scores[0.5]`
- `test_invalid_judge_scores[nan]`
- `test_invalid_judge_scores[inf]`
- `test_invalid_judge_scores[-inf]`
- `test_invalid_judge_scores[-0.1]`
- `test_invalid_judge_scores[1.1]`
- `test_invalid_cosine_scores[-1.01]`
- `test_invalid_cosine_scores[1.01]`
- `test_invalid_cosine_scores[nan]`
- `test_invalid_cosine_scores[True]`
- `test_nonempty_string_contract[None0]`
- `test_nonempty_string_contract[]`
- `test_nonempty_string_contract[  ]`
- `test_nonempty_string_contract[None1]`
- `test_nonempty_string_contract[3]`
- `test_nonempty_string_contract[True]`
- `test_strict_json_object[[]]`
- `test_strict_json_object[null]`
- `test_strict_json_object[3]`
- `test_strict_json_object[{bad]`
- `test_strict_json_object[{"a":NaN}]`
- `test_strict_json_object[{"a":Infinity}]`
- `test_strict_json_object[{"a":1e999}]`
- `test_strict_json_object[{"a":1,"a":2}]`
- `test_invalid_record_ledger_redacts_content`
- `test_duplicate_cases_rejected`
- `test_strict_serialization_preserves_original`
- `test_failed_atomic_replace_preserves_original`
- `test_fingerprint_tampering_rejected`
- `test_response_hash_tampering_rejected`
- `test_legacy_result_not_valid_cache`
- `test_corrupt_diagnostic_ledger_not_overwritten`
- `test_preprocessing_synthetic_filters_and_source_preservation`
- `test_generated_case_stable_identity_preserves_legacy_ids`
