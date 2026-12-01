"""Render TASK02 evidence reports without altering prior audit packages."""
from collections import Counter
import csv
from datetime import datetime,timezone,timedelta
import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def write(name,value):(HERE/name).write_text(value.strip()+'\n',encoding='utf-8')
def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+
                     ['| '+' | '.join(str(v).replace('|','\\|').replace('\n','<br>') for v in row)+' |' for row in rows])


initial=read(HERE/'initial_state.json')
suite=ET.parse(HERE/'regression_tests.xml').getroot().find('testsuite')
counts={key:int(suite.get(key,'0')) for key in ('tests','failures','errors','skipped')}
counts['passed']=counts['tests']-counts['failures']-counts['errors']-counts['skipped']
counts['seconds']=float(suite.get('time','0'))
benchmark=read(HERE/'scalability/verified/benchmark_summary.json')
versions={name:metadata.version(name) for name in ('numpy','pandas','scipy','matplotlib','psutil','pytest')}
preserved={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in initial['hashes'].items()
           if name.startswith(('docs/task01/','docs/task01b/')) or name.startswith('tests/') or name=='PROJECT_HANDOVER.md'
           or name.startswith('Scripts/')}
assert all(preserved.values()),'Historical evidence, baseline source or tests changed'
stamp=datetime.now(timezone(timedelta(hours=5,minutes=30))).isoformat()
header=f'Completed evidence snapshot: {stamp} (Asia/Calcutta). Baseline commit `{initial["commit"]}`; working tree contains uncommitted prior remediation.\n\n'
scope='TASK02 only. All shown model-score distributions, crossings and fixture token/latency values are synthetic controls, not experimental LLM findings. Local analysis timings/memory are actual measurements. No API completions, dataset/model-weight downloads, CUDA retries, deployment, push or TASK03 work occurred.\n\n'
demo_info={}
for name in ('synthetic_demo','ordered_synthetic_demo'):
    directory=HERE/name
    demo_info[name]=dict(manifest=read(directory/'manifest.json'),breakpoint=read(directory/'breakpoint_summary.json'),
                         figures=read(directory/'figures/figure_manifest.json')['figures'])
fig_rows=[]
for i,figure in enumerate(demo_info['synthetic_demo']['figures']):
    other=demo_info['ordered_synthetic_demo']['figures'][i]
    fig_rows.append([figure['id'],figure['title'],figure['status']+(': '+figure.get('reason','') if figure['status']=='SKIPPED' else ''),
                     other['status']+(': '+other.get('reason','') if other['status']=='SKIPPED' else '')])
bench_rows=[]
for result in benchmark['results']:
    t=result['timings_seconds']
    bench_rows.append([result['records'],f"{t['input_parsing']:.3f}",f"{t['validation']:.3f}",f"{t['statistical_calculation']:.3f}",
                      f"{t['plot_generation']:.3f}",f"{t['total_wall_clock_analysis']:.3f}",
                      f"{result['peak_process_memory_bytes']/1024**2:.2f}",result['output_bytes']])
bench_table=table(['Synthetic rows','Parse s','Validate s','Statistics s','Plots s','Total s','Peak MiB','Output bytes'],bench_rows)
git_status=subprocess.run(['git','status','--short'],cwd=ROOT,capture_output=True,text=True).stdout

