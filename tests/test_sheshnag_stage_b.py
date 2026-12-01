"""Bounded Stage B orchestration; all inference uses synthetic MockTransport."""
from copy import deepcopy
import httpx
import pytest
from Scripts.common import ROOT,ContractError,strict_loads
from Scripts.identity import fingerprint
from Scripts.sheshnag import Configuration
from Scripts.sheshnag_budget import estimate_budget
from Scripts.sheshnag_experiment import Experiment,plan
from Scripts.sheshnag_stage_a import SCHEMA
from Scripts.sheshnag_stage_b import StageB,MeasuredClient,owner_check,runtime_plan,records
from tests.test_sheshnag_task10b import server,client,cases,CATALOGUE,Encoder,polling


@pytest.fixture
def stage_b(client,cases,tmp_path):
    inputs=[]
    for i in range(32):
        row=deepcopy(cases[i%3]);row.update(case_id=f'SYNTHETIC_STAGE_B_{i}',source_id=f'SYNTHETIC_STAGE_B_{i}',narrative=f'Synthetic narrator {i} chose the blue door.')
        inputs.append(row)
    planned=plan(inputs[:3],['test-candidate'],['test-judge'],CATALOGUE,mock=True,bounded=True)
    config=planned['configuration'];config.update(schema=SCHEMA,case_content_sha256=fingerprint(inputs),case_ids=[c['case_id'] for c in inputs],resource_budget=estimate_budget(inputs,1,1))
    planned['counts'].update(candidates=32,judges=32,semantic_comparisons=32,provider_completions=64,merged_records=32)
    planned['config_sha256']=fingerprint(config)
    seed=Experiment(client,tmp_path/'wire',planned,inputs)
    config['candidate_wire_sha256']=fingerprint(seed.candidates()[0][1]);planned['config_sha256']=fingerprint(config)
    return StageB(client,tmp_path/'stage_b',planned,inputs)


def test_exact_64_calls_12_batches_and_zero_dispatch_resume(stage_b,server):
    assert [len(w) for _,w in stage_b.candidates()]==[6,6,6,6,6,2]
    encoder=Encoder();result=stage_b.run(authorized=True,poll=polling(),sentence_model=encoder)
    assert result['synthetic'] is True and result['counts']['provider_completions']==64
    assert server.calls['POST batches']==12
    assert len(records(stage_b.directory/'all_judges.merged.jsonl'))==32
    assert {r['phase'] for r in records(stage_b.directory/'local_phase_timings.jsonl')}=={'full_local_semantic_stage','merge'}
    before=server.calls.copy();encodings=encoder.calls
    assert stage_b.run(authorized=False)==result
    assert server.calls==before and encoder.calls==encodings


def test_stage_b_failure_never_dispatches_judges_or_retries(stage_b,server):
    server.fail_candidates=True
    with pytest.raises(ContractError):stage_b.run(authorized=True,poll=polling(),sentence_model=Encoder())
    assert server.calls['POST batches']==1
    assert not list(stage_b.directory.glob('judge*.batch.json'))
    assert not (stage_b.directory/'completion.json').exists()


def test_stage_b_unknown_post_retains_reservation(stage_b,server):
    from Scripts.sheshnag import UnknownOutcome
    server.timeout_create=True
    with pytest.raises(UnknownOutcome):stage_b.run(authorized=True,poll=polling(),sentence_model=Encoder())
    with pytest.raises(UnknownOutcome):stage_b.run(authorized=True,poll=polling(),sentence_model=Encoder())
    assert server.calls['POST batches']==1


def test_stage_b_actual_judge_wire_cannot_exceed_reservation(stage_b):
    stage_b.config['resource_budget']['judge_group_tokens']=0
    candidates=[dict(job,model_response='Synthetic answer.') for jobs,_ in stage_b.candidates() for job in jobs]
    with pytest.raises(ContractError,match='reservation'):stage_b.judges(candidates)


def manifest_and_receipt():
    manifest=strict_loads((ROOT/'docs/task12b_stage_b/STAGE_B_MANIFEST.json').read_text())
    receipt=dict(config_sha256=manifest['config_sha256'],owner_authorized=True,new_completions=64,new_cases=32,upstream_attempt_cap=192,estimated_token_cap=756459,application_retries=0,financial_charge_cap=0,approved_by='SYNTHETIC_TEST_ONLY')
    return manifest,receipt


def test_exact_new_scope_cannot_reuse_stage_a_or_accept_partial_approval():
    manifest,receipt=manifest_and_receipt();owner_check(manifest,receipt)
    for delta in [dict(config_sha256='bc47b921607c6d0b8787365df513381441a47842b1d819acf50b45e3ab8deaed'),dict(new_completions=30),dict(owner_authorized=False),dict(estimated_token_cap=344208),dict(application_retries=1),dict(financial_charge_cap=1)]:
        with pytest.raises(ContractError):owner_check(manifest,dict(receipt,**delta))


def test_changed_approved_catalogue_cannot_open_runtime():
    manifest,_=manifest_and_receipt()
    cases=records(ROOT/'benchmarks/authored_v1/cases.jsonl');by_id={r['case_id']:r for r in cases};selected=[by_id[k] for k in manifest['configuration']['case_ids']]
    with pytest.raises(ContractError,match='case/catalogue changed'):runtime_plan(manifest,selected,CATALOGUE)


def test_http_measurement_omits_credentials_and_request_body(server,tmp_path):
    key='SYNTHETIC_STAGE_B_SECRET'
    measured=MeasuredClient(Configuration(key),transport=httpx.MockTransport(server.handle))
    measured.timing_path=tmp_path/'timings.jsonl'
    try:assert measured.models()==CATALOGUE
    finally:measured.close()
    event=records(measured.timing_path)[0]
    assert event['operation']=='models' and event['status']=='PASS' and event['seconds']>=0
    assert key not in measured.timing_path.read_text() and 'Authorization' not in measured.timing_path.read_text()
