"""Only measured fields and explicitly scoped observed-job denominators."""
from collections import defaultdict
from datetime import datetime
import math
from .statistics import describe
from Scripts.common import ContractError, read_jsonl, result_contract
from Scripts.identity import fingerprint


def load_upstream(path,role):
    if path is None:
        return None
    rows,rejects=read_jsonl(path,lambda r:result_contract(r,role))
    if rejects:
        raise ContractError('invalid optional upstream artifact; original preserved')
    unique={};conflicts=set()
    for row in rows:
        key=(row['request_fingerprint'],row.get('timestamp_utc'),row['status'])
        if key in unique and unique[key]!=row:
            conflicts.add(key)
        unique[key]=row
    if conflicts:
        raise ContractError('conflicting optional upstream records')
    return list(unique.values())


def enrich_and_verify(rows,artifacts):
    indexes={}
    for role,observations in artifacts.items():
        if observations is None:
            continue
        index={}
        for row in observations:
            if row['status']!='success':
                continue
            fp=row['request_fingerprint']
            if fp in index and index[fp]!=row:
                raise ContractError('conflicting successful upstream request')
            index[fp]=row
        indexes[role]=index
    for row in rows:
        for role,index in indexes.items():
            field={'candidate':'candidate_request_fingerprint','judge':'judge_request_fingerprint','similarity':'similarity_request_fingerprint'}[role]
            original=index.get(row[field])
            if original is None:
                raise ContractError('merged identity has no matching supplied upstream result')
            from Scripts.exploratory import SCIENTIFIC
            if (original.get('experiment_mode',SCIENTIFIC)!=row.get('experiment_mode',SCIENTIFIC)
                or bool(original.get('synthetic'))!=bool(row.get('synthetic'))
                or (original.get('execution_mode')=='MOCK')!=(row.get('execution_mode')=='MOCK')):
                raise ContractError('merged/upstream experiment mode or mock/actual mismatch')
            keys=['case_id','case_fingerprint','context_fingerprint','candidate_model','candidate_response_sha256']
            if role!='candidate':keys+=['candidate_request_fingerprint','reference_answer_sha256']
            if any(original.get(key)!=row.get(key) for key in keys):
                raise ContractError('merged/upstream identity mismatch')
            payload=original['request_payload']
            if role=='judge':
                if original['overall_score']!=row['judge_score'] or original['judge_model']!=row['judge_model']:
                    raise ContractError('judge evidence mismatch')
                row['judge_prompt_sha256']=payload['prompt_sha256']
                row['judge_generation_config']=payload['generation_config']
            elif role=='similarity':
                if original['cosine_similarity']!=row['raw_cosine_similarity'] or original['embedding_model']!=row['embedding_model']:
                    raise ContractError('embedding evidence mismatch')
                row['embedding_configuration']={key:value for key,value in payload.items() if key not in
                    ('candidate_response_sha256','reference_answer_sha256','context_fingerprint','candidate_request_fingerprint')}
            else:
                row['candidate_generation_config']=payload['generation_config']
                row['candidate_prompt_sha256']=(payload.get('prompt_sha256')
                    if original.get('experiment_kind')=='controlled_answer_judging' else payload['prompt_sha256'])
                row['candidate_latency_ms']=original.get('latency_ms')
                length=len(original['model_response'])
                row['response_length_category']='short_<100_chars' if length<100 else 'medium_100_499_chars' if length<500 else 'long_500plus_chars'
        # Recompute configuration labels after binding to supplied request payloads.
        from .validation import configuration_ids
        row.update(configuration_ids(row))
    return dict(verified_upstream_roles=sorted(indexes),
                limitation='Configuration completeness limited to recorded merged fields for unsupplied roles; unknown model revisions remain unknown.')


def measured_numbers(observations,field):
    values=[];invalid=0
    for row in observations:
        value=row.get(field)
        if value is None:
            continue
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:
            invalid+=1
        else:values.append(value)
    return values,invalid


