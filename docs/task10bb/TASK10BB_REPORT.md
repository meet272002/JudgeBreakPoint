# TASK10B-B ? institutional correction and actual campus smoke

1 December 2026 (Asia/Calcutta). **TASK10B-B COMPLETED: actual one-case and three-case Sheshnag smoke, final tests and durable reuse verified.**

The authorized endpoint is now `https://sheshnag-api.dau.ac.in/v1`. The adapter, experiment provider identity, dashboard endpoint descriptor, environment example and active campus guides use the corrected API host. Exact HTTPS allowlisting remains enabled; the former API host, HTTP, lookalikes, userinfo, alternate ports, query strings, fragments and wrong paths are rejected. Normal TLS, disabled redirects/environment proxies, credential protection, unknown-outcome blocking, no automatic POST retries and immutable checkpoint identities remain intact. Historical results, source-review receipts and archives retain their recorded endpoint.

## Actual outcome and accounting

Authenticated catalogue preflight returned **35 actual IDs**, retained in [catalogue summary](catalogue_summary.json). The initially servable Gemma4 candidate batch failed terminally because its model could not load (HTTP 500); that one request, raw provider error and batch checkpoint were preserved. It was not retried or relabelled as success. No judge was submitted for that failed plan.

A separate minimal plan used the already-loaded `llama3-2-3b-q4km` entry, served as `llama3-2-3b` by llama.cpp. One actual candidate answer and one actual original strict-schema judge result succeeded, followed by one actual offline local MPNet comparison and one merged record. Registration: `sheshnag_e0c1518f713965fe`.

Only after that verification, the original three fictional cases were completed: `AUTHORED_V1_F03_A`, `AUTHORED_V1_F07_B`, `AUTHORED_V1_F05_B`. Expansion reused the first candidate/judge responses after exact payload, account binding and completed-cache hash checks. Its semantic score was also reused without encoding it again. Only two new candidate and two new judge rows were submitted. A polling bound left the judge batch running; explicit resume polled its saved ID without recreating it. Final registration: `sheshnag_08e8275bdf41eacb`.

**Unique actual totals: three candidate successes + three judge successes, three actual semantic comparisons, three merged records, zero reference generations.** Including the earlier Gemma load failure, seven logical requests in five remote batches were submitted. The one-case cohort overlaps the three-case cohort and must not be added again. Successful provider responses report **2551 prompt + 701 completion = 3252 total tokens**. Usage for the Gemma failure was not reported; it is not assumed zero. Server internal attempts cannot be inferred from successful outputs. [Actual measurements](LIVE_SMOKE.json) retain per-case usage and original J/S/D/d values.

## Policy gates and resource budget

The revised owner directive authorized local gate simplification and bounded ordinary student inference within documented institutional permissions and zero applicable cost. DAU's own [hosted homepage](https://sheshnag.dau.ac.in/) presents the platform as a commons without a cloud bill or credit-card requirement. Its [hosted prompt guide](https://sheshnag.dau.ac.in/docs/using-sheshnag/) documents ordinary personal-key batch submission. Those published institutional statements support the scoped permission/cost decision; no separate administrator attestation was invented. This is an interpretation of the published ordinary-user workflow, not a claim of unrestricted institutional permission. Saved private policy/owner receipts bind exact plan/catalogue hashes and expire within six hours.

The installed OpenAPI advertises no account quota/pricing endpoint. Remaining numeric quota stays **unknown and server-enforced**; absence of an endpoint is not claimed to prove unlimited quota. Authentication, catalogue visibility, scheduling/capacity/context checks, rate limits and server rejections remain authoritative. No admin, key-list, worker control, adoption, proxy, VPN or TLS bypass was used. The owner key stayed in ignored root `.env`; private settings now select the successful model and expanded policy.

The old 3538944-token figure was internal arithmetic: three times the full model context per candidate/judge row, multiplied by three upstream attempts. Context capacity is not expected prompt usage. New v2 reservations derive from actual narrative and original rendered candidate/judge prompts, explicit output limits (512/1024), chat/schema overhead and an initial 2048-byte candidate-answer provision. Input reservation uses one UTF-8 byte per token plus overhead, more conservative than the public Sheshnag server's three-bytes-per-token heuristic. These are estimates, not exact model tokenization; no tokenizer/model was downloaded. Before each judge batch the ACTUAL candidate-dependent wire must fit its prepared envelope, otherwise submission stops. Three upstream attempts remain reserved per documented worker failure behavior; application retries are zero.

