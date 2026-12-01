"""Validate the actual v2 merge contract without repairing source evidence."""
from collections import defaultdict
import math
from Scripts.common import ContractError, SCHEMA_VERSION, digest, score, serialized, strict_loads, text
from Scripts.identity import fingerprint

ARITHMETIC_TOLERANCE = 1e-9
HASH_FIELDS = ('case_fingerprint', 'context_fingerprint', 'candidate_request_fingerprint',
               'candidate_response_sha256', 'reference_answer_sha256',
               'judge_request_fingerprint', 'similarity_request_fingerprint')
PRIVATE_FIELDS = {'narrative','question','reference_answer','model_response','candidate_response',
                  'reason','judge_reason','error','request_payload','label_evidence','difficulty_annotation_rationale'}


def merged_contract(row):
    from Scripts.dataset.schema import metadata_contract
    metadata_contract(row)
    if row.get('execution_mode')=='MOCK' and row.get('synthetic') is not True:
        raise ContractError('mocked output cannot be treated as actual measurement')
    if row.get('schema_version') != SCHEMA_VERSION or row.get('status') != 'success':
        raise ContractError('expected successful v2 merged result')
    for field in ('case_id','candidate_model','judge_model','embedding_model'):
        text(row.get(field), field)
    for field in HASH_FIELDS:
        digest(row.get(field), field)
    j = score(row.get('judge_score'), 'judge_score')
    c = score(row.get('raw_cosine_similarity'), 'raw_cosine_similarity', -1, 1)
    expected = {'normalized_similarity': (c+1)/2,
                'absolute_disagreement': abs(j-(c+1)/2), 'signed_disagreement': j-(c+1)/2}
    for field, value in expected.items():
        score(row.get(field), field, -1 if field=='signed_disagreement' else 0, 1)
        if not math.isclose(row[field], value, rel_tol=0, abs_tol=ARITHMETIC_TOLERANCE):
            raise ContractError('derived arithmetic inconsistent')
    direction = 'judge_above_semantic' if row['signed_disagreement']>0 else 'judge_below_semantic' if row['signed_disagreement']<0 else 'aligned'
    if row.get('disagreement_direction') != direction:
        raise ContractError('direction inconsistent')
    for field in ('correctness_score','relevance_score','completeness_score','grounding_score'):
        if row.get(field) is not None:
            score(row[field], field)
    if 'synthetic' in row and not isinstance(row['synthetic'], bool):
        raise ContractError('invalid synthetic provenance')
    if (row.get('source')=='synthetic' or row['case_id'].startswith('SYNTHETIC')) and row.get('synthetic') is not True:
        raise ContractError('synthetic markers require explicit provenance')
    for field in ('experiment_id','domain','subreddit','reasoning_type','reference_model','candidate_prompt_version',
                  'judge_prompt_version','candidate_model_family','judge_model_family','response_length_category'):
        value=row.get(field)
        if value is not None and (not isinstance(value,str) or len(value)>200):
            raise ContractError('invalid subgroup metadata')
    if row.get('difficulty') is not None and (isinstance(row['difficulty'],bool) or not isinstance(row['difficulty'],(str,int,float))):
        raise ContractError('invalid difficulty metadata')
    for field in ('judge_generation_config','candidate_generation_config'):
        if row.get(field) is not None and not isinstance(row[field], dict):
            raise ContractError('invalid generation configuration')


def observation_key(row):
    return tuple(row[field] for field in ('case_fingerprint','context_fingerprint','candidate_request_fingerprint',
                                         'judge_request_fingerprint','similarity_request_fingerprint'))


def configuration_ids(row):
    judge = dict(model=row['judge_model'], version=row.get('judge_prompt_version'),
                 generation=row.get('judge_generation_config'), prompt_hash=row.get('judge_prompt_sha256'))
    embedding = dict(model=row['embedding_model'], revision=row.get('embedding_revision'),
                     encoding=row.get('embedding_configuration', 'legacy-v2-recorded-defaults'))
    candidate = dict(model=row['candidate_model'], version=row.get('candidate_prompt_version'),
                     generation=row.get('candidate_generation_config'), prompt_hash=row.get('candidate_prompt_sha256'))
    return {'judge_configuration': fingerprint(judge), 'embedding_configuration_id': fingerprint(embedding),
            'candidate_configuration': fingerprint(candidate)}


def parse_input(path):
    records=[];rejects=[];line_numbers=[]
    with open(path,encoding='utf-8-sig') as stream:
        for number,line in enumerate(stream,1):
            try:record=strict_loads(line)
            except (ValueError,TypeError,OverflowError):
                rejects.append(dict(line=number,code='invalid_json_object'));continue
            records.append(record);line_numbers.append(number)
    return records,rejects,line_numbers


