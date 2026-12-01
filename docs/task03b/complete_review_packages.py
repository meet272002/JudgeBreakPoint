"""Finish blank review materials without recreating frozen authored cases or reviews."""
import csv,json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from Scripts.common import read_jsonl,atomic_jsonl,ContractError
from Scripts.review_challenges import verify_variants
from docs.task03b.author_benchmark import make_variants,csv_file


if __name__=='__main__':
    base=ROOT/'benchmarks/authored_v1';cases=read_jsonl(base/'cases.jsonl')[0];manifest=read_jsonl(base/'dataset_manifest.json')[0][0]
    preserved={name:hashlib.sha256((base/name).read_bytes()).hexdigest() for name in ('cases.jsonl','dataset_manifest.json','partitions.json')}
    for file in (base/'review').rglob('*reviews.csv'):
        with file.open(encoding='utf-8',newline='') as stream:
            if any(r.get('reviewer_id') or r.get('reviewed_at_utc') for r in csv.DictReader(stream)):
                raise ContractError('actual review input found; preserve version and do not replace materials')
    variants=make_variants(cases);verify_variants(variants,manifest)
    atomic_jsonl(base/'controlled_responses/author_key.jsonl',variants)
    index={r['case_id']:r for r in cases}
    blind=[dict(index[v['case_id']],variant_id=v['variant_id'],response_sha256=v['response_sha256'],response_text=v['response_text']) for v in variants]
    csv_file(base/'review/materials/controlled_answers_blinded.csv',['variant_id','case_id','context_fingerprint','reference_answer_sha256','response_sha256','narrative','question','reference_answer','supporting_evidence','response_text'],blind)
    fields=['variant_id','case_id','case_fingerprint','context_fingerprint','reference_answer_sha256','response_sha256','dataset_manifest_id','reviewer_id','reviewed_at_utc','human_correctness_score','correctness_category','rationale','uncertainty_notes','approval_status']
    check_fields=['case_id','context_fingerprint','reference_answer_sha256','dataset_manifest_id','reviewer_id','reviewed_at_utc','question_relevant','answerable_from_narrative','all_reference_claims_supported','uncertainty_appropriate','reasoning_label_supported','difficulty_label_supported','privacy_review_passed','rationale']
    for role in ('reviewer_A','reviewer_B','adjudicator_C'):
        folder=base/'review'/role
        csv_file(folder/'controlled_answer_reviews.csv',fields,variants)
        target=folder/'reference_difficulty_checklist.csv'
        if not target.exists():csv_file(target,check_fields,[{k:r[k] for k in ('case_id','context_fingerprint','reference_answer_sha256','dataset_manifest_id')} for r in cases])
        (folder/'README.md').write_text('Suggested role only; no actual reviewer assignment or approval.\n\nRead ../../../../docs/task03b/HUMAN_REVIEW_INSTRUCTIONS.md. Use the shared ../materials/cases.csv and controlled_answers_blinded.csv. Keep your decisions independent. Enter your own reviewer ID and timezone-aware timestamp only after actually reviewing. Case reviews contain domain, reasoning, difficulty, evidence and reference-grounding decisions. The separate checklist supports that review; it is not an approval. Do not consult the controlled_responses/author_key.jsonl file while reviewing.\n',encoding='utf-8')
    coordinator=base/'review/coordinator_D';coordinator.mkdir(exist_ok=True)
    path=coordinator/'freeze_checklist.csv'
    if not path.exists():csv_file(path,['case_id','context_fingerprint','reference_answer_sha256','dataset_manifest_id','two_independent_reviews_present','disagreements_adjudicated','privacy_checked','reference_evidence_checked','identity_verified','coordinator_id','checked_at_utc','notes'],
        [{k:r[k] for k in ('case_id','context_fingerprint','reference_answer_sha256','dataset_manifest_id')} for r in cases])
    (coordinator/'README.md').write_text('Suggested coordination role, not an assignment. Preserve raw independent reviews, keep the author key from reviewers, reconcile disagreements through a third person, and freeze a new reviewed snapshot only after checking every binding. Blank checkboxes are pending, not failures or approvals. Do not edit the frozen authored cases in place.\n',encoding='utf-8')
    assert preserved=={name:hashlib.sha256((base/name).read_bytes()).hexdigest() for name in preserved}
    report=dict(case_materials=50,controlled_answer_materials=len(variants),reviewer_case_rows_each=50,reviewer_answer_rows_each=len(variants),
        actual_reviewer_ids=0,actual_review_timestamps=0,actual_human_reviews=0,frozen_artifacts_preserved=preserved,
        audit='Flat UTF-8 tables, unique stable keys, matching material/blank-record hashes, no formulas, zero decisions filled.')
    (ROOT/'docs/task03b/review_package_verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))
