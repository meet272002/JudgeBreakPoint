"""Exact 32-case pilot increment; owner confirmation required before inference."""
import argparse
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import httpx
from .common import ROOT,ContractError,strict_loads,read_jsonl,atomic_jsonl,utc_now,result_contract,serialized
from .identity import fingerprint,candidate_identity,judge_identity,similarity_identity,text_hash
from .sheshnag import Client,Configuration,BASE_URL,encode_rows,validate_jsonl
from .sheshnag_cli import settings
from .sheshnag_budget import estimate_budget
from .sheshnag_stage_a import StageA,SCHEMA,bind_runtime_plan
from .sheshnag_experiment import Experiment,REVISION
from . import run_models,run_judge

STATE=ROOT/'.local-tmp/task12b_stage_b'
DOC=ROOT/'docs/task12b_stage_b'
MODEL='llama3-2-3b-q4km'
EMBEDDING='sentence-transformers/all-mpnet-base-v2'
SOURCES=[ROOT/'.local-tmp/sheshnag/runs/e0c1518f713965fea57239f597bed76f272de4ef94928422f8584ee9b744a59f',
 ROOT/'.local-tmp/sheshnag/runs/08e8275bdf41eacb8198aa4d9ffeb0d0bcd9bf1dffcfbed65fff692e4bdcd46b',
 ROOT/'.local-tmp/task12br/runs/64244cf7a526d1fd1e568b15157e02c5cf17b79d697301d879cc059a7ac18aba']


def records(path):
    rows,bad=read_jsonl(path)
    if bad:raise ContractError('Invalid persisted result/input JSONL')
    return rows


def generation(catalogue,judge=False):
    return dict(model=MODEL,temperature=0,max_tokens=1024 if judge else 512,stream=False,n=1,
        provider_context=dict(provider='SHESHNAG',base_url=BASE_URL,catalogue_sha256=fingerprint(catalogue),execution_kind='LIVE'))


