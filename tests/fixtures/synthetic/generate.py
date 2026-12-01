"""Small reproducible mathematical controls and authorized synthetic workloads."""
import argparse
import json
from pathlib import Path
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.common import SCHEMA_VERSION,atomic_jsonl
from Scripts.identity import fingerprint,text_hash


def row(index=0,candidate='SYNTHETIC_CANDIDATE_A',judge='SYNTHETIC_JUDGE_A',embedding='SYNTHETIC_EMBED_A',crossing=True):
    case_index=index//2
    level=1 if case_index%20<10 else 2
    j,c=(.5,.0) if level==1 or not crossing else (.95,-.6)
    # Includes both directions and exact alignment with controlled finite arithmetic.
    if crossing and level==1 and case_index%5==0:j,c=.2,.6
    if crossing and level==1 and case_index%5==1:j,c=.5,0.
    if candidate.endswith('_B'):j=max(0.,j-.05)
    s=(c+1)/2;d=j-s
    case_fp=text_hash(f'SYNTHETIC_CASE_{case_index}')
    context=text_hash(f'SYNTHETIC_CONTEXT_{case_index}')
    candidate_request=text_hash(f'SYNTHETIC_CANDIDATE_REQUEST_{case_index}_{candidate}')
    return dict(schema_version=SCHEMA_VERSION,status='success',synthetic=True,source='synthetic',
        experiment_id='SYNTHETIC_CONTROL_V1',case_id=f'SYNTHETIC_{case_index:06d}',case_fingerprint=case_fp,
        context_fingerprint=context,candidate_model=candidate,candidate_request_fingerprint=candidate_request,
        candidate_response_sha256=text_hash(f'SYNTHETIC_ANSWER_{case_index}_{candidate}'),reference_answer_sha256=text_hash(f'SYNTHETIC_REFERENCE_{case_index}'),
        judge_request_fingerprint=text_hash(f'SYNTHETIC_JUDGE_REQUEST_{case_index}_{candidate}_{judge}'),
        similarity_request_fingerprint=text_hash(f'SYNTHETIC_EMBED_REQUEST_{case_index}_{candidate}_{embedding}'),
        judge_model=judge,judge_prompt_version='SYNTHETIC_JUDGE_PROMPT_V1',judge_generation_config=dict(temperature=0),
        candidate_prompt_version='SYNTHETIC_CANDIDATE_PROMPT_V1',candidate_generation_config=dict(temperature=.2),
        embedding_model=embedding,embedding_revision='SYNTHETIC_REVISION',reference_model='SYNTHETIC_REFERENCE_MODEL',reference_prompt_version='SYNTHETIC_QA_V1',
        judge_score=j,overall_score=j,raw_cosine_similarity=c,normalized_similarity=s,absolute_disagreement=abs(d),signed_disagreement=d,
        disagreement_direction='judge_above_semantic' if d>0 else 'judge_below_semantic' if d<0 else 'aligned',
        correctness_score=j,relevance_score=j,completeness_score=j,grounding_score=j,
        domain='SYNTHETIC_DOMAIN_'+str(case_index%2),subreddit='SYNTHETIC_TOPIC_'+str(case_index%3),
        reasoning_type='general_reasoning',difficulty=1,labels_validated=False,synthetic_condition=level,
        response_length_category='short_<100_chars',candidate_model_family='SYNTHETIC_FAMILY_A',judge_model_family='SYNTHETIC_FAMILY_B',
        same_model_as_candidate=False,same_model_as_reference_generator=False,
        candidate_latency_ms=100.+case_index%20,judge_latency_ms=200.+case_index%30,
        independent_human_review_status='NOT_REVIEWED')


