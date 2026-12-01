"""Pinned-contract Sheshnag Batch client. No import-time network or SDK setup."""
from dataclasses import dataclass,field
import hashlib,json,math,re,time
from pathlib import Path
from urllib.parse import quote
import httpx
from .common import ROOT,ContractError,atomic_jsonl,strict_loads,serialized,utc_now
from .identity import fingerprint

BASE_URL='https://sheshnag-api.dau.ac.in/v1'
STATUSES={'validating','validated','in_progress','completed','failed'}

class RemoteError(ContractError):
    def __init__(self,status):self.status=status;super().__init__(f'Sheshnag HTTP {status}; private response retained by operator only')
class UnknownOutcome(ContractError):pass
class PendingBatch(ContractError):pass

@dataclass(frozen=True)
class Configuration:
    api_key:str=field(repr=False)
    base_url:str=BASE_URL
    def __post_init__(self):
        if self.base_url.rstrip('/')!=BASE_URL:raise ContractError('Only the owner-identified HTTPS institutional endpoint is allowed')
        object.__setattr__(self,'base_url',self.base_url.rstrip('/'))
        if not self.api_key or any(c.isspace() for c in self.api_key):raise ContractError('Private personal API key required')

class Client:
    def __init__(self,config,*,allow_network=False,transport=None):
        self.config=config;self.mock=isinstance(transport,httpx.MockTransport)
        if transport is not None and not self.mock:raise ContractError('Only deterministic MockTransport injection is supported')
        if not allow_network and not self.mock:raise ContractError('Campus network opt-in required; offline mode makes no remote requests')
        self.http=httpx.Client(base_url=config.base_url+'/',headers={'Authorization':'Bearer '+config.api_key},transport=transport,timeout=httpx.Timeout(20,connect=5),follow_redirects=False,trust_env=False)
    @property
    def binding(self):return fingerprint(dict(origin=self.config.base_url,key=hashlib.sha256(self.config.api_key.encode()).hexdigest(),mock=self.mock))
    def close(self):self.http.close()
    def request(self,method,path,**kwargs):
        # No redirects, caller URLs, environment proxies, retries or error-body logs.
        if not re.fullmatch(r'(?:models|batches(?:/[A-Za-z0-9_-]+(?:/usage)?)?|files(?:/[A-Za-z0-9_-]+/content)?)',path):raise ContractError('Unsupported Sheshnag operation')
        try:r=self.http.request(method,path,**kwargs)
        except httpx.HTTPError:raise UnknownOutcome('Transport outcome unknown; no automatic resubmission') from None
        if r.status_code>=300:
            if method=='POST' and (r.status_code>=500 or r.status_code in {408,429}):raise UnknownOutcome('Submission may have reached server; reconcile before retry')
            raise RemoteError(r.status_code)
        if len(r.content)>8*1024*1024:raise ContractError('Smoke response exceeds bounded read limit')
        return r
    def models(self):return self.request('GET','models').json()
    def batches(self):return self.request('GET','batches').json()
    def files(self):return self.request('GET','files').json()
    def status(self,identifier):return self.request('GET','batches/'+safe_id(identifier)).json()
    def usage(self,identifier):return self.request('GET','batches/'+safe_id(identifier)+'/usage').json()
    def content(self,identifier):return self.request('GET','files/'+safe_id(identifier)+'/content').content
    def upload(self,data,name):return self.request('POST','files',files={'file':(name,data,'application/jsonl')},data={'purpose':'batch'}).json()
    def create(self,file_id,metadata):return self.request('POST','batches',json=dict(input_file_id=file_id,endpoint='/v1/chat/completions',completion_window='24h',metadata=metadata)).json()

