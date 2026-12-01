"""Exactly authorized Stage A on DAU, with authoritative server admission.

No Stage B/larger or alternate-origin command. Unknown quota is not unlimited;
an institutional rejection or unknown POST outcome stops new dispatch.
"""
import argparse
from copy import deepcopy
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import sys
import time
import httpx
from .common import ROOT,ContractError,strict_loads,read_jsonl,atomic_jsonl,utc_now
from .identity import fingerprint
from .sheshnag import Client,Configuration,BASE_URL,encode_rows
from .sheshnag_cli import settings,timestamp
from .sheshnag_experiment import Experiment,REVISION
from .sheshnag_budget import request_tokens
from . import run_models,run_judge

APPROVED='bc47b921607c6d0b8787365df513381441a47842b1d819acf50b45e3ab8deaed'
SCHEMA='jbp-sheshnag-stage-v1'
STATE=ROOT/'.local-tmp/task12br'


def owner_check(manifest,receipt):
    if manifest.get('config_sha256')!=APPROVED or fingerprint(manifest['configuration'])!=APPROVED:
        raise ContractError('Only the exact owner-approved Stage A manifest is supported')
    required=dict(nominal_success_cap=30,case_cap=15,candidate_cap=15,judge_cap=15,
        semantic_cap=15,merged_cap=15,upstream_attempt_cap=90,estimated_token_cap=344208,
        application_retries=0,financial_charge_cap=0)
    if receipt.get('config_sha256')!=APPROVED or receipt.get('owner_authorized') is not True or any(type(receipt.get(k)) is not int or receipt[k]!=v for k,v in required.items()):
        raise ContractError('Exact current owner scope and zero-cost cap required')
    return True


def make_runtime_plan(manifest,cases,catalogue):
    original=manifest['configuration']
    if original.get('response_format')!=run_judge.RESPONSE_FORMAT:
        raise ContractError('Approved strict judge schema changed')
    if fingerprint(cases)!=original['cases_sha256'] or fingerprint(catalogue)!=original['provider_context']['catalogue_sha256']:
        raise ContractError('Approved case/catalogue identity changed')
    config=deepcopy(original)
    config.update(schema=SCHEMA,approved_manifest_sha256=APPROVED,
        case_content_sha256=fingerprint(cases),embedding_revision=REVISION,
        prompt_hashes=dict(candidate=fingerprint([run_models.SYSTEM_PROMPT,run_models.USER_TEMPLATE]),
            judge=fingerprint([run_judge.SYSTEM_PROMPT,run_judge.USER_TEMPLATE,run_judge.RESPONSE_FORMAT])))
    config.pop('execution_authorized',None);config.pop('execution_dispatch_supported',None)
    if config['judge_prompt_sha256']!=fingerprint([run_judge.SYSTEM_PROMPT,run_judge.USER_TEMPLATE]):
        raise ContractError('Approved judge prompt changed')
    return dict(configuration=config,config_sha256=fingerprint(config),catalogue=catalogue,
        counts=dict(candidates=15,judges=15,semantic_comparisons=15,reference_generations=0,
                    provider_completions=30,merged_records=15))


def bind_runtime_plan(planned,path=None):
    path=Path(path) if path is not None else STATE/'runtime_plan.json'
    if path.exists():
        saved=strict_loads(path.read_text())
        if saved.get('config_sha256')!=fingerprint(saved['configuration']) or saved.get('config_sha256')!=planned['config_sha256']:
            raise ContractError('Owner Stage A already bound to another runtime; do not repeat completed work')
        return
    atomic_jsonl(path,[planned])


