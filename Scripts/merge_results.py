"""Strict evaluator-aware merge. Disagreement is not independently verified bias."""
import argparse
from pathlib import Path
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
    __package__='Scripts'
from .common import (ROOT,ContractError,atomic_jsonl,check_output_policy,entrypoint,output_options,
                     project_path,publish_ledger,read_jsonl,result_contract,serialized,utc_now)
DEFAULT_JUDGE_OUTPUTS=ROOT/'data/results/judge_outputs.jsonl'
DEFAULT_SIMILARITY_OUTPUTS=ROOT/'data/results/similarity_scores.jsonl'
DEFAULT_OUTPUT=ROOT/'data/results/merged_results.jsonl'


def build_key(row):
    return tuple(row[k] for k in ['case_id','case_fingerprint','context_fingerprint','candidate_model',
        'candidate_request_fingerprint','candidate_response_sha256','reference_answer_sha256'])


def normalize_cosine(value):return (value+1)/2


def classify(path,kind,model=None,evaluator=None):
    rows,parse_rejects=read_jsonl(path)
    stats=dict(input_rows=len(rows)+len(parse_rejects),valid_rows=0,failed_rows=0,
        invalid_rows=len(parse_rejects),exact_duplicate_rows=0,conflicting_duplicate_rows=0,
        excluded_rows=0,unmatched_rows=0,matched_unique_rows=0)
    rejects=list(parse_rejects);groups={}
    for number,row in enumerate(rows,1):
        try:
            result_contract(row,kind)
            if row['status']=='failed':
                stats['failed_rows']+=1;continue
            model_field='judge_model' if kind=='judge' else 'embedding_model'
            if (model is not None and row[model_field]!=model) or (evaluator is not None and row['request_fingerprint']!=evaluator):
                stats['excluded_rows']+=1;continue
        except (ValueError,TypeError,KeyError):
            stats['invalid_rows']+=1
            rejects.append(dict(line=number,code='invalid_'+kind,status='rejected'));continue
        key=(build_key(row),row['request_fingerprint'])
        groups.setdefault(key,[]).append(row)
    valid=[]
    for group in groups.values():
        distinct={serialized(row):row for row in group}
        stats['exact_duplicate_rows']+=len(group)-len(distinct)
        if len(distinct)>1:
            stats['conflicting_duplicate_rows']+=len(distinct)
            rejects.append(dict(code='conflicting_'+kind+'_duplicate',status='rejected',rows=len(distinct)))
        else:valid.append(next(iter(distinct.values())))
    stats['valid_rows']=len(valid)
    return valid,stats,rejects


