"""Offline privacy screening, proposed labels, frozen manifest and source-safe splits."""
import argparse
from dataclasses import asdict
from pathlib import Path
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent));__package__='Scripts'
from .common import ContractError,atomic_jsonl,entrypoint,read_jsonl,strict_loads
from .generate_cases import build_case
from .dataset.processing import PreprocessingConfig,process_rows
from .dataset.manifest import freeze,partition,verify_manifest
from .dataset.annotation import export_template
from .dataset.quality import aggregate,figures


def prepare(input_path,output_dir,config=None,seed=635,synthetic=False,make_figures=False,code_version='UNKNOWN',acquisition_manifest=None):
    # Read first. Missing inputs must not create a successful-looking pilot tree.
    rows,rejects=read_jsonl(input_path)
    if rejects or not rows:raise ContractError('invalid/empty raw input; original preserved')
    if output_dir.exists():raise ContractError('choose a new immutable dataset directory')
    config=config or PreprocessingConfig()
    if code_version=='UNKNOWN':
        import hashlib
        from .identity import fingerprint
        code_version='working-source-sha256:'+fingerprint({str(p.relative_to(Path(__file__).parent)):
            hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(__file__).parent.rglob('*.py'))})
    processed,summary,ledger=process_rows(rows,config,synthetic)
    if not processed:raise ContractError('no eligible processed narratives; no dataset directory created')
    cases=[build_case(row,index) for index,row in enumerate(processed,1)]
    source=dict(dataset=rows[0].get('source_dataset','UNKNOWN'),revision=rows[0].get('source_revision','UNKNOWN'))
    if len({(r.get('source_dataset','UNKNOWN'),r.get('source_revision','UNKNOWN')) for r in rows})!=1:
        raise ContractError('mixed sources/revisions require separate frozen datasets')
    sampling=dict(seed=seed,source_record_count=len(rows),acquisition='UNAVAILABLE_LOCAL_INPUT')
    if acquisition_manifest is not None:
        import hashlib
        acquisition=strict_loads(Path(acquisition_manifest).read_text(encoding='utf-8'))
        if (acquisition.get('dataset')!=source['dataset'] or acquisition.get('revision')!=source['revision']
                or acquisition.get('rows_written')!=len(rows)):
            raise ContractError('acquisition manifest does not describe input source/revision/count')
        sampling.update(acquisition=acquisition,acquisition_artifact_sha256=hashlib.sha256(Path(acquisition_manifest).read_bytes()).hexdigest())
    manifest=freeze(cases,source,sampling,
                    dict(configuration=asdict(config),exclusion_counts=summary['exclusion_counts']),code_version)
    verify_manifest(manifest)
    splits,split_summary=partition(cases,seed)
    membership={cid:name for name in ('development','calibration','held_out') for cid in splits[name]}
    for row in cases:row.update(dataset_manifest_id=manifest['dataset_manifest_id'],
        dataset_content_hash=manifest['core']['dataset_content_hash'],dataset_partition=membership[row['case_id']])
    quality=aggregate(cases,summary,split_summary)
    atomic_jsonl(output_dir/'processed/records.jsonl',processed)
    atomic_jsonl(output_dir/'cases/cases.jsonl',cases)
    for name,value in [('dataset_manifest',manifest),('preprocessing_summary',summary),('dataset_quality_summary',quality),('partitions/splits',dict(splits,summary=split_summary))]:
        atomic_jsonl(output_dir/(name+'.json'),[value])
    atomic_jsonl(output_dir/'reports/exclusions.jsonl',ledger)
    (output_dir/'annotations').mkdir()
    export_template([r for r in cases if r['case_id'] in splits['human_review']],manifest,output_dir/'annotations/pending_review.csv')
    if make_figures:
        catalog=figures(quality,output_dir/'figures')
        atomic_jsonl(output_dir/'reports/figure_catalog.json',[dict(figures=catalog)])
    return cases,manifest,quality


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--min-title',type=int,default=10);p.add_argument('--min-body',type=int,default=50)
    p.add_argument('--max-body',type=int);p.add_argument('--seed',type=int,default=635)
    p.add_argument('--synthetic',action='store_true');p.add_argument('--figures',action='store_true')
    p.add_argument('--acquisition-manifest',type=Path)
    args=p.parse_args()
    prepare(args.input,args.output_dir,PreprocessingConfig(args.min_title,args.min_body,args.max_body),args.seed,args.synthetic,args.figures,acquisition_manifest=args.acquisition_manifest)
    print('Frozen dataset published; generated questions and human annotations remain pending.')


if __name__=='__main__':sys.exit(entrypoint(main))
