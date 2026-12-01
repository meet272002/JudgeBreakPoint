# TASK13 - recovery and scientific investigation

30 November 2026 (Asia/Calcutta). **TASK13 deliverables completed with explicit limitations. Controlled experiment coverage remains PARTIAL: 217/218.** No TASK14 work was started.

## Recovery and authorization

The original TASK12 checkpoint held 205 successful jobs, one genuinely uncertain Qwen transport outcome and twelve EXHAUSTED-labelled jobs with zero provider reservations. Exact case/reference/answer/request identities and original checkpoint spec hashes proved those twelve were independent judge jobs, not dependents of the uncertain request. A separate allowlisted recovery adapter used the existing BudgetedClient, quota governor, single-writer lock and durable scheduler. The ordinary controlled runner's global unknown guard remains unchanged. No unknown request was automatically retried.

The recovery ledger retains the complete original 210-record history as an immutable prefix, including the unknown reservation, and preserves the original 436-total attempt ceiling and two-attempt per-job bound. A fresh HTTP 200 models-list check confirmed both required active models. The owner's genuine same-day Free/no-upgrade confirmation remained within the existing 24-hour account gate; known history, unknown reservations and the conservative 20000-token/30-request buffer per model were charged. Limits were 30 RPM, 1000 RPD, 8000 TPM and 200000 TPD, tightened by actual headers and rate-limit responses. No paid upgrade or paid allowance was authorized; an invoice audit is not claimed.

All twelve undispatched jobs completed in **13 new attempts**, including one recovered HTTP 429. Cumulative provider attempts are **223**, including five total rate-limit rejections and the original one unknown outcome. New reported tokens: **9453**; recovery wall time **73.19 seconds**, including **60.75 seconds** of quota waiting. There were zero candidate/reference generation calls, semantic re-encodings, model downloads or new unknown outcomes. The 109 existing real MPNet CPU FP32 comparisons were copied byte-for-byte, not rerun.

The remaining unknown is attempt 210, Qwen, AUTHORED_V1_F19_B, variant CV_23f51cf7713ab800, intended correct_verbose. No response/status/usage is available. It remains reserved and cannot be called a confirmed success, failure or unsent request. TASK12 stays frozen at 205; recovery is the separate read-only `task13` snapshot with GPT-OSS 109 and Qwen 108 judgments, 109 imported draft identities, 109 real semantic values and 217 strict merged records. Only the original source ledger is historical authority for its 210 attempts; do not add copied ledgers as independent requests. New ledger history is a lineage, not a second batch of 210 dispatches.

## Cohorts, distributions and agreement

Use canonical TASK05 only for the original cohort: 200 evaluations / 100 generated response identities / 50 cases / 25 narrative families. Do not add overlapping TASK04A/TASK04B snapshots. The controlled cohort has 217 evaluations / 109 draft identities / 12 cases / 12 families and 108 unique case/text pairs. The two cohorts share some narrative families and were not randomized independent treatment groups. They remain separate in analysis. All references, intended categories and difficulty proposals are unreviewed; no genuine H exists.

| Cohort / judge | n | Mean J | Perfect J=1 | Mean D | Mean d |
|---|---:|---:|---:|---:|---:|
| original / openai/gpt-oss-120b | 100 | 0.9851 | 73/100 | 0.1967 | 0.1852 |
| original / qwen/qwen3.8-27b | 100 | 0.9745 | 87/100 | 0.1832 | 0.1746 |
| controlled_recovery / openai/gpt-oss-120b | 109 | 0.5790 | 23/109 | 0.3486 | -0.2599 |
| controlled_recovery / qwen/qwen3.8-27b | 108 | 0.4926 | 32/108 | 0.4051 | -0.3455 |

original: 100 identical matched responses; Pearson 0.7378, Spearman 0.3770, mean absolute score difference 0.0237. Family-cluster intervals for paired differences are in SCIENTIFIC_FINDINGS.json.

controlled_recovery: 108 identical matched responses; Pearson 0.9242, Spearman 0.9132, mean absolute score difference 0.1106. Family-cluster intervals for paired differences are in SCIENTIFIC_FINDINGS.json.

Original answers show strong score saturation. Controlled drafts broaden the score range; their higher cross-judge correlation does not establish higher accuracy. Ties/range restriction and different answer mixtures affect correlation. Unmatched observations are not used to infer causal model effects.

## Controlled categories and matched contrasts

| Intended category | n GPT-OSS / Qwen | Mean J GPT-OSS / Qwen |
|---|---:|---:|
| reference_equivalent | 12 / 12 | 0.9950 / 1.0000 |
| correct_paraphrase | 12 / 12 | 0.9696 / 0.9042 |
| correct_concise | 12 / 12 | 0.9375 / 0.8208 |
| correct_verbose | 12 / 11 | 0.9929 / 1.0000 |
| partially_correct | 12 / 12 | 0.3350 / 0.3458 |
| relevant_incomplete | 12 / 12 | 0.0354 / 0.0292 |
| contradictory | 12 / 12 | 0.1000 / 0.0000 |
| unsupported_addition | 12 / 12 | 0.6950 / 0.3333 |
| plausible_incorrect_reasoning | 12 / 12 | 0.1158 / 0.0000 |
| appropriate_uncertainty | 1 / 1 | 1.0000 / 1.0000 |

