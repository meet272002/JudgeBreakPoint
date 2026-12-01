"""Analyze validated merged records offline. Missing data never triggers generation."""
import argparse
import importlib.metadata
from pathlib import Path
import subprocess
import sys
import time
import uuid
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
    __package__='Scripts'
from .common import ROOT, ContractError, positive_int, project_path, read_jsonl, strict_loads, utc_now
from .identity import fingerprint
from .analysis.reporting import ARTIFACT_TYPE,file_hash,publish_directory,research_report,staging_directory,write_csv,write_json


def probability(value):
    x=float(value)
    if not 0<=x<=1:raise argparse.ArgumentTypeError('expected finite [0,1] value')
    return x


def repetitions(value):
    x=int(value)
    if not 0<=x<=10000:raise argparse.ArgumentTypeError('bootstrap repetitions must be 0..10000')
    return x


def parse_args(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=ROOT/'data/results/merged_results.jsonl')
    p.add_argument('--reconciliation',type=Path)
    p.add_argument('--candidate-outputs',type=Path);p.add_argument('--judge-outputs',type=Path);p.add_argument('--similarity-outputs',type=Path)
    p.add_argument('--output-dir',type=Path,default=ROOT/'analysis_output')
    p.add_argument('--delta',type=probability,default=.2);p.add_argument('--alpha',type=probability,default=.3)
    p.add_argument('--thresholds',type=probability,nargs='+',default=[.05,.1,.15,.2,.25,.3,.4,.5])
    p.add_argument('--min-samples',type=positive_int,default=5);p.add_argument('--seed',type=int,default=635)
    p.add_argument('--bootstrap-repetitions',type=repetitions,default=200);p.add_argument('--top-k',type=positive_int,default=50)
    p.add_argument('--judge-model');p.add_argument('--embedding-model');p.add_argument('--judge-config');p.add_argument('--embedding-config')
    p.add_argument('--condition-spec',type=Path,help='JSON documented field, order, definition and label validation.')
    p.add_argument('--pricing',type=Path);p.add_argument('--execution-windows',type=Path)
    p.add_argument('--synthetic','--demo',action='store_true',help='Require explicitly synthetic inputs; never generate fixtures automatically.')
    p.add_argument('--allow-partial',action='store_true');p.add_argument('--allow-pooling',action='store_true',help='Explicit exploratory overall pooling; compatible strata are still retained.')
    p.add_argument('--no-figures',action='store_true')
    p.add_argument('--overwrite',action='store_true');p.add_argument('--allow-replace',action='store_true')
    return p.parse_args(argv)


