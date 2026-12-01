"""Bounded actual local repetitions; no hosted providers or network access."""
import argparse,copy,json,os,random,socket,sys,time,platform,subprocess
from pathlib import Path
from .common import ROOT,ContractError
from .benchmark_embeddings import MODEL,REVISION,ProfiledEncoder,measure,workload
from .embeddings import EmbeddingConfig

OUT=ROOT/'docs/task14d/raw_measurements'
def save(p,obj):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def deny(*a,**kw):raise RuntimeError('TASK14D local measurements forbid network')
def embedding():
    target=OUT/'embedding_repetitions.json'
    if target.exists():raise ContractError('Measured observations already exist; preserve them')
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_CACHE=str(ROOT/'.cache/huggingface/hub'),TOKENIZERS_PARALLELISM='false');socket.socket.connect=deny
    import torch
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.manual_seed(1435)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    pairs=workload();small=random.Random(1435).sample(pairs,20)
    start=time.perf_counter();model=SentenceTransformer(MODEL,revision=REVISION,device='cpu',local_files_only=True);model.eval();model.default_prompt_name=None
    init=time.perf_counter()-start
    weights={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
    result=dict(protocol='TASK14D-LOCAL-v1',seed=1435,model=MODEL,revision=REVISION,torch=torch.__version__,python=platform.python_version(),cpu_threads=4,interop_threads=1,TF32=False,tokenization='pinned tokenizer, padding longest, truncation max_seq_length384; tokenization and transfer included',timing='synchronized perf_counter; initialization, model precision conversion and warmup excluded from measured wall',model_constructor_seconds=init,CPU_GPU_paired_ids=[r['pair_id'] for r in small],GPU_primary_ids=[r['pair_id'] for r in pairs],samples=[],warmups=[],failures=[],hosted_calls=0,network='socket.connect blocked')
    def config(device,precision):return EmbeddingConfig(MODEL,REVISION,device=device,precision=precision,execution='eval/inference_mode; TF32 off; fixed4 CPUthreads')
    def run_config(device,precision,batch,data,tag,repetitions=5):
        if time.perf_counter()-start>900:raise ContractError('Bounded local benchmark time budget reached; partial observations retained')
        model.float();model.load_state_dict(weights);model.to(device)
        if precision=='fp16':model.half()
        encoder=ProfiledEncoder(model,device)
        try:
            warm=measure(encoder,data,config(device,precision),'paired',batch)
            result['warmups'].append(dict(tag=tag,device=device,precision=precision,batch=batch,seconds=warm['wall_seconds']))
            for rep in range(repetitions):
                row=measure(encoder,data,config(device,precision),'paired',batch);row.update(repetition=rep,experiment=tag,order=len(result['samples']));result['samples'].append(row);save(target,result)
                print(json.dumps(dict(experiment=tag,device=device,precision=precision,batch=batch,rep=rep,seconds=row['wall_seconds'])),flush=True)
        finally:encoder.close()
    run_config('cpu','fp32',16,small,'matched_CPU_GPU')
    if not torch.cuda.is_available():result['failures'].append(dict(configuration='GPU',reason='CUDA_UNAVAILABLE'));save(target,result);return
    result['gpu']=dict(name=torch.cuda.get_device_name(0),total_bytes=torch.cuda.get_device_properties(0).total_memory,free_bytes=torch.cuda.mem_get_info()[0])
    run_config('cuda','fp32',16,small,'matched_CPU_GPU')
    # Six feasible primary sizes, never deliberately provoke OOM. Batch128 is
    # omitted because the accepted input has only100 texts per encode call.
    batches=[1,4,8,16,32,64];random.Random(1435).shuffle(batches)
    for batch in batches:
        try:run_config('cuda','fp32',batch,pairs,'GPU_batch')
        except torch.cuda.OutOfMemoryError:
            result['failures'].append(dict(configuration='GPU_batch',batch=batch,reason='CUDA_OUT_OF_MEMORY'));torch.cuda.empty_cache();break
    failed_precision=set()
    for batch in [32,64]:
        for pair in range(5):
            order=['fp32','fp16'] if pair%2==0 else ['fp16','fp32']
            for precision in order:
                if (batch,precision) in failed_precision:continue
                try:run_config('cuda',precision,batch,pairs,f'precision_pair_{pair}',1)
                except torch.cuda.OutOfMemoryError:
                    result['failures'].append(dict(configuration='precision',batch=batch,precision=precision,reason='CUDA_OUT_OF_MEMORY'));failed_precision.add((batch,precision));torch.cuda.empty_cache();break
    model.to('cpu');del model,weights;torch.cuda.empty_cache();tensor=[]
    for device in ['cpu','cuda']:
        for n in [32,128,512,1024]:
            torch.manual_seed(1435);a=torch.nn.functional.normalize(torch.randn(n,768,device=device),dim=1);b=torch.nn.functional.normalize(torch.randn(n,768,device=device),dim=1)
            def sync():
                if device=='cuda':torch.cuda.synchronize()
            anchor=(a*b).sum(1)
            for method in ['paired','full_matrix']:
                samples=[]
                for rep in range(6):
                    if device=='cuda':torch.cuda.reset_peak_memory_stats()
                    sync();t=time.perf_counter();v=(a*b).sum(1) if method=='paired' else (a@b.T).diagonal();sync();seconds=time.perf_counter()-t
                    if rep:samples.append(dict(seconds=seconds,max_deviation=float((v-anchor).abs().max()),peak_allocated_bytes=torch.cuda.max_memory_allocated() if device=='cuda' else None))
                tensor.append(dict(device=device,n=n,dimension=768,method=method,measured_repetitions=5,warmup_repetitions=1,samples=samples,theoretical_output_bytes=4*(n if method=='paired' else n*n),workload='SYNTHETIC_NORMALIZED_TENSORS; no transformer encoding'))
            del a,b,anchor,v
    result['tensor_scaling']=tensor;save(target,result)

def checkpoints():
    target=OUT/'checkpoint_pairs.json'
    if target.exists():raise ContractError('Checkpoint repetitions already exist; preserve them')
    output=OUT/'checkpoint_runs';output.mkdir(parents=True,exist_ok=True);measurements=[]
    for pair in range(1,6):
        order=['original','optimized'] if pair%2 else ['optimized','original']
        for variant in order:
            code="from benchmarks.task11b import run as m; from Scripts.common import ROOT; m.DOCS=ROOT/'docs/task14d/raw_measurements/checkpoint_runs'; m.STATE=ROOT/'.local-tmp/task14d/checkpoint-runs'; m.run("+repr(variant)+",99,"+str(pair)+",90)"
            p=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,text=True,capture_output=True,timeout=120)
            if p.returncode:raise ContractError('Checkpoint measurement stopped; raw state retained')
            row=json.loads((output/f'{variant}_99_r{pair}.json').read_text());assert row['completed_completions']==99 and row['hosted_calls']==0 and row['duplicate_successes']==0
            measurements.append(row);save(target,dict(protocol='same99completion132job workload, alternating variant order, separate serial processes, existing original/optimized durability implementations; no concurrent benchmark/regression',pairs=pair,samples=measurements));print(variant,pair,row['scheduling_wall_seconds'],flush=True)

