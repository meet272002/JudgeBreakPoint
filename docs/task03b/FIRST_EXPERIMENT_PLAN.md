# First live experiment plan

**PROPOSED, NOT EXECUTED. Current live gate: BLOCKED.** Use the authored benchmark as a separately approved instrument, not a replacement claim for Reddit. Replace config.cases with the new privately reviewed snapshot after genuine annotations; keep the manifest/context/reference bindings. The current draft paths intentionally fail review gates.

| Plan | Cases | Reference calls | Candidate calls | Judge calls | Nominal completions | Max provider attempts | Full-allowance pricing scenario |
|---|---:|---:|---:|---:|---:|---:|---:|
| smoke_v1 | 5 | 0 | 10 | 10 | 20 | 40 | $0.155232 |
| pilot_v1 | 50 | 0 | 100 | 200 | 300 | 600 | $4.501440 |

Smoke: five reviewed cases, two candidate configurations, one bounded GPT-OSS judge, actual local mpnet cosine, strict merge and analysis. Pilot: about fifty reviewed cases, the same two candidates, GPT-OSS and proposed Qwen judges, reuse identical candidate responses across judges. Their reports remain separate; do not pool incompatible evaluators. All outputs go to new child directories under experiment_runs, which is excluded from Git/archive. Candidate prompts exclude references and judge prompts exclude candidate identities.

N cases, C candidates, J judges: optional reference calls N only if needed; candidates N*C; ordinary judge calls N*C*J. Reviewed authored references need zero generation calls, hence 20 smoke / 300 pilot. Optional generation would raise these to 25/350, but is not supported or activated by this first-run gate. Production qa_v1 is unchanged and qa_v2 remains inactive.

Controlled-response validation is separate: 109 constructed answers across 12 cases, two judges, one pass would add 218 judge calls and zero candidate/reference calls. Three repeats would mean 654 controlled judge calls; with two attempts per request the corresponding ceilings are 436/1,308 provider attempts. This is a future separately authorized challenge adapter/study, not an automatic option enabled in the ordinary runner. No controlled correctness labels are independently verified now.

Timeout 60s, at most two attempts per request; SDK automatic retries are disabled. Candidate output cap is 800 and bounded judge cap 2,048, including applicable reasoning output. Pricing scenarios use 8,192 assumed input tokens per request and every permitted retry at full output cap. They are conditional planning figures, not observed tokens, a provider quote or a hard spend cap. Actual input length, refusals, context accounting, future prices and shared-account usage can differ. Current provider limits and available daily headroom are unknown; no overnight completion claim is made. The timeout-only ceiling could be 40 minutes for smoke and 10 hours for pilot before backoff/pacing/local work, not an expected duration. Operator pacing and provider 429 handling are not a verified account scheduler.

The owner must privately record credential configuration, dated account active-model/quota evidence, rights/external-processing permission and approval of the exact final config digest. Blank schemas in config/experiments/approval_templates are deliberately unapproved. Required usage status is APPROVED_FOR_SPECIFIED_EXTERNAL_EVALUATION; account source OWNER_APPROVED_ACCOUNT_VERIFICATION; owner run status APPROVED_SPECIFIC_LIVE_RUN with matching config_sha256/dataset_manifest_id/max_provider_attempts. Account evidence also needs active_model_ids, quota_evidence_reference and per-model positive rpm/tpm/rpd/tpd. These are accountable local records, not cryptographic identity or third-party legal permission. Embedding-only chat approval does not populate any live-run approval.

Read-only commands (expected BLOCKED now; use a new report path each time):

```powershell
.venv/Scripts/python.exe Scripts/experiment_preflight.py --config config/experiments/smoke_v1.json --output .local-tmp/task03b-smoke-preflight.json
.venv/Scripts/python.exe Scripts/experiment_preflight.py --config config/experiments/pilot_v1.json --output .local-tmp/task03b-pilot-preflight.json
```

Exact future execution commands, **NOT EXECUTED and not authorized by this document**:

```powershell
.venv/Scripts/python.exe Scripts/run_experiment.py --config config/experiments/smoke_v1.json --execute
.venv/Scripts/python.exe Scripts/run_experiment.py --config config/experiments/pilot_v1.json --execute
```

The CLI rereads preflight and refuses missing mandatory gates before client initialization or output creation. Existing outputs are preserved. It never launches after a preflight report automatically; --execute and the matching owner decision are both required. Use this entry point for the approved first run; generic stage CLIs remain lower-level tools and are not an approval service. Single-writer input stability is required; no concurrent input mutation or database transaction guarantee is provided.
