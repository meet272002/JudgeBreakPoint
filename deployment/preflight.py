"""Read-only environment readiness; standard library only, no remote connections."""
import argparse
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import sys

ROOT=Path(__file__).resolve().parents[1]
REVISION='e8c3b32edf5434bc2275fc9bab85f82640a19130'
PACKAGES=('fastapi','uvicorn','torch','sentence-transformers','groq','numpy','scipy','matplotlib','datasets','python-dotenv')


def inspect():
    packages={}
    for name in PACKAGES:
        try:packages[name]=metadata.version(name)
        except metadata.PackageNotFoundError:packages[name]=None
    memory=None
    path=Path('/proc/meminfo')
    if path.is_file():
        fields=dict(line.split(':',1) for line in path.read_text().splitlines())
        memory={k:int(fields[k].split()[0])*1024 for k in ['MemTotal','MemAvailable']}
    cache=Path(os.environ.get('HF_HUB_CACHE',str(ROOT/'.cache/huggingface/hub'))).expanduser()
    snapshot=cache/'models--sentence-transformers--all-mpnet-base-v2'/'snapshots'/REVISION
    missing=[name for name in ['config.json','modules.json','model.safetensors','tokenizer.json','1_Pooling/config.json'] if not (snapshot/name).is_file()]
    usage=shutil.disk_usage(ROOT)
    pin_missing=[];pin_mismatches=[]
    for line in (ROOT/'deployment/requirements-linux-common.txt').read_text().splitlines():
        if not line or line.startswith('#'):continue
        requirement,_,marker=line.partition(';')
        if marker and sys.platform!='win32':continue
        name,expected=requirement.strip().split('==')
        try:actual=metadata.version(name)
        except metadata.PackageNotFoundError:pin_missing.append(name);continue
        if (actual.split('+')[0] if name=='torch' else actual)!=expected:pin_mismatches.append(dict(package=name,expected=expected,actual=actual))
    return dict(platform=platform.platform(),system=platform.system(),python=platform.python_version(),
        python_312=sys.version_info[:2]==(3,12),logical_cpus=os.cpu_count(),memory=memory,
        disk_total_bytes=usage.total,disk_free_bytes=usage.free,sqlite=sqlite3.sqlite_version,
        installed_packages=packages,missing_packages=[k for k,v in packages.items() if v is None],
        missing_pinned_packages=pin_missing,pin_mismatches=pin_mismatches,
        node_available=shutil.which('node') is not None,npm_available=shutil.which('npm') is not None,
        frontend_build_present=(ROOT/'frontend/dist/index.html').is_file(),
        project_writable=os.access(ROOT,os.W_OK),live_enabled=os.environ.get('JBP_ENABLE_LIVE')=='1',
        operator_configured=bool(os.environ.get('JBP_OPERATOR_TOKEN')) or Path(os.environ.get('JBP_OPERATOR_TOKEN_FILE',str(ROOT/'.local-tmp/backend/operator.token'))).is_file(),
        embedding=dict(model='sentence-transformers/all-mpnet-base-v2',revision=REVISION,offline_only=True,
            pinned_files_present=not missing,missing_files=missing),
        remote_hardware_verified=False,provider_access_verified=False,
        notes=['Read-only local discovery, not a remote allocation or provider preflight.',
            'CUDA driver/device compatibility requires platform evidence; torch wheel version alone is insufficient.',
            'Place the checkout and .local-tmp on approved persistent storage. Confirm local filesystem locking/WAL support.'])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path);p.add_argument('--require-ready',action='store_true');p.add_argument('--require-embedding',action='store_true')
    args=p.parse_args();result=inspect()
    text=json.dumps(result,indent=2)+'\n'
    if args.output:
        path=args.output.resolve()
        if not path.is_relative_to(ROOT) or path.exists():p.error('new project-local output required')
        path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text,encoding='utf-8')
    print(text,end='')
    if args.require_ready and (not result['python_312'] or result['missing_packages'] or result['missing_pinned_packages'] or result['pin_mismatches'] or not result['frontend_build_present'] or result['live_enabled']):return 1
    if args.require_embedding and not result['embedding']['pinned_files_present']:return 1
    return 0


if __name__=='__main__':raise SystemExit(main())