def database():
    import sqlite3,statistics
    target=OUT/'database_repetitions.json'
    if target.exists():raise ContractError('Database repetitions already exist; preserve them')
    records=[]
    for n in [200,5000,50000]:
        path=ROOT/'.local-tmp/task14d'/f'database_{n}.sqlite3';path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():raise ContractError('Database benchmark exists')
        con=sqlite3.connect(path);con.execute('CREATE TABLE rows(id INTEGER PRIMARY KEY,experiment TEXT,score REAL,payload TEXT)')
        con.executemany('INSERT INTO rows VALUES(?,?,?,?)',((i,'SYNTHETIC',i%101/100,json.dumps(dict(id=i,text='Synthetic DB payload '*20))) for i in range(n)));con.commit()
        for variant in ['unindexed','indexed']:
            if variant=='indexed':con.execute('CREATE INDEX idx_retrieval ON rows(experiment,score,id)');con.commit()
            for offset in sorted({0,n//2,max(0,n-50)}):
                sql='SELECT payload FROM rows WHERE experiment=? ORDER BY score,id LIMIT 50 OFFSET ?';params=('SYNTHETIC',offset);con.execute(sql,params).fetchall();samples=[]
                for repeat in range(15):
                    t=time.perf_counter();data=con.execute(sql,params).fetchall();samples.append((time.perf_counter()-t)*1000);assert len(data)==50
                records.append(dict(n=n,variant=variant,offset=offset,measured_repetitions=15,warmup=1,cache_state='warm connection/OS cache; no genuine cold-cache claim',samples_ms=samples,query_plan=con.execute('EXPLAIN QUERY PLAN '+sql,params).fetchall(),synthetic=True,hosted_calls=0))
        con.close()
    save(target,dict(protocol='fixed synthetic payload/query/50rowpage; no concurrent benchmark; SQLite local warm-cache timings; illustrative isolated retrieval, separate from historical application schema',samples=records))

def latency():
    """Targeted encode-call latency fills a boundary absent in TASK06 timings."""
    target=OUT/'gpu_encode_latency.json'
    if target.exists():raise ContractError('Latency observations already exist; preserve them')
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_CACHE=str(ROOT/'.cache/huggingface/hub'),TOKENIZERS_PARALLELISM='false');socket.socket.connect=deny
    import torch,psutil
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.manual_seed(1435);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    start=time.perf_counter();model=SentenceTransformer(MODEL,revision=REVISION,device='cuda',local_files_only=True);model.eval();model.default_prompt_name=None;pairs=workload();samples=[];warm=[];failures=[]
    for batch in [1,8,32,64]:
        for repeat in range(6):
            if time.perf_counter()-start>600:raise ContractError('Bounded latency probe stopped; samples retained')
            calls=[];torch.cuda.reset_peak_memory_stats();torch.cuda.synchronize();wall=time.perf_counter()
            try:
                for role in ['reference','candidate']:
                    texts=[p[role] for p in pairs]
                    for i in range(0,len(texts),batch):
                        chunk=texts[i:i+batch];torch.cuda.synchronize();t=time.perf_counter();v=model.encode(chunk,batch_size=batch,convert_to_tensor=True,normalize_embeddings=True,show_progress_bar=False);torch.cuda.synchronize();seconds=time.perf_counter()-t
                        calls.append(dict(inputs=len(chunk),seconds=seconds,role=role));del v
            except torch.cuda.OutOfMemoryError:
                failures.append(dict(batch=batch,repetition=repeat,reason='CUDA_OUT_OF_MEMORY'));torch.cuda.empty_cache();break
            torch.cuda.synchronize();seconds=time.perf_counter()-wall
            row=dict(batch=batch,repetition=repeat-1,wall_seconds=seconds,pairs_per_second=100/seconds,encoded_inputs=sum(c['inputs'] for c in calls),encode_calls=calls,allocated_peak_bytes=torch.cuda.max_memory_allocated(),reserved_peak_bytes=torch.cuda.max_memory_reserved(),cpu_RSS_bytes=psutil.Process().memory_info().rss)
            (samples if repeat else warm).append(row)
            save(target,dict(protocol='Separate latency probe: FP32 GPU encode only, same100 pairs, one full warmup then5 measured repeats per size; no cosine operation; per-call CUDA synchronization; model startup excluded',model=MODEL,revision=REVISION,cpu_threads=4,seed=1435,samples=samples,warmups=warm,failures=failures,hosted_calls=0))
            if repeat:print('latency',batch,repeat,seconds,flush=True)
        if failures:break

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('experiment',choices=['embedding','checkpoints','database','latency']);a=p.parse_args();OUT.mkdir(parents=True,exist_ok=True);{'embedding':embedding,'checkpoints':checkpoints,'database':database,'latency':latency}[a.experiment]()
if __name__=='__main__':main()
