"""Owner-approved embedding-only download; no dataset or LLM requests."""
import argparse,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
REVISION='e8c3b32edf5434bc2275fc9bab85f82640a19130'
FILES=['model.safetensors','modules.json','1_Pooling/config.json','config.json','sentence_bert_config.json',
       'config_sentence_transformers.json','tokenizer.json','tokenizer_config.json','special_tokens_map.json','vocab.txt','README.md']
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--allow-download',action='store_true');a=p.parse_args()
    if not a.allow_download:raise SystemExit('Owner approval and --allow-download required; not downloading.')
    os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
    from huggingface_hub import snapshot_download
    folder=snapshot_download('sentence-transformers/all-mpnet-base-v2',revision=REVISION,
        cache_dir=str(ROOT/'.cache/huggingface/hub'),allow_patterns=FILES,token=False,max_workers=2)
    print(json.dumps(dict(status='DOWNLOADED_OWNER_APPROVED',revision=REVISION,cache_snapshot=folder,files=FILES)))
