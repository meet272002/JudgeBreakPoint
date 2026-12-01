"""Offline TASK06 MPNet benchmarks; never calls a completion provider.

Run once per device; output checkpoints permit resuming measured configurations.
Default: three repetitions, batches 1/8/16/32/64/128, bounded wall time per device.
"""
import argparse
import atexit
from collections import defaultdict
import csv
import ctypes
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import socket
import statistics
import subprocess
import sys
import time
from .common import ROOT, ContractError
from .embeddings import EmbeddingCache, EmbeddingConfig, paired_cosine, resolve_device

MODEL = 'sentence-transformers/all-mpnet-base-v2'
REVISION = 'e8c3b32edf5434bc2275fc9bab85f82640a19130'
SOURCE = ROOT / 'experiment_runs/task05_recovery_v1'


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    tmp.replace(path)


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def workload():
    cases = {r['case_id']: r for r in read_rows(SOURCE / 'selected_cases.jsonl')}
    candidates = read_rows(SOURCE / 'candidate.jsonl')
    if len(cases) != 50 or len(candidates) != 100:
        raise ContractError('accepted 50-case / 100-candidate workload required')
    result = [dict(pair_id=r['request_fingerprint'], reference=cases[r['case_id']]['reference_answer'],
                   candidate=r['model_response']) for r in candidates]
    if len({r['pair_id'] for r in result}) != 100:
        raise ContractError('duplicate benchmark pairs')
    return result


def memory():
    """Current RSS and process-lifetime working-set peak on Windows (not allocation)."""
    if os.name != 'nt':
        return {'rss_bytes': None, 'process_lifetime_peak_rss_bytes': None}
    class Counters(ctypes.Structure):
        _fields_ = [('cb', ctypes.c_ulong), ('faults', ctypes.c_ulong),
                    *[(name, ctypes.c_size_t) for name in ['peak', 'rss', 'qpeak', 'q', 'nppeak', 'np', 'page', 'pagepeak']]]
    value = Counters(); value.cb = ctypes.sizeof(value)
    ctypes.windll.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
    process = ctypes.windll.kernel32.GetCurrentProcess()
    if not ctypes.windll.psapi.GetProcessMemoryInfo(process, ctypes.byref(value), value.cb):
        return {'rss_bytes': None, 'process_lifetime_peak_rss_bytes': None}
    return {'rss_bytes': value.rss, 'process_lifetime_peak_rss_bytes': value.peak}


class ProfiledEncoder:
    """Instrument actual SentenceTransformer.encode, preserving its implementation.

    Component timing synchronizes CUDA; instrumentation overhead is included in
    every comparable configuration. CPU transfer component is explicitly zero.
    """
    def __init__(self, model, device):
        self.model, self.device, self.batch_size = model, device, 32
        self.max_seq_length = model.max_seq_length
        self.parts = defaultdict(float)
        self.encoded_texts = 0
        self.module = importlib.import_module(type(model).__module__)
        self.original_tokenize, self.original_forward = model.tokenize, model.forward
        self.original_transfer = self.module.batch_to_device
        model.tokenize = self.tokenize
        model.forward = self.forward
        self.module.batch_to_device = self.transfer

    def sync(self):
        if self.device == 'cuda':
            import torch
            torch.cuda.synchronize()

    def timed(self, name, fn, *args, **kwargs):
        self.sync(); start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            self.sync(); self.parts[name] += time.perf_counter() - start

    def tokenize(self, *args, **kwargs):
        return self.timed('tokenization_seconds', self.original_tokenize, *args, **kwargs)

    def forward(self, *args, **kwargs):
        return self.timed('embedding_compute_seconds', self.original_forward, *args, **kwargs)

    def transfer(self, *args, **kwargs):
        if self.device == 'cuda':
            return self.timed('host_to_device_seconds', self.original_transfer, *args, **kwargs)
        return self.original_transfer(*args, **kwargs)

    def encode(self, texts, **kwargs):
        kwargs['batch_size'] = self.batch_size
        self.encoded_texts += len(texts)
        return self.timed('encoding_total_seconds', self.model.encode, texts, **kwargs)

    def close(self):
        self.model.tokenize, self.model.forward = self.original_tokenize, self.original_forward
        self.module.batch_to_device = self.original_transfer


