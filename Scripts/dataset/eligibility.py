"""Explicit, hash-bound local annotation evidence for real condition eligibility."""
from pathlib import Path
import hashlib
from Scripts.common import ContractError,strict_loads
from .annotation import import_reviews,adjudicate
from .manifest import verify_manifest
from .schema import DIFFICULTY_VERSION,REASONING_VERSION


def verify_ordered_evidence(rows,spec):
    if spec.get('field') not in ('difficulty','reviewed_question_difficulty'):return False
    evidence=spec.get('annotation_evidence')
    if not isinstance(evidence,dict):return False
    try:
        def artifact(name):
            item=evidence[name];path=Path(item['path'])
            if not path.is_absolute():raise ContractError('explicit absolute evidence paths required')
            if hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:raise ContractError('changed annotation artifact')
            return path
        manifest=strict_loads(artifact('manifest').read_text(encoding='utf-8-sig'));verify_manifest(manifest)
        if manifest['core']['synthetic'] or evidence.get('dataset_manifest_id')!=manifest['dataset_manifest_id']:return False
        if evidence.get('difficulty_rubric_version')!=DIFFICULTY_VERSION or evidence.get('reasoning_taxonomy_version')!=REASONING_VERSION:return False
        if evidence.get('ordering_review_status')!='APPROVED' or not evidence.get('ordering_rationale'):return False
        if not evidence.get('ordering_reviewer_id'):return False
        # This records an accountable ordering decision, not psychometric calibration.
        if evidence.get('approved_order')!=spec.get('order') or evidence.get('approved_field')!=spec.get('field'):return False
        reviews=import_reviews(artifact('reviews'))
        decisions=import_reviews(artifact('adjudications')) if evidence.get('adjudications') else []
        if spec.get('order')!=[1,2,3,4,5] and (not isinstance(spec.get('order'),list) or any(type(x) is not int or not 1<=x<=5 for x in spec['order']) or spec['order']!=sorted(set(spec['order']))):return False
        for row in rows:
            if row.get('synthetic') or row.get('labels_validated') is not True or row.get('dataset_manifest_id')!=manifest['dataset_manifest_id']:return False
            paired=[r for r in reviews if r['case_fingerprint']==row['case_fingerprint'] and r['context_fingerprint']==row['context_fingerprint']]
            decision=[r for r in decisions if r['case_fingerprint']==row['case_fingerprint'] and r['context_fingerprint']==row['context_fingerprint']]
            if len(decision)>1:return False
            bundle=adjudicate(row,manifest,paired,decision[0] if decision else None)
            key='difficulty_level' if spec['field'] in ('difficulty','reviewed_question_difficulty') else 'primary_reasoning_type'
            if row.get(spec['field'])!=bundle['selected_label_payload'][key]:return False
        return bool(rows)
    except (OSError,ValueError,TypeError,KeyError):return False
