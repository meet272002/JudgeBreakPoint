"""Measure fresh-process imports and small synthetic tensors, never models."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def probe(args, timeout=120):
    import os
    env={**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','PYTHONDONTWRITEBYTECODE':'1'}
    try:
        p=subprocess.run([sys.executable,*args],cwd=ROOT,capture_output=True,text=True,env=env,timeout=timeout)
        return dict(exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr)
    except subprocess.TimeoutExpired:
        return dict(exit_code=None,stdout='',stderr='TIMEOUT')


if __name__=='__main__':
    evidence=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),python=sys.version,
                  executable=sys.executable,prefix=sys.prefix,base_prefix=sys.base_prefix,imports={},cli={})
    for module in ['datasets','groq','dotenv','torch','sentence_transformers']:
        code=f'import time,importlib,json; t=time.perf_counter(); m=importlib.import_module({module!r}); print(json.dumps(dict(module={module!r},seconds=time.perf_counter()-t,version=getattr(m,"__version__",None))))'
        evidence['imports'][module]=probe(['-B','-c',code])
    code='''import torch,json
a=torch.tensor([[1.,2.],[3.,4.]])
r={'torch_version':torch.__version__,'cuda_build':torch.version.cuda,'cuda_available':torch.cuda.is_available(),'cpu_tensor_result':(a@a).tolist(),'cuda_tensor_status':'NOT TESTED — CUDA unavailable'}
if torch.cuda.is_available():
 r.update(device_name=torch.cuda.get_device_name(0),gpu_memory_bytes=list(torch.cuda.mem_get_info(0)))
 b=a.to('cuda'); result=b@b; torch.cuda.synchronize()
 r.update(cuda_tensor_result=result.cpu().tolist(),cuda_tensor_status='PASS')
print(json.dumps(r))'''
    evidence['tensor_probe']=probe(['-B','-c',code])
    for name in ['get_data','preprocess_data','generate_cases','generate_qa','run_models','run_judge','compute_similarity','merge_results']:
        evidence['cli'][name]=probe(['-B',str(ROOT/'Scripts'/f'{name}.py'),'--help'],timeout=10)
    evidence['cli']['runner']=probe(['-B',str(ROOT/'run_pipeline.py'),'--help'],timeout=10)
    evidence['pip_check']=probe(['-m','pip','check'])
    (HERE/'runtime_verification.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    print(json.dumps(evidence,indent=2))
    sys.exit(0 if all(v['exit_code']==0 for section in ['imports','cli'] for v in evidence[section].values())
             and evidence['pip_check']['exit_code']==0 and evidence['tensor_probe']['exit_code']==0 else 1)
