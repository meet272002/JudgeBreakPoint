"""Freeze existing local narrative-question-reference pairs before independent review."""
import argparse
from pathlib import Path
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent));__package__='Scripts'
from .common import ContractError,atomic_jsonl,case_contract,entrypoint,read_jsonl,strict_loads
from .dataset.manifest import freeze,verify_manifest,partition
from .dataset.annotation import export_template
from .identity import fingerprint


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--seed',type=int,default=635);p.add_argument('--synthetic',action='store_true')
    p.add_argument('--parent-manifest',type=Path,help='Preserve original source counts, preprocessing and sampling evidence.')
    a=p.parse_args()
    rows,rejects=read_jsonl(a.input,lambda r:case_contract(r,reference=True))
    if rejects or not rows:raise ContractError('valid grounded QA fields required; syntax alone is not semantic approval')
    if a.output_dir.exists():raise ContractError('choose a new frozen version directory')
    if any(bool(r.get('synthetic',False))!=a.synthetic for r in rows):raise ContractError('mixed real/synthetic provenance')
    sources={(r.get('source_dataset','UNKNOWN'),r.get('source_revision','UNKNOWN')) for r in rows}
    if len(sources)!=1:raise ContractError('mixed source/revisions require separate manifests')
    if any(r.get('labels_validated') for r in rows):raise ContractError('freeze pre-review pairs; preserve previous reviewed snapshots separately')
    dataset,revision=next(iter(sources))
    import hashlib
    code='working-source-sha256:'+fingerprint({str(path.relative_to(Path(__file__).parent)):hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(Path(__file__).parent.rglob('*.py'))})
    sampling=dict(seed=a.seed,input_pair_count=len(rows),input_artifact_sha256=hashlib.sha256(a.input.read_bytes()).hexdigest())
    preprocessing={}
    if a.parent_manifest:
        parent=strict_loads(a.parent_manifest.read_text(encoding='utf-8'));verify_manifest(parent)
        if (parent['core']['dataset'],parent['core']['dataset_revision'])!=(dataset,revision):raise ContractError('parent source differs')
        allowed={r['case_fingerprint'] for r in parent['core']['case_index']}
        from .identity import case_identity
        if not {case_identity(r) for r in rows}<=allowed:raise ContractError('QA input contains cases outside parent snapshot')
        sampling.update(parent_dataset_manifest_id=parent['dataset_manifest_id'],parent_sampling=parent['core']['sampling'])
        preprocessing=parent['core']['preprocessing']
    manifest=freeze(rows,dict(dataset=dataset,revision=revision),sampling,preprocessing,code_version=code)
    verify_manifest(manifest);splits,summary=partition(rows,a.seed)
    for row in rows:
        row.pop('analysis_metadata_sha256',None)
        row.update(dataset_manifest_id=manifest['dataset_manifest_id'],dataset_content_hash=manifest['core']['dataset_content_hash'],
                   dataset_partition=next(name for name in ('development','calibration','held_out') if row['case_id'] in splits[name]))
    atomic_jsonl(a.output_dir/'cases.jsonl',rows)
    atomic_jsonl(a.output_dir/'dataset_manifest.json',[manifest])
    atomic_jsonl(a.output_dir/'partitions.json',[dict(splits,summary=summary)])
    export_template(rows,manifest,a.output_dir/'pending_review.csv')
    print('Frozen QA pairs published; human grounding and label review remains pending.')


if __name__=='__main__':sys.exit(entrypoint(main))