def validate_rows(rows, parse_rejects=(), synthetic=False, selectors=None, line_numbers=None):
    from Scripts.exploratory import result_mode
    result_mode(rows)  # Never permit pooling across exploratory/scientific modes.
    selectors = selectors or {}
    counts = dict(input_rows=len(rows)+len(parse_rejects), valid_unique_rows=0,
                  invalid_rows=len(parse_rejects), exact_duplicates=0, conflicting_duplicates=0,
                  included_rows=0, excluded_rows=0)
    rejects = list(parse_rejects)
    groups = defaultdict(dict)
    for number, row in enumerate(rows, 1):
        source_line=line_numbers[number-1] if line_numbers is not None else number
        try:
            merged_contract(row)
            if bool(row.get('synthetic', False)) != synthetic:
                raise ContractError('synthetic/experimental provenance mismatch')
            key = observation_key(row)
            canonical = serialized(row)
            if canonical in groups[key]:
                counts['exact_duplicates'] += 1
            else:
                groups[key][canonical] = (source_line,row)
        except (ValueError,TypeError,KeyError):
            counts['invalid_rows'] += 1
            rejects.append(dict(line=source_line,code='invalid_merged_record'))
    included = []
    for group in groups.values():
        if len(group)>1:
            counts['conflicting_duplicates'] += len(group)
            rejects.extend(dict(line=n,code='conflicting_observation') for n,_ in group.values())
            continue
        _, source = next(iter(group.values()))
        counts['valid_unique_rows'] += 1
        row = dict(source, **configuration_ids(source))
        if any(value is not None and row.get(key)!=value for key,value in selectors.items()):
            counts['excluded_rows'] += 1
        else:
            # Reports never receive raw text; preserve input files themselves.
            included.append({k:v for k,v in row.items() if k not in PRIVATE_FIELDS})
    counts['included_rows'] = len(included)
    assert counts['input_rows'] == sum(counts[k] for k in ('valid_unique_rows','invalid_rows','exact_duplicates','conflicting_duplicates'))
    assert counts['valid_unique_rows'] == counts['included_rows']+counts['excluded_rows']
    return included, dict(counts=counts,rejects=rejects,arithmetic_absolute_tolerance=ARITHMETIC_TOLERANCE,
        source_values_repaired=False,identity_verification='SHA-256 format; optional upstream linkage required for payload verification',
        metadata_missing={key:sum(r.get(key) in (None,'','unknown') for r in included) for key in
                          ('domain','subreddit','difficulty','reasoning_type','reference_model','experiment_id')})


def coverage_summary(reconciliation, input_rows, allow_partial=False):
    if reconciliation is None:
        return dict(status='UNKNOWN',complete=None,missing_upstream_results=None,failed_upstream_jobs=None,
                    failed_upstream_rows=None,
                    reason='No merge reconciliation supplied; successful merged rows provide no planned denominator.')
    if reconciliation.get('schema_version')!='jbp-merge-accounting-v2' or reconciliation.get('output_published') is not True:
        raise ContractError('unpublished or invalid reconciliation')
    if reconciliation.get('successful_merged_rows')!=input_rows:
        raise ContractError('reconciliation does not describe input row count')
    missing = failed = invalid = 0
    for role in ('judge','similarity'):
        stats = reconciliation.get(role,{})
        names = ('input_rows','valid_rows','failed_rows','invalid_rows','exact_duplicate_rows',
                 'conflicting_duplicate_rows','excluded_rows','unmatched_rows','matched_unique_rows')
        if any(type(stats.get(key)) is not int or stats[key]<0 for key in names):
            raise ContractError('invalid reconciliation counts')
        if stats['input_rows']!=sum(stats[key] for key in ('valid_rows','failed_rows','invalid_rows','exact_duplicate_rows','conflicting_duplicate_rows','excluded_rows')):
            raise ContractError('reconciliation partition inconsistent')
        if stats['valid_rows']!=stats['matched_unique_rows']+stats['unmatched_rows']:
            raise ContractError('reconciliation match counts inconsistent')
        missing += stats['unmatched_rows']
        failed += stats['failed_rows']
        invalid += stats['invalid_rows']+stats['conflicting_duplicate_rows']
    complete = not (missing or failed or invalid or reconciliation.get('ambiguous_keys',0))
    if not complete and not allow_partial:
        raise ContractError('partial coverage requires --allow-partial')
    return dict(status='KNOWN',complete=complete,missing_upstream_results=missing,
                failed_upstream_jobs=None,failed_upstream_rows=failed,invalid_upstream_rows=invalid,
                failed_job_count_reason='Reconciliation counts rows, not unique failed jobs; optional upstream artifacts provide job identities.',
                denominator_scope='Provided judge/similarity artifacts, not the full planned experiment.',
                reconciliation=reconciliation)
