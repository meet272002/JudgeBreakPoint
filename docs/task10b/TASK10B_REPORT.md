# TASK10B — offline Batch integration and campus handover

30 November 2026 (Asia/Calcutta).

- **TASK10B-A: COMPLETED — offline integration.**
- **TASK10B-B: DEFERRED — CAMPUS ACCESS REQUIRED.**
- Actual institutional calls/authentication/batches: **zero**. New Groq completions: **zero**. No VPN bypass, self-hosted platform, paid services, dependency installation, model download or GPU benchmark.

The project owner confirmed `https://sheshnag.dau.ac.in`. Access is intentionally deferred while the owner is outside campus. This is an integration readiness deliverable, not remote execution evidence or application hosting on institutional hardware.

## Contract and implementation

Public source was pinned to **`c9fde6eec4492f834c131c4e2bda619576557314`**. [API_CONTRACT_SOURCES.json](API_CONTRACT_SOURCES.json) records the exact reviewed paths/hashes. Public API/usage documentation was also consulted; the institutional installed revision and behavior remain unknown.

`Scripts.sheshnag` implements catalogue discovery, multipart JSONL upload, batch creation, list/retrieve, bounded foreground polling, usage retrieval and file-content download with the existing pinned HTTPX dependency. It uses the fixed institutional HTTPS origin, TLS verification, no redirects/environment proxies, no automatic HTTP retry, no import-time network and a separate campus opt-in. No OpenAI SDK or self-hosted service was installed. [Upstream batch routes](https://github.com/gamekeepers/sheshnag/blob/c9fde6eec4492f834c131c4e2bda619576557314/backend/routers/batches.py) and [file routes](https://github.com/gamekeepers/sheshnag/blob/c9fde6eec4492f834c131c4e2bda619576557314/backend/routers/files.py) are the verified source contracts.

Each JSONL group has one catalogue model, unique deterministic custom IDs, POST chat-completion envelopes and a small smoke-only size bound. Active chat model/runtime/context checks and a conservative input allowance precede submission. Parameters are restricted to the portable subset; the original strict rubric is required. Model catalogue information is preserved in immutable request configuration, including quantization/revision fields when supplied. No DAU model ID, worker availability, quota, price, hardware or schema compliance is invented. [Catalogue source](https://github.com/gamekeepers/sheshnag/blob/c9fde6eec4492f834c131c4e2bda619576557314/backend/routers/models.py) establishes the returned fields; actual runtime compatibility still needs campus verification.

Atomic/fsynced batch checkpoints preserve upload intent, file ID, create intent, batch ID, status, usage, exact reconciliation and hashed successful response cache. Process locks plus a fresh on-disk state read prevent concurrent/stale submitters. Input and credential bindings prevent unsafe cross-run reuse. A lost POST response blocks retries. Recovery adopts only a uniquely verified upload or metadata/input-matched batch; empty/multiple matches remain unknown. The upstream create contract offers no idempotency-key guarantee, so this client does not claim remote exactly-once execution. Server worker requeues remain outside client control.

Results may arrive out of order. Missing, unexpected, duplicate, failed, blank or truncated responses block publication/downstream inference. Raw successful/error files remain private. Exact successful counts must agree with the batch's declared counts. No fabricated per-prompt inference latency is inferred from asynchronous queue time.

`Scripts.sheshnag_experiment` preserves original prompts, candidate/reference isolation, judge rubric, deterministic scientific identities, strict stage contracts and C/J/S/D/d merge arithmetic. All candidate groups must reconcile before judge groups are constructed. Future actual semantics use the already cached pinned MPNet revision `e8c3b32edf5434bc2275fc9bab85f82640a19130`, CPU and offline-only loading. Completed runs have immutable output hashes and reuse successful remote/local stages on resume. Three authored cases, one/two candidate models and one/two judges are supported: **6–18 nominal completions**, no references. Larger execution is deliberately outside this workflow.

## Backend/dashboard integration

Only complete reconciled results register under private backend `sheshnag_runs/`, with provider, read-only mode, synthetic/actual provenance and noncanonical status. Existing SQLite projection paths validate actual linked stage identities; registered publications are immutable. Historical Groq outputs and the Groq adapter are unchanged. The new local provider-information GET never contacts the institutional endpoint.

The existing snapshot picker/history now recognizes read-only Sheshnag entries and uses actual provenance for labels. Registered results cannot invoke local MOCK run/resume. The visual design is preserved. Tests use genuine software fixtures and the existing strict fixture contract; authored drafts are never relabeled synthetic and no human reviews/H labels are fabricated.

## Measured offline verification

- **38 targeted deterministic tests passed**: contract envelopes, configuration limits, candidate isolation, output coverage, unknown outcomes, positive reconciliation, bounded polling, concurrent/stale submissions, interruption before ID persistence, tamper rejection, candidate/judge dependencies, semantic/merge/summary execution, registration and private policy gates.
- **412 backend tests passed, one existing CUDA skip — 413 cases, 179.79 seconds**, one complete regression run. All 375 previously accepted cases are preserved.
- **14 frontend tests passed**, retaining the original 12 and adding provider-label checks. Final TypeScript check and production build passed; build 40.79 seconds. Existing Vite chunk-size advisory and Starlette/httpx TestClient deprecation remain.
- The successful three-case fixture had **two mocked batches, three candidate responses, three judges, three synthetic semantic comparisons and three merged rows**. Completed resume added zero mock POSTs or encoding calls. These are software-test outputs, not actual remote LLM or MPNet inference.
- **Eight isolated headless-browser checks passed** against localhost with the successful fixture reused: provider selection, explicit MOCK/synthetic labels, accurate counts/charts, read-only controls, local provider status and separate canonical actual data. Screenshot inspected; the approved layout was preserved. The isolated server was stopped.
- Dependency consistency passed; no dependency was installed. Source/result hashes verify preservation of accepted historical evidence and original Groq/scientific modules. The CMD launcher's default help path was executed successfully without network access.

JUnit, frontend logs/build hashes, browser evidence, sanitized synthetic artifacts, source-contract references and final aggregate verification accompany this report. Synthetic working databases/profiles and private policies/credentials are excluded from the archive.

## Deferred campus requirements

Follow [CAMPUS_EXECUTION_GUIDE.md](CAMPUS_EXECUTION_GUIDE.md). Manual setup requires the personal key, actual catalogue IDs and a genuine current institutional authorization/quota/cost/parameter-policy record tied to the exact plan. Paid or unknown costs block submission. These records are blank templates, not preapproved facts. The owner must explicitly confirm the displayed plan before any upload/create; this task created no live authorization receipt.

Campus verification must establish actual authentication, catalogue/runtime behavior, worker availability and queuing, applicable quota/cost rules, original rubric compatibility, real batch completion/requeues, token accounting, local pinned semantics and final dashboard retrieval. Public documentation and mocked tests cannot establish those facts. No remote cancellation behavior, exactly-once worker execution or remote hardware allocation is promised.

Archive: `B:/MLSE/JudgeBreakPoint_TASK10B_REVIEW.zip`. Source, configuration/templates, lockfiles, tests, guide, reports, current production assets and verification evidence are included; credentials/tokens, environments, weights/caches, node_modules, private working files/databases and previous archives are excluded. CRC, required files, member hashes, credential exclusion and SHA-256 have external receipts. Stop after TASK10B-A; no TASK11B before project-manager review.