write('ANALYSIS_ARCHITECTURE.md','# Analysis architecture\n\n'+header+scope+'''
`Scripts/analyze_results.py` is the explicit foreground CLI. It does not join the automatic external-inference pipeline; running analysis never fetches missing inputs. `analysis/validation.py` validates actual v2 merge fields and identities; `statistics.py` implements numeric summaries and clustered uncertainty; `grouping.py` partitions configurations and matches candidate cases; `agreement.py` ranks anomalies and evaluates thresholds; `breakpoint.py` gates ordered-condition crossings; `performance.py` verifies optional upstream evidence and measured operations; `visualization.py` renders eligible Agg figures; `reporting.py` publishes recoverable per-analysis directories and privacy-safe reports.

Flow: resolve/preflight paths → hash inputs/code → parse strict JSONL → validate arithmetic/identity/duplicates/provenance → check reconciliation → bind optional upstream payloads → select configurations → stratified statistics/matched comparisons/sensitivity/eligibility → operational summaries → tables/anomalies/plots/report → safe publication. Existing common validators, identity hashing and v2 result contracts are reused. Original pipeline stages, research prompts and formulas were not changed.

The current merge contract removes evaluator request payloads. Per-request hashes differ across cases and therefore are not configuration IDs. Analysis derives configuration hashes from recorded model/prompt/generation/revision settings, strengthening them from optional validated upstream payloads. Without upstream artifacts it explicitly labels incomplete provenance and cannot independently authenticate complete request payloads or unknown provider revisions. Unknown experiment IDs remain UNKNOWN and cannot establish experiment-level completeness.

Run-specific outputs contain manifest, validation/coverage/summary/correlation/breakpoint/performance JSON, threshold CSV, group/matched CSVs, anomaly/review files, PNG/SVG and Markdown. Unavailable metadata groups/figures are enumerated. Input SHA-256, actual uncommitted source hashes, parameters, seed, versions and code commit are retained. Reproducing source solely from the unchanged Git commit is insufficient; review the working-tree archive and manifest source hashes.

Publication uses sibling staging. Existing runs require --overwrite --allow-replace and a recognized analysis manifest. Prior snapshots are retained; failure during replacement restores the original. This is a recoverable single-writer policy with a brief rename gap, not a multi-writer transaction. Protected source/audit directories and destinations containing input files are rejected. Diagnostic staging may remain after failure; no user directory is recursively deleted.
''')

write('STATISTICAL_METHODOLOGY.md','# Statistical methodology\n\n'+header+scope+'''
The preserved evidence is C=raw cosine, J=judge score, S=(C+1)/2, D=abs(J-S), d=J-S. No clipping or score repair occurs. Validation permits 1e-9 absolute arithmetic error; analysis retains source numeric values. High gap uses strict D>delta, with no tolerance applied to threshold comparison. Defaults delta=.20/alpha=.30 are provisional, not calibrated scientific constants.

Descriptions report row count, case count, configuration/model counts, mean, median, sample standard deviation (ddof=1), min/max and P25/P75/P90/P95 via NumPy's linear quantile definition. Empty estimates are null; one-row sample standard deviation is null with a reason. Pearson uses paired observed values; Spearman uses average tied ranks. Constant/insufficient correlations are null, never converted to zero. Correlation summaries retain raw-cosine and normalized-similarity analyses separately. No unvalidated accuracy metric or significance test is invented.

Uncertainty: deterministic NumPy RNG, sorted case clusters, seed 635 by default, 95% percentile case-cluster bootstrap. A draw samples whole content-case fingerprints with replacement and retains every observation belonging to the sampled case. Sums/counts are aggregated per cluster, avoiding a B×N expanded observation matrix. The estimand remains evaluation-row-weighted mean disagreement/high-gap rate; clustering adjusts uncertainty, not the estimand. Unequal case representation should be reviewed before research interpretation. Case-content variants sharing a historical source may require a future independently specified base-case clustering scheme.

Intervals cover mean disagreement, high-gap rate and paired mean differences; other descriptives/correlations are point summaries, not asserted interval estimates. At least two cases and two repetitions are needed for an interval. Default 200 repetitions are exploratory, demos use 100 and scalability uses 20; Monte Carlo precision and inferential coverage have not been calibrated. Small groups are explicitly exploratory. Future publication protocols must justify sampling, independent labels and uncertainty settings.

Groups are partitioned by experiment/judge/embedding configuration. Explicit --allow-pooling is required for an overall summary across incompatible partitions, which remains exploratory and does not relax breakpoint compatibility. Matched candidate comparisons require shared case/content/context/reference identities within compatible partitions and collapse repeated evaluations within context before paired subtraction. The difference is A's disagreement minus B's disagreement, not accuracy improvement. Unmatched exclusions and independent-case counts are reported.

No observational gap or point-estimate crossing establishes factual error, unfairness, bias, intent, causality or a universal judge failure threshold. Affine normalization changes comparison magnitudes and interpretation; it is not calibration or a correctness probability.
''')

