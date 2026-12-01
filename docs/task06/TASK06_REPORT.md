# TASK06 - embedding optimization and hardware benchmarking

29 November 2026 (Asia/Calcutta). **COMPLETED_WITH_BOUNDED_CPU_MEASUREMENTS**. No live LLM calls, new cases, reference generation, model redownloads or historical measurement changes. Stop after TASK06.

Actual hardware: Intel Core i7-13620H, 16 logical processors, 15.64 GiB usable RAM; NVIDIA RTX 4050 Laptop, about 6 GiB VRAM, driver 610.91. The verified CPU environment remains PyTorch 2.10.0+cpu. A separate `.venv-gpu` uses PyTorch 2.10.0+cu128 (CUDA 12.8), with real CUDA tensor execution verified. Existing CPU dependencies are reused read-only via a `.pth` file; no driver/toolkit installation or unrelated packages. GPU pip check passed.

The 2.67 GiB official wheel was downloaded once with retained partial bytes, verified against the official SHA-256, and installed once. Isolated torch files use 4,584,061,531 bytes; wheel plus installation fit the initial 25.21 GiB free space. MPNet uses the existing immutable revision `e8c3b32edf5434bc2275fc9bab85f82640a19130`, offline/local-only. [Official PyTorch builds](https://pytorch.org/get-started/previous-versions/) and [NVIDIA backward compatibility](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html) support the installation choice.

`process_batch_baseline` preserves the original normalized-encode/full-cosine-matrix/diagonal implementation. The optimized path uses validated row-wise FP32 dot products: similarity computation O(Bd), score output O(B), versus O(B²d) computation and O(B²) matrix storage. Inputs/validation/product workspace remain O(Bd). Zero vectors yield zero; shape, alignment, dtype, finite/unit-vector checks and material range failures are explicit. Only <=2e-6 floating-point range rounding is clamped. Half-precision unit vectors are checked then renormalized in FP32. Original C/S/J/D/d definitions and failure/publication contracts remain unchanged.

The bounded in-memory LRU includes exact UTF-8 text hash, model identifier/revision, tokenizer/truncation/padding/max-length settings, normalization, precision, device, execution configuration and torch version. It rejects wrong shape/precision/device/truncation and publishes no partial invalid embeddings. Bounds are 512 vectors and 16 MiB vector payload; no persistent embedding store was added. Actual 100-pair C runs requested 200 text embeddings, encoded 150 unique texts and avoided 50 encodings (25%). Vector cache payload is 460,800 bytes (450 KiB); Python metadata is additional and entry-bounded.

All methods use the same 50 references/100 existing answers and stable candidate fingerprints. Warm-up precedes timing. Release CPU and CUDA use 10 intra-op threads, 1 inter-op thread and a batch 32 anchor. CUDA stages synchronize before/after timing; TF32 is disabled. Actual encode is instrumented for tokenization, forward embedding, H2D/D2H, similarity and residual work. Imports, fresh-process model construction and warm-up are separate. CPU RSS is sampled at chunk boundaries, with the OS process-lifetime high-water separately identified. CUDA allocated/reserved allocator peaks are measured; reserved memory may carry over between trials.

The CPU sweep was bounded after a pilot with low available RAM and unavailable RSS counters and a slow small-batch trial. Final CPU A has 2 repetitions; B/C have 1 each. The 600-second soft encoding budget is checked between complete 100-pair trials, so one trial overran it. Earlier 4-thread batch 32 pilot timings (73.49/69.41/67.98 seconds, A/B/C) are retained separately, with unavailable pilot RSS explicitly marked. They were faster than the 10-thread release under different host conditions; 10 threads is not claimed optimal. GPU FP32 tests 1/8/16/32/64/128 with 3 repetitions; configured 128 means at most 100 effective texts per role. Windows background load, thermal state, power/clocks and filesystem cache were not locked.

| Configuration at batch 32 | Median seconds / 100 pairs | Pairs/s | n |
|---|---:|---:|---:|
| A CPU original | 205.290267 | 0.488 | 2 |
| B CPU paired | 197.551185 | 0.506 | 1 |
| C CPU paired + cache | 179.039198 | 0.559 | 1 |
| D CUDA FP32 paired | 3.343073 | 29.913 | 3 |
| D CUDA FP32 paired + cache | 3.378242 | 29.601 | 3 |

Matched batch 32 paired CPU/CUDA observed ratio: **59.09×**; cached ratio **53.00×**. These are isolated warm 100-pair observations, not controlled whole-project speedups. CPU B/C have only one repetition. Best measured FP32 CUDA configuration: `paired`, configured batch 64, 2.635034 s, 37.950 pairs/s (n=3). CPU batch 32 is the only complete release batch; no CPU-wide optimum is claimed.

The isolated CPU similarity component at batch 32 was 9.303 ms original versus 57.750 ms validated paired across 100 pairs: the validated paired path was slower here. Lower asymptotic cost does not guarantee a small-batch win; validation and dispatch overhead matter. End-to-end A/B variation is dominated by forward computation and host/thread effects, so it cannot be attributed solely to cosine. Raw component/tensor results are retained.

CPU encoding process peak RSS: **1.664 GiB** (lifetime high-water through recorded encoding trials). FP32 CUDA sweep peaks: **2.682 GiB allocated / 4.375 GiB reserved**. `VERIFICATION.json` summarizes sampled GPU utilization, power, temperature and global memory; raw NVML CSV is retained. These global samples are not per-kernel occupancy.

Across all FP32 configurations/repetitions, maximum absolute cosine difference is **1.04308128e-06** against CPU FP32 A; tolerance **2e-6**. Missing pairs: 0. High-gap classification changes at strict D>0.2: **0**. Per-repetition mean/max cosine, S, signed d, absolute D and all 200 judge-row changes are recorded. Accepted CPU scores are separately compared and all 1,056 historical run files were hash-verified unchanged per device.

Optional CUDA FP16 was measured separately at batch 32 (3 repetitions). Maximum cosine deviation is **0.000388801098**; it is reduced-precision drift, not FP32 equivalence. Paired similarity accumulates/renormalizes in FP32. FP16 is **not adopted** for production or accepted research scores; classification changes are explicitly recorded per configuration.

Scalability uses 100/1,000/5,000/10,000/50,000 rows, explicitly separating precomputed repeated 768-dimensional tensors from repeated-existing-text warm-cache lookups. Both use 3 measured repetitions. No larger independent transformer/LLM workload was run; the actual transformer workload is 100 pairs. Full pairwise matrices are bounded to 1,000 rows; chunked pairwise uses 128-row blocks. Large full matrices were not allocated to demonstrate a theoretical point. The 50,000-pair cached workloads performed zero additional transformer encodings after priming.

Measured 50,000-row precomputed paired scoring: CPU 1.305491 s, CUDA 0.023354 s; CUDA chunked pairwise (128-row blocks) 1.814212 s. The latter comparison combines algorithm, batching and kernel-launch-count effects, not an isolated algorithm-only speedup. Full 1,000-row CUDA pairwise was 0.003539 s versus 0.011752 s validated paired, showing that small full GEMM can win. Repeated-text warm-cache 50,000-pair lookup/scoring took CPU 9.727100 s versus CUDA 20.234952 s, with zero additional encodings: GPU is not universally faster once Python/hash/stack/validation/small-kernel overhead dominates. Batching trades launch overhead against padding and activation memory; GPU encoding acceleration does not remove API quotas.

Amdahl's law: S_total=1/((1-f)+f/s). As an illustrative earlier TASK04B decomposition, active time was 1244.705 s, pacing 907.438 s and all semantic stages 88.493 s (f=0.0711). Even eliminating those semantic stages would cap improvement near 1.077× with everything else fixed. This is an interpretation of the earlier sequential record, not a newly measured end-to-end speedup. Hosted request/token quotas remain unaffected.

Fresh-process CPU imports/model constructor/warm-up: 43.884/3.762/0.603 s. CUDA FP32: 50.787/6.397/3.996 s; CUDA FP16: 41.481/5.799/3.468 s. Filesystem cache was not flushed; these are fresh model/process startup measurements, not guaranteed disk-cold timings. Startup can outweigh warm GPU inference for a small one-shot job.

Nine research plots are provided in PNG/SVG pairs: runtime/batch, throughput/batch, CPU/CUDA, peak memory/batch, original/paired cosine, cache effectiveness, numerical deviation, runtime components and scalability. Each uses actual measured data only.

Offline targeted tests: 49 passed/1 CPU-environment CUDA skip after resolving Windows sandbox temporary-directory permissions. The initial permission errors are retained as non-release evidence. Final CPU regression: **294 passed /1 skipped**, 229.155 s, zero failures/errors; all 265 baseline tests preserved. Final isolated-GPU targeted tests: **30 passed**, zero skips/failures/errors; the actual CUDA test ran. New tests cover pairing/equivalence, shape/order/empty/zero/invalid values, cache reuse/invalidation/bounds/partial failure, device/fallback/precision and benchmark/memory accounting.

Reproduce intentionally into a fresh output root (completed outputs are protected):

```powershell
.venv/Scripts/python.exe -B -m Scripts.benchmark_embeddings --device cpu --threads 10 --batches 32 --anchor-batch 32 --max-seconds 600 --output-root docs/task06/rerun
.venv-gpu/Scripts/python.exe -B -m Scripts.benchmark_embeddings --device cuda --threads 10 --anchor-batch 32 --max-seconds 900 --output-root docs/task06/rerun
.venv-gpu/Scripts/python.exe -B -m Scripts.benchmark_embeddings --device cuda --precision fp16 --threads 10 --batches 32 --anchor-batch 32 --max-seconds 180 --output-root docs/task06/rerun
.venv/Scripts/python.exe -B -m Scripts.summarize_embedding_benchmark --output-root docs/task06/rerun
```

GPU environment recreation, if needed: create a fresh venv with the same Python 3.12 interpreter; add a `.pth` entry pointing to the verified CPU environment site-packages for dependency reuse; install only `torch==2.10.0+cu128` with `--no-deps --index-url https://download.pytorch.org/whl/cu128`. Do not replace CPU torch or download weights. The exact official wheel SHA and installation receipt are in `GPU_SETUP.json`.

Finalization clarification: interrupted pilot runs are excluded from the release comparison. GPU FP32 is accepted within the documented 2e-6 tolerance. At GPU batch 32, cache reuse did not improve the median: 3.378242 s cached versus 3.343073 s uncached paired. FP16 remains benchmark-only. CPU repetitions and thread sensitivity remain limitations; cached-text and precomputed-tensor scaling is not independent transformer inference.

Remaining technical blockers: none. CPU coverage/repetitions are bounded as disclosed; reference drafts remain unreviewed, H labels unavailable and no confirmed judge failure or validated breakpoint is claimed. No FastAPI, database/dashboard, deployment, driver changes, challenge study, new narrative cases, Git push or 50,000-completion experiment. Review archive: `B:/MLSE/JudgeBreakPoint_TASK06_REVIEW.zip`, with external size/SHA-256/integrity receipts. Credentials, environments, weights, caches and previous archives excluded. Stop after TASK06.
