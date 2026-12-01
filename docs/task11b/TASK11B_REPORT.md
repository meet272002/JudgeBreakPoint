# TASK11B — durable checkpoint optimization and full pipeline verification

30 November 2026 (Asia/Calcutta). **COMPLETED for primary targets; largest optional plan bounded/incomplete.** The 999 and 9,999 simulated-completion matrices finished end to end. The 49,998 plan was attempted and stopped at its declared 180-second scheduling limit. Zero hosted LLM calls, institutional connections, model downloads, dependency installations or GPU benchmarks. No TASK12.

## Confirmed costs and retained change

The original 99-output pilot recorded 463 checkpoint publications / 12,832,667 JSON bytes and 198 whole-ledger writes / about 5.63 MB. Checkpoint publication took 2.409 seconds: serialization 0.269, Python fsync 0.797 and atomic replacement 0.549 seconds, with remaining time in file operations/instrumentation. Attempt publication took 1.217 seconds; result publication 0.610 seconds. The scheduler called preparation 5,544 times for 132 jobs. Fresh execution did not repeatedly reload the checkpoint from disk: the repeated work was full serialization and in-memory job/ledger scanning. Initialization/validation were separately timed; later resume exposed per-result file validation costs.

New runs use a private SQLite job-state sidecar with **WAL + synchronous=FULL**, incremental changed-row updates, row hashes, plan binding and atomic transactions. The versioned JSON initialization manifest has a checksum; it is **not live job state**. Consumers use `Scripts.checkpoints.read_checkpoint` or `Scripts.scheduling.status`, and backend readers resolve it transparently. The original per-job result files still use unchanged atomic fsync/replace publication. RUNNING is committed before the worker; success is recorded only after the result publication.

New attempt ledgers append a checksummed, sequenced hash chain. Every reservation and outcome is individually flushed/fsynced; reservation completes before provider dispatch. Global/per-job ceilings include unknown attempts. Corrupt, reordered, truncated or orphaned events fail closed rather than authorizing retries. Event logs are bounded to 256 MiB. No reservation batching, unsafe repair or weakened synchronization was introduced.

Dependency adjacency, append-indexed attempt lookup and readiness heaps remove repeated whole-list scans. Only exact `QuotaGovernor` jobs with the same model/reservation amount share readiness; other governors get individual groups. Small ready requests cannot be hidden behind larger token reservations. Preparation is cached after immutable dependencies become available; cooperative stop checks remain at dispatch boundaries. Transient READY-only publications are coalesced into the next durable boundary, never an external request reservation.

Existing v1 checkpoints/JSONL ledgers are read and remain writable in their original formats. No historical checkpoint was migrated or rewritten. Legacy format still carries its old rewrite cost. The independent Sheshnag batch implementation is unchanged. SQLite changes are confined to isolated checkpoint sidecars; the existing application database retains 13 tables.

## Controlled before/after

Exact original scheduler/budget source copies are pinned to the accepted TASK10B archive. Final comparison uses **two serial separate-process repeats per implementation (5/6), alternating order**, same synthetic identities, dependency matrix, real durable BudgetedClient accounting, mock callbacks, failure-free pattern, simulated quota constraints, CPU environment and B:/MLSE filesystem. Repeats 1–4 are retained as profiling/development data and excluded from the comparison, including overlapping verification I/O. Instrumentation and resource-bound checks affect absolute timings; these are local software results, not production-provider throughput.

| Median, 99 outputs / 132 jobs | Original | Optimized |
|---|---:|---:|
| Scheduler wall seconds | 6.219 | 2.240 |
| Through database projection seconds | 11.214 | 6.908 |
| Checkpoint publication seconds, including persistence initialization | 2.382 | 0.682 |
| Completed outputs / scheduler wall second | 15.92 | 44.19 |

Measured scheduler speedup: **2.78×**. Checkpoint publication time fell **71.4%**. Both configurations preserve pre-dispatch attempt fsyncs and atomic result publication. SQLite C-level synchronization is included in measured FULL-commit duration; it is **not independently isolated as Python fsync time**. Initial state serialization, commit/sync, result publication, hash validation and preparation counts are in raw JSON/CSV. These data do not establish hardware power-loss guarantees.

