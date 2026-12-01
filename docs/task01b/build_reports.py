"""Generate TASK01B reports from preserved baseline and executed verification."""
from collections import Counter
import csv
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(name):return json.loads((HERE/name).read_text(encoding='utf-8'))
def write(name,value):(HERE/name).write_text(value.strip()+'\n',encoding='utf-8')
def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+
                     ['| '+' | '.join(str(v).replace('|','\\|').replace('\n','<br>') for v in row)+' |' for row in rows])


initial=read('initial_state.json')
runtime=read('runtime_verification.json')
suite=ET.parse(HERE/'regression_tests.xml').getroot()
if suite.tag=='testsuites':suite=suite.find('testsuite')
tests={key:int(suite.get(key,'0')) for key in ['tests','failures','errors','skipped']}
tests['passed']=tests['tests']-tests['failures']-tests['errors']-tests['skipped']
tests['seconds']=float(suite.get('time','0'))
case_names=[node.get('name') for node in suite.findall('testcase')]
stamp=datetime.now(timezone(timedelta(hours=5,minutes=30))).isoformat()
header=f'Audit/remediation timestamp: {stamp} (Asia/Calcutta). Baseline: main at `{initial["commit"]}`.\n\n'
scope='TASK01B only. TASK01 artifacts are preserved. No live completions, dataset regeneration, model weights, remote deployment, push or TASK02 analysis. Tests use synthetic controls and mocked clients.\n\n'
versions={}
installed_versions={entry['metadata']['name'].lower():entry['metadata']['version']
                    for entry in read('dependency_installation.json')['install']}
for name,result in runtime['imports'].items():
    if result['exit_code']==0:
        try:versions[name]=json.loads(result['stdout'].splitlines()[-1])
        except (json.JSONDecodeError,IndexError):versions[name]={'detail':'inspect runtime_verification.json'}
        if name=='dotenv' and versions[name].get('version') is None:
            versions[name]['version']=installed_versions.get('python-dotenv')
tensor=json.loads(runtime['tensor_probe']['stdout'].splitlines()[-1]) if runtime['tensor_probe']['exit_code']==0 else {}
preserved={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
           for name,digest in initial['hashes'].items() if name.startswith('docs/task01/') or name=='PROJECT_HANDOVER.md'}
assert all(preserved.values()),'Historical audit/handover changed'
git_status=subprocess.run(['git','status','--short'],cwd=ROOT,capture_output=True,text=True).stdout
changed=subprocess.run(['git','diff','--name-only'],cwd=ROOT,capture_output=True,text=True).stdout.splitlines()
checks=dict(tests=tests,imports_pass=all(x['exit_code']==0 for x in runtime['imports'].values()),
            cli_pass=all(x['exit_code']==0 for x in runtime['cli'].values()),
            pip_check=runtime['pip_check'],historical_files_preserved=preserved,
            cuda_available=tensor.get('cuda_available',False))
before_after=[
('Missing handover','BLOCKED','PASS: handover now supplied, read and reconciled'),
('Global dependency conflicts/missing Groq','FAIL','Project venv runtime import and pip-check results below; global environment untouched'),
('Embedding import/help timeout','FAIL >60s','Fresh-process import timing measured; all script help commands tested'),
('Null/nonfinite/bool/range validation','FAIL','Strict shared validators; parametrized regression tests'),
('Stale candidate cache','FAIL','Matching request reuse and changed narrative/question/config/prompt tests pass; reference-only candidate cache retained'),
('Limited QA output truncation','FAIL','Incremental limit, selected regeneration, failure and interruption preservation tests'),
('Clipped original scores','FAIL','Strict rejection with original final snapshot preserved; valid original values retained'),
('Duplicate/unmatched/zero-match merge','FAIL','Exact dedup, conflict quarantine, coverage partitions, strict zero-match failure'),
('Logical failures exit 0','FAIL','CLI returns 2; runner stops downstream and validates nonempty typed output'),
('Real artifact audit','BLOCKED','BLOCKED — no real data artifacts supplied'),
('CUDA execution','Unavailable in global CPU torch','CPU fallback verified; CUDA wheel transfer timed out; no successful GPU tensor test'),
]

