# Environment report

Audit: 2026-11-28T10:54:39.970474+05:30 (Asia/Calcutta). Baseline: `main` at `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`.

TASK01 only. Source and research artifacts preserved. No API calls, dataset downloads, model downloads, dependency installs, Git history changes, or TASK02 implementation. All invented control inputs live in `docs/task01/synthetic_fixtures/`; they are not research results.

| Property | Observed |
| --- | --- |
| python | 3.13.6 (tags/v3.13.6:4e66535, Aug  6 2025, 14:36:00) [MSC v.1944 64 bit (AMD64)] |
| executable | C:\Program Files\Python313\python.exe |
| os | Windows-11-10.0.26300-SP0 |
| virtual_environment | False |
| cpu | Intel64 Family 6 Model 186 Stepping 2, GenuineIntel |
| logical_cpu_count | 16 |
| packages | {"datasets": "4.8.4", "groq": null, "python-dotenv": "1.2.2", "sentence-transformers": "5.3.0", "torch": "2.13.0"} |
| torch_runtime | {"torch": "2.13.0+cpu", "cuda_build": null, "cuda_available": false, "device_count": 0} |
| nvidia_smi | NVIDIA GeForce RTX 4050 Laptop GPU, 6141 MiB, 5881 MiB, 610.91 |
| supplemental_psutil_probe | {"total_ram_bytes": 16790884352, "available_ram_bytes": 1469947904, "physical_cores": 10, "logical_cores": 16, "evidence": "Later foreground psutil fallback; command recorded in COMMAND_EXECUTION_LOG.md; available RAM is transient."} |

## Dependency and hardware findings

`installed_packages.json` records visible distribution names and versions, not a project lockfile. Package metadata presence is separate from import success; actual import probes and stderr are retained in audit_evidence.json and COMMAND_EXECUTION_LOG.md. Python launcher also lists Python 3.12 at `C:/Users/Keyur/AppData/Local/Programs/Python/Python312/python.exe`; that interpreter was not selected or tested. Git is 2.50.1.windows.1.

`python -m pip check` fails: torchaudio 2.6.0+cu124 and torchvision 0.21.0+cu124 require torch==2.6.0+cu124, while installed torch metadata is 2.13.0. Streamlit 1.55.0 requires pandas<3,>=1.4.0; pandas 3.0.2 is installed. Streamlit is not used by this repository. PyTorch imports as 2.13.0+cpu, cuda_build=null, cuda_available=false, device_count=0. An NVIDIA GPU existing at driver level does not imply this Python can use it.

Driver probe reports NVIDIA GeForce RTX 4050 Laptop GPU, 6141 MiB total memory, driver 610.91. Free memory is a transient measurement recorded with each command. CPU platform reports Intel64 Family 6 Model 186 Stepping 2, GenuineIntel; 16 logical processors. Detailed CPU model/physical cores/system RAM through Get-CimInstance were BLOCKED (Access denied). A later psutil fallback reports 10 physical/16 logical cores, total RAM 16,790,884,352 bytes, available RAM 1,469,947,904 bytes at that probe. The marketing CPU model remains unavailable. No elevation was attempted. No Sheshnag hardware, permissions, quota or software information was available.

The sentence_transformers import probe and compute_similarity.py --help each exceeded a 60-second timeout. They are counted FAIL for completion within the probe budget, with exit_code=null/TIMEOUT; no import exception or root cause was captured. The package conflicts are independently confirmed, but have not been proven to cause these timeouts. No integrated embedding runtime success can be claimed.

## Configuration audit

Provider is Groq through Groq(api_key=...). Credential variable is GROQ_API_KEY; load_dotenv() uses library search behavior without explicit project path. No .env contents were read or printed, no key value was inspected, and inherited credential availability was not tested. No .env file exists at repository root. No explicit base URL, network timeout or SDK max_retries configuration is present.

| Role | Configured model | Parameters | Tracking |
| --- | --- | --- | --- |
| Reference | openai/gpt-oss-120b | strict JSON schema; reasoning_effort=low; no explicit temperature/token cap | qa_v1; reference_type=llm_generated; human_verified=False |
| Candidate A | openai/gpt-oss-20b | temperature=.2; max_completion_tokens=800; include_reasoning=False; stream=False | candidate_v1, configured model ID, temperature, token cap, run attempt |
| Candidate B | qwen/qwen3.8-27b | temperature=.2; max_completion_tokens=800; reasoning_effort=none; stream=False | Same tracking; extra reasoning configuration not persisted |
| Judge | openai/gpt-oss-120b (CLI override) | strict JSON schema; temperature=0; reasoning_effort=low; include_reasoning=False; stream=False; no explicit token cap | judge_v1, judge model, text hashes, same-model flags |
| Embedding | sentence-transformers/all-mpnet-base-v2 (CLI override) | default pair batch 32; normalized encode; automatic device | model name and text hashes, approximate encoding time; no revision/device fingerprint |

All API stages have MAX_RETRIES=3 (total outer attempts, not three extra retries). No live provider support claim is made. Model availability, structured schema restrictions, reasoning parameters, completion caps and account quota require current official provider evidence and an authorized smoke call. These remain NOT TESTED; no external web lookup or credentialed request occurred.

## Recommended dependency strategy (proposal only)

Create a project-local isolated virtual environment and a correctly named dependency manifest with the five direct dependencies. Resolve and record compatible Python/package versions, then lock the tested environment. Choose a coherent CPU or CUDA torch/vision/audio family as needed; this project does not require vision/audio imports directly. Keep hardware-specific torch installation instructions separate from portable requirements. Validate imports, CLI and an approved small experiment before freezing versions; do not copy this conflicted global environment into requirements. No install, upgrade or environment mutation was performed during TASK01.
