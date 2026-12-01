"""Single-writer durable reservations for actual provider attempts, including resume."""
from contextvars import ContextVar
from pathlib import Path
import time
from types import SimpleNamespace
from .common import ContractError,atomic_jsonl,read_jsonl,utc_now
from .identity import fingerprint
from collections import Counter

class AttemptBudgetExceeded(ContractError):pass
class UnknownProviderOutcome(ContractError):pass
_request=ContextVar('jbp_logical_request',default=None)


def invoke_worker(key,worker,base):
    token=_request.set(key)
    try:return worker(base)
    finally:_request.reset(token)


class BudgetedClient:
    """Reserve before dispatch. Unknown/interrupted attempts continue to consume budget."""
    def __init__(self,client,path,config_sha256,total_limit,per_request_limit,governor=None,allowed_jobs=None):
        if type(total_limit) is not int or not 1<=total_limit<=100000 or type(per_request_limit) is not int or not 1<=per_request_limit<=10:
            raise ContractError('invalid durable attempt budget')
        self.client=client;self.path=Path(path);self.config=config_sha256;self.total=total_limit;self.per_request=per_request_limit
        self.governor=governor
        self.allowed_jobs=allowed_jobs
        from .durable import AttemptJournal,is_journal
        self.journal=AttemptJournal(self.path) if not self.path.exists() or is_journal(self.path) else None
        self.rows,rejects=(self.journal.rows,[]) if self.journal is not None else read_jsonl(self.path)
        if rejects or any(r.get('config_sha256')!=self.config or r.get('attempt_number')!=i for i,r in enumerate(self.rows,1)):
            raise ContractError('corrupt/different-run attempt ledger; preserve it')
        self.chat=SimpleNamespace(completions=SimpleNamespace(create=self.create))
        self.counts=Counter(r['logical_request_fingerprint'] for r in self.rows)

    def persist(self,record):
        if self.journal is not None:self.journal.put(record)
        else:atomic_jsonl(self.path,self.rows)

    def exhausted(self,key):
        return self.counts[key]>=self.per_request

    def create(self,**params):
        from .execution_control import check
        check()
        wire_hash=fingerprint(params);key=_request.get() or wire_hash
        if self.allowed_jobs is not None and key not in self.allowed_jobs:
            from .quota import LocalValidationError
            raise LocalValidationError('job outside explicit recovery allowance; no dispatch')
        if len(self.rows)>=self.total or self.counts[key]>=self.per_request:
            raise AttemptBudgetExceeded('approved provider attempt allowance exhausted; no request sent')
        reservation={}
        if self.governor is not None:
            from .quota import LocalValidationError
            try:reservation=self.governor.prepare(params)
            except LocalValidationError as exc:
                path=self.path.with_suffix('.local_rejections.jsonl')
                previous,rejects=read_jsonl(path) if path.exists() else ([],[])
                if rejects:raise ContractError('corrupt local validation ledger')
                atomic_jsonl(path,previous+[dict(logical_request_fingerprint=key,model=params.get('model'),status='LOCAL_VALIDATION_REJECTED',error_category=type(exc).__name__,provider_dispatched=False,timestamp_utc=utc_now())])
                raise
        check()  # A cancellation during quota waiting must not dispatch a request.
        record=dict(config_sha256=self.config,attempt_number=len(self.rows)+1,logical_request_fingerprint=key,
            wire_payload_sha256=wire_hash,model=params.get('model'),status='STARTED_OUTCOME_UNKNOWN',started_at_utc=utc_now(),**reservation)
        self.rows.append(record);self.counts[key]+=1;self.persist(record)
        start=time.perf_counter()
        try:
            headers={}
            if self.governor is None:result=self.client.chat.completions.create(**params)
            else:
                response=self.client.with_raw_response.chat.completions.create(**params)
                headers={k:v for k,v in response.headers.items() if k.lower().startswith(('x-ratelimit-','retry-after'))}
                result=response.parse()
                usage=result.usage.model_dump() if getattr(result,'usage',None) else {}
                self.governor.finish(params['model'],reservation,usage,headers)
                record.update(token_usage=usage,rate_limit_headers=headers)
            record.update(status='RESPONSE_RECEIVED',ended_at_utc=utc_now(),wall_ms=(time.perf_counter()-start)*1000)
            self.persist(record);return result
        except BaseException as exc:
            if self.governor is not None:
                response=getattr(exc,'response',None)
                headers={k:v for k,v in getattr(response,'headers',{}).items() if k.lower().startswith(('x-ratelimit-','retry-after'))}
                self.governor.finish(params['model'],reservation,headers=headers,rate_limited=getattr(exc,'status_code',None)==429)
                record['rate_limit_headers']=headers
                body=getattr(exc,'body',{})
                if isinstance(body,dict):
                    error=body.get('error',body)
                    if isinstance(error,dict):
                        record['provider_error_code']=error.get('code')
                        # Preserve the limiting dimension/numbers without raw
                        # messages, organization IDs or credentials.
                        import re
                        message=str(error.get('message',''))
                        record['rate_limit_dimension']=next((v for v in ('TPM','RPM','TPD','RPD') if v in message),None)
                        record['rate_limit_numbers']={k:float(v) for k,v in re.findall(r'(Limit|Used|Requested)\s*[: ]\s*(\d+(?:\.\d+)?)',message)}
                        self.governor.observe_limit(params['model'],record['rate_limit_dimension'],record['rate_limit_numbers'])
            transport_unknown=isinstance(exc,(TimeoutError,ConnectionError)) or type(exc).__name__ in ('APITimeoutError','APIConnectionError')
            record.update(status='INTERRUPTED_OUTCOME_UNKNOWN' if not isinstance(exc,Exception) else 'REQUEST_OUTCOME_UNKNOWN' if transport_unknown else 'REQUEST_FAILED',
                error_category=type(exc).__name__,http_status=getattr(exc,'status_code',None),ended_at_utc=utc_now(),wall_ms=(time.perf_counter()-start)*1000)
            self.persist(record);raise
