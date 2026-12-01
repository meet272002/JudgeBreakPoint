"""Fixed public catalogs and isolated atomic API state; no request-selected paths."""
from collections import OrderedDict
import hashlib
import os
import time
from pathlib import Path
from threading import RLock
from Scripts.common import ROOT, atomic_jsonl, strict_loads

def shared_bytes(path):
    """Read one file publication; writers handle bounded Windows sharing races."""
    for attempt in range(51):
        try:return Path(path).read_bytes()
        except PermissionError:
            if os.name!='nt' or attempt==50:raise
            time.sleep(.02)


class ApiError(Exception):
    def __init__(self,status,code,message):
        self.status,self.code,self.message=status,code,message


def safe_child(root, relative):
    base=Path(root).resolve();path=(base/relative).resolve()
    if not path.is_relative_to(base) or path==base:
        raise ApiError(404,'NOT_FOUND','Artifact not found')
    return path


class Files:
    def __init__(self):self.cache=OrderedDict();self.lock=RLock()

    def read(self,path,jsonl=False,fresh=False):
        path=Path(path)
        if not path.is_file():return [] if jsonl else None
        if path.name=='checkpoint.json' and not jsonl:
            from Scripts.checkpoints import read_checkpoint
            return read_checkpoint(path)
        stat=path.stat()
        if stat.st_size>8*1024*1024:raise ApiError(409,'ARTIFACT_LIMIT','Artifact exceeds read limit')
        events=Path(str(path)+'.events.jsonl')
        event_signature=(events.stat().st_mtime_ns,events.stat().st_size) if jsonl and events.exists() else None
        key=(str(path),jsonl,stat.st_mtime_ns,stat.st_size,event_signature)
        with self.lock:
            if not fresh and key in self.cache:
                self.cache.move_to_end(key);return self.cache[key]
            text=shared_bytes(path).decode('utf-8')
            value=[strict_loads(line) for line in text.splitlines() if line.strip()] if jsonl else strict_loads(text)
            if jsonl and value and value[0].get('schema')=='jbp-attempt-ledger-v2':
                from Scripts.common import read_jsonl,ContractError
                value,rejects=read_jsonl(path)
                if rejects:raise ContractError('corrupt provider attempt journal')
                if len(str(value))>8*1024*1024:raise ApiError(409,'ARTIFACT_LIMIT','Attempt journal exceeds read limit')
            self.cache[key]=value
            while len(self.cache)>64:self.cache.popitem(last=False)
            return value


HISTORICAL={
 'task04a':dict(directory='task04a_exploratory_v1',status='COMPLETED',canonical=False,merged='gpt_oss_baseline_bounded.merged.jsonl'),
 'task04b':dict(directory='task04b_expanded_v1',status='PARTIAL',canonical=False,merged='all_judges.merged.jsonl'),
 'task05':dict(directory='task05_recovery_v1',status='COMPLETED',canonical=True,merged='all_judges.merged.jsonl')}


