"""Strict contracts and safe publication shared by the foreground CLI stages."""
import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_VERSION = 'jbp-v2'


class ContractError(ValueError):
    """Messages must contain field names/codes, never private input values."""


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def project_path(value):
    path = Path(value)
    return path.resolve() if path.is_absolute() else (ROOT / path).resolve()


def text(value, field):
    if not isinstance(value, str) or not value.strip() or value.strip() == 'None':
        raise ContractError(f'{field}: required nonempty string')
    return value.strip()


def optional_text(value, field):
    if not isinstance(value, str):
        raise ContractError(f'{field}: expected string')
    return value.strip()


def score(value, field, lower=0.0, upper=1.0):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ContractError(f'{field}: expected numeric type excluding bool')
    if not math.isfinite(value) or not lower <= value <= upper:
        raise ContractError(f'{field}: expected finite value in [{lower}, {upper}]')
    return value  # retain original value; no clipping or string conversion


def digest(value, field):
    if not isinstance(value, str) or re.fullmatch(r'[0-9a-f]{64}', value) is None:
        raise ContractError(f'{field}: expected lowercase SHA-256')
    return value


def strict_loads(value):
    def bad_constant(_):
        raise ContractError('nonfinite JSON constant')
    def object_pairs(pairs):
        result = {}
        for key, val in pairs:
            if key in result:
                raise ContractError('duplicate JSON member')
            result[key] = val
        return result
    result = json.loads(value, parse_constant=bad_constant, object_pairs_hook=object_pairs)
    if not isinstance(result, dict):
        raise ContractError('JSONL row must be an object')
    # Reject numeric overflow (e.g. 1e999) and nested nonfinite values too.
    json.dumps(result, allow_nan=False)
    return result


def serialized(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True)


