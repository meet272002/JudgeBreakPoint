"""Offline readiness inspection. Never prints credentials or makes a provider request."""
from datetime import datetime,timezone
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import sys
import time
ROOT=Path(__file__).resolve().parents[2]


if __name__=='__main__':
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    project_cache=ROOT/'.cache/huggingface/hub'
    if project_cache.exists():os.environ['HF_HUB_CACHE']=str(project_cache)
    from dotenv import dotenv_values
    key_present=bool(os.environ.get('GROQ_API_KEY') or dotenv_values(ROOT/'.env').get('GROQ_API_KEY'))
    result=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),groq_credential_present=key_present,
        authenticated_model_list_requested=False,live_completion_calls=0,packages={},free_workspace_bytes=shutil.disk_usage(ROOT).free)
    for name in ('groq','torch','sentence-transformers','transformers','huggingface-hub'):
        try:result['packages'][name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:result['packages'][name]='NOT_INSTALLED'
    try:
        import torch
        from sentence_transformers import SentenceTransformer
        from huggingface_hub.constants import HF_HUB_CACHE
        result.update(sentence_transformers_import='PASS',torch_cuda_available=torch.cuda.is_available(),selected_device='cpu')
        cache=Path(HF_HUB_CACHE)/'models--sentence-transformers--all-mpnet-base-v2'
        snapshots=list((cache/'snapshots').iterdir()) if (cache/'snapshots').exists() else []
        result['cached_snapshots']=[dict(revision=p.name,files=[f.relative_to(p).as_posix() for f in p.rglob('*') if f.is_file()]) for p in snapshots]
        result['cache_root']=str(cache)
        start=time.perf_counter()
        # local_files_only prevents weight acquisition. No fallback vectors are used.
        model=SentenceTransformer('sentence-transformers/all-mpnet-base-v2',revision='e8c3b32edf5434bc2275fc9bab85f82640a19130',device='cpu',
            cache_folder=str(project_cache) if project_cache.exists() else None,local_files_only=True)
        result['model_loading_seconds']=time.perf_counter()-start
        start=time.perf_counter()
        vectors=model.encode(['A fictional blue cart arrives before noon.','Before noon, the blue cart arrives.'],convert_to_tensor=True,normalize_embeddings=True)
        result.update(status='READY_OFFLINE',encoding_seconds=time.perf_counter()-start,embedding_dimensions=int(vectors.shape[1]),
            cosine_similarity=float(torch.nn.functional.cosine_similarity(vectors[0:1],vectors[1:2]).item()))
    except Exception as exc:
        result.update(status='BLOCKED',error_code=type(exc).__name__,reason='Selected model cannot be loaded/executed offline; no download attempted.')
    try:
        import psutil
        result['peak_process_memory_bytes']=getattr(psutil.Process().memory_info(),'peak_wset',None)
    except Exception:result['peak_process_memory_bytes']=None
    (ROOT/'docs/task03b/environment_readiness.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
