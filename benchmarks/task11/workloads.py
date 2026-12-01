"""Deterministic, explicitly synthetic contracts and projection fixtures."""
import json,time
from pathlib import Path
from Scripts.common import ROOT,atomic_jsonl,serialized
from Scripts.identity import base_result,candidate_identity,judge_identity,similarity_identity,text_hash
from backend.sqlite_store import Store

STATE=ROOT/'.local-tmp/task11'
DOCS=ROOT/'docs/task11'

def stages(i):
    case=dict(case_id=f'SYNTHETIC_{i:06}',source='synthetic',source_id=f'TASK11_{i}',narrative=f'Synthetic narrator {i} chose the blue door.',question='Which door?',reference_answer='Blue.',domain='synthetic',subreddit='synthetic',reference_model='SYNTHETIC',reference_type='llm_generated',reference_prompt_version='synthetic-v1')
    ident=candidate_identity(case,dict(model='SIM_CANDIDATE'),'Synthetic benchmark only','synthetic-v1')
    candidate=dict(base_result(case),**ident,candidate_request_fingerprint=ident['request_fingerprint'],candidate_model='SIM_CANDIDATE',model_response='Blue.',candidate_response_sha256=text_hash('Blue.'),status='success',prompt_version='synthetic-v1',synthetic=True)
    judges=[]
    for j in range(2):
        score=((i+j)%11)/10
        judges.append(dict(base_result(case,candidate),**judge_identity(case,candidate,f'SIM_JUDGE_{j}','Synthetic benchmark only','synthetic-v1',{},{}),judge_model=f'SIM_JUDGE_{j}',judge_configuration=f'SIM_JUDGE_{j}',judge_prompt_version='synthetic-v1',status='success',correctness_score=score,relevance_score=score,completeness_score=score,grounding_score=score,overall_score=score,verdict='partially_correct',reason='Synthetic benchmark.',reference_conflict_detected=False,synthetic=True))
    sim=dict(base_result(case,candidate),**similarity_identity(case,candidate,'SYNTHETIC_ENCODER','synthetic-v1'),embedding_model='SYNTHETIC_ENCODER',embedding_revision='synthetic-v1',embedding_configuration_id='synthetic-v1',cosine_similarity=(i%21)/10-1,status='success',synthetic=True)
    return candidate,judges,sim

def evaluation(i):
    c=(i%201)/100-1;s=(c+1)/2;j=(i%101)/100;d=j-s
    return dict(case_id=f'SYNTHETIC_{i//2:06}',case_fingerprint=text_hash(f'case{i//2}'),candidate_model=f'SIM_CANDIDATE_{i%2}',judge_model=f'SIM_JUDGE_{i%2}',judge_configuration=f'synthetic-judge-{i%2}',embedding_configuration_id='synthetic',candidate_request_fingerprint=text_hash(f'candidate{i//2}'),judge_request_fingerprint=text_hash(f'judge{i}'),similarity_request_fingerprint=text_hash(f'sim{i//2}'),domain='synthetic',reasoning_type='synthetic',raw_cosine_similarity=c,normalized_similarity=s,judge_score=j,absolute_disagreement=abs(d),signed_disagreement=d,disagreement_direction='judge_above_semantic' if d>0 else 'judge_below_semantic' if d<0 else 'aligned',synthetic=True,execution_mode='MOCK',experiment_mode='EXPLORATORY_UNREVIEWED',reference_validation_status='SYNTHETIC_ONLY',labels_validated=False)

def create_fixture(path,count):
    """Uses real schema/insertion; no historical import. All rows explicitly MOCK."""
    store=Store(path);ident=f'api_synthetic_{count}'
    meta=dict(experiment_id=ident,status='COMPLETED',canonical=False,read_only=False,counts=dict(evaluation_records=count,cases=(count+1)//2,candidate_responses=(count+1)//2,semantic_comparisons=(count+1)//2),provenance=dict(execution_kind='MOCK',synthetic=True,experiment_mode='EXPLORATORY_UNREVIEWED',limitations=['TASK11 synthetic software fixture; no inference.']))
    rows=[evaluation(i) for i in range(count)]
    before=time.perf_counter()
    with store.transaction() as con:
        con.execute('INSERT INTO experiments VALUES(?,?,?,?,?,?,?,?,?,?)',(ident,None,'synthetic','MOCK','EXPLORATORY_UNREVIEWED',0,0,serialized(meta),'synthetic','synthetic'))
        store.insert_evaluations(con,ident,'MOCK',rows)
        con.execute('INSERT INTO metrics VALUES(?,?)',(ident,serialized(dict(experiment_id=ident,metrics=dict(summary=dict(n_evaluations=count,synthetic=True)),computed_on_request=False,provenance=meta['provenance']))))
    return store,ident,dict(seconds=time.perf_counter()-before,records=count,bytes=store.path.stat().st_size)
