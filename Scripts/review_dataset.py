"""Local CSV/JSONL annotation validation, agreement and reconciliation; no network."""
import argparse
from pathlib import Path
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent));__package__='Scripts'
from .common import ContractError,atomic_jsonl,entrypoint,load_input,read_jsonl,strict_loads
from .dataset.annotation import export_template,import_reviews,review_contract,agreement,apply_review


def load_reviews(path):
    if path.suffix.lower()=='.csv':return import_reviews(path)
    rows,rejects=read_jsonl(path,review_contract)
    if rejects or not rows:raise ContractError('invalid or empty JSONL reviews')
    keys=[(r['case_fingerprint'],r['context_fingerprint'],r['reviewer_id']) for r in rows]
    if len(keys)!=len(set(keys)):raise ContractError('duplicate reviewer case/context')
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['export','validate','agreement','apply'])
    p.add_argument('--cases',type=Path);p.add_argument('--manifest',type=Path);p.add_argument('--reviews',type=Path)
    p.add_argument('--adjudications',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--allow-synthetic-test',action='store_true')
    a=p.parse_args()
    if a.output.exists():raise ContractError('review output already exists; choose a new version')
    if a.action=='export':
        if not a.cases or not a.manifest:raise ContractError('cases and manifest required')
        rows,rejects=read_jsonl(a.cases)
        if rejects:raise ContractError('invalid cases')
        a.output.parent.mkdir(parents=True,exist_ok=True)
        if a.output.suffix=='.csv':export_template(rows,strict_loads(a.manifest.read_text(encoding='utf-8')),a.output)
        else:
            # Export the same blank review schema in JSONL, never generated reviews.
            from .dataset.annotation import REVIEW_FIELDS
            from .dataset.schema import DIFFICULTY_VERSION,REASONING_VERSION
            from .dataset.manifest import verify_manifest
            from .identity import case_identity,context_identity,text_hash
            manifest=strict_loads(a.manifest.read_text(encoding='utf-8'))
            verify_manifest(manifest)
            atomic_jsonl(a.output,[dict({k:None for k in REVIEW_FIELDS},case_id=r['case_id'],case_fingerprint=case_identity(r),
                context_fingerprint=context_identity(r),reference_answer_sha256=text_hash(r['reference_answer']) if r.get('reference_answer') else None,
                dataset_manifest_id=manifest['dataset_manifest_id'],difficulty_rubric_version=DIFFICULTY_VERSION,
                reasoning_taxonomy_version=REASONING_VERSION,secondary_reasoning_types=[],synthetic=r.get('synthetic',False)) for r in rows])
        return
    if not a.reviews:raise ContractError('reviews required')
    reviews=load_reviews(a.reviews)
    if a.action=='validate':atomic_jsonl(a.output,[dict(status='VALID_SCHEMA_ONLY',review_count=len(reviews),labels_validated=False)]);return
    if a.action=='agreement':
        atomic_jsonl(a.output,[dict(reasoning=agreement(reviews,'primary_reasoning_type'),difficulty=agreement(reviews,'difficulty_level',True))]);return
    if not a.cases or not a.manifest:raise ContractError('cases and manifest required')
    cases,rejects=read_jsonl(a.cases)
    if rejects:raise ContractError('invalid cases')
    manifest=strict_loads(a.manifest.read_text(encoding='utf-8'))
    decisions=load_reviews(a.adjudications) if a.adjudications else []
    output=[]
    for case in cases:
        selected=[r for r in reviews if r['case_fingerprint']==case.get('case_fingerprint')]
        decision=[r for r in decisions if r['case_fingerprint']==case.get('case_fingerprint')]
        if len(decision)>1:raise ContractError('multiple adjudications per case')
        output.append(apply_review(case,manifest,selected,decision[0] if decision else None,a.allow_synthetic_test) if selected else case)
    atomic_jsonl(a.output,output)


if __name__=='__main__':sys.exit(entrypoint(main))
