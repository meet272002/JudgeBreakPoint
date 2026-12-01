# TASK04B expanded exploratory experiment

29 November 2026 (Asia/Calcutta). **PARTIAL**: all 50 existing cases were processed;
99/100 candidate responses, 198/200 judge evaluations, 99/100 semantic pairs and
198/200 merged records are available. There are 25 matched narrative families.
Automated schema, privacy-pattern and evidence-fragment consistency checks found
no exclusion flags; answerability remains a proposal, not independently verified.
No case or reference was regenerated. Source IDs, family and partition metadata
are preserved; Reddit and the 109-response challenge study were not processed.

Candidates: `openai/gpt-oss-20b` (50 responses) and `qwen/qwen3.8-27b` (49).
Judges: `gpt_oss_baseline_bounded` / `openai/gpt-oss-120b` and
`qwen_independent_proposed` / `qwen/qwen3.8-27b` (99 evaluations each). The Qwen
pilot on the five cached cases succeeded before expansion. There was no model
substitution. The Qwen judge evaluates its own candidate model on 49 responses;
this relationship is explicitly recorded, and configurations are kept separate.

There were **277 new successful completions + 20 identity-matching TASK04A
reuses = 297 unique successful completions**. New provider attempts and durable
reservations: **295/600**, including **18 HTTP 429 responses and 17 retry
attempts**. One Qwen generation, `AUTHORED_V1_F03_B`, failed after two actual
attempts. Its two dependent judge cells and one semantic pair are missing.
No retry limit was reset or bypassed. All other eligible jobs completed. Filling
these last cells requires a separately authorized change to that job's retry
allowance; no extra attempt was made. There are no unknown provider outcomes,
non-rate-limit provider errors or local pre-dispatch rejections.

Permanent corrections separate token estimates from byte lengths, validate before
reserving a provider dispatch, preserve global/per-job durable ceilings, disable
SDK retries, pace a shared single foreground client against verified quotas and
rate headers, honor Retry-After/token reset, and checkpoint exhausted jobs without
repeating successes or publishing an empty cache. Small alternating judge slices
allow capacity to refill while the other model is used. The initial expansion
checkpoint exposed the narrower provider rate constraint and exhausted-job edge;
validated successes were preserved across the corrected resume.

The token estimator uses three ASCII characters per token, conservative non-ASCII
UTF-8 handling and chat/schema overhead. It is a documented planning heuristic,
not exact tokenization or a byte ceiling. Actual usage replaces reservations;
unknown/failed dispatches retain conservative token reservations. RPD and TPD
headroom include a conservative pre-run usage buffer. The console verified a
current Free ($0) plan, 30 RPM / 1,000 RPD / 8,000 TPM / 200,000 TPD and no project
overrides. Some Qwen 429 bodies additionally reported a 1,000-TPM constraint;
server cooldowns were honored. Exact remaining daily totals were not exposed in
metadata/accessibility text. Known usage, the buffer and conservative reservations
remained below the verified daily ceilings. No upgrade or spending approval was
used. The console's $0.01 projected monthly cost was explicitly marked unbilled;
an invoice amount is unavailable.

| Judge configuration | n | Mean J | Mean C | Mean S | Mean D | Mean d | D > 0.20 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-OSS 120B baseline | 99 | 0.985354 | 0.598609 | 0.799304 | 0.197636 | +0.186049 | 48/99 (48.48%) |
| Qwen 3.8 27B | 99 | 0.974242 | 0.598609 | 0.799304 | 0.183703 | +0.174938 | 41/99 (41.41%) |

Scores were exactly 1.0 on 73/99 baseline evaluations and 86/99 Qwen evaluations;
98/99 and 87/99 respectively were at least 0.95. Signed disagreement was positive
on 98/99 and 97/99 evaluations. Neither judge flagged a reference conflict.
On 99 identical responses, mean absolute judge-score difference was **0.023535**;
Pearson r **0.739317**, Spearman rho **0.391576**, and agreement on the provisional
high-disagreement classification **90.91%**. These are descriptive statistics.

Mean D by candidate (all available rows): GPT-OSS candidate **0.190226** and Qwen
candidate **0.205198** under the baseline judge; **0.161438** and **0.206422** under
the Qwen judge. Matched-case contrasts use 49 complete candidate pairs and are
exported separately. Domain/reasoning tables, same-model relationship groups,
threshold sensitivity and score saturation evidence are retained in the existing
analysis outputs. These proposed metadata labels and correlated narrative-family
variants do not establish independent correctness, model rankings or bias.

All original equations are unchanged: C raw cosine; S=(C+1)/2; J judge score;
D=|J-S|; d=J-S. References remain DRAFT_UNVERIFIED and human H labels unavailable.
Every analysis keeps validated breakpoint claims disabled. Disagreement is not
confirmed judge failure.

Elapsed execution including checkpoint/interruption: **1,358.382 s** (22m38s).
Active invocations: **1,244.705 s**. Recorded quota pacing: **907.438 s**; SDK network
wall time: **181.861 s**, mean **653.513 ms per successful new response**. New usage:
**160,218 prompt + 44,954 completion = 205,172 tokens**. Throughput: **0.203919 new
successful completions/s** end to end, or **0.222543/s** during active invocations.

Compared with TASK04A, throughput was **3.68x** and recorded pacing per successful
completion fell from **11.550 s to 3.276 s**. Pacing still occupied **66.80%** of
elapsed execution, versus **63.92%** previously. Workload size, judge mix, reuse,
provider sublimits and interruption differ; this is not a controlled benchmark.

The existing pinned MPNet revision
`e8c3b32edf5434bc2275fc9bab85f82640a19130` ran offline on CPU. Ten semantic pairs
were reused and **89 newly encoded**, without repeating a successful pair. The
latest similarity stage took **25.307 s**; both checkpoint/resume similarity stages
totaled **88.493 s**, with **20.141 s** of new encoding. Pure model loading was not
separately instrumented; the measured loading/import/preparation residual is
68.352 s and is not presented as pure loading time. No new download, environment
recreation or dependency change occurred.

**46 actual PNG/SVG figure pairs** were generated: two separate judge analyses,
a stratified combined analysis and a paired-judge plot. SVG labels and PNG files
were checked; representative paired-score and judge-comparison plots were visually
inspected. Historical/partial plot snapshots are preserved locally and excluded
from the review archive.

Final targeted checks: **31 passed**. The complete suite ran once after final
source changes: **247 passed, zero failures/errors/skips, 35.17 s**, preserving
all 236 prior tests and adding 11 controls. Dependency checks/installations were
not repeated. Current actual artifacts, hashes, manifests, reconciliation reports,
request/failure/exhaustion ledgers, analyses and tables are under
`experiment_runs/task04b_expanded_v1/`. Reuse provenance links the untouched
TASK04A evidence. `RUNTIME_AND_VERIFICATION.json` contains detailed measurements.
The review ZIP excludes credentials, private account configuration, environments,
weights, caches and prior archives. TASK05 and the 50,000-completion study were
not started.
