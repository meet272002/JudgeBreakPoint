"""Explicit foreground live-run entry point. No execution without all preflight gates."""
import argparse
import os
from pathlib import Path
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent));__package__='Scripts'
from .common import ContractError,atomic_jsonl,entrypoint,project_path,read_jsonl,strict_loads
from .experiment_preflight import inspect


def execute(config_path,execute_requested=False,resume=False):
    report=inspect(config_path,resume=resume)
    if report['status']=='BLOCKED':raise ContractError('preflight BLOCKED; no live execution or output replacement')
    if not execute_requested:return report
    config=strict_loads(Path(config_path).read_text(encoding='utf-8'))
    from .identity import fingerprint
    if fingerprint(config)!=report['config_sha256']:raise ContractError('configuration changed during preflight')
    if config.get('protocol')=='TASK04B_EXPANDED_V1':
        from .run_expanded import execute_expanded
        return execute_expanded(config,report,resume)
    output=project_path(config['output_dir'])
    if not resume:output.mkdir(parents=True,exist_ok=False)
    from .experiment_preflight import file_sha
    context=dict(config_sha256=report['config_sha256'],cases_sha256=file_sha(project_path(config['cases'])),manifest_sha256=file_sha(project_path(config['dataset_manifest'])))
    if resume:
        if strict_loads((output/'run_context.json').read_text(encoding='utf-8'))!=context:raise ContractError('changed inputs cannot resume this run')
    else:
        atomic_jsonl(output/'run_context.json',[context]);atomic_jsonl(output/'preflight.json',[report])
    rows,rejects=read_jsonl(project_path(config['cases']))
    by_id={r['case_id']:r for r in rows};selected=[]
    for cid in config['case_ids']:
        row=dict(by_id[cid]);row.pop('analysis_metadata_sha256',None)
        from .exploratory import SCIENTIFIC
        row.update(execution_mode='LIVE',experiment_mode=config.get('experiment_mode',SCIENTIFIC),experiment_id=config['experiment_id'])
        if row['experiment_mode']=='EXPLORATORY_UNREVIEWED':row['human_correctness_labels']='UNAVAILABLE'
        selected.append(row)
    case_path=output/'selected_cases.jsonl' if config.get('experiment_mode')=='EXPLORATORY_UNREVIEWED' else output/'selected_reviewed_cases.jsonl'
    if resume and case_path.exists():
        existing,rejects=read_jsonl(case_path)
        if rejects or existing!=selected:raise ContractError('staged reviewed cases changed; preserve run')
    else:atomic_jsonl(case_path,selected)
    if resume:
        completed=[]
        for name in config['judge_profiles']:
            path=output/(name+'.analysis')/'manifest.json'
            if path.exists():
                prior=strict_loads(path.read_text(encoding='utf-8'))
                if prior.get('status')=='COMPLETED':
                    if not all(file_sha(info['path'])==info['sha256'] for info in prior['input_artifacts'].values()):
                        raise ContractError('completed analysis inputs changed; preserve run for inspection')
                    completed.append(name)
        if len(completed)==len(config['judge_profiles']):return dict(status='COMPLETED_EXISTING_RUN',execution_mode='LIVE',output_dir=str(output),new_provider_attempts=0)
    from . import run_models,run_judge,compute_similarity,analyze_results
    from .merge_results import merge
    from .provider_capabilities import judge_profile
    from types import SimpleNamespace
    common=dict(overwrite=False,allow_replace=False,limit=None,timeout=config['timeout_seconds'],max_attempts=config['max_attempts'])
    from .api import get_client
    from .attempt_budget import BudgetedClient
    client=BudgetedClient(get_client(config['timeout_seconds'],require_private=True) if config.get('experiment_mode')=='EXPLORATORY_UNREVIEWED' else get_client(config['timeout_seconds']),output/'provider_attempts.jsonl',report['config_sha256'],
        config['provider_attempt_budget'],config['max_attempts'])
    candidate_path=output/'candidate.jsonl'
    run_models.run(SimpleNamespace(input=case_path,output=candidate_path,models=config['candidate_aliases'],**common),client)
    judge_paths=[]
    for name in config['judge_profiles']:
        model,_=judge_profile(name);path=output/(name+'.judge.jsonl')
        run_judge.run(SimpleNamespace(cases=case_path,model_outputs=candidate_path,output=path,judge_model=model,judge_profile=name,**common),client)
        judge_paths.append((name,path))
    os.environ['HF_HUB_CACHE']=str(project_path(config['embedding_cache']))
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    similarity_path=output/'similarity.jsonl'
    compute_similarity.run(SimpleNamespace(cases=case_path,model_outputs=candidate_path,output=similarity_path,
        embedding_model=config['embedding_model'],revision=config['embedding_revision'],batch_size=8,device='cpu',**common))
    for name,judge_path in judge_paths:
        if resume and name in completed:continue
        merged=output/(name+'.merged.jsonl');merge(judge_path,similarity_path,merged)
        analysis_path=output/(name+'.analysis')
        options=['--input',str(merged),'--reconciliation',str(merged)+'.reconciliation.json',
            '--candidate-outputs',str(candidate_path),'--judge-outputs',str(judge_path),'--similarity-outputs',str(similarity_path),
            '--output-dir',str(analysis_path)]
        if resume and analysis_path.exists():options+=['--overwrite','--allow-replace']
        analyze_results.run(analyze_results.parse_args(options))
    return dict(status='COMPLETED',execution_mode='LIVE',experiment_mode=config.get('experiment_mode','SCIENTIFIC_VALIDATION'),output_dir=str(output))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True)
    p.add_argument('--execute',action='store_true',help='Request execution; all documented approvals and preflight gates still apply.')
    p.add_argument('--resume',action='store_true',help='Resume matching immutable run inputs with its existing attempt budget and success cache.')
    args=p.parse_args();print(execute(args.config,args.execute,args.resume))


if __name__=='__main__':sys.exit(entrypoint(main))
