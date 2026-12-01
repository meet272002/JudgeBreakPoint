"""Pinned public gzip streaming with strict row/body-byte/time/storage caps."""
from collections import Counter
import gzip
import io
from itertools import islice
import json
import random
import re
import time
from urllib.request import Request,urlopen
from Scripts.common import ContractError,atomic_jsonl,serialized,strict_loads,utc_now
from Scripts.identity import fingerprint
from .classification import domain
from .processing import raw_schema

DATASET='sentence-transformers/reddit-title-body'
REVISION='60f9fef73b56b73dfaefeab3729410f3cf9f846d'
FILES=tuple(f'reddit_title_text_{year}.jsonl.gz' for year in range(2010,2022))


def authorize(path,revision):
    if path is None:raise ContractError('ACQUISITION_BLOCKED: verified usage decision required')
    decision=strict_loads(path.read_text(encoding='utf-8'))
    required=('reviewer_id','reviewed_at_utc','basis_reference','purpose')
    if (decision.get('status')!='APPROVED_LOCAL_PILOT' or decision.get('dataset')!=DATASET
            or decision.get('revision')!=revision or not all(isinstance(decision.get(k),str) and decision[k].strip() for k in required)):
        raise ContractError('ACQUISITION_BLOCKED: incomplete reviewed usage basis')
    from datetime import datetime
    try:
        if datetime.fromisoformat(decision['reviewed_at_utc']).tzinfo is None:raise ValueError
    except ValueError:raise ContractError('usage review timestamp must include timezone') from None
    return fingerprint(decision)


def bounded_shuffle(source,seed,buffer_size,max_scan,counters):
    rng=random.Random(seed);bounded=iter(islice(source,max_scan));buffer=[]
    def pull():
        value=next(bounded);counters['rows_scanned']+=1;return value
    for _ in range(min(buffer_size,max_scan)):
        try:buffer.append(pull())
        except StopIteration:break
    while buffer:
        index=rng.randrange(len(buffer));value=buffer[index]
        try:buffer[index]=pull()
        except StopIteration:buffer.pop(index)
        yield value


class BodyBudgetReader(io.RawIOBase):
    def __init__(self,stream,budget):self.stream=stream;self.budget=budget
    def readable(self):return True
    def readinto(self,target):
        if time.perf_counter()>self.budget['deadline']:raise ContractError('acquisition time limit')
        remaining=self.budget['max_bytes']-self.budget['bytes_read']
        if remaining<=0:raise ContractError('acquisition HTTP body-byte limit')
        data=self.stream.read(min(len(target),remaining,65536))
        self.budget['bytes_read']+=len(data);target[:len(data)]=data
        if time.perf_counter()>self.budget['deadline']:raise ContractError('acquisition time limit')
        return len(data)


def stream_source(revision,files,budget,opener=None):
    opener=opener or urlopen
    for filename in files:
        if filename not in FILES:raise ContractError('unsupported source file')
        url=f'https://huggingface.co/datasets/{DATASET}/resolve/{revision}/{filename}'
        with opener(Request(url,headers={'User-Agent':'JudgeBreakPoint-bounded-local-pilot'}),timeout=10) as response:
            with gzip.GzipFile(fileobj=io.BufferedReader(BodyBudgetReader(response,budget))) as compressed:
                # A corrupt giant line cannot allocate an unlimited decompressed record.
                while True:
                    line=compressed.readline(1024*1024+1)
                    if not line:break
                    if len(line)>1024*1024:raise ContractError('decompressed record size limit')
                    try:row=strict_loads(line.decode('utf-8'))
                    except (ValueError,UnicodeError):yield None;continue
                    yield row