def verify_previous(cases,catalogue,binding,sources=SOURCES):
    """Verify real source completion hashes and exact 18-case cached identities."""
    by_case={c['case_id']:c for c in cases};batch_cache={};lineage=[]
    for source in sources:
        done=strict_loads((source/'completion.json').read_text())
        context=strict_loads((source/'run_context.json').read_text())
        if done.get('status')!='COMPLETED' or done.get('synthetic') is not False or done['config_sha256']!=fingerprint(context['configuration']):
            raise ContractError('Genuine completed immutable source required')
        if any(fingerprint((source/n).read_text())!=sha for n,sha in done['outputs_sha256'].items()):raise ContractError('Prior successful output changed')
        lineage.append(dict(experiment_id='sheshnag_'+context['config_sha256'][:16],completion_sha256=fingerprint(done)))
        for checkpoint in source.glob('*.batch.json'):
            state=strict_loads(checkpoint.read_text())
            if state.get('state')!='RECONCILED':raise ContractError('Source batch must be fully reconciled')
            data=checkpoint.with_name(checkpoint.name.replace('.batch.json','.input.jsonl')).read_bytes()
            response=strict_loads(checkpoint.with_name(checkpoint.stem+'.responses.json').read_text())
            if state['identity']['binding']!=binding or state['identity']['input_sha256']!=hashlib.sha256(data).hexdigest() or fingerprint(response)!=state['responses_sha256']:
                raise ContractError('Source account/input/response identity mismatch')
            batch_cache[state['batch_id']]=({r['custom_id']:r for r in (strict_loads(l) for l in data.decode().splitlines())},response)
    output={kind:[] for kind in ['candidate','judge','similarity','merged']}
    seen=set();evidence=[]
    # The minimal snapshot is a dependency of the expanded smoke, not another case.
    for source in sources[1:]:
        cands=records(source/'candidate.jsonl');judges={r['case_id']:r for r in records(source/'all.judge.jsonl')};sims={r['case_id']:r for r in records(source/'similarity.jsonl')};merged={r['case_id']:r for r in records(source/'all_judges.merged.jsonl')}
        for cand in cands:
            cid=cand['case_id']
            if cid in seen or cid not in by_case:raise ContractError('Duplicate or unknown completed case')
            seen.add(cid);case=by_case[cid];judge=judges[cid];sim=sims[cid]
            identities=[candidate_identity(case,generation(catalogue),run_models.SYSTEM_PROMPT+'\n'+run_models.USER_TEMPLATE,run_models.PROMPT_VERSION),
                judge_identity(case,cand,MODEL,run_judge.SYSTEM_PROMPT+'\n'+run_judge.USER_TEMPLATE,run_judge.JUDGE_PROMPT_VERSION,generation(catalogue,True),run_judge.RESPONSE_FORMAT),
                similarity_identity(case,cand,EMBEDDING,REVISION)]
            for row,identity,kind in zip([cand,judge,sim],identities,['candidate','judge','similarity']):
                result_contract(row,kind)
                if row.get('request_fingerprint')!=identity['request_fingerprint'] or row.get('request_payload')!=identity['request_payload']:
                    raise ContractError('Prior exact model/prompt/answer/reference/configuration is incompatible')
            if cand['candidate_response_sha256']!=text_hash(cand['model_response']):raise ContractError('Candidate answer changed')
            for row,is_judge in [(cand,False),(judge,True)]:
                old_wire,responses=batch_cache[row['batch_id']];fp=row['request_fingerprint'];raw=responses[fp]
                body={k:v for k,v in generation(catalogue,is_judge).items() if k!='provider_context'}
                body['messages']=run_judge.judge_messages(case['narrative'],case['question'],case['reference_answer'],cand['model_response']) if is_judge else run_models.candidate_messages(case['narrative'],case['question'])
                if is_judge:body['response_format']=run_judge.RESPONSE_FORMAT
                expected=dict(custom_id=fp,method='POST',url='/v1/chat/completions',body=body)
                if old_wire.get(fp)!=expected or raw.get('usage')!=row.get('token_usage'):raise ContractError('Prior wire or provider usage changed')
                content=raw['choices'][0]['message']['content']
                if is_judge:
                    rubric=run_judge.validate_result(content)
                    if any(row.get(k)!=v for k,v in rubric.items()):raise ContractError('Prior strict judge result changed')
                elif content!=cand['model_response']:raise ContractError('Prior provider answer mismatch')
            mr=merged[cid]
            if mr['candidate_request_fingerprint']!=cand['request_fingerprint'] or mr['judge_request_fingerprint']!=judge['request_fingerprint'] or mr['similarity_request_fingerprint']!=sim['request_fingerprint']:
                raise ContractError('Prior merged identity mismatch')
            output['candidate'].append(cand);output['judge'].append(judge);output['similarity'].append(sim);output['merged'].append(mr)
            evidence.append(dict(case_id=cid,candidate_request_fingerprint=cand['request_fingerprint'],answer_sha256=cand['candidate_response_sha256'],judge_request_fingerprint=judge['request_fingerprint'],reference_sha256=text_hash(case['reference_answer']),similarity_request_fingerprint=sim['request_fingerprint']))
    if len(seen)!=18:raise ContractError('Exactly 18 compatible completed cases required')
    return output,dict(status='PASS',case_count=18,unique_successes=36,source_lineage=lineage,case_identities=sorted(evidence,key=lambda r:r['case_id']),compatibility_sha256=fingerprint(sorted(evidence,key=lambda r:r['case_id'])))