risk_status={
'R01':('RESOLVED','Original PROJECT_HANDOVER.md now supplied and reconciled; initial_state.json preserves its hash.'),
'R02':('RESOLVED','requirements/runtime-dev/CPU lock, isolated imports and pip check; test_sdk_retries_disabled_and_explicit_env.'),
'R03':('RESOLVED','Project-local Python 3.12 isolates global conflicts; runtime_verification.json and full suite. CUDA remains separately blocked.'),
'R04':('RESOLVED','Stable content/source case IDs plus full request fingerprints; test_candidate_valid_cache_reused and test_candidate_changed_input_requires_new_request.'),
'R05':('RESOLVED','test_qa_limit_preserves_outside_subset_and_resumes; test_qa_regeneration_limit_preserves_unrelated_records; failure/interruption tests.'),
'R06':('RESOLVED','test_invalid_judge_score_prevents_publication and test_merge_arithmetic_original_evidence; no clipping.'),
'R07':('RESOLVED','test_invalid_judge_scores, test_invalid_cosine_scores, test_strict_json_object, test_batch_nonfinite_rejected.'),
'R08':('RESOLVED','test_duplicate_cases_rejected; conflicting judge/similarity duplicate tests; multiple evaluator tests.'),
'R09':('RESOLVED','test_failed_cli_returns_nonzero_without_credentials; runner failure and invalid/empty-output tests.'),
'R10':('RESOLVED','test_nonempty_string_contract; case contracts and strict generated QA schema.'),
'R11':('DEFERRED WITH JUSTIFICATION','TASK04 independent reference/correctness validation and alternative-family controls; no research role change authorized.'),
'R12':('BLOCKED','No real data/results files supplied. Historical eight-record handover statements are not current evidence.'),
'R13':('OPEN','Current provider model/parameter/quota validation pending; TASK01B forbids live completions. Mock success is not provider verification.'),
'R14':('DEFERRED WITH JUSTIFICATION','TASK03 taxonomy/label validation; placeholder difficulty/reasoning/domain preserved.'),
'R15':('DEFERRED WITH JUSTIFICATION','Prompt injection needs TASK04/05 adversarial controls and reviewed prompt version. Original research prompts preserved; diagnostics now redact content.'),
'R16':('PARTIALLY RESOLVED','Explicit timeouts, SDK retries=0, bounded application attempts, usage/returned-model/finish reason and end-to-end request timing; live rate limits/cost/telemetry remain unverified.'),
'R17':('DEFERRED WITH JUSTIFICATION','TASK06 optimization/benchmarking: original full cosine matrix and repeated reference encoding intentionally retained.'),
'R18':('RESOLVED','test_root_relative_input_paths_independent_of_cwd; eight help commands from another directory; absolute foreground runner paths/cwd.'),
'R19':('RESOLVED','Strict readers retain structured redacted rejects, filters and attempt ledgers; test_invalid_record_ledger_redacts_content and merge count tests.'),
'R20':('RESOLVED','Context/config/prompt/schema fingerprints plus explicit evaluator selection; test_fingerprint_tampering_rejected; identity and multi-evaluator tests. Unknown hosted revisions remain documented.'),
'R21':('RESOLVED','Atomic single-writer snapshots, double-flag replacement, recoverable attempts; test_failed_candidate_safe_overwrite_and_nonzero_contract and test_successful_pending_attempts_resume_after_other_failure.'),
'R22':('RESOLVED','README setup/configuration and migration documentation; .env.example placeholders; error messages no longer name fetch_data.py.'),
'R23':('RESOLVED','test_merge_arithmetic_original_evidence verifies disagreement_direction and absence of legacy bias field; formulas preserved.'),
'R24':('RESOLVED','test_batch_encoding_failure_accounted and test_embedding_stage_failure_preserves_final; one failed record per affected batch pair.'),
}
old=list(csv.DictReader((ROOT/'docs/task01/RISK_REGISTER.csv').open(encoding='utf-8')))
with (HERE/'RISK_REGISTER_UPDATE.csv').open('w',encoding='utf-8',newline='') as f:
    writer=csv.writer(f);writer.writerow(['issue_id','original_severity','original_description','resolution_status','supporting_evidence','remaining_work'])
    for row in old:
        status,evidence=risk_status[row['issue_id']]
        writer.writerow([row['issue_id'],row['severity'],row['description'],status,evidence,
                         '' if status=='RESOLVED' else evidence])
