# TASK11 — bounded local scalability and bottleneck analysis

30 November 2026 (Asia/Calcutta). **PARTIAL:** bounded testing and small fixes are complete. The full 999-completion matrix reached its 45-second software limit; 9,999/49,998-completion matrices were deferred. All provider and encoder outputs here are deterministic synthetic data, never LLM inference. Zero hosted calls, Sheshnag connections, downloads or GPU benchmarks.

## Pipeline measurements

One candidate and two judges per synthetic case, plus one semantic job. The real scheduler, quota governor with simulated clock, per-job result publication, atomic/fsynced checkpoints, strict merge, summary-analysis kernel and SQLite insert path were used. A deterministic JSONL ledger exercises scheduler attempt limits; this is not a network/BudgetedClient or transformer throughput test. Analysis uses 20 bootstrap repetitions.

| Target cap | Planned provider outputs | Completed candidates / judges / semantics | Successful jobs | Complete cases / merged rows | Result |
|---|---:|---:|---:|---:|---|
| 100 | 99 | 33 / 66 / 33 | 132 | 33 / 66 | COMPLETED |
| 1,000 | 999 | 212 / 211 / 211 | 634 | 105 / 210 | BOUNDED_STOP |
| 10,000 | 9,999 | Not executed | — | — | Deferred: measured local bottleneck |
| 50,000 | 49,998 | Not executed | — | — | Deferred: measured local bottleneck |

Largest fully completed matrix: **99 simulated provider outputs / 132 total jobs**. Largest bounded execution: **423 provider outputs / 634 successful jobs** in a 1,332-job plan; zero failed, unknown or duplicate-success jobs, 332 pending and 366 dependency-blocked jobs. Its 105 complete cases produced 210 strict merged rows. Pending/blocked jobs are not failed outputs. Checkpoints and job results remain private and preserved; raw checkpoint/ledger copies and result hashes accompany this report.

| Actual local stage | 99-output matrix | 999-output plan, bounded |
|---|---:|---:|
| Scheduler wall seconds | 3.782 | 45.063 |
| Initialization seconds | 0.024 | 0.234 |
| Checkpoint publication seconds | 2.487 | 25.255 |
| Other scheduler seconds | 0.883 | 17.740 |
| Synthetic callback + durable ledger seconds | 0.389 | 1.834 |
| Strict merge seconds | 0.094 | 0.183 |
| Summary analysis seconds | 4.951 | 4.461 |
| Projection insertion seconds | 0.027 | 0.055 |
| Outputs / scheduler wall second | 26.177 | 9.387 |

Simulated service / quota waiting / elapsed seconds: **24.75 / 40.75 / 65.50**, and **105.75 / 105.50 / 211.25**. Those virtual seconds do not contribute physical waiting. The measured wall fields concern the scheduler stage; merge/analysis/import are separate. They exclude interpreter startup and fixture construction. Analysis includes fresh-process NumPy/SciPy imports. Process-lifetime peak RSS, including analysis/imports: **95.50 / 100.75 MiB**. Working-state storage: **1,121,107 / 3,814,889 bytes**.

The scheduler published 462 checkpoints for 132 successes and 2,114 for 634 successes. Full-checkpoint writes consumed 65.8% and 56.0% of scheduler wall time respectively; repeated job/ledger scans account for substantial additional overhead. This supports stopping the progressive test before larger matrices. No new scheduler architecture, batching of durable publications or reduced recovery safeguards was introduced.

## API, storage and pagination

One separate SQL database contained three explicitly MOCK experiments with 200, 10,000 and 50,000 rows. The benchmark adapter bypasses historical file reconciliation; real FastAPI read routes and Store queries remain in use. This isolates SQL/API cost and does not measure projection source scanning. Each concurrency/size cell sent 36 or 50 requests spanning experiment listing, first/middle/deep result pages, candidate/judge/disagreement filters, metrics and status. **474 requests, zero errors.** Small bounded samples and warm caches do not establish sustained capacity.

| Readers, 50,000 rows | Median / p95 / p99 ms | Requests/s |
|---:|---:|---:|
| 1 | 60.2 / 84.7 / 149.4 | 19.23 |
| 5 | 129.9 / 316.1 / 354.0 | 31.83 |
| 10 | 195.0 / 351.8 / 371.2 | 44.57 |
| 25 | 614.2 / 985.8 / 1081.2 | 35.60 |

HTTP server sampled peak RSS: **89.20 MiB** (20 ms sampling). Whole database sizes after cumulative 200 / 10,200 / 60,200 rows were **520,192 / 19,132,416 / 112,074,752 bytes**, before the new index. The three insert stages took 0.044 / 1.443 / 9.790 seconds. These are cumulative file sizes, not independent per-experiment storage estimates. Final indexed fixture: **122,486,784 bytes**. Databases and WAL files are excluded from the archive.

