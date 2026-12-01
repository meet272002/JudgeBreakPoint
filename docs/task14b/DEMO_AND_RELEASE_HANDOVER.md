# TASK14B local release handover

The release integrates saved actual Sheshnag smoke snapshots with the current application and research documentation. Stage A is owner-approved but institutionally blocked. Nothing in this package grants inference permission, restores an API key, submits a prompt or resolves the unrelated old unknown Qwen outcome.

## Existing configured workspace

Do not reinstall dependencies, download weights or recreate successful runs. Existing saved registrations already work. To import the included saved read-only snapshots into a fresh private local state, or idempotently verify existing copies:

```powershell
.venv/Scripts/python.exe -B -m Scripts.import_sheshnag_release
```

`--state-dir .local-tmp/<new-state>` selects an isolated project-local destination. Choose a path that remains inside this workspace. The importer verifies byte hashes, registration/config/completion identities and a fixed member allowlist, rejects conflicting existing files before writing, and publishes the registration marker last. It never restores batch checkpoints, private owner/policy receipts or execution authority and has no provider client. It imports one-case and three-case snapshots as separate read-only views; the one-case data overlap the three-case result and must not be added again.

Use `Start-JudgeBreakPoint.cmd` with the existing dependencies. The dashboard remains localhost:5173 and API 127.0.0.1:8000. A running older backend must be stopped normally in its own terminal and restarted to load current source. If an isolated state is used, set `JBP_STATE_DIR` accordingly before startup. Reuse the existing private local operator token for MOCK controls; never print or package it. Read-only viewing of the imported research does not require a Sheshnag API key or embedding weights.

## Demonstration sequence

1. Browse canonical task05 original and task13 controlled snapshots separately; task12 is overlapping history.
2. Select final `sheshnag_08e8275bdf41eacb`; show three actual records, original J/S/D/d, strict rubric and actual token accounting.
3. Explain that `sheshnag_e0c1518f713965fe` is the overlapping minimal subset; six unique successful completions total across those views.
4. Show the failed Gemma request in sanitized reports, with failure usage unreported and no retry.
5. Review [Stage A gate](../task12b/STAGE_A_EXECUTION_GATE.json): owner approval true, institutional allowance/batch cap unverified, zero new submissions. The immutable original manifest's historical flag remains unchanged; the separate gate is current authority.
6. Show retained actual GPU measurements and simulated durability/scheduling evidence only under their existing labels. Neither is live large-scale Sheshnag inference.
7. Present [research summary](RESEARCH_SUMMARY.md) and missing independent human/ordering evidence. Do not claim validated correctness or an established breakpoint.

The provider status endpoint reports completed actual registrations without asserting current remote capacity. Prior frontend tests/typecheck/build and browser journey are reused only after exact source/build comparison. No new browser journey, model run or benchmark is represented as performed in TASK14B.

## Continued execution and publication

No new Stage A batch ID exists, so there is no Stage A inference to resume. Safe preparation remains `.venv/Scripts/python.exe -B -m Scripts.sheshnag_scale_plan`; it is offline and creates no execution approval. Before any future dispatch, establish applicable institutional allowance and active batch limits, refresh compatible model/capacity/policy evidence and apply the existing exact owner cap. Keep original identity/payload checks, strict rubric, reference isolation, zero application retries and unknown-outcome accounting. Do not use the one/three-case smoke CLI as an oversized scale command.

No Stage B or larger work, paid service, model download, external publication, reviewer outreach, remote deployment or public upload is authorized here. The package is a local review/demonstration artifact, not an operational checkpoint backup. Preserve all original private batch state and known unknown outcomes separately.
