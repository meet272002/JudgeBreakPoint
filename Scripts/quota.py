"""Sequential free-account pacing. Estimates are token heuristics, never byte ceilings."""
import json
import math
import re
import time
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
from .common import ContractError
from .attempt_budget import AttemptBudgetExceeded


class LocalValidationError(ContractError):pass


def estimate_tokens(params):
    # Without downloading provider tokenizers: 3 Unicode characters/token, with
    # one token/non-ASCII UTF-8 byte and 128 chat/schema overhead tokens. This is
    # a conservative planning heuristic, NOT an exact tokenizer or a hard bound.
    value=json.dumps([params.get('messages'),params.get('response_format')],ensure_ascii=False)
    ascii_chars=sum(ord(c)<128 for c in value)
    non_ascii_bytes=sum(len(c.encode('utf-8')) for c in value if ord(c)>=128)
    return math.ceil(ascii_chars/3)+non_ascii_bytes+128


def retry_after(value,now=None):
    try:return max(0,float(value))
    except (TypeError,ValueError):
        try:return max(0,parsedate_to_datetime(value).timestamp()-(time.time() if now is None else now))
        except (TypeError,ValueError,OverflowError):return 0


def reset_seconds(value):
    parts=re.findall(r'(\d+(?:\.\d+)?)(ms|h|m|s)',str(value or ''))
    return sum(float(n)*{'ms':.001,'s':1,'m':60,'h':3600}[unit] for n,unit in parts)