def measure(encoder, pairs, config, method, batch_size):
    import torch
    from sentence_transformers import util
    encoder.batch_size = batch_size
    encoder.parts.clear(); encoder.encoded_texts = 0
    cache = EmbeddingCache() if method == 'paired_cache' else None
    if config.device == 'cuda':
        torch.cuda.reset_peak_memory_stats()
    before = memory()['rss_bytes']; sampled_rss = before or 0
    encoder.sync(); start = time.perf_counter(); values = []
    for offset in range(0, len(pairs), batch_size):
        chunk = pairs[offset:offset + batch_size]
        texts = [[r['reference'] for r in chunk], [r['candidate'] for r in chunk]]
        if cache is None:
            refs, candidates = [encoder.encode(x, convert_to_tensor=True, normalize_embeddings=True,
                                               show_progress_bar=False) for x in texts]
        else:
            refs, candidates = [cache.encode(encoder, x, config, batch_size=batch_size) for x in texts]
        encoder.sync(); t = time.perf_counter()
        scores = torch.diagonal(util.cos_sim(refs, candidates)) if method == 'original' else paired_cosine(refs, candidates)
        encoder.sync(); encoder.parts['similarity_seconds'] += time.perf_counter() - t
        t = time.perf_counter(); scores = scores.detach().cpu(); encoder.sync()
        if config.device == 'cuda':
            encoder.parts['device_to_host_seconds'] += time.perf_counter() - t
        values.extend(scores.tolist())
        sampled_rss = max(sampled_rss, memory()['rss_bytes'] or 0)
    encoder.sync(); elapsed = time.perf_counter() - start
    if len(values) != len(pairs):
        raise ContractError('benchmark pair accounting mismatch')
    components = {k: encoder.parts[k] for k in ['tokenization_seconds', 'embedding_compute_seconds',
        'host_to_device_seconds', 'device_to_host_seconds', 'encoding_total_seconds', 'similarity_seconds']}
    disjoint = sum(components[k] for k in ['tokenization_seconds','embedding_compute_seconds',
        'host_to_device_seconds','device_to_host_seconds','similarity_seconds'])
    components['other_seconds'] = max(0., elapsed - disjoint)
    return dict(method=method, device=config.device, precision=config.precision, batch_size=batch_size,
        pairs=len(pairs), wall_seconds=elapsed, pairs_per_second=len(pairs)/elapsed,
        encoded_texts=encoder.encoded_texts, text_embeddings_per_second=encoder.encoded_texts/elapsed,
        amortized_latency_ms=1000*elapsed/len(pairs), components=components,
        memory=dict(rss_before_bytes=before, sampled_peak_rss_bytes=sampled_rss,
            **memory(), gpu_peak_allocated_bytes=torch.cuda.max_memory_allocated() if config.device=='cuda' else None,
            gpu_peak_reserved_bytes=torch.cuda.max_memory_reserved() if config.device=='cuda' else None),
        cache=cache.stats() if cache else dict(requested_text_embeddings=2*len(pairs),
            encoded_texts=encoder.encoded_texts, cache_hits=0, cache_misses=2*len(pairs),
            avoided_encoding_operations=0, cache_bytes=0, peak_cache_bytes=0),
        scores=[dict(pair_id=r['pair_id'], cosine=value) for r,value in zip(pairs,values)])


