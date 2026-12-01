# Measured trade-offs

All figure points derive from frozen actual outputs or actual local measurements. See FIGURE_EVIDENCE_INDEX.json for source mappings and figures/ for18 PNG/SVG pairs. No additional benchmark was run during fast resume.

GPU batch1/4/8/16/32/64 has five measured observations each on100 fixed pairs. Mean±SD error bars show actual variability; increasing batch size is not a universal monotonic throughput improvement because padding, kernel launch/transfer, host work and laptop state vary. Allocated and reserved memory are distinct; reserved memory retains allocator history.64 is maximum tested, not a measured safe limit. The separate encode-only latency probe uses five runs at1/8/32/64 and records individual call sizes/times including tail batches; its throughput is not mixed with full similarity-pipeline throughput.

Matched CPU/GPU20-pair FP32 speedup: mean **41.94x**, SD **1.59**, t95% mean CI **[39.9673, 43.9158]**, five paired observations. Historical59.09x used100 pairs and one CPU observation; retained separately. Historical37.95 FP32 pairs/s remains a three-run observation at batch64, not the new condition's throughput.

Precision has five alternating FP32/FP16 pairs at each batch32/64. Maximum observed raw cosine deviation **0.00044131**. There were zero D>0.2 decision changes on the same200 fixed judge decisions in each repetition. Repeated checks do not create2000 independent judgments. Numerical fidelity is not factual accuracy; near-threshold decisions can change on other inputs. Performance and allocated-memory panels retain actual measurements.

Paired cosine computes O(Bd) work/output O(B), versus full matrix O(B²d)/output O(B²). Kernel-only measurements use synthetic normalized d768 tensors, five timings/configuration, excluding transformer encoding. GPU launch overhead can dominate small B; asymptotic complexity is theoretical, not fitted from four sizes.

New99-completion/132-job scheduler/persistence bundle: mean paired speedup **1.991x**, SD **0.338**, n5 pairs. Full checkpoint publication reduction averages **57.17%**; nested sub-timers are not double-counted. Original publication mean 1.0184s versus optimized incl.initialization 0.4352s. Historical2.78x/71.4% used two different-session pairs and remains separate. No durability was relaxed.

The completed9999 simulated-completion plan and partial49998 plan are clearly distinguished. Larger sizes have one historical timing, so no invented error bars. Database figures show15 warm samples per size/depth/index cell in a separate fixed-query fixture. Historical application deep-page ratio **2.8676x** reconstructs206.44→71.99ms from five samples/session, combining a covering index and rowid-first query. These datasets/schemas/page sizes are not pooled; no cold-cache result is claimed.

Human J/S agreement and threshold curves use genuine reviews, with six pending items excluded and diagnostics separate. See HUMAN_VALIDATION/HUMAN_VALIDATION_REPORT.md for denominators, rank correlations and error distances. D flags workload, not guaranteed judge error.

Actual Sheshnag smoke/A/B are descriptive stage points, not controlled batch-size causality; smoke runtime is unavailable. Whole-system Stage B semantic phase is 25.250s of1408.297s. Even eliminating that ENTIRE phase gives the optimistic sequential Amdahl bound **1.0183x**, assuming provider/queue schedule unchanged. The41.94x local kernel/workload ratio cannot multiply whole hosted throughput. Quota wait and checkpoint sub-times were not separately instrumented in that stage; residual time is not invented as either component.
