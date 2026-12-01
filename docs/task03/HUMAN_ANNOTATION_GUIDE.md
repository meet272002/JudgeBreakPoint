# Human annotation workflow

Actual reviews: 0. No project member is represented as having reviewed anything. Synthetic reviewer names and records exist only inside automated tests; they cannot validate a real dataset. The pre-QA synthetic CSV is intentionally blank and has no reference hash, so it is not an importable completed review.

For a four-person team, assign two independent reviewers (A/B), a third adjudicator (C), and a curator (D) who manages versions, access and audit. Rotate roles across batches, keep each pair blind to the other's labels and model scores, and avoid judging one's own generated reference. Distinct IDs are machine-checkable; independence and identity authenticity require team supervision, not just a string.

1. Once acquisition/governance and local privacy screening permit, curate 30–50 eligible development cases (default review overlay target 40). No real batch exists now. A synthetic 100-row control has only 22 development cases and is not a substitute for a real batch.
2. Generate QA only in a separately authorized future run, or supply local approved QA. No live completions are authorized in TASK03. Freeze the exact narrative-question-reference artifact using freeze_benchmark.py. Freeze again under a new version if any narrative/question/reference changes; never transfer stale reviews.
3. Export blank templates via review_dataset.py export. CSV and JSONL carry IDs, case/context/reference/manifest hashes, reviewer/time, suitability, privacy status, domain, primary/secondary reasoning, difficulty, evidence sufficiency, grounding, rationale, uncertainty notes, approval and rubric versions. Private text is viewed in the access-controlled local case file, never embedded in shared templates.
4. Independently inspect privacy and coherence; mark external-knowledge needs and missing facts. For each question, assess relevance, answerability, supporting evidence, unsupported answer claims, uncertainty handling, and fit to reasoning/difficulty labels. Cite the supporting narrative spans and necessary inference steps in rationale. Privacy/evidence/grounding/approval must all pass before reconciliation can approve a case. Record unresolved cases as NEEDS_REVIEW/REJECTED/INSUFFICIENT instead of inventing labels.
5. Validate schema, then compute raw agreement and categorical Cohen kappa for primary reasoning, quadratic weighted kappa for 1–5 difficulty. Exactly two reviewer IDs and matching manifest/case/context/reference pairs are required; unmatched reviews and disagreements are counted. Fewer than two paired cases yields undefined kappa. Constant matching labels have expected disagreement zero: kappa is null, not perfect reliability.
6. Preserve both original reviews. Consensus requires at least two distinct IDs. Conflicting label/status fields require a third independent adjudicator with rationale and exact artifact bindings. apply writes a new case snapshot with evidence receipt, provenance and reviewed fields; synthetic test receipts keep labels_validated=false. A fourth curator checks audit completeness.

```powershell
.venv/Scripts/python.exe Scripts/freeze_benchmark.py --input PRIVATE_QA.jsonl --output-dir PRIVATE_FROZEN_VERSION
.venv/Scripts/python.exe Scripts/review_dataset.py export --cases PRIVATE_FROZEN_VERSION/cases.jsonl --manifest PRIVATE_FROZEN_VERSION/dataset_manifest.json --output PRIVATE_REVIEW_A.csv
.venv/Scripts/python.exe Scripts/review_dataset.py validate --reviews PRIVATE_COMPLETED.csv --output PRIVATE_SCHEMA_RESULT.json
.venv/Scripts/python.exe Scripts/review_dataset.py agreement --reviews PRIVATE_TWO_REVIEWERS.csv --output PRIVATE_AGREEMENT.json
.venv/Scripts/python.exe Scripts/review_dataset.py apply --cases PRIVATE_FROZEN_VERSION/cases.jsonl --manifest PRIVATE_FROZEN_VERSION/dataset_manifest.json --reviews PRIVATE_TWO_REVIEWERS.csv --adjudications PRIVATE_DECISIONS.csv --output PRIVATE_REVIEWED_CASES.jsonl
```

Omit --adjudications when there are no conflicts. Completed CSVs must merge the independently completed rows; one row per reviewer/case/context. JSONL accepts the same typed schema. Blank templates intentionally fail completed-review validation. Outputs must be new paths. Never put private reviews in Git or the review ZIP. A review receipt demonstrates recorded human decisions, not independent verification that the named person actually performed the work.
