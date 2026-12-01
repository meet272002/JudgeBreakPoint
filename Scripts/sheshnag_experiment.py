"""Three-case foreground batch orchestration, reusing original science stages."""
from copy import deepcopy
import json,shutil,time
from pathlib import Path
from .common import ROOT,ContractError,atomic_jsonl,read_jsonl,result_contract,strict_loads,utc_now,case_contract
from .identity import fingerprint,base_result,candidate_identity,judge_identity,text_hash
from .dataset.schema import metadata_hash
from .sheshnag import BASE_URL,Batch,catalogue_check,encode_rows,validate_jsonl
from . import run_models,run_judge

REVISION='e8c3b32edf5434bc2275fc9bab85f82640a19130'
CASE_IDS=['AUTHORED_V1_F03_A','AUTHORED_V1_F07_B','AUTHORED_V1_F05_B']

def selected_cases():
    from .dataset.manifest import verify_manifest,verify_membership
    manifest=strict_loads((ROOT/'benchmarks/authored_v1/dataset_manifest.json').read_text());verify_manifest(manifest)
    rows=read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0];by_id={r['case_id']:r for r in rows}
    chosen=[deepcopy(by_id[c]) for c in CASE_IDS]
    for row in chosen:case_contract(row,reference=True);verify_membership(row,manifest)
    return chosen

def plan(cases,candidate_models,judge_models,catalogue,*,mock=False,bounded=False):
    if len(cases) not in ({1,3} if bounded else {3}) or len({c['case_id'] for c in cases})!=len(cases) or not 1<=len(candidate_models)<=2 or not 1<=len(judge_models)<=2 or len(set(candidate_models))!=len(candidate_models) or len(set(judge_models))!=len(judge_models):raise ContractError('Exactly three distinct cases and one/two distinct candidate/judge models required')
    if mock and any(c.get('source_kind')!='software_test_fixture' for c in cases):raise ContractError('Mock integration requires genuine software fixtures, never relabel authored cases')
    if not mock and ((not set(c['case_id'] for c in cases)<=set(CASE_IDS) or (len(cases)!=3 and not bounded)) or any(c.get('source_kind')!='ai_assisted_authored' for c in cases)):raise ContractError('Live campus smoke is restricted to the three selected authorized authored drafts')
    context=dict(provider='SHESHNAG',base_url=BASE_URL,catalogue_sha256=fingerprint(catalogue),execution_kind='MOCK' if mock else 'LIVE')
    for model in candidate_models+judge_models:
        body=dict(model=model,messages=[dict(role='user',content='Smoke configuration preflight')],temperature=0,max_tokens=512,stream=False,n=1)
        if model in judge_models:body['response_format']=run_judge.RESPONSE_FORMAT
        catalogue_check(catalogue,body,judge=model in judge_models,allow_unverified=bounded)
    config=dict(schema='jbp-sheshnag-smoke-v1',case_content_sha256=fingerprint(cases),case_ids=[c['case_id'] for c in cases],candidate_models=candidate_models,judge_models=judge_models,candidate_max_tokens=512,judge_max_tokens=1024,provider_context=context,embedding_revision=REVISION,experiment_mode='SCIENTIFIC_VALIDATION' if mock else 'EXPLORATORY_UNREVIEWED',prompt_hashes=dict(candidate=fingerprint([run_models.SYSTEM_PROMPT,run_models.USER_TEMPLATE]),judge=fingerprint([run_judge.SYSTEM_PROMPT,run_judge.USER_TEMPLATE,run_judge.RESPONSE_FORMAT])))
    if bounded:
        from .sheshnag_budget import estimate_budget
        config.update(schema='jbp-sheshnag-smoke-v2',catalogue_provenance={m['id']:m.get('status') for m in catalogue['data'] if m['id'] in candidate_models+judge_models},application_retries=0,judge_response_mode='json_schema',same_model_candidate_judge=bool(set(candidate_models)&set(judge_models)),resource_budget=estimate_budget(cases,len(candidate_models),len(judge_models)))
    n=len(cases)*len(candidate_models);j=n*len(judge_models)
    return dict(configuration=config,config_sha256=fingerprint(config),counts=dict(candidates=n,judges=j,semantic_comparisons=n,reference_generations=0,provider_completions=n+j,merged_records=j),catalogue=catalogue)

