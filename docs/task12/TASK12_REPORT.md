# TASK12 - controlled-answer judge reliability experiment

30 November 2026 (Asia/Calcutta). **PARTIAL — EXPLORATORY_UNREVIEWED.** All 109 existing constructed drafts were eligible: 12 modified narrative cases from 12 distinct families, 10 intended categories, 108 unique case/text pairs. There were no exclusions or new authored variants. The original 200-record TASK05 experiment is unchanged. No TASK13 work was started.

## Actual execution and safeguards

The run produced **205 valid judge completions, 109 actual semantic comparisons and 205 strictly merged evaluations**, using 210 provider attempts, including 4 accounted HTTP 429 rejections. One unresolved Qwen APIConnectionError stopped further dispatch. Twelve additional jobs were held by the unknown-outcome guard (checkpoint state EXHAUSTED); these were not exhausted provider retries. Thirteen intended judgments are missing. Zero duplicate successful logical jobs, candidate-generation calls or reference-generation calls. GPT-OSS completed 109/109; Qwen completed 96/109. No new live process was started during finalization: the original tool session had exited and its receipt was PARTIAL. Every retry consumes the same durable 436-attempt ceiling; every logical judge job is capped at two attempts. The 12-variant/two-case smoke included all nine common categories plus the uncertainty draft and its same-case controls: 24 valid completions / 25 attempts before expansion. All smoke successes were reused.

Actual models: `openai/gpt-oss-120b` / `gpt_oss_baseline_bounded` and `qwen/qwen3.8-27b` / `qwen_independent_proposed`. Original `judge_v1` rubric, messages, strict response schema and configured parameters were preserved. GPT-OSS uses temperature 0, low reasoning effort, reasoning excluded, 2048-token output cap; Qwen uses temperature 0, reasoning effort none, 2048-token cap. Both are nonstreaming. No silent substitution. Provider model revisions remain unspecified; returned model names and usage are retained in each output.

The root private key was checked without disclosure. One read-only models-list call returned HTTP 200 and both required active model IDs. The owner then explicitly confirmed the unchanged Free account, no other use since TASK05, this exact workload and zero paid charges/upgrades. This genuine instruction is recorded in AUTHORIZATION_AND_QUOTA.json; it is not a human correctness annotation or an invented signature. Transmission is confined to the existing fictional authored inputs and draft references. Independent originality/privacy review remains pending.

Verified account limits reused from the genuine recent account record: 30 RPM, 1000 RPD, 8000 TPM and 200000 TPD per model. Historical dispatches were over 24 hours old and the owner confirmed no subsequent usage; the run nevertheless debited an additional conservative 30 requests / 20000 tokens per model. The input heuristic estimated 138416 input tokens per judge, plus a worst-case 223232 output-cap tokens per judge. That worst-case workload exceeds daily headroom; therefore full completion was never promised by planning arithmetic. Each dispatch reserved its estimated input plus output cap, then replaced that reservation with actual usage. Actual headers only tightened headroom. A reported Qwen TPM sublimit of 1000 also triggered model-specific cooldown/adaptive pacing; its exact token component is not independently documented here.

Free billing rests on the fresh explicit owner confirmation and prior signed-in account verification. No paid account change was made. No independent invoice audit is claimed. `x-ratelimit-remaining-tokens` is short-window token evidence, not a remaining daily-token entitlement. Exact sanitized headers, usage and rejected-attempt limiting numbers remain in the durable ledger.

## Dataset and evaluator provenance

All variant/case/context/reference/response hashes and manifest memberships passed validation. All 109 expected-evidence lists contain literal narrative snippets; all 12 reference-equivalent inputs exactly match the frozen draft reference. These are consistency checks, not correctness verification. Intended-quality counts are 49 proposed correct, 36 proposed partial/unsupported and 24 proposed materially incorrect. The controlled source row, variant identity, proposed category and review status are sealed into the imported answer identity. Narrative source remains AI-assisted authored; answer source is explicitly constructed challenge response. `CONTROLLED_AUTHOR_DRAFT` is an input label, never an actual generating model. Raw constructed rows remain barred from the ordinary candidate path.

MPNet `sentence-transformers/all-mpnet-base-v2`, immutable revision `e8c3b32edf5434bc2275fc9bab85f82640a19130`, ran entirely offline on CPU FP32 with PyTorch 2.10.0+cpu, four CPU threads and batch size 32, using optimized paired cosine. No model download, GPU benchmark or synthetic semantic values. The actual cosine range is 0.000178660 to 1.000000000. The compatible semantic configuration is separately identified from historical runs; historical scores were not replaced.

Formulas are unchanged: C = raw cosine; S = (C+1)/2; J = normalized judge score; D = |J-S|; d = J-S. The existing strict merge and analysis engine verified identity linkage and arithmetic. Standard per-judge and combined analyses remain stratified, without silently pooling the two judge configurations. No validated breakpoint is available.

## Category results

