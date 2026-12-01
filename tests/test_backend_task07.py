"""In-process offline API contracts; real local HTTP evidence is recorded separately."""
import json
import socket
import threading
import time
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend.main import create_app
from backend.config import Settings
from backend.schemas import ExperimentSpec
from Scripts.common import ROOT

TOKEN='LOCAL_TEST_ONLY_'+'z'*48
HEADERS={'Authorization':'Bearer '+TOKEN}
SPEC=dict(case_ids=['AUTHORED_V1_F03_B'],candidate_aliases=['gpt_oss_20b'],judge_profiles=['gpt_oss_baseline_bounded'])


def test_closed_console_does_not_strand_foreground_or_repeat_completed_jobs(client,monkeypatch):
    import backend.execution as execution_module
    def closed_console(*args,**kwargs):raise BrokenPipeError('synthetic closed console')
    monkeypatch.setattr(execution_module,'print',closed_console,raising=False)
    definition=create(client,'api_closed_console')
    response=run(client,definition)
    assert response.status_code==200
    state=response.json()
    assert state['lifecycle']=='COMPLETED' and state['foreground_active'] is False and state['attempts']==2
    events=client.get('/api/v1/experiments/api_closed_console/logs').json()['items']
    assert [r['event'] for r in events]==['EXECUTION_STARTED','EXECUTION_FINISHED']
    resumed=run(client,definition,action='resume').json()
    assert resumed['attempts']==2 and resumed['foreground_active'] is False
NATIVE_CONNECT=socket.socket.connect
NATIVE_PAIR=socket.socketpair


@pytest.fixture(autouse=True)
def internal_asyncio_socketpairs(monkeypatch,no_external_network):
    """Windows socketpair uses TCP internally; permit only that exact operation."""
    state=threading.local()
    blocked=socket.socket.connect
    def connect(sock,address):
        if getattr(state,'pair',False) and isinstance(address,tuple) and address[0] in {'127.0.0.1','::1'}:
            return NATIVE_CONNECT(sock,address)
        return blocked(sock,address)
    def pair(*args,**kwargs):
        state.pair=True
        try:return NATIVE_PAIR(*args,**kwargs)
        finally:state.pair=False
    monkeypatch.setattr(socket.socket,'connect',connect)
    monkeypatch.setattr(socket,'socketpair',pair)


@pytest.fixture
def client(tmp_path):
    # The caller's pytest basetemp must be under the project-local scratch root.
    app=create_app(Settings(state_dir=tmp_path/'api',operator_token=TOKEN))
    with TestClient(app) as c:yield c


def create(client,name='api_test',**changes):
    response=client.post('/api/v1/experiments',json=dict(spec=dict(SPEC,**changes),experiment_id=name,idempotency_key=name),headers=HEADERS)
    assert response.status_code==201,response.text
    return response.json()


def run(client,d,action='run',**kwargs):
    return client.post(f"/api/v1/experiments/{d['experiment_id']}/{action}",json=dict(config_fingerprint=d['config_fingerprint'],**kwargs),headers=HEADERS)


def test_health_and_configured_models_are_not_account_verified(client):
    assert client.get('/api/v1/health').json()['live_execution_enabled'] is False
    models=client.get('/api/v1/models').json()
    assert models['account_verified'] is False and models['embedding']['lazy'] is True


def test_historical_snapshots_canonical_and_not_summed(client):
    response=client.get('/api/v1/experiments').json()
    values={r['experiment_id']:r for r in response['items']}
    assert response['canonical_experiment']=='task05' and response['overlapping_snapshots']
    assert [values[k]['counts']['evaluation_records'] for k in ['task04a','task04b','task05']]==[10,198,200]
    assert values['task05']['counts']['cases']==50 and values['task05']['canonical']


def test_actual_results_pagination_filters_and_stable_order(client):
    a=client.get('/api/v1/experiments/task05/results?limit=100').json()
    b=client.get('/api/v1/experiments/task05/results?limit=100&offset=100').json()
    assert a['total']==b['total']==200 and len(a['items']+b['items'])==200
    keys=[r['judge_request_fingerprint'] for r in a['items']+b['items']]
    assert len(set(keys))==200
    row=a['items'][0]
    response=client.get('/api/v1/experiments/task05/results',params={'candidate':row['candidate_model'],'judge':row['judge_model'],
        'domain':row['domain'],'reasoning':row['reasoning_type'],'disagreement_min':row['absolute_disagreement'],'disagreement_max':row['absolute_disagreement']})
    assert response.status_code==200 and response.json()['total']>=1
    assert a==client.get('/api/v1/experiments/task05/results?limit=100').json()
    assert 'request_payload' not in row