class QuotaGovernor:
    """Single foreground writer; account headroom includes all prior run evidence.

    Token buckets use verified TPM and are tightened by response headers. Daily
    limits reserve estimated input plus the output cap BEFORE provider dispatch;
    actual usage replaces that reservation after success. Unknown outcomes retain
    the full reservation. A fresh process cools down one minute on resume.
    """
    def __init__(self,limits,ledger=(),used=None,clock=None,sleep=None):
        from .execution_control import sleep as foreground_sleep
        self.limits=limits;self.clock=clock or time.monotonic;self.sleep=sleep or foreground_sleep
        now=self.clock();self.state={}
        for model,limit in limits.items():
            prior=(used or {}).get(model,{})
            self.state[model]=dict(tokens=float(limit['tpm']),updated=now,next_request=now,
                requests=prior.get('requests',0),daily_tokens=prior.get('tokens',0),cooldown=now,
                effective_interval=60/limit['rpm'],evidence_expires=now)
        for row in ledger:
            model=row['model'];s=self.state[model];s['requests']+=1
            s['daily_tokens']+=row.get('token_usage',{}).get('total_tokens') or row.get('reserved_tokens',self.limits[model]['tpm'])
            try:age=max(0,(datetime.now(timezone.utc)-datetime.fromisoformat(row.get('ended_at_utc',row['started_at_utc']))).total_seconds())
            except (KeyError,ValueError,TypeError):age=0
            s['cooldown']=max(s['cooldown'],now+max(0,61-age))
            headers=row.get('rate_limit_headers',{})
            if row.get('http_status')==429:
                delay=max(retry_after(headers.get('retry-after')),reset_seconds(headers.get('x-ratelimit-reset-tokens')))
                s['cooldown']=max(s['cooldown'],now+max(0,delay-age))
                if age<300:self.observe_limit(model,row.get('rate_limit_dimension'),row.get('rate_limit_numbers',{}),300-age)

    def observe_limit(self,model,dimension,numbers,ttl=300):
        """A lower effective request rate, only while fresh response evidence lasts.

        A provider sublimit can cover an undocumented token component. Do not
        turn it into a permanent combined-TPM cap or reject valid output caps.
        """
        limit=numbers.get('Limit');requested=numbers.get('Requested')
        if dimension=='TPM' and isinstance(limit,(int,float)) and isinstance(requested,(int,float)) and 0<limit<self.limits[model]['tpm'] and requested>0:
            s=self.state[model];s['effective_interval']=max(60/self.limits[model]['rpm'],60*requested/limit)
            s['evidence_expires']=self.clock()+min(300,max(0,ttl))
            s['next_request']=max(s['next_request'],self.clock()+s['effective_interval'])

    def ready_in(self,params):
        """Non-reserving readiness probe; never sleeps or spends quota."""
        model=params.get('model');cap=params.get('max_completion_tokens')
        if model not in self.limits or type(cap) is not int or cap<=0 or not isinstance(params.get('messages'),list):
            raise LocalValidationError('invalid model/messages/output cap')
        amount=estimate_tokens(params)+cap;s=self.state[model];limit=self.limits[model];now=self.clock()
        if amount>limit['tpm']:raise LocalValidationError('estimated single-request TPM insufficient')
        if s['requests']>=limit['rpd'] or s['daily_tokens']+amount>limit['tpd']:raise AttemptBudgetExceeded('daily quota insufficient')
        tokens=min(limit['tpm'],s['tokens']+(now-s['updated'])*limit['tpm']/60)
        return max(0,s['cooldown']-now,s['next_request']-now,(amount-tokens)*60/limit['tpm'])

    def prepare(self,params):
        model=params.get('model')
        if model not in self.limits:raise LocalValidationError('model not in verified account scope')
        cap=params.get('max_completion_tokens')
        if type(cap) is not int or cap<=0 or not isinstance(params.get('messages'),list):
            raise LocalValidationError('valid messages and explicit output cap required')
        amount=estimate_tokens(params)+cap;limit=self.limits[model];s=self.state[model]
        if amount>limit['tpm']:raise LocalValidationError('estimated tokens plus output cap exceed single-request TPM')
        if s['requests']>=limit['rpd'] or s['daily_tokens']+amount>limit['tpd']:
            raise AttemptBudgetExceeded('verified remaining daily quota insufficient; checkpoint preserved')
        waited=0.
        while True:
            now=self.clock();s['tokens']=min(limit['tpm'],s['tokens']+(now-s['updated'])*limit['tpm']/60);s['updated']=now
            delay=max(0,s['cooldown']-now,s['next_request']-now,(amount-s['tokens'])*60/limit['tpm'])
            if delay<=.001:break
            delay=min(delay,30);before=self.clock();self.sleep(delay);waited+=max(0,self.clock()-before)
        s['tokens']-=amount;s['daily_tokens']+=amount;s['requests']+=1
        interval=s['effective_interval'] if self.clock()<s['evidence_expires'] else 60/limit['rpm']
        s['next_request']=self.clock()+interval
        return dict(estimated_input_tokens=amount-cap,reserved_tokens=amount,pacing_seconds=waited)

    def finish(self,model,reservation,usage=None,headers=None,rate_limited=False):
        s=self.state[model];limit=self.limits[model];headers={k.lower():v for k,v in (headers or {}).items()}
        actual=(usage or {}).get('total_tokens')
        if type(actual) is int and actual>=0:
            adjustment=reservation['reserved_tokens']-actual
            s['tokens']=min(limit['tpm'],s['tokens']+adjustment);s['daily_tokens']-=adjustment
        # Never increase local headroom based on a header, nor infer plan billing.
        for key,field in [('x-ratelimit-remaining-tokens','tokens')]:
            try:s[field]=min(s[field],max(0,float(headers[key])))
            except (KeyError,ValueError,TypeError):pass
        try:s['requests']=max(s['requests'],limit['rpd']-int(headers['x-ratelimit-remaining-requests']))
        except (KeyError,ValueError,TypeError):pass
        delay=retry_after(headers.get('retry-after'))
        if rate_limited:
            # Some provider sublimits are not in the console/remaining-token
            # header. A real 429 triggers full reported token-reset cooldown,
            # not repeated probes while that server window remains constrained.
            delay=max(delay+.5,reset_seconds(headers.get('x-ratelimit-reset-tokens')),2)
            s['tokens']=0
        if delay:s['cooldown']=max(s['cooldown'],self.clock()+delay)
