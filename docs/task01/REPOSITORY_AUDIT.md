# Repository audit

Audit: 2026-11-28T10:54:39.970474+05:30 (Asia/Calcutta). Baseline: `main` at `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`.

TASK01 only. Source and research artifacts preserved. No API calls, dataset downloads, model downloads, dependency installs, Git history changes, or TASK02 implementation. All invented control inputs live in `docs/task01/synthetic_fixtures/`; they are not research results.


## Baseline and handover comparison

Initial `git status --short` was empty; 11 tracked files, nine Python scripts. No AGENTS.md was found in the workspace. All expected script names and capitalization are present. All source data paths use lowercase `data`; the historical Data/data mismatch is NOT confirmed. Script names in the runner exactly match disk names. The preprocessing error's `fetch_data.py` reference is obsolete.

`PROJECT_HANDOVER.md` is missing from the repository, recursive workspace search and sibling archive name listing. Handover review and reconciliation are BLOCKED. The supplied master instruction text supplies expected contracts only; it is not a replacement handover. No README, tests, notebooks, YAML/TOML config, requirements.txt, environment lock, dataset, results, project venv, .env or .env.example was present at baseline. No analysis/visualization implementation exists. Do not infer that absent data was never generated elsewhere.

## Complete baseline source inventory

| Path | Purpose | Dependencies | Inputs | Outputs | Status | Issues/verification |
| --- | --- | --- | --- | --- | --- | --- |
| Scripts/get_data.py | Acquisition | datasets; pathlib/json | Hugging Face sentence-transformers/reddit-title-body, train streaming | data/raw/reddit_raw.jsonl | Implemented; NOT TESTED live | Top-level download; NUM_SAMPLES=10; cwd-dependent; opens w; no retries/timeouts/count validation; raw fields unvalidated. |
| Scripts/preprocess_data.py | Cleaning/filter/deduplicate | stdlib | data/raw/reddit_raw.jsonl | data/processed/reddit_title_body_processed.jsonl | Implemented; source reviewed | Top-level mkdir/call; w output; invalid JSON silently skipped; filters lengths 10/50/1000; content lowercased for dedup; original source IDs dropped; no reject ledger. |
| Scripts/generate_cases.py | Narrative case construction | stdlib | processed JSONL | data/cases/reddit_cases.jsonl | Implemented; source reviewed | Top-level w; sequential ID per input line; fixed question/empty reference; difficulty=1/general_reasoning; domain usually other; malformed/nonobject input aborts. |
| Scripts/generate_qa.py | Grounded question/reference generation | groq/python-dotenv; stdlib | reddit_cases.jsonl | reddit_cases_qa.jsonl | Implemented; PARTIAL offline verification | qa_v1; schema request; 3 attempts/backoff 1,2s; explicit errors but zero exit; null coercion; output replaced even limited/failed; no destination resume. |
| Scripts/run_models.py | Two candidate hosted inference calls per case | groq/python-dotenv; stdlib | reddit_cases_qa.jsonl | data/results/model_outputs.jsonl | Implemented; PARTIAL offline verification | candidate_v1; append+flush; failed rows retained; weak case/model cache; overwrite unlink; null coercion; no usage/timeout/full experiment fingerprint. |
| Scripts/run_judge.py | Narrative/reference-based structured rubric evaluation | groq/python-dotenv; stdlib | QA cases + model_outputs.jsonl | data/results/judge_outputs.jsonl | Implemented; PARTIAL offline verification | judge_v1; append+flush; text hashes; failure rows; duplicate cases last-wins; NaN passes; missing cases skipped; no nonzero partial failure. |
| Scripts/compute_similarity.py | Batched reference/candidate cosine similarity | torch/sentence-transformers; stdlib | QA cases + model_outputs.jsonl | data/results/similarity_scores.jsonl | Implemented; NOT TESTED real embeddings | batch-size=32; cuda/mps/cpu selection; append+hash cache; repeated references/full matrix; encoding exceptions outside row handler; no finite check or device/revision output. |
| Scripts/merge_results.py | Hash join and disagreement computation | stdlib | judge_outputs + similarity_scores | data/results/merged_results.jsonl | Implemented; PARTIAL synthetic verification | Reads all records; strict four-part text identity; missing matches counted; duplicate similarity latest-wins; no duplicate judge guard; clips scores; zero matches exit 0; output guard. |
| run_pipeline.py | Foreground sequential eight-stage orchestration | stdlib subprocess/sys | Eight scripts and predecessor artifacts | Stage outputs; console status | Implemented; source reviewed, live NOT TESTED | Uses sys.executable and check=True; inherits stdout/stderr; no cwd/root anchoring/CLI/preflight; unhandled subprocess failure stops; logical failed rows can look successful. |

| Path | Purpose/status | Inputs/outputs/dependencies/issues |
| --- | --- | --- |
| .gitignore | Implemented and inspected | Covers .env/.env.*, exception .env.example, data/Data stage folders, venvs, logs, weights, bytecode and caches; Git does not untrack already committed secrets. |
| requirenment.txt | FAIL: misspelled and empty (0 bytes) | No dependency declarations; requirements.txt/pyproject/lock/environment files absent. |
| .git/ | Git metadata present; inspected through Git commands | 11 tracked files, main, clean initial tree; origin configured; history-wide security scan NOT TESTED. |
| ../JudgeBreakPoint.zip | Sibling input archive; unmodified | 57 ZIP entries; handover name absent. Not treated as additional runnable source; not extracted. No credential contents printed. |
| docs/task01/ | New audit artifacts | Reports, offline evidence, source hashes, isolated fixture checks; synthetic inputs/outputs segregated. Helper scripts use stdlib; probe child processes use existing packages. |

## Shared engineering review

- API stages import SDK before parsing CLI: missing groq breaks even --help. Three total application attempts with exponential sleeps of 1 and 2 seconds; SDK retry behavior unverified. No explicit network timeout, seed, deployment revision or token-usage capture. Exceptions are printed and persisted on request failures, potentially including provider error text; no explicit credential printing observed.
- Candidate prompts accept narrative/question only; reference_answer is not passed to the request. Judge user prompt includes narrative, question, reference and candidate text, without candidate identity. Metadata preserves configured model IDs. Prompt injection and model self-identification within answer text remain possible.
- Most scripts resolve root from __file__; get_data and runner depend on cwd. Paths use pathlib and sys.executable, aiding portability. Linux execution is NOT TESTED. No actual case-sensitive Data path defect found.
- Validation generally assumes JSON objects. Null coercion, duplicate IDs, malformed JSON attrition, lack of typed schema contracts and missing full experiment identities are confirmed source risks. See DATA_SCHEMA_AUDIT and RISK_REGISTER for details.
- QA temp-file replacement protects against some interrupted writes, but not logical failure/limit loss. Other writers append/flush or truncate; no fsync, transactional commit, run isolation or concurrency locks. Overwrite flags can unlink prior results before credentials/model availability is validated; never used against real data in this audit.
- No web server, database, dashboard, distributed queue, scheduler or Sheshnag configuration exists. They remain proposed work. No source changes were made to resolve audit findings.

## Provenance of inspection

Every baseline Python file was read completely; large initial combined tool output was truncated and the affected files were reread individually. `audit_evidence.json` records per-source line counts, SHA-256 and imports. Syntax success establishes parsability only. `audit_checks.py` intentionally removes external imports for isolated logic checks; those checks cannot establish SDK or model runtime correctness. `build_reports.py` renders this evidence and does not run the pipeline.