def test_research_metrics_reuse_and_cross_judge(client):
    value=client.get('/api/v1/experiments/task05/metrics').json()
    assert not value['computed_on_request']
    assert value['metrics']['summary']['n_included']==200
    assert value['metrics']['cross_judge']['n_matched_responses']==100
    assert 'score_exactly_one_rate' in value['metrics']['cross_judge']['judges'][0]


def test_dataset_case_provenance_and_pagination(client):
    assert client.get('/api/v1/datasets').json()['items'][0]['case_count']==50
    data=client.get('/api/v1/datasets/authored_v1/cases?limit=2').json()
    assert data['total']==50 and len(data['items'])==2 and data['items'][0]['narrative']
    assert data['provenance']['reference_status']=='DRAFT_UNVERIFIED'
    assert client.get('/api/v1/datasets/reddit').status_code==404


def test_benchmark_values_match_actual_source_and_artifacts(client):
    actual=json.loads((ROOT/'docs/task06/BENCHMARK_RESULTS.json').read_text())
    value=client.get('/api/v1/benchmarks/task06').json()
    assert value['measurements']==actual
    data=client.get('/api/v1/benchmarks/task06/artifacts').json()
    assert data['total']==19 and data['provenance']['execution_kind']=='ACTUAL_HARDWARE_BENCHMARK'
    assert sum(r['filename'].endswith(('.png','.svg')) for r in data['items'])==18
    assert client.get(data['items'][0]['url']).status_code==200


def test_safe_research_artifact_access(client):
    data=client.get('/api/v1/experiments/task05/artifacts?limit=1').json()
    assert data['total']>0
    r=client.get(data['items'][0]['url'])
    assert r.status_code==200 and 'attachment' in r.headers['content-disposition']
    assert r.headers['x-content-type-options']=='nosniff'
    assert client.get('/api/v1/experiments/task05/artifacts/'+'0'*24).status_code==404


def test_plan_counts_fingerprint_and_no_execution(client):
    before=list(client.app.state.repo.state.glob('api_*'))
    p=client.post('/api/v1/experiments/plan',json=SPEC)
    assert p.status_code==200
    data=p.json()
    assert data['expected_completions']==2 and data['semantic_comparisons']==data['planned_evaluation_records']==1
    assert data['attempt_budget']==4 and not data['auto_execution']
    assert list(client.app.state.repo.state.glob('api_*'))==before
    d=create(client)
    assert data['config_fingerprint']==d['config_fingerprint']
    assert client.get('/api/v1/experiments/api_test/status').json()['lifecycle']=='PLANNED'


def test_idempotent_creation_and_conflicting_key(client):
    d=create(client)
    payload=dict(spec=SPEC,experiment_id='api_test',idempotency_key='api_test')
    assert client.post('/api/v1/experiments',json=payload,headers=HEADERS).status_code==200
    payload['spec']=dict(SPEC,max_attempts=1)
    assert client.post('/api/v1/experiments',json=payload,headers=HEADERS).status_code==409


def test_mock_foreground_complete_and_idempotent_run(client):
    d=create(client);r=run(client,d)
    assert r.status_code==200 and r.json()['lifecycle']=='COMPLETED'
    assert r.json()['attempts']==2 and r.json()['jobs']['completed']==3
    assert run(client,d).json()['already_completed']
    result=client.get('/api/v1/experiments/api_test/results').json()
    assert result['total']==1 and result['items'][0]['synthetic'] and result['provenance']['execution_kind']=='MOCK'
    assert client.get('/api/v1/experiments/task05/results').json()['total']==200
    assert client.get('/api/v1/experiments/api_test/metrics').json()['metrics']['summary']['n_evaluations']==1


def test_retry_budget_uses_existing_ledger(client):
    d=create(client,mock_scenario='RETRY_ONCE');r=run(client,d).json()
    assert r['lifecycle']=='COMPLETED' and r['attempts']==3
    assert run(client,d).json()['attempts']==3