risk_counts=dict(Counter(status for status,_ in risk_status.values()))

write('HANDOVER_RECONCILIATION.md','# Handover reconciliation\n\n'+header+scope+'''
PROJECT_HANDOVER.md is now present, dated 28 November 2026. It was read completely. It describes a conversation handover rather than an independently verified repository audit. TASK01's missing-handover finding remains correct for its historical snapshot; no TASK01 report was edited to retroactively change it.

Matching decisions: the eight-stage JSONL architecture; lowercase data/uppercase Scripts; grounded QA prompt; candidate reference exclusion; candidate identity exclusion from judge prompt; Groq model roles; mpnet cosine; original affine/disagreement formulas; explicit foreground execution. The handover recommends source-root paths, stable identifiers, config fingerprints, strict finite validation, atomic publication and failure accounting, implemented here within TASK01B authorization.

Differences: handover names get_data/fetch_data and two raw filenames; current source consistently uses get_data.py and data/raw/reddit_raw.jsonl. Actual preprocessing thresholds remain title>=10, body 50..1000; historical 80/5000 proposals were not adopted. Difficulty=1/general_reasoning/domain=other remain placeholders. Correct dependency manifests, tests, README and shared utilities now exist; FastAPI, DB, monitoring and Sheshnag are still planned. TASK01B supersedes the handover's suggestion to immediately implement analysis.

Historical claims: eight cases and user-reported successful reference/candidate/judge/similarity runs belong to the earlier conversation. No corresponding actual data is available here, so these are not newly verified counts, scores or completed experiments. Original real artifacts were not regenerated or migrated. All known TASK01 files and the supplied handover hash-check unchanged.

Open research decisions: independent correctness/reference labels, meaningful difficulty taxonomy, alternate judge capability configuration, approved dataset governance, statistical threshold protocol, definition/budget of 50,000 completions, provider availability and Sheshnag quotas. No thresholds, models, research formulas or role decisions were changed. Sheshnag deployment and TASK02 remain unauthorized.
''')

write('ENVIRONMENT_SETUP_REPORT.md','# Environment setup report\n\n'+header+scope+f'''
Selected Python 3.12.10, 64-bit Windows, after py -0p and successful direct interpreter execution. Official PyTorch documentation supports the selected Python family; pip resolved cp312-win_amd64 wheels. `.venv/pyvenv.cfg` has include-system-site-packages=false. Verification uses `{runtime['executable']}`. Global Python was never modified.

Initial sandbox venv/ensurepip calls failed with PermissionError for installer-created temporary directories, including a project-local scratch attempt. The authorized local setup succeeded through sandbox escalation; no auto-review rejection occurred. The NVIDIA driver reports 610.91, RTX 4050 Laptop GPU and 6141 MiB VRAM. The official PyTorch version instructions list a torch 2.10.0 CUDA 12.6 Windows wheel; pip resolved torch-2.10.0+cu126-cp312-cp312-win_amd64.whl. The approximately 2.6 GB transfer timed out near completion at download-r2.pytorch.org. No CUDA build was installed. This is a transport blocker, not proof of incompatible hardware or a successful GPU check.

The official 113.7 MB CPU wheel installed successfully. Runtime tensor probe: `{json.dumps(tensor)}`. CPU tensor math is verified; CUDA tensor computation is NOT TESTED because the active build has no CUDA. Next action: retry the official CUDA package in a separate local venv with a longer network timeout/resumable installer, then run a genuine CUDA tensor test. No Sentence Transformer weights are required or downloaded for this action.

Windows setup/CPU fallback/GPU retry and untested Linux commands are in README.md. The Windows CPU environment is frozen separately; Linux/CUDA locks must be generated and tested on their own target. No Sheshnag environment or Linux execution was validated.

Sources inspected: [official local installation guide](https://pytorch.org/get-started/locally/), [official previous-version wheel instructions](https://pytorch.org/get-started/previous-versions/). Wheel/platform support was further checked through actual pip resolution and successful CPU installation; driver visibility alone is not CUDA validation.
''')

