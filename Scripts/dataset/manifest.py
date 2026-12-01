"""Frozen content identities and deterministic source-group partitions."""
from collections import Counter,defaultdict
from Scripts.common import ContractError,utc_now
from Scripts.identity import case_identity,context_identity,fingerprint,text_hash
from .schema import PREPROCESSING_VERSION,DOMAIN_VERSION,REASONING_VERSION,DIFFICULTY_VERSION,PRIVACY_VERSION

MANIFEST_VERSION='benchmark-manifest-v1'


def freeze(cases,source=None,sampling=None,preprocessing=None,code_version='UNKNOWN'):
    if not cases:raise ContractError('cannot freeze an empty benchmark')
    from .schema import provenance_kind
    provenance={provenance_kind(r) for r in cases}
    flags={r.get('synthetic',False) for r in cases}
    if any('synthetic' in r and not isinstance(r['synthetic'],bool) for r in cases) or len(flags)!=1 or len(provenance)!=1:
        raise ContractError('mixed source/provenance requires separate frozen collections')
    if len({(r.get('source_dataset','UNKNOWN'),r.get('source_revision','UNKNOWN')) for r in cases})!=1:
        raise ContractError('mixed source revisions require separate manifests')
    ordered=sorted(cases,key=lambda r:(case_identity(r),r['case_id']))
    excluded={'dataset_manifest_id','dataset_content_hash','analysis_metadata_sha256','label_evidence','annotation_provenance','dataset_partition'}
    content=[{k:v for k,v in row.items() if k not in excluded} for row in ordered]
    index=[]
    for row in ordered:
        context=context_identity(row) if row.get('question') else None
        index.append(dict(case_id=row['case_id'],case_fingerprint=case_identity(row),context_fingerprint=context,
            reference_answer_sha256=text_hash(row['reference_answer']) if row.get('reference_answer') else None,
            source_group_id=row.get('source_group_id',row.get('source_id',case_identity(row))),
            normalized_duplicate_group=row.get('normalized_duplicate_group',case_identity(row))))
    core=dict(manifest_version=MANIFEST_VERSION,dataset=(source or {}).get('dataset','UNKNOWN'),
        dataset_revision=(source or {}).get('revision','UNKNOWN'),sampling=sampling or {},preprocessing=preprocessing or {},
        preprocessing_version=PREPROCESSING_VERSION,domain_taxonomy_version=DOMAIN_VERSION,
        reasoning_taxonomy_version=REASONING_VERSION,difficulty_rubric_version=DIFFICULTY_VERSION,privacy_policy_version=PRIVACY_VERSION,
        dataset_content_hash=fingerprint(content),case_index=index,eligible_case_count=len(cases),
        annotation_status='PENDING',synthetic=all(row.get('synthetic') is True for row in cases) if cases else False)
    core['source_kind']=next(iter(provenance))
    identity=fingerprint(core)
    result=dict(core=core,dataset_manifest_id=identity,created_at_utc=utc_now(),code_version=code_version,
                deterministic_identity_excludes=['creation timestamp','code checkout descriptor'],
                review_status='NO_HUMAN_REVIEWS_IMPORTED')
    verify_manifest(result)
    return result


def verify_manifest(manifest):
    core=manifest.get('core')
    if not isinstance(core,dict) or core.get('manifest_version')!=MANIFEST_VERSION or fingerprint(core)!=manifest.get('dataset_manifest_id'):
        raise ContractError('invalid frozen dataset manifest identity')
    if len(core.get('case_index',[]))!=core.get('eligible_case_count'):
        raise ContractError('manifest count mismatch')
    if not core['case_index'] or not isinstance(core.get('synthetic'),bool):raise ContractError('empty or ambiguous manifest provenance')
    if core.get('source_kind') and core['source_kind']!='legacy_unspecified':
        from .schema import provenance_kind
        provenance_kind(dict(source_kind=core['source_kind'],synthetic=core['synthetic']))
    from Scripts.common import digest,text
    for entry in core['case_index']:
        text(entry.get('case_id'),'manifest case ID');digest(entry.get('case_fingerprint'),'manifest case fingerprint')
        for key in ('context_fingerprint','reference_answer_sha256'):
            if entry.get(key) is not None:digest(entry[key],key)
    keys=[r['case_fingerprint'] for r in core['case_index']]
    if len(keys)!=len(set(keys)):raise ContractError('duplicate manifest case identity')
    ids=[r['case_id'] for r in core['case_index']]
    if len(ids)!=len(set(ids)):raise ContractError('duplicate manifest case IDs')
    return True