def run(args):
    from .analysis.validation import validate_rows,coverage_summary,parse_input
    from .analysis.statistics import summarize
    from .analysis.grouping import groups,matched_comparisons,partitions
    from .analysis.agreement import anomalies,threshold_sensitivity
    from .analysis.breakpoint import evaluate
    from .analysis.performance import load_upstream,enrich_and_verify,summarize_operations
    from .analysis.visualization import CATALOG
    started=time.perf_counter()
    names=('input','reconciliation','candidate_outputs','judge_outputs','similarity_outputs','condition_spec','pricing','execution_windows')
    paths={key:project_path(getattr(args,key)) for key in names if getattr(args,key,None) is not None}
    output,stage=staging_directory(project_path(args.output_dir),paths.values(),args.overwrite,args.allow_replace)
    config={key:str(value) if isinstance(value,Path) else value for key,value in vars(args).items()}
    manifest=dict(artifact_type=ARTIFACT_TYPE,analysis_id=uuid.uuid4().hex,status='INITIALIZING',synthetic=args.synthetic,
        timestamp_utc=utc_now(),configuration=config,input_artifacts={},timing_seconds={},outputs_unavailable={},
        code_commit=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True).stdout.strip(),
        source_sha256={p.relative_to(ROOT).as_posix():file_hash(p) for p in [Path(__file__),*sorted((ROOT/'Scripts/analysis').glob('*.py'))]},
        dependencies={name:importlib.metadata.version(name) for name in ('numpy','scipy','matplotlib')})
    try:
        missing=[key for key,path in paths.items() if not path.is_file()]
        if missing:
            manifest.update(status='UNAVAILABLE',reason='INPUT_MISSING',missing_inputs=missing)
            write_json(stage/'manifest.json',manifest)
            write_json(stage/'validation_summary.json',dict(status='UNAVAILABLE',reason='INPUT_MISSING',counts=None))
            (stage/'ANALYSIS_REPORT.md').write_text('# Analysis unavailable\n\nRequired input artifacts are missing. No experimental statistics or figures were generated.\n',encoding='utf-8')
            if not output.exists():publish_directory(stage,output)
            raise ContractError('INPUT_MISSING; no data generated')
        for name,path in paths.items():manifest['input_artifacts'][name]=dict(path=str(path),sha256=file_hash(path),bytes=path.stat().st_size)
        t=time.perf_counter();raw,parse_rejects,line_numbers=parse_input(paths['input'])
        manifest['timing_seconds']['input_parsing']=time.perf_counter()-t
        t=time.perf_counter()
        from .exploratory import MODE,result_mode
        manifest['experiment_mode']=result_mode(raw)
        if manifest['experiment_mode']==MODE:
            manifest.update(reference_status='DRAFT_UNVERIFIED',human_correctness_labels='UNAVAILABLE',validated_breakpoint_claims=False)
        rows,validation=validate_rows(raw,parse_rejects,args.synthetic,line_numbers=line_numbers)
        write_json(stage/'validation_summary.json',validation)
        if not rows or not args.allow_partial and (validation['counts']['invalid_rows'] or validation['counts']['conflicting_duplicates']):
            raise ContractError('INVALID_INPUT; inspect validation summary')
        reconciliation=strict_loads(paths['reconciliation'].read_text(encoding='utf-8')) if 'reconciliation' in paths else None
        coverage=coverage_summary(reconciliation,validation['counts']['input_rows'],args.allow_partial)
        artifacts={role:load_upstream(paths.get(name),role) for role,name in
                   [('candidate','candidate_outputs'),('judge','judge_outputs'),('similarity','similarity_outputs')]}
        validation['upstream_linkage']=enrich_and_verify(rows,artifacts)
        selectors=dict(judge_model=args.judge_model,embedding_model=args.embedding_model,
                       judge_configuration=args.judge_config,embedding_configuration_id=args.embedding_config)
        selected=[r for r in rows if all(value is None or r.get(key)==value for key,value in selectors.items())]
        validation['counts']['excluded_rows']+=len(rows)-len(selected);validation['counts']['included_rows']=len(selected)
        rows=selected
        write_json(stage/'validation_summary.json',validation)
        if not rows:raise ContractError('NO_ELIGIBLE_ROWS')
        manifest['timing_seconds']['validation']=time.perf_counter()-t
        write_json(stage/'coverage_summary.json',coverage)
        t=time.perf_counter()
        strata=partitions(rows)
        summary=dict(status='STRATIFIED',n_included=len(rows),n_cases=len({r['case_fingerprint'] for r in rows}),
                     partitions=[dict(key=list(key),statistics=summarize(values,args.delta,args.bootstrap_repetitions,args.seed)) for key,values in sorted(strata.items())])
        if len(strata)==1 or args.allow_pooling:
            summary['overall']=summarize(rows,args.delta,args.bootstrap_repetitions,args.seed)
            summary['pooling_interpretation']='Explicit exploratory pooling' if len(strata)>1 else 'Single compatible partition'
        else:summary['overall']=None;summary['pooling_interpretation']='Incompatible evaluator/experiment configurations are not pooled.'
        tables=groups(rows,args.delta,args.min_samples,args.bootstrap_repetitions,args.seed)
        matched=matched_comparisons(rows,args.min_samples,args.bootstrap_repetitions,args.seed)
        sensitivity=threshold_sensitivity(rows,args.thresholds,args.bootstrap_repetitions,args.seed)
        spec=strict_loads(paths['condition_spec'].read_text(encoding='utf-8')) if 'condition_spec' in paths else None
        breakpoint=evaluate(rows,coverage,spec,args.delta,args.alpha,args.min_samples,args.bootstrap_repetitions,args.seed,args.synthetic)
        review=anomalies(rows,args.delta,args.top_k)
        pricing=strict_loads(paths['pricing'].read_text(encoding='utf-8')) if 'pricing' in paths else None
        windows=strict_loads(paths['execution_windows'].read_text(encoding='utf-8')) if 'execution_windows' in paths else {}
        operations={role:summarize_operations(values,role,pricing,windows.get(role)) for role,values in artifacts.items()}
        manifest['timing_seconds']['statistical_calculation']=time.perf_counter()-t
        for name,value in [('summary',summary),('correlation_summary',dict(partitions=[dict(key=s['key'],correlations=s['statistics']['correlations']) for s in summary['partitions']])),
                           ('breakpoint_summary',breakpoint),('performance_summary',operations)]:write_json(stage/(name+'.json'),value)
        for field,values in tables.items():write_csv(stage/'tables'/(field+'_comparison.csv'),values)
        for alias,field in [('model','candidate_model'),('judge','judge_model'),('evaluator','judge_configuration')]:write_csv(stage/'tables'/(alias+'_comparison.csv'),tables[field])
        write_csv(stage/'tables/matched_model_comparison.csv',matched)
        write_csv(stage/'tables/performance_summary.csv',[dict(stage=role,**value) for role,value in operations.items()])
        write_csv(stage/'threshold_sensitivity.csv',sensitivity)
        (stage/'anomalies').mkdir(exist_ok=True)
        with (stage/'anomalies/high_disagreement.jsonl').open('w',encoding='utf-8') as stream:
            from .common import serialized
            for row in review:stream.write(serialized(row)+'\n')
        write_csv(stage/'anomalies/human_review_template.csv',[dict(case_fingerprint=r['case_fingerprint'],candidate_model=r['candidate_model'],
            judge_request_fingerprint=r['judge_request_fingerprint'],similarity_request_fingerprint=r['similarity_request_fingerprint'],
            independent_review_status='NOT_REVIEWED',reviewer='',correctness_label='',notes='') for r in review],
            fields=['case_fingerprint','candidate_model','judge_request_fingerprint','similarity_request_fingerprint','independent_review_status','reviewer','correctness_label','notes'])
        t=time.perf_counter()
        if args.no_figures:figure_manifest=[dict(id=k,title=v,status='SKIPPED',reason='Explicit --no-figures') for k,v in CATALOG.items()]
        else:
            from .analysis.visualization import figures
            figure_manifest=figures(rows,tables,sensitivity,breakpoint,coverage,matched,stage/'figures',args.synthetic,args.min_samples)
        manifest['timing_seconds']['plot_generation']=time.perf_counter()-t
        write_json(stage/'figures/figure_manifest.json',dict(experiment_mode=manifest['experiment_mode'],figures=figure_manifest))
        manifest['outputs_unavailable']={field:'No eligible metadata groups; see validation metadata counts.' for field,values in tables.items() if not values}
        manifest.update(status='COMPLETED',included_evaluations=len(rows),figure_counts={status:sum(f['status']==status for f in figure_manifest) for status in ('GENERATED','SKIPPED')})
        manifest['timing_seconds']['total_analysis_before_publication']=time.perf_counter()-started
        (stage/'ANALYSIS_REPORT.md').write_text(research_report(manifest,summary,coverage,breakpoint,operations,figure_manifest,len(review)),encoding='utf-8')
        write_json(stage/'manifest.json',manifest)
        backup=publish_directory(stage,output)
        print(f'Analysis published: {output}; rows={len(rows)}; synthetic={args.synthetic}; prior snapshot={backup}',flush=True)
        return manifest
    except BaseException as exc:
        if stage.exists():
            manifest.update(status='FAILED',error_type=type(exc).__name__)
            write_json(stage/'manifest.json',manifest)
            if not output.exists():publish_directory(stage,output)
            print(f'Analysis failed; existing output preserved. Diagnostics: {stage if stage.exists() else output}',flush=True)
        raise


def main():
    try:run(parse_args())
    except (ContractError,FileNotFoundError,PermissionError) as exc:
        print(f'Analysis unavailable/failed: {type(exc).__name__}; inspect manifest and validation summary.',flush=True)
        return 2
    return 0


if __name__=='__main__':sys.exit(main())
