"""Bounded public metadata only: no auth, dataset rows, model weights or completions."""
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
from urllib.request import Request,urlopen
URLS={
 'drop':'https://huggingface.co/api/datasets/allenai/drop',
 'musique':'https://api.github.com/repos/StonyBrookNLP/musique/commits/main',
 'hotpot':'https://api.github.com/repos/hotpotqa/hotpot/commits/master',
 'narrativeqa':'https://api.github.com/repos/google-deepmind/narrativeqa/commits/master',
 'embedding':'https://huggingface.co/api/models/sentence-transformers/all-mpnet-base-v2?blobs=true'}
if __name__=='__main__':
    result=dict(retrieved_at_utc=datetime.now(timezone.utc).isoformat(),authenticated=False,sources={})
    for name,url in URLS.items():
        try:
            with urlopen(Request(url,headers={'User-Agent':'JudgeBreakPoint-TASK03B-public-metadata'}),timeout=20) as response:
                data=response.read(2*1024*1024+1)
                if len(data)>2*1024*1024:raise ValueError('metadata bound')
                obj=json.loads(data)
            selected={k:obj.get(k) for k in ('id','author','sha','cardData','siblings','private','gated')}
            if name in ('musique','hotpot','narrativeqa'):selected=dict(sha=obj.get('sha'),commit_date=obj.get('commit',{}).get('committer',{}).get('date'),html_url=obj.get('html_url'))
            result['sources'][name]=dict(url=url,status=200,response_bytes=len(data),response_sha256=hashlib.sha256(data).hexdigest(),metadata=selected)
        except Exception as exc:result['sources'][name]=dict(url=url,status='FAILED',error_code=type(exc).__name__)
    Path(__file__).with_name('public_metadata.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:dict(status=v['status'],sha=v.get('metadata',{}).get('sha')) for k,v in result['sources'].items()}))
