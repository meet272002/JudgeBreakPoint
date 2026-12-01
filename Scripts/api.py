"""Lazy credential loading and bounded SDK requests. No raw exception logging."""
import os
import time
from .common import ROOT, ContractError, text
from .attempt_budget import AttemptBudgetExceeded,UnknownProviderOutcome

DEFAULT_TIMEOUT = 60.0
DEFAULT_ATTEMPTS = 3


class RequestFailure(RuntimeError):
    def __init__(self, attempts, error_type):
        self.attempts = attempts
        self.error_type = error_type
        super().__init__('request failed; provider error details intentionally redacted')


def private_key():
    """Read only root .env; reject placeholders and previously exposed keys."""
    import hashlib
    import json
    import re
    from dotenv import dotenv_values
    key=dotenv_values(ROOT/'.env').get('GROQ_API_KEY') or ''
    if not re.fullmatch(r'gsk_[A-Za-z0-9_-]{20,}',key):
        raise ContractError('private replacement GROQ_API_KEY required in root .env')
    retired=ROOT/'.local-tmp/security/retired_credential_fingerprints.json'
    if retired.exists() and hashlib.sha256(key.encode()).hexdigest() in json.loads(retired.read_text())['sha256']:
        raise ContractError('previously exposed credential must be revoked and replaced')
    # Also reject a credential left in the public example, without logging it.
    if key==dotenv_values(ROOT/'.env.example').get('GROQ_API_KEY'):
        raise ContractError('example credential cannot authorize execution')
    return key


def get_client(timeout=DEFAULT_TIMEOUT,require_private=False):
    from dotenv import load_dotenv
    from groq import Groq
    if require_private:
        key=private_key()
    else:
        load_dotenv(dotenv_path=ROOT / '.env', override=False)
        key = os.getenv('GROQ_API_KEY')
    if not key:
        raise ContractError('GROQ_API_KEY missing')
    return Groq(api_key=key, timeout=timeout, max_retries=0)


def call(client, params, validator, attempts=DEFAULT_ATTEMPTS, timeout=DEFAULT_TIMEOUT, sleep=None):
    if attempts <= 0 or not 0 < timeout <= 600:
        raise ContractError('invalid request bounds')
    sleep = sleep or time.sleep
    start = time.perf_counter()
    for attempt in range(1, attempts + 1):
        try:
            response = client.chat.completions.create(**params, timeout=timeout)
            choice = response.choices[0]
            if getattr(choice, 'finish_reason', None) == 'length':
                raise ContractError('truncated completion')
            value = validator(text(choice.message.content, 'completion'))
            usage = getattr(response, 'usage', None)
            usage = usage.model_dump() if hasattr(usage, 'model_dump') else None
            return value, dict(attempts=attempt, latency_ms=(time.perf_counter()-start)*1000,
                               latency_scope='request_including_retries_and_backoff', token_usage=usage,
                               returned_model=getattr(response, 'model', None), model_revision=None,
                               finish_reason=getattr(choice, 'finish_reason', None))
        except AttemptBudgetExceeded:
            raise
        except Exception as exc:
            from .quota import LocalValidationError,retry_after
            if isinstance(exc,LocalValidationError):raise
            rows=getattr(client,'rows',None)
            if isinstance(rows,list) and rows and rows[-1].get('status')=='REQUEST_OUTCOME_UNKNOWN':
                raise UnknownProviderOutcome('provider outcome unknown; explicit reconciliation required') from None
            error_type = type(exc).__name__
            print(f'Request attempt {attempt}/{attempts} failed ({error_type}); details redacted.', flush=True)
            if attempt < attempts:
                response=getattr(exc,'response',None)
                delay=retry_after(getattr(response,'headers',{}).get('retry-after'))
                # The shared governor handles long Retry-After without blocking
                # this retry loop; standalone calls honor it in <=30s segments.
                if getattr(client,'governor',None) is None:
                    while delay>0:
                        part=min(delay,30);sleep(part);delay-=part
                sleep(min(2 ** (attempt-1), 8))
    raise RequestFailure(attempts, error_type)


def request_options(parser):
    parser.add_argument('--timeout', type=float, default=DEFAULT_TIMEOUT)
    parser.add_argument('--max-attempts', type=int, default=DEFAULT_ATTEMPTS)


def validate_bounds(args):
    if not 0 < args.timeout <= 600 or not 1 <= args.max_attempts <= 10:
        raise ContractError('timeout must be (0,600]; attempts must be [1,10]')