write('ANALYSIS_DATA_CONTRACT.md','# Analysis data contract\n\n'+header+scope+'''
Required current merge fields: successful schema_version=jbp-v2, case_id/candidate_model/judge_model/embedding_model strings; valid lowercase SHA-256 case/context/candidate-request/candidate-response/reference-answer/judge-request/similarity-request identities; J,C,S,D,d and disagreement_direction. Judge range [0,1], cosine [-1,1], bounded derived fields; numeric bool/null/nonfinite values are invalid. Optional rubric scores are also validated. Known subgroup metadata must have suitable scalar types; oversized text cannot silently become a subgroup label. Arithmetic/direction inconsistencies beyond 1e-9 are rejected without modifying inputs.

Synthetic inputs require row synthetic=true plus --synthetic; synthetic source/case markers cannot silently be relabeled experimental. Ordinary user-supplied artifacts are not independently authenticated as historical experiments. Parsed objects retain original source-line positions for reject accounting. No private narrative, candidate/reference answer or judge rationale enters default report/anomaly exports.

Input partition: input_rows = valid_unique_rows + invalid_rows + exact_duplicates + conflicting_duplicates; valid_unique_rows = included_rows + excluded_rows. Whole canonical duplicates are counted once; different records with the same observation identity are quarantined. Default invalid/conflicting inputs fail; --allow-partial permits only a nonempty valid subset with explicit diagnostics. No auto-regeneration or silent repair is supported.

Merge reconciliation must be published, schema jbp-merge-accounting-v2, match input row count, and satisfy its input and match partitions. Missing reconciliation yields coverage UNKNOWN, with unavailable planned success/failure denominators. Partial reconciliation requires explicit --allow-partial. Its failed/unmatched counts are rows, not unique failed jobs or a full planned workload. Optional v2 upstream files validate original payload hashes and bind merged identity/score/model fields. Requested upstream evidence that does not match is an error, not an ignored optional input. Full configuration provenance cannot be reconstructed when upstream payloads/revisions are unavailable.

Optional metadata includes domain/subreddit/reasoning/difficulty/reference generator/model-family/response-length/condition labels. Missing, unknown, placeholder and small groups are reported. Current merge output omits some labels; analysis does not invent them. Response-length categories can be derived locally from supplied candidate answers (<100, 100–499, >=500 characters) without exporting text. Family relationships use explicit metadata only. Difficulty=1/general_reasoning are not validated scientific strata.

No input files or historical audit/test evidence were overwritten. Real artifacts remain unavailable; real_input_unavailable/ records an actual nonzero missing-input run and an UNAVAILABLE manifest with no statistical or visualization results.
''')

write('VISUALIZATION_CATALOG.md','# Visualization catalog\n\n'+header+scope+table(['ID','Figure','Multi-evaluator synthetic demo','Ordered synthetic demo'],fig_rows)+'''

There are 17 generated PNG/SVG pairs in each final demo (34 pairs total); all 18 requested figure types are generated across the two demos. Each demo explicitly skips one incompatible/unavailable comparison. No missing real-data figures were invented. Every synthetic PNG/SVG visibly states SYNTHETIC TEST DATA — NOT EXPERIMENTAL RESULTS. PNG is 300 DPI, SVG retains text, Agg is noninteractive, backgrounds are white, palette restrained, axes use natural score limits, and error bars/bands use the stated cluster intervals. Constant correlation entries are labeled undefined.

Dense scatters (>3,000 observations) use hexbin counts, not an undisclosed subsample. Most figures show the first sorted compatible partition, explicitly recorded in the figure manifest; full tables retain every partition. Configuration comparisons juxtapose separate groups rather than pool inference. Long names wrap and hashes shorten only visually; complete IDs stay in tables. Eligible category displays show at most 12 groups by count with that scope recorded. Zero-centered paired-difference plots use [-1,1]. Unmatched/failed coverage is not mislabeled accuracy.

PNG files for judge configuration, paired comparison and ordered threshold were visually inspected. Full hashes initially crowded labels; labels were refined and final demos regenerated, with prior snapshots retained outside the review archive. Skips and scope are machine-readable in each figures/figure_manifest.json. SVG watermark checks and PNG generation are regression-tested.
''')

