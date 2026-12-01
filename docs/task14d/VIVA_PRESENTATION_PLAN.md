# Faculty-aligned presentation plan

**15 minutes presentation =900 seconds;5 minutes Q&A =300 seconds.** The originally suggested times total16.5 minutes; this corrected schedule preserves faculty sequence. Final PPT is not created; TASK15A awaits manager approval. Breadth first, key findings before implementation detail.

| Slide | Seconds | Objective/key message | Figure/evidence | Speaking cue / transition |
|---|---:|---|---|---|
| 1 Title/context | 30 | Why evaluate automatic judges? | [MAIN_RESULT.png](MAIN_RESULT.png) | State the measured unit and limitation, then transition to Question. |
| 2 Question | 60 | Disagreement is not automatically judge error | [MAIN_RESULT.json](MAIN_RESULT.json) | State the measured unit and limitation, then transition to Architecture. |
| 3 Architecture | 60 | Frozen outputs→MPNet evidence→metrics→human checks→read-only application | [EXPERIMENTAL_DESIGN.md](EXPERIMENTAL_DESIGN.md) | State the measured unit and limitation, then transition to Setup. |
| 4 Setup | 90 | Baselines, varied/fixed variables and experimental units | [EXPERIMENTAL_DESIGN.md](EXPERIMENTAL_DESIGN.md) | State the measured unit and limitation, then transition to Metrics/humans. |
| 5 Metrics/humans | 75 | 96 assessments;35 representative consensus items; six pending | [HUMAN_VALIDATION/HUMAN_VALIDATION_REPORT.md](HUMAN_VALIDATION/HUMAN_VALIDATION_REPORT.md) | State the measured unit and limitation, then transition to Judge findings. |
| 6 Judge findings | 90 | Per-judge H distances and matched comparisons | [figures/MAIN_RESULT.png](figures/MAIN_RESULT.png) | State the measured unit and limitation, then transition to Proxy examples. |
| 7 Proxy examples | 60 | Show one genuine high-D counterexample | [REPRESENTATIVE_CASE_STUDIES.md](REPRESENTATIVE_CASE_STUDIES.md) | State the measured unit and limitation, then transition to GPU/precision. |
| 8 GPU/precision | 90 | Five-run measured curves; numerical fidelity limits | [figures/04_precision.png](figures/04_precision.png) | State the measured unit and limitation, then transition to Persistence/database. |
| 9 Persistence/database | 90 | 1.99x new paired bundle;2.87x historical deep page | [figures/08_checkpoint.png](figures/08_checkpoint.png) | State the measured unit and limitation, then transition to Actual Sheshnag. |
| 10 Actual Sheshnag | 60 | 100 actual completions; no50000 claim | [figures/15_sheshnag_stages.png](figures/15_sheshnag_stages.png) | State the measured unit and limitation, then transition to Reproduce/demo. |
| 11 Reproduce/demo | 135 | Run one command, show counts and regenerated human-inclusive figure | [REPRODUCIBILITY_REPORT.md](REPRODUCIBILITY_REPORT.md) | State the measured unit and limitation, then transition to Recommendations/limits. |
| 12 Recommendations/limits | 60 | Conditional recommendations; six disputes and external submissions pending | [RECOMMENDATIONS.md](RECOMMENDATIONS.md) | State the measured unit and limitation, then transition to Q&A. |

## Backup topics

Formulas/cluster uncertainty; reviewer independence/adjudication; CUDA timing and memory; checkpoint durability; SQLite query plans; Sheshnag IDs/quota; missing50000 target; threats to validity. Prepare to answer any of the62 project-specific questions, including numerical follow-ups.

## Rehearsal and event actions

Use a timer, practice the135-second reproduction/demo segment, and make every member explain an unfamiliar subsystem. Connect to the actual Gmeet and screenshare even when attending offline. Check the meeting link/account, final code branch, Google Form acknowledgment and projector before the event. These are manual actions, not automatically completed by this plan.
