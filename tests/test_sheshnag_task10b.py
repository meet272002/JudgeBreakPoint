"""Deterministic official-contract fixtures; all transport is MockTransport."""
from collections import Counter
from datetime import datetime,timezone,timedelta
from email.parser import BytesParser
from email import policy as email_policy
import json
import httpx
import pytest
from Scripts.common import ROOT,ContractError,strict_loads
from Scripts.identity import fingerprint
from Scripts.sheshnag import Configuration,Client,Batch,UnknownOutcome,PendingBatch,RemoteError,encode_rows,validate_jsonl,reconcile_outputs,catalogue_check
from Scripts.sheshnag_experiment import Experiment,plan
from tests.test_backend_task07 import internal_asyncio_socketpairs

CATALOGUE=dict(object='list',data=[dict(id=model,runtime='vllm',status='active',task_type='chat',context_length=32768,quantization='SYNTHETIC_TEST',source_revision='SYNTHETIC_TEST',capabilities={}) for model in ['test-candidate','test-judge']])
RUBRIC=dict(correctness_score=.8,relevance_score=.8,completeness_score=.8,grounding_score=.8,overall_score=.8,verdict='mostly_correct',reason='Deterministic synthetic fixture.',reference_conflict_detected=False)

class Server:
    def __init__(self):self.calls=Counter();self.files={};self.batches={};self.timeout_upload=False;self.timeout_create=False;self.statuses=['validating','validated','in_progress','completed'];self.polls=Counter();self.extra_output=None;self.fail_candidates=False
    def handle(self,request):
        path=request.url.path.removeprefix('/v1/');self.calls[request.method+' '+path]+=1
        if path=='models':return httpx.Response(200,json=CATALOGUE)
        if path=='files' and request.method=='POST':
            raw=b'Content-Type: '+request.headers['content-type'].encode()+b'\r\nMIME-Version: 1.0\r\n\r\n'+request.content
            parts=BytesParser(policy=email_policy.default).parsebytes(raw)
            part=next(p for p in parts.iter_parts() if p.get_param('name',header='content-disposition')=='file')
            identifier='file_'+str(len(self.files)+1);data=part.get_payload(decode=True)
            self.files[identifier]=dict(id=identifier,filename=part.get_filename(),bytes=len(data),data=data)
            if self.timeout_upload:raise httpx.ReadTimeout('SYNTHETIC_TRANSPORT_UNKNOWN',request=request)
            return httpx.Response(200,json={k:v for k,v in self.files[identifier].items() if k!='data'})
        if path=='files':return httpx.Response(200,json=dict(data=[{k:v for k,v in r.items() if k!='data'} for r in self.files.values()]))
        if path=='batches' and request.method=='POST':
            body=json.loads(request.content);identifier='batch_'+str(len(self.batches)+1)
            value=dict(id=identifier,**body,status='validating');self.batches[identifier]=value
            if self.timeout_create:raise httpx.ReadTimeout('SYNTHETIC_TRANSPORT_UNKNOWN',request=request)
            return httpx.Response(200,json=value)
        if path=='batches':return httpx.Response(200,json=dict(data=list(self.batches.values())))
        if path.startswith('batches/'):
            identifier=path.split('/')[1];value=self.batches[identifier]
            if path.endswith('/usage'):return httpx.Response(200,json=dict(object='list',data=[],total_tokens=3))
            rows=[json.loads(line) for line in self.files[value['input_file_id']]['data'].splitlines()]
            number=self.polls[identifier];self.polls[identifier]+=1
            status=self.statuses[min(number,len(self.statuses)-1)];output=[]
            for row in rows:
                error=self.fail_candidates and 'response_format' not in row['body']
                content=json.dumps(RUBRIC) if 'response_format' in row['body'] else 'The blue door.'
                output.append(dict(custom_id=row['custom_id'],error=dict(code='synthetic_failure') if error else None,response=None if error else dict(status_code=200,body=dict(model='SYNTHETIC_RUNTIME_MODEL',choices=[dict(finish_reason='stop',message=dict(content=content))],usage=dict(prompt_tokens=2,completion_tokens=1,total_tokens=3)))))
            if self.extra_output:output.append(self.extra_output(output))
            file_id='output_'+identifier;data=encode_rows(list(reversed(output)));self.files[file_id]=dict(id=file_id,filename=file_id+'.jsonl',bytes=len(data),data=data)
            return httpx.Response(200,json=dict(value,status=status,output_file_id=file_id,request_counts=dict(total=len(rows),completed=len(rows),failed=0)))
        if path.startswith('files/') and path.endswith('/content'):return httpx.Response(200,content=self.files[path.split('/')[1]]['data'])
        raise AssertionError('Unexpected synthetic operation '+path)

