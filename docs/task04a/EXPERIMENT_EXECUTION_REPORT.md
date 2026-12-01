# Execution report

**NOT STARTED — stopped at genuine human-review gate.** The task's live-success criteria are unmet. The owner stated reviews are unavailable. Credentials and required account/owner approvals are also absent. Preflight exited 2 with BLOCKED; it did not initialize a provider client or create an actual experiment directory.

| Stage | Planned | Actual TASK04A execution |
|---|---:|---|
| Reference generation | 0 | 0; reviewed authored references required |
| Candidate generation | 10 | 0; not attempted |
| Baseline judge | 10 | 0; not attempted |
| Provider attempts including retries | <=40 | 0; no reserved live dispatches |
| Real semantic comparisons | 10 | 0; no actual candidate responses |
| Successfully merged observations | 10 if all stages succeed | 0; no result artifacts |
| Real analysis figures | Eligibility dependent | 0 |

No candidate/judge/similarity/merged JSONL, fabricated reconciliation, empty live-results tree or research plots were created. Failed/pending live-job metrics are unavailable because no live run was initialized; a missing prerequisite is not a model/API failure. The prior mocked TASK03B records remain historical software controls and were never copied into live result files.

Focused corrections from source inspection: durable provider-attempt reservations before dispatch, shared total allowance across candidate/judge stages, per-logical-request retry limits, counted uncertain/interrupted attempts, immediate budget exhaustion without another retry, immutable-input resume checks and existing stage success-cache reuse. SDK retries remain disabled. Two logical judge jobs may have identical hidden-identity wire inputs; the ledger distinguishes their logical request identities without leaking them into model prompts. A completed matching analysis can be inspected/resumed without new provider work. No live-provider verification of these paths is claimed; offline regression covers the safeguards.

The TASK04A-tagged gate also fixes the proposed five/two/one matrix and seals the actual candidate/judge parameters, templates and judge schema in runtime_contract_sha256. Changed settings require a fresh digest/owner decision. Existing production qa_v1/candidate/judge prompts and C/J/S/D/d formulas are unchanged. Review acceptance rejects stale corrections and inconsistent status fields.

Read-only command (expected BLOCKED now; use a new output report path):

```powershell
.venv/Scripts/python.exe Scripts/experiment_preflight.py --config config/experiments/task04a_smoke_v1.json --output .local-tmp/task04a-preflight.json
```

Exact future commands, **NOT EXECUTED and not authorized by this report**:

```powershell
.venv/Scripts/python.exe Scripts/run_experiment.py --config config/experiments/task04a_smoke_v1.json --execute
# Only the same authorized, immutable interrupted run and remaining allowance:
.venv/Scripts/python.exe Scripts/run_experiment.py --config config/experiments/task04a_smoke_v1.json --execute --resume
```

Current output location proposed by the existing runner is experiment_runs/task04a_smoke_v1 (ignored), separate from mocks; it has not been created. The task's data/experiments path was a suggestion, not a reason to move established runner storage. Preserve any future completed attempts/failure evidence. Unknown interrupted dispatches conservatively consume allowance; do not infer that they were billable completions. Stop and seek new owner authorization if allowance is exhausted. Single-writer use is required; no multi-process transactional guarantee is made. The full fifty-case pilot, constructed-response experiment and TASK04B were not executed.
