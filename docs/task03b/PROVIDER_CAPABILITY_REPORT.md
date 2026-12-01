# Groq capability preflight

Official docs inspected 28 November 2026. Installed SDK: groq 1.7.0; local create-signature parameter inventory is in checkpoint_verification.json. Imports/signatures are not live provider compatibility tests. Credential configuration is absent; no authenticated model-list request and no completion request were made. Published capabilities do not establish project/account entitlement.

| Role / ID | Published context / completion caps | Published USD per million input / output tokens |
|---|---:|---:|
| Historical reference/default judge openai/gpt-oss-120b | 131,072 / 65,536 | .15 / .60 |
| Candidate A openai/gpt-oss-20b | 131,072 / 65,536 | .075 / .30 |
| Candidate B and proposed extra judge qwen/qwen3.8-27b | 131,072 / 16,384 | .80 / 4.00 |

[Models/pricing](https://console.groq.com/docs/models), [GPT-OSS-20B page](https://console.groq.com/docs/model/openai/gpt-oss-20b), [Qwen page](https://console.groq.com/docs/model/qwen/qwen3.8-27b). Qwen is listed as preview, appropriate only for evaluated/approved experimental use with discontinuation risk. No production model identifier was replaced.

[Structured outputs](https://console.groq.com/docs/structured-outputs) lists strict json_schema support for these three IDs. Streaming and tools are excluded in this mode. The existing judge schema and production prompts remain unchanged. Optional bounded profiles cap judge completions at 2,048; candidates retain their original 800 cap. A schema-compliant answer can still be wrong or truncated operationally.

[Reasoning documentation](https://console.groq.com/docs/reasoning) supports GPT-OSS low/medium/high; include_reasoning is GPT-OSS-specific. Qwen supports none/default/low/medium/high and its own reasoning_format options. The proposed Qwen judge uses none and omits include_reasoning. Raw reasoning format is rejected with structured output. Capability validation rejects unknown parameters, efforts, excessive caps and streaming before dispatch. Existing baseline settings remain available; profile activation for a live run needs explicit owner approval.

[Rate limits](https://console.groq.com/docs/rate-limits) are organization-level RPM/RPD/TPM/TPD, potentially with separate input/output limits. Published developer examples are not this account's quotas. Record actual active IDs, limits, available daily headroom and account spend restrictions before preflight can pass; account evidence expires after seven days. Shared-account activity and RPM/TPM pacing still affect completion.

[Batch documentation](https://console.groq.com/docs/batch) describes discounted asynchronous processing, a 24-hour–7-day window and JSONL size limits of 50,000 requests/200 MB. The inspected chat-model list includes GPT-OSS variants but not Qwen; do not assume this two-candidate plan can use Batch. No batch submission or batch implementation was attempted. The first-run CLI is synchronous and foreground.

If an account lacks a configured model, stop and ask the owner to select a reviewed alternative. A third-family Llama judge would require entitlement and JSON-object fallback/schema validation rather than assuming current strict-schema support; consolidated docs mark those models enterprise. Muse has published strict support but enterprise access and different always-reasoning parameters. Neither alternative is activated. Qwen self-judging candidate B remains a methodological limitation even though it differs from GPT-OSS.