def merge(judge_path,similarity_path,output,allow_partial=False,judge_model=None,embedding_model=None,
          judge_evaluator=None,similarity_evaluator=None,all_evaluators=False):
    judges,jstats,jrejects=classify(judge_path,'judge',judge_model,judge_evaluator)
    similarities,sstats,srejects=classify(similarity_path,'similarity',embedding_model,similarity_evaluator)
    report=dict(schema_version='jbp-merge-accounting-v2',judge=jstats,similarity=sstats,
                successful_merged_rows=0,ambiguous_keys=0,output_published=False,
                partial_policy='explicit' if allow_partial else 'strict',timestamp_utc=utc_now())
    publish_ledger(output,jrejects+srejects)
    jindex={};sindex={}
    for row in judges:jindex.setdefault(build_key(row),[]).append(row)
    for row in similarities:sindex.setdefault(build_key(row),[]).append(row)
    merged=[]
    for key in set(jindex)|set(sindex):
        jr=jindex.get(key,[]);sr=sindex.get(key,[])
        if not jr or not sr:
            jstats['unmatched_rows']+=len(jr);sstats['unmatched_rows']+=len(sr);continue
        if not all_evaluators and (len(jr)!=1 or len(sr)!=1):
            report['ambiguous_keys']+=1
            jstats['unmatched_rows']+=len(jr);sstats['unmatched_rows']+=len(sr)
            continue
        jstats['matched_unique_rows']+=len(jr);sstats['matched_unique_rows']+=len(sr)
        for judge in jr:
            for similarity in sr:
                from .dataset.schema import metadata_hash
                if metadata_hash(judge)!=metadata_hash(similarity):
                    publish_ledger(output,[dict(code='stale_analysis_metadata',status='rejected')])
                    raise ContractError('evaluator metadata disagree; refresh cached stages before merging')
                j=judge['overall_score'];c=similarity['cosine_similarity'];s=normalize_cosine(c);d=j-s
                row={k:v for k,v in judge.items() if k not in ['request_payload','request_fingerprint','request_payload_sha256','status','error']}
                row.update(judge_request_fingerprint=judge['request_fingerprint'],
                    judge_verdict=judge.get('verdict'),judge_reason=judge.get('reason'),
                    judge_latency_ms=judge.get('latency_ms'),
                    similarity_request_fingerprint=similarity['request_fingerprint'],
                    embedding_model=similarity['embedding_model'],embedding_revision=similarity.get('embedding_revision'),
                    judge_score=j,raw_cosine_similarity=c,normalized_similarity=s,
                    absolute_disagreement=abs(d),signed_disagreement=d,
                    disagreement_direction='judge_above_semantic' if d>0 else 'judge_below_semantic' if d<0 else 'aligned',
                    embedding_latency_ms_approx=similarity.get('embedding_latency_ms_approx'),
                    merged_at_utc=utc_now(),status='success')
                merged.append(row)
    report['successful_merged_rows']=len(merged)
    for stats in [jstats,sstats]:
        assert stats['input_rows']==sum(stats[k] for k in ['valid_rows','failed_rows','invalid_rows',
            'exact_duplicate_rows','conflicting_duplicate_rows','excluded_rows'])
        assert stats['valid_rows']==stats['matched_unique_rows']+stats['unmatched_rows']
    incomplete=any(stats[k] for stats in [jstats,sstats] for k in
                   ['invalid_rows','failed_rows','conflicting_duplicate_rows','unmatched_rows'])
    report_path=Path(str(output)+'.reconciliation.json')
    atomic_jsonl(report_path,[report])
    if not merged or report['ambiguous_keys'] or (incomplete and not allow_partial):
        raise ContractError('merge contract failed; output preserved; inspect reconciliation')
    # Deterministic ordering across hash randomization/processes.
    merged.sort(key=lambda r:(r['case_id'],r['candidate_model'],r['judge_request_fingerprint'],r['similarity_request_fingerprint']))
    atomic_jsonl(output,merged)
    report['output_published']=True
    atomic_jsonl(report_path,[report])
    return merged,report


def parse_args(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--judge-outputs',type=Path,default=DEFAULT_JUDGE_OUTPUTS)
    p.add_argument('--similarity-outputs',type=Path,default=DEFAULT_SIMILARITY_OUTPUTS)
    p.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    p.add_argument('--judge-model');p.add_argument('--embedding-model')
    p.add_argument('--judge-evaluator',help='Exact judge request fingerprint')
    p.add_argument('--similarity-evaluator',help='Exact similarity request fingerprint')
    p.add_argument('--all-evaluators',action='store_true',help='Explicit Cartesian pairing within each exact context/answer identity.')
    p.add_argument('--allow-partial',action='store_true',help='Publish nonempty valid matches with explicit coverage report.')
    output_options(p)
    return p.parse_args(argv)


def main():
    args=parse_args()
    if args.limit is not None:raise ContractError('merge does not support --limit; select evaluators explicitly')
    output=check_output_policy(args,[args.judge_outputs,args.similarity_outputs])
    merge(project_path(args.judge_outputs),project_path(args.similarity_outputs),output,args.allow_partial,
          args.judge_model,args.embedding_model,args.judge_evaluator,args.similarity_evaluator,args.all_evaluators)
    print('Merge completed with validated coverage report.',flush=True)


if __name__=='__main__':sys.exit(entrypoint(main))