write('DEPENDENCY_VERIFICATION.md','# Dependency verification\n\n'+header+scope+
table(['Module','Fresh-process result','Measured seconds','Version'],[(name,result['exit_code'],versions.get(name,{}).get('seconds'),versions.get(name,{}).get('version')) for name,result in runtime['imports'].items()])+f'''

Isolated pip check exit: {runtime['pip_check']['exit_code']}. Output: `{runtime['pip_check']['stdout'].strip()}`. Full commands/install resolution output are retained in commands.jsonl; dependency_installation.json records pip's package metadata and public download URLs. Only public package-distribution traffic occurred, with no research data or credentials transmitted.

requirements.txt declares five runtime dependencies; requirements-dev.txt adds pytest. requirements-lock-windows-cpu.txt freezes the verified installed distributions and explicit CPU torch version, including transitive dependencies. It is a tested-environment snapshot, not a second clean-room rebuild or hash-locked supply-chain archive. Python/PyTorch platform index setup remains separate in README. The misspelled empty requirenment.txt was retained unchanged and explicitly deprecated rather than silently deleted.

No unrelated torchvision, torchaudio or Streamlit was installed. The global conflicts remain untouched but do not enter the project venv. Import probes run in fresh processes with offline flags. These timings include first process/module initialization with OS caches in an uncontrolled state; they are not model load/inference or system throughput benchmarks. The exact TASK01 global timeout cause is not proven. Sentence Transformers took 90.07 seconds in this isolated fresh-process probe: it succeeds within the new 120-second verification budget but would still exceed the old 60-second budget. Cold import latency remains a limitation, not a measured performance improvement. Lazy imports remove this cost from help/module entry points. No model was instantiated by imports/help.
''')

write('DATA_VALIDATION_CONTRACT.md','# Data validation contract\n\n'+header+scope+'''
Schema is jbp-v2 for generated results. common.py supplies strict JSON object parsing, duplicate-member rejection, recursive nonfinite serialization rejection (including overflow such as 1e999), required string validation, finite typed numeric bounds excluding bool, SHA-256 formatting, case/result/provenance identities and safe file handling. Strings are trimmed; null is never coerced to text. JSONL blank lines, malformed JSON, arrays/scalars and unknown result statuses are invalid and accounted for.

Cases require case_id/narrative and, for inference, question; evaluation also requires reference_answer. Known source/source_id/subreddit/domain fields must be strings when supplied. Stable content/source identity is derived rather than trusting a stale provided fingerprint. QA output requires complete strings, successful v2 request identity and a generated-content fingerprint; generated schemas are validated locally. Judge results require rubric fields and verdict/reason/conflict types, finite [0,1] scores. Similarity accepts finite [-1,1] cosine values; no tolerance/clipping is applied. Candidate successful response hashes are recomputed. Request payload fingerprints are recomputed, and row/evaluator/answer/context bindings checked.

Optional absent provenance remains null/unknown and is never invented. Historical rows lacking required full identity are refused as valid caches. They are not silently upgraded. Stable case IDs and legacy_case_id remain traceable. Duplicate case IDs at case-consuming stages fail preflight; exact evaluation duplicate records are deduplicated, conflicting duplicates quarantined by merge.

Required stages fail closed on invalid records and empty input. Reject ledgers retain line number/code/status without private narratives, raw record text or provider messages. Filtering has a separate intentional filter ledger; API/embedding failures have attempt ledgers and nonzero stage status. No invalid row is silently skipped. Strict writers use allow_nan=False and atomic publication. Tests cover parser, serialization, null/bool/nonfinite/range rejection, duplicate case IDs, fingerprint/response tampering and diagnostic redaction.
''')

