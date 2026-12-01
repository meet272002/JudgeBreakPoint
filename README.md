TASK14D FINAL CLOSURE (1 December 2026): 617 actual hosted successes / 467 judge evaluations, including 100 Sheshnag successes across all 50 narratives. Two owner-attested genuine independent reviewers supplied 96 reviewer-item assessments on 48 examples. Quadratic weighted kappa 0.88; 42 resolved examples (35 representative, seven diagnostic), six disputes remain pending by explicit owner direction. Zero adjudications. Reference support is reviewed only for this subset; full corpus remains unreviewed. Breakpoint NOT_ESTABLISHED. See docs/task14d/TASK14D_REPORT.md and MASTER_EVIDENCE_INDEX.md. No new hosted inference, C–E or TASK15A authorized. Preserve historical evidence and unknown outcomes. Older human-count/status statements below describe their historical release, not current TASK14D analysis.

# JudgeBreakPoint

**Final academic release: TASK14C, frozen after accepted Stage B.** Verified totals: **617 successful actual hosted completions, 467 judge evaluations**, including **100 Sheshnag completions across all 50 cases**. Stages C, D and E are **deferred future work**; TASK15A awaits project-manager approval. No further hosted inference is authorized. See the [final release report](docs/task14c/FINAL_RELEASE_REPORT.md), [results](docs/task14c/FINAL_RESULTS.json) and [master evidence index](docs/task14c/MASTER_EVIDENCE_INDEX.md).

Run **`Start-Final-Demo.cmd`** for the credential-free, prebuilt dashboard/API at **http://127.0.0.1:8784**. It restores the final read-only snapshots using existing dependencies, with no provider key, embedding weights or private input database. See the [final demo guide](docs/task14c/FINAL_DEMO_GUIDE.md). The earlier development launcher and historical TASK14B release remain preserved.

The original **50,000 actual-inference target remains unmet**. The **9,999 fully completed simulated completions** and **50,000 synthetic database records** are systems evidence, not actual inference. Sheshnag uses the same candidate/judge model; references are unreviewed, independent human annotations are zero, and a scientifically validated breakpoint is **NOT_ESTABLISHED**.

JudgeBreakPoint compares LLM judge scores with semantic similarity. Disagreement is an observation to investigate, not independently measured correctness or confirmed judge failure.

## Start on Windows

Use the existing Python 3.12 CPU environment and installed frontend dependencies. Do not recreate them or download weights for browsing results.

```bat
Start-JudgeBreakPoint.cmd
```

- Dashboard: http://localhost:5173
- Backend: http://127.0.0.1:8000/api/v1/health
- Swagger: http://127.0.0.1:8000/docs
- OpenAPI: http://127.0.0.1:8000/openapi.json

Keep the startup/service console open. The launcher reuses healthy local services. After updating source, stop the older backend from its terminal and relaunch; a healthy older process does not automatically load new code. It rejects unexpected or LIVE-enabled services. Both listeners bind to 127.0.0.1.

For explicit foreground backend startup: `.venv\Scripts\python.exe -B -m backend --port 8000`. Run `npm run dev` from `frontend` separately if needed. Frontend production verification uses `npm run typecheck`, `npm test`, and `npm run build`. The existing single-origin static option is `python -m uvicorn deployment.application:app --host 127.0.0.1 --port 8000` with LIVE disabled; see the deployment guide.

A fresh checkout needs the provided dependency lockfiles; do not reinstall an already configured environment. CPU and optional CUDA installations are separate in [DEPLOYMENT_GUIDE](docs/task10/DEPLOYMENT_GUIDE.md). No environment, model weights/cache or node_modules is distributed in review ZIPs. Read-only browsing does not initialize an embedding model.

## Operator authentication and MOCK

Creating/executing local MOCK experiments requires a private operator credential. Initialize it once without displaying it:

```powershell
.venv\Scripts\python.exe -c "from pathlib import Path; import secrets; p=Path('.local-tmp/backend/operator.token'); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(secrets.token_hex(32)) if not p.exists() else None; print('Private operator credential ready')"
```

Use that private file locally in the dashboard password field; never put its value in source, URLs, chat or screenshots. It is sent only as the Authorization header and is cleared when leaving Experiment Management. `JBP_OPERATOR_TOKEN_FILE` can select an existing private file. `JBP_STATE_DIR` selects project-local private state under `.local-tmp`.

Plan preview and creation never execute. Choose one case, one candidate and one judge in MOCK mode, preview, create, then explicitly Run MOCK. A completed run has three jobs/two mock provider attempts. Resume reuses success without extra attempts. MOCK values are synthetic, including semantics, and are not research measurements. Unknown outcomes retain their reservations and are never automatically retried. Historical research snapshots are read-only.

LIVE requires additional exact server-side authorization, provenance, account/quota and financial gates; this release authorizes no hosted or campus submission. Merely setting an environment flag is insufficient.

