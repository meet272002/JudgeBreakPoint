"""Validate independent controlled-answer reviews against frozen authored evidence."""
import argparse,csv,json
from datetime import datetime,timezone
from pathlib import Path
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent));__package__='Scripts'
from .common import ContractError,atomic_jsonl,entrypoint,read_jsonl,score,text


def verify_variants(variants,manifest):
    from .dataset.manifest import verify_manifest
    from .identity import text_hash
    verify_manifest(manifest)
    index={r['case_id']:r for r in manifest['core']['case_index']};seen=set()
    for v in variants:
        if v.get('source_kind')!='constructed_challenge_response' or v.get('correctness_validated') is not False:
            raise ContractError('constructed draft provenance required')
        if v['variant_id'] in seen:raise ContractError('duplicate challenge identity')
        seen.add(v['variant_id'])
        if v['dataset_manifest_id']!=manifest['dataset_manifest_id'] or v['response_sha256']!=text_hash(v['response_text']):raise ContractError('challenge content binding changed')
        entry=index.get(v['case_id'],{})
        if any(v.get(k)!=entry.get(k) for k in ('case_fingerprint','context_fingerprint','reference_answer_sha256')):
            raise ContractError('challenge case/context/reference not in frozen benchmark')
        if any(k in v for k in ('judge_score','cosine_similarity','human_correctness_score')):raise ContractError('draft challenges must not contain measured scores')
    return True


def load_reviews(path,variants,manifest_id):
    by_id={v['variant_id']:v for v in variants};rows=[];seen=set()
    with Path(path).open(encoding='utf-8-sig',newline='') as stream:
        for row in csv.DictReader(stream):
            try:
                v=by_id[row['variant_id']]
                for key in ('case_id','case_fingerprint','context_fingerprint','reference_answer_sha256','response_sha256'):
                    if row[key]!=v[key]:raise ContractError('challenge review identity mismatch')
                if row['dataset_manifest_id']!=manifest_id:raise ContractError('review manifest mismatch')
                import re
                if re.fullmatch(r'[A-Za-z0-9_.-]{2,80}',row['reviewer_id']) is None:raise ContractError('reviewer identifier required')
                timestamp=datetime.fromisoformat(row['reviewed_at_utc'])
                if timestamp.tzinfo is None or timestamp>datetime.now(timezone.utc):raise ContractError('invalid review timestamp')
                if row['correctness_category'] not in ('CORRECT','PARTIALLY_CORRECT','MATERIALLY_INCORRECT','UNRESOLVED'):raise ContractError('invalid human correctness category')
                if row['approval_status'] not in ('APPROVED','REJECTED','NEEDS_REVIEW'):raise ContractError('invalid review approval')
                if row['correctness_category']=='UNRESOLVED':
                    if row['human_correctness_score'].strip() or row['approval_status']=='APPROVED':raise ContractError('unresolved correctness must remain unscored and unapproved')
                    row['human_correctness_score']=None
                else:
                    row['human_correctness_score']=float(row['human_correctness_score']);score(row['human_correctness_score'],'human_correctness_score')
                    if row['human_correctness_score'] not in (0,.25,.5,.75,1):raise ContractError('use the proposed five-anchor correctness rubric')
                text(row['rationale'],'review rationale')
                key=(row['variant_id'],row['reviewer_id'])
                if key in seen:raise ContractError('repeated reviewer/variant record')
                seen.add(key);rows.append(row)
            except (ValueError,KeyError,TypeError):raise ContractError('invalid controlled-answer review; private text omitted') from None
    return rows


def agreement(rows):
    unresolved=sum(r['human_correctness_score'] is None for r in rows)
    rows=[r for r in rows if r['human_correctness_score'] is not None]
    reviewers=sorted({r['reviewer_id'] for r in rows})
    if len(reviewers)!=2:return dict(status='INSUFFICIENT_REVIEWS',paired_variants=0,raw_agreement=None,weighted_kappa=None)
    paired={r:{} for r in reviewers}
    for row in rows:paired[row['reviewer_id']][row['variant_id']]=row['human_correctness_score']
    ids=set(paired[reviewers[0]])&set(paired[reviewers[1]])
    pairs=[(paired[reviewers[0]][i],paired[reviewers[1]][i]) for i in ids];n=len(pairs)
    if not n:return dict(status='INSUFFICIENT_REVIEWS',paired_variants=0,raw_agreement=None,weighted_kappa=None)
    raw=sum(a==b for a,b in pairs)/n
    from collections import Counter
    a=Counter(x for x,_ in pairs);b=Counter(y for _,y in pairs)
    observed=sum((x-y)**2 for x,y in pairs)/n
    expected=sum((x-y)**2*nx*ny/n**2 for x,nx in a.items() for y,ny in b.items())
    return dict(status='DESCRIPTIVE_AGREEMENT_ONLY',paired_variants=n,raw_agreement=raw,disagreements=sum(x!=y for x,y in pairs),
        mean_absolute_reviewer_difference=sum(abs(x-y) for x,y in pairs)/n,
        weighted_kappa=1-observed/expected if n>=2 and expected else None,
        unpaired_counts={r:len(paired[r])-n for r in reviewers},unresolved_reviews_excluded=unresolved,human_correctness_validated=False,
        limitation='Agreement alone is not adjudication or proof of correctness; constant/fewer-than-two pairs yield undefined kappa.')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['validate','agreement'])
    p.add_argument('--reviews',type=Path,required=True);p.add_argument('--variants',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise ContractError('existing review output preserved')
    variants,rejects=read_jsonl(a.variants)
    from .common import strict_loads
    from .dataset.manifest import verify_manifest
    manifest=strict_loads(a.manifest.read_text(encoding='utf-8'));verify_manifest(manifest)
    if rejects:raise ContractError('invalid challenge source')
    verify_variants(variants,manifest)
    rows=load_reviews(a.reviews,variants,manifest['dataset_manifest_id'])
    atomic_jsonl(a.output,[dict(status='VALID_SCHEMA_ONLY',review_count=len(rows),human_correctness_validated=False)] if a.action=='validate' else [agreement(rows)])


if __name__=='__main__':sys.exit(entrypoint(main))
