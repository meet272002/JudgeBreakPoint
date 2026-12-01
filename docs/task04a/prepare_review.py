"""Prepare five draft review inputs. No human decisions or accepted experiment artifacts."""
import csv,json,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from Scripts.common import atomic_jsonl,read_jsonl,utc_now,ContractError
from Scripts.dataset.manifest import freeze,verify_membership
from Scripts.dataset.annotation import export_template,REVIEW_FIELDS
from Scripts.dataset.privacy import screen
from Scripts.identity import fingerprint

IDS=['AUTHORED_V1_F03_A','AUTHORED_V1_F07_B','AUTHORED_V1_F05_B','AUTHORED_V1_F19_B','AUTHORED_V1_F18_B']
REASONS=['Explicit network/power rule supports a causal explanation without external facts.',
 'Net-pay comparison requires arithmetic and applying the updated stated priority.',
 'Updated attendance must be checked against both capacities and the no-splitting constraint.',
 'Deadline priority reverses the cheaper printer choice; costs and completion times are explicit.',
 'A newer explicit exception overrides the regular opening policy; evidence authority is stated.']


def write_csv(path,fields,rows):
    with path.open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(rows)


if __name__=='__main__':
    folder=ROOT/'docs/task04a/review_package'
    if folder.exists():raise ContractError('preserve the existing review packet; create a new version for corrections')
    all_cases,rejects=read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl');assert not rejects and len(all_cases)==50
    parent=read_jsonl(ROOT/'benchmarks/authored_v1/dataset_manifest.json')[0][0]
    index={r['case_id']:r for r in all_cases};selected=[dict(index[cid]) for cid in IDS]
    for row in selected:verify_membership(row,parent);assert not screen(row['narrative'])['exclusion_reasons']
    # This fixes the exact content reviewers see; it is not an accepted live dataset.
    manifest=freeze(selected,dict(dataset='JBP_AI_ASSISTED_AUTHORED_V1',revision='authored-draft-v1'),
        dict(purpose='FIVE_CASE_DRAFT_REVIEW_BINDINGS_ONLY',parent_manifest_id=parent['dataset_manifest_id'],selected_before_live_scores=True))
    manifest.update(review_status='DRAFT_REVIEW_BINDINGS_ONLY_NOT_ACCEPTED_SMOKE_BENCHMARK',
        usage_status='PENDING_OWNER_EXTERNAL_PROCESSING_AUTHORIZATION',actual_review_count=0)
    for row in selected:
        row.update(dataset_manifest_id=manifest['dataset_manifest_id'])
    atomic_jsonl(folder/'selected_drafts.jsonl',selected)
    atomic_jsonl(folder/'review_content_manifest.json',[manifest])
    selection=dict(selected_at_utc=utc_now(),case_ids=IDS,reasons=dict(zip(IDS,REASONS)),
        source_artifact_sha256=hashlib.sha256((ROOT/'benchmarks/authored_v1/cases.jsonl').read_bytes()).hexdigest(),
        parent_manifest_id=parent['dataset_manifest_id'],draft_review_manifest_id=manifest['dataset_manifest_id'],
        selection_before_any_live_scores=True,live_calls_so_far=0,actual_human_reviews=0,
        original_partitions_preserved={r['case_id']:r['dataset_partition'] for r in selected})
    atomic_jsonl(ROOT/'docs/task04a/selection_record.json',[selection])
    fields=list(REVIEW_FIELDS)+['question_answerable','reference_complete','unsupported_claims_present','proposed_difficulty_reasonable',
        'safe_for_external_api','decision','suggested_question_correction','suggested_reference_correction','correction_rationale']
    for role in ('reviewer_A','reviewer_B','adjudication'):
        path=folder/(role+'.csv');export_template(selected,manifest,path)
        with path.open(encoding='utf-8',newline='') as stream:rows=list(csv.DictReader(stream))
        write_csv(path,fields,rows)
    checklist_fields=['case_id','context_fingerprint','reference_answer_sha256','dataset_manifest_id','reviewer_id','reviewed_at_utc',
        'question_answerable','reference_grounded','reference_complete','unsupported_claims_present','safe_for_external_api','corrections','rationale']
    identity_rows=[{k:r[k] for k in ('case_id','context_fingerprint','reference_answer_sha256','dataset_manifest_id')} for r in selected]
    write_csv(folder/'reference_quality_checklist.csv',checklist_fields,identity_rows)
    write_csv(folder/'difficulty_reasoning_checklist.csv',['case_id','context_fingerprint','reference_answer_sha256','dataset_manifest_id','reviewer_id','reviewed_at_utc',
        'necessary_inference_steps_checked','reasoning_type_reasonable','difficulty_reasonable','suggested_reasoning_type','suggested_difficulty','rationale'],identity_rows)
    sections=['# Five-case smoke review packet\n\nAI-assisted authored drafts. No independent human review has occurred. No live model scores exist. Do not treat the proposals as answers you must agree with.\n\nRead REVIEW_INSTRUCTIONS.md, then independently complete your own reviewer CSV. IDs/timestamps/decisions are blank. The content manifest only binds these draft inputs; it is not an accepted live benchmark.']
    for row,reason in zip(selected,REASONS):
        sections.append(f"## {row['case_id']}\n\nDomain: {row['domain']}. Original partition: {row['dataset_partition']}. Proposed reasoning: {row['proposed_reasoning_type']}. Proposed difficulty: {row['proposed_question_difficulty']} (unvalidated).\n\n**Narrative**\n\n{row['narrative']}\n\n**Question:** {row['question']}\n\n**Proposed reference:** {row['reference_answer']}\n\n**Supporting evidence**\n\n"+'\n'.join('- '+s for s in row['supporting_evidence'])+'\n\n**Proposed necessary steps**\n\n'+'\n'.join('- '+s for s in row['necessary_inference_steps'])+f'\n\nSelection reason: {reason}\n\nReview: Is it answerable? Is every reference claim supported and complete? Are there unsupported claims? Are the reasoning/difficulty proposals reasonable? Is external processing safe? Accept, revise or reject, with your own correction and rationale.\n')
    (folder/'FIVE_CASE_REVIEW.md').write_text('\n\n'.join(sections),encoding='utf-8')
    instructions='''# Five-case review instructions

1. Open FIVE_CASE_REVIEW.md. Reviewer A and B independently work on their own CSV. These labels are suggested roles, not assigned people. Do not consult the other reviewer.
2. Enter your own pseudonymous reviewer_id and timezone-aware reviewed_at_utc only after reviewing. Example timestamp format is YYYY-MM-DDTHH:MM:SS+05:30; do not copy a placeholder date or another person's identity.
3. For each case, independently read the narrative, answer the question and check the proposed reference against all stated facts. Use YES/NO/UNCERTAIN for added questions; decision is ACCEPT/REVISE/REJECT. Keep corrections in the correction columns and explain the reason.
4. Complete the existing machine-readable fields: suitability SUITABLE/POSSIBLY_SUITABLE/UNSUITABLE/HUMAN_REVIEW_REQUIRED; privacy_review_status APPROVED/REJECTED/NEEDS_REVIEW; domain from the existing domain-v1 taxonomy; primary_reasoning_type from reasoning-v1; secondary_reasoning_types JSON list or []; difficulty_level integer 1–5 only if defensible; evidence_sufficiency SUFFICIENT/INSUFFICIENT/UNCERTAIN; grounding_status SUPPORTED/UNSUPPORTED/UNCERTAIN; approval_status APPROVED/REJECTED/NEEDS_REVIEW. Rationale must cite narrative evidence. Unknown difficulty cannot be forced into approval.
5. ACCEPT requires answerable, grounded, complete, no unsupported claims, safe external processing, defensible labels and consistent approval fields. The two supporting checklists are optional working aids; each actual reviewer must use a separate copy. Blank means missing, never an approval or zero.
6. Do not edit binding IDs/hashes or the original drafts. A narrative/question/reference correction creates a new packet/version and needs fresh reviews. Never approve the old hash while requesting a correction to that content.
7. A third actual reviewer adjudicates disagreements using adjudication.csv, with a distinct ID and rationale. Preserve A/B originals. Do not fill an adjudication record where no adjudication occurred.
8. Save actual completed files privately, for example under B:/MLSE/JudgeBreakPoint/.local-tmp/task04a-reviews/. Return the paths to those files. Do not paste API keys into review records or chat. No review count changes until genuine records are supplied and checked.

After review, the agent will validate identities/timestamps/independence/context/reference/manifest bindings and added decision/correction fields, calculate eligible agreement, and retain only accepted cases in the live selection. No accepted five-case experiment manifest or output directory exists yet. The other 45 drafts remain unreviewed. Content corrections require re-review before freezing or any API request.
'''
    (folder/'REVIEW_INSTRUCTIONS.md').write_text(instructions,encoding='utf-8')
    plan=json.loads((ROOT/'config/experiments/smoke_v1.json').read_text())
    plan.update(experiment_id='TASK04A_SMOKE_V1',protocol='TASK04A_SMOKE_V1',case_ids=IDS,
        cases='.local-tmp/task04a-reviewed/accepted_cases.jsonl',dataset_manifest='.local-tmp/task04a-reviewed/dataset_manifest.json',
        output_dir='experiment_runs/task04a_smoke_v1',usage_authorization='.local-tmp/task04a-approvals/usage.json',
        account_evidence='.local-tmp/task04a-approvals/account.json',owner_approval='.local-tmp/task04a-approvals/run_owner.json',
        status='PROPOSED_NOT_AUTHORIZED_AWAITING_GENUINE_REVIEW')
    from Scripts.experiment_preflight import runtime_contract
    plan['runtime_contract_sha256']=runtime_contract(plan)
    atomic_jsonl(ROOT/'config/experiments/task04a_smoke_v1.json',[plan])
    for file in ('usage_BLANK.json','owner_BLANK.json','account_BLANK.json'):
        (folder/file).write_bytes((ROOT/'config/experiments/approval_templates'/file).read_bytes())
    atomic_jsonl(folder/'account_metadata_permission_BLANK.json',[dict(status='',owner_id='',approved_at_utc='',scope='Non-completion Groq model-list metadata request only; no narratives or completions')])
    print(json.dumps(dict(selected_case_ids=IDS,package=str(folder),actual_human_reviews=0,accepted_cases_frozen=0)))
