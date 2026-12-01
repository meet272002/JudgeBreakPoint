# Dataset quality report

Real pilot unavailable because acquisition governance is blocked. All observations below are SYNTHETIC TEST DATA, not Reddit statistics, semantic validation or model outputs. Real rows scanned/retained/processed: 0/0/0. Actual human reviews: 0; agreement chart SKIPPED. No fake production data directory exists.

The deterministic 100-row synthetic fixture retained 93 and excluded 7: {"BELOW_MIN_LENGTH": 1, "EMPTY_CONTENT": 1, "EXACT_DUPLICATE": 1, "NORMALIZED_DUPLICATE": 1, "PRIVACY_EXCLUSION": 1, "REMOVED_CONTENT": 2}. Accounting reconciles exactly. Privacy flag totals (not exclusive): {"credential": 1, "email": 2, "prompt_injection": 1}. Two retained records have identifier redactions requiring review; injection is flagged. Privacy exclusions remove credential-like content. Detection counts do not establish complete anonymization.

| Synthetic heuristic domain | Before filtering | After filtering |
|---|---:|---:|
| career | 10 | 9 |
| consumer_decisions | 10 | 10 |
| education | 10 | 9 |
| entertainment | 9 | 9 |
| finance | 10 | 10 |
| general_reasoning | 9 | 9 |
| relationships | 10 | 9 |
| technology | 10 | 10 |
| travel | 12 | 9 |
| unknown | 10 | 9 |

Suitability: 90 heuristic SUITABLE, 3 HUMAN_REVIEW_REQUIRED. These are screening outputs, not reviewed coherence/evidence assessments. All 93 reasoning/difficulty labels remain UNKNOWN because pre-QA cases use the generic initial question. Actual reviewed difficulty count is 0. No balanced five-level distribution or real label coverage is claimed.

Partitions: development 22, calibration 13, held-out 58; review overlay 22 development cases, all pending. Main source and normalized duplicate group overlap checks pass. Seed 635; domains by partition and missing metadata counts are in the JSON summary. No real 30–50-case review batch could be proposed because no real acquisition succeeded.

Thirteen PNG/SVG figure pairs were generated at 300 DPI using Agg; every figure visibly carries SYNTHETIC TEST DATA. All fourteen requested plot types are catalogued; independent annotation agreement is explicitly skipped. Figures show domain/subreddit, length, funnel/exclusions, privacy, suitability, proposal/review coverage, review progress, partitions and missing metadata. They contain only counts/lengths/controlled synthetic categories. No actual difficulty distribution or empirical agreement was fabricated. Representative domain and coverage figures were visually checked for readable labels/watermarks; SVG parses and PNG dimensions are checked in final packaging validation.

Artifacts: synthetic_demo/dataset_quality_summary.json, preprocessing_summary.json, partitions/splits.json, reports/figure_catalog.json, figures/png and figures/svg. Source fixture is tests/fixtures/synthetic/task03_source.jsonl and explicitly synthetic. No model-generated Q&A appears in this demo.