class StageA(Experiment):
    def groups(self,groups,*,candidate=False):
        if len(groups)!=1:raise ContractError('One approved model per role required')
        jobs,wire=groups[0]
        if len(wire)!=self.plan['counts']['candidates']:raise ContractError('Exact stage matrix required')
        if candidate and fingerprint(wire)!=self.config['candidate_wire_sha256']:
            raise ContractError('Approved candidate payload changed')
        budget=self.config['resource_budget']['candidate_group_tokens' if candidate else 'judge_group_tokens']
        if sum(request_tokens(row['body']) for row in wire)>budget:
            raise ContractError('Actual full-stage wire exceeds approved reservation; no further submission')
        return [(jobs[i:i+6],wire[i:i+6]) for i in range(0,len(jobs),6)]

    def candidates(self):return self.groups(super().candidates(),candidate=True)
    def judges(self,candidates):return self.groups(super().judges(candidates))

    def stage(self,name,jobs,wire,authorized,poll):
        journal=self.directory/'measurement_windows.jsonl'
        events=read_jsonl(journal)[0] if journal.exists() else []
        checkpoint=self.directory/(name+'.batch.json')
        prior=strict_loads(checkpoint.read_text()) if checkpoint.exists() else {}
        event=dict(stage=name,started_at=utc_now(),cached_reconciled=prior.get('state')=='RECONCILED',
                   planned_requests=len(wire),input_bytes=len(encode_rows(wire)))
        events.append(event);atomic_jsonl(journal,events);started=time.monotonic()
        try:
            result=super().stage(name,jobs,wire,authorized,poll)
            event.update(status='RECONCILED',successful=len(result));return result
        except BaseException as exc:
            event.update(status='STOPPED_CHECKPOINT_PRESERVED',error_type=type(exc).__name__);raise
        finally:
            event.update(finished_at=utc_now(),active_window_seconds=time.monotonic()-started)
            atomic_jsonl(journal,events)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','execute','resume'])
    parser.add_argument('--campus',action='store_true')
    parser.add_argument('--poll-seconds',type=int,default=45)
    args=parser.parse_args(argv)
    manifest=strict_loads((ROOT/'docs/task12b/STAGE_A_MANIFEST.json').read_text())
    receipt_path=ROOT/'.local-tmp/task12b/authorizations'/f'{APPROVED}.owner.json'
    owner_check(manifest,strict_loads(receipt_path.read_text()))
    rows,bad=read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')
    if bad:raise ContractError('Invalid authored dataset')
    from .dataset.manifest import verify_manifest,verify_membership
    dataset=strict_loads((ROOT/'benchmarks/authored_v1/dataset_manifest.json').read_text());verify_manifest(dataset)
    by_id={row['case_id']:row for row in rows};cases=[by_id[cid] for cid in manifest['configuration']['case_ids']]
    for case in cases:verify_membership(case,dataset)
    cfg=settings();client=None
    STATE.mkdir(parents=True,exist_ok=True)
    try:
        if args.command=='prepare':catalogue=strict_loads((STATE/'catalogue.json').read_text())['catalogue']
        else:
            if not args.campus:raise ContractError('Current authorized DAU campus access is required')
            client=Client(Configuration(cfg['api_key'],cfg['base_url']),allow_network=True)
            catalogue=client.models()
            atomic_jsonl(STATE/'catalogue.json',[dict(observed_at=utc_now(),authenticated=True,catalogue=catalogue)])
            with httpx.Client(timeout=20,follow_redirects=False,trust_env=False) as public:
                capacity=public.get(BASE_URL+'/pool/capacity');capacity.raise_for_status();capacity=capacity.json()
                usage=public.get('https://sheshnag.dau.ac.in/docs/using-sheshnag/');usage.raise_for_status()
                homepage=public.get('https://sheshnag.dau.ac.in/');homepage.raise_for_status()
            if abs(datetime.now(timezone.utc).timestamp()-capacity.get('as_of',0))>180:
                raise ContractError('Fresh public worker capacity required')
            if not any(m.get('id')=='llama3-2-3b-q4km' for m in capacity.get('models_servable',[])):
                raise ContractError('Approved model is not currently servable')
            if 'personal API key' not in usage.text or 'No credit card' not in homepage.text or 'not a cloud bill' not in homepage.text:
                raise ContractError('Published ordinary-use/zero-cloud-bill basis changed; retain block')
            atomic_jsonl(STATE/'dispatch_policy_review.json',[dict(observed_at=utc_now(),owner_manifest=APPROVED,
                authenticated_catalogue=True,capacity=capacity,quota_balance='UNKNOWN_SERVER_ENFORCED',
                basis='Documented ordinary personal-key batch submission within exact bounded owner scope. Numerical quota/admin attestation is not a documented API prerequisite. Server validator/scheduler remain authoritative.',
                batch_admission='Submit only original 6/6/3 chunks per role. Any server rejection/unknown outcome stops; no automatic retry or re-chunking.',
                paid_service_authorized=False,application_retries=0)])
        planned=make_runtime_plan(manifest,cases,catalogue)
        directory=STATE/'runs'/planned['config_sha256']
        bind_runtime_plan(planned)
        print(json.dumps(dict(status='EXACT_STAGE_A_READY',owner_manifest=APPROVED,
            runtime_sha256=planned['config_sha256'],counts=planned['counts'],quota='UNKNOWN_SERVER_ENFORCED'),indent=2),flush=True)
        if args.command=='prepare':return 0
        def authorized():
            owner_check(manifest,strict_loads(receipt_path.read_text()))
            reserved=0
            for checkpoint in directory.glob('*.batch.json'):
                wire=checkpoint.with_name(checkpoint.name.replace('.batch.json','.input.jsonl'))
                reserved+=len(read_jsonl(wire)[0])
            if reserved>30 or reserved*3>90:raise ContractError('Aggregate owner workload cap exceeded')
            return True
        os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
        os.environ.setdefault('HF_HUB_CACHE',str(ROOT/'.cache/huggingface/hub'))
        from deployment.preflight import inspect
        if not inspect()['embedding']['pinned_files_present']:raise ContractError('Existing pinned local embedding files required; no downloads')
        from backend.execution import SingleWriter
        with SingleWriter(STATE/'stage_a_execution.lock').acquire():
            run=StageA(client,directory,planned,cases)
            started=time.monotonic();result=run.run(authorized=authorized,poll=dict(timeout=args.poll_seconds,interval=15))
            before=time.monotonic();registered=run.register(cfg['backend_state'])
            atomic_jsonl(directory/'final_window.json',[dict(completed_at=utc_now(),active_final_process_seconds=time.monotonic()-started,registration_seconds=time.monotonic()-before)])
        print(json.dumps(dict(status='ACTUAL_STAGE_A_COMPLETED',**result,dashboard_experiment_id=registered),indent=2),flush=True)
    finally:
        if client is not None:client.close()
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as exc:
        print('STOPPED: '+(str(exc) if isinstance(exc,ContractError) else type(exc).__name__),file=sys.stderr)
        raise SystemExit(2)
