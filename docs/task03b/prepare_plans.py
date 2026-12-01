"""Write proposed plans and blank decision schemas, never permissions or approvals."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from Scripts.common import atomic_jsonl,read_jsonl
from Scripts.experiment_preflight import completion_budget


if __name__=='__main__':
    cases=read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0]
    folder=ROOT/'config/experiments';folder.mkdir(exist_ok=True)
    plans=[]
    for name,count,judges in [('smoke_v1',5,['gpt_oss_baseline_bounded']),('pilot_v1',50,['gpt_oss_baseline_bounded','qwen_independent_proposed'])]:
        plan=dict(experiment_id='TASK03B_PROPOSED_'+name,experiment_kind='ordinary_candidate_generation',
            cases='benchmarks/authored_v1/cases.jsonl',dataset_manifest='benchmarks/authored_v1/dataset_manifest.json',
            case_ids=[r['case_id'] for r in cases[:count]],candidate_aliases=['gpt_oss_20b','qwen_3_8_27b'],judge_profiles=judges,
            reference_generation_required=False,controlled_variant_count=0,judge_repeats=1,max_attempts=2,timeout_seconds=60,
            completion_budget=20 if count==5 else 300,provider_attempt_budget=40 if count==5 else 600,
            embedding_model='sentence-transformers/all-mpnet-base-v2',embedding_revision='e8c3b32edf5434bc2275fc9bab85f82640a19130',
            embedding_weights_sha256='78c0197b6159d92658e319bc1d72e4c73a9a03dd03815e70e555c5ef05615658',
            embedding_cache='.cache/huggingface/hub',embedding_readiness='docs/task03b/environment_readiness.json',output_dir='experiment_runs/'+name,
            usage_authorization='.local-tmp/task03b-approvals/usage.json',account_evidence='.local-tmp/task03b-approvals/account.json',
            owner_approval='.local-tmp/task03b-approvals/'+name+'_owner.json',status='PROPOSED_NOT_AUTHORIZED')
        atomic_jsonl(folder/(name+'.json'),[plan]);plans.append(dict(name=name,**completion_budget(plan)))
    atomic_jsonl(ROOT/'docs/task03b/planned_completion_counts.jsonl',plans)
    templates=ROOT/'config/experiments/approval_templates';templates.mkdir(exist_ok=True)
    blank_usage=dict(status='',dataset_manifest_id='',reviewer_id='',reviewed_at_utc='',basis_reference='',allows_external_api=None)
    blank_owner=dict(status='',config_sha256='',dataset_manifest_id='',owner_id='',approved_at_utc='',max_provider_attempts=None)
    blank_account=dict(source='',checked_at_utc='',active_model_ids=[],quota_evidence_reference='',limits={})
    for name,row in [('usage',blank_usage),('owner',blank_owner),('account',blank_account)]:
        atomic_jsonl(templates/(name+'_BLANK.json'),[row])
    print(json.dumps(plans,indent=2))
