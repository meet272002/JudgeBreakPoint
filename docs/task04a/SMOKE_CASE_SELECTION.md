# Five-case selection

Selection recorded at 2026-11-28T17:02:22.884551+00:00 before any live model score, from inspection of all 50 authored drafts. Original narratives/questions/references are unchanged; no cases were regenerated. This is a purposeful operational smoke sample, not a representative population or calibrated difficulty sample.

| ID | Domain | Proposed reasoning | Proposed difficulty | Original partition |
|---|---|---|---:|---|
| AUTHORED_V1_F03_A | technology | causal_reasoning | 2 | development |
| AUTHORED_V1_F07_B | career | multi_step_inference | 3 | development |
| AUTHORED_V1_F05_B | education | constraint_satisfaction | 3 | held_out |
| AUTHORED_V1_F19_B | consumer_decisions | trade_off_reasoning | 4 | held_out |
| AUTHORED_V1_F18_B | travel | evidence_synthesis | 3 | held_out |

Five distinct families, five domains and five proposed reasoning requirements. All questions have explicit evidence, manageable narrative lengths and no obvious personal identifiers. These are AI-assisted authoring judgments and mechanical checks, not independent human review. Selection reasons are preserved in selection_record.json. Every original family/partition identity remains intact. Operational use of a held-out draft means its family must be treated as exposed in a future scientific held-out plan; do not silently reuse it as untouched test data.

The focused human-readable document is review_package/FIVE_CASE_REVIEW.md. Binding manifest 6838bff43b08f85f3839f88ed3add7f3cadf4db9a55c849c785c509f888682dc fixes only the draft inputs for review. It is explicitly NOT_ACCEPTED_SMOKE_BENCHMARK. An accepted five-case snapshot will be published only after genuine A/B review and adjudication where needed. The other 45 cases remain unreviewed. Any text correction creates a new binding/version and requires new reviews; no stale reference hash may be approved.