def prepare(catalogue,binding):
    from .dataset.manifest import verify_manifest,verify_membership
    cases=records(ROOT/'benchmarks/authored_v1/cases.jsonl');dataset=strict_loads((ROOT/'benchmarks/authored_v1/dataset_manifest.json').read_text());verify_manifest(dataset)
    for case in cases:verify_membership(case,dataset)
    if len(cases)!=50:raise ContractError('Frozen 50-case cohort required')
    previous,proof=verify_previous(cases,catalogue,binding)
    completed={r['case_id'] for r in previous['candidate']};remaining=[c for c in sorted(cases,key=lambda c:c['case_id']) if c['case_id'] not in completed]
    if len(remaining)!=32:raise ContractError('Exactly 32 new cases required')
    gen=generation(catalogue);wire=[]
    for case in remaining:
        identity=candidate_identity(case,gen,run_models.SYSTEM_PROMPT+'\n'+run_models.USER_TEMPLATE,run_models.PROMPT_VERSION)
        body={k:v for k,v in gen.items() if k!='provider_context'};body['messages']=run_models.candidate_messages(case['narrative'],case['question'])
        wire.append(dict(custom_id=identity['request_fingerprint'],method='POST',url='/v1/chat/completions',body=body))
    chunks=[wire[i:i+6] for i in range(0,32,6)]
    for chunk in chunks:validate_jsonl(encode_rows(chunk),catalogue,allow_unverified=True)
    budget=estimate_budget(remaining,1,1)
    config=dict(schema='jbp-sheshnag-stage-b-manifest-v1',stage='B_100_CUMULATIVE',case_ids=[c['case_id'] for c in remaining],cases_sha256=fingerprint(remaining),candidate_models=[MODEL],judge_models=[MODEL],candidate_max_tokens=512,judge_max_tokens=1024,provider_context=gen['provider_context'],response_format=run_judge.RESPONSE_FORMAT,embedding_revision=REVISION,experiment_mode='EXPLORATORY_UNREVIEWED',application_retries=0,financial_charge_cap=0,candidate_wire_sha256=fingerprint(wire),judge_prompt_sha256=fingerprint([run_judge.SYSTEM_PROMPT,run_judge.USER_TEMPLATE]),compatible_previous_sha256=proof['compatibility_sha256'],resource_budget=budget,chunk_sizes=[6,6,6,6,6,2],poll_interval_seconds=15,poll_window_seconds=300)
    manifest=dict(configuration=config,config_sha256=fingerprint(config),counts=dict(new_cases=32,new_candidate_generations=32,new_judge_evaluations=32,new_nominal_completions=64,new_semantic_comparisons=32,new_merged_records=32,expected_new_batches=12,cumulative_cases=50,cumulative_successes=100,cumulative_semantic_records=50,cumulative_merged_records=50),candidate_input_bytes=sum(len(encode_rows(c)) for c in chunks),judge_input_bytes='DEPENDS_ON_ACTUAL_CANDIDATE_OUTPUTS',previous=proof,authorization='SEPARATE_EXACT_OWNER_CONFIRMATION_REQUIRED')
    DOC.mkdir(parents=True,exist_ok=True);atomic_jsonl(DOC/'STAGE_B_MANIFEST.json',[manifest])
    atomic_jsonl(STATE/'manifests'/manifest['config_sha256']/'manifest.json',[manifest])
    for i,chunk in enumerate(chunks):atomic_jsonl(STATE/'manifests'/manifest['config_sha256']/f'candidate_{i}.input.jsonl',chunk)
    return manifest,remaining,previous


def owner_check(manifest,receipt):
    if manifest.get('config_sha256')!=fingerprint(manifest['configuration']) or manifest['counts']['new_nominal_completions']!=64:
        raise ContractError('Exact Stage B manifest required')
    required=dict(new_completions=64,new_cases=32,upstream_attempt_cap=192,estimated_token_cap=manifest['configuration']['resource_budget']['reserved_tokens'],application_retries=0,financial_charge_cap=0)
    if receipt.get('config_sha256')!=manifest['config_sha256'] or receipt.get('owner_authorized') is not True or any(type(receipt.get(k)) is not int or receipt[k]!=v for k,v in required.items()):raise ContractError('Explicit owner confirmation of exact Stage B workload required')


def runtime_plan(manifest,cases,catalogue):
    original=manifest['configuration']
    if original['response_format']!=run_judge.RESPONSE_FORMAT or original['judge_prompt_sha256']!=fingerprint([run_judge.SYSTEM_PROMPT,run_judge.USER_TEMPLATE]):raise ContractError('Approved judge prompt/schema changed')
    if fingerprint(cases)!=original['cases_sha256'] or fingerprint(catalogue)!=original['provider_context']['catalogue_sha256']:raise ContractError('Approved case/catalogue changed')
    config=deepcopy(original);config.update(schema=SCHEMA,approved_manifest_sha256=manifest['config_sha256'],case_content_sha256=fingerprint(cases),prompt_hashes=dict(candidate=fingerprint([run_models.SYSTEM_PROMPT,run_models.USER_TEMPLATE]),judge=fingerprint([run_judge.SYSTEM_PROMPT,run_judge.USER_TEMPLATE,run_judge.RESPONSE_FORMAT])))
    return dict(configuration=config,config_sha256=fingerprint(config),catalogue=catalogue,counts=dict(candidates=32,judges=32,semantic_comparisons=32,reference_generations=0,provider_completions=64,merged_records=32))