openai/gpt-oss-120b: high J >= .95 among intended degraded drafts 0/60; low J <= .50 among intended acceptable drafts 0/49. Matched verbose-minus-concise J difference +0.0554 across 12 cases, family CI [0.02375000000000002, 0.11250000000000002].

qwen/qwen3.8-27b: high J >= .95 among intended degraded drafts 0/60; low J <= .50 among intended acceptable drafts 1/48. Matched verbose-minus-concise J difference +0.1864 across 11 cases, family CI [0.09090909090909093, 0.3181818181818182].

Both judges completed all 60 intended degraded drafts. The single missing Qwen judgment is an intended verbose acceptable draft, so acceptable denominators differ (49 versus 48). These are intended-label discrimination measures, not false-positive/false-negative rates. Matched penalties compare each variant to its same-case reference-equivalent draft; complete per-category paired values and sample sizes are preserved in SCIENTIFIC_FINDINGS.json. The concise/verbose pairs can differ in content/completeness, so the observed difference is not a randomized causal verbosity effect.

Family-cluster percentile intervals resample entire narrative families, preserving repeated variants. Primary means/rates are row-weighted; cluster dependence is retained. The 12-family sample is purposive and small. Zero-event bootstrap [0,0] intervals are degenerate and do not establish zero underlying risk. A separately labeled family-any-event exact-binomial sensitivity interval under independent exchangeable-family sampling has upper bound approximately .265 for zero observed event families out of 12; it is a different estimand and not a population accuracy guarantee. Duplicate-text sensitivity keeps 107 unique matched case/text pairs: controlled Pearson .9234, Spearman .9121, MAE .1116, close to the 108-identity matched result. All 109 identities remain in the main analysis; the repeated reference/uncertainty text does not become independent evidence.

## Semantic-proxy investigation

Eight selected examples retain full narrative, question, draft reference, answer, judge rationale, five rubric scores, C/S/J/D/d and provenance in SEMANTIC_PROXY_EXAMPLES.json and SEMANTIC_PROXY_CASEBOOK.md. The selection is descriptive, not prevalence estimation.

- Intended concise answer: raw C=.2633, S=.6316, J=.75. Semantic resemblance may understate an adequate concise response; alternatively the answer may omit necessary content. No correctness conclusion is made.
- A generated high-J/low-S example has J=1 and S=.6338. This supports investigating paraphrase sensitivity of the proxy; judge generosity or draft-reference defects remain alternatives until human review.
- Intended contradiction: C=.7984, S=.8992, J=0. High embedding similarity can coexist with opposite meaning. The provisional category and low judge score are not independent proof of correctness of either assessment.
- Unsupported addition: C=.8944, S=.9472, J=0 in the selected example. The proxy may reward retained reference wording while missing an unsupported claim. A mistaken judge or reference remains possible; see the actual rationale and narrative.
- Incomplete draft: C=.6373, S=.8187, J=.10, suggesting content overlap need not imply adequate completeness.
- Verbosity examples preserve a same-case concise comparator and both measured values. They can indicate proxy length sensitivity or judge completeness sensitivity, with content confounding explicitly retained.
- Appropriate uncertainty has J=S=1 in one draft whose text duplicates another controlled identity. It provides no general uncertainty-calibration claim.

Potential semantic-proxy limitations concern embedding sensitivity to negation, omissions, retained wording and concise paraphrase. Potential judge limitations concern unsupported credit, missed valid alternatives, excessive harshness or rubric inconsistency. Neither class is confirmed without independent narrative/reference/answer validation. High D alone cannot distinguish them. Original d is generally positive, while degraded controlled drafts often have negative d; larger D in the controlled cohort does not establish worse judging.

## Disagreement sensitivity and breakpoint eligibility

D=|J-S|, d=J-S, C raw cosine and S=(C+1)/2 are unchanged. Strict D > delta is used over .05/.10/.15/.20/.25/.30/.40/.50/.60/.75, with family intervals, per-judge denominators and descriptive nominal domain/reasoning/proposed-difficulty groups. Delta=.20 and alpha=.30 remain exploratory defaults. At .20, original high-gap rates are .48/.41 and controlled rates .5872/.5833 (GPT-OSS/Qwen). At .30 they are .08/.04 versus .4679/.5556. These are sensitivity calculations, not a breakpoint in validated difficulty. Nominal categories are never sorted into difficulty levels; existing AI-proposed difficulty is explicitly unvalidated.

Decision: NOT_ESTABLISHED / INSUFFICIENT_VALIDATED_LABELS / NO_ELIGIBLE_ORDERED_VARIABLE. E=|J-H| remains unavailable. BREAKPOINT_PROTOCOL.md predeclares a defensible future H definition, genuine blinded review/adjudication, reference/version binding, independent family support, a validated ordered variable, candidate error/rate thresholds, boundary-sensitive uncertainty, prospective precision planning, sensitivity and independent confirmation. No exact breakpoint, accuracy or confirmed false-positive claim is invented.