## Actual study cohorts and historical snapshots

| Snapshot | Evaluation records | Meaning |
|---|---:|---|
| task05 | 200 | Canonical original exploratory study: 50 cases, 100 generated answers |
| task12 | 205 | Historical partial controlled snapshot; overlaps task13 |
| task13 | 217 | Current controlled recovery study: 109 draft identities, 108 unique case/text pairs |

The two current study cohorts contain 417 evaluation records, analyzed separately. Do not add TASK12's 205 again, or add overlapping TASK04A/TASK04B snapshots. SQLite diagnostic totals include these overlapping snapshots and separate MOCK records; they are not independent sample sizes. Controlled semantics comprise 109 actual offline MPNet comparisons, not new measurements on every dashboard view.

The remaining Qwen F19_B correct_verbose transport outcome is explicitly unresolved. TASK12's 210-attempt history remains unchanged; recovery has a 223-attempt cumulative lineage under the original 436 ceiling. Do not retry that unknown request or reset a ledger. All intended degraded drafts have both judge outputs, but their intended categories and references remain unreviewed.

There are **zero genuine human annotations**. H and E=|J-H| are unavailable. Breakpoint is **NOT_ESTABLISHED**: no independently validated H or eligible ordered challenge variable exists. Difficulty proposals and nominal domains/reasoning categories are not validated orderings. D=|J-S|, S=(C+1)/2 and d=J-S remain descriptive. See [scientific findings](docs/task13/TASK13_REPORT.md) and [breakpoint protocol](docs/task13/BREAKPOINT_PROTOCOL.md).

## Systems demonstrations are separate

TASK06 is an actual RTX 4050/CPU embedding benchmark; accepted CUDA FP32 and pinned MPNet are distinct from benchmark-only FP16. TASK11B's 9,999 simulated completions / 13,332 core jobs demonstrate software scheduling and durability, not hosted inference. Its optional 49,998-output plan was bounded/incomplete. No 50,000-completion LLM experiment has run. Use retained figures and reports; do not rerun these benchmarks for a demonstration.

[Faculty demo](docs/task14a/DEMO_GUIDE.md) explains the recommended presentation order and these distinctions.

## Storage, recovery and release archives

Authoritative source/result files and attempt journals are preserved; SQLite is a rebuildable projection. Administrative commands are `python -m backend.database init|import|verify|backup|restore|rebuild|reconcile`. Use `--state-dir` under `.local-tmp` and a new private `--backup` destination; back up before maintenance and stop active writers. SQLite uses transactions, foreign keys and WAL. Both filesystem publication and SQLite reconciliation preserve successful expensive work.

Private operational databases, private checkpoint sidecars/manifests, job-state caches and operator policies are excluded from the final review ZIP. The release contains scientific outputs, sanitized attempt evidence and checkpoint state exports. Release-only registration manifests omit private checkpoint dependencies so a fresh read-only database can import the retained studies. Source workspace originals are not rewritten. Restoring live operational recovery requires the owner's private state and separate authorization; the review ZIP is not a substitute for that state.

The archive's internal REVIEW_CONTENTS indexes member hashes. Its archive-level SHA-256 receipt stays external. Adding checksum files inside a verified ZIP changes its size/member count/hash.

## Human review and campus handover

Send only [the blinded reviewers folder](docs/task13/human_review/reviewers) to two independent people. Do not share coordinator keys, judge/model/semantic/category results or the casebook before independent assessment. All 133 review items remain blank. [Human review handover](docs/task14a/HUMAN_REVIEW_HANDOVER.md) describes genuine intake, validation and adjudication; no automatic promotion to validated H is available.

TASK12B-R completed the exact approved DAU Stage A: 30 new actual completions, 15 semantic/merged records, six batches and 14965 reported tokens, with no new failures or retries. Cumulative Sheshnag successes are 36; older overlapping smoke views are not added twice. The previous numerical-allocation gate was an internal proof requirement, not a DAU denial; original batches passed server admission. Account balance remains unknown and no Stage B/larger work is authorized. [Current report](docs/task12br/TASK12BR_REPORT.md), [Stage A gate](docs/task12b/STAGE_A_EXECUTION_GATE.json), [self-host feasibility](docs/task12br/SELF_HOST_FEASIBILITY.md) and the historical [TASK14B saved-release handover](docs/task14b/DEMO_AND_RELEASE_HANDOVER.md) distinguish current experiments from prior local release snapshots. No TASK15A, model download or self-host install began.

## Final verification

See [TASK14A report](docs/task14a/TASK14A_REPORT.md) for exact final backend/frontend results, startup and headless journey, bounded security checks, preserved research hashes and archive verification. Existing regression cases remain; one closed-console foreground-cleanup regression was added for a confirmed release blocker. The TASK14A statements describe that historical release. Current local integration and documentation are in [TASK14B](docs/task14b/TASK14B_REPORT.md); they add no inference, human labels, model downloads or publication authority.