@pytest.fixture
def server():return Server()
@pytest.fixture
def client(server):
    value=Client(Configuration('SYNTHETIC_PRIVATE_KEY_NOT_REAL'),transport=httpx.MockTransport(server.handle));yield value;value.close()
def synthetic_cases():
    return [dict(case_id='SYNTHETIC_TASK10B_'+str(i),source='synthetic',source_id='TASK10B_'+str(i),source_kind='software_test_fixture',synthetic=True,narrative=f'Synthetic narrator {i} chose the blue door.',question='Which door?',reference_answer='Private reference for the judge only.',domain='synthetic',subreddit='synthetic',reference_model='SYNTHETIC_REFERENCE',reference_type='llm_generated',reference_prompt_version='synthetic-v1') for i in range(3)]
@pytest.fixture
def cases():return synthetic_cases()
@pytest.fixture
def experiment(client,cases,tmp_path):return Experiment(client,tmp_path/'run',plan(cases,['test-candidate'],['test-judge'],CATALOGUE,mock=True),cases)
@pytest.fixture
def batch(client,experiment,tmp_path):
    _,wire=experiment.candidates()[0];return Batch(client,tmp_path/'candidate.batch.json',wire,CATALOGUE)

def polling():
    clock=[0.]
    return dict(timeout=60,interval=10,clock=lambda:clock[0],sleep=lambda n:clock.__setitem__(0,clock[0]+n))

def test_default_client_cannot_contact_campus():
    with pytest.raises(ContractError,match='Campus network'):Client(Configuration('SYNTHETIC'))

@pytest.mark.parametrize('url',[
    'http://sheshnag.dau.ac.in/v1',
    'https://sheshnag.dau.ac.in.evil/v1',
    'https://private@sheshnag.dau.ac.in/v1',
    'https://sheshnag.dau.ac.in/v1?key=x',
    'https://sheshnag.dau.ac.in/v1',
    'http://sheshnag-api.dau.ac.in/v1',
    'https://other.example/v1',
    'https://sheshnag-api.dau.ac.in.evil/v1',
    'https://private@sheshnag-api.dau.ac.in/v1',
    'https://sheshnag-api.dau.ac.in:444/v1',
    'https://sheshnag-api.dau.ac.in/v1?key=x',
    'https://sheshnag-api.dau.ac.in/v1#fragment',
    'https://sheshnag-api.dau.ac.in/v2',
])
def test_endpoint_cannot_bypass_network_policy(url):
    with pytest.raises(ContractError):Configuration('SYNTHETIC',url)

def test_private_configuration_repr_never_contains_key():assert 'SYNTHETIC_PRIVATE_KEY' not in repr(Configuration('SYNTHETIC_PRIVATE_KEY'))

def test_no_submission_without_explicit_authorization(batch,server):
    with pytest.raises(ContractError,match='authorization'):batch.submit()
    assert server.calls['POST files']==server.calls['POST batches']==0

def test_contract_upload_poll_unordered_outputs_and_resume(batch,client,server,tmp_path):
    assert client.models()==CATALOGUE
    batch.submit(True);rows=batch.collect(**polling());assert len(rows)==3
    counts=server.calls.copy();batch.submit(False);assert batch.collect(**polling())==rows and server.calls==counts
    assert server.calls['POST files']==server.calls['POST batches']==1
    assert batch.state['state']=='RECONCILED' and client.usage(batch.state['batch_id'])['object']=='list'

@pytest.mark.parametrize('phase',['upload','create'])
def test_unknown_post_blocks_duplicate_and_can_reconcile_positive_identity(batch,client,server,phase):
    setattr(server,'timeout_'+phase,True)
    with pytest.raises(UnknownOutcome):batch.submit(True)
    counts=server.calls.copy()
    with pytest.raises(UnknownOutcome):batch.submit(True)
    assert server.calls==counts
    setattr(server,'timeout_'+phase,False);batch.reconcile_submission();batch.submit(True);batch.collect(**polling())
    assert server.calls['POST files']==server.calls['POST batches']==1

