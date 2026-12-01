# Operational/performance analysis contract

Completed evidence snapshot: 2026-11-28T12:17:54.901787+05:30 (Asia/Calcutta). Baseline commit `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`; working tree contains uncommitted prior remediation.

TASK02 only. All shown model-score distributions, crossings and fixture token/latency values are synthetic controls, not experimental LLM findings. Local analysis timings/memory are actual measurements. No API completions, dataset/model-weight downloads, CUDA retries, deployment, push or TASK03 work occurred.


Optional upstream v2 artifacts provide observed unique request fingerprints, complete/terminal-failed observed jobs, failure-attempt rows, explicit error types, successful request latency, retry counts and token usage. Latency reports n/mean/median/P90/P95; P99 requires at least 100 measured values by explicit policy. Invalid optional metrics are counted, not interpreted as zero. Generic wrapped RequestFailure cannot retrospectively reveal a timeout/rate-limit class; unavailable classifications stay null.

Observed terminal failure rate uses only identifiable supplied jobs, not an invented planned count. Reconciliation-only failed-row counts cannot establish unique failed jobs. Successes and attempts have distinct denominators. Request timing includes retry/backoff where recorded; amortized embedding latency is encoding-only, not exact end-to-end request latency. Original pipeline does not record actual batch timings in all outputs; those remain unavailable. Duplicate batch estimates are not summed as work time.

Throughput is unavailable unless a stage-specific explicit timezone-aware start/end execution interval is supplied and its completed unique job count matches observed jobs. Latency sums are never used as elapsed wall time. Cost requires actual recorded prompt/completion token counts and supplied nonnegative per-million prices, currency and documented source; n_priced_jobs exposes partial pricing. Without these inputs, cost and throughput are null. No GPU/memory/remote infrastructure measurements are fabricated.

Synthetic linked fixture timings/token counts are controlled values used to test aggregation, not actual model performance. The separate scalability benchmark measures real local parser/validation/statistics/plot/publication wall time and Windows peak working set while processing synthetic records. These measurements must not be described as Groq/Sheshnag throughput.
