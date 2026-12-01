# Human review status

**BLOCKED: actual human reviews 0; accepted smoke cases 0; independently reviewed candidate answers 0.** The owner explicitly stated that genuine independent reviews are not available. No identities, timestamps, decisions or H values were manufactured. A/B/C are suggested roles, not assignments.

Open these exact files:

* B:/MLSE/JudgeBreakPoint/docs/task04a/review_package/FIVE_CASE_REVIEW.md
* B:/MLSE/JudgeBreakPoint/docs/task04a/review_package/REVIEW_INSTRUCTIONS.md
* B:/MLSE/JudgeBreakPoint/docs/task04a/review_package/reviewer_A.csv
* B:/MLSE/JudgeBreakPoint/docs/task04a/review_package/reviewer_B.csv
* B:/MLSE/JudgeBreakPoint/docs/task04a/review_package/adjudication.csv
* B:/MLSE/JudgeBreakPoint/docs/task04a/review_package/reference_quality_checklist.csv
* B:/MLSE/JudgeBreakPoint/docs/task04a/review_package/difficulty_reasoning_checklist.csv

The case document shows the complete narrative, question, proposed reference, supporting evidence, proposed labels, necessary steps and review questions for all five cases. A/B must independently answer the questions and complete the machine-readable fields and YES/NO/UNCERTAIN/ACCEPT/REVISE/REJECT fields. Corrections and rationale have explicit columns. Checklists are supporting aids, not automatic approvals; each reviewer should use a separate copy. Save completed private records under .local-tmp/task04a-reviews/ and send their local paths. Preserve the blank originals and each completed original.

On receipt, validate IDs, nonfuture timezone timestamps, independent reviewer IDs, manifest membership, context and reference hashes. Calculate raw agreement and eligible Cohen/weighted kappa; with five cases, constant/insufficient labels may make kappa undefined. A third actual person adjudicates differing labels/statuses and cannot be one of the original reviewers. ACCEPT with a pending question/reference correction is rejected. REVISE/REJECT cannot become APPROVED, and unknown difficulty can remain unscored on a nonapproved record. All five must be genuinely accepted before the configured matrix can proceed.

Do not change the existing fifty-case drafts. If revised content is needed, preserve the original, create a new five-case draft review version and obtain reviews bound to the new hashes. Once accepted, import onto this exact five-case input snapshot; retain actual source review records privately and publish the dedicated accepted manifest with review-evidence references and usage status. The draft content-manifest identity may remain the content identity when annotations are a separate overlay; it does not by itself establish acceptance.

Future import command after actual completed A/B records are supplied (not run):

```powershell
.venv/Scripts/python.exe Scripts/review_dataset.py validate --reviews .local-tmp/task04a-reviews/cases_AB.csv --output .local-tmp/task04a-reviews/schema.json
.venv/Scripts/python.exe Scripts/review_dataset.py agreement --reviews .local-tmp/task04a-reviews/cases_AB.csv --output .local-tmp/task04a-reviews/agreement.json
.venv/Scripts/python.exe Scripts/review_dataset.py apply --cases docs/task04a/review_package/selected_drafts.jsonl --manifest docs/task04a/review_package/review_content_manifest.json --reviews .local-tmp/task04a-reviews/cases_AB.csv --adjudications .local-tmp/task04a-reviews/decisions_C.csv --output .local-tmp/task04a-reviewed/accepted_cases.jsonl
```

Omit --adjudications only if no adjudication was needed. Do not treat this command alone as acceptance: check all five imported receipts, rejected/revised/unknown cases, then publish the accepted manifest. No such accepted file exists now.

After actual candidate inference, prepare a different blinded answer-review package containing only narrative/question/response/correctness rubric and opaque answer IDs. Hide model identity, references used as automatic truth, judge/cosine/disagreement scores and other reviewer decisions. No actual responses exist, so no answer-review rows or H metrics have been fabricated.
