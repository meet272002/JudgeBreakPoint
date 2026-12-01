"""Focused deployment checks. Existing application and inference are unchanged."""
import json
from tests.test_backend_task07 import client,internal_asyncio_socketpairs


def test_static_dashboard_and_api_keep_authentication(client):
    from deployment.application import attach_dashboard
    attach_dashboard(client.app)
    response=client.get('/')
    assert response.status_code==200 and 'JudgeBreakPoint' in response.text
    assert client.get('/api/v1/health').json()['live_execution_enabled'] is False
    assert client.get('/api/v1/experiments',params={'limit':1}).json()['total']>=3
    assert client.get('/.env').status_code==404
    assert client.get('/.local-tmp/backend/operator.token').status_code==404
    assert client.post('/api/v1/experiments',json={}).status_code==401


def test_preflight_does_not_disclose_configured_token(monkeypatch):
    from deployment.preflight import inspect
    value='SYNTHETIC_PRIVATE_OPERATOR_FOR_OFFLINE_TEST'
    monkeypatch.setenv('JBP_OPERATOR_TOKEN',value)
    result=inspect()
    assert result['operator_configured'] and value not in json.dumps(result)
    assert result['embedding']['offline_only'] and len(result['embedding']['revision'])==40


def test_derived_common_pins_and_explicit_torch_profiles():
    from deployment.derive_lock import content,ROOT
    text=content()
    assert text==(ROOT/'deployment/requirements-linux-common.txt').read_text()
    assert 'torch==2.10.0\n' in text and 'torch==2.10.0+cpu' not in text
    assert 'sys_platform == "win32"' in text
    assert 'torch==2.10.0+cpu' in (ROOT/'deployment/requirements-torch-cpu.txt').read_text()
    assert 'torch==2.10.0+cu128' in (ROOT/'deployment/requirements-torch-cu128.txt').read_text()


def test_preflight_detects_installed_but_wrong_dependency(monkeypatch):
    from deployment import preflight
    original=preflight.metadata.version
    monkeypatch.setattr(preflight.metadata,'version',lambda name:'0.0' if name=='numpy' else original(name))
    result=preflight.inspect()
    assert any(r['package']=='numpy' and r['actual']=='0.0' for r in result['pin_mismatches'])
