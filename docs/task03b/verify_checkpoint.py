"""Reconcile actual saved TASK03B evidence without repeating downloads or inference."""
from collections import Counter
import csv,hashlib,inspect,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from Scripts.common import read_jsonl,atomic_jsonl
from Scripts.dataset.manifest import freeze,verify_manifest,verify_membership,partition
from Scripts.dataset.privacy import screen
from Scripts.review_challenges import verify_variants


if __name__=='__main__':
    base=ROOT/'benchmarks/authored_v1';cases,rejects=read_jsonl(base/'cases.jsonl');assert not rejects and len(cases)==50
    manifest=read_jsonl(base/'dataset_manifest.json')[0][0];verify_manifest(manifest)
    for case in cases:verify_membership(case,manifest)
    core=manifest['core']
    rebuilt=freeze(cases,dict(dataset=core['dataset'],revision=core['dataset_revision']),core['sampling'],core['preprocessing'])
    assert rebuilt['dataset_manifest_id']==manifest['dataset_manifest_id']
    variants=read_jsonl(base/'controlled_responses/author_key.jsonl')[0];verify_variants(variants,manifest)
    assert all(not r['labels_validated'] and r['reference_validation_status']=='DRAFT_UNVERIFIED' for r in cases)
    assert all(not screen(r['narrative'])['exclusion_reasons'] for r in cases)
    blanks=[]
    for path in (base/'review').rglob('*.csv'):
        with path.open(encoding='utf-8',newline='') as stream:
            reader=csv.DictReader(stream);rows=list(reader)
            assert len(reader.fieldnames)==len(set(reader.fieldnames)) and all(None not in r for r in rows)
            if 'reviewer_id' in reader.fieldnames:
                assert all(not r.get('reviewer_id') and not r.get('reviewed_at_utc') and not r.get('approval_status') for r in rows)
                blanks.append(dict(path=path.relative_to(ROOT).as_posix(),rows=len(rows),reviewers=0))
    public=json.loads((ROOT/'docs/task03b/public_metadata.json').read_text())['sources']['embedding']['metadata']
    snapshot=ROOT/'.cache/huggingface/hub/models--sentence-transformers--all-mpnet-base-v2/snapshots'/public['sha']
    files=[]
    for path in sorted(p for p in snapshot.rglob('*') if p.is_file()):
        record=dict(path=path.relative_to(snapshot).as_posix(),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        expected=next(r for r in public['siblings'] if r['rfilename']==record['path'])
        assert record['bytes']==expected['size']
        if expected.get('lfs'):assert record['sha256']==expected['lfs']['sha256']
        files.append(record)
    from groq.resources.chat.completions import Completions
    signature=inspect.signature(Completions.create)
    result=dict(cases=50,matched_families=len({r['source_group_id'] for r in cases}),manifest_id=manifest['dataset_manifest_id'],
        manifest_rebuilt_from_current_cases='PASS',domains=dict(Counter(r['domain'] for r in cases)),themes=dict(Counter(r['scenario_theme'] for r in cases)),
        proposed_reasoning=dict(Counter(r['proposed_reasoning_type'] for r in cases)),proposed_difficulty=dict(Counter(str(r['proposed_question_difficulty']) for r in cases)),
        variants=len(variants),variant_cases=len({r['case_id'] for r in variants}),variant_categories=dict(Counter(v['variant_category'] for v in variants)),
        actual_human_reviews=0,blank_review_files=blanks,embedding_revision=public['sha'],embedding_files=files,
        downloaded_file_payload_bytes=sum(r['bytes'] for r in files),download_transport_bytes=None,
        download_measurement='Current cached selected-file payload sizes, not observed network transfer or progress-bar speed.',
        groq_sdk_create_parameters=list(signature.parameters),source_policy_status=json.loads((ROOT/'config/dataset/source_policy.json').read_text())['status'],
        checkpoints={'authored_drafts':'COMPLETED_AND_MECHANICALLY_VERIFIED_HUMAN_REVIEW_PENDING',
          'controlled_variants':'COMPLETED_AND_MECHANICALLY_VERIFIED_HUMAN_REVIEW_PENDING','actual_embedding':'COMPLETED_AND_VERIFIED_SAVED_RUNTIME_RECEIPT',
          'mocked_workflow':'COMPLETED_AND_VERIFIED_SAVED_ARTIFACTS','source_fixes':'IMPLEMENTED_REGRESSION_VERIFICATION_IN_PROGRESS',
          'live_readiness':'BLOCKED_HUMAN_REVIEWS_CREDENTIALS_ACCOUNT_AND_OWNER_RUN_AUTHORIZATION','final_reports_and_archive':'IN_PROGRESS'})
    (ROOT/'docs/task03b/checkpoint_verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('blank_review_files','embedding_files','groq_sdk_create_parameters','checkpoints')},indent=2))
