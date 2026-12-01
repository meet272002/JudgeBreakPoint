"""Synthetic stage orchestration; no real provider dispatch or owner receipt."""
from copy import deepcopy
import pytest
from Scripts.common import ROOT,ContractError,strict_loads
from Scripts.identity import fingerprint
from Scripts.sheshnag_budget import estimate_budget
from Scripts.sheshnag_experiment import Experiment,plan
from Scripts.sheshnag_stage_a import StageA,SCHEMA,owner_check,make_runtime_plan
from tests.test_sheshnag_task10b import server,client,cases,CATALOGUE,Encoder,polling


@pytest.fixture
def stage(client,cases,tmp_path):
    inputs=[]
    for i in range(15):
        row=deepcopy(cases[i%3]);row.update(case_id=f'SYNTHETIC_SCALE_{i}',source_id=f'SYNTHETIC_SCALE_{i}',narrative=f'Synthetic narrator {i} chose the blue door.')
        inputs.append(row)
    planned=plan(inputs[:3],['test-candidate'],['test-judge'],CATALOGUE,mock=True,bounded=True)
    config=planned['configuration'];config.update(schema=SCHEMA,case_content_sha256=fingerprint(inputs),case_ids=[c['case_id'] for c in inputs],resource_budget=estimate_budget(inputs,1,1))
    planned['counts'].update(candidates=15,judges=15,semantic_comparisons=15,provider_completions=30,merged_records=15)
    planned['config_sha256']=fingerprint(config)
    seed=Experiment(client,tmp_path/'wire',planned,inputs)
    config['candidate_wire_sha256']=fingerprint(seed.candidates()[0][1])
    planned['config_sha256']=fingerprint(config)
    return StageA(client,tmp_path/'stage',planned,inputs)


def test_thirty_call_stage_keeps_six_row_chunks_and_all_semantics(stage,server):
    assert [len(wire) for _,wire in stage.candidates()]==[6,6,3]
    encoder=Encoder();result=stage.run(authorized=True,poll=polling(),sentence_model=encoder)
    assert result['counts']['provider_completions']==30
    assert result['counts']['merged_records']==15
    assert server.calls['POST batches']==6 and encoder.calls==6
    before=server.calls.copy()
    assert stage.run(authorized=False)==result and server.calls==before and encoder.calls==6


def test_server_rejection_stops_stage_without_retry_or_judge(stage,server):
    server.fail_candidates=True
    with pytest.raises(ContractError,match='coverage'):stage.run(authorized=True,poll=polling(),sentence_model=Encoder())
    assert server.calls['POST batches']==1
    assert not (stage.directory/'completion.json').exists()
    assert not list(stage.directory.glob('judge*.batch.json'))


def test_manifest_payload_and_total_budget_are_not_silently_changed(stage):
    stage.config['candidate_wire_sha256']='SYNTHETIC_CHANGED'
    with pytest.raises(ContractError,match='payload changed'):stage.candidates()


def test_exact_owner_scope_required_without_invented_quota_balance():
    manifest=strict_loads((ROOT/'docs/task12b/STAGE_A_MANIFEST.json').read_text())
    receipt=dict(config_sha256=manifest['config_sha256'],owner_authorized=True,approved_by='SYNTHETIC_TEST_ONLY',nominal_success_cap=30,case_cap=15,candidate_cap=15,judge_cap=15,semantic_cap=15,merged_cap=15,upstream_attempt_cap=90,estimated_token_cap=344208,application_retries=0,financial_charge_cap=0)
    assert owner_check(manifest,receipt)
    assert 'remaining_quota' not in receipt
    for changes in [dict(nominal_success_cap=100),dict(financial_charge_cap=1),dict(application_retries=1),dict(owner_authorized=False),dict(config_sha256='OTHER')]:
        with pytest.raises(ContractError):owner_check(manifest,dict(receipt,**changes))


def test_runtime_plan_rejects_judge_schema_drift(monkeypatch):
    from Scripts.common import read_jsonl
    from Scripts import run_judge
    manifest=strict_loads((ROOT/'docs/task12b/STAGE_A_MANIFEST.json').read_text())
    actual=ROOT/'docs/task12br/actual_stage_a/run_context.json'
    if not actual.exists():pytest.skip('Actual stage evidence not available')
    catalogue=strict_loads(actual.read_text())['catalogue']
    cases=read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0];by_id={c['case_id']:c for c in cases}
    selected=[by_id[cid] for cid in manifest['configuration']['case_ids']]
    assert make_runtime_plan(manifest,selected,catalogue)['counts']['provider_completions']==30
    monkeypatch.setattr(run_judge,'RESPONSE_FORMAT',{'type':'json_object'})
    with pytest.raises(ContractError,match='strict judge schema changed'):
        make_runtime_plan(manifest,selected,catalogue)


def test_one_owner_approval_cannot_open_a_new_runtime_run(tmp_path):
    from Scripts.sheshnag_stage_a import bind_runtime_plan
    path=tmp_path/'runtime_plan.json';config=dict(schema='SYNTHETIC_TEST_ONLY',embedding_revision='SYNTHETIC_FIRST')
    first=dict(configuration=config,config_sha256=fingerprint(config))
    bind_runtime_plan(first,path);before=path.read_bytes();bind_runtime_plan(first,path)
    changed=dict(config,embedding_revision='SYNTHETIC_CHANGED')
    with pytest.raises(ContractError,match='already bound'):
        bind_runtime_plan(dict(configuration=changed,config_sha256=fingerprint(changed)),path)
    assert path.read_bytes()==before
