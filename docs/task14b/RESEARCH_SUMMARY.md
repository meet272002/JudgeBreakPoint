# JudgeBreakPoint research summary - exploratory evidence draft

1 December 2026. Local research-documentation preparation only; not a submitted paper or a scientifically validated correctness study.

## Research question and methods

The project examines disagreement between a rubric-based language-model judge and semantic similarity on fictional authored narrative questions. Keep the original definitions: C is raw paired MPNet cosine, S=(C+1)/2, J is the original judge overall score, D=|J-S| and d=J-S. Similarity is a descriptive comparator, not a correctness label. H requires independent human correctness review; E=|J-H| is unavailable while H is missing.

The frozen source has 50 AI-assisted fictional narrative drafts with unreviewed reference answers, purposive family/category construction and proposed difficulty labels. The controlled source contains 109 variant identities over 12 narratives, but only 108 unique case/answer inputs and answer texts. Variant aliases and operational records must not inflate independent scientific sample size. No new narratives, candidate answers, judge scores, human labels or semantic values were generated in TASK14B.

Candidate generation excludes reference answers. Judge messages include the narrative, question, reference and actual candidate answer. Original prompts and strict rubric are retained; malformed, truncated, duplicate, unexpected and missing outputs remain rejected. Semantics use the pinned local `sentence-transformers/all-mpnet-base-v2` revision `e8c3b32edf5434bc2275fc9bab85f82640a19130` and original normalization. Controlled draft answers are imported authored inputs, not candidate-generation completions.

## Evidence cohorts and overlap

| Snapshot/study | Retained evaluation records | Interpretation |
| --- | ---: | --- |
| Groq task05 | 200 | Original study: 50 cases, 100 generated answers |
| Groq task12 | 205 | Historical partial snapshot overlapping task13 |
| Groq task13 | 217 | Recovery snapshot: 109 draft identities, two judge profiles, one unresolved outcome |
| Sheshnag minimal | 1 | Subset of the Sheshnag final smoke |
| Sheshnag final smoke | 3 | Three actual candidate answers and strict judge results with three local comparisons |
| TASK12B Stage A | 0 actual | Owner-approved 15-case/30-completion plan; institutional execution gate unresolved |

Do not sum the 205 and 217 snapshots, or the one-case and three-case Sheshnag snapshots. Groq and Sheshnag differ in model/runtime/provenance and stay separate. The original and controlled studies have partly overlapping narrative families; evaluation-record counts are not independent narrative sample counts. All prior one-unknown-Qwen reservations remain protected and are not automatically retried.

## Actual Sheshnag observations

The successful model was `llama3-2-3b-q4km`, served as `llama3-2-3b` by llama.cpp; the same model acted as candidate and judge. Catalogue provenance is unverified. Six unique successful completions produced three candidate answers, three strict-schema judgments, three semantic comparisons and three merged records. The minimal case was reused in expansion; it was not regenerated or counted twice. Five remote batches contained seven logical submitted requests, including one terminal Gemma model-load failure. Successful provider usage was 2551 prompt plus 701 completion tokens (3252 total); failed-request usage was not reported.

All three judge J scores equal 1.0 (100% upper-bound saturation). Raw cosine spans 0.4325-0.4978; normalized S spans 0.7162-0.7489; d and D span 0.2511-0.2838. These are descriptive n=3 observations, not proof of a judge error, calibrated accuracy, correctness or a breakpoint. The same-model design provides no independent cross-judge comparison.

Provider-reported historical successful-workflow timestamps span 398 server-clock seconds, including process/operator gaps: approximately 0.0151 successful completions/s and 8.17 reported tokens/s. These are historical smoke measurements, not TASK12B performance, steady-state capacity or a prediction of a 50000-completion run. Historical full local wall-clock, retrieval, merge and registration timing are unavailable. See [actual measurements](../task12b/BASELINE_PERFORMANCE.json) and [original values](../task10bb/LIVE_SMOKE.json).

## Current Stage A decision

The exact owner-approved manifest is `bc47b921607c6d0b8787365df513381441a47842b1d819acf50b45e3ab8deaed`: 15 new cases, 15 candidate generations, 15 judge calls, 15 local comparisons/merged records, at most 90 upstream attempts and 344208 estimated tokens, no application retries and no financial charges. Owner approval is separate from institutional entitlement. Authenticated catalogue and fresh public capacity confirm access/availability; reviewed published DAU workflow documentation does not establish this resource allowance or reveal active worker batch caps. No explicit smaller per-student quantitative grant was found. The plan remains prepared but institutionally blocked; no new Stage A inference or local encoding occurred. See [current gate](../task12b/STAGE_A_EXECUTION_GATE.json).

## Scientific limitations and next research work

References, proposed answer categories, domain/reasoning labels and challenge ordering are unreviewed. Independent human H labels remain zero; 133 blinded review items are unchanged and blank. Provide only the existing blinded reviewer materials to independent reviewers, never the coordinator key or model/semantic/category scores. Genuine independent intake/adjudication and reference correction must precede eligible H/E and breakpoint claims; no labels or approvals have been fabricated.

For a future authorized study, predeclare cohort/version, primary outcomes, matched cross-judge design, family-aware uncertainty and valid challenge ordering. Treat repeated identical inputs as repeated measurements for stability/service behavior, not new cases or independent correctness evidence. Do not pool prior explored cases into an untouched holdout. Stage B or larger inference, a distinct-model compatibility probe, new dataset construction, external publication and reviewer outreach are not authorized by this local preparation.

## Suggested research-document structure

1. Motivation and operational definitions, distinguishing semantic agreement from correctness.
2. Dataset/provenance and family construction; separate original and controlled designs.
3. Original judge schema and semantic methods, immutable identities and recovery accounting.
4. Separate actual Groq and Sheshnag results, overlap lineage and measured versus unavailable timing.
5. Saturation/disagreement sensitivity and examples, without validated correctness claims.
6. Threats to validity: missing human review/order, same-model judging, unverified model/reference provenance, purposive sampling, repeated/overlapping evidence and uncertain provider outcomes.
7. Preregistered future validation and institutionally permitted scaling, explicitly marked future work.

Retain existing TASK13 figures and results for detailed Groq analyses instead of recomputing completed work. [Evidence index](EVIDENCE_MATRIX.json) identifies authoritative files. This document supplies a reproducible research narrative; it is not a new scientific result or publication approval.
