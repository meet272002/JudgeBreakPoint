"""Explicit local review records; no automatic reviewer or grounding claims."""
from collections import Counter,defaultdict
from datetime import datetime,timezone
import csv
import json
import re
from Scripts.common import ContractError,digest,text,serialized
from Scripts.identity import case_identity,context_identity,fingerprint,text_hash
from .schema import configuration,DIFFICULTY_VERSION,REASONING_VERSION
from .manifest import verify_manifest,verify_membership

REVIEW_FIELDS=('case_id','case_fingerprint','context_fingerprint','reference_answer_sha256','dataset_manifest_id',
    'reviewer_id','reviewed_at_utc','suitability','privacy_review_status','domain','primary_reasoning_type','secondary_reasoning_types',
    'difficulty_level','evidence_sufficiency','grounding_status','rationale','uncertainty_notes','approval_status',
    'difficulty_rubric_version','reasoning_taxonomy_version','synthetic')
LABEL_FIELDS=('suitability','privacy_review_status','domain','primary_reasoning_type','secondary_reasoning_types',
              'difficulty_level','evidence_sufficiency','grounding_status','approval_status')


def review_contract(row):
    for key in ('case_id','reviewer_id','rationale'):text(row.get(key),key)
    if re.fullmatch(r'[A-Za-z0-9_.-]{2,80}',row['reviewer_id']) is None:raise ContractError('invalid reviewer identifier')
    for key in ('case_fingerprint','context_fingerprint','reference_answer_sha256','dataset_manifest_id'):digest(row.get(key),key)
    try:
        timestamp=datetime.fromisoformat(row.get('reviewed_at_utc',''))
        if timestamp.tzinfo is None or timestamp>datetime.now(timezone.utc):raise ValueError
    except (ValueError,TypeError):raise ContractError('review requires a timezone-aware nonfuture timestamp') from None
    if row.get('suitability') not in ('SUITABLE','POSSIBLY_SUITABLE','UNSUITABLE','HUMAN_REVIEW_REQUIRED'):raise ContractError('invalid suitability review')
    if row.get('privacy_review_status') not in ('APPROVED','REJECTED','NEEDS_REVIEW'):raise ContractError('invalid privacy review')
    if row.get('domain') not in configuration('domains_v1.json')['domains']:raise ContractError('invalid domain label')
    categories=configuration('reasoning_v1.json')['categories']
    if row.get('primary_reasoning_type') not in categories and not (row.get('primary_reasoning_type')=='unknown' and row.get('approval_status')!='APPROVED'):raise ContractError('invalid primary reasoning label')
    if not isinstance(row.get('secondary_reasoning_types'),list) or any(x not in categories for x in row['secondary_reasoning_types']):raise ContractError('invalid secondary reasoning labels')
    if not (row.get('difficulty_level') is None and row.get('approval_status')!='APPROVED') and (type(row.get('difficulty_level')) is not int or not 1<=row['difficulty_level']<=5):raise ContractError('invalid reviewed difficulty')
    if row.get('evidence_sufficiency') not in ('SUFFICIENT','INSUFFICIENT','UNCERTAIN'):raise ContractError('invalid evidence review')
    if row.get('grounding_status') not in ('SUPPORTED','UNSUPPORTED','UNCERTAIN'):raise ContractError('invalid grounding review')
    if row.get('approval_status') not in ('APPROVED','REJECTED','NEEDS_REVIEW'):raise ContractError('invalid review approval')
    if row.get('difficulty_rubric_version')!=DIFFICULTY_VERSION or row.get('reasoning_taxonomy_version')!=REASONING_VERSION:
        raise ContractError('review rubric/taxonomy version mismatch')
    if not isinstance(row.get('synthetic'),bool):raise ContractError('review provenance required')
    if 'decision' in row:
        if row['decision'] not in ('ACCEPT','REVISE','REJECT'):raise ContractError('explicit smoke review decision required')
        for key in ('question_answerable','reference_complete','unsupported_claims_present','proposed_difficulty_reasonable','safe_for_external_api'):
            if row.get(key) not in ('YES','NO','UNCERTAIN'):raise ContractError('complete smoke review questions required')
        corrected=any(str(row.get(k,'')).strip() for k in ('suggested_question_correction','suggested_reference_correction'))
        if row['decision']=='ACCEPT':
            if (corrected or row.get('approval_status')!='APPROVED' or row['question_answerable']!='YES'
                or row['reference_complete']!='YES' or row['unsupported_claims_present']!='NO' or row['safe_for_external_api']!='YES'):
                raise ContractError('smoke acceptance requires complete safe grounded content with no pending text correction')
        elif row.get('approval_status')=='APPROVED':raise ContractError('revised or rejected smoke drafts cannot be approved')