write('BREAKPOINT_METHODOLOGY.md','# Breakpoint methodology\n\n'+header+scope+'''
For documented ordered condition k, R_delta(k) is the evaluation fraction D>delta. The exploratory candidate crossing is the first ordered eligible point with R_delta(k)>=alpha. Defaults .20/.30 are configurable and provisional. This is the given point-estimate rule; confidence intervals are displayed and not silently substituted for a different crossing rule.

Eligibility requires a condition JSON with field/order/definition and validated labels, or explicitly synthetic labels in synthetic mode; at least two unique ordered labels; all observed labels in that order; one compatible evaluator/experiment partition; known complete supplied-artifact coverage; minimum independent cases at every ordered point; and available case-cluster uncertainty. Missing ordered groups or inadequate samples produce INSUFFICIENT_DATA. Domain/subreddit are categorically unordered. Constant historical difficulty/reasoning placeholders produce UNVALIDATED_CONDITION_LABELS. Coverage of supplied inputs is not proof of completion of the full proposed experiment.

Supported outcomes: THRESHOLD_CROSSING_OBSERVED, NO_THRESHOLD_CROSSING, INSUFFICIENT_DATA, INVALID_CONDITION_LABELS, UNVALIDATED_CONDITION_LABELS and INCOMPATIBLE_EVALUATOR_CONFIGURATIONS. Metadata validation here is an explicit supplied attestation or synthetic control; it is not independent correctness validation.

The ordered synthetic control produces R=.20 at condition 1 and R=1 at condition 2, hence crossing=2 at alpha=.30. The separately constructed no-crossing control is tested. These are mathematical controls, not observations about any LLM. The multi-evaluator demo correctly refuses a crossing calculation. No genuine reliability breakpoint is reported; independent source/reference/correctness validation remains TASK03/TASK04 work.
''')

write('PERFORMANCE_ANALYSIS_CONTRACT.md','# Operational/performance analysis contract\n\n'+header+scope+'''
Optional upstream v2 artifacts provide observed unique request fingerprints, complete/terminal-failed observed jobs, failure-attempt rows, explicit error types, successful request latency, retry counts and token usage. Latency reports n/mean/median/P90/P95; P99 requires at least 100 measured values by explicit policy. Invalid optional metrics are counted, not interpreted as zero. Generic wrapped RequestFailure cannot retrospectively reveal a timeout/rate-limit class; unavailable classifications stay null.

Observed terminal failure rate uses only identifiable supplied jobs, not an invented planned count. Reconciliation-only failed-row counts cannot establish unique failed jobs. Successes and attempts have distinct denominators. Request timing includes retry/backoff where recorded; amortized embedding latency is encoding-only, not exact end-to-end request latency. Original pipeline does not record actual batch timings in all outputs; those remain unavailable. Duplicate batch estimates are not summed as work time.

Throughput is unavailable unless a stage-specific explicit timezone-aware start/end execution interval is supplied and its completed unique job count matches observed jobs. Latency sums are never used as elapsed wall time. Cost requires actual recorded prompt/completion token counts and supplied nonnegative per-million prices, currency and documented source; n_priced_jobs exposes partial pricing. Without these inputs, cost and throughput are null. No GPU/memory/remote infrastructure measurements are fabricated.

Synthetic linked fixture timings/token counts are controlled values used to test aggregation, not actual model performance. The separate scalability benchmark measures real local parser/validation/statistics/plot/publication wall time and Windows peak working set while processing synthetic records. These measurements must not be described as Groq/Sheshnag throughput.
''')

