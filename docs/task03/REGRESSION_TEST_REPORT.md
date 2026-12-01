# Regression and dependency verification

Final successful recorded suite: **188 passed in 22.17s**. All 149 original tests are retained byte-for-byte; new TASK03 tests add bounded sampling, pinned/mock gzip, schema/normalization/length/deduplication, privacy flags, redaction, domains/suitability, proposed labels, fabricated-flag rejection, review import/export/IDs/timestamps/independence/adjudication/kappa, frozen manifests/splits, missing-input/safe publication, full metadata propagation/cache refresh/stale merge, QC and CLI help controls. Network is blocked by the original autouse socket fixture. Existing prompt/reference/model-identity isolation tests still pass.

New reviewer records are synthetic test controls only. No actual person or project member is recorded as having reviewed a dataset. No automated test calls a source or LLM service. Positive human review outcomes remain unmeasured; contract tests cannot authenticate a person or validate rubric science.

Initial sandbox runs failed at pytest temporary-directory setup (Windows Access Denied), including a workspace basetemp attempt. An approved run with filesystem access exposed one legacy linked-fixture metadata digest compatibility issue; the interface was corrected without modifying the fixture or any original tests. Later complete runs passed. Raw command outcomes and timings are retained in commands.jsonl; failed setup attempts are not represented as product regressions or passing tests.

Isolated pip check: exit 0, No broken requirements found.. No dependencies were installed or changed. CPU environment preserved. GPU/provider/Linux/Sheshnag compatibility remains unverified.

preservation_verification.json checks 298 baseline files: none missing; prior tests/docs unchanged; production prompts/model configuration unchanged. Changed baseline paths are explicitly listed. No Git reset/clean/commit/push was performed. The working tree was already dirty at entry.