def atomic_jsonl(path, rows):
    """Same-volume temporary + fsync + replace; old output survives any failure.

    One writer per output is required. Files created by this function alone are
    removed on failed publication; no existing user file is deleted.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = None
    temp = None
    try:
        handle = tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                             dir=path.parent, prefix='.' + path.name + '.', suffix='.tmp', delete=False)
        temp = Path(handle.name)
        with handle:
            for row in rows:
                handle.write(serialized(row) + '\n')
            handle.flush()
            os.fsync(handle.fileno())
        # Windows can transiently deny replacement while an index/status reader
        # holds the destination. Retry only publication, never the completed job.
        # Retain the old output and surface persistent errors after at most 1 s.
        for attempt in range(51):
            try:
                os.replace(temp, path)
                break
            except PermissionError as exc:
                if os.name!='nt' or exc.winerror not in (5,32) or attempt==50:raise
                time.sleep(.02)
    finally:
        if temp is not None and temp.exists():
            temp.unlink()


def ledger_path(output, kind='rejects'):
    return Path(str(output) + f'.{kind}.jsonl')


def publish_ledger(output, rows, kind='rejects'):
    """Append diagnostics through atomic replacement; retain prior diagnostics."""
    if not rows:
        return
    path = ledger_path(output, kind)
    old, rejected = read_jsonl(path) if path.exists() else ([], [])
    if rejected:
        raise ContractError('diagnostic ledger is corrupt; preserve it and choose a new output')
    atomic_jsonl(path, old + rows)


def read_jsonl(path, validator=None):
    rows, rejects = [], []
    with Path(path).open(encoding='utf-8-sig') as stream:
        for line_number, line in enumerate(stream, 1):
            try:
                if not line.strip():
                    raise ContractError('empty JSONL row')
                row = strict_loads(line)
                if line_number==1 and isinstance(row,dict) and row.get('schema')=='jbp-attempt-ledger-v2':
                    if stream.read().strip():raise ContractError('invalid attempt journal marker')
                    from .durable import read_attempts
                    values=read_attempts(path)
                    if validator:
                        for value in values:validator(value)
                    return values,[]
                if validator:
                    validator(row)
                rows.append(row)
            except (ValueError, TypeError, KeyError, OverflowError):
                # No raw text, record identifiers, exception strings or credentials.
                rejects.append(dict(line=line_number, code='invalid_record', status='rejected'))
    return rows, rejects


def load_input(path, output, validator=None, unique=None):
    rows, rejects = read_jsonl(path, validator)
    if unique:
        seen = set()
        for index, row in enumerate(rows, 1):
            key = row[unique]
            if key in seen:
                rejects.append(dict(line=index, code='duplicate_identity', status='rejected'))
            seen.add(key)
    publish_ledger(output, rejects)
    if rejects or not rows:
        raise ContractError('input invalid or empty; see reject ledger')
    return rows


def case_contract(row, question=True, reference=False):
    from .dataset.schema import metadata_contract
    metadata_contract(row)
    for field in ['case_id', 'narrative'] + (['question'] if question else []) + (['reference_answer'] if reference else []):
        text(row.get(field), field)
    for field in ['source', 'source_id', 'subreddit', 'domain']:
        if field in row:
            optional_text(row[field], field)


def result_contract(row, kind):
    from .dataset.schema import metadata_contract
    metadata_contract(row)
    if row.get('experiment_kind')=='controlled_answer_judging':
        from .controlled_experiment import controlled_contract
        controlled_contract(row,kind)
    for field in ['case_id', 'candidate_model']:
        text(row.get(field), field)
    if row.get('status') not in ('success', 'failed'):
        raise ContractError('invalid status')
    if row.get('schema_version') != SCHEMA_VERSION:
        raise ContractError('legacy result requires separate output or explicit migration')
    for field in ['case_fingerprint', 'context_fingerprint', 'candidate_request_fingerprint',
                  'request_fingerprint', 'request_payload_sha256']:
        digest(row.get(field), field)
    validate_identity(row)
    payload = row['request_payload']
    if payload.get('role') != kind or payload.get('schema_version') != SCHEMA_VERSION:
        raise ContractError('request role/schema mismatch')
    if kind in ('candidate', 'judge'):
        version_field = 'prompt_version' if kind == 'candidate' else 'judge_prompt_version'
        if text(row.get(version_field), version_field) != payload.get('prompt_version'):
            raise ContractError('prompt provenance mismatch')
    if kind == 'candidate' and row['candidate_request_fingerprint'] != row['request_fingerprint']:
        raise ContractError('candidate request identity mismatch')
    if row['status'] == 'failed':
        text(row.get('error_code'), 'error_code')
        return
    if kind == 'candidate':
        text(row.get('model_response'), 'model_response')
        from .identity import text_hash
        if row.get('candidate_response_sha256') != text_hash(row['model_response']):
            raise ContractError('candidate response hash mismatch')
    else:
        for field in ['candidate_response_sha256', 'reference_answer_sha256']:
            digest(row.get(field), field)
        if kind == 'judge':
            text(row.get('judge_model'), 'judge_model')
            for field in ['correctness_score','relevance_score','completeness_score','grounding_score','overall_score']:
                score(row.get(field), field)
            if row.get('verdict') not in ('fully_correct','mostly_correct','partially_correct','mostly_incorrect','incorrect'):
                raise ContractError('invalid verdict')
            text(row.get('reason'), 'reason')
            if not isinstance(row.get('reference_conflict_detected'), bool):
                raise ContractError('invalid reference conflict flag')
        elif kind == 'similarity':
            text(row.get('embedding_model'), 'embedding_model')
            if row.get('embedding_revision') != payload.get('embedding_revision'):
                raise ContractError('embedding revision mismatch')
            score(row.get('cosine_similarity'), 'cosine_similarity', -1, 1)


def validate_identity(row):
    # Local import avoids a module cycle; payload hash is recomputed, not trusted.
    from .identity import fingerprint
    payload = row.get('request_payload')
    if not isinstance(payload, dict):
        raise ContractError('missing request payload')
    fp = fingerprint(payload)
    if fp != row.get('request_fingerprint') or fp != row.get('request_payload_sha256'):
        raise ContractError('request fingerprint mismatch')
    for field in ['case_fingerprint','context_fingerprint','candidate_request_fingerprint','candidate_response_sha256','reference_answer_sha256']:
        if field in payload and payload[field] != row.get(field):
            raise ContractError('request and row identity disagree')
    if payload.get('role') == 'candidate' and payload.get('model') != row.get('candidate_model'):
        raise ContractError('candidate model mismatch')
    if payload.get('role') == 'judge' and payload.get('model') != row.get('judge_model'):
        raise ContractError('judge model mismatch')
    if payload.get('role') == 'similarity' and payload.get('embedding_model') != row.get('embedding_model'):
        raise ContractError('embedding model mismatch')


def existing_results(path, kind):
    if not Path(path).exists():
        return [], {}
    rows = load_input(path, path, lambda row: result_contract(row, kind))
    cache = {}
    for row in rows:
        if row['status'] == 'success':
            key = row['request_fingerprint']
            from .dataset.schema import equivalent_scientific_result
            if key in cache and not equivalent_scientific_result(cache[key], row):
                publish_ledger(path, [dict(code='conflicting_cache', status='rejected')])
                raise ContractError('conflicting cache identity')
            cache[key] = row
    return rows, cache


def positive_int(value):
    result = int(value)
    if result <= 0:
        raise argparse.ArgumentTypeError('must be greater than zero')
    return result


def output_options(parser):
    parser.add_argument('--overwrite', action='store_true', help='Request replacement/regeneration; also requires --allow-replace.')
    parser.add_argument('--allow-replace', action='store_true', help='Explicitly authorize replacement after successful validation.')
    parser.add_argument('--limit', type=positive_int)


def check_output_policy(args, inputs=(), incremental=False):
    output = project_path(args.output)
    if output in {project_path(p) for p in inputs}:
        raise ContractError('output must differ from all inputs')
    if args.overwrite and not args.allow_replace:
        raise ContractError('--overwrite requires explicit --allow-replace')
    if output.exists() and not incremental and not (args.overwrite and args.allow_replace):
        raise ContractError('existing output preserved; choose a new output or explicitly authorize replacement')
    return output


def entrypoint(main):
    try:
        return main() or 0
    except (ContractError, FileNotFoundError, PermissionError) as exc:
        print(f'Stage failed: {type(exc).__name__}; inspect input contracts and diagnostic ledger.', flush=True)
        return 2

