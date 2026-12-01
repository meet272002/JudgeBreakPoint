# Sheshnag campus smoke execution

**TASK10B-A and TASK10B-B COMPLETED.** Actual minimal and three-case campus smoke passed on 1 December 2026; see [current outcome and limits](../task10bb/TASK10BB_REPORT.md). Further inference requires new owner scope. The owner confirmed authorized DAU campus access and the official key interface catalogue URL `https://sheshnag-api.dau.ac.in/v1/models`. The adapter pins `https://sheshnag-api.dau.ac.in/v1`; use the real campus network and normal TLS verification. Historical TASK10B-A evidence retains its original endpoint.

## Current bounded smoke path (TASK10B-B)

The owner-authorized one-case and original three-case flow now supports prompt-derived budgets:

```bat
Start-Sheshnag-Experiment.cmd prepare --bounded-smoke --case-count 1
Start-Sheshnag-Experiment.cmd campus --campus --bounded-smoke --case-count 1
Start-Sheshnag-Experiment.cmd resume --campus --bounded-smoke --case-count 1
```

Use `--case-count 3` for the original matrix only within its approved scope. Existing v1 commands/checkpoints retain their original strict policy contract. The private policy must bind the exact plan/catalogue. For v2, genuine published institutional usage/cost evidence can establish ordinary permission without separate administrator confirmation. Unknown quota remains unknown and server-enforced; never write an invented remainder or claim unlimited quota. The resource envelope reserves actual rendered prompt bytes, explicit outputs and three upstream attempts, with zero application retries. The judge wire is rechecked using the actual candidate answer before submission; excess reservation stops safely.

An enabled/selectable `unverified` model is permitted only in explicit bounded mode and its provenance status is retained in configuration. Models still require known sufficient context and supported chat runtime. Live pool runtime and catalogue legacy runtime are recorded separately. Original strict JSON schema and local field/score validation remain enabled. Native Sheshnag `CompletionResult.response` and OpenAI Batch envelopes are separately validated; errors and truncated answers remain failures.

`Experiment.reuse_completed_run(source_directory)` allows exact, immutable, same-account successful responses and local semantic scores from the minimal run to feed the expansion. It validates completed output hashes, payload bytes, batch/account binding and response cache before dispatch; only missing rows are submitted. Resume the same expanded run rather than creating it again. See [current evidence, outcomes and limits](../task10bb/TASK10BB_REPORT.md) and [gate review](../task10bb/POLICY_GATE_REVIEW.json).

## Legacy configuration and v1 policy contract

Merge the names in [sheshnag.env.example](../../deployment/sheshnag.env.example) into the ignored root `.env`; retain the existing Groq settings. Supply:

- `SHESHNAG_API_KEY`: the owner's **personal** API key, created in the institutional dashboard. A worker/org key is inappropriate. Never paste the key into chat, command arguments, screenshots or version control.
- `SHESHNAG_BASE_URL=https://sheshnag-api.dau.ac.in/v1` (fixed institutional origin).
- `SHESHNAG_CANDIDATE_MODELS` and `SHESHNAG_JUDGE_MODELS`: one or two comma-separated **actual catalogue IDs per role**, obtained below. No model availability is preconfigured or assumed.
- `SHESHNAG_POLICY_FILE=.local-tmp/sheshnag/policy.json`; use the existing private `JBP_STATE_DIR` if different from `.local-tmp/backend`.

Keep the existing CPU environment, dependencies and approved pinned MPNet cache. The launcher uses `.venv/Scripts/python.exe`; no installation is performed. Double-clicking it or running it without arguments displays help and makes **no network call**.

## On-campus workflow

Run from the repository root. The `--campus` flag is the operator's explicit assertion that actual authorized campus access is now available; do not use it off campus.

```bat
Start-Sheshnag-Experiment.cmd preflight --campus
```

This makes one authenticated model-catalogue GET, verifying connectivity and acceptance of the personal key. It saves a private dated catalogue snapshot and displays IDs. It submits no batch. Choose active chat entries with sufficient context and a compatible runtime. Catalogue presence does not prove an online worker, execution permission, schema compliance, quota, or zero cost. Upstream exposes runtime, quantization, source revision and context information; their actual DAU values remain unverified until this step.

After setting the model IDs privately:

```bat
Start-Sheshnag-Experiment.cmd prepare
```

Preparation uses the saved authenticated catalogue, at most 24 hours old, without network access. It validates the three frozen authored cases `AUTHORED_V1_F03_A`, `AUTHORED_V1_F07_B`, and `AUTHORED_V1_F05_B`. It displays the exact plan and catalogue hashes/counts. Original candidate/judge prompts and strict judge rubric are retained. Candidate requests exclude reference answers.

For C candidate models and J judges: candidates = 3C, judges = 3CJ, semantic comparisons = 3C, merged records = 3CJ, and nominal provider completions = 3C(1+J). References = zero. The smallest configuration is **3 candidates + 3 judges = 6 nominal completions**; the largest supported smoke is 18. These are planned counts, not executed remote results.