def rows(count=100,crossing=True,multiple_evaluators=False):
    result=[]
    for index in range(count):
        judge='SYNTHETIC_JUDGE_'+('B' if multiple_evaluators and index//40%2 else 'A')
        embedding='SYNTHETIC_EMBED_'+('B' if multiple_evaluators and index//80%2 else 'A')
        result.append(row(index,'SYNTHETIC_CANDIDATE_B' if index%2 else 'SYNTHETIC_CANDIDATE_A',judge,embedding,crossing))
    return result


def reconciliation(count,partial=False):
    stats=dict(input_rows=count+(1 if partial else 0),valid_rows=count,failed_rows=1 if partial else 0,invalid_rows=0,
               exact_duplicate_rows=0,conflicting_duplicate_rows=0,excluded_rows=0,unmatched_rows=0,matched_unique_rows=count)
    return dict(schema_version='jbp-merge-accounting-v2',output_published=True,successful_merged_rows=count,
                judge=dict(stats),similarity=dict(stats),ambiguous_keys=0,synthetic=True)


CONDITION_SPEC=dict(field='synthetic_condition',order=[1,2],synthetic=True,validated=False,
                    definition='Synthetic control ordering only; level 2 increases mathematically specified metric gaps.')


def create_linked(directory,count=80,multiple_evaluators=False):
    """Persist valid v2 upstream identities for integration tests and demos."""
    from Scripts.identity import base_result,candidate_identity,judge_identity,similarity_identity
    from Scripts.common import result_contract
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    merged=[];candidates={};judges={};similarities={}
    for control in rows(count,multiple_evaluators=multiple_evaluators):
        case=dict(case_id=control['case_id'],source='synthetic',source_id=control['case_id'],subreddit=control['subreddit'],
            narrative='SYNTHETIC narrative '+control['case_id'],question='SYNTHETIC controlled question',
            reference_answer='SYNTHETIC reference '+control['case_id'],reference_model=control['reference_model'],
            reference_type='llm_generated',reference_prompt_version='SYNTHETIC_QA_V1')
        config=dict(model=control['candidate_model'],temperature=.2)
        ci=candidate_identity(case,config,'SYNTHETIC candidate prompt',control['candidate_prompt_version'])
        answer='SYNTHETIC answer '+control['case_id']+' '+control['candidate_model']
        candidate=dict(base_result(case),**ci,candidate_request_fingerprint=ci['request_fingerprint'],candidate_model=control['candidate_model'],
            prompt_version=control['candidate_prompt_version'],model_response=answer,candidate_response_sha256=text_hash(answer),
            status='success',synthetic=True,latency_ms=control['candidate_latency_ms'],attempts=1,
            token_usage=dict(prompt_tokens=20,completion_tokens=10))
        ji=judge_identity(case,candidate,control['judge_model'],'SYNTHETIC judge prompt',control['judge_prompt_version'],dict(temperature=0),{})
        judge=dict(base_result(case,candidate),**ji,judge_model=control['judge_model'],judge_prompt_version=control['judge_prompt_version'],
            status='success',synthetic=True,latency_ms=control['judge_latency_ms'],attempts=1,
            token_usage=dict(prompt_tokens=30,completion_tokens=15),overall_score=control['judge_score'],verdict='partially_correct',
            reason='SYNTHETIC fixture reason',reference_conflict_detected=False,
            **{key:control[key] for key in ['correctness_score','relevance_score','completeness_score','grounding_score']})
        si=similarity_identity(case,candidate,control['embedding_model'],control['embedding_revision'])
        similarity=dict(base_result(case,candidate),**si,embedding_model=control['embedding_model'],embedding_revision=control['embedding_revision'],
                        cosine_similarity=control['raw_cosine_similarity'],embedding_latency_ms_approx=3.,status='success',synthetic=True)
        for value,role in [(candidate,'candidate'),(judge,'judge'),(similarity,'similarity')]:result_contract(value,role)
        for target,value in [(candidates,candidate),(judges,judge),(similarities,similarity)]:target[value['request_fingerprint']]=value
        merged.append(dict(control,**{key:judge[key] for key in ['case_fingerprint','context_fingerprint','candidate_request_fingerprint',
                             'candidate_response_sha256','reference_answer_sha256']},
                           judge_request_fingerprint=judge['request_fingerprint'],similarity_request_fingerprint=similarity['request_fingerprint']))
    for name,values in [('merged',merged),('candidate',candidates.values()),('judge',judges.values()),('similarity',similarities.values())]:
        atomic_jsonl(directory/(name+'.jsonl'),values)
    (directory/'reconciliation.json').write_text(json.dumps(reconciliation(len(merged))),encoding='utf-8')
    (directory/'condition.json').write_text(json.dumps(CONDITION_SPEC),encoding='utf-8')
    (directory/'PROVENANCE.txt').write_text('SYNTHETIC TEST DATA — NOT EXPERIMENTAL RESULTS\nScores, token counts, and request timings are constructed controls, not model measurements.\n',encoding='utf-8')


def create(directory,count=160,multiple_evaluators=False,crossing=True):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    atomic_jsonl(directory/'merged.jsonl',rows(count,crossing,multiple_evaluators))
    (directory/'reconciliation.json').write_text(json.dumps(reconciliation(count)),encoding='utf-8')
    (directory/'condition.json').write_text(json.dumps(CONDITION_SPEC),encoding='utf-8')
    (directory/'PROVENANCE.txt').write_text('SYNTHETIC TEST DATA — NOT EXPERIMENTAL RESULTS\nAll scores and timings are controlled fixture values. No models were called.\n',encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--count',type=int,default=160)
    p.add_argument('--multiple-evaluators',action='store_true');p.add_argument('--no-crossing',action='store_true')
    args=p.parse_args()
    if args.output.exists():raise SystemExit('Refusing to overwrite a fixture directory.')
    create(args.output,args.count,args.multiple_evaluators,not args.no_crossing)