def test_empty_batch_list_is_not_proof_of_no_submission(batch,server):
    server.timeout_create=True
    with pytest.raises(UnknownOutcome):batch.submit(True)
    server.batches={}
    with pytest.raises(UnknownOutcome,match='Zero or multiple'):batch.reconcile_submission()
    assert batch.state['state']=='UNKNOWN_CREATE'

def test_duplicate_remote_matches_are_blocked(batch,server):
    server.timeout_create=True
    with pytest.raises(UnknownOutcome):batch.submit(True)
    server.batches['duplicate']=dict(next(iter(server.batches.values())),id='duplicate')
    with pytest.raises(UnknownOutcome):batch.reconcile_submission()

def test_bounded_poll_preserves_known_id_without_resubmitting(batch,server):
    server.statuses=['validated'];batch.submit(True);poll=polling();poll['timeout']=20
    with pytest.raises(PendingBatch):batch.collect(**poll)
    assert batch.submit(False)=='batch_1' and server.calls['POST batches']==1

def test_input_or_account_change_cannot_reuse_checkpoint(batch,client,experiment,tmp_path):
    jobs,wire=experiment.candidates()[0];batch.submit(True);wire[0]['body']['temperature']=.1
    with pytest.raises(ContractError,match='mismatch'):Batch(client,batch.path,wire,CATALOGUE)

@pytest.mark.parametrize('change',[lambda r:r[0].update(method='GET'),lambda r:r.append(r[0]),lambda r:r[0]['body'].update(stream=True),lambda r:r[0]['body'].update(reasoning_effort='high'),lambda r:r[0]['body'].update(max_completion_tokens=200),lambda r:r[0]['body'].update(model='uncatalogued'),lambda r:r[0]['body'].update(n=2)])
def test_invalid_jsonl_or_unsupported_parameters_rejected(experiment,change):
    _,rows=experiment.candidates()[0];change(rows)
    with pytest.raises(ContractError):validate_jsonl(encode_rows(rows),CATALOGUE)

@pytest.mark.parametrize('kind',['duplicate','missing','unexpected','failed','truncated'])
def test_output_coverage_failures_are_exactly_accounted(experiment,kind):
    _,inputs=experiment.candidates()[0]
    outputs=[dict(custom_id=r['custom_id'],response=dict(status_code=200,body=dict(choices=[dict(finish_reason='stop',message=dict(content='Synthetic'))]))) for r in inputs]
    if kind=='duplicate':outputs.append(outputs[0])
    elif kind=='missing':outputs.pop()
    elif kind=='unexpected':outputs.append(dict(custom_id='UNKNOWN'))
    elif kind=='failed':outputs[0]['error']={'code':'MOCK_ONLY'}
    else:outputs[0]['response']['body']['choices'][0]['finish_reason']='length'
    counted=reconcile_outputs(inputs,outputs)['counts'];assert counted['failed' if kind=='truncated' else kind]==1

def test_candidates_never_receive_reference_or_judge_schema(experiment):
    for jobs,wire in experiment.candidates():
        assert all('Private reference' not in json.dumps(r) and 'response_format' not in r['body'] for r in wire)

class Encoder:
    max_seq_length=384
    device='cpu'
    def __init__(self):self.calls=0
    def encode(self,values,**kwargs):
        import torch
        self.calls+=1;return torch.nn.functional.normalize(torch.tensor([[1.,float(len(v)%11+1),2.] for v in values]),dim=1)

def test_end_to_end_dependency_semantics_merge_and_completed_resume(experiment,server):
    encoder=Encoder();result=experiment.run(authorized=True,poll=polling(),sentence_model=encoder)
    assert result['counts']==dict(candidates=3,judges=3,semantic_comparisons=3,reference_generations=0,provider_completions=6,merged_records=3)
    assert result['synthetic'] and server.calls['POST batches']==2 and encoder.calls==2
    # Original candidate group settled before the judge group was submitted.
    assert server.polls['batch_1']>=4 and server.polls['batch_2']>=4
    before=server.calls.copy();calls=encoder.calls
    assert experiment.run(authorized=False,poll=polling(),sentence_model=encoder)==result
    assert server.calls==before and encoder.calls==calls

def test_failed_candidate_prevents_judge_submission(experiment,server):
    server.fail_candidates=True
    with pytest.raises(ContractError,match='coverage'):experiment.run(authorized=True,poll=polling(),sentence_model=Encoder())
    assert server.calls['POST batches']==1

