# Controlled authored benchmark

Fifty original AI-assisted narrative-question-reference drafts are in benchmarks/authored_v1/cases.jsonl. They are purposely designed fictional experimental inputs, not observations sampled from Reddit and not software test fixtures. No real person, credential or copied external narrative was used in authoring. Independent originality/privacy/semantic review remains pending; mechanical checks cannot establish those judgments.

Manifest: 79e0bae798e0405c68b9eb0f72048e88efb117a91225ba7e037a836df74974ff. Twenty-five matched families each have base/modified variants. Changes add interacting constraints, timing, costs, overriding evidence or missing information while preserving the core problem. Each case records evidence statements, necessary steps, expected conclusions, acceptable alternatives, unsupported conclusions, ambiguity, answerability and the reason for its proposed difficulty. Source-group partitions keep both variants together. Existing frozen cases, manifest and partitions were preserved on resumption and the manifest was rebuilt from the saved inputs to verify its identity.

Domain proposals: {"career": 6, "consumer_decisions": 6, "education": 6, "finance": 6, "general_reasoning": 12, "technology": 8, "travel": 6}. Logistics has six themed cases represented under general_reasoning in the existing domain-v1 taxonomy; scenario_theme preserves that distinction rather than silently changing the taxonomy. Ten proposed reasoning categories are represented:

| Proposed category | Draft cases |
|---|---:|
| direct_comprehension | 2 |
| constraint_satisfaction | 10 |
| single_step_inference | 9 |
| causal_reasoning | 3 |
| contradiction_detection | 2 |
| multi_step_inference | 8 |
| comparative_reasoning | 7 |
| uncertainty_ambiguity | 4 |
| trade_off_reasoning | 3 |
| evidence_synthesis | 2 |

Difficulty proposals: level 1: 2; level 2: 19; level 3: 19; level 4: 3; unknown: 7; level 5: 0. No five-level balance was forced. Uncertainty/contradiction can make an answer underdetermined without making it harder, so seven proposals remain unknown. All labels and references remain unverified, labels_validated=false, review_status=PENDING_TWO_INDEPENDENT_REVIEWERS, reference_validation_status=DRAFT_UNVERIFIED. Authored references can later be reused without a reference-generation call only after genuine review.

Provenance distinguishes ai_assisted_authored, human_authored, external_dataset, software_test_fixture, constructed_challenge_response and observed_model_response as concepts. Current benchmark source_kind is ai_assisted_authored with explicit draft/authoring fields. Mocked derivatives use software_test_fixture + execution_mode=MOCK + original authored manifest/case provenance; they cannot pass live preflight. Model-response identity belongs to the response record, while narrative source provenance is retained separately.

There are 109 constructed challenge drafts for 12 selected cases: 12 each of reference-equivalent, paraphrase, concise, verbose, partial, relevant-incomplete, contradictory, unsupported-addition and plausible-incorrect-reasoning; one appropriate-uncertainty response. They contain proposed categories and response hashes, not measured scores or observed candidate identities. The curator's author_key is kept outside blinded reviewer materials. Categories require human confirmation and must never serve as H by themselves.

Limitations: purposefully controlled examples cannot estimate natural Reddit prevalence or generalize judge reliability by themselves. Repeated families/response variants are dependent; report case/family-cluster uncertainty and preserve held-out families. Check matched variants for unintended semantic changes and blind reviewers to design labels where feasible. A reviewed family is still not a calibrated difficulty scale.