def export_template(cases,manifest,path):
    verify_manifest(manifest)
    with path.open('w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=REVIEW_FIELDS);writer.writeheader()
        for row in cases:
            writer.writerow(dict(case_id=row['case_id'],case_fingerprint=case_identity(row),
                context_fingerprint=context_identity(row) if row.get('question') else '',
                reference_answer_sha256=text_hash(row['reference_answer']) if row.get('reference_answer') else '',
                dataset_manifest_id=manifest['dataset_manifest_id'],difficulty_rubric_version=DIFFICULTY_VERSION,
                reasoning_taxonomy_version=REASONING_VERSION,synthetic=str(row.get('synthetic') is True).lower()))


def import_reviews(path):
    records=[]
    with path.open(encoding='utf-8-sig',newline='') as stream:
        for row in csv.DictReader(stream):
            try:
                row['difficulty_level']=int(row['difficulty_level']) if row['difficulty_level'].strip() else None
                row['secondary_reasoning_types']=json.loads(row['secondary_reasoning_types'] or '[]')
                if row['synthetic'] not in ('true','false'):raise ValueError
                row['synthetic']=row['synthetic']=='true'
                review_contract(row)
            except (ValueError,TypeError,KeyError):raise ContractError('invalid annotation row; no private text logged') from None
            records.append(row)
    seen={}
    for row in records:
        key=(row['case_fingerprint'],row['context_fingerprint'],row['reviewer_id'])
        if key in seen:raise ContractError('duplicate reviewer/case/context review')
        seen[key]=row
    return records


def bind_review(row,case,manifest):
    review_contract(row);verify_manifest(manifest)
    verify_membership(case,manifest)
    fp=case_identity(case) if case.get('narrative') else case.get('case_fingerprint')
    context=context_identity(case) if case.get('narrative') and case.get('question') else case.get('context_fingerprint')
    reference=text_hash(case['reference_answer']) if case.get('reference_answer') else case.get('reference_answer_sha256')
    if (row['case_fingerprint']!=fp or row['case_id']!=case['case_id'] or row['context_fingerprint']!=context
            or row['reference_answer_sha256']!=reference or row['dataset_manifest_id']!=manifest['dataset_manifest_id']):
        raise ContractError('annotation bound to different case/question/reference/manifest')
    entries=[item for item in manifest['core']['case_index'] if item['case_fingerprint']==fp]
    if len(entries)!=1 or entries[0]['context_fingerprint']!=context or entries[0]['reference_answer_sha256']!=reference:
        raise ContractError('review context not frozen in dataset manifest')


def adjudicate(case,manifest,reviews,decision=None,allow_synthetic=False):
    expected=manifest.get('core',{}).get('synthetic')
    if not isinstance(expected,bool) or bool(case.get('synthetic',False))!=expected:
        raise ContractError('manifest/case provenance mismatch')
    if any(r.get('synthetic') is not expected for r in reviews) or decision and decision.get('synthetic') is not expected:
        raise ContractError('annotation provenance differs from frozen dataset')
    for row in reviews:bind_review(row,case,manifest)
    if len({r['reviewer_id'] for r in reviews})<2:raise ContractError('two independent reviewer identifiers required')
    if len({r['reviewer_id'] for r in reviews})!=len(reviews):raise ContractError('repeated reviewer is not independent')
    if any(r['synthetic'] for r in reviews) and not allow_synthetic:raise ContractError('synthetic reviews cannot validate real labels')
    if decision is not None:
        bind_review(decision,case,manifest)
        if decision['reviewer_id'] in {r['reviewer_id'] for r in reviews}:raise ContractError('adjudicator must differ from original reviewers')
    values={serialized({k:r[k] for k in LABEL_FIELDS}) for r in reviews}
    selected=reviews[0]
    method='TWO_REVIEWER_CONSENSUS'
    if len(values)>1:
        if decision is None:raise ContractError('review disagreement requires independent adjudication')
        bind_review(decision,case,manifest)
        if decision['reviewer_id'] in {r['reviewer_id'] for r in reviews}:raise ContractError('adjudicator must differ from original reviewers')
        if decision['synthetic'] and not allow_synthetic:raise ContractError('synthetic adjudication is not real validation')
        selected=decision;method='INDEPENDENT_ADJUDICATION'
    if not (selected['suitability']=='SUITABLE' and selected['privacy_review_status']=='APPROVED' and selected['approval_status']=='APPROVED'
            and selected['grounding_status']=='SUPPORTED' and selected['evidence_sufficiency']=='SUFFICIENT'):
        raise ContractError('case review does not approve sufficient grounded private-safe use')
    bundle=dict(schema='label-evidence-v1',manifest=manifest,reviews=reviews,adjudication=decision,method=method,
                selected_label_payload={k:selected[k] for k in LABEL_FIELDS},synthetic=any(r['synthetic'] for r in reviews) or bool(decision and decision['synthetic']))
    bundle['evidence_sha256']=fingerprint(bundle)
    return bundle


def verify_receipt(case,allow_synthetic=False):
    evidence=case.get('label_evidence')
    if not isinstance(evidence,dict):return False
    try:
        payload={k:v for k,v in evidence.items() if k!='evidence_sha256'}
        if fingerprint(payload)!=evidence.get('evidence_sha256'):return False
        rebuilt=adjudicate(case,evidence['manifest'],evidence['reviews'],evidence.get('adjudication'),allow_synthetic)
        selected=rebuilt['selected_label_payload']
        return (rebuilt==evidence and case.get('difficulty_rubric_version')==DIFFICULTY_VERSION
            and case.get('reasoning_taxonomy_version')==REASONING_VERSION
            and case.get('dataset_manifest_id')==evidence['manifest']['dataset_manifest_id']
            and case.get('reviewed_question_difficulty')==selected['difficulty_level']
            and case.get('reviewed_reasoning_type')==selected['primary_reasoning_type']
            and case.get('domain')==selected['domain'] and case.get('secondary_reasoning_types')==selected['secondary_reasoning_types']
            and case.get('difficulty')==selected['difficulty_level'] and case.get('reasoning_type')==selected['primary_reasoning_type'])
    except (ValueError,TypeError,KeyError):return False


def apply_review(case,manifest,reviews,decision=None,allow_synthetic=False):
    bundle=adjudicate(case,manifest,reviews,decision,allow_synthetic)
    labels=bundle['selected_label_payload'];result=dict(case)
    result.pop('analysis_metadata_sha256',None)
    result.update(dataset_manifest_id=manifest['dataset_manifest_id'],label_evidence=bundle,
        domain=labels['domain'],reasoning_type=labels['primary_reasoning_type'],reviewed_reasoning_type=labels['primary_reasoning_type'],
        secondary_reasoning_types=labels['secondary_reasoning_types'],reviewed_question_difficulty=labels['difficulty_level'],difficulty=labels['difficulty_level'],
        difficulty_rubric_version=DIFFICULTY_VERSION,reasoning_taxonomy_version=REASONING_VERSION,
        difficulty_validation_status='SYNTHETIC_TEST_RECONCILED' if bundle['synthetic'] else 'REVIEWED_CONSENSUS_OR_ADJUDICATED',
        reasoning_validation_status='SYNTHETIC_TEST_RECONCILED' if bundle['synthetic'] else 'REVIEWED_CONSENSUS_OR_ADJUDICATED',
        labels_validated=not bundle['synthetic'],human_review_required=bundle['synthetic'],
        annotation_provenance=dict(method=bundle['method'],evidence_sha256=bundle['evidence_sha256'],
                                  reviewer_count=len(reviews),synthetic=bundle['synthetic']))
    result.update(reference_validation_status='SYNTHETIC_TEST_ONLY' if bundle['synthetic'] else 'INDEPENDENT_REVIEW_RECORDS_BOUND',
                  review_status='SYNTHETIC_TEST_ONLY' if bundle['synthetic'] else 'INDEPENDENT_REVIEW_RECORDS_BOUND')
    return result


def agreement(reviews,field,ordinal=False):
    reviewers=sorted({r['reviewer_id'] for r in reviews})
    if len(reviewers)!=2:return dict(n_pairs=0,raw_agreement=None,kappa=None,reason='exactly two independent reviewers required')
    by_reviewer={r:{} for r in reviewers}
    for row in reviews:
        review_contract(row)
        key=(row['case_fingerprint'],row['context_fingerprint'],row['reference_answer_sha256'],row['dataset_manifest_id'])
        if key in by_reviewer[row['reviewer_id']]:raise ContractError('duplicate reviewer case')
        by_reviewer[row['reviewer_id']][key]=row[field]
    keys=sorted(set(by_reviewer[reviewers[0]])&set(by_reviewer[reviewers[1]]))
    all_pairs=[(by_reviewer[reviewers[0]][k],by_reviewer[reviewers[1]][k]) for k in keys]
    pairs=[(a,b) for a,b in all_pairs if a is not None and b is not None] if ordinal else all_pairs
    n=len(pairs);raw=sum(a==b for a,b in pairs)/n if n else None
    result=dict(n_pairs=n,raw_agreement=raw,disagreements=sum(a!=b for a,b in pairs),kappa=None,
        unmatched_review_counts={r:len(by_reviewer[r])-len(keys) for r in reviewers},unrated_pairs_excluded=len(all_pairs)-len(pairs),method='quadratic weighted kappa' if ordinal else "Cohen's categorical kappa")
    if n<2:return dict(result,reason='at least two paired reviews required')
    if ordinal and any(type(x) is not int or not 1<=x<=5 for pair in pairs for x in pair):raise ContractError('ordinal difficulty must be 1..5')
    ca=Counter(a for a,_ in pairs);cb=Counter(b for _,b in pairs)
    weight=lambda a,b:((a-b)/4)**2 if ordinal else float(a!=b)
    observed=sum(weight(a,b) for a,b in pairs)/n
    expected=sum(weight(a,b)*na*nb/n**2 for a,na in ca.items() for b,nb in cb.items())
    return dict(result,kappa=1-observed/expected if expected else None,
                reason=None if expected else 'constant matching labels; expected disagreement zero, kappa undefined')