def sample(source,seed=635,buffer_size=128,max_scan=5000,max_records=1000,subreddits=(),domains=(),max_per_domain=None,max_output_bytes=16*1024*1024):
    if not 1<=max_scan<=5000 or not 1<=max_records<=1000 or not 1<=buffer_size<=max_scan:
        raise ContractError('pilot limits: scan <=5000, retained <=1000, buffer <=scan')
    if max_per_domain is not None and max_per_domain<1:raise ContractError('invalid domain quota')
    counters=Counter(rows_scanned=0,rows_selected=0,rows_filtered=0,duplicate_records=0,invalid_records=0,rows_written=0,acquisition_failures=0)
    selected=[];seen=set();counts=Counter();filters=Counter();output_bytes=0
    for row in bounded_shuffle(source,seed,buffer_size,max_scan,counters):
        try:raw_schema(row)
        except (ValueError,TypeError):counters['invalid_records']+=1;continue
        key=fingerprint({k:row.get(k,'') for k in ('title','body','subreddit')})
        if key in seen:counters['duplicate_records']+=1;continue
        seen.add(key)
        label=domain(row.get('subreddit',''))['domain']
        reason=None
        if subreddits and row.get('subreddit','').lower() not in {s.lower() for s in subreddits}:reason='subreddit_selection'
        elif domains and label not in domains:reason='domain_selection'
        elif max_per_domain is not None and counts[label]>=max_per_domain:reason='domain_quota'
        elif len(selected)>=max_records:reason='retention_limit'
        source_row=dict(row,source_dataset=DATASET,source_record_sha256=key)
        size=len((serialized(source_row)+'\n').encode('utf-8'))
        if reason is None and output_bytes+size>max_output_bytes:reason='output_storage_limit'
        if reason:
            filters[reason]+=1;counters['rows_filtered']+=1;continue
        selected.append(source_row);counts[label]+=1;output_bytes+=size;counters['rows_selected']+=1
    counters['rows_written']=len(selected)
    assert counters['rows_scanned']==sum(counters[k] for k in ('rows_selected','rows_filtered','duplicate_records','invalid_records'))
    return selected,dict(counters,filter_reasons=dict(filters),selected_domains=dict(counts),output_jsonl_bytes=output_bytes,
        seed=seed,shuffle_buffer=buffer_size,max_scan=max_scan,max_records=max_records,
        sampling_limitation='Bounded-prefix streaming-buffer permutation; not a uniform complete-dataset sample.')


def acquire(args,source=None):
    from Scripts.common import check_output_policy,project_path
    if not args.allow_network and source is None:raise ContractError('network authorization required')
    if re.fullmatch(r'[0-9a-f]{40}',args.revision) is None:raise ContractError('pin full dataset commit')
    approval_hash=authorize(project_path(args.governance_approval) if args.governance_approval else None,args.revision)
    if not 0<args.max_seconds<=120 or not 0<args.max_bytes<=20*1024*1024:raise ContractError('network budget exceeds local pilot scope')
    output=check_output_policy(args)
    if output.exists():raise ContractError('raw acquisition artifacts are immutable; choose a new pilot output')
    start=time.perf_counter();budget=dict(deadline=start+args.max_seconds,bytes_read=0,max_bytes=args.max_bytes)
    iterator=source if source is not None else stream_source(args.revision,args.source_files,budget)
    try:
        selected,accounting=sample(iterator,args.seed,args.shuffle_buffer,args.max_scan,args.samples,args.subreddits,args.domains,args.max_per_domain)
        if not selected:raise ContractError('no records retained')
        for row in selected:row.update(source_revision=args.revision,source='reddit',synthetic=False)
        accounting['output_jsonl_bytes']=sum(len((serialized(r)+'\n').encode('utf-8')) for r in selected)
        if accounting['output_jsonl_bytes']>16*1024*1024:raise ContractError('final output storage limit')
        atomic_jsonl(output,selected)
        manifest=dict(dataset=DATASET,revision=args.revision,config='default',split='train',source_files=args.source_files,
            approval_decision_sha256=approval_hash,created_at_utc=utc_now(),acquisition_seconds=time.perf_counter()-start,
            http_body_bytes_read=budget['bytes_read'],transport_limit='HTTP body bytes; excludes TLS/headers/kernel transport buffering; read timeout 10s plus cooperative deadline.',**accounting)
        atomic_jsonl(output.parent.parent/'acquisition_manifest.json',[manifest])
        return manifest
    except Exception as exc:
        from Scripts.common import publish_ledger
        publish_ledger(output,[dict(status='failed',acquisition_failures=1,error_code=type(exc).__name__,
            http_body_bytes_read=budget['bytes_read'],output_published=False)],'acquisition_failures')
        raise ContractError('bounded acquisition failed; inspect privacy-safe failure ledger') from None
    finally:
        if hasattr(iterator,'close'):iterator.close()
