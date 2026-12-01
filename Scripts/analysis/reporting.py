"""Safe per-analysis directories and privacy-safe machine/readable reports."""
import csv
import hashlib
import json
import os
from pathlib import Path
import uuid
from Scripts.common import ROOT, ContractError, serialized

ARTIFACT_TYPE='judgebreakpoint-analysis-v1'


def file_hash(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def write_json(path,value):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_text(serialized(value)+'\n',encoding='utf-8')


def write_csv(path,rows,fields=None):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    fields=fields or sorted({key for row in rows for key in row}) or ['status','reason']
    with Path(path).open('w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore');writer.writeheader()
        for row in rows:
            writer.writerow({key:serialized(value) if isinstance(value,(list,dict)) else value for key,value in row.items()})


def staging_directory(output,inputs=(),overwrite=False,allow_replace=False):
    output=Path(output).resolve()
    if ROOT.is_relative_to(output) or any(output==ROOT/name or output.is_relative_to(ROOT/name) for name in
        ('Scripts','tests','.git','.venv','docs/task01','docs/task01b')):
        raise ContractError('protected output directory')
    if any(Path(p).resolve().is_relative_to(output) for p in inputs if p is not None):
        raise ContractError('analysis output must not contain input artifacts')
    if overwrite and not allow_replace:
        raise ContractError('--overwrite requires --allow-replace')
    if output.exists():
        if not (overwrite and allow_replace):raise ContractError('existing analysis output preserved')
        manifest=output/'manifest.json'
        if not manifest.is_file() or json.loads(manifest.read_text()).get('artifact_type')!=ARTIFACT_TYPE:
            raise ContractError('replacement requires an existing analysis manifest')
    output.parent.mkdir(parents=True,exist_ok=True)
    stage=output.with_name('.'+output.name+'.staging-'+uuid.uuid4().hex)
    stage.mkdir()
    return output,stage


def publish_directory(stage,output):
    """Only verified sibling analysis directories move; previous runs are retained."""
    stage=Path(stage).resolve();output=Path(output).resolve()
    if stage.parent!=output.parent or not stage.name.startswith('.'+output.name+'.staging-'):
        raise ContractError('invalid staging publication target')
    backup=None
    if output.exists():
        backup=output.with_name(output.name+'.previous-'+uuid.uuid4().hex)
        os.replace(output,backup)
    try:os.replace(stage,output)
    except BaseException:
        if backup is not None:os.replace(backup,output)
        raise
    return str(backup) if backup else None


def research_report(manifest,summary,coverage,breakpoint,operations,figures,anomaly_count):
    label='SYNTHETIC TEST DATA â€” NOT EXPERIMENTAL RESULTS' if manifest['synthetic'] else 'EXPERIMENTAL ARTIFACT ANALYSIS â€” correctness not independently established'
    if manifest.get('experiment_mode')=='EXPLORATORY_UNREVIEWED':
        label='EXPLORATORY_UNREVIEWED - actual measurements; authored references unverified; human H labels unavailable; no validated judge error or breakpoint claims'
    sections=[
      ('Experiment identification',f"{label}\n\nAnalysis ID: `{manifest['analysis_id']}`. Status: {manifest['status']}."),
      ('Input provenance','Input hashes, source-code hashes, dependency versions, seed and configuration are recorded in manifest.json. Original inputs are unchanged.'),
      ('Dataset and evaluation coverage',f"Coverage: {coverage['status']}; complete supplied-artifact coverage: {coverage.get('complete')}. Planned workload denominator is not inferred from merged successes. See coverage_summary.json."),
      ('Model and evaluator configurations','Statistics are partitioned by experiment, judge configuration and embedding configuration. Request identity and evaluator configuration identity are different. Unknown revisions and incomplete recorded configuration remain limitations.'),
      ('Summary statistics',f"Included evaluations: {summary.get('n_included',0)}; independent case clusters: {summary.get('n_cases',0)}. See summary.json and tables/. Descriptive statistics use evaluation rows; uncertainty resamples entire cases."),
      ('Agreement and disagreement','C is raw cosine; J is original judge score; S=(C+1)/2; D=|J-S|; d=J-S. Affine normalization aligns ranges but is not calibration. Semantic similarity is not factual correctness.'),
      ('Group comparisons','Per-group sample/case counts, uncertainty and metadata warnings are in tables/. Matched comparisons use shared case/context/reference identities and compatible evaluators. Differences concern disagreement, not accuracy.'),
      ('Statistical uncertainty','Seeded 95% percentile bootstrap resamples case clusters, retaining all within-case evaluations. Correlations for constant/insufficient samples are null with reasons. Intervals are exploratory; clustered rows are not treated as independent.'),
      ('Threshold sensitivity','High gap uses strict D > delta. Defaults delta=.20 and alpha=.30 are provisional and unvalidated. Sensitivity curves are not a threshold-selection justification.'),
      ('Anomaly review',f'{anomaly_count} top-ranked high-gap records exported for independent review. No narrative, private answer, or judge rationale is printed in the default report. Above/below-semantic labels are not false-positive/false-negative labels.'),
      ('Breakpoint eligibility',f"Outcome: {breakpoint['status']}. Reason: {breakpoint.get('reason','')}. A point-estimate crossing is exploratory and never establishes a judge-reliability breakpoint without independent correctness validation."),
      ('Operational performance','performance_summary.json separates observed jobs, retries, token usage and measured latency scopes. Throughput requires an explicit valid wall-clock execution window. Amortized embedding time is not exact request latency. Missing measurements and pricing remain unavailable.'),
      ('Failure accounting','validation_summary.json partitions invalid/exact/conflicting/unique/included/excluded observations. coverage_summary.json records supplied reconciliation. Failed upstream jobs remain visible; missing coverage is unknown, not zero.'),
      ('Research limitations','Generated references may be wrong; default reference generator and judge share a model. Placeholder difficulty/reasoning metadata cannot support an ordinal breakpoint. Model revisions may be unknown. No universal breaking point, model accuracy, causal effect, remote throughput or completed 50,000-completion experiment is established.'),
      ('Reproducibility',f"This output includes {sum(x['status']=='GENERATED' for x in figures)} generated figure pairs and {sum(x['status']=='SKIPPED' for x in figures)} explicitly skipped figure types. All synthetic images carry a visible watermark. No external model or dataset was downloaded by analysis.")]
    return '# JudgeBreakPoint analysis report\n\n'+'\n\n'.join(f'## {i}. {title}\n\n{body}' for i,(title,body) in enumerate(sections,1))+'\n'
