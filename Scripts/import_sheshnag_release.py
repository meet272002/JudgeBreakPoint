"""Install hash-verified read-only campus snapshots; never contacts a provider."""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile
from .common import ROOT, ContractError, strict_loads
from .identity import fingerprint, registered_text_fingerprint

BUNDLE=ROOT/'experiment_runs/sheshnag_campus_smoke_release'
FILES={'run_context.json','candidate.jsonl','all.judge.jsonl','similarity.jsonl',
       'all_judges.merged.jsonl','completion.json','all_judges.analysis/summary.json','registration.json'}


def validate_bundle(bundle=BUNDLE):
    bundle=Path(bundle).resolve()
    manifest=strict_loads((bundle/'SHESHNAG_RELEASE.json').read_text())
    if manifest.get('schema')!='jbp-sheshnag-read-only-release-v1':
        raise ContractError('Unsupported read-only release manifest')
    payloads={}
    import re
    for snapshot in manifest.get('snapshots',[]):
        identifier=snapshot.get('experiment_id','')
        if not re.fullmatch(r'sheshnag_[0-9a-f]{16}',identifier) or identifier in payloads or set(snapshot.get('files',{}))!=FILES:
            raise ContractError('Invalid snapshot identity or member allowlist')
        directory=bundle/identifier
        if directory.is_symlink():raise ContractError('Snapshot symlinks are not supported')
        data={}
        for name,expected in snapshot['files'].items():
            path=directory/name
            if path.is_symlink() or not path.resolve().is_relative_to(directory.resolve()):raise ContractError('Unsafe release member')
            raw=path.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=expected:raise ContractError('Release member hash mismatch')
            data[name]=raw
        marker=strict_loads(data['registration.json'].decode())
        meta=marker.get('metadata',{})
        if (marker.get('schema')!='jbp-sheshnag-registration-v1' or meta.get('experiment_id')!=identifier
            or meta.get('status')!='COMPLETED' or meta.get('provider')!='SHESHNAG'
            or meta.get('read_only') is not True or meta.get('canonical') is not False
            or meta.get('provenance',{}).get('synthetic') is not False
            or set(marker.get('files',{}))!=FILES-{'registration.json'}):
            raise ContractError('Read-only actual registration required')
        encodings=marker.get('release_text_hash_encodings',{})
        raw_hashes=marker.get('release_raw_sha256',{})
        if (encodings or raw_hashes) and (set(encodings)!=set(marker['files']) or set(raw_hashes)!=set(marker['files'])):
            raise ContractError('Incomplete release encoding/raw hash manifest')
        for name,expected in marker['files'].items():
            if raw_hashes and hashlib.sha256(data[name]).hexdigest()!=raw_hashes[name]:raise ContractError('Registered raw output identity mismatch')
            if registered_text_fingerprint(data[name],encodings.get(name,'utf-8'))!=expected:raise ContractError('Registered output identity mismatch')
        context=strict_loads(data['run_context.json'].decode())
        completion=strict_loads(data['completion.json'].decode())
        if (fingerprint(context['configuration'])!=context.get('config_sha256')
            or identifier!='sheshnag_'+context['config_sha256'][:16]
            or completion.get('config_sha256')!=context['config_sha256']
            or completion.get('status')!='COMPLETED' or completion.get('synthetic') is not False):
            raise ContractError('Completed immutable snapshot required')
        for name,expected in completion.get('outputs_sha256',{}).items():
            if name not in data or registered_text_fingerprint(data[name],encodings.get(name,'utf-8'))!=expected:raise ContractError('Completion output changed')
        payloads[identifier]=data
    if not payloads:raise ContractError('Empty release bundle')
    return payloads


def install(state_dir,bundle=BUNDLE):
    state=Path(state_dir).resolve()
    if not state.is_relative_to(ROOT/'.local-tmp'):raise ContractError('Private project-local state required')
    payloads=validate_bundle(bundle)
    from backend.execution import SingleWriter
    installed=[]
    with SingleWriter(state/'sheshnag_release_import.lock').acquire():
        # Reject every conflict before any file is written. Never overwrite
        # operational state or attach recovery/authorization to release copies.
        for identifier,files in payloads.items():
            dest=state/'sheshnag_runs'/identifier
            if dest.is_symlink() or not dest.resolve().is_relative_to(state):raise ContractError('Unsafe destination')
            for name,raw in files.items():
                path=dest/name
                if path.is_symlink() or not path.resolve().is_relative_to(dest.resolve()):raise ContractError('Unsafe destination member')
                if path.exists() and path.read_bytes()!=raw:raise ContractError('Existing registered output conflicts; preserve it')
        for identifier,files in payloads.items():
            dest=state/'sheshnag_runs'/identifier
            for name in sorted(files,key=lambda n:n=='registration.json'):
                path=dest/name
                if path.exists():continue
                path.parent.mkdir(parents=True,exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,suffix='.tmp') as stream:
                    temporary=Path(stream.name);stream.write(files[name]);stream.flush();os.fsync(stream.fileno())
                os.replace(temporary,path)
            installed.append(identifier)
    return dict(status='READ_ONLY_SNAPSHOTS_READY',experiment_ids=installed,network_calls=0,
                inference_calls=0,execution_authority_restored=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-dir',type=Path,default=ROOT/'.local-tmp/backend')
    args=parser.parse_args()
    import json
    print(json.dumps(install(args.state_dir),indent=2))


if __name__=='__main__':main()
