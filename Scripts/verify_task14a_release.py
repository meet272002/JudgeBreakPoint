"""Verify database-free read-only release payload with existing dependencies.

This is packaging policy, not an experimental result transformation. Workspace
checkpoints and registrations are never edited. Public result bytes stay intact.
"""
import hashlib,json,os,subprocess,sys
from pathlib import Path
from .common import ROOT,atomic_jsonl


def public_payload(relative,data):
    relative=Path(relative)
    if 'job_results' in relative.parts or any('.previous-' in p or '.staging-' in p for p in relative.parts):return None
    if 'experiment_runs' not in relative.parts:return data
    if ('job_results' in relative.parts or relative.name=='checkpoint.json'
        or relative.suffix in ('.sqlite3','.db') or '.sqlite3-' in relative.name):return None
    if relative.name=='registration.json':
        marker=json.loads(data)
        omitted=[n for n in marker.get('files',{}) if Path(n).name=='checkpoint.json' or Path(n).suffix in ('.sqlite3','.db') or 'job_results' in Path(n).parts]
        for n in omitted:marker['files'].pop(n)
        marker['release_omitted_private_state']=omitted
        return (json.dumps(marker,ensure_ascii=False,sort_keys=True)+'\n').encode('utf-8')
    return data


def main():
    target=ROOT/'.local-tmp/task14a/release-payload'
    target.mkdir(parents=True,exist_ok=False)
    directories=['Scripts','backend','config','benchmarks/authored_v1','frontend/dist','docs/task06',
        'experiment_runs/task04a_exploratory_v1','experiment_runs/task04b_expanded_v1','experiment_runs/task05_recovery_v1',
        'experiment_runs/task12_controlled_v1','experiment_runs/task13_controlled_recovery_v1']
    allowed={'.py','.mjs','.sql','.json','.jsonl','.md','.txt','.png','.svg','.csv','.js','.css','.html'}
    hashes={};omitted=[]
    for folder in directories:
        for path in sorted((ROOT/folder).rglob('*')):
            if not path.is_file() or path.suffix not in allowed|{'.sqlite3','.db'} or '__pycache__' in path.parts:continue
            relative=path.relative_to(ROOT);data=public_payload(relative,path.read_bytes())
            if data is None:omitted.append(relative.as_posix());continue
            destination=target/relative;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(data)
            hashes[relative.as_posix()]=hashlib.sha256(data).hexdigest()
    script="""import json,sys
from backend.main import create_app
from backend.config import Settings
from Scripts.common import ROOT
app=create_app(Settings(state_dir=ROOT/'.local-tmp/read-only-smoke'))
repo=app.state.repo;repo.projection.import_all()
counts={k:repo.db.evaluations(k)['total'] for k in ['task05','task12','task13']}
assert counts=={'task05':200,'task12':205,'task13':217}
assert repo.db.integrity()['integrity_check']=='ok' and not repo.db.integrity()['foreign_key_errors']
assert 'sentence_transformers' not in sys.modules
assert all(repo.historical(k) for k in counts)
assert not any((ROOT/'experiment_runs').rglob('*.sqlite3'))
print(json.dumps(dict(status='PASS',counts=counts,private_databases_required=False,transformer_imported=False)))
"""
    env=dict(os.environ,PYTHONPATH='',JBP_ENABLE_LIVE='0',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    result=subprocess.run([sys.executable,'-c',script],cwd=target,env=env,text=True,capture_output=True,timeout=60)
    if result.returncode:raise RuntimeError('Release payload smoke failed: '+result.stderr[-1600:])
    evidence=dict(json.loads(result.stdout),method='Copied exactly the public packaging payload and imported with existing Python environment; runtime member hashes are checked again against the final ZIP.',
        omitted_private_state_files=len(omitted),registration_manifests='Release-only administrative copies omit private checkpoint dependencies; result bytes and workspace originals unchanged.',runtime_payload_sha256=hashes)
    atomic_jsonl(ROOT/'docs/task14a/RELEASE_PAYLOAD_VERIFICATION.json',[evidence]);print({k:v for k,v in evidence.items() if k!='runtime_payload_sha256'})


if __name__=='__main__':main()