class Experiment:
    def __init__(self,client,directory,planned,cases):
        self.client=client;self.directory=Path(directory).resolve();self.plan=deepcopy(planned);self.config=self.plan['configuration']
        if not self.directory.is_relative_to(ROOT/'.local-tmp'):raise ContractError('Batch state must be private under project .local-tmp')
        if self.config['provider_context']['execution_kind']!=('MOCK' if client.mock else 'LIVE') or self.plan['config_sha256']!=fingerprint(self.config) or fingerprint(cases)!=self.config['case_content_sha256']:raise ContractError('Immutable batch plan/cases/mode mismatch')
        self.id='sheshnag_'+self.plan['config_sha256'][:16];self.directory.mkdir(parents=True,exist_ok=True)
        path=self.directory/'run_context.json'
        if path.exists() and strict_loads(path.read_text())!=self.plan:raise ContractError('Saved run configuration changed')
        atomic_jsonl(path,[self.plan]);self.cases=[]
        for case in cases:
            row=deepcopy(case);row.update(experiment_id=self.id,experiment_mode=self.config['experiment_mode'],execution_mode='MOCK' if client.mock else 'LIVE',synthetic=client.mock)
            if 'analysis_metadata_sha256' in row:row['analysis_metadata_sha256']=metadata_hash(row)
            self.cases.append(row)
        atomic_jsonl(self.directory/'cases.jsonl',self.cases)
    def generation(self,model,judge=False):return dict(model=model,temperature=0,max_tokens=1024 if judge else 512,stream=False,n=1,provider_context=self.config['provider_context'])
    def candidates(self):
        groups=[]
        for model in self.config['candidate_models']:
            jobs=[];wire=[];generation=self.generation(model)
            for case in self.cases:
                identity=candidate_identity(case,generation,run_models.SYSTEM_PROMPT+'\n'+run_models.USER_TEMPLATE,run_models.PROMPT_VERSION)
                base=dict(base_result(case),**identity,candidate_model=model,candidate_request_fingerprint=identity['request_fingerprint'],prompt_version=run_models.PROMPT_VERSION,generation_config=generation,provider='SHESHNAG')
                body={k:v for k,v in generation.items() if k!='provider_context'};body['messages']=run_models.candidate_messages(case['narrative'],case['question'])
                jobs.append(base);wire.append(dict(custom_id=base['request_fingerprint'],method='POST',url='/v1/chat/completions',body=body))
            groups.append((jobs,wire))
        return groups
    def judges(self,candidates):
        groups=[];by_id={c['case_id']:c for c in self.cases}
        for model in self.config['judge_models']:
            generation=self.generation(model,True);jobs=[];wire=[]
            for candidate in candidates:
                case=by_id[candidate['case_id']]
                identity=judge_identity(case,candidate,model,run_judge.SYSTEM_PROMPT+'\n'+run_judge.USER_TEMPLATE,run_judge.JUDGE_PROMPT_VERSION,generation,run_judge.RESPONSE_FORMAT)
                base=dict(base_result(case,candidate),**identity,judge_model=model,judge_prompt_version=run_judge.JUDGE_PROMPT_VERSION,judge_generation_config=generation,provider='SHESHNAG')
                body={k:v for k,v in generation.items() if k!='provider_context'};body.update(messages=run_judge.judge_messages(case['narrative'],case['question'],case['reference_answer'],candidate['model_response']),response_format=run_judge.RESPONSE_FORMAT)
                jobs.append(base);wire.append(dict(custom_id=base['request_fingerprint'],method='POST',url='/v1/chat/completions',body=body))
            groups.append((jobs,wire))
        return groups
    def reuse_completed_run(self,source):
        source=Path(source).resolve()
        if not source.is_relative_to(ROOT/'.local-tmp') or source==self.directory:raise ContractError('Invalid private reuse source')
        saved=strict_loads((source/'run_context.json').read_text());done=strict_loads((source/'completion.json').read_text())
        if done.get('status')!='COMPLETED' or done.get('config_sha256')!=saved.get('config_sha256') or fingerprint(saved['configuration'])!=saved['config_sha256']:raise ContractError('Reuse requires a genuinely completed immutable plan')
        for key in ['schema','provider_context','candidate_models','judge_models','candidate_max_tokens','judge_max_tokens','embedding_revision','experiment_mode','prompt_hashes']:
            if saved['configuration'].get(key)!=self.config.get(key):raise ContractError('Reuse configuration mismatch')
        if self.config['schema']!='jbp-sheshnag-smoke-v2' or not done.get('outputs_sha256'):raise ContractError('Explicit bounded completed-result reuse required')
        if any(fingerprint((source/name).read_text())!=sha for name,sha in done['outputs_sha256'].items()):raise ContractError('Reuse source output changed')
        atomic_jsonl(self.directory/'reuse_source.json',[dict(source=str(source),completion_sha256=fingerprint(done))])
        semantic=self.directory/'similarity.jsonl'
        if not semantic.exists():shutil.copyfile(source/'similarity.jsonl',semantic)

    def stage(self,name,jobs,wire,authorized,poll):
        validate_jsonl(encode_rows(wire),self.plan['catalogue'],judge=name.startswith('judge'),allow_unverified=self.config.get('schema') in {'jbp-sheshnag-smoke-v2','jbp-sheshnag-stage-v1'})
        if self.config.get('schema') in {'jbp-sheshnag-smoke-v2','jbp-sheshnag-stage-v1'}:
            from .sheshnag_budget import request_tokens
            limit=self.config['resource_budget']['judge_group_tokens' if name.startswith('judge') else 'candidate_group_tokens']
            if sum(request_tokens(r['body']) for r in wire)>limit:raise ContractError('Actual wire exceeds prepared token reservation; preserve candidate outputs and reauthorize before further submission')
        responses={};origins={};reuse=self.directory/'reuse_source.json'
        if reuse.exists():
            receipt=strict_loads(reuse.read_text());source=Path(receipt['source']).resolve()
            if not source.is_relative_to(ROOT/'.local-tmp'):raise ContractError('Invalid reuse source')
            done=strict_loads((source/'completion.json').read_text())
            if fingerprint(done)!=receipt['completion_sha256'] or any(fingerprint((source/n).read_text())!=sha for n,sha in done['outputs_sha256'].items()):raise ContractError('Reuse source changed')
            checkpoint=source/(name+'.batch.json')
            if checkpoint.exists():
                state=strict_loads(checkpoint.read_text());raw=strict_loads((source/(name+'.batch.responses.json')).read_text())
                input_data=(source/(name+'.input.jsonl')).read_bytes()
                import hashlib
                if state.get('state')!='RECONCILED' or state['identity'].get('binding')!=self.client.binding or state['identity'].get('input_sha256')!=hashlib.sha256(input_data).hexdigest() or fingerprint(raw)!=state.get('responses_sha256'):raise ContractError('Reuse batch/account/input/response identity mismatch')
                old={r['custom_id']:r for r in (strict_loads(l) for l in input_data.decode().splitlines())}
                for row in wire:
                    cid=row['custom_id']
                    if cid in old:
                        if old[cid]!=row or cid not in raw:raise ContractError('Reuse payload mismatch')
                        responses[cid]=raw[cid];origins[cid]=state['batch_id']
        remaining=[r for r in wire if r['custom_id'] not in responses]
        if remaining:
            atomic_jsonl(self.directory/(name+'.input.jsonl'),remaining)
            batch=Batch(self.client,self.directory/(name+'.batch.json'),remaining,self.plan['catalogue'],judge=name.startswith('judge'),allow_unverified=self.config.get('schema') in {'jbp-sheshnag-smoke-v2','jbp-sheshnag-stage-v1'})
            batch.submit(authorized);fresh=batch.collect(**poll);responses.update(fresh)
            origins.update({cid:batch.state['batch_id'] for cid in fresh})
        rows=[]
        for base in jobs:
            response=responses[base['request_fingerprint']];content=response['choices'][0]['message']['content']
            result=dict(base,status='success',timestamp_utc=utc_now(),batch_id=origins[base['request_fingerprint']],returned_model=response.get('model'),token_usage=response.get('usage'),latency_ms=None,latency_scope='Batch queue/execution; per-prompt inference latency unavailable')
            if name.startswith('candidate'):result.update(model_response=content,candidate_response_sha256=text_hash(content))
            else:result.update(run_judge.validate_result(content))
            result_contract(result,'candidate' if name.startswith('candidate') else 'judge');rows.append(result)
        atomic_jsonl(self.directory/(name+'.jsonl'),rows);return rows
    def run(self,*,authorized=False,poll=None,sentence_model=None):
        finished=self.directory/'completion.json'
        if finished.exists():
            saved=strict_loads(finished.read_text())
            if saved.get('config_sha256')!=self.plan['config_sha256'] or saved.get('status')!='COMPLETED' or not saved.get('outputs_sha256'):raise ContractError('Completed run checkpoint mismatch')
            if any(fingerprint((self.directory/name).read_text())!=expected for name,expected in saved['outputs_sha256'].items()):raise ContractError('Completed run output changed; no regeneration')
            return dict(experiment_id=self.id,counts=self.plan['counts'],synthetic=self.client.mock)
        poll=poll or {}
        candidates=[]
        # All candidate groups must reconcile before any judge group is built.
        for i,(jobs,wire) in enumerate(self.candidates()):candidates.extend(self.stage('candidate_'+str(i),jobs,wire,authorized,poll))
        atomic_jsonl(self.directory/'candidate.jsonl',candidates)
        judges=[]
        for i,(jobs,wire) in enumerate(self.judges(candidates)):judges.extend(self.stage('judge_'+str(i),jobs,wire,authorized,poll))
        atomic_jsonl(self.directory/'all.judge.jsonl',judges)
        from .compute_similarity import run as similarity,parse_args
        args=parse_args(['--cases',str(self.directory/'cases.jsonl'),'--model-outputs',str(self.directory/'candidate.jsonl'),'--output',str(self.directory/'similarity.jsonl'),'--embedding-model','SYNTHETIC_ENCODER' if self.client.mock else 'sentence-transformers/all-mpnet-base-v2','--revision','synthetic-offline-test' if self.client.mock else REVISION,'--device','cpu','--batch-size','6'])
        args.limit=self.plan['counts']['candidates']
        if self.client.mock and sentence_model is None:raise ContractError('Mock run requires an explicitly injected synthetic encoder')
        semantic=similarity(args,sentence_model=sentence_model)
        from .merge_results import merge
        rows,accounting=merge(self.directory/'all.judge.jsonl',self.directory/'similarity.jsonl',self.directory/'all_judges.merged.jsonl',all_evaluators=True)
        if len(candidates)!=self.plan['counts']['candidates'] or len(judges)!=self.plan['counts']['judges'] or len(semantic)!=len(candidates) or len(rows)!=len(judges):raise ContractError('Smoke matrix does not match authorized plan')
        from .analysis.validation import configuration_ids
        from .analysis.statistics import summarize
        enriched=[dict(r,**configuration_ids(r)) for r in rows]
        summary=summarize(enriched,repetitions=20)
        atomic_jsonl(self.directory/'all_judges.analysis/summary.json',[summary])
        names=['candidate.jsonl','all.judge.jsonl','similarity.jsonl','all_judges.merged.jsonl','all_judges.analysis/summary.json']
        atomic_jsonl(self.directory/'completion.json',[dict(status='COMPLETED',config_sha256=self.plan['config_sha256'],counts=self.plan['counts'],execution_kind='MOCK' if self.client.mock else 'LIVE',provider='SHESHNAG',synthetic=self.client.mock,validated_judge_failure=False,outputs_sha256={name:fingerprint((self.directory/name).read_text()) for name in names})])
        return dict(experiment_id=self.id,counts=self.plan['counts'],synthetic=self.client.mock)
    def register(self,state_dir):
        """Publish complete, validated files before a final registration marker."""
        completion=strict_loads((self.directory/'completion.json').read_text())
        if completion['config_sha256']!=self.plan['config_sha256'] or completion['status']!='COMPLETED':raise ContractError('Only reconciled completed runs can register')
        state_dir=Path(state_dir).resolve();dest=state_dir/'sheshnag_runs'/self.id
        if not state_dir.is_relative_to(ROOT/'.local-tmp'):raise ContractError('Private backend state required')
        dest.mkdir(parents=True,exist_ok=True)
        names=['run_context.json','candidate.jsonl','all.judge.jsonl','similarity.jsonl','all_judges.merged.jsonl','completion.json']
        names+=['all_judges.analysis/summary.json']
        hashes={name:fingerprint((self.directory/name).read_text()) for name in names}
        marker=dest/'registration.json'
        if marker.exists():
            if strict_loads(marker.read_text()).get('files')!=hashes:raise ContractError('Registered scientific run is immutable')
            if any(fingerprint((dest/name).read_text())!=expected for name,expected in hashes.items()):raise ContractError('Registered publication changed; preserve for inspection')
            return self.id
        for name in names:
            target=dest/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(self.directory/name,target)
        from backend.services import provenance
        metadata=dict(experiment_id=self.id,status='COMPLETED',read_only=True,canonical=False,provider='SHESHNAG',counts=dict(cases=len(self.cases),candidate_responses=self.plan['counts']['candidates'],semantic_comparisons=self.plan['counts']['semantic_comparisons'],evaluation_records=self.plan['counts']['merged_records']),provenance=dict(provenance('MOCK' if self.client.mock else 'ACTUAL',self.config['experiment_mode']),provider='SHESHNAG'))
        atomic_jsonl(marker,[dict(schema='jbp-sheshnag-registration-v1',files=hashes,metadata=metadata)])
        return self.id
