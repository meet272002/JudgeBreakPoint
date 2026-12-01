# TASK08 — SQLite integration

Completed 30 November 2026 (Asia/Calcutta). SQLite is a rebuildable query projection; historical files, immutable definitions, checkpoints and provider ledgers remain authoritative. No dependencies, inference calls, downloads, GPU work or historical result modifications.

Schema version 1 contains 13 tables: migrations, datasets, cases, experiments, candidate outputs, judge evaluations, semantic comparisons, merged evaluations, jobs, attempts, metrics, artifacts and hardware benchmarks. Initial migration is transactional; unknown versions are rejected. Foreign keys link actual merged records to the same experiment's evaluator/candidate identities. Unique keys, score/formula checks, parameterized queries and filter/order indexes enforce the projection contract. WAL and a 2-second busy timeout bound local contention. Artifact rows contain metadata only; images remain on disk.

Import validates frozen dataset membership, role result contracts, immutable configuration fingerprints, case/context identities, candidate/reference hashes, evaluator linkage and exact source C/J/S/D/d values. Request message payloads and private authorization/provenance records are omitted from the query projection. Corrupt scientific records are rejected without repair. Actual exploratory mode, MOCK results, synthetic database fixtures and hardware measurements stay distinct.

| Snapshot | Candidates | Judges | Similarities | Merged | Canonical |
|---|---:|---:|---:|---:|---|
| TASK04A | 10 | 10 | 10 | 10 | No |
| TASK04B | 99 | 198 | 99 | 198 | No; original partial |
| TASK05 | 100 | 200 | 100 | 200 | Yes |

These snapshots overlap and must not be summed as independent observations. The index also contains 50 cases, 400 existing TASK05 jobs, 324 records from the three snapshots' own authoritative provider ledgers, three saved metric bundles, 373 artifact metadata records and one TASK06 benchmark bundle. TASK05's own ledger has three recovery attempts; earlier reused calls remain in TASK04B's ledger, rather than being fabricated as new TASK05 attempts. TASK04A/B have no scheduler checkpoint and therefore no invented jobs. TASK06 accepted measurements/figures were not regenerated.

Both imports produced identical table counts and exact merged payloads. Initial conservative source scanning took 6.923/7.095 seconds; final structured-source import/reimport took 5.585/4.692 seconds and reproduced identical integrity/counts. Canonical equivalence checks cover all 200 complete merged records, including case IDs, configurations, request fingerprints, hashes and C/J/S/D/d. SQLite integrity is `ok`, with zero foreign-key errors. Injected interruption during rebuild rolled back to the previous complete snapshot. Backup, deliberate index-only deletion, restore and transactional rebuild reproduced the same counts and integrity. All 1,056 historical run files and `Scripts/api.py` match the accepted TASK07 hashes.

The existing 22 API operations retain their OpenAPI contracts. Dataset pages, experiment listing, evaluation filters/pages and saved metrics use SQLite. Warm pagination performs no JSONL read. Final/idle job status uses persisted aggregates after reconciliation. Active status keeps bounded authoritative progress reads while the worker publishes files; it does not chase changing multi-file snapshots. Existing foreground ownership, execution lock, attempt budgets, unknown-outcome behavior and explicit resume remain in place. LIVE stays disabled.

The concurrency test exposed Windows sharing violations during atomic checkpoint replacement after adding index readers. Publication and index reads now retry transient permission/sharing errors for at most one second, preserving the old output on persistent publication failure and never repeating the completed job. Active progress avoids heavy reconciliation; final status publishes the index after durable outputs. The bounded retry, old-file preservation and concurrent read/publication behavior have dedicated tests. Warm reads watch structured publications, excluding recursive figure scans; explicit import refreshes artifact metadata.

Final actual localhost verification passed 47 checks over 32 requests, including byte-equivalent OpenAPI contracts, exact canonical rows, filters, saved metrics, persisted status and MOCK foreground/resume. Nine warm result requests measured median 74.079 ms, p95 106.028 ms. Before narrowing source scans, median was 289.352 ms, p95 297.116 ms. Both runs occurred during CPU verification and do not establish a universal throughput gain. The TASK07 5.504 ms cached-file baseline was faster for this small snapshot; reconciliation and connection overhead remain a limitation.

Final CPU regression: **361 passed, one existing CPU-build CUDA skip**, 362 cases, 207.25 seconds; targeted release: **25 passed**, 43.57 seconds. All 339 previous testcase identities are preserved, with 23 SQLite cases added. One existing deadline test now controls only the API clock until a durable mock attempt starts, avoiding a 100-ms filesystem-startup assumption; its original in-flight timeout, attempt-count and cached-resume assertions are unchanged. An earlier full run exposed that timing assumption and the Windows read-side sharing race (359 passed, two failed, one skipped); source fixes and focused tests justified the final complete rerun. No GPU tests were rerun in a CUDA environment.

## Bounded synthetic database measurements

Nine samples per query, 25-row pages, one local process. Values below include connection setup and a consistent count/page read transaction. p95 uses nearest rank and is the maximum of nine samples. These are database workloads with fabricated labeled records, not model evaluations or inference throughput.

| Rows | First page median / p95 ms | Deep page median / p95 ms | Import s | Database bytes |
|---:|---:|---:|---:|---:|
| 200 | 6.889 / 11.567 | 7.984 / 8.576 | 0.046 | 364,544 |
| 10,000 | 14.566 / 20.285 | 55.575 / 56.982 | 1.124 | 10,948,608 |
| 50,000 | 28.615 / 39.791 | 252.230 / 281.821 | 4.229 | 54,263,808 |

Candidate/judge filter median/p95: 7.852/8.570, 39.334/40.911 and 161.832/179.431 ms respectively. Domain/reasoning/disagreement filter: 6.964/7.678, 21.305/22.557 and 64.410/73.906 ms. Raw samples and query plans are in [DATABASE_MEASUREMENTS.json](DATABASE_MEASUREMENTS.json).

Compatible fresh file parse/sort/page medians: 16.900 ms at 200 rows and 979.909 ms at 10,000; warm cached file sort/page medians: 0.930 and 16.761 ms. SQLite has connection/count overhead and is slower than cached file sorting on the smallest collection. The 50,000-row JSONL is 26,566,670 bytes, exceeding the existing repository's 8 MiB contract; an unlimited-file comparison was not invented. Deep OFFSET, matching counts and filtered sorting still grow with row count. No additional optimization or stress test was necessary for this task.

## Recovery and limitations

See [README](../../README.md#sqlite-projection-and-recovery) for init/import/verify/backup/restore/reconcile/rebuild commands. SQLite and filesystem publication are not atomic together. A database failure does not remove durable file results; reconcile or rebuild explicitly. Source signatures use size/mtime for warm reads; explicit import revalidates contents. Read-only source changes require inspection and explicit rebuild. Busy or unstable snapshots may require a retry. Backup/rebuild maintenance holds the existing execution writer lock.

Live dispatch remains deliberately untested and disabled. No hosted calls or embedding initialization occurred. References remain DRAFT_UNVERIFIED, human correctness labels unavailable, and exploratory disagreement cannot establish confirmed judge failure. No TASK09 work.

Final regression and real localhost HTTP counts are recorded in [DATABASE_VERIFICATION.json](DATABASE_VERIFICATION.json), with detailed HTTP requests and JUnit XML alongside it. All prior 339 regression cases are retained. The archive excludes operational and synthetic databases, credentials, operator tokens, environments, weights, caches and prior archives.
