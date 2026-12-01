"""Versioned dataset contracts, separated from model request identity."""
from copy import deepcopy
from functools import lru_cache
import json
from Scripts.common import ROOT, ContractError
from Scripts.identity import fingerprint

PREPROCESSING_VERSION='preprocess-v3'
PRIVACY_VERSION='privacy-v1'
REASONING_VERSION='reasoning-v1'
DIFFICULTY_VERSION='difficulty-v1'
DOMAIN_VERSION='domain-v1'
METADATA_FIELDS=(
 'domain','subreddit','source','source_id','source_revision','source_id_type','source_record_sha256',
 'domain_method','domain_mapping_version','domain_status','domain_uncertainty',
 'reasoning_type','proposed_reasoning_type','reviewed_reasoning_type','secondary_reasoning_types','reasoning_validation_status','reasoning_taxonomy_version',
 'difficulty','preliminary_narrative_complexity','proposed_question_difficulty','reviewed_question_difficulty',
 'difficulty_validation_status','difficulty_rubric_version','difficulty_annotation_rationale','labels_validated',
 'suitability_status','suitability_reasons','suitability_method','privacy_risk_flags','redaction_status','privacy_policy_version','human_review_required',
 'annotation_provenance','label_evidence','dataset_manifest_id','dataset_content_hash','dataset_partition',
 'qa_quality_status','qa_quality_version','qa_semantic_validation_status','synthetic','experiment_id',
 'reference_type','reference_model','reference_prompt_version')
METADATA_FIELDS+=('source_kind','source_dataset','source_group_id','authoring_method','draft_status','review_status','privacy_status',
 'experiment_mode','human_correctness_labels','reference_validation_status','execution_mode','authored_benchmark_id','authored_source_kind','authored_case_fingerprint','scenario_theme')
CONTROLLED_FIELDS=('experiment_kind','response_source_kind','controlled_variant_id',
 'controlled_category','proposed_correctness_category','controlled_review_status','controlled_source_sha256')
METADATA_FIELDS+=CONTROLLED_FIELDS


def provenance_kind(row):
    kind=row.get('source_kind')
    known={'ai_assisted_authored','human_authored','external_dataset','software_test_fixture','constructed_challenge_response','observed_model_response'}
    if kind is not None and kind not in known:raise ContractError('unknown source provenance kind')
    if kind=='software_test_fixture' and row.get('synthetic') is not True:
        raise ContractError('explicit software fixture provenance requires synthetic=true')
    if kind in ('ai_assisted_authored','human_authored','external_dataset') and row.get('synthetic') is True:
        raise ContractError('authored/external sources cannot be relabelled as fixtures')
    return kind or ('software_test_fixture' if row.get('synthetic') is True else 'legacy_unspecified')


@lru_cache(maxsize=None)
def configuration(name):
    return json.loads((ROOT/'config/dataset'/name).read_text(encoding='utf-8'))


def metadata_payload(row):
    return {key:deepcopy(row[key]) for key in METADATA_FIELDS if key in row}


def metadata_hash(row):
    return fingerprint(metadata_payload(row))


def metadata_contract(row):
    kind=provenance_kind(row)
    from Scripts.exploratory import MODE,SCIENTIFIC
    if row.get('experiment_mode',SCIENTIFIC) not in (MODE,SCIENTIFIC):raise ContractError('unknown experiment mode')
    if row.get('experiment_mode')==MODE and (row.get('labels_validated') is not False or row.get('reference_validation_status')!='DRAFT_UNVERIFIED' or row.get('synthetic') is not False or row.get('execution_mode')=='MOCK'):
        raise ContractError('exploratory results require real provenance and explicitly unverified references/labels')
    if kind=='constructed_challenge_response':raise ContractError('controlled responses require a separate challenge adapter; not candidate outputs')
    if kind in ('ai_assisted_authored','human_authored','external_dataset') and row.get('synthetic') is True:
        raise ContractError('authored/external data must not masquerade as software test fixtures')
    if row.get('labels_validated') not in (None,False,True) or ('labels_validated' in row and not isinstance(row['labels_validated'],bool)):
        raise ContractError('invalid label validation flag')
    for field in ('proposed_question_difficulty','reviewed_question_difficulty'):
        if row.get(field) is not None and (type(row[field]) is not int or not 1<=row[field]<=5):
            raise ContractError('difficulty must be unknown or an integer 1..5')
    if row.get('reasoning_type') not in (None,'unknown','general_reasoning') and row['reasoning_type'] not in configuration('reasoning_v1.json')['categories']:
        raise ContractError('unknown reasoning category')
    if row.get('analysis_metadata_sha256') is not None and row['analysis_metadata_sha256']!=metadata_hash(row):
        raise ContractError('analysis metadata fingerprint mismatch')
    if row.get('labels_validated') is True:
        from .annotation import verify_receipt
        if not verify_receipt(row,allow_synthetic=False):
            raise ContractError('review evidence required; standalone Boolean is insufficient')


def metadata_projection(row):
    metadata_contract(row)
    values=metadata_payload(row)
    if 'labels_validated' not in values:values['labels_validated']=False
    # Legacy v2 fixtures/callers may append metadata after base_result. Preserve
    # that interface, but only versioned TASK03 metadata gets the new digest.
    if any(key in row for key in ('dataset_manifest_id','difficulty_rubric_version','reasoning_taxonomy_version','domain_mapping_version')):
        values['analysis_metadata_sha256']=fingerprint(values)
    return values


def equivalent_scientific_result(a,b):
    ignored=set(METADATA_FIELDS)|{'analysis_metadata_sha256'}
    return {k:v for k,v in a.items() if k not in ignored}=={k:v for k,v in b.items() if k not in ignored}


def refresh_metadata(cached,base):
    from Scripts.exploratory import SCIENTIFIC
    if (cached.get('experiment_mode',SCIENTIFIC)!=base.get('experiment_mode',SCIENTIFIC)
        or bool(cached.get('synthetic'))!=bool(base.get('synthetic'))
        or (cached.get('execution_mode')=='MOCK')!=(base.get('execution_mode')=='MOCK')):
        raise ContractError('cached results cannot cross experiment modes or mock/actual provenance')
    result={k:deepcopy(v) for k,v in cached.items() if k not in set(METADATA_FIELDS)|{'analysis_metadata_sha256'}}
    result.update({k:deepcopy(v) for k,v in base.items() if k in set(METADATA_FIELDS)|{'analysis_metadata_sha256'}})
    return result