## Progressive pipeline counts

| Planned outputs | Candidate / judge / semantic successes | Successful core jobs | Merged / SQL rows | Scheduler / through-projection seconds | Status |
|---:|---:|---:|---:|---:|---|
| 99 | 33 / 66 / 33 | 132 | 66 / 66 | 2.27 / 6.94 | COMPLETED |
| 999 | 333 / 666 / 333 | 1,332 | 666 / 666 | 21.01 / 25.12 | COMPLETED |
| 9,999 | 3,333 / 6,666 / 3,333 | 13,332 | 6,666 / 6,666 | 226.61 / 235.29 | COMPLETED |
| 49,998 | 3,364 / 3,364 / 3,364 | 10,092 | 3,364 / 3,364 | 180.03 / 186.16 | BOUNDED_STOP |

Each row uses the actual counts of that run (99 row is final repeat 6, not the comparison median). The largest fully complete matrix is **9,999 outputs / 13,332 jobs**. Its 6,666 strict merged records were inserted into the real SQLite projection path. The optional largest run completed **6,728 outputs / 10,092 jobs**; **16,666 pending + 39,906 blocked = 56,572 remaining core jobs**. Its complete subset produced 3,364 merged/projected rows. All matrices had zero failed jobs, unknown outcomes and duplicate successes; no retry was needed in these comparison workloads. Failure behavior is tested separately.

Simulated service / quota-wait / elapsed seconds for 9,999: **2,499.75 / 4,165.75 / 6,665.50**; actual scheduler wall was **226.61 seconds**. For the bounded largest run: **1,682 / 1,682 / 3,364** virtual seconds and **180.03 actual scheduler seconds**. Virtual pacing never physically slept for hours. Semantic jobs produce synthetic cosine values; they are not transformer inference. The original strict evaluator-aware merge and summary kernel (20 bootstrap repetitions) are used. Summary cold imports are included; complete scientific report generation is not benchmarked.

9,999 peak process RSS: **202.96 MiB**; working storage **122,663,365 bytes (116.98 MiB)**. Largest attempt: **216.09 MiB**, **116,248,216 bytes (110.86 MiB)**. Storage includes planned state, result files, ledgers, stage inputs/outputs, projection and live WAL before final connection close. It is not archive size or a maximum platform capacity. The largest attempt stores fewer completed outputs despite a larger plan. SQLite/event history can use more small-run storage than the old final JSON snapshot while greatly reducing rewrite volume.

Throughput stayed around 40–48 simulated outputs/s across completed sizes; 999→9,999 scheduler wall grew about 10.8× for 10× outputs. This limited series is consistent with roughly proportional growth under this workload, **not proof of asymptotic complexity**. Larger planned-state initialization, per-result atomic writes, per-attempt fsync, FULL commits and cache-file validation remain bottlenecks. Some progressive runs overlapped bounded test activity; only the small serial comparison supports a controlled speedup claim. Scheduling bounds are checked at job/preparation boundaries; initialization and cleanup can slightly exceed a limit. RSS is process-lifetime peak including analysis imports; wall fields exclude interpreter startup and final connection-close/report printing.

## Durability, recovery and compatibility

The final suite covers 17 new cases: pre-reservation interruption, durable reservation before dispatch, success-file recovery before state commit, transaction rollback, corrupted/truncated checkpoint and event data, legacy formats, exact attempt ceilings, stale plans, readiness equivalence, compaction and uncached API readers. Existing retry/dependency/unknown/stale/tamper cases remain.

Six real subprocess termination scenarios passed: after reservation, after dispatch, after result-file persistence, during uncommitted SQL work, torn event append, and while WAL TRUNCATE compaction was blocked by a reader. Unknown outcomes were not retried, persisted successes were reused, dependent jobs remained blocked and incomplete records never became successes. Corrupt event recovery fails closed. Compaction testing is process termination while blocked by a reader, not a power-loss test or proof about every filesystem failure.