def summarize_operations(observations,role,pricing=None,window=None):
    if observations is None:
        return dict(status='UNAVAILABLE',reason='No upstream artifact supplied.',throughput=None,cost=None)
    jobs=defaultdict(list)
    for row in observations:jobs[row['request_fingerprint']].append(row)
    complete=sum(any(r['status']=='success' for r in group) for group in jobs.values())
    failed=len(jobs)-complete
    successful=[next(r for r in group if r['status']=='success') for group in jobs.values() if any(r['status']=='success' for r in group)]
    latency,invalid=measured_numbers(successful,'latency_ms')
    latency_stats=describe(latency)
    import numpy as np
    latency_stats['p99']=float(np.quantile(latency,.99)) if len(latency)>=100 else None
    latency_stats['p99_unavailable_reason']=None if len(latency)>=100 else 'at least 100 measured values required by reporting policy'
    retry_values,retry_invalid=measured_numbers(successful,'attempts')
    retries=[value for value in retry_values if type(value) is int and value>=1]
    retry_invalid+=len(retry_values)-len(retries)
    usage=[];costs=[];usage_invalid=0
    for row in successful:
        value=row.get('token_usage')
        if not isinstance(value,dict):continue
        p,c=value.get('prompt_tokens'),value.get('completion_tokens')
        if type(p) is not int or type(c) is not int or min(p,c)<0:
            usage_invalid+=1;continue
        usage.append((p,c))
        model_price=(pricing or {}).get('models',{}).get(row.get('candidate_model') if role=='candidate' else row.get('judge_model'))
        if model_price:
            if not pricing.get('source') or not pricing.get('currency'):
                raise ContractError('pricing requires documented source and currency')
            rates=[model_price.get('input_per_million'),model_price.get('output_per_million')]
            if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x<0 for x in rates):
                raise ContractError('invalid supplied pricing')
            costs.append((p*rates[0]+c*rates[1])/1e6)
    throughput=None
    if window:
        try:
            start=datetime.fromisoformat(window['start_utc']);end=datetime.fromisoformat(window['end_utc'])
            seconds=(end-start).total_seconds()
            if start.tzinfo is None or end.tzinfo is None or seconds<=0 or window.get('completed_unique_jobs')!=complete:
                raise ValueError
            throughput=dict(jobs_per_second=complete/seconds,wall_clock_seconds=seconds,
                            completed_unique_jobs=complete,source='explicit supplied execution window')
        except (ValueError,KeyError,TypeError):
            raise ContractError('invalid measured execution window') from None
    approx,approx_invalid=measured_numbers(successful,'embedding_latency_ms_approx')
    batch,batch_invalid=measured_numbers(successful,'embedding_batch_latency_ms')
    error_counts={code:sum(r.get('error_code')==code for r in observations if r['status']=='failed') for code in
                  sorted({r.get('error_code','UNKNOWN') for r in observations if r['status']=='failed'})}
    return dict(status='AVAILABLE',input_rows=len(observations),observed_unique_jobs=len(jobs),completed_unique_jobs=complete,
        terminal_failed_observed_jobs=failed,failed_attempt_rows=sum(r['status']=='failed' for r in observations),
        observed_terminal_failure_rate=failed/len(jobs) if jobs else None,
        denominator_scope='Observed supplied jobs only; no claim of full planned workload coverage.',
        latency_ms=latency_stats,invalid_latency_rows=invalid,latency_scope='successful recorded requests; includes retries/backoff where recorded',
        retry_observations=len(retries),retry_rate=sum(x>1 for x in retries)/len(retries) if retries else None,invalid_retry_rows=retry_invalid,
        token_usage=dict(n=len(usage),invalid_rows=usage_invalid,prompt_tokens_total=sum(x[0] for x in usage) if usage else None,
                         completion_tokens_total=sum(x[1] for x in usage) if usage else None,
                         average_total_tokens=sum(sum(x) for x in usage)/len(usage) if usage else None),
        amortized_embedding_ms=describe(approx),invalid_amortized_rows=approx_invalid,
        embedding_batch_ms=describe(batch),invalid_batch_rows=batch_invalid,
        embedding_timing_warning='Amortized encoding-only estimates are not exact request latencies; repeated batches are not summed.',
        explicit_error_types=error_counts,
        explicit_timeout_rows=sum(value for key,value in error_counts.items() if key in ('TimeoutError','APITimeoutError')) if any(key in error_counts for key in ('TimeoutError','APITimeoutError')) else (0 if not error_counts else None),
        explicit_rate_limit_rows=error_counts.get('RateLimitError',0 if not error_counts else None),
        error_classification_limitation='Generic wrapped request failures cannot be retrospectively classified as timeouts/rate limits.',
        throughput=throughput,
        throughput_unavailable_reason=None if throughput else 'No valid measured execution window supplied; latency sums are not throughput.',
        cost=dict(amount=sum(costs),n_priced_jobs=len(costs),currency=pricing['currency'],source=pricing['source']) if costs else None)
