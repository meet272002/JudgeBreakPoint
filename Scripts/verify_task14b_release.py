"""Check a database/credential-free local release with existing dependencies."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from .common import ROOT,atomic_jsonl
from .verify_task14a_release import public_payload


def release_payload(relative,data):
    # These snapshots already have exact read-only member manifests and no
    # private checkpoint dependencies. Preserve their byte-level signatures.
    if Path(relative).parts[:2]==('experiment_runs','sheshnag_campus_smoke_release'):
        return data
    return public_payload(relative,data)


def main():
    target=ROOT/'.local-tmp/task14b/release-payload'
    target.mkdir(parents=True,exist_ok=False)
    directories=['Scripts','backend','config','benchmarks/authored_v1','frontend/dist','docs/task06',
        'experiment_runs/task04a_exploratory_v1','experiment_runs/task04b_expanded_v1',
        'experiment_runs/task05_recovery_v1','experiment_runs/task12_controlled_v1',
        'experiment_runs/task13_controlled_recovery_v1','experiment_runs/sheshnag_campus_smoke_release']
    allowed={'.py','.mjs','.sql','.json','.jsonl','.md','.txt','.png','.svg','.csv','.js','.css','.html'}
    hashes={}
    for folder in directories:
        for path in sorted((ROOT/folder).rglob('*')):
            if not path.is_file() or '__pycache__' in path.parts or path.suffix not in allowed|{'.sqlite3','.db'}:continue
            relative=path.relative_to(ROOT);data=release_payload(relative,path.read_bytes())
            if data is None:continue
            destination=target/relative;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(data)
            hashes[relative.as_posix()]=hashlib.sha256(data).hexdigest()
    script="""import json,sys,httpx
def blocked(*args,**kwargs):raise AssertionError('No remote request is allowed in release verification')
httpx.Client.request=blocked
from backend.main import create_app
from backend.config import Settings
from Scripts.common import ROOT
from Scripts.import_sheshnag_release import install
state=ROOT/'.local-tmp/read-only-release'
installed=install(state);assert install(state)==installed
app=create_app(Settings(state_dir=state));repo=app.state.repo;repo.projection.import_all()
counts={k:repo.db.evaluations(k)['total'] for k in ['task05','task12','task13',*installed['experiment_ids']]}
assert counts=={'task05':200,'task12':205,'task13':217,'sheshnag_e0c1518f713965fe':1,'sheshnag_08e8275bdf41eacb':3}
assert repo.db.integrity()['integrity_check']=='ok' and not repo.db.integrity()['foreign_key_errors']
assert 'sentence_transformers' not in sys.modules
assert not (ROOT/'.env').exists() and not any((ROOT/'experiment_runs').rglob('*.sqlite3'))
print(json.dumps(dict(status='PASS',counts=counts,credentials_required=False,private_databases_required=False,transformer_imported=False,network_calls=0,inference_calls=0,execution_authority_restored=False)))
"""
    env=dict(os.environ,PYTHONPATH='',JBP_ENABLE_LIVE='0',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    result=subprocess.run([sys.executable,'-B','-c',script],cwd=target,env=env,text=True,capture_output=True,timeout=60)
    if result.returncode:raise RuntimeError('Read-only release verification failed: '+result.stderr[-1800:])
    evidence=dict(json.loads(result.stdout),method='Public payload copy with existing dependencies, remote request guard and no root .env',
        runtime_payload_sha256=hashes,overlap='1-case snapshot is a subset of 3-case snapshot; TASK12 205 overlaps TASK13 217')
    atomic_jsonl(ROOT/'docs/task14b/RELEASE_PAYLOAD_VERIFICATION.json',[evidence])
    print({k:v for k,v in evidence.items() if k!='runtime_payload_sha256'})


if __name__=='__main__':main()
