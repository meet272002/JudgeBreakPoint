# Regression test results

Completed evidence snapshot: 2026-11-28T12:17:54.901787+05:30 (Asia/Calcutta). Baseline commit `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`; working tree contains uncommitted prior remediation.

TASK02 only. All shown model-score distributions, crossings and fixture token/latency values are synthetic controls, not experimental LLM findings. Local analysis timings/memory are actual measurements. No API completions, dataset/model-weight downloads, CUDA retries, deployment, push or TASK03 work occurred.


**149 collected; 149 passed; 0 failed; 0 errors; 0 skipped**, pytest elapsed 20.91 seconds. All original 100 tests remain byte-for-byte unchanged and passed; 49 analysis regressions were added. Earlier focused runs passed 47 and then 48 analysis tests while coverage grew. No failures were hidden or skipped.

Regression evidence: regression_tests.xml and commands.jsonl. Tests use network-blocking fixtures and mocked original clients. Analysis tests require no keys or models; actual NumPy/SciPy calculations and Matplotlib PNG/SVG are exercised. Publication rollback and corrupt/missing inputs are tested. Synthetic linked artifacts verify source score/hash/model consistency. Final code syntax and git diff whitespace checks passed. Statistical outcomes describe controls only.

## Test identifiers

- `test_synthetic_positive_crossing`
- `test_synthetic_no_crossing`
- `test_no_coverage_blocks_breakpoint`
- `test_unordered_or_ambiguous_conditions_invalid`
- `test_placeholder_difficulty_is_not_a_breakpoint`
- `test_unvalidated_experimental_labels_block`
- `test_small_groups_and_no_uncertainty_block`
- `test_incompatible_evaluators_block`
- `test_analysis_outputs_and_privacy`
- `test_missing_artifact_unavailable_without_generated_data`
- `test_failed_replacement_preserves_prior_analysis`
- `test_output_refuses_silent_overwrite`
- `test_directory_publication_rolls_back_on_failure`
- `test_protected_or_input_containing_outputs_refused`
- `test_multiconfiguration_statistics_not_implicitly_pooled`
- `test_operational_unavailable_and_latency_aggregation`
- `test_failure_retry_token_and_explicit_wallclock_rates`
- `test_invalid_execution_window_and_pricing`
- `test_optional_upstream_identity_mismatch_rejected`
- `test_full_upstream_payload_verification_and_operations`
- `test_figures_generated_watermarked_and_missing_types_explained`
- `test_analysis_help_has_no_heavy_imports_or_side_effects`
- `test_summary_quantiles_and_sample_std`
- `test_small_sample_and_constant_correlations_are_null`
- `test_known_pearson_spearman`
- `test_threshold_strict_boundary_and_signed_gap`
- `test_seeded_bootstrap_reproducible`
- `test_cluster_resampling_preserves_shared_case_dependence`
- `test_group_counts_and_placeholder_warning`
- `test_unvalidated_family_is_not_guessed`
- `test_compatible_partitions_and_matched_exclusions`
- `test_anomaly_ranking_top_k_and_privacy`
- `test_actual_merged_contract`
- `test_invalid_analysis_fields[judge_score-True]`
- `test_invalid_analysis_fields[raw_cosine_similarity-nan]`
- `test_invalid_analysis_fields[judge_score-1.01]`
- `test_invalid_analysis_fields[signed_disagreement-inf]`
- `test_invalid_analysis_fields[candidate_request_fingerprint-bad]`
- `test_invalid_analysis_fields[normalized_similarity-0.9]`
- `test_invalid_analysis_fields[case_id-None]`
- `test_invalid_analysis_fields[disagreement_direction-proven_bias]`
- `test_arithmetic_tolerance_does_not_repair_original`
- `test_exact_and_conflicting_duplicates_partition`
- `test_synthetic_provenance_cannot_be_silently_experimental`
- `test_missing_coverage_unknown`
- `test_reconciliation_denominator_and_partial`
- `test_inconsistent_reconciliation_rejected`
- `test_privacy_fields_removed_from_analysis_rows`
- `test_rejects_preserve_original_source_line_numbers`
