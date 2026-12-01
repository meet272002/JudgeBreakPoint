"""Read bounded public metadata only. Never fetch dataset rows or authenticate."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
from urllib.request import Request,urlopen

HERE=Path(__file__).resolve().parent
URLS={
 'hub_metadata':'https://huggingface.co/api/datasets/sentence-transformers/reddit-title-body',
 'viewer_info':'https://datasets-server.huggingface.co/info?dataset=sentence-transformers%2Freddit-title-body',
 'viewer_splits':'https://datasets-server.huggingface.co/splits?dataset=sentence-transformers%2Freddit-title-body',
 'card':'https://huggingface.co/datasets/sentence-transformers/reddit-title-body/resolve/60f9fef73b56b73dfaefeab3729410f3cf9f846d/README.md'}


if __name__=='__main__':
    evidence=dict(retrieved_at_utc=datetime.now(timezone.utc).isoformat(),sources={},acquisition_status='BLOCKED',
        acquisition_blocker='No explicit dataset license or verified Reddit/Pushshift permission basis for the intended processing.')
    for name,url in URLS.items():
        try:
            with urlopen(Request(url,headers={'User-Agent':'JudgeBreakPoint-task03-metadata-verification'}),timeout=20) as response:
                data=response.read(2*1024*1024+1)
                if len(data)>2*1024*1024:raise ValueError('metadata size limit')
                item=dict(url=url,status=response.status,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
            if name=='hub_metadata':
                obj=json.loads(data)
                item['metadata']={key:obj.get(key) for key in ['id','author','sha','private','gated','disabled','cardData','tags','siblings','lastModified']}
            elif name.startswith('viewer_'):
                item['metadata']=json.loads(data)
            else:
                card=data.decode('utf-8')
                item['license_declared']=any(line.lower().startswith('license:') for line in card.splitlines())
                item['upstream_terms_notice_present']='respective license of Reddit and Pushshift' in card
                item['card_description_field_names']=['title','body','subreddit']
            evidence['sources'][name]=item
        except Exception as exc:
            evidence['sources'][name]=dict(url=url,status='FAILED',error_type=type(exc).__name__)
    (HERE/'source_verification.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    print(json.dumps(evidence,indent=2))
