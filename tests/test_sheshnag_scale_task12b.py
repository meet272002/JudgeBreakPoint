"""Offline planning checks against preserved authored inputs and actual smoke IDs."""
from copy import deepcopy
import json
import pytest
from tests.test_backend_task07 import internal_asyncio_socketpairs
from Scripts.common import ROOT, ContractError, read_jsonl, strict_loads
from Scripts.sheshnag_scale_plan import build


@pytest.fixture
def inputs():
    source=ROOT/'.local-tmp/sheshnag/runs/08e8275bdf41eacb8198aa4d9ffeb0d0bcd9bf1dffcfbed65fff692e4bdcd46b'
    if not source.exists():
        pytest.skip('Private actual campus baseline is intentionally excluded from review archives')
    cases,bad=read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')
    variants,bad2=read_jsonl(ROOT/'benchmarks/authored_v1/controlled_responses/author_key.jsonl')
    completed,bad3=read_jsonl(source/'candidate.jsonl')
    assert not (bad or bad2 or bad3)
    catalogue=strict_loads((source/'run_context.json').read_text())['catalogue']
    return cases,variants,catalogue,completed


def test_stage_a_exact_new_scope_and_no_reference_leak(inputs):
    p,chunks=build(*inputs)
    assert p['counts']['nominal_new_completions']==30
    assert p['counts']['unique_cases']==p['counts']['distinct_families']==15
    assert [len(c) for c in chunks]==[6,6,3]
    assert not set(p['configuration']['case_ids']) & set(p['configuration']['reused_smoke_case_ids'])
    assert p['configuration']['execution_authorized'] is False
    assert p['configuration']['execution_dispatch_supported'] is False
    by_id={c['case_id']:c for c in inputs[0]}
    for cid,row in zip(p['configuration']['case_ids'],[r for chunk in chunks for r in chunk]):
        assert by_id[cid]['reference_answer'] not in json.dumps(row['body']['messages'])
    assert build(*inputs)==(p,chunks)


def test_controlled_duplicate_is_not_an_independent_input(inputs):
    p,_=build(*inputs)
    assert p['controlled_source_variants']==109
    assert p['controlled_unique_prompt_groups']==108
    assert p['controlled_unique_answer_texts']==108
    assert p['controlled_unique_cases']==12
    assert sum(len(g['variant_ids']) for g in p['controlled_groups'])==109
    assert sum(len(g['variant_ids'])>1 for g in p['controlled_groups'])==1


def test_changed_catalogue_or_completed_identity_blocks_reuse(inputs):
    cases,variants,catalogue,completed=inputs
    changed=deepcopy(catalogue);changed['data'][0]['source_revision']='SYNTHETIC_CHANGED_PIN'
    with pytest.raises(ContractError,match='reuse is ineligible'):
        build(cases,variants,changed,completed)
    wrong=deepcopy(completed);wrong[0]['request_fingerprint']='SYNTHETIC_WRONG'
    with pytest.raises(ContractError,match='reuse is ineligible'):
        build(cases,variants,catalogue,wrong)


def test_dashboard_does_not_infer_live_capacity_from_registrations(tmp_path,internal_asyncio_socketpairs):
    from fastapi.testclient import TestClient
    from backend.config import Settings
    from backend.main import create_app
    with TestClient(create_app(Settings(state_dir=tmp_path/'api'))) as api:
        result=api.get('/api/v1/providers/sheshnag').json()
        assert result['registered_actual_experiments']==[]
        assert result['remote_verification']=='NO_ACTUAL_RUN_REGISTRATION'
        assert result['current_remote_capacity']=='NOT_CHECKED_BY_DASHBOARD'
        assert result['network_called'] is False
