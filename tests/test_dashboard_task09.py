"""Essential dashboard read additions; no inference or credentials exposed."""
from tests.test_backend_task07 import client,internal_asyncio_socketpairs


def test_response_detail_real_text_and_rubrics(client):
    row=client.get('/api/v1/experiments/task05/results?limit=1').json()['items'][0]
    detail=client.get('/api/v1/experiments/task05/responses/'+row['candidate_request_fingerprint'])
    assert detail.status_code==200
    value=detail.json()
    assert value['case_id']==row['case_id'] and len(value['candidates'])==2 and len(value['judges'])==4
    assert all(r['model_response'] for r in value['candidates'])
    assert all(r['reason'] and 0<=r['overall_score']<=1 for r in value['judges'])
    assert 'request_payload' not in detail.text and 'operator_token' not in detail.text
    assert client.get('/api/v1/experiments/task05/responses/'+'0'*64).status_code==404
    assert client.get('/api/v1/experiments/task05/responses/not-a-hash').status_code==422


def test_database_safe_status(client):
    value=client.get('/api/v1/database').json()
    assert value['schema_version']==1 and value['integrity_check']=='ok'
    assert value['foreign_key_errors']==[] and value['journal_mode']=='wal'
    assert '.local-tmp' not in str(value) and 'operator_token' not in str(value)


def test_saved_simulation_and_report_allowlist(client):
    value=client.get('/api/v1/benchmarks/task06').json()
    assert 'SIMULATED' in value['scheduler_simulation']['label']
    artifacts=client.get('/api/v1/benchmarks/task06/artifacts?limit=100').json()['items']
    report=next(r for r in artifacts if r['filename']=='TASK06_REPORT.md')
    response=client.get(report['url'])
    assert response.status_code==200 and 'TASK06' in response.text
    assert client.get('/api/v1/benchmarks/task06/artifacts/../../.env').status_code!=200