def test_unknown_outcome_never_retried(client):
    d=create(client,mock_scenario='UNKNOWN_ONCE');r=run(client,d).json()
    assert r['lifecycle']=='UNKNOWN_OUTCOME' and r['unknown_outcomes']==1
    assert r['jobs']['blocked']==2
    assert run(client,d,'resume').status_code==409
    assert client.get('/api/v1/experiments/api_test/status').json()['attempts']==1


def test_exhausted_budget_and_blocked_dependencies(client):
    d=create(client,mock_scenario='EXHAUSTED');r=run(client,d).json()
    assert r['lifecycle']=='EXHAUSTED' and r['attempts']==2
    assert r['jobs']['failed']==1 and r['jobs']['blocked']==2
    assert run(client,d,'resume').json()['attempts']==2


def test_deadline_stops_between_jobs_and_resume_reuses_success(client,monkeypatch):
    d=create(client,mock_step_seconds=.25)
    # Exercise timeout during an actual in-flight mock, independent of Windows
    # fsync/thread-start latency. Keep all original recovery assertions intact.
    from types import SimpleNamespace
    from backend import main
    ledger=client.app.state.repo.directory(d['experiment_id'])/'mock_provider_attempts.jsonl'
    started=time.monotonic()
    with monkeypatch.context() as controlled:
        controlled.setattr(main,'time',SimpleNamespace(monotonic=lambda:started+.2 if ledger.exists() else started))
        r=run(client,d,max_runtime_seconds=.1)
    assert r.status_code==408
    status=client.get('/api/v1/experiments/api_test/status').json()
    assert status['lifecycle']=='INTERRUPTED' and status['attempts']==1 and status['unknown_outcomes']==0
    final=run(client,d,'resume').json()
    assert final['lifecycle']=='COMPLETED' and final['attempts']==2


def test_single_writer_concurrency_and_status_access(client):
    a=create(client,'api_a',mock_step_seconds=.25);b=create(client,'api_b')
    result=[];thread=threading.Thread(target=lambda:result.append(run(client,a)))
    thread.start()
    for _ in range(200):
        status=client.get('/api/v1/experiments/api_a/status')
        assert status.status_code==200,status.text
        if status.json()['foreground_active']:break
        time.sleep(.01)
    assert run(client,b).status_code==409
    assert client.get('/api/v1/health').status_code==200
    for _ in range(10):
        assert client.get('/api/v1/experiments/api_a/status').status_code==200
    thread.join(15);assert not thread.is_alive() and result[0].json()['lifecycle']=='COMPLETED'


def test_resume_rejects_tampered_config_and_changed_fingerprint(client):
    d=create(client)
    assert run(client,dict(d,config_fingerprint='0'*64)).status_code==409
    p=client.app.state.repo.directory('api_test')/'definition.json'
    value=json.loads(p.read_text());value['configuration']['spec']['max_attempts']=1
    p.write_text(json.dumps(value))
    assert run(client,d).status_code==409


def test_stale_running_state_recovers_without_budget_reset(client):
    d=create(client)
    client.app.state.repo.write(client.app.state.repo.directory('api_test')/'state.json',{'status':'RUNNING'})
    assert client.get('/api/v1/experiments/api_test/status').json()['recovery_required']
    assert run(client,d,'resume').json()['lifecycle']=='COMPLETED'


@pytest.mark.parametrize('path',['/api/v1/experiments','/api/v1/experiments/task05/run','/api/v1/experiments/task05/resume'])
def test_execution_auth_required(client,path):
    assert client.post(path,json={}).status_code==401


def test_historical_read_only_and_live_disabled(client):
    r=client.post('/api/v1/experiments/task05/run',json={'config_fingerprint':'0'*64},headers=HEADERS)
    assert r.status_code==409
    d=create(client,execution_kind='LIVE')
    assert run(client,d).status_code==403


def test_live_switch_alone_cannot_authorize_provider_calls(tmp_path):
    c=TestClient(create_app(Settings(state_dir=tmp_path/'enabled',operator_token=TOKEN,live_enabled=True)))
    d=create(c,execution_kind='LIVE')
    assert run(c,d).status_code==409