class Repository:
    def __init__(self,settings):
        self.settings=settings;self.files=Files();self.lock=RLock()
        self.state=settings.state_dir.resolve()
        from .sqlite_store import Store
        from .projection import Projection
        self.db=Store(self.state/'projection.sqlite3')
        self.projection=Projection(self)

    def directory(self,identifier):return safe_child(self.state,identifier)

    def write(self,path,value):atomic_jsonl(path,[value])

    def definition(self,identifier):
        value=self.files.read(self.directory(identifier)/'definition.json',fresh=True)
        if value is None:raise ApiError(404,'NOT_FOUND','Experiment not found')
        from Scripts.identity import fingerprint
        if fingerprint(value['configuration'])!=value['config_fingerprint']:
            raise ApiError(409,'CONFIG_CHANGED','Immutable experiment configuration changed')
        return value

    def historical(self,identifier):
        item=HISTORICAL.get(identifier)
        if not item:return self.registered_run(identifier)
        return ROOT/'experiment_runs'/item['directory']

    def registered_run(self,identifier):
        controlled={'task12':'task12_controlled_v1','task13':'task13_controlled_recovery_v1'}
        if identifier not in controlled:return self.sheshnag_run(identifier)
        directory=ROOT/'experiment_runs'/controlled[identifier]
        marker=self.files.read(directory/'registration.json')
        if marker is None:return None
        meta=marker.get('metadata',{})
        if (directory.is_symlink() or marker.get('schema')!='jbp-controlled-registration-v1'
            or meta.get('experiment_id')!=identifier or meta.get('experiment_kind')!='controlled_answer_judging'
            or meta.get('read_only') is not True or meta.get('canonical') is not False
            or meta.get('provider')!='GROQ' or meta.get('status') not in ('COMPLETED','PARTIAL')):
            raise ApiError(409,'INVALID_REGISTRATION','Invalid controlled registration')
        return directory

    def registered_ids(self):
        return self.sheshnag_ids()+[i for i in ['task12','task13'] if self.registered_run(i)]

    def sheshnag_run(self,identifier):
        import re
        if not re.fullmatch(r'sheshnag_[0-9a-f]{16}',identifier):return None
        base=self.state/'sheshnag_runs';directory=base/identifier
        if directory.is_symlink() or not directory.resolve().is_relative_to(base.resolve()):raise ApiError(409,'INVALID_REGISTRATION','Invalid provider registration')
        marker=self.files.read(directory/'registration.json')
        if marker is None:return None
        meta=marker.get('metadata',{})
        if marker.get('schema')!='jbp-sheshnag-registration-v1' or meta.get('experiment_id')!=identifier or meta.get('provider')!='SHESHNAG' or meta.get('canonical') is not False or meta.get('read_only') is not True or meta.get('status')!='COMPLETED':raise ApiError(409,'INVALID_REGISTRATION','Invalid provider registration')
        return directory

    def sheshnag_ids(self):
        return [p.name for p in sorted((self.state/'sheshnag_runs').glob('sheshnag_*')) if self.sheshnag_run(p.name)]

    def artifact_catalog(self,identifier):
        root=self.historical(identifier)
        if root:
            candidates=[p for p in root.rglob('*') if p.is_file() and any(x.endswith('.analysis') or x=='cross_judge' for x in p.relative_to(root).parts)]
        elif identifier=='task06':
            root=ROOT/'docs/task06/figures';candidates=list(root.glob('*'))
        else:
            definition=self.definition(identifier)
            if definition['configuration']['spec']['execution_kind']=='LIVE':
                root=ROOT/'experiment_runs'/identifier
                candidates=[p for p in root.rglob('*') if p.is_file() and any(x.endswith('.analysis') or x=='cross_judge' for x in p.relative_to(root).parts)]
            else:
                root=self.directory(identifier);candidates=[root/'results.jsonl'] if (root/'results.jsonl').exists() else []
        result={}
        for p in candidates:
            if p.suffix.lower() not in {'.png','.svg','.csv','.md','.jsonl'}:continue
            resolved=p.resolve()
            if not resolved.is_relative_to(root.resolve()) or resolved.suffix!=p.suffix or p.is_symlink():continue
            if any(x.is_symlink() or getattr(x,'is_junction',lambda:False)() for x in [p.parent,*p.parents] if x.is_relative_to(root)):
                continue
            relative=p.relative_to(root).as_posix();identifier=hashlib.sha256(relative.encode()).hexdigest()[:24]
            result[identifier]=dict(path=resolved,name=p.name,relative_name=relative,bytes=p.stat().st_size)
        if root==ROOT/'docs/task06/figures':
            report=ROOT/'docs/task06/TASK06_REPORT.md'
            if report.is_file() and not report.is_symlink() and report.resolve().is_relative_to(ROOT/'docs/task06'):
                result[hashlib.sha256(b'TASK06_REPORT.md').hexdigest()[:24]]=dict(path=report.resolve(),name=report.name,relative_name=report.name,bytes=report.stat().st_size)
        return result