The completed 9,999 run reloaded **13,332 successful jobs**, preserving **9,999 attempts and zero new dispatches**: ledger load 1.75 seconds; checkpoint/result validation 13.96 seconds; completed resume boundary 0.16 seconds. The optional bulk reload of the partial 66,664-job plan was stopped after slow individual result-file opens; stack diagnostics located the wait in `Scheduler.__init__` result loading. That full largest-plan reload is **not claimed verified**. Its checkpoint/results remain private and intact, and the verifier prohibited new dispatches. A default 60-second diagnostic bound now prevents an indefinite verification wait. Do not treat those interrupted diagnostics as successful timed comparisons.

Actual isolated localhost compatibility: **nine checks / 71 requests passed**, including one explicit three-job/two-attempt MOCK foreground run, status during execution, logs, metrics/results, completed resume, canonical 200 actual results and local Sheshnag information. The test server was stopped. No frontend source changed; all 14 prior tests, build/source/lock hashes and provider labels were preserved without rerunning frontend tests/build or eight browser journeys. The previous 50,000-row SQL benchmark was not repeated.

One final complete backend regression: **429 passed, one existing CUDA skip (430 cases), 135.31 seconds**. All 413 previous case identities remain. Focused development runs passed 81 existing cases and 15 initial new durability cases; all 17 final new cases passed in the regression. Existing Starlette/httpx deprecation remains. All 900 protected historical/benchmark files, scientific prompts/formulas/identities, Groq transport and Sheshnag-specific source match accepted hashes. Shared JSONL/checkpoint readers gained v2 support; scientific validators and atomic publication functions are unchanged.

## Reproduction and handover

Use the existing CPU interpreter from the repository root, a fresh isolated checkout/scratch state and an unused repeat number. Commands refuse existing workload directories; do not overwrite accepted evidence merely to review it.

```text
.venv/Scripts/python.exe -B -m benchmarks.task11b.run --variant original --completions 99 --repeat 100 --seconds 60
.venv/Scripts/python.exe -B -m benchmarks.task11b.run --variant optimized --completions 99 --repeat 100 --seconds 60
# Run small comparisons serially; verify each smaller matrix before the next.
.venv/Scripts/python.exe -B -m benchmarks.task11b.run --variant optimized --completions 999 --repeat 100 --seconds 120
.venv/Scripts/python.exe -B -m benchmarks.task11b.run --variant optimized --completions 9999 --repeat 100 --seconds 360
.venv/Scripts/python.exe -B -m benchmarks.task11b.run --variant optimized --completions 49998 --repeat 100 --seconds 180
.venv/Scripts/python.exe -B -m benchmarks.task11b.recovery
.venv/Scripts/python.exe -B -m benchmarks.task11b.verify_resume --target 9999
.venv/Scripts/python.exe -B -m benchmarks.task11b.report
```

Recovery/resume helpers refer to the recorded repeat-1 workload by design; they verify existing evidence, never authorize provider work. The report consolidator uses accepted comparison repeats 5/6. Raw measurements, pilot exclusions, input/harness hashes, recovered counts and figure sources are included. Private SQL sidecars, attempt events and per-job results remain under .local-tmp/task11b; unnecessary working databases and cached files are excluded from the archive.

For operators, always use `Scripts.scheduling.status(path)` or `Scripts.checkpoints.read_checkpoint(path)` for live state; a v2 JSON manifest's jobs array is initialization evidence only. New attempt JSONL marker files resolve through `Scripts.common.read_jsonl`. Do not hand-edit, truncate or delete marker/SQLite/WAL/event files to force retries. Legacy checkpoints stay v1 unless a separately authorized migration is developed. Sheshnag campus access remains deferred; its independent batch state machine was not changed. No actual scientific experiment is started by this task.

Review archive: B:/MLSE/JudgeBreakPoint_TASK11B_REVIEW.zip. Source, original comparison implementations, tests, raw CSV/JSON, six PNG/SVG figure pairs and verification are included. Credentials/operator tokens/private policies, environments, weights/caches, node_modules, temporary state/databases and previous archives are excluded. External receipts verify CRC, required files, member hashes, credential exclusion and SHA-256. Stop after TASK11B; no TASK12.