def verify_membership(case,manifest):
    """Bind actual text when available, otherwise the evaluator's recorded hashes."""
    verify_manifest(manifest)
    fp=case_identity(case) if case.get('narrative') else case.get('case_fingerprint')
    context=context_identity(case) if case.get('narrative') and case.get('question') else case.get('context_fingerprint')
    reference=text_hash(case['reference_answer']) if case.get('reference_answer') else case.get('reference_answer_sha256')
    entries=[r for r in manifest['core']['case_index'] if r['case_id']==case.get('case_id') and r['case_fingerprint']==fp]
    if len(entries)!=1 or entries[0]['context_fingerprint']!=context or entries[0]['reference_answer_sha256']!=reference:
        raise ContractError('case/context/reference not a member of this frozen benchmark')
    core=manifest['core']
    for field,frozen_field in (('source_dataset','dataset'),('source_revision','dataset_revision')):
        if field in case and core.get(frozen_field) not in (None,'UNKNOWN') and case[field]!=core[frozen_field]:
            raise ContractError('case source/revision differs from frozen benchmark')
    for field in ('source_group_id','normalized_duplicate_group'):
        if field in case and case[field]!=entries[0][field]:raise ContractError('case grouping differs from frozen benchmark')
    if bool(case.get('synthetic',False))!=manifest['core']['synthetic']:raise ContractError('case/manifest provenance differs')
    if manifest['core'].get('source_kind'):
        from .schema import provenance_kind
        if provenance_kind(case)!=manifest['core']['source_kind']:raise ContractError('case source kind differs from frozen benchmark')
    return True


def partition(cases,seed=635,fractions=(.2,.2,.6),review_size=40):
    if len({r['case_id'] for r in cases})!=len(cases) or len({case_identity(r) for r in cases})!=len(cases):
        raise ContractError('partition requires unique case IDs and content identities')
    if len(fractions)!=3 or any(x<0 for x in fractions) or abs(sum(fractions)-1)>1e-9:
        raise ContractError('development/calibration/held-out fractions must sum to one')
    # Union source IDs and normalized duplicate groups, including transitive links.
    parent=list(range(len(cases)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(a,b):parent[find(a)]=find(b)
    seen={}
    for i,row in enumerate(cases):
        for role,key in [('source',row.get('source_group_id',row.get('source_id'))),('duplicate',row.get('normalized_duplicate_group'))]:
            if key:
                token=(role,key)
                if token in seen:union(i,seen[token])
                seen[token]=i
    clusters=defaultdict(list)
    for i,row in enumerate(cases):clusters[find(i)].append(row)
    result={name:[] for name in ('development','calibration','held_out','human_review')}
    for group in clusters.values():
        group_id=fingerprint(sorted(case_identity(r) for r in group))
        value=int(fingerprint(dict(seed=seed,group=group_id))[:16],16)/2**64
        name='development' if value<fractions[0] else 'calibration' if value<fractions[0]+fractions[1] else 'held_out'
        result[name].extend(r['case_id'] for r in group)
    # Human review is a declared overlay from development, never implicit calibration/test leakage.
    result['human_review']=sorted(result['development'],key=lambda cid:fingerprint(dict(seed=seed,case=cid)))[:review_size]
    membership={cid:name for name in ('development','calibration','held_out') for cid in result[name]}
    assert len(membership)==len(cases)
    summary=dict(seed=seed,method='SHA-256 source/normalized-duplicate union grouping; deterministic hash thresholds',
        counts={key:len(value) for key,value in result.items()},human_review_is_overlay=True,
        source_overlap_check='PASS',normalized_duplicate_overlap_check='PASS',difficulty_balance='NOT CLAIMED — labels unvalidated',
        domain_distributions={name:dict(Counter(r.get('domain','unknown') for r in cases if membership[r['case_id']]==name)) for name in ('development','calibration','held_out')})
    return result,summary