def safe_id(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',value):raise ContractError('Invalid remote identifier')
    return value

def catalogue_check(catalogue,body,*,judge=False,allow_unverified=False):
    entries=catalogue.get('data')
    if not isinstance(entries,list):raise ContractError('Invalid model catalogue shape')
    found=[e for e in entries if e.get('id')==body.get('model')]
    if len(found)!=1:raise ContractError('Selected model is absent or ambiguous in actual catalogue')
    spec=found[0]
    if spec.get('status') not in ({'active','unverified'} if allow_unverified else {'active'}) or spec.get('runtime') not in {'vllm','ollama','llamacpp'} or spec.get('task_type') not in {'chat','text-generation'}:raise ContractError('Model is not an active supported chat catalogue entry')
    allowed={'model','messages','temperature','max_tokens','stream','n','response_format'}
    if set(body)-allowed or body.get('stream') is not False or body.get('n',1)!=1:raise ContractError('Unsupported/drop-prone batch parameters')
    if type(body.get('max_tokens')) is not int or not 1<=body['max_tokens']<=2048:raise ContractError('Explicit bounded max_tokens required')
    if type(body.get('temperature')) not in {int,float} or not math.isfinite(body['temperature']) or not 0<=body['temperature']<=2:raise ContractError('Invalid sampling temperature')
    messages=body.get('messages')
    if not isinstance(messages,list) or not messages or any(not isinstance(m,dict) or set(m)!={'role','content'} or m['role'] not in {'system','user','assistant'} or not isinstance(m['content'],str) for m in messages):raise ContractError('Text-only chat messages required')
    context=spec.get('context_length')
    # Deliberately conservative character estimate, not exact tokenizer evidence.
    allowance=128+sum(len(m['content'].encode()) for m in messages)+body['max_tokens']
    if type(context) is not int or allowance>context:raise ContractError('Catalogue context is absent or smaller than conservative smoke reservation')
    if judge:
        from .run_judge import RESPONSE_FORMAT
        if body.get('response_format')!=RESPONSE_FORMAT:raise ContractError('Original strict judge schema required')
    return dict(catalogue_id=spec['id'],runtime=spec['runtime'],quantization=spec.get('quantization'),source_revision=spec.get('source_revision'),context_length=context,conservative_token_reservation=allowance,structured_output='Must validate actual returned rubric; catalogue/runtime is not a live schema guarantee')

def validate_jsonl(data,catalogue,*,judge=False,allow_unverified=False):
    try:lines=data.decode('utf-8').splitlines()
    except UnicodeError:raise ContractError('Batch input must be UTF-8') from None
    if not 1<=len(lines)<=6 or len(data)>512*1024:raise ContractError('Only bounded three-case smoke batches are supported')
    seen=set();models=set();rows=[]
    for line in lines:
        row=strict_loads(line)
        if not isinstance(row,dict) or set(row)!={'custom_id','method','url','body'} or row['method']!='POST' or row['url']!='/v1/chat/completions':raise ContractError('Invalid Batch API JSONL envelope')
        cid=safe_id(row['custom_id'])
        if cid in seen:raise ContractError('Duplicate custom_id')
        seen.add(cid);catalogue_check(catalogue,row['body'],judge=judge,allow_unverified=allow_unverified);models.add(row['body']['model']);rows.append(row)
    if len(models)!=1:raise ContractError('One catalogue model per batch required')
    return rows

def encode_rows(rows):return ''.join(serialized(r)+'\n' for r in rows).encode()

class Batch:
    """One durable logical submission. Caller holds a cross-process writer lock."""
    def __init__(self,client,path,rows,catalogue,*,judge=False,allow_unverified=False):
        self.client=client;self.path=Path(path).resolve();self.data=encode_rows(rows);validate_jsonl(self.data,catalogue,judge=judge,allow_unverified=allow_unverified)
        if not self.path.is_relative_to(ROOT/'.local-tmp'):raise ContractError('Batch checkpoints belong in private project state')
        identity=dict(input_sha256=hashlib.sha256(self.data).hexdigest(),binding=client.binding)
        self.key=fingerprint(identity)
        self.identity=identity;self.rows=rows
        with self.lock():
            self.state=strict_loads(self.path.read_text()) if self.path.exists() else dict(schema='jbp-sheshnag-batch-v1',identity=identity,key=self.key,state='PREPARED')
            self.check();self.save()
    def lock(self):
        from backend.execution import SingleWriter
        return SingleWriter(self.path.with_suffix('.lock')).acquire()
    def check(self):
        if self.state.get('schema')!='jbp-sheshnag-batch-v1' or self.state.get('identity')!=self.identity or self.state.get('key')!=self.key:raise ContractError('Batch checkpoint/input/account mismatch')
    def reload(self):self.state=strict_loads(self.path.read_text());self.check()
    def save(self):atomic_jsonl(self.path,[self.state])
    def submit(self,authorized=False):
        with self.lock():
            self.reload();return self._submit(authorized)
    def _submit(self,authorized):
        if self.state.get('batch_id'):return self.state['batch_id']
        if self.state['state'] in {'UPLOADING','CREATING','UNKNOWN_UPLOAD','UNKNOWN_CREATE'}:raise UnknownOutcome('Prior POST outcome unknown; explicit reconciliation required')
        if callable(authorized):authorized=authorized()
        if authorized is not True:raise ContractError('Explicit current owner authorization required before upload/submission')
        if not self.state.get('file_id'):
            self.state.update(state='UPLOADING',upload_started_at=utc_now());self.save()
            try:uploaded=self.client.upload(self.data,self.key+'.jsonl');file_id=safe_id(uploaded['id'])
            except BaseException:
                self.state['state']='UNKNOWN_UPLOAD';self.save();raise
            self.state.update(file_id=file_id,state='UPLOADED');self.save()
        self.state.update(state='CREATING',create_started_at=utc_now());self.save()
        try:
            value=self.client.create(self.state['file_id'],{'jbp_batch_key':self.key,'jbp_input_sha256':self.state['identity']['input_sha256']})
            identifier=safe_id(value['id'])
        except BaseException:
            self.state['state']='UNKNOWN_CREATE';self.save();raise
        self.state.update(batch_id=identifier,state='SUBMITTED');self.save();return identifier
    def reconcile_submission(self):
        with self.lock():
            self.reload();return self._reconcile_submission()
    def _reconcile_submission(self):
        if self.state['state'] in {'UNKNOWN_UPLOAD','UPLOADING'}:
            matches=[r for r in self.client.files().get('data',[]) if r.get('filename')==self.key+'.jsonl' and r.get('bytes')==len(self.data)]
            if len(matches)!=1 or self.client.content(matches[0]['id'])!=self.data:raise UnknownOutcome('Uploaded file identity cannot be established; retain block')
            self.state.update(file_id=safe_id(matches[0]['id']),state='UPLOADED');self.save();return None
        # Empty listings are NOT proof that a timed-out create never succeeded.
        matches=[r for r in self.client.batches().get('data',[]) if (r.get('metadata') or {}).get('jbp_batch_key')==self.key and (r.get('metadata') or {}).get('jbp_input_sha256')==self.state['identity']['input_sha256'] and r.get('input_file_id')==self.state.get('file_id')]
        if len(matches)!=1:raise UnknownOutcome('Zero or multiple matching batches; retain block and resolve with institutional operator')
        self.state.update(batch_id=safe_id(matches[0]['id']),state='SUBMITTED');self.save();return self.state['batch_id']
    def collect(self,**poll):
        with self.lock():
            self.reload();return self._collect(**poll)
    def _collect(self,*,timeout=300,interval=15,clock=time.monotonic,sleep=time.sleep):
        cached=self.path.with_name(self.path.stem+'.responses.json')
        if self.state.get('state')=='RECONCILED':
            value=strict_loads(cached.read_text())
            if fingerprint(value)!=self.state.get('responses_sha256'):raise ContractError('Reconciled response cache changed')
            return value
        if not self.state.get('batch_id'):raise ContractError('No known submitted batch')
        if not 10<=interval<=30 or not 0<timeout<=3600:raise ContractError('Bounded foreground polling required')
        deadline=clock()+timeout
        while True:
            value=self.client.status(self.state['batch_id']);status=value.get('status')
            if status not in STATUSES:raise ContractError('Unknown platform status; preserve checkpoint')
            if value.get('id')!=self.state['batch_id'] or value.get('input_file_id')!=self.state['file_id']:raise ContractError('Batch response identity mismatch')
            self.state.update(state=status,request_counts=value.get('request_counts'),usage=value.get('usage'),last_polled_at=utc_now());self.save()
            if status in {'completed','failed'}:break
            if clock()>=deadline:raise PendingBatch('Remote batch remains queued/running; checkpoint saved. Resume polling, never recreate.')
            sleep(min(interval,max(0,deadline-clock())))
        contents=[]
        for field in ['output_file_id','error_file_id']:
            if value.get(field):
                data=self.client.content(value[field]);target=self.path.with_name(self.path.stem+'.'+field+'.jsonl')
                atomic_jsonl(target,[strict_loads(line) for line in data.decode().splitlines() if line.strip()]);contents.extend(strict_loads(line) for line in data.decode().splitlines() if line.strip())
        reconciled=reconcile_outputs(self.rows,contents)
        self.state.update(reconciliation=reconciled['counts']);self.save()
        if status!='completed' or reconciled['counts']['failed'] or reconciled['counts']['missing'] or reconciled['counts']['duplicate'] or reconciled['counts']['unexpected']:raise ContractError('Batch output coverage failed; successes/raw errors preserved; no resubmission')
        counts=value.get('request_counts') or {}
        if counts.get('total')!=len(self.rows) or counts.get('completed')!=len(self.rows) or counts.get('failed')!=0:raise ContractError('Provider request counts disagree with exact output reconciliation')
        atomic_jsonl(cached,[reconciled['responses']])
        self.state.update(state='RECONCILED',responses_sha256=fingerprint(reconciled['responses']));self.save();return reconciled['responses']

def reconcile_outputs(inputs,outputs):
    expected={r['custom_id'] for r in inputs};seen=set();responses={};counts=dict(expected=len(expected),successful=0,failed=0,missing=0,duplicate=0,unexpected=0)
    for row in outputs:
        cid=row.get('custom_id') if isinstance(row,dict) else None
        if cid not in expected:counts['unexpected']+=1;continue
        if cid in seen:counts['duplicate']+=1;continue
        seen.add(cid);response=row.get('response') or {}
        # Sheshnag CompletionResult stores the runtime completion directly;
        # retain OpenAI Batch envelopes as a separately validated contract.
        direct=isinstance(response,dict) and response.get('object')=='chat.completion' and 'body' not in response and 'status_code' not in response
        body=response if direct else response.get('body') or {}
        choices=body.get('choices') or []
        if row.get('error') or (not direct and response.get('status_code')!=200) or len(choices)!=1 or choices[0].get('finish_reason')!='stop' or not isinstance(choices[0].get('message',{}).get('content'),str) or not choices[0]['message']['content'].strip():counts['failed']+=1;continue
        responses[cid]=body;counts['successful']+=1
    counts['missing']=len(expected-seen)
    return dict(counts=counts,responses=responses)
