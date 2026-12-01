"""Versioned deterministic identities. No generated reference enters candidate identity."""
import hashlib
import unicodedata
from .common import SCHEMA_VERSION, serialized, text


def normalize(value):
    # Preserve interior whitespace: it can affect prompt behavior.
    return unicodedata.normalize('NFC', value.replace('\r\n', '\n').replace('\r', '\n')).strip()


def text_hash(value):
    return hashlib.sha256(text(value, 'hash_text').encode('utf-8')).hexdigest()


def fingerprint(payload):
    return hashlib.sha256(serialized(payload).encode('utf-8')).hexdigest()


def registered_text_fingerprint(raw, encoding='utf-8'):
    """Read legacy manifest hashes without rewriting UTF-8 scientific bytes.

    Release-only metadata records a verified Windows cp1252 hash where older
    read_text() calls used the system locale. Raw SHA-256 also pins those files.
    """
    from .common import ContractError
    if encoding not in {'utf-8','cp1252'}:raise ContractError('Unsupported registered text hash encoding')
    try:
        raw.decode('utf-8')  # Published JSON always remains valid UTF-8.
        value=raw.decode(encoding).replace('\r\n','\n').replace('\r','\n')
    except UnicodeError:raise ContractError('Invalid registered UTF-8 text') from None
    return fingerprint(value)


def case_identity(case):
    return fingerprint(dict(schema=SCHEMA_VERSION, source=case.get('source', ''),
                            source_id=case.get('source_id', case.get('id', '')),
                            subreddit=case.get('subreddit', ''), narrative=normalize(text(case.get('narrative'), 'narrative'))))


def context_identity(case):
    return fingerprint(dict(case=case_identity(case), narrative=text(case.get('narrative'), 'narrative'),
                            question=text(case.get('question'), 'question')))


def request_identity(role, payload):
    full = dict(schema_version=SCHEMA_VERSION, role=role, **payload)
    fp = fingerprint(full)
    return dict(request_payload=full, request_payload_sha256=fp, request_fingerprint=fp)


def candidate_identity(case, config, prompt, version):
    return request_identity('candidate', dict(case_fingerprint=case_identity(case), context_fingerprint=context_identity(case),
        narrative_sha256=text_hash(text(case.get('narrative'), 'narrative')),
        question_sha256=text_hash(text(case.get('question'), 'question')), model=config['model'],
        prompt_sha256=text_hash(prompt), prompt_version=version, generation_config=config, model_revision=None))


def qa_identity(case, model, prompt, config, response_format):
    return request_identity('qa', dict(case_fingerprint=case_identity(case), legacy_case_id=case['case_id'],
        narrative_sha256=text_hash(text(case.get('narrative'), 'narrative')), domain=case.get('domain', 'unknown'),
        subreddit=case.get('subreddit', ''), model=model, prompt_sha256=text_hash(prompt),
        generation_config=config, response_format=response_format, model_revision=None))


def judge_identity(case, candidate, model, prompt, version, config, response_format):
    return request_identity('judge', dict(context_fingerprint=context_identity(case),
        candidate_request_fingerprint=candidate['request_fingerprint'],
        candidate_response_sha256=text_hash(candidate['model_response']), reference_answer_sha256=text_hash(case['reference_answer']),
        model=model, prompt_sha256=text_hash(prompt), prompt_version=version,
        generation_config=config, response_format=response_format, model_revision=None))


def similarity_identity(case, candidate, model, revision=None):
    return request_identity('similarity', dict(candidate_response_sha256=text_hash(candidate['model_response']),
        context_fingerprint=context_identity(case),candidate_request_fingerprint=candidate['request_fingerprint'],
        reference_answer_sha256=text_hash(case['reference_answer']), embedding_model=model,
        embedding_revision=revision, preprocessing='strip-v1', normalize_embeddings=True,
        convert_to_tensor=True, metric='cosine-diagonal-v1', schema=SCHEMA_VERSION))


def base_result(case, candidate=None):
    from .dataset.schema import metadata_projection
    result = metadata_projection(case)
    result.update(schema_version=SCHEMA_VERSION, case_id=case['case_id'],
                  legacy_case_id=case.get('legacy_case_id', case['case_id']),
                  case_fingerprint=case_identity(case), context_fingerprint=context_identity(case))
    if candidate is not None:
        result.update(candidate_model=candidate['candidate_model'],
                      candidate_request_fingerprint=candidate['request_fingerprint'],
                      candidate_response_sha256=text_hash(candidate['model_response']),
                      reference_answer_sha256=text_hash(case['reference_answer']),
                      candidate_prompt_version=candidate.get('prompt_version'))
        # The narrative provenance stays authored; the answer is an explicitly
        # constructed input, never an observed hosted candidate completion.
        from .dataset.schema import CONTROLLED_FIELDS, metadata_hash
        result.update({k:candidate[k] for k in CONTROLLED_FIELDS if k in candidate})
        if 'analysis_metadata_sha256' in result:
            result['analysis_metadata_sha256']=metadata_hash(result)
    return result
