# Stage B evidence and recovery

The exact plan is `STAGE_B_MANIFEST.json`. `Scripts/sheshnag_stage_b.py` extends the existing durable batch coordinator; no endpoint, scientific prompt, schema, scoring formula or dependency was replaced. It verifies the 18 prior evaluations and selects only the remaining 32 frozen authored cases. Candidate input JSONL is prepared before approval; judge input depends on the actual candidate answers and must pass the approved full-stage token guard before submission.

The owner explicitly confirmed manifest `a6705cd5a834a5e5a6f5cf4eee92ec169e95d80e8b6e403ea9f65da835d6349f` in the conversation, including 64 nominal completions, 192 upstream attempts, 756459 estimated tokens, zero application retries and zero applicable charges. The separate owner receipt, personal key, account bindings and operational policies remain private. The review archive does not restore execution authority.

`actual_stage_b` contains the 32 new case evaluations. `cumulative_50` is a read-only composition of the smoke's three cases, Stage A's 15 and Stage B's 32. Its original row identities are preserved. It adds no inference or semantic encoding and overlaps all three source snapshots. Use the composition once when reporting cumulative coverage. Historical Groq experiments remain separate.

`actual_provider_outputs` contains the actual returned completion payloads. Reconciled private checkpoints retain original batch IDs and exact wire/account hashes. Public `ACTUAL_PERFORMANCE.json` reports successful token usage and batch lifecycle measurements; missing worker attempt counts or per-prompt latency remain unavailable. `SCIENTIFIC_COMPARISON.json` supplies all descriptive metrics, score distributions and threshold sensitivity, with limitations.

Using the existing environment, the targeted test command is:

```powershell
.venv/Scripts/python.exe -B -m pytest tests/test_sheshnag_stage_b.py tests/test_sheshnag_stage_task12br.py tests/test_sheshnag_task10b.py -q -p no:cacheprovider --basetemp=.local-tmp/pytest-stage-b-review
```

These tests use synthetic MockTransport and an injected synthetic encoder. They never create actual provider results. `REGRESSION.xml` records the final full suite; prior test-ID retention and actual API/output checks are in `VERIFICATION.json`.

Actual completed-run resume was separately checked with remote requests blocked, no semantic encoder loaded and unchanged JSONL hashes. Operational recovery uses the same exact bound runtime and known batch IDs. Unknown POST outcomes preserve reservations and require positive identity reconciliation; an empty listing never authorizes resubmission. Completed expensive work must remain cached.

The lightweight review archive contains current relevant source/tests, the frozen authored dataset, public Stage B evidence and selected prior reports. It complements the prior full release; dependencies, model weights, private state and previous archives are excluded. External archive SHA and verification receipts avoid self-referential hashes.
