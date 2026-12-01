"""Narrow TASK04A owner instruction binding, separate from human annotation."""
from .common import ContractError

MODE='EXPLORATORY_UNREVIEWED'
SCIENTIFIC='SCIENTIFIC_VALIDATION'
INSTRUCTION_SHA256='f7f87868319f40349b97bd3b31df472a863f78ee0ed9903370cfef66323a1720'
CASE_IDS=['AUTHORED_V1_F03_A','AUTHORED_V1_F07_B','AUTHORED_V1_F05_B','AUTHORED_V1_F19_B','AUTHORED_V1_F18_B']


def authorized(record,config,manifest_id):
    """Recorded explicit owner instruction, not a fabricated signature/review."""
    from .identity import fingerprint
    if config.get('protocol')=='TASK04B_EXPANDED_V1':
        from .common import ROOT
        from .common import read_jsonl
        ids=[r['case_id'] for r in read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0]]
        return (isinstance(record,dict) and record.get('source_type')=='EXPLICIT_PROJECT_OWNER_INSTRUCTION'
            and record.get('instruction_sha256')=='21b43fe820acea7598e47b5b1b4a0c118ecf22790882652d2b5057d47c8a2712'
            and record.get('config_sha256')==fingerprint(config)
            and record.get('dataset_manifest_id')==manifest_id=='79e0bae798e0405c68b9eb0f72048e88efb117a91225ba7e037a836df74974ff'
            and record.get('experiment_mode')==MODE and record.get('allows_external_api') is True
            and record.get('free_only') is True and record.get('max_provider_attempts')==config.get('provider_attempt_budget')==600
            and set(record.get('case_ids',[]))==set(config.get('case_ids',[]))==set(ids) and len(config.get('case_ids',[]))==50)
    return (isinstance(record,dict) and record.get('source_type')=='EXPLICIT_PROJECT_OWNER_INSTRUCTION'
        and record.get('instruction_sha256')==INSTRUCTION_SHA256
        and record.get('config_sha256')==fingerprint(config)
        and record.get('dataset_manifest_id')==manifest_id=='6838bff43b08f85f3839f88ed3add7f3cadf4db9a55c849c785c509f888682dc'
        and record.get('experiment_mode')==MODE and record.get('allows_external_api') is True
        and record.get('free_only') is True and record.get('max_provider_attempts')==40
        and record.get('case_ids')==config.get('case_ids')==CASE_IDS)


def result_mode(rows):
    modes={r.get('experiment_mode',SCIENTIFIC) for r in rows if isinstance(r,dict)}
    if not modes<= {MODE,SCIENTIFIC} or len(modes)>1:
        raise ContractError('exploratory and scientific results must be analyzed separately')
    return next(iter(modes),SCIENTIFIC)