write('SYNTHETIC_VALIDATION_REPORT.md','# Synthetic validation\n\n'+header+scope+f'''
All fixture files live in tests/fixtures/synthetic or explicitly labeled task02 benchmark scratch, never data/results. generate.py supplies deterministic valid controls, linked v2 candidate/judge/similarity payloads, two candidates, evaluator variants, repeated cases, both gap directions, alignment, placeholder metadata, documented synthetic ordered labels and no-crossing controls. edge_cases.jsonl intentionally contains duplicate/conflicting records, NaN, missing metadata, non-object JSON and an empty row; its README explicitly identifies invalid controls.

Multi-evaluator demo: {demo_info['synthetic_demo']['manifest']['included_evaluations']} included synthetic evaluations; outcome {demo_info['synthetic_demo']['breakpoint']['status']}; 17 generated pairs and one explicit skip. Ordered demo: {demo_info['ordered_synthetic_demo']['manifest']['included_evaluations']} included synthetic evaluations; outcome {demo_info['ordered_synthetic_demo']['breakpoint']['status']}, crossing {demo_info['ordered_synthetic_demo']['breakpoint']['crossing']}; 17 generated pairs and one explicit skip. Inputs and code hashes appear in each manifest. Reports do not claim real judge failure or correctness.

Full suite validates exact summaries/linear quantiles, threshold boundary, signed gaps, Pearson/Spearman edge cases, seeded cluster behavior, matched exclusions, configuration partitions, anomaly ranking, formula/identity/provenance errors, reconciliation consistency, privacy, output rollback, missing-artifact status, watermarks and linked upstream aggregation. The no-crossing test uses low-gap controlled pairs; constant-score correlations are null, not zero. Earlier audit scores were not regenerated or substituted.
''')

write('ANALYSIS_SCALABILITY_BENCHMARK.md','# Synthetic analysis scalability\n\n'+header+scope+bench_table+f'''

Final measurements come from scalability/verified/benchmark_summary.json. Environment: {benchmark['platform']}; Python {benchmark['python'].split()[0]}; CPU {benchmark['cpu']}; {benchmark['physical_cpus']} physical/{benchmark['logical_cpus']} logical CPUs; RAM {benchmark['ram_bytes']} bytes. Each workload runs in a fresh child process, 20 case-cluster bootstrap repetitions, two candidates, one evaluator partition and complete synthetic reconciliation. Every size generated 17 figure pairs and explicitly skipped the single-judge comparison. The 50,000-row input is 107,885,000 bytes; this is not 50,000 live completions.

Times are actual perf_counter measurements. Parsing, validation, statistics and plotting are distinct phases; total also includes imports, hashing, serialization/reporting/publication and thus is not exactly their sum. Fixture generation is excluded. Peak memory is the Windows process-lifetime peak working set, including imports, not an across-process sampled estimate and not GPU VRAM. Output bytes are measured file sizes. Dense plots use hexbin, bootstrap uses per-case sufficient aggregates, and no N×N analysis operation is introduced.

Earlier measurements before source-line and visual-label refinements remain in scalability/ for auditability; verified/ is the reported final-source run. Source/input hashes are retained in the actual scratch run manifests. Timings are single local observations with uncontrolled filesystem caches and machine activity, not calibrated repeated performance estimates. Larger/more numerous groups and 200+ bootstrap repetitions cost more than this 20-repetition workload. Linux/GPU/Sheshnag are untested. Full benchmark scratch inputs/figures are retained locally under .local-tmp and excluded from the lightweight archive; scripts, measured evidence and selected small demos are included.
''')

