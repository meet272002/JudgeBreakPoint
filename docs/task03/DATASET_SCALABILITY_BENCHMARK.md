# Synthetic dataset processing benchmark

Actual local measurements in isolated Python 3.12.10 CPU environment. Four deterministic synthetic workloads, one final trial each. No source network speed, LLM inference, embedding speed, GPU or distributed throughput is measured. Fixture generation is outside the worker timer; input parsing, all processing, case construction, manifest construction and partitions are inside total processing. Windows lifetime peak working set includes imports and simultaneous parsed/processed/case/manifest copies, and excludes the fixture-generation parent.

| Input rows | Retained | Parse s | Normalize s | Privacy s | Duplicates s | Classify s | Manifest s | Total s | Peak MiB |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 93 | 0.022 | 0.002 | 0.059 | 0.002 | 0.012 | 0.007 | 0.112 | 24.34 |
| 1,000 | 934 | 0.030 | 0.018 | 0.562 | 0.017 | 0.110 | 0.080 | 0.886 | 36.17 |
| 10,000 | 9,376 | 0.166 | 0.173 | 5.590 | 0.160 | 1.051 | 0.764 | 8.616 | 154.85 |
| 50,000 | 46,904 | 0.517 | 0.894 | 28.851 | 0.811 | 5.379 | 4.023 | 44.569 | 672.56 |

All input counts reconcile to retained + exclusions. Phase sub-timers are disjoint instrumented sections but omit loop/dispatch overhead; processing is separately recorded as an inclusive elapsed phase, so do not add inclusive processing to its children. All three text privacy passes count as privacy time in the final trial. Case construction and partitions are additional recorded fields in scalability_measurements.json. The preliminary timing run allocated two privacy passes to classification; it is preserved in the command log but superseded by the corrected final measurements. Rendering/export is not part of this dataset-processing benchmark.

The pipeline retains full lists and duplicate hash sets, so memory is approximately linear and this is not a proof of constant-memory corpus processing. No replicated variance estimates or hard performance guarantees. Benchmark and test/figure processes overlapped during the final run; single-host contention can influence elapsed times. Large scratch inputs are excluded from the archive and originals are retained locally. Real acquisition/preprocessing timings are unavailable, not estimated.