class MeasuredClient(Client):
    timing_path=None
    def request(self,method,path,**kwargs):
        if self.timing_path is None:return super().request(method,path,**kwargs)
        started=time.monotonic();event=dict(method=method,operation='file_content' if path.endswith('/content') else 'batch_status' if path.startswith('batches/') else path,started_at=utc_now())
        try:
            result=super().request(method,path,**kwargs);event.update(status='PASS',response_bytes=len(result.content));return result
        except BaseException as exc:event.update(status='STOPPED',error_type=type(exc).__name__);raise
        finally:
            event.update(seconds=time.monotonic()-started,finished_at=utc_now());events=records(self.timing_path) if self.timing_path.exists() else [];atomic_jsonl(self.timing_path,events+[event])


class StageB(StageA):
    def run(self,**kwargs):
        if (self.directory/'completion.json').exists():return super().run(**kwargs)
        from . import compute_similarity,merge_results
        original_semantic=compute_similarity.run;original_merge=merge_results.merge
        path=self.directory/'local_phase_timings.jsonl'
        def timed(name,fn):
            def call(*args,**kw):
                started=time.monotonic();event=dict(phase=name,started_at=utc_now())
                try:return fn(*args,**kw)
                finally:
                    event.update(seconds=time.monotonic()-started,finished_at=utc_now());events=records(path) if path.exists() else [];atomic_jsonl(path,events+[event])
            return call
        compute_similarity.run=timed('full_local_semantic_stage',original_semantic);merge_results.merge=timed('merge',original_merge)
        try:return super().run(**kwargs)
        finally:compute_similarity.run=original_semantic;merge_results.merge=original_merge


