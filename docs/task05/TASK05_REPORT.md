# TASK05 - pipeline scheduling and recovery

29 November 2026 (Asia/Calcutta). **COMPLETED.** The narrowly authorized F03_B
recovery succeeded. Final coverage is 100 candidate responses, 100 semantic pairs,
200 judge evaluations and 200 merged records across the existing 50 authored
cases. The original TASK04B snapshot remains unchanged.

The separate allowance permitted two additional attempts for each of the missing
Qwen generation and its GPT-OSS/Qwen judge evaluations, six total. Actual usage:
**3 attempts, 3 successful completions, 0 retries, 0 provider errors**. The original
candidate's two failed attempts were retained; no historical counter was reset.
The dispatcher was restricted to the three derived recovery request identities.
All **297 successful provider outputs and 99 semantic pairs** from TASK04B were
reused. Only **one** new semantic pair was encoded with the existing pinned MPNet
revision on offline CPU. No reference generation or completed inference repeated.

Recovery used the existing Qwen candidate configuration, GPT-OSS baseline judge
and Qwen second judge without parameter/prompt substitution. Current authenticated
model access and the Free ($0) plan, inherited 30 RPM / 1K RPD / 8K TPM / 200K TPD
limits were checked. Conservative prior-use accounting covered the worst recovery
allowance. No paid upgrade, new model download or environment setup occurred.
Exact invoice cost remains unavailable; no fee amount was invented.

Recovery wall time including checkpoint seeding, cold imports/encoding and
refreshed analysis was **144.081 s**. SDK network wall time was **3.214 s**, recorded
quota wait **0.000 s**, and actual usage **2,503 tokens**. The encoder constructor
took **3.044 s**; the complete one-pair semantic job took **111.969 s**, including
cold library imports and preparation. The final analysis and 46 PNG/SVG figure
pairs are in `experiment_runs/task05_recovery_v1/`. The small recovery is not a
controlled live throughput benchmark.

The scheduler now uses explicit dependencies and all eight requested states:
PENDING, READY, RUNNING, SUCCEEDED, RETRYABLE, EXHAUSTED, BLOCKED_DEPENDENCY and
UNKNOWN_OUTCOME. A readiness query checks quota/cooldown without reserving or
sleeping. Other ready model/local jobs can execute while one model is blocked;
only when none is ready does it wait for the earliest eligible time. Candidate
and judge roles share the same model quota state. Execution remains sequential
and foreground, with one durable budget and no hidden SDK retries.

Actual Retry-After/token-reset responses constrain readiness. Fresh narrower TPM
response evidence can impose a lower effective request rate for up to 300 seconds;
it is restored with the remaining lifetime on resume and is not assumed permanent
or confused with a byte/output-cap restriction. Actual token usage replaces
planning reservations; failures/unknown outcomes keep conservative reservations.
Global, per-job, request and daily token limits remain enforced.

Checkpoint results are published atomically before SUCCEEDED state. Input/model
and dependency hashes invalidate affected caches and descendants while retaining
unrelated successes. Corrupt states/results fail closed. Interruptions before a
new dispatch do not create an attempt. Interruptions after dispatch, transport
timeouts and connection loss preserve an UNKNOWN_OUTCOME reservation rather than
silently succeeding or automatically retrying; dependents remain blocked until
explicit reconciliation. The original provider ledger is never reset.

Final status: **400 planned jobs, 400 succeeded, 0 pending, failed, blocked or
unknown** (300 provider-output jobs plus 100 semantic jobs). Counts, original
C/J/S/D/d arithmetic, actual unreviewed provenance and every prior merged
measurement were checked. All **206 archived TASK04B run files** still match the
accepted archive's hashes. The updated run has its own allowance, checkpoint,
results, reconciliation, analyses and provider ledger.

Read-only status command:

```powershell
.venv/Scripts/python.exe -B -m Scripts.job_status --checkpoint experiment_runs/task05_recovery_v1/checkpoint.json
```

**SIMULATED scheduler benchmark - not live Groq throughput.** Both policies used
the same 16 arrivals/dependencies, model limits, initial cooldown, deterministic
429 event and service times.

| Measurement | Blocking FIFO reference | Ready-job selection |
| --- | ---: | ---: |
| Simulated completion time | 56.6 s | 46.6 s |
| Simulated quota waiting | 40.5 s | 30.5 s |
| Measured host scheduler overhead | 0.150 s | 0.397 s |
| Completed jobs | 16 | 16 |
| Retried jobs / provider attempts | 1 / 17 | 1 / 17 |
| Duplicate successes | 0 | 0 |
| Failed / unresolved jobs | 0 / 0 | 0 / 0 |

Ready selection saved 10 simulated seconds (1.215x virtual-time ratio); checkpoint
bookkeeping increased measured host overhead in this run. This demonstrates
head-of-line waiting avoidance under the stated simulation, not a live API
speedup. Results and clearly labeled simulated checkpoints are under
`docs/task05/simulation/`; they are separate from actual research artifacts.

Offline deterministic tests cover rate limits, independent/shared model clocks,
dependency failures, before/after-dispatch interruption, uncertain transport
outcomes, partial resume, duplicate prevention, exhausted/global/daily budgets,
stale inputs/model configurations, corrupt results/states and reconciliation.
Final targeted checks: **29 passed**. Final complete regression after the last
source change: **265 passed, zero failures/errors/skips, 50.52 s**, retaining the
247-test baseline and adding 18 TASK05 tests. A provisional 264-test suite had
passed before the final timeout safeguard was added; the release evidence is
`regression_final.xml`. No live quota was used for failure injection. Dependencies
were unchanged, so installation/pip checks were not repeated.

References remain DRAFT_UNVERIFIED, human H labels unavailable and scientifically
validated breakpoint claims disabled. Recovery does not establish confirmed judge
failure. Original prompts, input/reference isolation, case identities, source
families/partitions, source governance and equations were preserved. No Reddit,
challenge study, GPU optimization, FastAPI/database work, 50,000-call experiment,
deployment or Git push was performed. No remaining blocker. Stop after TASK05.

Review archive: `B:/MLSE/JudgeBreakPoint_TASK05_REVIEW.zip`, with external integrity,
size and SHA-256 receipts. Credentials, private account configuration, environments,
weights, caches, temporary data and previous archives are excluded.
