export interface Page<T>{items:T[];total:number;offset:number;limit:number}
export interface Case{case_id:string;narrative:string;question:string;reference_answer:string;domain:string;reasoning_type:string;difficulty?:string;reference_validation_status?:string;review_status?:string;source_kind?:string;source_dataset?:string;source_revision?:string}
export interface Dataset{dataset_id:string;manifest_id:string;case_count:number;domain_coverage:Record<string,number>;reasoning_coverage:Record<string,number>;review_status:string;source_kind:string;source_revision:string}
export interface Evaluation{controlled_category?:string;case_id:string;candidate_model:string;judge_model:string;judge_score:number;raw_cosine_similarity:number;normalized_similarity:number;absolute_disagreement:number;signed_disagreement:number;candidate_request_fingerprint:string;judge_request_fingerprint:string;similarity_request_fingerprint:string;domain:string;reasoning_type:string;difficulty?:string;synthetic:boolean}
export interface Spec{dataset_id:string;case_ids:string[];candidate_aliases:string[];judge_profiles:string[];execution_kind:'MOCK';experiment_mode:'EXPLORATORY_UNREVIEWED'|'SCIENTIFIC_VALIDATION';max_attempts:number;attempt_budget?:number;mock_step_seconds:number}
export interface Experiment{experiment_kind?:string;provider?:string;experiment_id:string;status:string;config_fingerprint?:string;canonical:boolean;read_only:boolean;spec?:Spec;counts?:{cases:number;candidate_responses:number;semantic_comparisons:number;evaluation_records:number};provenance:{synthetic:boolean;execution_kind:string;experiment_mode:string}}
export interface Models{candidate_configurations:Record<string,{model:string}>;judge_profiles:Record<string,{model:string}>;embedding:{device:string;revision:string;precision:string};account_verified:boolean}
export interface CrossJudge{n_matched_responses:number;pearson:number|null;spearman:number|null;mean_absolute_score_difference:number;provisional_high_gap_binary_agreement:number}
export interface Metrics{metrics:{cross_judge?:CrossJudge|null;summary?:unknown;[key:string]:unknown};computed_on_request:boolean}
export interface Run{device:string;precision:string;method:string;batch_size:number;repetitions:number;median_wall_seconds:number;median_pairs_per_second:number;sampled_peak_rss_bytes:number;gpu_peak_allocated_bytes:number|null;gpu_peak_reserved_bytes:number|null;median_components:Record<string,number>;cache:{encoded_texts:number;requested_text_embeddings:number;avoided_encoding_operations:number};accuracy:{max_absolute_cosine_difference:number;fp32_absolute_tolerance:number}}
export interface Scaling{workload:string;device:string;precision:string;pairs:number;method?:string;median_seconds:number;additional_encoded_texts?:number}
export interface Benchmark{measurements:{configurations:Run[];best_measured_configurations:Run[];tensor_scaling:Scaling[];cache_scaling:Scaling[];hardware:unknown;measurement_notes:string[];finalization_limitations:string[]};scheduler_simulation?:{label:string;interpretation:string;results:Record<string,{simulated_completion_seconds:number;simulated_quota_wait_seconds:number;completed_jobs:number;provider_attempts:number}>}}
export interface Health{status:string;ready:boolean;live_execution_enabled:boolean;operator_configured:boolean;transformer_library_imported:boolean}
export interface JobStatus{experiment_id:string;lifecycle?:string;status?:string;foreground_active:boolean;attempts?:number;unknown_outcomes?:number;recovery_required?:boolean;jobs?:{planned:number;completed:number;pending:number;failed:number;blocked:number;unknown:number;quota_wait_seconds:number;states:Record<string,number>}}
export interface Plan{config_fingerprint:string;expected_completions:number;candidate_completions:number;judge_completions:number;semantic_comparisons:number;attempt_budget:number;execution_requirements:Record<string,unknown>;auto_execution:boolean;selected_cases:string[]}
export interface Artifact{artifact_id:string;filename:string;relative_name:string;bytes:number;url:string}
export interface Candidate{controlled_category?:string;response_source_kind?:string;request_fingerprint:string;candidate_model:string;model_response:string}
export interface Judge{request_fingerprint:string;candidate_request_fingerprint:string;judge_model:string;correctness_score:number;relevance_score:number;completeness_score:number;grounding_score:number;overall_score:number;reason:string;verdict:string}
export interface ResponseDetail{case_id:string;candidates:Candidate[];judges:Judge[];selected_candidate:string}
export class ApiError extends Error{status:number;constructor(status:number,message:string){super(message);this.status=status}}
const object=(v:unknown):v is Record<string,unknown>=>typeof v==='object'&&v!==null&&!Array.isArray(v);
export async function request<T>(path:string,signal?:AbortSignal,body?:unknown,token?:string):Promise<T>{
 const response=await fetch('/api/v1'+path,{signal,method:body===undefined?'GET':'POST',headers:{Accept:'application/json',...(body===undefined?{}:{'Content-Type':'application/json'}),...(token?{Authorization:'Bearer '+token}:{})},body:body===undefined?undefined:JSON.stringify(body),cache:'no-store'});
 let value:unknown;try{value=await response.json()}catch{throw new ApiError(response.status,'The API returned an invalid response.')}
 if(!response.ok){const err=object(value)&&object(value.error)?value.error:undefined;throw new ApiError(response.status,typeof err?.message==='string'?err.message:`Request failed (${response.status}).`)}
 if(!object(value))throw new ApiError(response.status,'The API response must be an object.');return value as T;
}
export async function getPage<T>(path:string,signal?:AbortSignal):Promise<Page<T>>{
 const page=await request<Page<T>>(path,signal);if(!Array.isArray(page.items)||!Number.isInteger(page.total)||page.total<0)throw new Error('Invalid collection returned by the API.');return page;
}
export async function boundedRows<T>(path:string,signal:AbortSignal,maximum=5000):Promise<T[]>{
 const rows:T[]=[];for(let offset=0;offset<maximum;offset+=100){const page=await getPage<T>(`${path}${path.includes('?')?'&':'?'}limit=100&offset=${offset}`,signal);if(page.total>maximum)throw new Error(`This view supports up to ${maximum} records. Use the paginated explorer for larger experiments.`);rows.push(...page.items);if(rows.length>=page.total)return rows;if(page.items.length===0)throw new Error('Incomplete API collection.');}throw new Error('Collection limit exceeded.');
}
export const query=(values:Record<string,string|number|undefined>)=>new URLSearchParams(Object.entries(values).filter(([,v])=>v!==undefined&&v!=='').map(([k,v])=>[k,String(v)])).toString();

export const snapshotLabel=(run:Experiment)=>`${run.experiment_id} · ${run.provider?run.provider+' · ':''}${run.provenance.synthetic?'MOCK':run.experiment_kind==='controlled_answer_judging'?'CONTROLLED ANSWERS':'LIVE'}`;
