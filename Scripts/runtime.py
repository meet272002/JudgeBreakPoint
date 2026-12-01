"""Atomic stage snapshots with a recoverable, validated attempt ledger."""
from pathlib import Path
from .common import (ContractError, atomic_jsonl, existing_results, ledger_path,
                     publish_ledger, result_contract, utc_now)
from .api import RequestFailure
from .attempt_budget import AttemptBudgetExceeded,invoke_worker
from .dataset.schema import equivalent_scientific_result, refresh_metadata


def execute_jobs(jobs, output, kind, worker, overwrite=False, skip_exhausted=None):
    """No final publication on any failure. Successful attempts remain resumable.

    Workers are called only for unmatched full request fingerprints. Historical
    records lacking v2 identity are refused, rather than implicitly migrated.
    """
    old, cached = ([], {}) if overwrite else existing_results(output, kind)
    attempts_path = ledger_path(output, 'attempts')
    attempts, pending_cache = ([], {}) if overwrite else existing_results(attempts_path, kind)
    for key, row in pending_cache.items():
        if key in cached and not equivalent_scientific_result(cached[key], row):
            raise ContractError('conflicting published and pending cache')
        cached[key] = row
    new, failures, used, seen = [], 0, [], set()
    for base in jobs:
        key = base['request_fingerprint']
        if key in seen:
            continue
        seen.add(key)
        if key in cached:
            used.append(refresh_metadata(cached[key],base))
            continue
        if skip_exhausted is not None and skip_exhausted(key):
            # Existing failed attempt evidence remains durable. Never retry a
            # known exhausted job merely because another batch is requested.
            path=Path(str(output)+'.exhausted.jsonl')
            from .common import read_jsonl
            skipped,rejects=read_jsonl(path) if path.exists() else ([],[])
            if rejects:raise ContractError('invalid exhausted-job checkpoint')
            if not any(r['request_fingerprint']==key for r in skipped):
                atomic_jsonl(path,skipped+[dict(request_fingerprint=key,case_id=base['case_id'],status='RETRY_LIMIT_EXHAUSTED',provider_dispatched=False)])
            continue
        fatal_budget=False
        try:
            result = {**base, **invoke_worker(key,worker,base), 'status': 'success', 'error': None,
                      'timestamp_utc': utc_now()}
            result_contract(result, kind)
        except Exception as exc:
            fatal_budget=isinstance(exc,AttemptBudgetExceeded)
            failures += 1
            result = {**base, 'status': 'failed', 'error_code': type(exc).__name__,
                      'attempts': exc.attempts if isinstance(exc, RequestFailure) else 0,
                      'timestamp_utc': utc_now()}
        # Durable after each completed job. Failed attempts never become cache hits.
        attempts.append(result)
        atomic_jsonl(attempts_path, attempts)
        new.append(result)
        if fatal_budget:raise AttemptBudgetExceeded('attempt allowance exhausted; stopped with successful attempts preserved')
    if failures:
        raise ContractError('required requests failed; final output preserved; see attempts ledger')
    if not seen:
        raise ContractError('no valid requested jobs')
    # Include successful recovered pending results, retain prior evidence once only.
    result_by_key = {row['request_fingerprint']: row for row in old if row['status'] == 'success'}
    failed_old = [row for row in old if row['status'] == 'failed']
    for row in used + new:
        if row['status'] == 'success':
            result_by_key[row['request_fingerprint']] = row
    final = failed_old + list(result_by_key.values())
    for row in final:
        result_contract(row, kind)
    # An entirely exhausted selection has no successful snapshot to publish;
    # keep the explicit exhausted ledger without creating an empty cache file.
    if final:atomic_jsonl(output, final)
    return final
