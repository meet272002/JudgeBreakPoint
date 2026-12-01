# Output and recovery policy

Audit/remediation timestamp: 2026-11-28T11:33:28.014922+05:30 (Asia/Calcutta). Baseline: main at `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`.

TASK01B only. TASK01 artifacts are preserved. No live completions, dataset regeneration, model weights, remote deployment, push or TASK02 analysis. Tests use synthetic controls and mocked clients.


One foreground writer per output is supported. Final output is written to a uniquely named temporary in the destination directory, flushed/fsynced and atomically replaced. Failed serialization, initialization, validation or atomic replacement leaves the prior final file intact. Only temporary files owned by the writer are cleaned. No database transactions, multi-file atomic commit, distributed locks or full concurrency recovery is claimed.

Acquisition/preprocessing/cases/merge refuse existing destinations by default. Incremental candidate/judge/similarity preserve prior evidence and use validated full-request fingerprints. Each completed request/batch is recorded atomically in OUTPUT.attempts.jsonl; successful pending attempts can resume after another failure. Failure leaves final output untouched and returns nonzero. Failed attempt history remains inspectable; an interrupted in-flight request has no fabricated completion. Initialization failures cannot delete a prior result.

Q&A --limit counts newly selected work, skipping matching complete output and preserving unrelated rows. Regeneration requires --overwrite --allow-replace; both are deliberate CLI authorization. The same two switches are required for other intentional replacement. QA failed/incomplete requests are distinguished from successful records through failure/pending ledgers; successful generated content is validated before publication. On failure no partial final snapshot is published. QA pending work is retained for explicit recovery and is not auto-promoted. Legacy/incomplete main QA files fail validation and require new destinations or reviewed migration. Keyboard interruption and mocked generation failures preserve previous output in tests.

JSONL reject/filter/failure ledgers append through atomic snapshots and avoid raw diagnostic text. Output path aliasing input is rejected. A merge report is written even when a merge fails, and output_published remains false. Report/data are separate atomic files: readers must check reconciliation after each run, rather than treating an old output's existence as new success. Strict merge is default; allow-partial is explicit and zero matches/ambiguity always fail.

Existing real artifacts were neither present nor overwritten during TASK01B. tests/ creates only synthetic pytest temporary data. TASK01 synthetic controls and audit files are historical, hash-preserved evidence and are not rerun with the changed source.