def compose_cumulative(new_run,previous,cases,state_dir):
    config=deepcopy(new_run.config);config.update(schema='jbp-sheshnag-cumulative-read-only-v1',case_content_sha256=fingerprint(cases),case_ids=[c['case_id'] for c in cases],source_stage_runtime=new_run.plan['config_sha256'],composition_only=True)
    planned=dict(configuration=config,config_sha256=fingerprint(config),catalogue=new_run.plan['catalogue'],counts=dict(candidates=50,judges=50,semantic_comparisons=50,reference_generations=0,provider_completions=100,merged_records=50))
    directory=STATE/'cumulative'/planned['config_sha256'];view=Experiment(SimpleNamespace(mock=False),directory,planned,cases)
    names=dict(candidate='candidate.jsonl',judge='all.judge.jsonl',similarity='similarity.jsonl',merged='all_judges.merged.jsonl')
    for kind,name in names.items():
        rows=previous[kind]+records(new_run.directory/name)
        if len(rows)!=50 or len({r['case_id'] for r in rows})!=50:raise ContractError('Cumulative coverage must be exactly 50 distinct cases')
        atomic_jsonl(directory/name,sorted(rows,key=lambda r:r['case_id']))
    from .analysis.validation import configuration_ids
    from .analysis.statistics import summarize
    merged=records(directory/'all_judges.merged.jsonl');atomic_jsonl(directory/'all_judges.analysis/summary.json',[summarize([dict(r,**configuration_ids(r)) for r in merged],repetitions=20)])
    files=[*names.values(),'all_judges.analysis/summary.json']
    atomic_jsonl(directory/'completion.json',[dict(status='COMPLETED',config_sha256=planned['config_sha256'],counts=planned['counts'],execution_kind='LIVE',provider='SHESHNAG',synthetic=False,composition_only=True,new_inference_calls=0,source_stage_runtime=new_run.plan['config_sha256'],outputs_sha256={n:fingerprint((directory/n).read_text()) for n in files})])
    return view.register(state_dir),directory


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','execute','resume']);parser.add_argument('--campus',action='store_true');parser.add_argument('--poll-seconds',type=int,default=300);args=parser.parse_args(argv)
    if not 1<=args.poll_seconds<=3600:raise ContractError('Bounded polling window required')
    STATE.mkdir(parents=True,exist_ok=True);cfg=settings();client=MeasuredClient(Configuration(cfg['api_key'],cfg['base_url']),allow_network=True)
    try:
        catalogue=strict_loads((STATE/'catalogue.json').read_text())['catalogue']
        if args.command!='prepare':
            if not args.campus:raise ContractError('Current authorized DAU campus access required')
            existing=strict_loads((DOC/'STAGE_B_MANIFEST.json').read_text());receipt=STATE/'authorizations'/f"{existing['config_sha256']}.owner.json"
            if not receipt.exists():raise ContractError('No Stage B owner confirmation; no inference submitted')
            owner_check(existing,strict_loads(receipt.read_text()))
            catalogue=client.models()
            with httpx.Client(timeout=20,follow_redirects=False,trust_env=False) as public:
                cap=public.get(BASE_URL+'/pool/capacity');cap.raise_for_status();cap=cap.json();usage=public.get('https://sheshnag.dau.ac.in/docs/using-sheshnag/');usage.raise_for_status();home=public.get('https://sheshnag.dau.ac.in/');home.raise_for_status()
            if abs(datetime.now(timezone.utc).timestamp()-cap.get('as_of',0))>180 or not any(m.get('id')==MODEL for m in cap.get('models_servable',[])):raise ContractError('Fresh servable approved model capacity required')
            if 'personal API key' not in usage.text or 'No credit card' not in home.text or 'not a cloud bill' not in home.text:raise ContractError('Published ordinary-use/cost basis changed')
            atomic_jsonl(STATE/'dispatch_policy.json',[dict(observed_at=utc_now(),capacity=cap,quota='UNKNOWN_SERVER_ENFORCED',basis='Ordinary personal-key workflow under exact bounded owner confirmation; no numerical/admin allocation claimed; any server rejection stops dispatch.')])
        manifest,cases,previous=prepare(catalogue,client.binding);planned=runtime_plan(manifest,cases,catalogue)
        print(json.dumps(dict(status='PREPARED_EXACT_NEW_64_NO_SUBMISSION',manifest_sha256=manifest['config_sha256'],counts=manifest['counts'],budget=manifest['configuration']['resource_budget']),indent=2),flush=True)
        if args.command=='prepare':return 0
        owner_check(manifest,strict_loads(receipt.read_text()));bind_runtime_plan(planned,STATE/'bound_runtime.json')
        directory=STATE/'runs'/planned['config_sha256'];client.timing_path=directory/'http_timings.jsonl'
        def authorized():
            owner_check(manifest,strict_loads(receipt.read_text()))
            count=sum(len(records(p.with_name(p.name.replace('.batch.json','.input.jsonl')))) for p in directory.glob('*.batch.json'))
            if count>64 or count*3>192:raise ContractError('Aggregate Stage B owner cap exceeded')
            return True
        os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1';os.environ.setdefault('HF_HUB_CACHE',str(ROOT/'.cache/huggingface/hub'))
        from deployment.preflight import inspect
        if not inspect()['embedding']['pinned_files_present']:raise ContractError('Existing pinned embedding cache required; no downloads')
        from backend.execution import SingleWriter
        with SingleWriter(STATE/'execution.lock').acquire():
            run=StageB(client,directory,planned,cases);start=time.monotonic();result=run.run(authorized=authorized,poll=dict(timeout=args.poll_seconds,interval=15));before=time.monotonic();new_id=run.register(cfg['backend_state']);registration=time.monotonic()-before
            all_cases=records(ROOT/'benchmarks/authored_v1/cases.jsonl');before=time.monotonic();full_id,full_path=compose_cumulative(run,previous,all_cases,cfg['backend_state'])
            atomic_jsonl(directory/'final_window.json',[dict(completed_at=utc_now(),active_process_seconds=time.monotonic()-start,new_registration_seconds=registration,cumulative_composition_and_registration_seconds=time.monotonic()-before,cumulative_id=full_id,cumulative_path=str(full_path))])
        print(json.dumps(dict(status='ACTUAL_STAGE_B_COMPLETED',**result,new_snapshot=new_id,cumulative_snapshot=full_id),indent=2),flush=True)
    finally:client.close()
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as exc:
        print('STOPPED: '+(str(exc) if isinstance(exc,ContractError) else type(exc).__name__),file=sys.stderr);raise SystemExit(2)
