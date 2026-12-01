# Data and schema audit

Audit: 2026-11-28T10:54:39.970474+05:30 (Asia/Calcutta). Baseline: `main` at `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`.

TASK01 only. Source and research artifacts preserved. No API calls, dataset downloads, model downloads, dependency installs, Git history changes, or TASK02 implementation. All invented control inputs live in `docs/task01/synthetic_fixtures/`; they are not research results.


## Artifact availability and inferred contracts

No data or Data directory and no baseline JSONL/CSV/parquet artifacts were found. All contracts below are inferred from producers/consumers, not observed real records. Required field/type constraints are not uniformly enforced by the code. Field type observations are NOT VERIFIED — INPUT MISSING.

| Expected artifact | Contract inferred from source | Availability |
| --- | --- | --- |
| data/raw/reddit_raw.jsonl | Raw dataset: schema determined by upstream dataset; source consumes title/body/subreddit | BLOCKED — NOT VERIFIED — INPUT MISSING |
| data/processed/reddit_title_body_processed.jsonl | source,title,body,subreddit,text:string; title_length,body_length:int | BLOCKED — NOT VERIFIED — INPUT MISSING |
| data/cases/reddit_cases.jsonl | case_id,source,subreddit,domain,narrative,question,reference_answer,reasoning_type:string; difficulty:int | BLOCKED — NOT VERIFIED — INPUT MISSING |
| data/cases/reddit_cases_qa.jsonl | Case fields plus reference_type,reference_model,reference_prompt_version:string; human_verified:bool; optional qa_generation_error:string | BLOCKED — NOT VERIFIED — INPUT MISSING |
| data/results/model_outputs.jsonl | case_id,candidate_model,model_response:string on success; status success/failed; error/latency nullable; alias,prompt_version,temperature,max_completion_tokens,attempt,timestamp_utc | BLOCKED — NOT VERIFIED — INPUT MISSING |
| data/results/judge_outputs.jsonl | case/model/text-hash identity; judge_model,prompt version; five scores:number [0,1]; verdict,reason; conflict and same-model booleans; latency/status/error/provenance | BLOCKED — NOT VERIFIED — INPUT MISSING |
| data/results/similarity_scores.jsonl | case/model/text-hash identity; embedding_model; cosine_similarity:number [-1,1]; approximate time; provenance/status/error | BLOCKED — NOT VERIFIED — INPUT MISSING |
| data/results/merged_results.jsonl | Joined identity/model/provenance/rubric fields; judge_score,raw_cosine_similarity,normalized_similarity,absolute_disagreement,signed_disagreement:number; direction/time/status | BLOCKED — NOT VERIFIED — INPUT MISSING |

For **each of the eight missing artifacts**, total, valid, invalid, empty-line, unique-ID and duplicate counts are unknown, not zero. Missing-field counts, status counts, per-model counts, observed types, numeric range violations, provenance completeness and hash consistency are all NOT VERIFIED — INPUT MISSING. PROJECT_STATUS.json represents these as null, never as fabricated successful validation. Synthetic fixture records are excluded from artifact availability and research counts.

## Cross-stage reconciliation

| Relationship | Intended identity/coverage | Result |
| --- | --- | --- |
| Raw → processed | title/body cleaning, URL stripping; length filtering; lowercased title/body dedup | BLOCKED: both inputs missing; originals/source IDs not preserved in processed output |
| Processed → cases | One case per input JSON line; sequential reddit_00001 etc. | BLOCKED: missing; IDs depend on order and filtering |
| Cases → Q&A | case_id and retained case fields; one generated/preserved Q&A per valid row | BLOCKED: missing; malformed lines can disappear; limited output replacement confirmed offline |
| Q&A → candidates | By case_id; two configured models per valid case by default | BLOCKED: missing; retry failure rows mean total rows may exceed unique requested pairs |
| Candidates → judge | Successful candidates + case_id lookup; stripped candidate/reference SHA-256 | BLOCKED: missing; duplicate case_id last-wins; narrative/question identity absent |
| Candidates → similarity | Successful candidates + reference by case_id; stripped-text hashes | BLOCKED: missing; duplicate references last-wins; batch may contain duplicate keys before completed set update |
| Judge + similarity → merged | case_id,candidate_model,candidate_response_sha256,reference_answer_sha256 | BLOCKED with real artifacts; synthetic valid match/formulas and changed hash exclusion tested |

Merge cannot be executed against existing research artifacts because none are present. Even after inputs are supplied, it is not yet safe to assume unambiguous merging: duplicates, multiple evaluator versions, malformed record shapes, null identity components, nonfinite/clipped scores, unmatched records and hash provenance must be checked first. Hashes are compared as strings, not recomputed against retained original answer texts in merge; answer text itself is absent from judge/similarity outputs. Match success alone cannot establish original response integrity.

## Producer/consumer caveats

- JSON objects are assumed; arrays/scalars can raise AttributeError. Python json.loads accepts nonstandard NaN/Infinity by default. There is no versioned schema.
- Preprocessing catches JSON syntax errors silently; case generation aborts on them. QA records generation errors but drops malformed lines; candidate/judge/similarity print many invalid or missing-input skips without a complete reject ledger. Cache readers silently skip malformed JSON.
- IDs and text often use str(value): null becomes None text and passes empty-string checks. Duplicate cases/references overwrite prior dictionary entries. Candidate resume uses case_id/model only; judge/similarity improve text identity but omit full case/prompt/config revisions.
- Judge/similarity success rows include text hashes and configured models; candidate rows do not persist narrative/question or input hashes. Source raw provenance (stable post identifier, upstream revision, acquisition time/license/sampling seed) is not established. Timestamps and prompt version labels are partial provenance.
- Finite judge range checking exists, but NaN and booleans are accepted. Similarity has no finite/range guard. Merge converts floats and clips; original out-of-range J/C are not retained. The names raw_cosine_similarity and judge_score therefore do not always preserve source values.
- Merge rejects syntactically invalid JSON via ValueError but filters failed records and empty identity matches; counts unmatched judges, not unused similarities. Duplicate similarity count is printed but latest wins; duplicate judges remain duplicated. No complete union/reconciliation ledger is produced.

## Isolated evidence

Fixtures use SYNTHETIC case/model/text identifiers; scores such as J=.8 and C=.2 are manually specified control inputs. No model generated them. `audit_evidence.json` records checks; synthetic_fixtures/ retains inputs and output evidence. No synthetic output is a benchmark result or an estimate of judge accuracy.