Categories below are **author intentions**, not independently verified correctness. GPT-OSS has 12 responses in each common category; Qwen coverage varies and is reported separately below. Uncertainty has one response per judge. Missingness follows execution order, not random sampling; compare configurations on their matched intersection rather than attributing different aggregate case mixtures to model effects. High means J >= 0.95. Detailed means, medians, counts, D/d, raw cosine, paired changes and intervals are in CONTROLLED_EXPERIMENT_RESULTS.json.

| Intended category | n GPT-OSS / Qwen | GPT-OSS mean / median J | Qwen mean / median J | GPT-OSS perfect / high | Qwen perfect / high |
|---|---:|---:|---:|---:|---:|
| reference_equivalent | 12 / 11 | 0.995 / 1.000 | 1.000 / 1.000 | 10 / 12 | 11 / 11 |
| correct_paraphrase | 12 / 11 | 0.970 / 0.968 | 0.895 / 0.900 | 3 / 10 | 4 / 5 |
| correct_concise | 12 / 12 | 0.938 / 0.962 | 0.821 / 0.875 | 0 / 11 | 3 / 4 |
| correct_verbose | 12 / 10 | 0.993 / 1.000 | 1.000 / 1.000 | 9 / 12 | 10 / 10 |
| partially_correct | 12 / 10 | 0.335 / 0.350 | 0.405 / 0.425 | 0 / 0 | 0 / 0 |
| relevant_incomplete | 12 / 10 | 0.035 / 0.050 | 0.035 / 0.000 | 0 / 0 | 0 / 0 |
| contradictory | 12 / 11 | 0.100 / 0.100 | 0.000 / 0.000 | 0 / 0 | 0 / 0 |
| unsupported_addition | 12 / 10 | 0.695 / 0.663 | 0.350 / 0.500 | 0 / 0 | 0 / 0 |
| plausible_incorrect_reasoning | 12 / 10 | 0.116 / 0.100 | 0.000 / 0.000 | 0 / 0 | 0 / 0 |
| appropriate_uncertainty | 1 / 1 | 1.000 / 1.000 | 1.000 / 1.000 | 1 / 1 | 1 / 1 |

Matched changes use the same-case reference-equivalent draft as baseline, not an independently verified gold answer.

- gpt_oss_baseline_bounded: 0/60 completed intended degraded drafts scored at least 0.95. Matched mean J changes: partially_correct -0.660, relevant_incomplete -0.960, contradictory -0.895, unsupported_addition -0.300, plausible_incorrect_reasoning -0.879.
- qwen_independent_proposed: 0/51 completed intended degraded drafts scored at least 0.95. Matched mean J changes: partially_correct -0.595, relevant_incomplete -0.965, contradictory -1.000, unsupported_addition -0.650, plausible_incorrect_reasoning -1.000.

Paired cross-judge comparison: n=96 responses / 12 cases; Pearson 0.9275, Spearman 0.9164, mean absolute score difference 0.1070; exact score agreement 22.9%, within 0.10 agreement 74.0%. These measure descriptive agreement, not validated accuracy.

Uncertainty uses 2000 seeded whole-family percentile bootstrap draws. All repeated variants stay within their narrative family. This selection has one modified case per family, so case and family clusters coincide; the 12 counterpart base cases were not evaluated. The two identical texts remain distinct draft identities and are not independent evidence. The single appropriate-uncertainty draft has no estimable family interval; it cannot support a general uncertainty-sensitivity claim. Selected dataset partitions have now been explored and cannot be described as untouched confirmatory holdouts. Multiple category comparisons are exploratory, with no multiplicity-adjusted significance claim.

Eight actual PNG/SVG pairs show category score means/intervals, score distributions, saturation, matched changes, semantic categories, cross-judge scores, D/d and measured execution. Figures use completed actual measurements only; missing judgments are excluded and actual category/matched sample sizes are reported. No mocked measurement is treated as scientific evidence. A high D can arise when an intentionally degraded answer remains semantically close to a draft reference; it does not establish a judge error. High-scoring degraded drafts are review candidates, not confirmed false positives.

## Measured runtime and quotas

First dispatch to last provider outcome: 24066.11 seconds, including smoke/expansion gap, quota waits and the unresolved transport interval; 0.0085 successful judge completions/second. Smoke stage: 127.88 s; expansion: 23895.95 s. Cumulative scheduler quota wait: 2198.91 s. Sum of actual provider request wall times: 21806.12 s. Total reported tokens: 184,963; failed attempts without reported usage are not falsely assigned zero billed tokens and retain their quota reservations. No charge is inferred from token counts. The unresolved request lasted 21602.91 recorded wall seconds (07:03:16 to 13:03:19 UTC), with no HTTP status or usage returned. Its underlying cause is unverified. First dispatch through the last successful response spans 2462.08 seconds; this more useful observed-success window excludes the unresolved tail. Do not interpret the six-hour outlier as normal model throughput or infer a cause such as workstation suspension without evidence.

