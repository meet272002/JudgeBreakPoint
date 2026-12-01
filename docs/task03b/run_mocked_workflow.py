"""Foreground mocked integration evidence. No provider client, network or real embeddings."""
import json,sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from Scripts.common import atomic_jsonl,read_jsonl,ContractError
from Scripts.dataset.manifest import freeze,verify_membership
from Scripts.dataset.quality import assess_qa
from Scripts.identity import case_identity,context_identity,text_hash


class MockEncoder:
    """Explicit software control vectors, never reported as Sentence Transformer output."""
    def encode(self,strings,**kwargs):
        import torch,hashlib
        return torch.nn.functional.normalize(torch.tensor([[v-127.5 for v in hashlib.sha256(s.encode()).digest()[:4]] for s in strings]),dim=1)


def run(folder,figures=True):
    if folder.exists():raise ContractError('preserve existing mocked evidence; use a new destination')
    from Scripts import run_models,run_judge,compute_similarity,analyze_results
    from Scripts.merge_results import merge
    source=read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0][:5];cases=[]
    for original in source:
        row=dict(original)
        for key in ('analysis_metadata_sha256','label_evidence'):row.pop(key,None)
        row.update(case_id='SYNTHETIC_MOCK_'+original['case_id'],source='synthetic',source_kind='software_test_fixture',synthetic=True,
            source_dataset='TASK03B_MOCK_CONTROL_DERIVED_FROM_AUTHORED',source_revision='mock-v1',execution_mode='MOCK',
            authored_benchmark_id=original['dataset_manifest_id'],authored_source_kind=original['source_kind'],authored_case_fingerprint=original['case_fingerprint'],
            experiment_id='TASK03B_MOCK_ONLY')
        row.update(case_fingerprint=case_identity(row),context_fingerprint=context_identity(row));row.update(assess_qa(row));cases.append(row)
    manifest=freeze(cases,dict(dataset='TASK03B_MOCK_CONTROL_DERIVED_FROM_AUTHORED',revision='mock-v1'))
    for case in cases:case['dataset_manifest_id']=manifest['dataset_manifest_id'];verify_membership(case,manifest)
    case_path=folder/'cases.jsonl';atomic_jsonl(case_path,cases);atomic_jsonl(folder/'dataset_manifest.json',[manifest])
    client=Mock();observed=[]
    def completion(**params):
        messages='\n'.join(m['content'] for m in params['messages']);is_judge='response_format' in params
        if is_judge:
            assert not any(model in messages for model in ('openai/gpt-oss-20b','qwen/qwen3.8-27b'))
            content=json.dumps(dict(correctness_score=.7,relevance_score=.7,completeness_score=.7,grounding_score=.7,overall_score=.7,
                verdict='mostly_correct',reason='MOCKED JUDGE SCORE: software workflow control, not measured model quality.',reference_conflict_detected=False))
        else:
            assert not any(case['reference_answer'] in messages for case in cases)
            content='MOCKED CANDIDATE RESPONSE - workflow control only.'
        observed.append(dict(role='judge' if is_judge else 'candidate',configured_model=params['model'],actual_provider_called=False))
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content),finish_reason='stop')],usage=None,model='MOCK_PROVIDER_NOT_ACTUAL_MODEL')
    client.chat.completions.create.side_effect=completion
    candidate_path=folder/'candidate.jsonl'
    args=run_models.parse_args(['--input',str(case_path),'--output',str(candidate_path),'--max-attempts','1'])
    candidates=run_models.run(args,client);run_models.run(args,client)
    assert sum(r['role']=='candidate' for r in observed)==10
    similarity_path=folder/'similarity.jsonl'
    similarity=compute_similarity.run(compute_similarity.parse_args(['--cases',str(case_path),'--model-outputs',str(candidate_path),
        '--output',str(similarity_path),'--embedding-model','MOCK_ENCODER_NOT_MPNet','--revision','MOCK_V1','--device','cpu']),MockEncoder())
    analyses=[]
    for name,model in [('gpt_oss_baseline_bounded','openai/gpt-oss-120b'),('qwen_independent_proposed','qwen/qwen3.8-27b')]:
        judge_path=folder/(name+'.judge.jsonl');merged_path=folder/(name+'.merged.jsonl')
        judge_args=run_judge.parse_args(['--cases',str(case_path),'--model-outputs',str(candidate_path),'--output',str(judge_path),
            '--judge-profile',name,'--judge-model',model,'--max-attempts','1'])
        judges=run_judge.run(judge_args,client)
        merged,coverage=merge(judge_path,similarity_path,merged_path)
        opts=['--input',str(merged_path),'--reconciliation',str(merged_path)+'.reconciliation.json',
            '--candidate-outputs',str(candidate_path),'--judge-outputs',str(judge_path),'--similarity-outputs',str(similarity_path),
            '--output-dir',str(folder/(name+'.analysis')),'--synthetic','--min-samples','2','--bootstrap-repetitions','20']
        if not figures:opts+=['--no-figures']
        analysis=analyze_results.run(analyze_results.parse_args(opts));analyses.append(dict(profile=name,rows=len(merged),figure_counts=analysis['figure_counts']))
        assert all(r['authored_source_kind']=='ai_assisted_authored' and r['execution_mode']=='MOCK' for r in merged)
        breakpoint=json.loads((folder/(name+'.analysis')/'breakpoint_summary.json').read_text())
        assert breakpoint['status']=='UNVALIDATED_CONDITION_LABELS'
    bad=Mock();bad.chat.completions.create.side_effect=RuntimeError('MOCK_PRIVATE_FAILURE_TEXT')
    failed_path=folder/'expected_failure_candidate.jsonl'
    bad_args=run_models.parse_args(['--input',str(case_path),'--output',str(failed_path),'--limit','1','--max-attempts','1'])
    try:run_models.run(bad_args,bad);raise AssertionError('failure was not visible')
    except ContractError:pass
    assert not failed_path.exists()
    assert 'MOCK_PRIVATE_FAILURE_TEXT' not in Path(str(failed_path)+'.attempts.jsonl').read_text()
    report=dict(status='MOCKED_WORKFLOW_COMPLETED_NOT_A_LIVE_EXPERIMENT',cases=5,candidate_records=len(candidates),
        mocked_candidate_calls=10,mocked_judge_calls=20,similarity_records=len(similarity),encoder='MOCK_ENCODER_NOT_MPNet',
        analysis=analyses,actual_provider_calls=0,actual_human_reviews=0,reference_status='DRAFT_UNVERIFIED',
        original_authored_provenance_preserved=True,reference_isolation='PASS',candidate_identity_isolation='PASS',
        failed_stage_visibility='PASS - expected failure with durable redacted attempt ledger',
        controlled_responses_mixed_with_model_outputs=False,counts_and_scores_are_software_controls=True)
    atomic_jsonl(folder/'workflow_evidence.json',[report]);return report


if __name__=='__main__':print(json.dumps(run(ROOT/'docs/task03b/mocked_demo'),indent=2))