Copy [sheshnag-policy.example.json](../../deployment/sheshnag-policy.example.json) to the private policy path. Fill it **only with genuine current institutional information**:

1. Exact plan/catalogue hashes.
2. Authorized verifier identity, verification time and expiry, with timezone; validity is at most 24 hours.
3. Actual institution execution permission, remaining request/token allowance, quota evidence and zero applicable cost evidence. Positive, missing or unknown cost blocks submission. No paid upgrade is authorized.
4. Parameter/runtime compatibility evidence, including original strict structured judge output and the institution's worker-requeue policy.

The reviewed public contracts do not establish a quota/price endpoint that this adapter could safely invent. Therefore this is a **manual institutional evidence gate**, not automated entitlement verification. Consult the dashboard/administrator; do not manufacture values. If no suitable evidence is available, stop before live submission.

The policy validator reserves each selected model's full context allowance per nominal prompt and multiplies request/token headroom by the documented worker-retry allowance (at least three). This is a deliberately conservative planning reservation, not measured tokenization or verified DAU retry behavior. Confirm an allowance sufficient for worker requeues; actual server internals can repeat work and are not controlled by client idempotency.

Then:

```bat
Start-Sheshnag-Experiment.cmd campus --campus
```

The command refreshes authenticated catalogue information, checks exact policy scope/freshness and the pinned local embedding files, and displays the plan. Before any upload/create it requires the approving owner's name and the exact confirmation:

```text
SUBMIT SHESHNAG SMOKE <full displayed config_sha256>
```

No approval is prefilled. The genuine confirmation is saved privately, scoped to this plan and policy expiry. Subsequent new batch submissions recheck that receipt and policy. No `.env` or key value appears in logs or results.

Execution stays in the foreground: candidate upload/create/poll/download/reconciliation, then judge batches built from those validated candidate answers, local offline CPU MPNet semantics, existing strict merge and descriptive summary, then dashboard registration. All candidate groups must succeed before judge groups are submitted. JSONL groups contain one catalogue model each. Unrecognized/drop-prone parameters, streaming and multiple choices are rejected locally. Returned rubric, finish reason, identities and exact output coverage are validated.

## Waiting, interruption and recovery

Polling is every 15 seconds, with a default **300-second bound per batch**. `--poll-seconds` accepts a bounded window of 1–3,600 seconds. If a batch is still queued/running, the command stops with its checkpoint preserved. Closing the foreground process **does not cancel remote work**; no undocumented cancellation endpoint is called.

```bat
Start-Sheshnag-Experiment.cmd resume --campus
```

Use the same private models, personal key, plan and current policy. Known batch IDs are polled; completed responses and local outputs are reused. A fully completed run is hash-verified and reused without new submission or encoding. Credential rotation, changed input/config/catalogue, stale policy or changed cached output blocks reuse; do not edit checkpoints to bypass this protection.

A lost upload/create response is **unknown**, not proof of failure. Automatic POST retry is disabled. To reconcile a specific saved checkpoint:

```bat
Start-Sheshnag-Experiment.cmd reconcile --campus --batch-checkpoint .local-tmp/sheshnag/runs/<plan-hash>/candidate_0.batch.json
```

For an upload, recovery requires one uniquely named/size-matched file whose downloaded bytes exactly equal the saved input. For batch creation, recovery requires exactly one matching batch metadata key, input hash and file ID. Empty or multiple listings remain blocked; obtain institutional assistance. No “not found, submit again” assumption or blind batch-ID attachment is supported. After positive reconciliation, use explicit resume. Failed, missing, unexpected, duplicate or truncated outputs preserve raw evidence and block downstream work rather than being repaired into success.

Checkpoint/result state is under `.local-tmp/sheshnag/runs/<plan-hash>/`; original provider credentials remain solely in private environment configuration. Independent process locks protect run and batch operations. Private owner/policy records are not copied into the dashboard.

## Dashboard handover

Completed runs publish as separate, immutable, read-only `sheshnag_<hash>` entries under `<JBP_STATE_DIR>/sheshnag_runs/`. Their model/provider/mode labels distinguish actual campus outputs from synthetic software tests. The normal API retrieves the result/metrics/status; `GET /api/v1/providers/sheshnag` reports local integration/registration information and never contacts campus.

Load this version of the backend/frontend before viewing new entries. If an older foreground backend is still running, stop it normally from its own terminal and restart with `Start-JudgeBreakPoint.cmd`; the existing launcher intentionally reuses healthy services. Once current code is loaded, Refresh workspace discovers completed registrations without source edits or another restart. No remote submission controls were added to the dashboard.

The canonical 200 actual evaluations remain separate. References are unreviewed; disagreement does not prove judge failure. **No 50,000-completion operation exists in this smoke command.** Larger execution requires a separate project-manager decision after genuine successful campus smoke verification. Stop before TASK11B.

Contracts: [user workflow](https://sheshnag.io/using-sheshnag/), [API reference](https://sheshnag.io/reference/api/), [parameter caveats](https://sheshnag.io/reference/openai-compatibility/), and [pinned official source index](API_CONTRACT_SOURCES.json). Public upstream behavior is not proof of the installed institutional version.