Deep pagination originally fetched preceding row data to evaluate predicates. An additive schema-v1 covering index alone did not change SQLite’s original chosen plan; the retained fix first selects page rowids from the covering index and fetches only those JSON payloads. Order, filters, exact total and same-transaction count/page consistency are preserved. At 50,000 rows, offset 49,900 median fell **206.44 → 71.99 ms (2.87×)**; middle-page median **124.58 → 59.11 ms**. Five samples per page, IQR shown in figures. First-page median increased **32.31 → 39.87 ms**; no universal speedup is claimed. OFFSET/count still scale linearly; 25 readers showed increased contention. Raw timings and EXPLAIN plans are retained.

## Recovery and dashboard

The 24 targeted tests cover rate limits, timeout/unknown outcomes, attempt exhaustion, dependency failures, stale/tampered checkpoints, duplicate prevention, partial resume, cycles, daily quotas, and equivalent SQL ordering/filters on existing schema-v1. An actual child process exited abruptly with code 23 after one success and an unknown second dispatch. Restart preserved the success, left the unknown unretried and blocked its child; only two attempts existed. A separately rebuilt synthetic 200-row projection matched exactly and passed integrity checks. This was not a historical reimport.

A tracked synthetic foreground HTTP request completed 20 jobs while five status readers issued 100 queries (95 observed active execution). No detached inference worker was created. The benchmark fixture initially lacked a checkpoint schema, failed locally before dispatch and was corrected before this successful check.

Headless Chrome verified the real synthetic server: **10 checks passed**, including complete n=200 charts, explicit >5,000 chart rejection, 50,000-row explorer pages, next-page offset, filtering to 25,000 candidates, bounded network requests and a 6.8 ms animation-frame response. No post-selection JavaScript exceptions/console API errors. The fixture contains no canonical experiment; initial default TASK05 requests are outside the measured synthetic selection and no canonical data is supplied or relabeled.

The confirmed UI blocker was that the chart collection limit also hid the server-paginated explorer. The explorer now renders independently, with a clear aggregate-limit notice. Filters can use the page/catalog when aggregate rows are unavailable. MOCK overview counts now say “Synthetic evaluations.” Large aggregate charts remain intentionally unavailable; no page sample is presented as the complete experiment. Existing visual design is preserved. Actual before/after screenshots were inspected; no layout or label issue was found in the final 1,440 px view. The synthetic server was stopped and all fixture state/profiles remain isolated under .local-tmp/task11.

## Verification and reproduction

**374 backend tests passed, one existing CPU/CUDA skip (375 cases, 193.38 seconds); one complete regression run.** All 369 previous backend/deployment case identities remain. **12 frontend tests passed; final TypeScript check and production build passed.** Node/esbuild initially hit sandbox spawn EPERM; host-access retries passed without installing dependencies. Existing Starlette/httpx deprecation and Vite bundle-size advisory remain. Hashes verify 900 accepted historical/benchmark files unchanged, including canonical actual results. Six measured PNG/SVG pairs are in figures/.

From the repository root with the existing CPU interpreter, use a **fresh private TASK11 scratch directory/check-out** for new measurements; seed/pipeline commands reject duplicate publications. Do not overwrite accepted evidence or rerun these commands merely to review it.

```text
.venv/Scripts/python.exe -B -m benchmarks.task11.pipeline --target 100 --seconds 45
.venv/Scripts/python.exe -B -m benchmarks.task11.pipeline --target 1000 --seconds 45
.venv/Scripts/python.exe -B -m benchmarks.task11.http_load seed
.venv/Scripts/python.exe -B -m benchmarks.task11.http_load before
.venv/Scripts/python.exe -B -m benchmarks.task11.http_load after
.venv/Scripts/python.exe -B -m uvicorn benchmarks.task11.server:app --host 127.0.0.1 --port 8011 --workers 1 --no-access-log
# Separate foreground client terminal, while the isolated server is running:
.venv/Scripts/python.exe -B -m benchmarks.task11.http_load load
.venv/Scripts/python.exe -B -m benchmarks.task11.foreground_check
node benchmarks/task11/browser.mjs
.venv/Scripts/python.exe -B -m benchmarks.task11.recovery
.venv/Scripts/python.exe -B -m benchmarks.task11.report
```

The “before” query must run against the accepted TASK10 Store implementation; “after” uses current source. SQL plans/raw samples document the measured comparison; current code alone cannot reproduce an old implementation. Build the current frontend before browser checks in a fresh checkout. Server seeding is explicitly SQL-fixture-only, never the normal production startup. Bound runs and shut down the isolated process after use. No credentials or hosted providers are required.

Review archive: B:/MLSE/JudgeBreakPoint_TASK11_REVIEW.zip. Current source/config/tests, production static assets, raw timing CSV/JSON, checkpoint evidence, figures and reports are included. Credential/token values, environments, node_modules, model weights/caches, private working state, operational database binaries and previous archives are excluded. External receipts verify CRC, member hashes, required files, credential exclusion and SHA-256. Stop after TASK11; no later task or large-scale inference authorized.