def tensor_scaling(device):
    """Precomputed repeated tensors only; never independent transformer encoding."""
    import torch
    from sentence_transformers import util
    torch.manual_seed(6)
    base = torch.nn.functional.normalize(torch.randn(100,768,device=device),dim=1)
    output=[]
    def sync():
        if device=='cuda':torch.cuda.synchronize()
    for n in [100,1000,5000,10000,50000]:
        a=base.repeat((n+99)//100,1)[:n];b=a.roll(1,0)
        for method in ['paired','chunked_pairwise']+(['full_pairwise'] if n<=1000 else []):
            timings=[]
            for rep in range(4):
                sync();start=time.perf_counter()
                if method=='paired':result=paired_cosine(a,b)
                elif method=='full_pairwise':result=torch.diagonal(util.cos_sim(a,b))
                else:result=torch.cat([torch.diagonal(util.cos_sim(a[i:i+128],b[i:i+128])).clone() for i in range(0,n,128)])
                sync();duration=time.perf_counter()-start
                if rep:timings.append(duration)
                assert len(result)==n
            output.append(dict(workload='PRECOMPUTED_REPEATED_TENSORS_NO_TRANSFORMER_ENCODING',
                device=device,precision='fp32',pairs=n,dimension=768,method=method,repetitions=3,
                median_seconds=statistics.median(timings),samples_seconds=timings,
                largest_similarity_matrix_bytes=(n*n if method=='full_pairwise' else min(128,n)**2 if method=='chunked_pairwise' else 0)*4,
                final_score_tensor_bytes=n*4))
        del a,b,result
    return output


def run(args):
    output_root=args.output_root.resolve()
    if not output_root.is_relative_to(ROOT/'docs'):
        raise ContractError('benchmark output must be a separate directory under docs')
    output=output_root/f'{args.device}_{args.precision}'
    receipt=output/'measurements.json'
    if receipt.exists():
        raise ContractError('completed device benchmark exists; use --output-root for an intentional rerun')
    # Block even accidental socket access. The pinned snapshot is already local.
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',
        HF_HUB_CACHE=str(ROOT/'.cache/huggingface/hub'))
    def blocked(*a,**kw):raise RuntimeError('TASK06 benchmark forbids network access')
    socket.socket.connect=blocked
    imports=time.perf_counter()
    import torch
    from sentence_transformers import SentenceTransformer
    import_seconds=time.perf_counter()-imports
    device=resolve_device(args.device)
    torch.set_num_threads(args.threads);torch.set_num_interop_threads(1)
    torch.manual_seed(6)
    if device=='cuda':
        torch.backends.cuda.matmul.allow_tf32=False
        torch.backends.cudnn.allow_tf32=False
    config=EmbeddingConfig(MODEL,REVISION,device=device,precision=args.precision,
        execution=f'eval; inference_mode; no autocast; torch {torch.__version__}; TF32 off')
    output.mkdir(parents=True,exist_ok=True)
    pairs=workload()
    source_hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (ROOT/'experiment_runs').rglob('*') if p.is_file()}
    write_json(output/'source_integrity_before.json',source_hashes)
    startup=time.perf_counter()
    model=SentenceTransformer(MODEL,revision=REVISION,device=device,local_files_only=True)
    if args.precision=='fp16':model.half()
    if args.precision=='bf16':model.bfloat16()
    model.eval()
    if device=='cuda':torch.cuda.synchronize()
    startup_seconds=time.perf_counter()-startup
    model.default_prompt_name=None
    encoder=ProfiledEncoder(model,device)
    warm=time.perf_counter()
    encoder.encode([pairs[0]['reference'],pairs[0]['candidate']],convert_to_tensor=True,
        normalize_embeddings=True,show_progress_bar=False)
    encoder.sync();warm_seconds=time.perf_counter()-warm
    hardware=dict(python=sys.executable,python_version=platform.python_version(),torch=torch.__version__,
        cuda_build=torch.version.cuda,cuda_available=torch.cuda.is_available(),device=device,precision=args.precision,
        cpu_logical_processors=os.cpu_count(),cpu_threads=torch.get_num_threads(),interop_threads=torch.get_num_interop_threads(),
        import_seconds=import_seconds,cold_model_constructor_seconds=startup_seconds,warmup_seconds=warm_seconds,
        gpu_name=torch.cuda.get_device_name() if device=='cuda' else None,
        gpu_total_bytes=torch.cuda.get_device_properties(0).total_memory if device=='cuda' else None,
        gpu_free_bytes=torch.cuda.mem_get_info()[0] if device=='cuda' else None,
        max_seq_length=model.max_seq_length,model=MODEL,revision=REVISION,comparison_anchor_batch=args.anchor_batch,
        tokenization='pinned tokenizer; truncation longest_first; padding longest; max_length 384',
        model_attention_implementation=getattr(model[0].auto_model.config,'_attn_implementation',None),
        timing='synchronized perf_counter wall clock; same component instrumentation in all configurations',
        memory_scope='RSS sampled at chunk boundaries; process peak is lifetime high-water, not independent per-configuration peak',
        network='socket connect blocked; local_files_only; no completion providers')
    write_json(output/'hardware.json',hardware)
    monitor=telemetry=None
    if device=='cuda':
        telemetry=(output/'gpu_telemetry.csv').open('w',encoding='utf-8')
        try:
            monitor=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,utilization.gpu,utilization.memory,memory.used,power.draw,temperature.gpu',
                '--format=csv,nounits','-lms','1000'],stdout=telemetry,stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            atexit.register(lambda: monitor.terminate() if monitor.poll() is None else None)
        except OSError:
            telemetry.close();telemetry=None
    results=[];failures=[];start=time.perf_counter()
    methods=['original','paired','paired_cache'] if device=='cpu' else ['paired','paired_cache']
    # Matched anchor first: all important A/B/C (or D) comparisons get three reps.
    plan=[(args.anchor_batch,m,r) for r in range(args.repetitions) for m in methods]
    plan += [(b,m,r) for b in args.batches if b!=args.anchor_batch for r in range(args.repetitions) for m in methods]
    for batch,method,rep in plan:
        if time.perf_counter()-start>args.max_seconds:
            failures.append(dict(status='TIME_BUDGET_STOP',limit_seconds=args.max_seconds,
                next_batch=batch,next_method=method,next_repetition=rep));break
        try:
            measured=measure(encoder,pairs,config,method,batch)
            measured.update(repetition=rep,cpu_threads=args.threads)
            results.append(measured)
            print(json.dumps({k:measured[k] for k in ['device','precision','method','batch_size','repetition','wall_seconds','pairs_per_second']}),flush=True)
        except torch.cuda.OutOfMemoryError:
            failures.append(dict(status='CUDA_OUT_OF_MEMORY',batch_size=batch,method=method,repetition=rep))
            torch.cuda.empty_cache()
        write_json(output/'progress.json',dict(results=results,failures=failures))
    scaling=tensor_scaling(device) if args.precision=='fp32' else []
    # Repeated exact text lookup with a warmed cache; explicitly no new encoding.
    cache=EmbeddingCache();encoder.batch_size=32
    for role in ['reference','candidate']:
        cache.encode(encoder,[r[role] for r in pairs],config,batch_size=32)
    cache_scaling=[]
    for n in ([100,1000,5000,10000,50000] if args.precision=='fp32' else [100]):
        before=cache.encoded;timings=[]
        for rep in range(3):
            t=time.perf_counter()
            # Bounded 128-row buffers, rather than retaining 100k vectors.
            for offset in range(0,n,128):
                chunk=[pairs[i%100] for i in range(offset,min(n,offset+128))]
                a,b=[cache.encode(encoder,[r[role] for r in chunk],config,batch_size=32) for role in ['reference','candidate']]
                paired_cosine(a,b)
            encoder.sync();timings.append(time.perf_counter()-t)
        cache_scaling.append(dict(workload='REPEATED_EXISTING_TEXT_WARM_CACHE_NO_TRANSFORMER_ENCODING',
            pairs=n,repetitions=3,median_seconds=statistics.median(timings),samples_seconds=timings,
            additional_encoded_texts=cache.encoded-before,cache_bytes=cache.bytes))
    encoder.close()
    if monitor is not None:
        monitor.terminate();monitor.wait(timeout=10);telemetry.close()
    after={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in source_hashes}
    if after!=source_hashes:raise ContractError('historical experiment snapshot changed')
    summary=dict(status='COMPLETED' if not failures else 'COMPLETED_WITH_BOUNDED_LIMITS',
        benchmark='TASK06; separate from accepted scientific experiment',hardware=hardware,
        warm_measurement_wall_seconds=time.perf_counter()-start,results=results,failures=failures,
        tensor_scaling=scaling,cache_scaling=cache_scaling,
        historical_files_unchanged=len(source_hashes),LLM_calls=0)
    write_json(receipt,summary)
    flat=[{k:r[k] for k in ['device','precision','method','batch_size','repetition','pairs','wall_seconds',
        'pairs_per_second','encoded_texts','text_embeddings_per_second','amortized_latency_ms','cpu_threads']} for r in results]
    with (output/'measurements.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(flat[0]));w.writeheader();w.writerows(flat)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--device',choices=['cpu','cuda'],required=True)
    p.add_argument('--precision',choices=['fp32','fp16','bf16'],default='fp32')
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--repetitions',type=int,default=3)
    p.add_argument('--max-seconds',type=float,default=900)
    p.add_argument('--batches',type=int,nargs='+',choices=[1,8,16,32,64,128],default=[1,8,16,32,64,128])
    p.add_argument('--anchor-batch',type=int,choices=[1,8,16,32,64,128],default=8)
    p.add_argument('--output-root',type=Path,default=ROOT/'docs/task06',help='Use a fresh docs subdirectory for an intentional rerun; existing completed results are protected.')
    args=p.parse_args()
    if args.threads<=0 or args.repetitions<3 or args.max_seconds<=0 or args.anchor_batch not in args.batches:p.error('positive threads/time, included anchor batch and at least three repetitions required')
    run(args)


if __name__=='__main__':main()