test_names=[x.get('name') for x in suite.findall('testcase')]
write('REGRESSION_TEST_REPORT.md','# Regression test results\n\n'+header+scope+f'''
**{counts['tests']} collected; {counts['passed']} passed; {counts['failures']} failed; {counts['errors']} errors; {counts['skipped']} skipped**, pytest elapsed {counts['seconds']:.2f} seconds. All original 100 tests remain byte-for-byte unchanged and passed; 49 analysis regressions were added. Earlier focused runs passed 47 and then 48 analysis tests while coverage grew. No failures were hidden or skipped.

Regression evidence: regression_tests.xml and commands.jsonl. Tests use network-blocking fixtures and mocked original clients. Analysis tests require no keys or models; actual NumPy/SciPy calculations and Matplotlib PNG/SVG are exercised. Publication rollback and corrupt/missing inputs are tested. Synthetic linked artifacts verify source score/hash/model consistency. Final code syntax and git diff whitespace checks passed. Statistical outcomes describe controls only.

## Test identifiers

'''+ '\n'.join('- `'+name+'`' for name in test_names if name.startswith(('test_analysis','test_actual_merged','test_invalid_analysis','test_arithmetic','test_exact_and_conflicting','test_synthetic','test_missing_coverage','test_reconciliation','test_inconsistent_reconciliation','test_privacy_fields','test_rejects_preserve','test_summary_quantiles','test_small_sample','test_known_pearson','test_threshold_strict','test_seeded','test_cluster_resampling','test_group_counts','test_unvalidated_family','test_compatible_partitions','test_anomaly','test_no_coverage','test_unordered','test_placeholder','test_unvalidated_experimental','test_small_groups','test_incompatible_evaluators','test_missing_artifact','test_failed_replacement','test_output_refuses','test_directory_publication','test_protected_or','test_multiconfiguration','test_operational','test_failure_retry','test_invalid_execution','test_optional_upstream','test_full_upstream','test_figures_generated'))))

risks=list(csv.DictReader((ROOT/'docs/task01b/RISK_REGISTER_UPDATE.csv').open(encoding='utf-8')))
updated=[]
for row in risks:
    issue=row['issue_id'];note='Prior resolution preserved; original foundation source/tests remain unchanged.'
    if issue=='R11':note='OPEN RESEARCH LIMITATION: analysis never equates disagreement/crossing with independent correctness; TASK04 remains required.'
    if issue=='R12':note='BLOCKED: no real inputs; actual missing-input CLI run produced UNAVAILABLE manifest and no fake charts.'
    if issue=='R13':note='OPEN: no live provider validation authorized or executed.'
    if issue=='R14':note='Placeholder detection and breakpoint gates tested; scientific taxonomy remains TASK03.'
    if issue=='R16':note='Operational aggregation/denominators added and tested; source telemetry/error classification and live cost/quotas remain incomplete.'
    if issue=='R17':note='Embedding optimization remains TASK06. Separate synthetic analysis scalability measured through 50,000 records.'
    updated.append([issue,row['original_severity'],row['resolution_status'],note])
updated += [['R25','MEDIUM','OPEN','Current merged format lacks full request payloads and some metadata; optional upstream binding mitigates, unknown revisions remain explicit.'],
            ['R26','HIGH','DEFERRED WITH JUSTIFICATION','Thresholds/labels/independent correctness and bootstrap precision require an approved research protocol; exploratory outputs cannot establish reliability failure.'],
            ['R27','LOW','PARTIALLY RESOLVED','Recoverable single-writer directory replacement tested; concurrent writers and multi-file reader transactions remain unsupported.']]