| Scope | Nominal request cap | Prompt/output reservation | With three upstream attempts |
| --- | ---: | ---: | ---: |
| Minimal one case | 2 | 7848 estimated tokens | 23544 tokens / 6 attempts |
| Original three cases | 6 | 23829 estimated tokens | 71487 tokens / 18 attempts |

These are planning envelopes, not verified remaining balances or charges. Expansion dispatched only four fresh requests through cache reuse. See [gate classification and hashed evidence receipts](POLICY_GATE_REVIEW.json).

## Compatibility and methodology

The catalogue's legacy Gemma runtime differed from the live pool. Public upstream model documentation and pinned scheduler/executor source describe serving profiles and runtime forwarding; actual pool/runtime was recorded rather than rewriting catalogue metadata. The Gemma load failure showed why catalogue membership alone is insufficient.

The selected Llama entry is **unverified in provenance**, which Sheshnag documents as selectable/schedulable. Bounded mode explicitly retains that status; default legacy mode still rejects it, and requested/deprecated entries remain rejected. Known sufficient context and supported chat runtime remain mandatory. The original `json_schema` judge wrapper is documented by llama.cpp and was verified by actual returned rubric and strict local validation. No loose-JSON fallback or rubric relaxation was needed. The installed result format is native `CompletionResult.response` (direct `chat.completion`), not an OpenAI Batch HTTP envelope. Both formats now have explicit validation; raw error/truncated/duplicate/missing/unexpected outputs remain failures. The first successful candidate was reconciled from its existing batch after this compatibility fix, without resubmission.

Candidate and judge use the **same Llama model**. These are `EXPLORATORY_UNREVIEWED` integration results with unverified reference drafts; they are not independent judge evaluation, human H labels, scientifically validated E, ordered labels or an established breakpoint. Groq histories and canonical 200/controlled 217 cohorts remain separate and unchanged. No 50000-completion workload was launched.

## Verification and durable handover

Final complete regression: **472 passed / one existing CPU-only CUDA skip / zero failures**. All 452 previous passing IDs are preserved; 20 new passing IDs were added. Targeted tests: 54 passed, covering endpoint protection, policy scope, actual-wire budget rejection, one-case orchestration, native response validation, same-account expansion reuse and cross-account rejection. The final suite retains all four original old-host parameter IDs alongside the new endpoint cases; complete previous-ID subset verification passed. Final XML: `regression_preserved.xml`. Initial pytest sandbox directory-permission failure and a test-only shared registration-directory collision were corrected without modifying production evidence; intermediate XML remains historical.

Actual final output hashes, J/S/D/d formulas, 1/3-case local API read-only registrations and inactive foreground status passed. A completed-run check replaced the HTTP request method with a failing guard and supplied no encoder: it returned cached success, proving zero remote dispatch and zero semantic encoding. No dependencies were reinstalled. Approved local pinned MPNet weights were loaded from cache, with network/model downloads disabled.

Private authoritative checkpoints remain under `.local-tmp/sheshnag/runs/<plan-hash>/`. Failed Gemma: `6b491fd03021001d4513e5672c61ed49f58e0bada7d7452400f621cb0c81ec76`. Successful minimal: `e0c1518f713965fea57239f597bed76f272de4ef94928422f8584ee9b744a59f`. Expanded: `08e8275bdf41eacb8198aa4d9ffeb0d0bcd9bf1dffcfbed65fff692e4bdcd46b`. Old provisional preparation and all raw/checkpoint evidence are preserved. Expanded `reuse_source.json` depends on the completed minimal state: preserve both directories. Never edit or delete either to rerun work. No new inference is necessary to view saved results. Current application source exposes the new registrations; an already-running old backend may require an ordinary restart to load changed code.

Review payloads exclude credentials, private policy/owner records, operational databases, raw checkpoints and environments. No further campus, paid, large-scale or publication work is authorized by this completion.