def test_registered_run_appears_in_real_api_as_separate_read_only_mock(experiment,server,tmp_path):
    from fastapi.testclient import TestClient
    from backend.main import create_app
    from backend.config import Settings
    experiment.run(authorized=True,poll=polling(),sentence_model=Encoder());state=tmp_path/'api';identifier=experiment.register(state)
    app=create_app(Settings(state_dir=state))
    with TestClient(app) as api:
        provider=api.get('/api/v1/providers/sheshnag').json();assert provider['network_called'] is False and identifier in provider['registered_experiments']
        row=api.get('/api/v1/experiments/'+identifier).json();assert row['provider']=='SHESHNAG' and row['read_only'] and not row['canonical'] and row['provenance']['synthetic']
        response=api.get('/api/v1/experiments/'+identifier+'/results?limit=100').json();assert response['total']==3 and all(r['synthetic'] for r in response['items'])
        assert api.get('/api/v1/experiments/'+identifier+'/metrics').json()['provenance']['synthetic']
        assert api.get('/api/v1/experiments/'+identifier+'/status').json()['foreground_active'] is False
    assert experiment.register(state)==identifier

def test_policy_requires_genuine_scoped_zero_cost_current_evidence(experiment):
    from Scripts.sheshnag_cli import policy_check
    planned=experiment.plan;now=datetime.now(timezone.utc)
    policy=dict(config_sha256=planned['config_sha256'],catalogue_sha256=planned['configuration']['provider_context']['catalogue_sha256'],verified_by='SYNTHETIC_TEST_ONLY',verified_at=(now-timedelta(minutes=1)).isoformat(),expires_at=(now+timedelta(hours=1)).isoformat(),institution_authorized=True,remaining_requests=100,remaining_tokens=10000000,worker_retry_allowance=3,applicable_cost_usd=0,quota_evidence='SYNTHETIC institutional evidence fixture',cost_evidence='SYNTHETIC zero-cost fixture',parameter_compatibility_evidence='SYNTHETIC runtime fixture')
    assert policy_check(policy,planned,now)
    for changed in [dict(applicable_cost_usd=.01),dict(institution_authorized=False),dict(remaining_requests=0),dict(remaining_tokens=0),dict(cost_evidence=''),dict(config_sha256='changed'),dict(expires_at=(now-timedelta(seconds=1)).isoformat())]:
        with pytest.raises(ContractError):policy_check(dict(policy,**changed),planned,now)

def test_cli_default_and_missing_campus_flag_make_no_network(capsys,monkeypatch):
    from Scripts.sheshnag_cli import main
    assert main([])==0
    with pytest.raises(ContractError,match='Campus access'):main(['preflight'])
    assert 'No remote call made' in capsys.readouterr().out

def test_stale_in_memory_batch_cannot_submit_twice(batch,client,experiment):
    _,wire=experiment.candidates()[0];second=Batch(client,batch.path,wire,CATALOGUE)
    assert batch.submit(True)==second.submit(True)

def test_process_interruption_before_id_save_requires_positive_reconciliation(batch,client,experiment,server):
    batch.submit(True);batch.state.pop('batch_id');batch.state['state']='CREATING';batch.save()
    _,wire=experiment.candidates()[0];resumed=Batch(client,batch.path,wire,CATALOGUE)
    with pytest.raises(UnknownOutcome):resumed.submit(True)
    assert resumed.reconcile_submission()=='batch_1' and server.calls['POST batches']==1

def test_concurrent_submission_is_rejected_without_duplicate(batch,client,experiment,server):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from backend.repository import ApiError
    _,wire=experiment.candidates()[0];other=Batch(client,batch.path,wire,CATALOGUE)
    entered=Event();release=Event();original=server.handle
    def blocked(request):
        if request.method=='POST' and request.url.path.endswith('/files'):entered.set();assert release.wait(5)
        return original(request)
    client.http.close();client.http=httpx.Client(base_url=client.config.base_url+'/',transport=httpx.MockTransport(blocked))
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(batch.submit,True);assert entered.wait(5)
        try:
            with pytest.raises(ApiError):other.submit(True)
        finally:release.set()
        assert future.result(timeout=5)=='batch_1'
    assert server.calls['POST files']==server.calls['POST batches']==1

def test_authored_live_request_preparation_is_offline_and_preserves_mode(tmp_path):
    from types import SimpleNamespace
    from Scripts.sheshnag_experiment import selected_cases
    from Scripts.dataset.schema import metadata_contract
    cases=selected_cases();planned=plan(cases,['test-candidate'],['test-judge'],CATALOGUE)
    value=Experiment(SimpleNamespace(mock=False),tmp_path/'live-request-preparation-only',planned,cases)
    jobs,wire=value.candidates()[0]
    assert len(wire)==3 and all(r['synthetic'] is False and r['experiment_mode']=='EXPLORATORY_UNREVIEWED' for r in jobs)
    for r in jobs:metadata_contract(r)
    validate_jsonl(encode_rows(wire),CATALOGUE)