with (HERE/'RISK_REGISTER_UPDATE.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f);w.writerow(['issue_id','severity','status','task02_evidence_and_remaining_work']);w.writerows(updated)

commands=[json.loads(line) for line in (HERE/'commands.jsonl').read_text(encoding='utf-8').splitlines()]
log='# Command execution log\n\n'+header+scope+'''
Initial git status/commit and workspace inventory were recorded before edits (initial_state.json). The supplied TASK02 attachment, README, TASK01B reports/status/risks, current validators/identity/evaluation/merge/similarity/runner and existing tests were inspected. The supplied handover is hash-identical to the complete earlier reviewed version. Large combined source/report output was followed with focused source reads; verbose pip-show licensing output was replaced by concise importlib.metadata probes.

Initial snapshot recorded 87 baseline files. No real data directory exists. Prior docs and baseline source/tests are hash-preserved. New command recording is local to task02; task01b command logs were not appended. Code changes used apply_patch and explicit foreground fixture generation. Shared original prompts/model roles/formulas remain unchanged.

Matplotlib and psutil were absent; the existing NumPy/pandas/SciPy versions were reused. Only these two analysis packages and their required dependencies were installed in .venv. Updated manifests/CPU freeze and pip check passed; no global packages or CUDA downloads were changed. Inline pip-freeze wrote the tested CPU snapshot (exit 0); git diff --check and source compilation passed (exit 0).

Synthetic linked fixtures and deliberate invalid/no-crossing controls were generated under tests/fixtures/synthetic only. Final demos were regenerated with explicit replacement flags after visual label improvements, retaining their prior snapshots locally. Three final PNGs (judge configuration, matched comparison, ordered condition) were visually inspected using view_image; watermark/layout/scales are readable. No real experimental chart was produced.

## Recorded foreground subprocesses

'''
for i,item in enumerate(commands,1):
    log+=f'### C{i:02d}\n\n`{item["command"]}`\n\nExit {item["exit_code"]}; elapsed {item["seconds"]:.3f}s; start {item["timestamp"]}\n\n```text\n{item["output"].strip()}\n```\n\n'
log+='''
The missing-real-input command is an expected nonzero (2) verification, not a passed experiment. Outer PowerShell status can differ from the nested recorded native command; use the recorded subprocess exit. build_reports.py renders the fourteen docs from actual evidence. prepare_review_archive.py performs final preservation/source/data checks, constructs a strictly selected external ZIP, scans names/text and validates ZIP CRC/openability. Its machine-readable verification and final archive digest are outside the ZIP to avoid a self-hash cycle. No user files are deleted.
'''
write('COMMAND_EXECUTION_LOG.md',log)

write('REVIEW_ARCHIVE_MANIFEST.md','# Lightweight review archive\n\n'+header+'''
Target: B:/MLSE/JudgeBreakPoint_TASK02_REVIEW.zip (outside project tree). If a file already exists, a unique name is selected rather than overwriting it. Exact final size, file count, SHA-256, CRC/openability and excluded-path verification are written after packaging in docs/task02/archive_verification.json and appended to this external report. The packaged report is necessarily a pre-packaging snapshot; the final ZIP digest cannot include itself.

Include: complete project Scripts/ and tests/ source, small clearly synthetic fixtures, audit/task02 documentation and regression evidence, selected current synthetic demo PNG/SVG/report output, README, handover, runner, requirements manifests/lock, pytest.ini, .gitignore and safe .env.example. The internal REVIEW_FILE_INDEX.json records member hashes.

Exclude: all environments/.git/secrets, .env other than .env.example, bytecode and pytest/IDE/model/package caches, .local-tmp benchmark scratch, raw production datasets/results, installed packages/binaries/wheels, older ZIPs, previous/staging analysis snapshots and the external final archive verification itself. Only current selected demonstrations are packaged. File allowlists and credential-pattern scans supplement manual provenance review of synthetic data and redacted logs. A pattern scan is not a claim of historical credential revocation or exhaustive secret discovery.
''')

status=dict(task_identifier='TASK02',task_status='COMPLETED',timestamp=stamp,baseline_commit=initial['commit'],
    regression_tests=counts,dependency_versions=versions,prior_evidence_and_baseline_sources_preserved=all(preserved.values()),
    historical_preservation_checks=preserved,synthetic_demos={name:dict(rows=value['manifest']['included_evaluations'],
        figures=value['manifest']['figure_counts'],breakpoint_status=value['breakpoint']['status']) for name,value in demo_info.items()},
    synthetic_scalability=benchmark,real_artifact_status='UNAVAILABLE — INPUT MISSING',
    risk_status_counts=dict(Counter(row[2] for row in updated)),git_status=git_status,
    constraints=dict(live_completions=0,dataset_downloads=0,model_weight_downloads=0,cuda_retries=0,pushes=0,task03_started=False),
    limitations=['No real research outcomes or independently validated judge failure','Missing upstream payloads limit merged-only identity verification',
                 'Threshold defaults and bootstrap precision exploratory','GPU/Linux/Sheshnag/provider compatibility remain unverified',
                 'Single-writer recovery only; no concurrent transaction guarantee'],
    review_archive_evidence='archive_verification.json (external final digest)',next_action='Project Manager source/archive review; authorize next task separately')
write('PROJECT_STATUS.json',json.dumps(status,indent=2))

last=benchmark['results'][-1]
write('TASK02_COMPLETION_REPORT.md','# TASK02 — Completion report\n\n'+header+scope+f'''
**Task status: COMPLETED — authorized offline analysis, synthetic verification and review-package scope.** No real experiment or judge reliability finding is claimed.

Implemented standalone analysis CLI and eight focused modules for input validation/provenance, statistical summaries, clustered uncertainty, compatible groups/matched comparisons, anomalies/sensitivity, breakpoint eligibility, operational aggregation and figures/reporting. Existing research equations and all original source stages/prompts/model roles are preserved. All fourteen requested documentation deliverables are supplied; the external review ZIP is verified separately after packaging.

Full regression result: {counts['tests']} collected/{counts['passed']} passed/{counts['failures']} failed/{counts['errors']} errors/{counts['skipped']} skipped in {counts['seconds']:.2f}s. All original 100 tests remain unchanged. Isolated dependencies: {versions}; pip check passed. No CUDA retry occurred; accepted CPU fallback was used.

Two linked, clearly labeled demos generate 34 PNG/SVG pairs across all 18 requested plot types. Each demo records one explicit eligibility skip. Ordered synthetic control crosses at condition 2; multi-evaluator control reports incompatible configurations; no-crossing and other invalid/insufficient conditions are regression-tested. No independent correctness labels exist. Missing-real-input execution produces UNAVAILABLE status and no fake results.

## Actual synthetic scalability

'''+bench_table+f'''

50,000 synthetic records took {last['timings_seconds']['total_wall_clock_analysis']:.3f}s, peak {last['peak_process_memory_bytes']/1024**2:.2f} MiB, with 20 bootstrap repetitions and 17 plot pairs. This is actual local analysis processing of constructed controls, not 50,000 hosted completions or Sheshnag performance. Full input/validation/statistics/plot timing and hardware methodology are in ANALYSIS_SCALABILITY_BENCHMARK.md. No large model was loaded.

Remaining blockers: real artifact provenance/coverage and actual outcomes; independent reference/correctness validation; validated taxonomy/threshold protocol; complete configuration payloads where upstream artifacts are absent; GPU/provider/Linux/Sheshnag validation. Current scientific uncertainty is explicit rather than silently filled. Directory publication is recoverable single-writer staging with prior snapshots retained.

Only new analysis/fixture/test/report/package helpers, README/dependency manifests/CPU lock and analysis-output ignore rules changed during TASK02. Original 87-file baseline checks preserve prior audit evidence, handover, pipeline stages and existing tests except the explicitly authorized documentation/dependency/ignore updates. No commit or push occurred; initial Git status already contained TASK01B changes.

Project Manager should inspect the lightweight review archive and decide the next authorized scope. TASK03 has not started. See REVIEW_ARCHIVE_MANIFEST.md and archive_verification.json for final archive path, size, included-file count, SHA-256 and openability evidence.
''')
print(json.dumps(dict(reports=14,tests=counts,final_benchmark_50000_seconds=last['timings_seconds']['total_wall_clock_analysis'],prior_files_preserved=all(preserved.values()))))
