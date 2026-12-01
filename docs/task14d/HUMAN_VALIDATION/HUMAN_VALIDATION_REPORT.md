# Genuine human validation

Owner supplied two completed genuine worksheets. Anonymous roles Reviewer A/B are explicitly bound at import because the files omit personal IDs. Independence is attested as `Yes`, accepted case-insensitively; it is owner-attested rather than externally audited. All48 IDs, frozen contexts, rubric versions, five score ranges, confidence, reference evidence and timezone-bearing timestamps passed validation. Neither original worksheet was edited. Immutable submission SHA-256: `8cc3acae689bd82574175b4ab50ba288da8245ce81c40152dbf610af43a37059` and `1f91f1e0ee14cd4ef665e69bbb15ac4d221be9ffd0628b5c28bfa83a21ad1e28`.

**96 reviewer-item assessments on48 distinct examples**, not96 independent cases. Forty representative examples comprise30 controlled variants and10 Sheshnag answers. Eight deliberately enriched diagnostic examples are separate. Preregistered H is the equal mean of correctness, relevance, completeness and grounding; the holistic overall rating is separately used for ordinal quadratic-weighted Cohen kappa. Two H values are averaged only when every dimension differs by at most0.25 and reference assessments agree. This is reviewer-mean consensus, **not adjudication**. Mapping/rule were documented before import, not retrospectively fitted to agreement.

All48 pairs: quadratic-weighted kappa **0.8800**, exact holistic-score agreement **56.25%**, mean absolute H difference **0.08984375**. Kappa is chance-adjusted ordinal agreement, not88% exact agreement. Representative40: kappa **0.8919**. Diagnostic8: kappa **0.7619**.

**42 resolved items =35 representative +7 diagnostic. Six require real adjudication**: HV14D009, HV14D024, HV14D025, HV14D029, HV14D036, HV14D045. Five disputes are representative and one diagnostic. The owner directed completion with all six pending. Their scores remain preserved; they are excluded from consensus-H comparisons, never filled automatically. `ADJUDICATION_REQUIRED.csv` contains only the six blank adjudication items. No genuine adjudicated labels exist.

## Resolved representative results

| Judge | Resolved representative n / families | J MAE [95% cluster CI] | J RMSE | S MAE [95% cluster CI] | S RMSE | Spearman J/H | Spearman S/H |
|---|---:|---|---:|---|---:|---:|---:|
| llama3-2-3b-q4km | 9 / 9 | 0.0693 [0.0215, 0.1306] | 0.1108 | 0.1868 [0.1337, 0.2346] | 0.2026 | 0.5949 | 0.2236 |
| openai/gpt-oss-120b | 26 / 10 | 0.0763 [0.0479, 0.1179] | 0.1236 | 0.1965 [0.1441, 0.2366] | 0.2849 | 0.9347 | 0.5869 |
| qwen/qwen3.8-27b | 26 / 10 | 0.1279 [0.1000, 0.1612] | 0.1742 | 0.1965 [0.1441, 0.2366] | 0.2849 | 0.9668 | 0.5869 |


These are category-balanced, reference-supported, consensus-resolved sample comparisons, not population accuracy estimates. The same26 controlled examples feed both Groq judges; do not count their semantic scores twice as independent observations. Sheshnag contributes nine resolved representative examples. Five excluded representative disputes may make these estimates optimistic. All48 draft-reference assessments were supported by both reviewers, but this does not independently validate every reference in the full50-case corpus.

E_J=|J−H| and E_S=|S−H| are distances from this documented human rubric, not infallible truth. Mean/RMSE and rank correlations are reported separately by judge/frame. Paired error-difference family-bootstrap intervals and category denominators are in `statistical_tables/human_representative.csv` and the import JSON. Diagnostic7 results are in `completed_analysis/human_analysis.json`, explicitly enriched and excluded from primary estimates.

Threshold detection labels E_J>0.25, with D cutoffs scanned descriptively. Seed1435 splits narrative families into calibration/validation halves; no optimized cutoff is claimed. Precision/recall/F1, confusion counts and undefined-denominator nulls are preserved in `statistical_tables/human_thresholds.csv`. Few validation families/positive events, selective consensus resolution and unreviewed ordering preclude a validated operating threshold or scientific breakpoint. **NOT_ESTABLISHED** remains the result.
