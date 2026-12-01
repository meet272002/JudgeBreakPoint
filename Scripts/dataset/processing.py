"""Deterministic preprocessing with mutually exclusive exclusion accounting."""
from collections import Counter
from dataclasses import asdict,dataclass
import re
import time
import unicodedata
from Scripts.common import ContractError,text
from Scripts.identity import fingerprint
from .classification import domain,suitability
from .privacy import screen
from .schema import PREPROCESSING_VERSION,PRIVACY_VERSION


@dataclass(frozen=True)
class PreprocessingConfig:
    min_title: int=10
    min_body: int=50
    max_body: int | None=None
    language_policy: str='flag_non_latin'
    version: str=PREPROCESSING_VERSION

    def validate(self):
        if self.min_title<0 or self.min_body<0 or self.max_body is not None and self.max_body<self.min_body:
            raise ContractError('invalid length bounds')
        if self.language_policy not in ('flag_non_latin','disabled'):raise ContractError('invalid language policy')


def clean(value):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFC',value)).strip()


def raw_schema(row):
    if not isinstance(row,dict):raise ContractError('raw record must be an object')
    for key in ('title','body'):
        if not isinstance(row.get(key),str):raise ContractError('raw title/body must be strings')
    if 'subreddit' in row and (not isinstance(row['subreddit'],str) or row['subreddit'] and re.fullmatch(r'[A-Za-z0-9_.]{1,50}',row['subreddit']) is None):
        raise ContractError('invalid subreddit metadata')


def process_rows(rows,config=None,synthetic=False):
    config=config or PreprocessingConfig();config.validate()
    processed=[];ledger=[];reasons=Counter();before=Counter();after=Counter();privacy_flags=Counter()
    exact=set();normalized=set()
    times={key:0. for key in ('preprocessing','privacy_screening','duplicate_detection','classification')}
    for number,raw in enumerate(rows,1):
        try:
            raw_schema(raw)
            if raw.get('labels_validated') is True:raise ContractError('unverified raw validation claim')
            if synthetic and raw.get('synthetic') is not True:raise ContractError('synthetic provenance required')
            if not synthetic and raw.get('synthetic') is True:raise ContractError('synthetic input requires explicit synthetic mode')
        except (ValueError,TypeError):
            reasons['INVALID_SCHEMA']+=1;ledger.append(dict(line=number,reason='INVALID_SCHEMA'));continue
        t=time.perf_counter()
        title=clean(raw['title']);body=clean(raw['body'])
        times['preprocessing']+=time.perf_counter()-t
        t=time.perf_counter();mapped=domain(raw.get('subreddit',''));before[mapped['domain']]+=1
        times['classification']+=time.perf_counter()-t
        reason=None
        if not title or not body:reason='EMPTY_CONTENT'
        elif title.casefold() in ('[deleted]','[removed]','deleted','removed') or body.casefold() in ('[deleted]','[removed]','deleted','removed'):reason='REMOVED_CONTENT'
        if reason:
            reasons[reason]+=1;ledger.append(dict(line=number,reason=reason));continue
        t=time.perf_counter()
        exact_key=fingerprint(dict(title=raw['title'],body=raw['body']))
        normalized_key=fingerprint(dict(title=title.casefold(),body=body.casefold()))
        if exact_key in exact:reason='EXACT_DUPLICATE'
        elif normalized_key in normalized:reason='NORMALIZED_DUPLICATE'
        exact.add(exact_key);normalized.add(normalized_key)
        times['duplicate_detection']+=time.perf_counter()-t
        if reason:
            reasons[reason]+=1;ledger.append(dict(line=number,reason=reason));continue
        if len(title)<config.min_title or len(body)<config.min_body:reason='BELOW_MIN_LENGTH'
        elif config.max_body is not None and len(body)>config.max_body:reason='ABOVE_CONFIGURED_MAX_LENGTH'
        if reason:
            reasons[reason]+=1;ledger.append(dict(line=number,reason=reason));continue
        t=time.perf_counter();privacy=screen(title+'. '+body)
        privacy_flags.update(privacy['privacy_risk_flags'])
        times['privacy_screening']+=time.perf_counter()-t
        if privacy['exclusion_reasons']:
            reasons['PRIVACY_EXCLUSION']+=1;ledger.append(dict(line=number,reason='PRIVACY_EXCLUSION',flags=privacy['privacy_risk_flags']));continue
        t=time.perf_counter()
        title_screen=screen(title);body_screen=screen(body)
        times['privacy_screening']+=time.perf_counter()-t
        t=time.perf_counter()
        redacted=privacy.pop('redacted_text')
        source_id=raw.get('source_id',raw.get('id'))
        supplied_id=isinstance(source_id,str) and bool(source_id.strip())
        source_id=source_id if supplied_id else 'content:'+normalized_key
        letters=[c for c in redacted if c.isalpha()]
        latin_ratio=sum(c.isascii() for c in letters)/len(letters) if letters else 0
        language_status='UNKNOWN_REQUIRES_REVIEW' if config.language_policy!='disabled' and latin_ratio<.7 else 'NOT_INDEPENDENTLY_VALIDATED'
        surface=suitability(redacted,privacy)
        if language_status=='UNKNOWN_REQUIRES_REVIEW':
            surface.update(suitability_status='HUMAN_REVIEW_REQUIRED',suitability_reasons=surface['suitability_reasons']+['LANGUAGE_SCREEN'])
        row=dict(source='synthetic' if synthetic else raw.get('source','reddit'),source_id=source_id,
            source_id_type='provided_identifier' if supplied_id else 'normalized_content_hash_not_reddit_post_id',
            source_revision=raw.get('source_revision','UNKNOWN'),source_dataset=raw.get('source_dataset','UNKNOWN'),
            source_record_sha256=fingerprint({key:raw[key] for key in ('title','body','subreddit') if key in raw}),
            normalized_duplicate_group=normalized_key,source_group_id=source_id,
            subreddit=raw.get('subreddit',''),original_subreddit=raw.get('subreddit',''),
            title=title_screen['redacted_text'],body=body_screen['redacted_text'],text=redacted,
            title_length=len(title_screen['redacted_text']),body_length=len(body_screen['redacted_text']),
            **mapped,**privacy,**surface,preprocessing_version=config.version,language_status=language_status,synthetic=synthetic,
            labels_validated=False)
        processed.append(row);after[row['domain']]+=1
        times['classification']+=time.perf_counter()-t
    summary=dict(input_rows=len(rows),processed_rows=len(processed),invalid_rows=reasons['INVALID_SCHEMA'],
        exclusion_counts=dict(sorted(reasons.items())),excluded_rows=sum(reasons.values()),
        domain_before=dict(sorted(before.items())),domain_after=dict(sorted(after.items())),
        privacy_flag_counts=dict(sorted(privacy_flags.items())),configuration=asdict(config),
        privacy_policy_version=PRIVACY_VERSION,synthetic=synthetic,phase_seconds=times)
    assert summary['input_rows']==summary['processed_rows']+summary['excluded_rows']
    return processed,summary,ledger
