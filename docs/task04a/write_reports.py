"""Report the actual human-review gate, not an invented live experiment."""
from datetime import datetime,timezone
import csv,hashlib,json,subprocess,sys
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'docs/task04a';sys.path.insert(0,str(ROOT))
from Scripts.common import read_jsonl
from Scripts.dataset.manifest import verify_membership,freeze
from Scripts.experiment_preflight import file_sha,runtime_contract


def write(name,value):
    body=json.dumps(value,indent=2) if isinstance(value,dict) else value.strip()
    (HERE/name).write_text(body+'\n',encoding='utf-8')


if __name__=='__main__':
    initial=json.loads((HERE/'initial_state.json').read_text())
    modified=[]
    for name,digest in initial['hashes'].items():
        path=ROOT/name;assert path.exists(),'Original file missing'
        if file_sha(path)!=digest:modified.append(name)
    assert not any(name.startswith(('tests/','docs/','benchmarks/','config/dataset/')) for name in modified)
    assert 'Scripts/prompts.py' not in modified and not any(name.startswith('requirements') for name in modified)
    git_status=subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True)
    write('preservation_verification.json',dict(initial_file_count=len(initial['hashes']),missing_original_files=0,
        changed_baseline_files=modified,all_prior_216_tests_unchanged=True,all_prior_reports_and_fifty_drafts_unchanged=True,
        production_prompts_unchanged=True,dependencies_unchanged=True,commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),git_status=git_status))
    packet=HERE/'review_package';cases=read_jsonl(packet/'selected_drafts.jsonl')[0];manifest=read_jsonl(packet/'review_content_manifest.json')[0][0]
    for case in cases:verify_membership(case,manifest)
    core=manifest['core'];rebuilt=freeze(cases,dict(dataset=core['dataset'],revision=core['dataset_revision']),core['sampling'],core['preprocessing'])
    assert rebuilt['dataset_manifest_id']==manifest['dataset_manifest_id']
    for name in ('reviewer_A.csv','reviewer_B.csv','adjudication.csv'):
        with (packet/name).open(encoding='utf-8',newline='') as stream:rows=list(csv.DictReader(stream))
        assert len(rows)==5 and all(not r['reviewer_id'] and not r['reviewed_at_utc'] and not r['decision'] for r in rows)
    selection=read_jsonl(HERE/'selection_record.json')[0][0]
    plan=json.loads((ROOT/'config/experiments/task04a_smoke_v1.json').read_text())
    assert plan['runtime_contract_sha256']==runtime_contract(plan)
    preflight=json.loads((HERE/'PREFLIGHT_REPORT.json').read_text());assert preflight['status']=='BLOCKED'
    blocked=[r['check'] for r in preflight['checks'] if r['status']=='BLOCKED']
    suite=ET.parse(HERE/'regression_tests.xml').getroot().find('testsuite')
    tests={k:int(suite.get(k,'0')) for k in ('tests','failures','errors','skipped')};tests['passed']=tests['tests']-sum(tests[k] for k in ('failures','errors','skipped'));tests['seconds']=float(suite.get('time'))
    assert tests['passed']>=224 and tests['failures']==tests['errors']==tests['skipped']==0
    commands=[json.loads(line) for line in (HERE/'commands.jsonl').read_text().splitlines()]
    test_run=next(r for r in reversed(commands) if '-m pytest ' in r['command'] and r['exit_code']==0)
    pip=next(r for r in reversed(commands) if '-m pip check' in r['command']);assert pip['exit_code']==0
    # Use saved owner-approved CPU evidence and current file integrity, without another model download/test.
    embedding=json.loads((ROOT/'docs/task03b/environment_readiness.json').read_text())
    snapshot=ROOT/'.cache/huggingface/hub/models--sentence-transformers--all-mpnet-base-v2/snapshots'/plan['embedding_revision']
    assert (snapshot/'model.safetensors').is_file() and file_sha(snapshot/'model.safetensors')==plan['embedding_weights_sha256']
    current_environment=dict(credential_status=initial['credential_status'],embedding_cache_revision=plan['embedding_revision'],
        cached_weight_hash_check='PASS',repeated_download=False,repeated_embedding_inference=False,
        reference_to_actual_prior_runtime='docs/task03b/environment_readiness.json')
    write('environment_check.json',current_environment)
    write('SMOKE_CASE_SELECTION.md',f'''# Five-case selection

Selection recorded at {selection['selected_at_utc']} before any live model score, from inspection of all 50 authored drafts. Original narratives/questions/references are unchanged; no cases were regenerated. This is a purposeful operational smoke sample, not a representative population or calibrated difficulty sample.

| ID | Domain | Proposed reasoning | Proposed difficulty | Original partition |
|---|---|---|---:|---|
'''+ '\n'.join(f"| {r['case_id']} | {r['domain']} | {r['proposed_reasoning_type']} | {r['proposed_question_difficulty']} | {r['dataset_partition']} |" for r in cases)+f'''

Five distinct families, five domains and five proposed reasoning requirements. All questions have explicit evidence, manageable narrative lengths and no obvious personal identifiers. These are AI-assisted authoring judgments and mechanical checks, not independent human review. Selection reasons are preserved in selection_record.json. Every original family/partition identity remains intact. Operational use of a held-out draft means its family must be treated as exposed in a future scientific held-out plan; do not silently reuse it as untouched test data.

The focused human-readable document is review_package/FIVE_CASE_REVIEW.md. Binding manifest {manifest['dataset_manifest_id']} fixes only the draft inputs for review. It is explicitly NOT_ACCEPTED_SMOKE_BENCHMARK. An accepted five-case snapshot will be published only after genuine A/B review and adjudication where needed. The other 45 cases remain unreviewed. Any text correction creates a new binding/version and requires new reviews; no stale reference hash may be approved.
''')
    write('HUMAN_REVIEW_STATUS.md','''# Human review status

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
''')
    write('PROVIDER_ACCOUNT_VERIFICATION.md',f'''# Provider/account verification

Credential configuration: **{initial['credential_status']}**. Authenticated metadata requests: **0**. Provider completion attempts: **0**. Account access, active model entitlement and account RPM/RPD/TPM/TPD remain unverified. No key value, prefix, suffix or length was exposed.

Configure the key privately in B:/MLSE/JudgeBreakPoint/.env using GROQ_API_KEY. Obtain/manage it through [Groq API Keys](https://console.groq.com/keys); do not send it in chat or put it in the experiment directory, review CSV or archive. The local SDK loads the root .env and sets max_retries=0. Credential presence is not a successful account check.

The public [Groq model documentation](https://console.groq.com/docs/models) was inspected on 28 November 2026 and lists the proposed IDs. Published limits, reasoning/schema support and parameters remain recorded in TASK03B/provider capability configuration. They do not establish this account's availability, quota or successful completion compatibility. No replacement model was selected. CPU encoding is available locally; GPU is not a smoke prerequisite.

Archive screening detected credential-like content in local .env.example. That file is not loaded by the SDK and is excluded from the TASK04A archive. The original is preserved and its value was not printed or sent to a provider. Privately place the intended key in root .env and restore the example to a harmless placeholder before tracking/sharing it. The previously built TASK03B archive contains a different .env.example hash; this finding is about the current local file, not evidence that its present value was packaged in that earlier ZIP.

After separate explicit owner approval, a non-completion Groq models.list metadata request may test account access and the three proposed IDs. It sends no narratives. It may not reveal account quotas; obtain those from actual account/console evidence. Never infer quota headroom from the public developer-plan examples. Record account-evidence time, active IDs and applicable limits with private credentials excluded. Approval for this metadata check does not authorize completions.

Blank permission/usage/owner templates are in review_package. They contain no approved status, owner/reviewer identity or timestamp. Usage must explicitly cover adoption and external processing of the exact five accepted cases. Exact run approval must match the final config digest, accepted manifest and 40-attempt budget. Faculty/institutional approval is a separate requirement only if the owner/institution identifies one; none has been supplied or invented. Reddit's source block remains unchanged.
''')
    write('FINAL_EXPERIMENT_CONFIGURATION.json',dict(status='PROPOSED_NOT_FINAL_NOT_AUTHORIZED',configuration=plan,
        config_sha256=preflight['config_sha256'],accepted_dataset_manifest_id=None,actual_human_review_count=0,
        owner_adoption_approval=False,external_processing_approval=False,authenticated_metadata_permission=False,live_run_approval=False,
        blocking_gates=blocked,finalization='Replace missing accepted snapshot only after genuine review; refresh preflight and obtain owner approval of the exact resulting digest.'))
    write('EXPERIMENT_EXECUTION_REPORT.md',f'''# Execution report

**NOT STARTED — stopped at genuine human-review gate.** The task's live-success criteria are unmet. The owner stated reviews are unavailable. Credentials and required account/owner approvals are also absent. Preflight exited 2 with BLOCKED; it did not initialize a provider client or create an actual experiment directory.

| Stage | Planned | Actual TASK04A execution |
|---|---:|---|
| Reference generation | 0 | 0; reviewed authored references required |
| Candidate generation | 10 | 0; not attempted |
| Baseline judge | 10 | 0; not attempted |
| Provider attempts including retries | <=40 | 0; no reserved live dispatches |
| Real semantic comparisons | 10 | 0; no actual candidate responses |
| Successfully merged observations | 10 if all stages succeed | 0; no result artifacts |
| Real analysis figures | Eligibility dependent | 0 |

No candidate/judge/similarity/merged JSONL, fabricated reconciliation, empty live-results tree or research plots were created. Failed/pending live-job metrics are unavailable because no live run was initialized; a missing prerequisite is not a model/API failure. The prior mocked TASK03B records remain historical software controls and were never copied into live result files.

Focused corrections from source inspection: durable provider-attempt reservations before dispatch, shared total allowance across candidate/judge stages, per-logical-request retry limits, counted uncertain/interrupted attempts, immediate budget exhaustion without another retry, immutable-input resume checks and existing stage success-cache reuse. SDK retries remain disabled. Two logical judge jobs may have identical hidden-identity wire inputs; the ledger distinguishes their logical request identities without leaking them into model prompts. A completed matching analysis can be inspected/resumed without new provider work. No live-provider verification of these paths is claimed; offline regression covers the safeguards.

The TASK04A-tagged gate also fixes the proposed five/two/one matrix and seals the actual candidate/judge parameters, templates and judge schema in runtime_contract_sha256. Changed settings require a fresh digest/owner decision. Existing production qa_v1/candidate/judge prompts and C/J/S/D/d formulas are unchanged. Review acceptance rejects stale corrections and inconsistent status fields.

Read-only command (expected BLOCKED now; use a new output report path):

```powershell
.venv/Scripts/python.exe Scripts/experiment_preflight.py --config config/experiments/task04a_smoke_v1.json --output .local-tmp/task04a-preflight.json
```

Exact future commands, **NOT EXECUTED and not authorized by this report**:

```powershell
.venv/Scripts/python.exe Scripts/run_experiment.py --config config/experiments/task04a_smoke_v1.json --execute
# Only the same authorized, immutable interrupted run and remaining allowance:
.venv/Scripts/python.exe Scripts/run_experiment.py --config config/experiments/task04a_smoke_v1.json --execute --resume
```

Current output location proposed by the existing runner is experiment_runs/task04a_smoke_v1 (ignored), separate from mocks; it has not been created. The task's data/experiments path was a suggestion, not a reason to move established runner storage. Preserve any future completed attempts/failure evidence. Unknown interrupted dispatches conservatively consume allowance; do not infer that they were billable completions. Stop and seek new owner authorization if allowance is exhausted. Single-writer use is required; no multi-process transactional guarantee is made. The full fifty-case pilot, constructed-response experiment and TASK04B were not executed.
''')
    write('MLSE_RUNTIME_MEASUREMENTS.md',f'''# Runtime measurements

No TASK04A live experiment ran. Experiment/stage wall-clock times, provider latency/tokens/finish reasons, provider retry/rate-limit/timeout counts, API failure rate, completed-request throughput, live embedding loading/encoding time, merge/analysis duration, run memory and actual experiment cost are **unavailable**, not zero-valued measurements. Provider attempts actually made: 0. No throughput was derived from summed request latencies and no cost was calculated from assumed tokens or free-tier pricing.

Local readiness only: existing pinned weight hash checked successfully for revision {plan['embedding_revision']}; no repeat download or encoding test. Saved prior owner-approved CPU evidence remains in docs/task03b/environment_readiness.json: 768 dimensions, load {embedding['model_loading_seconds']:.3f}s, encode {embedding['encoding_seconds']:.3f}s, cosine {embedding['cosine_similarity']:.9f}, peak {embedding['peak_process_memory_bytes']/2**20:.2f} MiB. These are historical two-text readiness measurements, not TASK04A candidate comparison results.

Offline regression: {tests['passed']} passing tests in pytest's {test_run['output'].strip().splitlines()[-1]}; JUnit duration {tests['seconds']:.3f}s. Isolated pip check: {pip['output'].strip()}. No environment/dependency changes or CUDA operations. Actual future run measurements must come from measured foreground stage windows, per-request telemetry and the durable dispatch ledger; approximate amortized embedding times cannot be presented as exact per-item inference latency. CPU is accepted; GPU/Linux/Sheshnag remain unverified and were not deployed.
''')
    write('RESEARCH_FINDINGS_AND_LIMITATIONS.md','''# Findings and limitations

No actual LLM evaluation findings are available. There are no TASK04A candidate answers, judge scores, real comparison cosines, disagreement statistics, high-gap cases, error correlations or real research plots. Existing software mocks and the historical two-text encoder readiness check are not substitutes.

The selected five AI-assisted authored drafts support a focused reviewable smoke instrument with diverse stated reasoning requirements. This is a preparation judgment; reference grounding, difficulty and external-processing safety still require genuine human review. No reviewer decision or H score has been assigned by the agent. The other 45 drafts remain unreviewed. Candidate-answer correctness review is a later independent stage and cannot be inferred from reference review.

After actual execution, preserve raw C/J and derived S=(C+1)/2, D=|J-S| and d=J-S. Disagreement alone cannot identify judge failure. H-linked judge/semantic absolute errors and false acceptance/rejection remain unavailable without independently supplied candidate-answer reviews and documented thresholds. Five cases cannot establish a universal reliability breakpoint or broad domain conclusions. Nominal reasoning categories must not become an artificial ordered difficulty curve. Family dependence, purposeful case selection and exposure of previously held-out cases must be recorded in later study design.

No real threshold/difficulty-breakpoint figure is eligible now. No actual TASK04A plots were generated. Future real scatter/disagreement/rubric/latency/coverage/sensitivity figures must label the authored provenance and exact sample size and remain separate from synthetic demos. Reddit governance is unchanged. No full pilot, controlled-response study, large-scale inference, CUDA installation or Sheshnag deployment occurred.
''')
    write('REGRESSION_TEST_REPORT.md',dict_to_text:=f'''# Regression verification

Collected {tests['tests']}; passed {tests['passed']}; failed {tests['failures']}; skipped {tests['skipped']}; errors {tests['errors']}. Pytest: {test_run['output'].strip().splitlines()[-1]}. JUnit duration {tests['seconds']:.3f}s; command-wrapper wall time includes its own process scope. All 216 previous tests remain byte-for-byte unchanged.

Eight focused tests add packet membership/content consistency, preserved partitions and blank review records, stale-correction rejection and unrated nonapproval handling, durable shared attempt limits on resume, uncertain-dispatch allowance, distinct logical judge jobs with identical wire inputs, immediate budget stop and preserved successes, TASK04A's sealed matrix/missing-review gate, and changed-input resume rejection. Prior candidate-reference isolation, judge-identity isolation, numeric-score validation, source/mock separation and preflight tests remain passing. Test APIs are mocked; original socket blocking remains active. No regression test makes a live API call.

Isolated pip check: {pip['output'].strip()}. No dependency installation or model download. Previous source/docs/benchmark preservation is verified against initial_state.json; exact changed baseline paths are in preservation_verification.json. The newly extended read-only preflight reports BLOCKED as expected. Offline passing tests do not establish human review, account entitlement or live-provider compatibility.
''')
    write('PROJECT_STATUS.json',dict(task='TASK04A',status='BLOCKED',reason='Genuine independent review unavailable; credentials/account/owner gates also missing.',
        preparation_complete=True,selected_case_ids=selection['case_ids'],actual_human_reviews=0,accepted_cases_frozen=0,
        owner_confirmed_no_reviews=True,credential_status=initial['credential_status'],authenticated_metadata_requests=0,
        actual_candidate_completions=0,actual_judge_completions=0,actual_provider_attempts=0,actual_semantic_comparisons=0,
        actual_merged_records=0,actual_research_figures=0,independent_candidate_answer_reviews=0,preflight='BLOCKED',
        nominal_completion_budget=20,max_provider_attempts=40,regression=tests,prior_216_tests_preserved=True,
        actual_experiment_directory_created=False,task04b_started=False,review_packet='docs/task04a/review_package/FIVE_CASE_REVIEW.md',
        next_owner_action='Two actual reviewers independently complete A/B files, save private copies, and provide their local paths.',
        archive='B:/MLSE/JudgeBreakPoint_TASK04A_REVIEW.zip'))
    write('REVIEW_ARCHIVE_MANIFEST.md','''# TASK04A review package

Target B:/MLSE/JudgeBreakPoint_TASK04A_REVIEW.zip, below 50 MB. Includes current source/tests, prior authorized local-review evidence, focused documentation/configuration, blank five-case review files and nonsensitive fictional draft review inputs. Drafts were previously authorized for local owner review packaging under TASK03B and are supplied only as DRAFT; this does not approve adoption, external API processing or scientific labels. No unapproved actual research outputs or completed private annotations exist in this package. The curator challenge author key from prior work is not a human label and should remain hidden from independent reviewers.

Exclude environments/Git/actual .env/secrets/model weights/HF or Torch caches/private completed reviews/real Reddit/previous ZIPs/large scratch. Check blank reviewer fields before packaging; stop if actual private reviews appear. There are no actual TASK04A result files or figures to include. Historical mocked figures remain explicitly synthetic and separately located under prior-task evidence.

Internal REVIEW_CONTENTS.json lists member bytes/hashes excluding its own self-hash. External adjacent .verification.json and .sha256 record the actual ZIP size/member count/CRC/member SHA checks/credential and exclusion screening/final SHA-256. They remain external to avoid self-reference. The final response provides the actual ZIP path. Original sources, previous task artifacts, model cache and earlier archives are retained locally; weights are not included. Pattern scanning cannot prove absence of every possible secret.
''')
    write('TASK04A_COMPLETION_REPORT.md',f'''# TASK04A — Completion report

**Task Status: BLOCKED — preparation complete, no live execution.** The owner confirmed genuine reviews are unavailable. Stop at the human-review gate required by TASK04A. No approval, identity, annotation or experimental result has been fabricated.

1. Executive summary: five drafts selected and bound for review; focused human packet/blank approvals/planned matrix delivered; targeted dispatch-budget/resume safeguards tested.
2. Selected cases: {', '.join(selection['case_ids'])}. Five domains/reasoning categories and distinct families; original partitions retained; selected before live scores.
3. Human review: 0 actual reviews; 0 accepted cases; packet is explicitly not a frozen accepted experiment. Other 45 drafts unchanged/unreviewed.
4. Owner approval: adoption/external processing, authenticated account metadata and exact live matrix/budget remain unprovided. PM authorization is not quota-consumption approval.
5. Groq account: credential {initial['credential_status']}; authenticated metadata calls 0; actual entitlement/quotas pending. Configure credentials privately.
6. Configuration: proposed five reviewed cases, two historical candidates, baseline GPT-OSS-120B judge, pinned mpnet CPU, reviewed authored references reused, no reference generation. Exact runtime contract sealed; not yet approved/final.
7. Preflight: BLOCKED; exact gates in PREFLIGHT_REPORT.json. No provider client or real experiment directory created.
8. Provider counts: 0 candidate + 0 judge = 0 live completions/attempts. Approved nominal quota not consumed; proposed ceilings remain 20 completions/40 total attempts.
9. Candidate results: unavailable, no fallback answers or fake rows.
10. Judge results: unavailable; original rubric/schema and score validation preserved.
11. Semantic results: 0 live comparisons. Existing cached model integrity passes; saved prior CPU readiness is separate historical evidence, not current experimental similarity.
12. Merge/coverage: 0 actual records; no fabricated reconciliation. Expected complete matrix is 10 observations, not an observed count.
13. Research statistics: unavailable; no H or independently validated correctness.
14. Visualizations: 0 actual TASK04A figures; prior synthetic plots were not relabeled or merged.
15. MLSE runtime: live experiment/stage/latency/token/throughput/cost/memory values unavailable. Local tests and historical encoder readiness explicitly separated.
16. Independent answer review: 0 responses to review, 0 H labels. Prepare blinded actual-answer material only once genuine responses exist.
17. Findings: practical preparation is verified; no live scientific findings or reliability breakpoint claimed. Five cases would only support smoke-scale observations.
18. Regression: {test_run['output'].strip().splitlines()[-1]}; failures/skips/errors {tests['failures']}/{tests['skipped']}/{tests['errors']}; all 216 prior tests unchanged. Pip check passed.
19. Blockers: genuine independent reviews/reference acceptance, owner adoption/external scope, private credential, approved authenticated model/quota verification, exact final run approval.
20. Owner action now: open review_package/FIVE_CASE_REVIEW.md and REVIEW_INSTRUCTIONS.md; have two actual people independently complete reviewer_A.csv/reviewer_B.csv and save private copies under .local-tmp/task04a-reviews/. Provide local paths. Third-person adjudication only if needed. Later approve the exact accepted snapshot/config and 20/40 budget; no broad API permission inferred.
21. Archive: B:/MLSE/JudgeBreakPoint_TASK04A_REVIEW.zip, actual final size/count/SHA-256 in adjacent receipts and final response. The prior TASK03B ZIP also remains at its original path.
22. PM decision: review the focused packet and accept preparation with a recorded human-review gate. TASK04A cannot be accepted as an executed smoke experiment yet. TASK04B not started.
''')
    print(json.dumps(dict(required_documents=12,status='BLOCKED',actual_reviews=0,live_attempts=0,tests=tests,blocked_gates=blocked),indent=2))
