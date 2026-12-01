# Pipeline verification

Audit: 2026-11-28T10:54:39.970474+05:30 (Asia/Calcutta). Baseline: `main` at `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`.

TASK01 only. Source and research artifacts preserved. No API calls, dataset downloads, model downloads, dependency installs, Git history changes, or TASK02 implementation. All invented control inputs live in `docs/task01/synthetic_fixtures/`; they are not research results.

| PASS | FAIL | PARTIAL | NOT TESTED (skipped) | BLOCKED | NOT APPLICABLE |
| --- | --- | --- | --- | --- | --- |
| 23 | 17 | 0 | 4 | 3 | 0 |

These are named audit checks, not a unit-test coverage claim. Expected defects are reported FAIL when a desired safety property fails, even when the reproduction itself executes successfully. A command exit code is separately retained; a Python exception caught in an isolated fixture is not represented as a real API execution.

## Execution contract

run_pipeline.py sequences acquisition → preprocessing → cases → Q&A → candidates → judge → similarity → merge. `subprocess.run([sys.executable, script], check=True)` runs synchronously in foreground, inherits logs and interpreter, and stops on a nonzero child exit. No shell=True, background helper or capture conceals live execution. `result` is unused. No preflight, explicit cwd, CLI argument forwarding, resource budgeting or full-pipeline checkpoint exists. Running from another directory can fail to find Scripts; acquisition writes relative to cwd. The runner has no main guard and would execute on import.

Repeat execution truncates raw/processed/cases, replaces QA, appends candidate/judge/similarity (using different completion keys), and refuses existing merged output without --overwrite. These policies are inconsistent for a full repeated run. Child scripts that only print failure counters return 0; check=True therefore cannot ensure logical success. The isolated injected candidate failure and zero-match merge demonstrate this gap. No live runner invocation was performed.

## Safe checks and outcomes

