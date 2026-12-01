# Self-hosted Sheshnag feasibility

Read-only feasibility; no infrastructure/model installation or local inference performed.

The existing i7-13620H (10 cores/16 threads), 16GB RAM, WSL2 Ubuntu 24.04 and 6GB RTX 4050 are sufficient for a small one-model quantized inference trial, subject to an actual fit/performance check. GPU passthrough was read-only verified in WSL. The full production guide is not a minimum laptop deployment: the Batch API can be driven headlessly using backend/PostgreSQL/daemon/runtime; Node/Next.js is needed for the Sheshnag dashboard, not for JudgeBreakPoint to call an API. This headless option is an inference from the documented independent API and worker contracts.

## Model fit

| Model artifact | Weight download (decimal GB) | FP16 KV at 8192 tokens | Estimated single-model GPU allocation |
| --- | ---: | ---: | ---: |
| Qwen/Qwen2.5-1.5B-Instruct-GGUF Q4_K_M | 1.117 | 224 MiB | 1.86-2.46 GiB |
| bartowski/Llama-3.2-3B-Instruct-GGUF Q4_K_M | 2.019 | 896 MiB | 3.36-3.96 GiB |

These are arithmetic estimates, not measured VRAM. Workspace/driver/allocator/fragmentation may add more. Do not allocate the models at their 32k/131k architectural maxima just because those numbers appear in a model card. Use a bounded local context (proposed 8192), one slot and one resident model first. Keep local MPNet on the already configured Windows CPU path and do not mix its GPU footprint into LLM fit. Both models simultaneously are not assumed safe in 6GB.

## CPU support and scheduler caveat

llama.cpp supports CPU execution. A CPU-only Sheshnag worker reporting zero execution memory may never be assigned a batch; the official configuration and pinned hardware code provide operator-declared capacity for unprobeable/CPU-only hosts. Any own-deployment declaration must represent genuine allocatable RAM and be labelled CPU, not fictitious GPU memory. Native CPU resource-fit behavior still needs a local admission test; no DAU worker settings or institutional limits are changed. CPU-only execution is viable for small diagnostics, unattractive for a 50k run.

## Storage and software

Use Python 3.12 to cover both backend and daemon references. PostgreSQL and a usable Linux Node/runtime installation were not found on the probed PATH; Python and Git exist. Docker CLI availability does not prove that a Linux engine or Sheshnag stack is installed. WSL sees the NVIDIA GPU. Host C: has about 149GB free; B: about 8GB. The WSL filesystem advertises roughly 1TB virtual free, which must not be treated as guaranteed physical space. Reserve 20-30GB for a comfortable two-small-model/control-plane/build/log/result setup; choose an owner-approved physical location before any install. A single headless model trial can use less but has not been installed here.

Use a separate PostgreSQL database, local secrets and proposed ports 18000/13000/18080, preserving JudgeBreakPoint ports/state. Never point the institutional adapter at localhost or forward its personal key. Its strict DAU HTTPS pin remains correct. A future local adapter requires a separate fixed-loopback allowlist, credentials, artifact/configuration identity and result cohort; the shared Batch and checkpoint logic can then be reused.

## Throughput: sensitivity scenarios, not a benchmark

No local LLM rate was measured. GPU decode 10-40 tokens/s with 200-1000 prompt tokens/s, or CPU decode 2-8 with 50-200 prompt tokens/s, are explicit planning assumptions, not claims about this laptop. Use prior actual DAU mean lengths only as a workload-length example (425 prompt /117 output tokens per completion). Runtime and thermal measurements on the exact chosen build/model are essential before scaling.

| Gross completions | GPU mean-length scenario | CPU mean-length scenario | Three-attempt token envelope |
| --- | --- | --- | ---: |
| 30 | 0.03-0.12 h | 0.14-0.57 h | 344208 |
| 100 | 0.10-0.41 h | 0.47-1.89 h | 1256700 |
| 1000 | 0.99-4.11 h | 4.70-18.87 h | 12567000 |
| 10000 | 9.85-41.14 h | 47.03-188.67 h | 125670000 |
| 50000 | 49.25-205.68 h | 235.14-943.33 h | 628350000 |

The 50k GPU mean-length scenarios span about 2.1-8.6 days; CPU about 9.8-39.3 days. At the average 768-token output cap, GPU scenarios span roughly 11.5-46.3 days, before any retry multiplier. These are nominal arithmetic scenarios and exclude outages, paging, model swaps, thermal slowdowns and all unmeasured bottlenecks. They are not service guarantees, actual inference results or permission to run. Electric power/storage/continuous operation also have costs; no paid API is required but self-hosting is not declared literally cost-free.

50k balanced one-candidate/one-judge independent-case completions would require 25000 cases, not the current 50. Alternative fixed-corpus repeats can measure throughput/stability only under explicit repeat labels and allocation; they do not enlarge scientific sample size. Do not generate repeated requests merely to claim progress toward a reliability sample.

Sources: [Sheshnag self-host guide](https://sheshnag.io/self-host/), [configuration](https://sheshnag.io/reference/configuration/), [development](https://sheshnag.io/develop/), [llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md), [official Qwen GGUF metadata](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/main), [Llama GGUF quantizer metadata](https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/tree/main). Exact reviewed metadata/config revisions, weight SHA values and resource arithmetic are retained in the adjacent JSON artifacts.