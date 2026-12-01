"""Fsynced, checksummed attempt events. Legacy JSONL remains readable/writable."""
from collections import Counter
import os,time
from pathlib import Path
from .common import ContractError,atomic_jsonl,strict_loads,serialized
from .identity import fingerprint

SCHEMA='jbp-attempt-ledger-v2'

def is_journal(path):
    path=Path(path)
    if not path.exists():return False
    with path.open(encoding='utf-8-sig') as f:
        try:value=strict_loads(f.readline())
        except (ValueError,TypeError):return False
    return isinstance(value,dict) and value.get('schema')==SCHEMA

class AttemptJournal:
    def __init__(self,path):
        self.path=Path(path);self.events=Path(str(path)+'.events.jsonl');self.sequence=0;self.chain='0'*64;self.rows=[]
        self.metrics=Counter();self.failed=False
        if self.path.exists():
            marker=strict_loads(self.path.read_text(encoding='utf-8-sig'))
            if marker!={'schema':SCHEMA,'journal':self.events.name}:raise ContractError('invalid attempt journal marker')
            if self.events.is_symlink() or self.events.stat().st_size>256*1024**2:raise ContractError('invalid/oversized attempt journal')
            with self.events.open('rb') as stream:
                for line in stream:
                    if not line.endswith(b'\n') or len(line)>65536:raise ContractError('truncated/oversized attempt event; preserve and reconcile')
                    event=strict_loads(line)
                    expected=event.pop('sha256',None)
                    if event.get('sequence')!=self.sequence+1 or event.get('previous')!=self.chain or fingerprint(event)!=expected:raise ContractError('corrupt/reordered attempt event')
                    row=event['record'];number=row.get('attempt_number')
                    if type(number) is not int or not 1<=number<=len(self.rows)+1:raise ContractError('invalid attempt sequence')
                    if number==len(self.rows)+1:self.rows.append(row)
                    else:
                        old=self.rows[number-1]
                        if any(old.get(k)!=row.get(k) for k in ['config_sha256','attempt_number','logical_request_fingerprint','wire_payload_sha256','model']):raise ContractError('attempt identity changed')
                        self.rows[number-1]=row
                    self.sequence+=1;self.chain=expected
        elif self.events.exists():raise ContractError('orphan attempt journal; preserve for explicit recovery')
    def put(self,row):
        if self.failed:raise ContractError('prior journal write failed; preserve and reconcile before dispatch')
        begin=time.perf_counter();event=dict(sequence=self.sequence+1,previous=self.chain,record=row)
        t=time.perf_counter();digest=fingerprint(event);data=(serialized(dict(event,sha256=digest))+'\n').encode();self.metrics['serialization_seconds']+=time.perf_counter()-t
        if len(data)>65536:raise ContractError('attempt event too large')
        self.path.parent.mkdir(parents=True,exist_ok=True)
        if self.events.exists() and self.events.stat().st_size+len(data)>256*1024**2:raise ContractError('attempt journal storage limit')
        try:
            with self.events.open('ab') as stream:
                if stream.write(data)!=len(data):raise OSError('short journal write')
                stream.flush();t=time.perf_counter();os.fsync(stream.fileno());self.metrics['fsync_seconds']+=time.perf_counter()-t
            if not self.path.exists():atomic_jsonl(self.path,[dict(schema=SCHEMA,journal=self.events.name)])
        except BaseException:self.failed=True;raise
        self.sequence+=1;self.chain=digest;self.metrics['events']+=1;self.metrics['bytes']+=len(data);self.metrics['publication_seconds']+=time.perf_counter()-begin

def read_attempts(path):return AttemptJournal(path).rows
