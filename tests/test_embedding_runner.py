import importlib
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from Scripts.common import ROOT,ContractError,atomic_jsonl
from Scripts import compute_similarity as similarity
import run_pipeline


def test_device_selection_cpu_cuda_mps():
    fake=SimpleNamespace(cuda=SimpleNamespace(is_available=lambda:False),
                         backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda:False)))
    assert similarity.choose_device(fake)=='cpu'
    fake.cuda.is_available=lambda:True
    assert similarity.choose_device(fake)=='cuda'
    fake.cuda.is_available=lambda:False;fake.backends.mps.is_available=lambda:True
    assert similarity.choose_device(fake)=='mps'


def test_actual_cpu_normalized_cosine():
    import torch
    from sentence_transformers import util
    reference=torch.nn.functional.normalize(torch.tensor([[1.,0.],[0.,1.]]),dim=1)
    answer=torch.nn.functional.normalize(torch.tensor([[1.,0.],[0.,-1.]]),dim=1)
    assert torch.diagonal(util.cos_sim(reference,answer)).tolist()==[1.,-1.]


def test_batch_encoding_failure_accounted():
    model=Mock();model.encode.side_effect=RuntimeError('SYNTHETIC batch failure')
    batch=[dict(reference_answer='SYNTHETIC ref',candidate_response='SYNTHETIC answer') for _ in range(3)]
    result=similarity.process_batch(batch,model)
    assert len(result)==3 and all(r['status']=='failed' for r in result)
    assert all('batch failure' not in str(r) for r in result)


def test_batch_nonfinite_rejected():
    import torch
    model=Mock();model.encode.return_value=torch.tensor([[float('nan'),1.]])
    rows=similarity.process_batch([dict(reference_answer='SYNTHETIC ref',candidate_response='SYNTHETIC answer')],model)
    assert rows[0]['status']=='failed'


def test_embedding_stage_failure_preserves_final(case,candidate,tmp_path):
    cases=tmp_path/'synthetic_cases.jsonl';candidates=tmp_path/'synthetic_candidates.jsonl';out=tmp_path/'synthetic_scores.jsonl'
    atomic_jsonl(cases,[case]);atomic_jsonl(candidates,[candidate]);out.write_text('SYNTHETIC original')
    args=similarity.parse_args(['--cases',str(cases),'--model-outputs',str(candidates),'--output',str(out),'--overwrite','--allow-replace'])
    model=Mock();model.encode.side_effect=RuntimeError('SYNTHETIC fail')
    with pytest.raises(ContractError):similarity.run(args,model)
    assert out.read_text()=='SYNTHETIC original'
    assert 'failed' in Path(str(out)+'.attempts.jsonl').read_text()


def test_similarity_cache_reuse_and_reference_change(case,candidate,tmp_path):
    import torch
    cases=tmp_path/'synthetic_cases.jsonl';candidates=tmp_path/'synthetic_candidates.jsonl';out=tmp_path/'synthetic_scores.jsonl'
    atomic_jsonl(cases,[case]);atomic_jsonl(candidates,[candidate])
    args=similarity.parse_args(['--cases',str(cases),'--model-outputs',str(candidates),'--output',str(out)])
    model=Mock();model.encode.return_value=torch.tensor([[1.,0.]])
    similarity.run(args,model);similarity.run(args,model)
    assert model.encode.call_count==2  # one paired batch, no call on cache hit
    atomic_jsonl(cases,[dict(case,reference_answer='SYNTHETIC changed reference')]);similarity.run(args,model)
    assert model.encode.call_count==4


def test_runner_failure_stops_downstream(monkeypatch,capsys):
    runner=Mock(return_value=SimpleNamespace(returncode=7))
    # Missing input preflight is independent of subprocess behavior; isolate it.
    monkeypatch.setattr(Path,'is_file',lambda self:True)
    with pytest.raises(ContractError):run_pipeline.run_stages(['preprocess_data','generate_cases'],runner=runner)
    assert runner.call_count==1
    args,kwargs=runner.call_args
    assert args[0][0]==sys.executable and args[0][1]=='-u'
    assert kwargs['cwd']==ROOT and kwargs['check'] is False
    output=capsys.readouterr().out
    assert 'START' in output and 'exit=7' in output and 'completed' not in output


def test_runner_empty_required_output_fails(tmp_path,monkeypatch):
    monkeypatch.setattr(run_pipeline,'STAGES',{'SYNTHETIC_STAGE':('synthetic_empty.jsonl',None)})
    monkeypatch.setattr(run_pipeline,'ROOT',tmp_path)
    (tmp_path/'synthetic_empty.jsonl').write_text('')
    with pytest.raises(ContractError):run_pipeline.run_stages(['SYNTHETIC_STAGE'],runner=Mock(return_value=SimpleNamespace(returncode=0)))


def test_runner_invalid_required_merged_output_fails(tmp_path):
    path=tmp_path/'synthetic_invalid.jsonl';atomic_jsonl(path,[{'unexpected':'SYNTHETIC'}])
    with pytest.raises(ContractError):run_pipeline.verify_output('merge_results',path)


def test_runner_external_access_requires_flag():
    with pytest.raises(ContractError):run_pipeline.run_stages(['get_data'])


@pytest.mark.parametrize('name',['get_data','preprocess_data','generate_cases','generate_qa','run_models','run_judge','compute_similarity','merge_results'])
def test_help_from_another_directory_no_side_effects(name,tmp_path):
    env={**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','PYTHONDONTWRITEBYTECODE':'1'}
    env.pop('GROQ_API_KEY',None)
    p=subprocess.run([sys.executable,'-B',str(ROOT/'Scripts'/f'{name}.py'),'--help'],cwd=tmp_path,
                     env=env,capture_output=True,text=True,timeout=10)
    assert p.returncode==0,p.stderr
    assert 'usage:' in p.stdout.lower() and list(tmp_path.iterdir())==[]


def test_imports_do_not_load_clients_models_or_touch_files(tmp_path):
    code="""import sys, pathlib, socket
def blocked(*a,**kw): raise AssertionError('network forbidden')
socket.socket.connect=blocked
sys.path.insert(0,sys.argv[1])
from Scripts import get_data,preprocess_data,generate_cases,generate_qa,run_models,run_judge,compute_similarity,merge_results
import run_pipeline
assert not any(x in sys.modules for x in ['torch','datasets','groq','sentence_transformers','dotenv'])
assert list(pathlib.Path('.').iterdir())==[]
"""
    p=subprocess.run([sys.executable,'-B','-c',code,str(ROOT)],cwd=tmp_path,capture_output=True,text=True,timeout=10)
    assert p.returncode==0,p.stderr


def test_root_relative_input_paths_independent_of_cwd(tmp_path,monkeypatch):
    from Scripts.common import project_path
    monkeypatch.chdir(tmp_path)
    assert project_path('data/cases/reddit_cases.jsonl')==ROOT/'data/cases/reddit_cases.jsonl'
