"""Independent cosine scoring; lazy model loading and explicit batch failures."""
import argparse
from pathlib import Path
import sys
import time
if __package__ in (None, ''):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
    __package__='Scripts'
from .common import (ROOT, ContractError, atomic_jsonl, check_output_policy, entrypoint,
                     existing_results, ledger_path, output_options, positive_int, result_contract, score, text, utc_now)
from .identity import base_result, similarity_identity
from .evaluation import evaluation_inputs
from .dataset.schema import equivalent_scientific_result, refresh_metadata
DEFAULT_EMBEDDING_MODEL='sentence-transformers/all-mpnet-base-v2'
DEFAULT_CASES=ROOT/'data/cases/reddit_cases_qa.jsonl'
DEFAULT_MODEL_OUTPUTS=ROOT/'data/results/model_outputs.jsonl'
DEFAULT_OUTPUT=ROOT/'data/results/similarity_scores.jsonl'


def choose_device(torch_module=None):
    from .embeddings import resolve_device
    return resolve_device(torch_module=torch_module)


def process_batch_baseline(batch,sentence_model,embedding_model_name=None):
    # Preserved TASK05 pairwise implementation for controlled TASK06 comparison.
    import torch
    from sentence_transformers import util
    if not batch:return []
    start=time.perf_counter()
    try:
        refs=sentence_model.encode([x['reference_answer'] for x in batch],convert_to_tensor=True,
                                   normalize_embeddings=True,show_progress_bar=False)
        candidates=sentence_model.encode([x['candidate_response'] for x in batch],convert_to_tensor=True,
                                         normalize_embeddings=True,show_progress_bar=False)
        embedding_ms=(time.perf_counter()-start)*1000
        matrix=util.cos_sim(refs,candidates)
        values=torch.diagonal(matrix).detach().cpu().tolist()
        if len(values)!=len(batch):raise ContractError('embedding batch size mismatch')
        for value in values:score(value,'cosine_similarity',-1,1)
        return [dict(cosine_similarity=value,embedding_latency_ms_approx=embedding_ms/len(batch),
                     latency_scope='amortized_batch_encoding_only',status='success',error=None) for value in values]
    except Exception as exc:
        # Batch-level failures are represented once for each affected pair.
        return [dict(cosine_similarity=None,status='failed',error_code=type(exc).__name__) for _ in batch]


def process_batch(batch,sentence_model,embedding_model_name=None,*,cache=None,config=None):
    from .execution_control import check
    check()
    from .embeddings import paired_cosine,validate_embeddings
    if not batch:return []
    start=time.perf_counter()
    try:
        texts=[[x['reference_answer'] for x in batch],[x['candidate_response'] for x in batch]]
        if cache is not None:
            if config is None:raise ContractError('embedding cache configuration required')
            refs,candidates=[cache.encode(sentence_model,values,config,batch_size=len(batch)) for values in texts]
        else:
            refs,candidates=[sentence_model.encode(values,convert_to_tensor=True,
                normalize_embeddings=True,show_progress_bar=False) for values in texts]
        embedding_ms=(time.perf_counter()-start)*1000
        validate_embeddings(refs,len(batch));validate_embeddings(candidates,len(batch))
        values=paired_cosine(refs,candidates).detach().cpu().tolist()
        for value in values:score(value,'cosine_similarity',-1,1)
        return [dict(cosine_similarity=value,embedding_latency_ms_approx=embedding_ms/len(batch),
            latency_scope='amortized_batch_encoding_only',status='success',error=None) for value in values]
    except Exception as exc:
        return [dict(cosine_similarity=None,status='failed',error_code=type(exc).__name__) for _ in batch]


def run(args,sentence_model=None):
    text(args.embedding_model,'embedding_model')
    if args.batch_size<=0:raise ContractError('invalid batch size')
    output=check_output_policy(args,[args.cases,args.model_outputs],incremental=True)
    pairs=evaluation_inputs(args,output)
    old,cache=([],{}) if args.overwrite else existing_results(output,'similarity')
    attempt_path=ledger_path(output,'attempts')
    attempts,pending_cache=([],{}) if args.overwrite else existing_results(attempt_path,'similarity')
    for key,row in pending_cache.items():
        if key in cache and not equivalent_scientific_result(cache[key],row):raise ContractError('conflicting embedding cache')
        cache[key]=row
    jobs=[];seen=set();recovered=[]
    for case,candidate in pairs:
        identity=similarity_identity(case,candidate,args.embedding_model,args.revision)
        base=dict(base_result(case,candidate),**identity,embedding_model=args.embedding_model,
                  embedding_revision=args.revision)
        fp=base['request_fingerprint']
        if fp in seen:continue
        seen.add(fp)
        if fp in cache:
            recovered.append(refresh_metadata(cache[fp],base));continue
        jobs.append((base,dict(reference_answer=text(case['reference_answer'],'reference_answer'),
                               candidate_response=text(candidate['model_response'],'model_response'))))
    if jobs and sentence_model is None:
        from .execution_control import check
        check()
        from sentence_transformers import SentenceTransformer
        from .embeddings import resolve_device
        sentence_model=SentenceTransformer(args.embedding_model,revision=args.revision,
            device=resolve_device(args.device),local_files_only=True)
    embedding_cache=embedding_config=None
    if jobs and getattr(args,'embedding_cache_entries',0):
        from .embeddings import EmbeddingCache,EmbeddingConfig
        embedding_cache=EmbeddingCache(max_entries=args.embedding_cache_entries)
        embedding_config=EmbeddingConfig(args.embedding_model,args.revision,
            max_seq_length=sentence_model.max_seq_length,device=str(sentence_model.device).split(':')[0])
    fresh=[];failures=0
    for start in range(0,len(jobs),args.batch_size):
        batch=jobs[start:start+args.batch_size]
        options={} if embedding_cache is None else dict(cache=embedding_cache,config=embedding_config)
        results=process_batch([x[1] for x in batch],sentence_model,args.embedding_model,**options)
        for (base,_),result in zip(batch,results):
            row=dict(base,**result,timestamp_utc=utc_now())
            result_contract(row,'similarity')
            failures+=row['status']=='failed'
            attempts.append(row);fresh.append(row)
        atomic_jsonl(attempt_path,attempts)
    if failures:raise ContractError('embedding batch failed; final output preserved; see attempts ledger')
    if not seen:raise ContractError('no similarity jobs')
    by_key={r['request_fingerprint']:r for r in old if r['status']=='success'}
    for row in recovered+fresh:by_key[row['request_fingerprint']]=row
    final=[r for r in old if r['status']=='failed']+list(by_key.values())
    atomic_jsonl(output,final)
    return final


def parse_args(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cases',type=Path,default=DEFAULT_CASES)
    p.add_argument('--model-outputs',type=Path,default=DEFAULT_MODEL_OUTPUTS)
    p.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    p.add_argument('--embedding-model',default=DEFAULT_EMBEDDING_MODEL)
    p.add_argument('--revision',default=None,help='Known immutable model revision; omitted is explicitly unknown.')
    p.add_argument('--batch-size',type=positive_int,default=32)
    p.add_argument('--device',choices=['auto','cpu','cuda','mps'],default='auto')
    p.add_argument('--embedding-cache-entries',type=positive_int,default=None,
                   help='Optional bounded FP32 reuse; requires immutable --revision.')
    output_options(p)
    return p.parse_args(argv)


def main():
    run(parse_args());print('Similarity stage completed with validated output.',flush=True)


if __name__=='__main__':sys.exit(entrypoint(main))