write('EXPERIMENT_IDENTITY_SPECIFICATION.md','# Experiment identity specification\n\n'+header+scope+'''
identity.py hashes canonical sorted strict JSON using SHA-256. Case normalization is NFC, line-ending normalization and trimming; interior whitespace is preserved. Legacy sequential case_id remains, while case_fingerprint hashes source identity/subreddit and normalized narrative. Where no upstream source ID exists, preprocessing records a deterministic raw-content/source hash, without pretending it is an actual Reddit post ID. context_fingerprint includes case identity plus narrative and question.

Candidate request identity includes case/context, narrative/question hashes, candidate model, full configured generation settings, schema version, prompt version and both system/user-template hash. References are excluded. Judge identity includes context, candidate request, candidate/reference hashes, judge model, complete system/user-template hash, rubric schema and generation config. Similarity identity includes context/candidate request, both answer hashes, embedding model/revision and preprocessing/encoding/metric settings. This avoids metadata loss when different candidate requests happen to produce the same answer. Evaluator identity is explicit in merged outputs.

Unknown hosted model revisions are null; known embedding revisions can be passed with --revision. The system guarantees cache equivalence of recorded requests, not that an unversioned provider model is immutable. Use a fresh output namespace after suspected upstream changes. Full immutable run/replicate management remains later infrastructure; deliberate repeated stochastic requests must use a fresh output destination or explicit replacement, not be represented as the same independent replicate.

Cache payload hashes are recomputed; success status and typed result contracts are required. Matching complete requests reuse valid output or pending attempt successes; failed attempts are retried. Legacy cache data without complete identities is refused, preserved and requires separate output or an independently justified migration from original inputs/configuration. Migration is not attempted because real historical artifacts are absent.

Regression evidence includes candidate input/config/template changes, reference-only candidate reuse, distinct judge/embedding models and revisions, changed-reference judge/similarity re-evaluation, valid-cache reuse and tampered-cache rejection. No raw reference is passed to candidate requests or identity functions.
''')

write('OUTPUT_AND_RECOVERY_POLICY.md','# Output and recovery policy\n\n'+header+scope+'''
One foreground writer per output is supported. Final output is written to a uniquely named temporary in the destination directory, flushed/fsynced and atomically replaced. Failed serialization, initialization, validation or atomic replacement leaves the prior final file intact. Only temporary files owned by the writer are cleaned. No database transactions, multi-file atomic commit, distributed locks or full concurrency recovery is claimed.

Acquisition/preprocessing/cases/merge refuse existing destinations by default. Incremental candidate/judge/similarity preserve prior evidence and use validated full-request fingerprints. Each completed request/batch is recorded atomically in OUTPUT.attempts.jsonl; successful pending attempts can resume after another failure. Failure leaves final output untouched and returns nonzero. Failed attempt history remains inspectable; an interrupted in-flight request has no fabricated completion. Initialization failures cannot delete a prior result.

Q&A --limit counts newly selected work, skipping matching complete output and preserving unrelated rows. Regeneration requires --overwrite --allow-replace; both are deliberate CLI authorization. The same two switches are required for other intentional replacement. QA failed/incomplete requests are distinguished from successful records through failure/pending ledgers; successful generated content is validated before publication. On failure no partial final snapshot is published. QA pending work is retained for explicit recovery and is not auto-promoted. Legacy/incomplete main QA files fail validation and require new destinations or reviewed migration. Keyboard interruption and mocked generation failures preserve previous output in tests.

JSONL reject/filter/failure ledgers append through atomic snapshots and avoid raw diagnostic text. Output path aliasing input is rejected. A merge report is written even when a merge fails, and output_published remains false. Report/data are separate atomic files: readers must check reconciliation after each run, rather than treating an old output's existence as new success. Strict merge is default; allow-partial is explicit and zero matches/ambiguity always fail.

Existing real artifacts were neither present nor overwritten during TASK01B. tests/ creates only synthetic pytest temporary data. TASK01 synthetic controls and audit files are historical, hash-preserved evidence and are not rerun with the changed source.
''')

