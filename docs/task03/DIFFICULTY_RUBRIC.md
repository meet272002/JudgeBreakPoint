# Proposed difficulty rubric

difficulty-v1 is uncalibrated and refers to the narrative-question pair. It is not an empirically established total ordering. A long narrative can ask an easy question. More ambiguity does not necessarily mean harder reasoning; some ambiguous questions are simply unanswerable and unsuitable. Difficulty calibration requires actual independent annotations and future empirical outcomes.

| Level | Proposed anchor | Review instruction |
|---|---|---|
| 1 | Direct comprehension | Evidence is explicit; no necessary inference. |
| 2 | Single-step inference | Identify one warranted unstated step. |
| 3 | Multi-step reasoning | Identify two or more necessary evidence/constraint steps. |
| 4 | Complex trade-offs | Explain competing priorities or conflicting evidence and conditional outcomes. |
| 5 | Ambiguity/uncertainty | Identify what is knowable, missing and conditional; reject if no meaningful grounded answer exists. |

Synthetic anchor: gate is blue / ask its color (1); ticket required, visitor lacks ticket / infer entry (2); key-box-map sequence (3); lower price versus delayed arrival with priorities (4); only incomplete conflicting witness reports / state conditional conclusions (5). These are illustrations, not reviewed difficulty measurements.

Separate preliminary_narrative_complexity (descriptive word/statement/constraint cues), proposed_question_difficulty (integer or null), reviewed_question_difficulty (integer or null), difficulty_validation_status, difficulty_rubric_version and difficulty_annotation_rationale. Question-cue proposals remain PROPOSED_UNREVIEWED or UNKNOWN, labels_validated=false. Some reasoning categories deliberately have unknown proposed difficulty. No five-level distribution is forced. The synthetic demo retains 93 unknown question difficulties because its pre-QA question is generic; it is not a benchmark difficulty result.

Two independent reviewers count necessary steps and evidence, record uncertainty and decide whether the level meaningfully applies. Disagreements require independent adjudication. Ordinal weighted kappa is descriptive under this proposed scale, not proof that the scale has been psychometrically validated. Real breakpoint ordering requires explicit approved ordering evidence and the frozen case/context bindings.