| Check | Status | Evidence |
| --- | --- | --- |
| syntax:run_pipeline.py | PASS | Compiled source in memory; no imports or top-level execution. |
| syntax:compute_similarity.py | PASS | Compiled source in memory; no imports or top-level execution. |
| syntax:generate_cases.py | PASS | Compiled source in memory; no imports or top-level execution. |
| syntax:generate_qa.py | PASS | Compiled source in memory; no imports or top-level execution. |
| syntax:get_data.py | PASS | Compiled source in memory; no imports or top-level execution. |
| syntax:merge_results.py | PASS | Compiled source in memory; no imports or top-level execution. |
| syntax:preprocess_data.py | PASS | Compiled source in memory; no imports or top-level execution. |
| syntax:run_judge.py | PASS | Compiled source in memory; no imports or top-level execution. |
| syntax:run_models.py | PASS | Compiled source in memory; no imports or top-level execution. |
| package:datasets | PASS | 4.8.4 |
| package:groq | FAIL | None |
| package:python-dotenv | PASS | 1.2.2 |
| package:sentence-transformers | PASS | 5.3.0 |
| package:torch | PASS | 2.13.0 |
| dependency consistency | FAIL | streamlit 1.55.0 has requirement pandas<3,>=1.4.0, but you have pandas 3.0.2.<br>torchaudio 2.6.0+cu124 has requirement torch==2.6.0+cu124, but you have torch 2.13.0.<br>torchvision 0.21.0+cu124 has requirement torch==2.6.0+cu124, but you have torch 2.13.0.<br> |
| torch import and device probe | PASS | {"torch": "2.13.0+cpu", "cuda_build": null, "cuda_available": false, "device_count": 0}<br> |
| GPU driver probe | PASS | NVIDIA GeForce RTX 4050 Laptop GPU, 6141 MiB, 5881 MiB, 610.91<br> |
| import:datasets | PASS | import OK<br> |
| import:dotenv | PASS | import OK<br> |
| import:sentence_transformers | FAIL | TIMEOUT |
| CLI help:generate_qa.py | FAIL | Traceback (most recent call last):<br>  File "B:\MLSE\JudgeBreakPoint\Scripts\generate_qa.py", line 8, in <module><br>    from groq import Groq<br>ModuleNotFoundError: No module named 'groq'<br> |
| CLI help:run_models.py | FAIL | Traceback (most recent call last):<br>  File "B:\MLSE\JudgeBreakPoint\Scripts\run_models.py", line 9, in <module><br>    from groq import Groq<br>ModuleNotFoundError: No module named 'groq'<br> |
| CLI help:run_judge.py | FAIL | Traceback (most recent call last):<br>  File "B:\MLSE\JudgeBreakPoint\Scripts\run_judge.py", line 10, in <module><br>    from groq import Groq<br>ModuleNotFoundError: No module named 'groq'<br> |
| CLI help:compute_similarity.py | FAIL | TIMEOUT |
| CLI help:merge_results.py | PASS | usage: merge_results.py [-h] [--judge-outputs JUDGE_OUTPUTS]<br>                        [--similarity-outputs SIMILARITY_OUTPUTS]<br>                        [--output OUTPUT] [--overwrite]<br><br>Merge LLM judge results with Sentence Transformer similarity scores and<br>compute disagreement metrics.<br><br>options:<br>  -h, --help            show this help message and exit<br>  --judge-outputs JUDGE_OUTPUTS<br>                        Judge results JSONL. Default: B:\MLSE\JudgeBreakPoint\<br>                        data\results\judge_outputs.jsonl<br>  --similarity-outputs SIMILARITY_OUTPUTS<br>                        Similarity results JSONL. Default: B:\MLSE\JudgeBreakP<br>                        oint\data\results\similarity_scores.jsonl<br>  --output OUTPUT       Merged output JSONL. Default: B:\MLSE\JudgeBreakPoint\<br>                        data\results\merged_results.jsonl<br>  --overwrite           Overwrite the merged output file if it already exists.<br> |
| merge valid formulas | PASS | J=.8 C=.2 -> S=.6 D=.2 d=.2; synthetic only. |
| hash mismatch excludes stale match | PASS | No match; warning printed; exit 0. Hash matching works; nonzero policy tested separately. |
| zero-match merge signals failure | FAIL | Actual exit=0 |
| merge preserves or rejects invalid original scores | FAIL | Input J=5 C=2; output=[(1.0, 1.0)] |
| merge rejects nonfinite scores | FAIL | NaN/Infinity synthetic inputs emitted 1 successful rows. |
| merge rejects ambiguous duplicates | FAIL | Duplicate judge keys emitted 2 rows; latest similarity selected. |
| judge rejects NaN | FAIL | AST-isolated validate_score test. |
| candidate rejects null fields | FAIL | AST-isolated validate_case accepts null as string None. |
| judge rejects finite out-of-range | PASS | Synthetic score=2. |
| case loader rejects duplicate IDs | FAIL | AST-isolated loader; duplicate last occurrence wins. |
| candidate cache includes input fingerprint | FAIL | AST-isolated cache keys contain only case_id and model, irrespective of narrative/question/config changes. |
| QA limit preserves existing complete output | FAIL | AST-isolated main with inert client; two-row existing fixture replaced by one-row output. ======================================================================<br>Generating questions and reference answers<br>======================================================================<br>Input : B:\MLSE\JudgeBreakPoint\docs\task01\synthetic_fixtures\qa_input.jsonl<br>Output: B:\MLSE\JudgeBreakPoint\docs\task01\synthetic_fixtures\qa_existing_output.jsonl<br>Model : openai/gpt-oss-120b<br><br>[1] SYNTHETIC_0: already has Q&A, preserving it.<br><br>======================================================================<br>Q&A generation completed<br>======================================================================<br>Cases read        : 1<br>Q&A generated     : 0<br>Existing preserved: 1<br>Failed            : 0<br>Saved to          : B:\MLSE\JudgeBreakPoint\docs\task01\synthetic_fixtures\qa_existing_output.jsonl<br> |
| candidate main propagates exhausted failures | FAIL | AST-isolated main returns normally after injected failed request; failed row written. |
| handover availability | BLOCKED | PROJECT_HANDOVER.md absent in workspace and sibling archive. |
| real data reconciliation | BLOCKED | All eight expected artifacts absent: NOT VERIFIED — INPUT MISSING. |
| live API and provider model validation | NOT TESTED | No authorization for quota-consuming calls; SDK missing. |
| real embedding execution | NOT TESTED | No input artifacts; no model weight download authorized. |
| live pipeline | NOT TESTED | Acquisition and API side effects; explicitly excluded by authorization. |
| Sheshnag execution | NOT TESTED | No remote access or resource evidence supplied. |
| CIM CPU/RAM detail | BLOCKED | Get-CimInstance Win32_Processor/Win32_OperatingSystem denied by environment. |
| current tracked-file secret pattern scan | PASS | Matches (locations only): [] |
| tracked source preserved | PASS | All 11 initially tracked files unchanged. |

## Safety and limitations

All nine baseline scripts compiled **in memory** with compile(), leaving source and bytecode caches untouched. Source import/dependency inventory used AST. --help was attempted only for the five scripts with guarded main and argparse; acquisition, preprocessing, case generation and the runner were not executed with --help because they execute work at module top level. Standalone package import probes had Hugging Face offline flags enabled and did not instantiate models.

No pre-existing test suite was available. The retained audit checker supplies independent synthetic controls for merge/formulas, invalid scores, identity, duplicates, null validation, QA truncation and process failure signaling. AST-isolated modules have selected dependency imports removed and client/request functions replaced only in memory; no source file is changed. This validates local logic only, not live SDK contracts. Similarity tensor math was inspected statically; actual SentenceTransformer inference, GPU timings, throughput, cost, full pipeline, live models and Linux/Sheshnag remain unverified.

Reproduce allowed checks from project root: `python -B docs/task01/audit_checks.py`, then `python -B docs/task01/build_reports.py`. These overwrite only their own audit evidence and explicitly synthetic fixture outputs; do not use them to replace research data. Counts describe the recorded audit run, not future environment states.
