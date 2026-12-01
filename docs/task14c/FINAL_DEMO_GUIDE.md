# Frozen credential-free demonstration

Use `Start-Final-Demo.cmd` from the project root. It restores all five saved Sheshnag views into a separate local state, keeps hosted execution disabled and serves the prebuilt dashboard/API at **http://127.0.0.1:8784**. Read-only browsing requires no API key, operator token, model weights or Node development server. Stop the foreground server with Ctrl+C.

The existing workspace already has its Python environment. An extracted release intentionally omits installed dependencies. To reuse the current environment without installing anything:

```powershell
$env:JBP_PYTHON='B:\MLSE\JudgeBreakPoint\.venv\Scripts\python.exe'
# Run this in the extracted release root:
.\Start-Final-Demo.cmd
```

`JBP_PORT` can select another free local port. Each release root has an isolated `.local-tmp/final-demo` state. The included Windows CPU lock, Linux/Torch dependency files and frontend package lock document the accepted environments; no installation or model download is part of this demonstration.

1. Select **TASK05**: 200 original evaluations, 100 candidate outputs, 50 cases. Older TASK04A/04B views overlap it.
2. Select **TASK13**: 217 actual judgments of constructed answers. Its 109 answers are authored inputs, not hosted generations. TASK12's 205 judgments overlap it.
3. Select **`sheshnag_4df736c2a1584b07`**: 32 new Stage B evaluations.
4. Select **`sheshnag_ca1240b4c660c109`**: all 50 Sheshnag evaluations, representing 100 hosted completions. Earlier Sheshnag views contain 1, 3 and 15 cases and overlap this composition.
5. Open **Judge reliability** and **Response explorer** to inspect J, raw cosine, S, D and d. Show unreviewed references/no human labels. The controlled scientific status card explicitly reports E unavailable and breakpoint NOT_ESTABLISHED.
6. Open **MLSE performance lab**, **System monitor** and **Reports & artifacts**. Hardware, simulation and database timings remain separate from scientific inference. Included figures and final screenshots are indexed in the master evidence index.

The global successful-hosted total is **300 + 217 + 100 = 617**; judge evaluations are **200 + 217 + 50 = 467**. Never sum dropdown snapshot counts. No inference, simulation or benchmark execution is needed to demonstrate these results.

The freeze is final for this submission: Stages C/D/E are deferred, the 50,000 actual-inference target remains unmet, and TASK15A awaits project-manager approval. Historical execution launchers and source are preserved as research provenance; the final demonstration uses `Start-Final-Demo.cmd`.