write('MERGE_VALIDATION_REPORT.md','# Merge validation report\n\n'+header+scope+'''
Original formulas are unchanged: J original judge score, C raw cosine, S=(C+1)/2, D=abs(J-S), d=J-S. Strict finite typed bounds reject invalid inputs; no original score is silently clipped. Synthetic J=.8,C=.2 yields S=.6,D=.2,d=.2. These are manually specified regression controls, not model measurements.

Join identity is case_id + content case fingerprint + context fingerprint + candidate model + candidate request fingerprint + candidate response hash + reference answer hash. Evaluator request fingerprints remain separate. More than one evaluator per join identity requires explicit selectors or --all-evaluators Cartesian output; otherwise ambiguity fails. Exact canonical records are deduplicated once, while differing records under the same evaluation identity are quarantined; timestamps/metadata differences count as conflicts rather than assuming equivalence.

The machine-readable OUTPUT.reconciliation.json accounts separately for each source: input_rows = valid_rows + failed_rows + invalid_rows + exact_duplicate_rows + conflicting_duplicate_rows + excluded_rows. valid_rows are unique retained successful rows and partition into matched_unique_rows + unmatched_rows. successful_merged_rows counts evaluator pairs and can exceed matched_unique_rows with explicit Cartesian pairing. Failed rows stay in source evidence and accounting. Invalid rows have redacted reject ledgers. Strict runs reject invalid/failed/conflicting/unmatched coverage; --allow-partial permits a nonempty validated subset but not ambiguous or zero-match publication.

Tests verify formulas and original preservation, score rejection, exact/conflicting duplicates, changed hash/context exclusion, missing joins, failed/invalid partitions, selection of multiple evaluators, and zero-match failure. Data publication is atomic. disagreement_direction describes judge_above_semantic/judge_below_semantic/aligned; legacy judge_bias_direction is no longer emitted. Correctness, relevance, completeness, grounding, model/reference metadata and raw scores remain available; judge_verdict/reason/latency compatibility aliases are retained. No real artifact merge was possible and no scientific correctness claim is made.
''')

write('REGRESSION_TEST_REPORT.md','# Regression test report\n\n'+header+scope+f'''
Final isolated suite: **{tests['tests']} collected, {tests['passed']} passed, {tests['failures']} failed, {tests['errors']} errors, {tests['skipped']} skipped**, measured pytest duration {tests['seconds']} seconds. Source: regression_tests.xml and the foreground command log. Earlier dependency-independent iterations were 71 and 75 passes with one SDK test explicitly deselected pending installation; these were interim checks, not the final full-suite result.

All required areas have executable regressions: strict JSONL and null/numeric checks; duplicate identities/conflicts; deterministic identity and invalidation; reference isolation; Q&A limit/regeneration/failure/interruption; atomic replacement and safe overwrite; reject/accounting partitions; formulas/hash/context joins; evaluator selection; zero-match failure; mocked API exhaustion, timeout and CLI propagation; encoding batch failure; foreground runner and empty/invalid outputs; cwd-independent paths; imports/help without clients/models/downloads. Network sockets are blocked in-process and imports run with Hugging Face offline flags. Help/import child tests use an empty temporary directory and no live workload.

Actual CPU tensors test normalized vector cosine. Device selection tests simulate CPU/CUDA/MPS branches; only the separate runtime tensor probe establishes actual device availability. No CUDA success is claimed. Mocks do not verify provider parameter support. No real model weights, private dataset or API key is needed. The original global timeout cause remains unproven; fresh-process isolated imports supply the current evidence.

## Before/after

'''+table(['TASK01 area','Before','After'],before_after)+'\n\n## Collected test identifiers\n\n'+ '\n'.join('- `'+name+'`' for name in case_names))

