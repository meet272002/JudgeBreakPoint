# TASK04A - actual exploratory experiment

Completed 28 November 2026, 23:22:45 Asia/Calcutta, in EXPLORATORY_UNREVIEWED mode.
All five authorized authored cases were processed once successfully with both
candidate configurations. References remain DRAFT_UNVERIFIED; human H labels are
unavailable. No confirmed judge failure or validated breakpoint is claimed.

| Actual output | Count |
| --- | ---: |
| Candidate completions | 10 |
| Judge completions | 10 |
| Actual provider completion dispatches | 20 |
| Network retries / provider errors | 0 / 0 |
| Durable reservations / approved ceiling | 26 / 40 |
| Local pre-dispatch rejections | 6 |
| Successful semantic comparisons | 10 |
| Merged records | 10 |
| Generated figures | 14 PNG + 14 SVG |
| Ineligible/skipped figure types | 4 |
| Reference-generation calls | 0 |

Actual candidates: `openai/gpt-oss-20b` and `qwen/qwen3.8-27b` (five each).
Actual judge: `openai/gpt-oss-120b` (ten). Encoder:
`sentence-transformers/all-mpnet-base-v2`, pinned revision
`e8c3b32edf5434bc2275fc9bab85f82640a19130`, offline CPU using existing weights.
No downloads, environment recreation, model substitution or application-source
changes were made.

Mean J = **0.986500**, raw cosine C = **0.526415**, normalized S = **0.763207**,
absolute disagreement D = **0.223293**, signed disagreement d = **+0.223293**.
D ranged **0.100769-0.314821**. The judge was above the semantic proxy on all ten
observations. Mean D was 0.211595 for GPT-OSS 20B and 0.234990 for Qwen. These are
small-sample descriptive differences against unverified references, not error
rates or established model rankings. Original C/J/S/D/d formulas were preserved.

Measured elapsed time including interruption/recovery: **361.368 s**; measured
active invocation time: **300.951 s**. Quota pacing accounted for **230.995 s**.
CPU similarity stage, including imports/model loading: **30.735 s**; amortized
batch encoding only: **2.738 s**. Analysis/plot generation: **12.874 s**. Total
SDK network wall time: **13.828 s**, mean **691.377 ms/completion**. End-to-end
throughput, including interruption: **0.05535 completions/s** or **0.02767 merged
records/s**. Pipeline job latency includes local pacing; the separate SDK timing
receipt measures network-call wall time without that wait.

Actual token usage: **10,687 prompt + 3,479 completion = 14,166 total**.
Authenticated model listing succeeded (HTTP 200, 2.515 s); an earlier sandboxed
metadata connection failed without a completion call. The signed-in console
showed Free as the current $0 plan, 30 RPM / 1,000 RPD / 8,000 TPM / 200,000 TPD
for each selected model and no project overrides. No plan upgrade or spending
approval was used; an invoice amount was not inferred. See
[LIVE_ACCOUNT_VERIFICATION.json](LIVE_ACCOUNT_VERIFICATION.json) for direct
account observations and current documentation references.

A temporary execution-wrapper guard mistakenly treated a 4,096-token planning
allowance as a byte ceiling. It locally rejected three judge jobs twice each,
before SDK dispatch. The original ledger snapshot and all six rejection rows
were preserved. Recovery discounted only these proven non-dispatch events from
the per-job provider-attempt check, while retaining all reservations against the
40 ceiling and the two-actual-dispatch limit per job. It reused ten candidate and
seven judge successes and made only three remaining judge calls. No successful
job was repeated. See [the reconciliation](LOCAL_REJECTION_RECONCILIATION.json)
and both invocation timing receipts. The final ledger has 20 received responses
and six documented local rejections, with no unknown outcomes.

Existing analysis completed with ten eligible real rows. Four figure types were
skipped for eligibility; validated breakpoint analysis remains disabled.
Every generated SVG/PNG pair is present and marked exploratory/unreviewed.
Representative scatter and candidate-comparison plots were visually checked.
Counts, unique successful fingerprints, actual provenance and original arithmetic
were verified. No application-source changes required tests during this execution
resumption; the accepted **236 passed / zero failures, errors or skips** baseline
is retained. No new synthetic experiment or full regression rerun was performed.

Actual outputs, complete analysis, failure ledgers and figures are under
`experiment_runs/task04a_exploratory_v1/`. Machine-readable findings and timing:
[LIVE_RESULT_SUMMARY.json](LIVE_RESULT_SUMMARY.json),
[RUNTIME_AND_VERIFICATION.json](RUNTIME_AND_VERIFICATION.json).
Remaining execution blockers: **none**. TASK04B and larger studies were not run.
The final live review archive excludes credentials, private configuration,
environments, weights, caches and previous archives.
