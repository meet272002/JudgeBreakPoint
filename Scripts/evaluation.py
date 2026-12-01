"""Validate case/candidate joins before judge or embedding initialization."""
from .common import (ContractError, case_contract, load_input, project_path,
                     publish_ledger, result_contract)
from .identity import case_identity, context_identity, text_hash


def evaluation_inputs(args, output):
    cases = load_input(project_path(args.cases), output,
                       lambda r: case_contract(r, reference=True), unique='case_id')
    candidates = load_input(project_path(args.model_outputs), output,
                            lambda r: result_contract(r, 'candidate'))
    by_id = {r['case_id']: r for r in cases}
    joined, rejects = [], []
    seen = {}
    for row in candidates:
        if row['status'] != 'success':
            rejects.append(dict(code='upstream_candidate_failed', status='rejected'))
            continue
        case = by_id.get(row['case_id'])
        if (case is None or row['case_fingerprint'] != case_identity(case)
                or row['context_fingerprint'] != context_identity(case)):
            rejects.append(dict(code='missing_or_changed_case_context', status='rejected'))
            continue
        fp = row['request_fingerprint']
        if fp in seen:
            if seen[fp] != row:
                rejects.append(dict(code='conflicting_candidate_duplicate', status='rejected'))
            continue
        seen[fp] = row
        joined.append((case, row))
    publish_ledger(output, rejects)
    if rejects:
        raise ContractError('upstream candidate coverage failed; see rejects ledger')
    if not joined:
        raise ContractError('no valid candidates')
    return joined[:args.limit]