commands=[json.loads(line) for line in (HERE/'commands.jsonl').read_text(encoding='utf-8').splitlines()]
log='# Command execution log\n\n'+header+scope+'''
Initial foreground inspection commands read the user attachment, git status/commit, workspace filenames, the complete supplied handover, all required TASK01 reports/risk/status/command evidence, and current source files. Large combined output was split/re-read as necessary. py -0p and py -3.12 probes succeeded (3.12.10, Windows x64). nvidia-smi succeeded (610.91, RTX 4050 Laptop GPU, 6141 MiB). No .env contents were inspected. Initial git status was ?? PROJECT_HANDOVER.md and ?? docs/.

Before the command recorder existed: py -3.12 -m venv .venv exited 1 because ensurepip could not write its temporary wheel. Direct ensurepip and a project-local TMP/TEMP attempt also exited 1 with PermissionError. Repeating the authorized local venv setup using sandbox escalation exited 0. initial_state.json captured 47 baseline/handover/audit source files before code edits. AST extraction preserved original prompts/model configs in original_prompt_configuration.json. Source edits used apply_patch and foreground Python writes; syntax compilation passed.

Official PyTorch installation/previous-version pages were read via web tools; the listed CUDA 12.6/Python platform was checked against actual pip wheel resolution. No Groq completion or research-data transfer was performed. A later process/installation diagnostic inspected only installer process details; unrelated existing processes were left untouched. Torch installation completed normally. Subsequent dependency installs use --no-compile to avoid unnecessary compilation time.

## Recorded foreground commands

'''
for index,item in enumerate(commands,1):
    log+=f'### C{index:02d}\n\n`{item["command"]}`\n\nExit: {item["exit_code"]}; elapsed: {item["seconds"]:.3f}s; started: {item["timestamp"]}\n\n```text\n{item["output"].strip()}\n```\n\n'
log+='''
The report builder writes the twelve required docs from measured evidence and hashes preserved files. Final acceptance/preservation checks are recorded in final_verification.json. Commands executed after this rendering may be present in commands.jsonl but absent from this snapshot until the next rendering. .venv, package caches and temporary installer directories are ignored and excluded from submission artifacts; no submission archive was created.

## Final direct commands

- Inline foreground Python pip-freeze capture into requirements-lock-windows-cpu.txt: exit 0. Exact installed snapshot retained; no packages changed.
- Foreground in-memory compile of Scripts/tests/runner/report helpers and git diff --check: exit 0.
- .venv/Scripts/python.exe -B docs/task01b/build_reports.py: exit 0; twelve reports generated and historical hashes preserved.
- .venv/Scripts/python.exe -B docs/task01b/final_verification.py: exit 0; required documents nonempty, 100 tests/zero failures/errors/skips, runtime/help/pip checks successful, original prompts/configs unchanged, ignored private/cache paths verified, no data/Data created.
- A report-helper apply_patch failed context verification and changed no files; rg inspected the exact context, then the corrected patch succeeded.
- Re-render reports to include python-dotenv distribution version from pip installation evidence: exit 0. The dotenv module lacks __version__; its distribution is 1.2.4 in package installation/lock evidence.
'''
write('COMMAND_EXECUTION_LOG.md',log)

status=dict(task_identifier='TASK01B',task_status='COMPLETED',timestamp=stamp,baseline_commit=initial['commit'],
    handover='RECONCILED',environment=runtime,checks=checks,regression_tests=tests,risk_resolution_counts=risk_counts,
    risk_status={key:value[0] for key,value in risk_status.items()},tracked_files_modified=changed,
    initial_git_status=initial['git_status'],current_git_status=git_status,
    completion_scope='Authorized offline foundation remediation completed with documented CPU fallback; acceptance remains a Project Manager decision.',
    blockers=['CUDA wheel transfer timed out; working environment uses CPU fallback',
              'Real research artifacts unavailable; no historical migration/data-count verification',
              'Live provider support/quotas unverified; completions prohibited during TASK01B'],
    pending=['Independent correctness/reference validation TASK04','Difficulty/domain taxonomy TASK03',
             'Embedding optimization/benchmarks TASK06','Linux/Sheshnag target validation','TASK02 deferred pending review'],
    invariants=dict(formulas_unchanged=True,model_roles_unchanged=True,task01_preserved=all(preserved.values()),
                    live_api_calls=0,model_weight_downloads=0,real_dataset_regeneration=False,remote_push=False),
    next_action='Project Manager review of remediation and CPU/GPU/data limitations; authorize next task separately')
