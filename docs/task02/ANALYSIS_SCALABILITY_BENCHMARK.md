# Synthetic analysis scalability

Completed evidence snapshot: 2026-11-28T12:17:54.901787+05:30 (Asia/Calcutta). Baseline commit `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`; working tree contains uncommitted prior remediation.

TASK02 only. All shown model-score distributions, crossings and fixture token/latency values are synthetic controls, not experimental LLM findings. Local analysis timings/memory are actual measurements. No API completions, dataset/model-weight downloads, CUDA retries, deployment, push or TASK03 work occurred.

| Synthetic rows | Parse s | Validate s | Statistics s | Plots s | Total s | Peak MiB | Output bytes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 100 | 0.007 | 0.014 | 1.382 | 5.362 | 6.887 | 322.54 | 2288885 |
| 1000 | 0.036 | 0.073 | 1.441 | 5.217 | 6.919 | 332.17 | 2689771 |
| 10000 | 0.396 | 0.853 | 3.590 | 5.804 | 10.842 | 405.18 | 2360046 |
| 50000 | 2.068 | 4.479 | 16.662 | 8.317 | 32.064 | 791.25 | 2363858 |

Final measurements come from scalability/verified/benchmark_summary.json. Environment: Windows-11-10.0.26300-SP0; Python 3.12.10; CPU Intel64 Family 6 Model 186 Stepping 2, GenuineIntel; 10 physical/16 logical CPUs; RAM 16790884352 bytes. Each workload runs in a fresh child process, 20 case-cluster bootstrap repetitions, two candidates, one evaluator partition and complete synthetic reconciliation. Every size generated 17 figure pairs and explicitly skipped the single-judge comparison. The 50,000-row input is 107,885,000 bytes; this is not 50,000 live completions.

Times are actual perf_counter measurements. Parsing, validation, statistics and plotting are distinct phases; total also includes imports, hashing, serialization/reporting/publication and thus is not exactly their sum. Fixture generation is excluded. Peak memory is the Windows process-lifetime peak working set, including imports, not an across-process sampled estimate and not GPU VRAM. Output bytes are measured file sizes. Dense plots use hexbin, bootstrap uses per-case sufficient aggregates, and no N×N analysis operation is introduced.

Earlier measurements before source-line and visual-label refinements remain in scalability/ for auditability; verified/ is the reported final-source run. Source/input hashes are retained in the actual scratch run manifests. Timings are single local observations with uncontrolled filesystem caches and machine activity, not calibrated repeated performance estimates. Larger/more numerous groups and 200+ bootstrap repetitions cost more than this 20-repetition workload. Linux/GPU/Sheshnag are untested. Full benchmark scratch inputs/figures are retained locally under .local-tmp and excluded from the lightweight archive; scripts, measured evidence and selected small demos are included.