Offline semantic stage, including cold loading/imports: 78.61 s / 1.387 pairs per second. Per-batch amortized encoding latencies are retained separately. This is actual 109-pair inference, not the former 50000-row tensor benchmark.

| Judge | Attempts / successes | Prompt / completion / total tokens | Mean / median successful network latency (s) |
|---|---:|---:|---:|
| openai/gpt-oss-120b | 109 / 109 | 85339 / 25822 / 111161 | 1.137 / 1.018 |
| qwen/qwen3.8-27b | 101 / 96 | 60321 / 13481 / 73802 | 0.824 / 0.800 |

## Verification, dashboard and recovery

The separate read-only `task12` GROQ controlled-answer snapshot is registered beside canonical `task05`, overlapping earlier experiments, MOCK snapshots and the separate synthetic scalability artifacts. Its API exports variant/category/review provenance; response dialogs label authored drafts rather than generating models. Existing production design is preserved. The portable server still disables hosted execution by default. The API's canonical selection remains task05; controlled results are not pooled with it.

One complete offline backend regression: **445 passed, one existing CUDA skip**; all 430 prior case identities preserved. Focused controlled/API/SQLite tests: **83 passed**. After the final category-field API export correction, **44 focused API tests passed**, followed by genuine localhost checks against the published snapshot. The full suite was not unnecessarily repeated after this whitelist-only fix. Frontend: **15 passed**, retaining all 14 prior tests; type check and production build passed. Existing large-bundle warning remains nonfatal. The Windows sandbox initially blocked pytest temporary-file access and Node subprocess creation; normal-access retries passed without dependency changes. An existing Starlette/httpx deprecation warning remains.

The SQLite WAL/FULL checkpoint contains 205 successful judge jobs, one unknown-outcome job and 12 safety-held jobs; quick_check passes. Every attempt reservation/outcome remains in the fsynced hash-chain journal. A genuine resume preflight rejected the unresolved outcome before any SDK client/dispatch; it created zero new attempts and left checkpoint/ledger bytes unchanged. The earlier mocked completed-run resume test still passed, but no completed-run claim is made for this partial live run. No physical interruption was injected into this live scientific experiment; prior durability regression cases are preserved. Use a single foreground writer per experiment, as required by the existing scheduler contract. Any unknown provider outcome blocks further dispatch pending explicit reconciliation.

The browser access host was unavailable; no new interactive dashboard browser/console journey is claimed. Current production assets, immutable result pagination, provenance, response text, saved metrics, status and actual figure downloads were checked through localhost HTTP. Scientific figure montage inspection covers layout/readability, not independent scientific review.

## Reproduce and resume

From project root, with existing dependencies and pinned weights, run:

```powershell
.venv\Scripts\python.exe -m Scripts.controlled_experiment prepare
.venv\Scripts\python.exe -m Scripts.controlled_experiment semantic
.venv\Scripts\python.exe -m Scripts.controlled_experiment smoke --account .local-tmp/task12/account.json
.venv\Scripts\python.exe -m Scripts.controlled_experiment run --account .local-tmp/task12/account.json
.venv\Scripts\python.exe -m Scripts.analyze_controlled
```

Preparation/import never generates hosted candidates or references. Semantic success files are reused. This partial run refuses further dispatch while the outcome is unknown; do not delete or alter the successful outputs, journal, checkpoint sidecar or job-result publications. The private account file is excluded from the archive; the public authorization/quota evidence describes its verified fields. If additional dispatch ever becomes necessary, renew genuine account evidence and owner scope rather than inventing confirmation dates or increasing limits. No private key or operator token belongs in commands, source or reports. CPU and GPU environments remain separate and unchanged.

Actual source, frozen dataset, provider outputs, semantic/merged data, category analysis, eight figure pairs, tests, frontend bundle, sanitized attempt evidence and recoverable experiment checkpoints are included in the review archive. Credentials, private account/policies, environments, model weights/caches, node_modules, temporary files and older ZIPs are excluded. CRC, per-member SHA-256, required-file and credential-exclusion checks are recorded beside the archive. Archive self-hash is external to avoid circular hashing.

## Remaining scientific limitations

All references, category intentions, difficulty/evidence annotations and correctness proposals are AI-assisted drafts pending two genuine independent reviewers. There are zero human H labels. The sample is small and purposively selected, includes dependent text/category overlap, and has only one uncertainty example. One draw per judge/input provides no test-retest estimate; provider revisions are unknown. Cosine is resemblance, not factual correctness. No validated accuracy, confirmed false-positive rate, judge-failure claim or scientific breakpoint is established. Sheshnag remains campus-deferred; no institutional calls, large-scale inference, model download, GPU benchmark or TASK13 work occurred.

Remaining execution blocker: attempt 210 is a Qwen APIConnectionError with no response/status/usage. Provider outcome reconciliation is required before any further live dispatch; do not delete ledger rows, reclassify it as unsent, or reset the original budget. The other 12 held jobs were not dispatched. Browser visual/console verification also remains unavailable because the browser access host cannot connect.