def test_changed_completed_output_is_not_regenerated(experiment,server):
    experiment.run(authorized=True,poll=polling(),sentence_model=Encoder());calls=server.calls.copy()
    (experiment.directory/'candidate.jsonl').write_text('{}\n')
    with pytest.raises(ContractError,match='changed'):experiment.run(authorized=True,poll=polling(),sentence_model=Encoder())
    assert server.calls==calls


@pytest.mark.parametrize('suffix',['','/'])
def test_owner_verified_endpoint_is_pinned_in_plan_and_transport(suffix):
    from Scripts.sheshnag import BASE_URL
    expected='https://sheshnag-api.dau.ac.in/v1'
    config=Configuration('SYNTHETIC',expected+suffix)
    assert config.base_url==BASE_URL==expected
    assert plan(synthetic_cases(),['test-candidate'],['test-judge'],CATALOGUE,mock=True)['configuration']['provider_context']['base_url']==expected
    seen=[]
    def handle(request):
        seen.append(str(request.url))
        return httpx.Response(200,json=CATALOGUE)
    client=Client(config,transport=httpx.MockTransport(handle))
    try:
        assert client.models()==CATALOGUE
        assert seen==[expected+'/models']
        assert client.http.follow_redirects is False
    finally:client.close()


def test_bounded_one_case_uses_actual_prompts_and_preserves_strict_judge(client,cases,tmp_path):
    planned=plan(cases[:1],['test-candidate'],['test-judge'],CATALOGUE,mock=True,bounded=True)
    budget=planned['configuration']['resource_budget']
    assert planned['counts']['provider_completions']==2
    assert budget['reserved_requests']==6 and budget['reserved_tokens']==3*budget['nominal_tokens']
    assert budget['reserved_tokens']<100000 and budget['application_retries']==0
    run=Experiment(client,tmp_path/'minimal',planned,cases[:1])
    jobs,wire=run.candidates()[0]
    assert 'Private reference' not in json.dumps(wire)
    candidate=dict(jobs[0],model_response='The blue door.',candidate_response_sha256='synthetic')
    _,judge_wire=run.judges([candidate])[0]
    from Scripts.run_judge import RESPONSE_FORMAT
    assert judge_wire[0]['body']['response_format']==RESPONSE_FORMAT
    from Scripts.sheshnag_budget import request_tokens
    assert request_tokens(judge_wire[0]['body'])<=budget['judge_group_tokens']


def test_actual_oversized_judge_stops_before_any_post(client,cases,tmp_path,server):
    planned=plan(cases[:1],['test-candidate'],['test-judge'],CATALOGUE,mock=True,bounded=True)
    run=Experiment(client,tmp_path/'oversize',planned,cases[:1]);jobs,_=run.candidates()[0]
    candidate=dict(jobs[0],model_response='X'*20000,candidate_response_sha256='synthetic')
    jobs,wire=run.judges([candidate])[0]
    with pytest.raises(ContractError,match='token reservation'):run.stage('judge_0',jobs,wire,True,polling())
    assert server.calls['POST files']==server.calls['POST batches']==0


def test_bounded_minimal_actual_pipeline_and_cached_resume(client,cases,tmp_path,server):
    planned=plan(cases[:1],['test-candidate'],['test-judge'],CATALOGUE,mock=True,bounded=True)
    run=Experiment(client,tmp_path/'minimalrun',planned,cases[:1])
    result=run.run(authorized=True,poll=polling(),sentence_model=Encoder())
    assert result['counts']['merged_records']==1
    calls=server.calls.copy()
    assert run.run(authorized=False)==result and server.calls==calls
    identifier=run.register(tmp_path/'backend')
    assert identifier==run.id


