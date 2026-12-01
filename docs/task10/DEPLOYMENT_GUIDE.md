# TASK10 portable deployment guide

30 November 2026. **Portable preparation verified locally; actual Sheshnag deployment is NOT verified.** No hosted calls or paid usage are authorized by this guide.

## Establish the actual target first

Public upstream documentation identifies [Sheshnag](https://sheshnag.io/) as institution-hosted batch inference software. Its [user guide](https://sheshnag.io/using-sheshnag/) requires a deployment URL and personal key from the operator. Those are not configured here. An upstream website, sample URL, example key or GitHub origin is not an authorized institutional endpoint. No SSH/API connection was guessed or attempted.

The upstream batch interface does not establish arbitrary shell access or permission to host JudgeBreakPoint's web process. If only batch access is supplied, an approved future integration must map catalogue models, pinned revisions/quantizations, structured output behavior, batch statuses and attempt accounting. The [parameter compatibility reference](https://sheshnag.io/reference/openai-compatibility/) explicitly requires live verification of some runtime behavior. The current Groq runner is not silently redirected to this service. No adapter, upload or batch submission was executed.

Obtain from the platform owner: the exact institution deployment identity; authorized endpoint/key or SSH method; approved persistent project directory; OS/Python/GPU/driver/RAM/disk evidence; allocation/scheduler and maximum-duration policy; network/egress and external-provider permissions; and storage persistence/local-locking policy. Do not assume Slurm, PBS, a login-node execution policy or an allocation duration.

## Source and persistent storage

Local Git configuration: `https://github.com/meet272002/JudgeBreakPoint`, branch `main`, tracking `origin/main`, initial HEAD `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`. The working tree contains accepted uncommitted development; this HEAD alone does not reproduce the current application. No fetch/push or remote Git verification was performed. Deploy the review archive identified by its SHA-256 and member manifest, or first synchronize the approved source through the owner's Git workflow.

Extract into a new operator-approved directory; do not overwrite an existing checkout. Validate the archive checksum/CRC and manifest first. Put the checkout on approved persistent storage. Existing `JBP_STATE_DIR` must stay under that checkout's `.local-tmp`; do not bypass this path boundary or share operational state concurrently between Windows and Linux. SQLite remains a rebuildable projection; authoritative experiment artifacts, provider ledgers, job results and checkpoints must persist too.

Linux/WSL local tests verified WAL, backup/restore and competing-process file locking on the tested local mount. This does not certify a remote NFS/shared filesystem. Confirm remote locking/WAL behavior with the operator. Use SQLite's backup command rather than copying a live database and omitting its WAL.

## Environment and dependency profiles

From the extracted project root:

```sh
python3 -m deployment.preflight
```

This standard-library command makes no network requests, imports no model and prints no credential values. It reports Python/package versions, CPU/memory/disk metadata, build presence, LIVE status and basic pinned-cache file presence. It is not account/quota verification or a GPU benchmark.

Use CPython 3.12 in an existing compatible isolated environment. Never copy the Windows virtual environments to Linux. If the approved target has no environment, create a separate one there; do not recreate the current laptop environments. Candidate common pins are derived mechanically from the accepted Windows lock:

```sh
python3 -m deployment.derive_lock --check
```

Choose exactly one torch profile in the intended environment, then install the common pins if installation is authorized and necessary:

```sh
# CPU environment:
python -m pip install -r deployment/requirements-torch-cpu.txt
python -m pip install --index-url https://pypi.org/simple -r deployment/requirements-linux-common.txt
python -m pip check
```

For a separate CUDA environment, replace the first requirement file with `deployment/requirements-torch-cu128.txt`. It pins the accepted torch 2.10.0+cu128 build. Confirm the actual GPU, supported driver/runtime and allocation policy before choosing it. No driver or CUDA system installation is included. [PyTorch's official prior-version instructions](https://pytorch.org/get-started/previous-versions/#v2100) list the CPU and CUDA 12.8 wheel sources for 2.10.0.

The common pins are a **candidate Linux dependency set**, not a successfully resolved Linux lock. CPU/CUDA wheels may add Linux-specific dependencies from their metadata. After an authorized installation, run `pip check`, record a Linux freeze and verify the resulting environment; no Linux resolver/install was performed here. Current Ubuntu WSL lacks FastAPI, Uvicorn, torch, sentence-transformers, Groq, SciPy, datasets and python-dotenv. Existing unrelated WSL package versions are not claimed to match this project.

## Frontend and embedding artifacts

The archive includes the existing verified `frontend/dist` production build, so Node is unnecessary for serving it. Its hashes match TASK09. The source and `frontend/package-lock.json` are included. Only if a build is missing or intentionally changed, use a compatible Node installation and `npm ci`, then `npm run build` inside `frontend`. Do not repeat the accepted build unnecessarily.

Embedding model: `sentence-transformers/all-mpnet-base-v2`, revision `e8c3b32edf5434bc2275fc9bab85f82640a19130`. Reuse the approved cache at `.cache/huggingface/hub`, or set `HF_HUB_CACHE` to an approved cache location. The archive excludes all weights/caches. Transfer or provision the pinned assets separately under the platform's permissions and verify their contents after transfer. No download is automatic; actual semantic execution remains `local_files_only=True` and offline. File presence is not a new full model-integrity or inference test.

```sh
export HF_HUB_CACHE="$PWD/.cache/huggingface/hub"
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
python -m deployment.preflight --require-ready
# Add --require-embedding before intentionally running semantic encoding.
```

The original cache was found and reused on this machine; no weights were downloaded or loaded in TASK10. CPU is the default. Explicit CUDA semantic execution must use the existing `--device cuda` FP32 path only after readiness verification. FP16 stays benchmark-only. The expanded historical live runner is CPU-bound by its accepted configuration; this task does not change its science or silently enable GPU live execution.

## Initialize and serve in the foreground

Set environment values intentionally; `deployment/environment.example` is documentation, not an automatically sourced secret file. Keep provider credentials in an approved private root `.env`/environment and operator tokens in a private file, never source/bundles/command arguments/logs. For a fresh authorized deployment, create the local operator token once without printing it:

```sh
umask 077
mkdir -p .local-tmp/backend
python -c 'from pathlib import Path; import secrets; p=Path(".local-tmp/backend/operator.token"); p.write_text(secrets.token_hex(32)) if not p.exists() else None'
export JBP_OPERATOR_TOKEN_FILE="$PWD/.local-tmp/backend/operator.token"
export JBP_ENABLE_LIVE=0
export JBP_EMBEDDING_DEVICE=cpu
export JBP_STATE_DIR="$PWD/.local-tmp/backend"
python -m backend.database init
python -m backend.database import
python -m backend.database verify
sh deployment/serve.sh
```

The launcher `exec`s one Uvicorn worker bound to `127.0.0.1:8000`; `JBP_PORT` and `JBP_PYTHON` select the approved port/interpreter. It forces LIVE off, enables offline cache settings and disables raw access logs. The ASGI deployment wrapper mounts only the production frontend directory after the existing API routes. UI and API share one origin; no wildcard CORS or public bind is introduced. Missing weights do not trigger startup downloads or model initialization.

Keep this process in the visible authorized terminal/allocation. No `nohup`, detached inference worker or hidden batch launcher is provided. Within an operator-specified allocation, run this same foreground process; use only the documented allocation command supplied by that operator. If approved SSH access exists, use an operator-approved foreground tunnel to its loopback listener. No hostname or tunnel destination is invented here.

Use Ctrl+C or SIGTERM for normal Uvicorn shutdown; the configured grace window is 330 seconds. A running foreground request remains tracked through cancellation and stops between jobs. Inspect durable status before resuming; an interrupted socket does not prove a provider attempt was cancelled. Idle forced-restart persistence was actually verified locally. Graceful shutdown inside an actual Linux web allocation remains unverified because that environment's web dependencies/access are unavailable.

## Bounded verification and recovery

On an authorized host with the installed application, optional loopback smoke:

```sh
python -m deployment.verify_http --port 8000 --execute-mock --output docs/task10/operator-http-smoke.json
```

This explicitly creates one one-case MOCK plan/run and requires the existing private operator token file. It never calls a hosted model. Reuse an already successful run rather than creating repeated evidence. `--resume-existing` checks the same fixed mock ID after restart. Read-only mode omits both execution flags. Choose a new evidence filename.

Database recovery commands remain `python -m backend.database backup --backup .local-tmp/backend/new-backup.sqlite3`, `restore --backup ...`, `reconcile` and `rebuild`. These acquire the execution writer lock; do not maintain the database while a run is active. Restoring/rebuilding the projection must not rewrite source experiment artifacts. Unknown provider outcomes require explicit external reconciliation, never automatic retry.

Local Linux standard-library checks are available without the full ML/web stack:

```sh
python3 -m deployment.offline_smoke --state-dir .local-tmp/operator-offline-smoke --output docs/task10/operator-offline-smoke.json
python3 -m deployment.verify_lock --output docs/task10/operator-lock.json
```

These commands require new private/evidence paths, read the frozen dataset, validate/import historical results, remerge existing outputs, verify exact values, test SQLite backup/restore or OS locks, and make zero inference calls. Reuse the recorded WSL results unless investigating a new change. Historical files remain read-only; original Windows provenance paths in old analysis manifests are not rewritten or treated as resumable Linux live runs.

## Traceable research commands

| Stage | Existing foreground interface |
|---|---|
| Dataset/schema/manifest validation | `deployment.offline_smoke` uses the existing dataset/result contracts and manifest verification |
| Planning | `POST /api/v1/experiments/plan`; no execution or provider calls |
| Quota/source/owner preflight | `python -m Scripts.experiment_preflight --config "$APPROVED_CONFIG" --output "$NEW_PREFLIGHT_REPORT"` |
| Candidate generation | Existing `Scripts.run_models` stage inside the approved experiment runner |
| Judge evaluation | Existing `Scripts.run_judge` stage inside that runner |
| Semantic processing | Existing `Scripts.compute_similarity` with explicit model, pinned revision, device and bounded batch |
| Merge | `python -m Scripts.merge_results --judge-outputs "$JUDGE_JSONL" --similarity-outputs "$SIMILARITY_JSONL" --output "$NEW_MERGED_JSONL"` |
| Analysis | `python -m Scripts.analyze_results --input "$MERGED_JSONL" --reconciliation "$RECONCILIATION" --candidate-outputs "$CANDIDATE_JSONL" --judge-outputs "$JUDGE_JSONL" --similarity-outputs "$SIMILARITY_JSONL" --output-dir "$NEW_ANALYSIS_DIR"` |
| Status | `GET /api/v1/experiments/{id}/status`, saved checkpoint/ledger and sanitized logs |
| Recovery | Existing matching-config `Scripts.run_experiment --resume`, or authenticated foreground API resume |

Do not invoke standalone provider stages to bypass approvals. **No `--execute`, hosted candidate/judge/reference generation or 50,000-run command is authorized in TASK10.** Future execution requires a fresh approved configuration, genuine source/scientific mode eligibility, exact account/free-quota evidence and bounded budgets. After those gates are satisfied, the existing foreground `python -m Scripts.run_experiment --config "$APPROVED_CONFIG" --execute` controls the stages; recovery adds `--resume` with unchanged inputs. No deployment helper grants approval or modifies production prompts.

## Capacity boundaries

Read the planning analysis in [TASK10_REPORT.md](TASK10_REPORT.md) and [FEASIBILITY.json](FEASIBILITY.json). Public Groq limits apply to organization/model budgets and are not removed by moving orchestration to Sheshnag. The existing API has a 50-case/600-attempt limit, analytics a 5,000-row cap, and the file adapter an 8 MiB read limit. Large work needs authorized bounded runs and a larger reviewed dataset/protocol; no unbounded launcher was added. Do not substitute cached-text or tensor timings for hosted completions.

Final readiness checks compare all derived common pins, in addition to core packages and Python/build requirements. Existing WSL passes the offline subset only: its missing dependencies/version mismatches are recorded in WSL_PREFLIGHT.json. Do not interpret the offline smoke as full Linux web/MOCK startup. The frontend build is the accepted hash-verified TASK09 build, included for single-origin startup without a rebuild.