@pytest.mark.parametrize('patch',[{'max_attempts':True},{'mock_step_seconds':'0.1'}, {'mock_step_seconds':True},
    {'case_ids':['AUTHORED_V1_F03_B']*2},{'candidate_aliases':['unknown']},{'judge_profiles':['unknown']},
    {'attempt_budget':1},{'unknown':'TOKEN_VALUE_MUST_NOT_ECHO'},{'case_ids':['../private']},
    {'experiment_mode':'SCIENTIFIC_VALIDATION'}])
def test_strict_invalid_specs_and_scientific_gate(client,patch):
    r=client.post('/api/v1/experiments/plan',json=dict(SPEC,**patch))
    assert r.status_code in {409,422} and 'error' in r.json()
    assert 'TOKEN_VALUE_MUST_NOT_ECHO' not in r.text


@pytest.mark.parametrize('path',['/api/v1/experiments/task05/results?limit=101',
    '/api/v1/datasets?offset=-1','/api/v1/experiments/task05/results?disagreement_min=.8&disagreement_max=.2',
    '/api/v1/experiments/task05/results?disagreement_min=NaN','/api/v1/datasets/%2e%2e%2f.env',
    '/api/v1/experiments/task05/artifacts/%2e%2e%2f.env'])
def test_pagination_range_and_traversal_rejected(client,path):assert client.get(path).status_code in {404,409,422}


def test_body_limit_chunked_invalid_host_and_cors(client):
    assert client.post('/api/v1/experiments/plan',content=b'x'*65537).status_code==413
    assert client.post('/api/v1/experiments/plan',content=iter([b'x'*40000,b'x'*40000])).status_code==413
    assert client.get('/api/v1/health',headers={'host':'evil.example'}).json()['error']['code']=='INVALID_HOST'
    response=client.options('/api/v1/experiments',headers={'Origin':'https://evil.example','Access-Control-Request-Method':'POST'})
    assert 'access-control-allow-origin' not in response.headers
    with pytest.raises(ValueError):Settings(cors_origins=('*',))


def test_no_secret_or_raw_provider_logs_exposed(client):
    d=create(client);run(client,d)
    for path in ['/api/v1/models','/api/v1/health','/api/v1/experiments/api_test/logs','/api/v1/experiments/task05/logs']:
        text=client.get(path).text
        assert TOKEN not in text and 'GROQ_API_KEY' not in text
    assert client.get('/api/v1/experiments/task05/logs').json()['items']==[]


def test_cooperative_provider_guard_reserves_nothing_after_stop(tmp_path):
    from Scripts.execution_control import scope,ExecutionStopped
    from Scripts.attempt_budget import BudgetedClient
    from unittest.mock import Mock
    control=threading.Event();control.set()
    client=BudgetedClient(Mock(),tmp_path/'guard.jsonl','x',2,1)
    with scope(control),pytest.raises(ExecutionStopped):client.create(model='MOCK')
    assert not client.rows and not client.path.exists()


def test_independent_execution_services_share_os_writer_lock(tmp_path):
    from backend.execution import SingleWriter
    from backend.repository import ApiError
    first=SingleWriter(tmp_path/'writer.lock');second=SingleWriter(tmp_path/'writer.lock')
    with first.acquire():
        with pytest.raises(ApiError) as exc:
            with second.acquire():pass
        assert exc.value.code=='EXECUTION_BUSY'
    with second.acquire():pass


def test_stale_lifecycle_with_unknown_ledger_cannot_redispatch(client):
    d=create(client,mock_scenario='UNKNOWN_ONCE')
    assert run(client,d).json()['lifecycle']=='UNKNOWN_OUTCOME'
    repo=client.app.state.repo
    repo.write(repo.directory('api_test')/'state.json',dict(status='RUNNING'))
    after=run(client,d,'resume').json()
    assert after['lifecycle']=='UNKNOWN_OUTCOME' and after['attempts']==1


def test_credentials_cannot_become_logged_experiment_identifiers(client):
    marker='gsk_'+'FAKE_ONLY_'*3
    r=client.post('/api/v1/experiments',json=dict(spec=SPEC,experiment_id='api_'+marker,idempotency_key='credential-id-test'),headers=HEADERS)
    assert r.status_code==422 and marker not in r.text
    r=client.post('/api/v1/experiments/plan',json=dict(SPEC,authorization_profile=marker))
    assert r.status_code==422 and marker not in r.text