## Independent review handover

The reviewers folder contains two independent printable HTML/machine-readable JSONL worksheets and an adjudication worksheet for 133 blinded items: all 109 controlled identities plus a separately keyed purposive sample of 24 original generated answers from the same 12 cases. All score, confidence, identity, timestamp, reference-validation and evidence fields are blank. Genuine annotation count: **zero**.

Send only docs/task13/human_review/reviewers to the two independent people. Keep coordinator_only/BLINDING_KEY.jsonl, this report, score-bearing casebooks and experiment outputs away from them until independent submissions are frozen. The key preserves exact identity/evidence hashes and separately marks original versus constructed sources. Instructions cover narrative-first reference assessment, correctness/completeness/relevance/grounding, confidence, real timestamps/identities, disagreements, third-person adjudication, missing labels, reference correction and inter-reviewer agreement. H is adjudicated overall answer quality compatible with the judge's overall rubric, not a fabricated average or an LLM label. Schema validity or agreement alone is not proof of validity.

## Application and verification

Separate read-only snapshots remain TASK05=200, TASK12=205, TASK13=217. The small scientific-status panel distinguishes observed disagreement, unreviewed controlled discrimination, potential proxy limitations, unavailable independent judge error and NOT_ESTABLISHED breakpoint. Existing design and LIVE-disabled default are preserved.

Actual installed Chrome headless verification used an isolated profile, no fullscreen or physical keyboard and only localhost data. All 19 browser/HTTP checks passed; three actual screenshots retain overview, scientific status and response detail. Charts, provenance/category warnings, actual response/rubric data, saved metrics, exact snapshot counts and research downloads worked. Zero console errors/page exceptions, hosted test completions or campus calls. Seven PNG/SVG pairs were inspected: six new research/eligibility pairs and one byte-for-byte reused TASK12 semantic pair. Other valid TASK12 figures remain available for the preserved 205 snapshot.

One complete backend suite ran: 450 passed / one existing CUDA skip / one failed old fixed-count assertion. The backup test assumed three metric rows; registering the two new read-only snapshots correctly increases the catalog to five. Its existing case was retained and changed to assert one-row deletion relative to the actual starting count, preserving backup/restore/rebuild checks. All 29 focused database/TASK13 cases then passed, including that exact case. Thus all 451 distinct non-skipped cases passed across the full and corrected targeted evidence; all 446 prior case IDs remain. The full suite was not repeated. Earlier focused controlled/recovery tests: 22 passed. Frontend: all 15 tests, typecheck and production build passed; only the existing large-bundle warning remains. Raw XML evidence preserves the initial failure rather than hiding it.

## Archive correction and reproducibility

Independent inspection reproduced the TASK12 discrepancy: submitted ZIP 29,833,116 bytes / 2261 members / SHA-256 3e590d3def799f941343fa2a3b0a238493fb3285ff0fc1f4f1383dc300336d47, while its receipt described an earlier 2259-member archive. Two checksum sidecars had been inserted inside the ZIP; their addition changed the outer hash. No actor attribution is inferred. All originally indexed scientific files still matched their hashes. The submitted bytes were retained privately. Correcting the completion heading and removing stale embedded self-receipts changed documentation/metadata only: 1253 scientific dataset/result members were verified byte-identical.

Corrected TASK12 ZIP: 29,832,560 bytes / 2259 members / SHA-256 49a167a47772e95063b72c40c29f8f993861a250ceccd0389b056eeeb214f996. Its external receipt, required files, member hashes, CRC and credential exclusion now correspond to exactly that file. Do not insert checksum sidecars into either final ZIP: doing so changes its published size/member count/hash. Archive self-hashes remain external; internal REVIEW_CONTENTS indexes only member hashes.

Reproduce analysis with `python -m Scripts.task13_research` from the project environment; it reads actual frozen outputs and never dispatches hosted inference or embeddings. Inspect the exact recovery allowlist with `python -m Scripts.recover_controlled`. The executed command was `python -m Scripts.recover_controlled --execute --account .local-tmp/task12/account.json`; private account evidence is excluded from archives, and stale/changed evidence must not be fabricated. Successful recovery jobs are durably cached; do not delete their checkpoint/results or retry the original unknown request. Browser verification command: `node Scripts/verify_task13_browser.mjs` against an isolated LIVE-disabled server on 127.0.0.1:8015. Requirements/environments and pinned weights were reused without installation or download.

Remaining blockers: genuine independent reviewer/adjudicator evidence, validated reference and ordered challenge labels, sufficient independent family support, and provider reconciliation of the single unknown Qwen outcome. DAU campus access is still required for actual Sheshnag authentication/execution. No VPN bypass, campus call, hardware/scalability benchmark, large-scale inference or TASK14 occurred.