def test_prompt_budget_scoped_policy_keeps_unknown_quota_honest(cases):
    from Scripts.sheshnag_cli import policy_check
    planned=plan(cases[:1],['test-candidate'],['test-judge'],CATALOGUE,mock=True,bounded=True)
    budget=planned['configuration']['resource_budget'];now=datetime.now(timezone.utc)
    policy=dict(config_sha256=planned['config_sha256'],catalogue_sha256=planned['configuration']['provider_context']['catalogue_sha256'],verified_by='SYNTHETIC',verified_at=(now-timedelta(minutes=1)).isoformat(),expires_at=(now+timedelta(hours=1)).isoformat(),institution_authorized=True,applicable_cost_usd=0,quota_evidence='SYNTHETIC unknown server quota',cost_evidence='SYNTHETIC free policy',parameter_compatibility_evidence='SYNTHETIC strict schema runtime',worker_retry_allowance=3,quota_mode='UNKNOWN_SERVER_ENFORCED',reserved_tokens=budget['reserved_tokens'],reserved_requests=budget['reserved_requests'],published_policy_sources=['SYNTHETIC'])
    assert policy_check(policy,planned,now)
    for change in [dict(applicable_cost_usd=None),dict(applicable_cost_usd=1),dict(institution_authorized=False),dict(reserved_tokens=1),dict(published_policy_sources=[]),dict(quota_mode='UNLIMITED_ASSUMED')]:
        with pytest.raises(ContractError):policy_check(dict(policy,**change),planned,now)


def test_unverified_is_explicit_bounded_exploration_only(cases):
    from copy import deepcopy
    cat=deepcopy(CATALOGUE)
    for m in cat['data']:m['status']='unverified'
    with pytest.raises(ContractError):plan(cases,['test-candidate'],['test-judge'],cat,mock=True)
    planned=plan(cases[:1],['test-candidate'],['test-judge'],cat,mock=True,bounded=True)
    assert planned['configuration']['catalogue_provenance']['test-candidate']=='unverified'
    cat['data'][0]['status']='deprecated'
    with pytest.raises(ContractError):plan(cases[:1],['test-candidate'],['test-judge'],cat,mock=True,bounded=True)


@pytest.mark.parametrize('error,finish,object_name,successful',[(None,'stop','chat.completion',1),('upstream error','stop','chat.completion',0),(None,'length','chat.completion',0),(None,'stop','unexpected',0)])
def test_native_sheshnag_completion_contract_is_strict(experiment,error,finish,object_name,successful):
    _,inputs=experiment.candidates()[0];inputs=inputs[:1]
    body=dict(id='SYNTHETIC',object=object_name,model='SYNTHETIC',choices=[dict(finish_reason=finish,message=dict(content='Synthetic actual-contract fixture'))],usage=dict(prompt_tokens=2,completion_tokens=1,total_tokens=3))
    result=reconcile_outputs(inputs,[dict(custom_id=inputs[0]['custom_id'],response=body,error=error)])
    assert result['counts']['successful']==successful
    if successful:assert next(iter(result['responses'].values()))==body


def test_minimal_expansion_reuses_exact_account_bound_successes(client,cases,tmp_path,server):
    first=Experiment(client,tmp_path/'first',plan(cases[:1],['test-candidate'],['test-judge'],CATALOGUE,mock=True,bounded=True),cases[:1])
    first.run(authorized=True,poll=polling(),sentence_model=Encoder())
    expanded=Experiment(client,tmp_path/'expanded',plan(cases,['test-candidate'],['test-judge'],CATALOGUE,mock=True,bounded=True),cases)
    expanded.reuse_completed_run(first.directory)
    result=expanded.run(authorized=True,poll=polling(),sentence_model=Encoder())
    assert result['counts']['merged_records']==3
    original=json.loads((first.directory/'similarity.jsonl').read_text())
    expanded_semantic=[json.loads(l) for l in (expanded.directory/'similarity.jsonl').read_text().splitlines()]
    assert next(r for r in expanded_semantic if r['request_fingerprint']==original['request_fingerprint'])['timestamp_utc']==original['timestamp_utc']
    assert len([json.loads(l) for l in (expanded.directory/'candidate_0.input.jsonl').read_text().splitlines()])==2
    assert len([json.loads(l) for l in (expanded.directory/'judge_0.input.jsonl').read_text().splitlines()])==2
    assert server.calls['POST batches']==4
    other=Client(Configuration('SYNTHETIC_DIFFERENT_ACCOUNT'),transport=httpx.MockTransport(server.handle))
    try:
        blocked=Experiment(other,tmp_path/'wrongaccount',expanded.plan,cases)
        blocked.reuse_completed_run(first.directory)
        with pytest.raises(ContractError,match='identity mismatch'):blocked.run(authorized=True,poll=polling(),sentence_model=Encoder())
        assert server.calls['POST batches']==4
    finally:other.close()