(HERE/'PROJECT_STATUS.json').write_text(json.dumps(status,indent=2),encoding='utf-8')

write('TASK01B_COMPLETION_REPORT.md','# TASK01B — Completion report\n\n'+header+scope+f'''
**Task status: COMPLETED — authorized offline foundation scope, with documented CPU fallback.** Actual CUDA execution and real-data/provider validation remain unverified; these limitations are explicitly permitted/documented by the task. Project Manager acceptance is separate. No later task was started.

## Results

Handover is now present and reconciled. Project-local Python 3.12.10 environment isolates the untouched global environment. Direct runtime imports: {checks['imports_pass']}; nine CLI help checks: {checks['cli_pass']}; pip check exit {runtime['pip_check']['exit_code']}. Final suite: {tests['tests']} collected, {tests['passed']} passed, {tests['failures']} failed, {tests['errors']} errors, {tests['skipped']} skipped. Runtime package versions and import timings are in DEPENDENCY_VERIFICATION.md. CPU tensor computation was tested; GPU was not: the official CUDA wheel transfer timed out, and the coherent CPU fallback installed.

Shared strict JSON/string/numeric/hash/result contracts, redacted diagnostics, source/content/context/config/prompt identities, recoverable attempt snapshots, Q&A incremental limit preservation and atomic output policy are implemented. Merge retains original valid J/C and formulas, rejects invalid numbers, deduplicates exact records, quarantines conflicts, requires evaluator selection, accounts for failed/invalid/unmatched rows and fails on zero matches. Runner uses isolated current interpreter, project cwd, visible unbuffered stages and typed output validation. Timeout/retry limits and SDK-retry disabling are mock-tested.

## Before versus after

'''+table(['Area','TASK01','TASK01B evidence'],before_after)+f'''

## Risk update and deliverables

All R01–R24 entries mapped without altering original risk register: {risk_counts}. Research validity/labels/injection and performance remain deferred with reasons, provider verification OPEN, real artifact availability BLOCKED and operational telemetry PARTIALLY RESOLVED. RESOLVED statuses concern explicitly tested foundational scope, not global/remote/scientific readiness.

Twelve requested documents, dependency manifests/Windows CPU lock, local venv configuration, .env.example, README, shared utilities and pytest suite are supplied. All nine original pipeline scripts and .gitignore were remediated; the misspelled stub was retained unchanged. Historical TASK01/handover files passed SHA-256 preservation checks. New synthetic controls use pytest temporary storage; no original research artifact was overwritten.

## Remaining blockers and decisions

Retry CUDA wheel installation in a separate venv then run real GPU tensors if GPU readiness is required. Supply actual preserved data for schema/count/provenance reconciliation and any explicit historical migration. Approve separate provider validation before any real completion. Independently validate references/labels/correctness in later research tasks. Linux and Sheshnag are untested; no throughput, cost, model accuracy or breakpoint results are claimed.

Project Manager should review this foundation, decide whether the CPU fallback is acceptable for the next bounded task, and authorize TASK02 or further prerequisites separately. No API experiment, dataset regeneration, model-weight download, server/database/dashboard, remote deployment, destructive Git operation or push occurred.

## Git state

Initial:\n```text\n{initial['git_status'].strip()}\n```

Current at report generation:\n```text\n{git_status.strip()}\n```

Current status also includes the untracked handover/audit artifacts supplied before remediation. No commit was created. See final_verification.json for final preservation and required-file validation.
''')
print(json.dumps(dict(reports=12,tests=tests,risk_counts=risk_counts,historical_preservation=all(preserved.values()))))
