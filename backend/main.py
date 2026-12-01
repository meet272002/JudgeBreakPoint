"""Versioned localhost REST API. Import/startup never loads a transformer."""
import secrets
import sys
import time
from threading import Event
from typing import Annotated
import anyio
from fastapi import Depends, FastAPI, Query, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from Scripts.common import ContractError, ROOT
from .config import Settings
from .schemas import CreateExperiment, ExecuteRequest, ExperimentSpec, Identifier, Digest, ErrorEnvelope
from .repository import ApiError, Repository
from .services import Catalog, Experiments, page, provenance
from .execution import Execution


def error(status,code,message):return JSONResponse(status_code=status,content=dict(error=dict(code=code,message=message)))


class BodyLimit:
    def __init__(self,app,maximum,origins=()):self.app,self.maximum,self.origins=app,maximum,origins

    async def __call__(self,scope,receive,send):
        if scope['type']!='http':return await self.app(scope,receive,send)
        headers=dict(scope.get('headers',[]))
        from urllib.parse import urlsplit
        try:host=urlsplit('//'+headers.get(b'host',b'').decode('ascii',errors='ignore')).hostname
        except ValueError:host=None
        if host not in {'127.0.0.1','localhost','testserver','::1'}:
            return await error(400,'INVALID_HOST','Local host header required')(scope,receive,send)
        if scope['method']=='OPTIONS' and b'origin' in headers:
            origin=headers[b'origin'].decode('ascii',errors='ignore')
            method=headers.get(b'access-control-request-method',b'').decode('ascii',errors='ignore')
            requested={h.strip().lower() for h in headers.get(b'access-control-request-headers',b'').decode('ascii',errors='ignore').split(',') if h.strip()}
            if origin not in self.origins or method not in {'GET','POST'} or not requested<={'authorization','content-type','accept','accept-language','content-language'}:
                return await error(403,'CORS_DENIED','Origin or preflight request is not allowed')(scope,receive,send)
        if scope['method'] in {'POST','PUT','PATCH'}:
            raw=headers.get(b'content-length')
            try:
                if raw is not None and int(raw)>self.maximum:
                    return await error(413,'BODY_TOO_LARGE','Request body exceeds limit')(scope,receive,send)
            except ValueError:return await error(400,'BAD_LENGTH','Invalid content length')(scope,receive,send)
            chunks=[];size=0
            while True:
                part=await receive()
                if part['type']=='http.disconnect':return
                size+=len(part.get('body',b''))
                if size>self.maximum:return await error(413,'BODY_TOO_LARGE','Request body exceeds limit')(scope,receive,send)
                chunks.append(part.get('body',b''))
                if not part.get('more_body'):break
            delivered=False
            original=receive
            async def buffered():
                nonlocal delivered
                if not delivered:
                    delivered=True;return dict(type='http.request',body=b''.join(chunks),more_body=False)
                return await original()
            receive=buffered
        started=False
        async def safe_send(message):
            nonlocal started
            if message['type']=='http.response.start':
                started=True
                message['headers']+= [(b'x-content-type-options',b'nosniff'),(b'cache-control',b'no-store')]
            await send(message)
        try:await self.app(scope,receive,safe_send)
        except Exception as exc:
            import logging
            logging.getLogger('backend').error('BACKEND_ERROR type=%s',type(exc).__name__)
            if not started:await error(500,'INTERNAL_ERROR','Internal server error')(scope,receive,safe_send)


def create_app(settings=None):
    settings=settings or Settings.from_env()
    repo=Repository(settings);catalog=Catalog(repo);experiments=Experiments(repo,catalog);execution=Execution(repo,experiments)
    app=FastAPI(title='JudgeBreakPoint local backend',version='1.0.0',
        description='Foreground local orchestration. Live disabled by default; semantic cosine is not measured correctness.',
        responses={code:{'model':ErrorEnvelope} for code in [400,401,403,404,409,413,422,500,503]})
    app.state.repo=repo;app.state.execution=execution;app.state.experiments=experiments
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','[::1]','testserver'])
    app.add_middleware(CORSMiddleware,allow_origins=list(settings.cors_origins),allow_credentials=False,
        allow_methods=['GET','POST'],allow_headers=['Authorization','Content-Type'])
    app.add_middleware(BodyLimit,maximum=settings.max_body_bytes,origins=settings.cors_origins)

    @app.exception_handler(ApiError)
    async def api_error(request,exc):return error(exc.status,exc.code,exc.message)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request,exc):return error(422,'VALIDATION_ERROR','Request validation failed')

    @app.exception_handler(HTTPException)
    async def http_error(request,exc):return error(exc.status_code,'HTTP_ERROR','Request could not be handled')

    @app.exception_handler(ContractError)
    async def contract_error(request,exc):return error(409,'CONTRACT_BLOCKED','Existing validation/preflight contract blocked this operation')

    bearer=HTTPBearer(auto_error=False)
    def operator(credentials: Annotated[HTTPAuthorizationCredentials|None,Depends(bearer)] = None):
        if len(settings.operator_token)<32:raise ApiError(503,'OPERATOR_NOT_CONFIGURED','A private local operator token is required')
        supplied=credentials.credentials if credentials and credentials.scheme.lower()=='bearer' else ''
        try:valid=secrets.compare_digest(supplied,settings.operator_token)
        except TypeError:valid=False
        if not valid:raise ApiError(401,'UNAUTHORIZED','Valid local operator authentication required')

    prefix='/api/v1'
    Limit=Annotated[int,Query(ge=1,le=100)]
    Offset=Annotated[int,Query(ge=0,le=100000)]
    Filter=Annotated[str|None,Query(max_length=128)]

    @app.get(prefix+'/health',tags=['system'])
    def health():
        return dict(status='ok',ready=True,live_execution_enabled=settings.live_enabled,
            operator_configured=len(settings.operator_token)>=32,transformer_library_imported='sentence_transformers' in sys.modules,
            automatic_model_initialization=False,live_readiness='NOT_CHECKED_REQUIRES_PREFLIGHT')

    @app.get(prefix+'/system',tags=['system'])
    def system():
        import os,platform,torch
        cpu=platform.processor()
        if os.name=='nt':
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
                cpu=winreg.QueryValueEx(key,'ProcessorNameString')[0]
        from Scripts.benchmark_embeddings import memory
        return dict(python_version=platform.python_version(),torch_version=torch.__version__,cpu=cpu,
            logical_processors=os.cpu_count(),torch_threads=torch.get_num_threads(),cuda_build=torch.version.cuda,
            cuda_available=torch.cuda.is_available(),gpu_name=torch.cuda.get_device_name() if torch.cuda.is_available() else None,
            configured_embedding_device=settings.embedding_device,transformer_library_imported='sentence_transformers' in sys.modules,
            model_initialization='lazy inside explicit authorized execution only',
            supported_execution_modes=['EXPLORATORY_UNREVIEWED','SCIENTIFIC_VALIDATION'],execution_kinds=['MOCK','LIVE'],
            live_execution_enabled=settings.live_enabled,memory=memory())

    @app.get(prefix+'/models',tags=['system'])
    def models():return catalog.models()

    @app.get(prefix+'/providers/sheshnag',tags=['system'])
    def sheshnag_provider():
        # Local configuration/registration only. No campus network request.
        identifiers=repo.sheshnag_ids()
        actual=[identifier for identifier in identifiers if (repo.files.read(repo.sheshnag_run(identifier)/'registration.json') or {}).get('metadata',{}).get('provenance',{}).get('synthetic') is False]
        return dict(provider='SHESHNAG',endpoint='https://sheshnag-api.dau.ac.in/v1',integration='BATCH_IMPLEMENTED',remote_verification='ACTUAL_COMPLETED_REGISTRATIONS_PRESENT' if actual else 'NO_ACTUAL_RUN_REGISTRATION',network_called=False,
            registered_experiments=identifiers,registered_actual_experiments=actual,current_remote_capacity='NOT_CHECKED_BY_DASHBOARD',foreground_command='Start-Sheshnag-Experiment.cmd',live_submission='Exact stage authorization and current institutional resource/cost checks required; registrations do not authorize further inference')

    @app.get(prefix+'/database',tags=['system'])
    def database():
        return dict(repo.db.integrity(),authority='Files, ledgers and checkpoints; SQLite is a rebuildable projection')

    @app.get(prefix+'/experiments/{experiment_id}/responses/{candidate_request_fingerprint}',tags=['results'])
    def response_detail(experiment_id:Identifier,candidate_request_fingerprint:Digest):
        meta=catalog.experiment(experiment_id)
        import json
        with repo.db.connection() as con:
            selected=con.execute('SELECT case_id FROM candidate_outputs WHERE experiment_id=? AND request_fingerprint=?',(experiment_id,candidate_request_fingerprint)).fetchone()
            if selected is None:raise ApiError(404,'NO_RESPONSE','Candidate text is unavailable for this snapshot')
            candidates=[json.loads(r[0]) for r in con.execute('SELECT payload FROM candidate_outputs WHERE experiment_id=? AND case_id=? ORDER BY candidate_model,request_fingerprint',(experiment_id,selected[0]))]
            judges=[json.loads(r[0]) for r in con.execute('SELECT j.payload FROM judge_evaluations j JOIN candidate_outputs c ON c.experiment_id=j.experiment_id AND c.request_fingerprint=j.candidate_fingerprint WHERE j.experiment_id=? AND c.case_id=? ORDER BY c.candidate_model,j.request_fingerprint',(experiment_id,selected[0]))]
        cf={'request_fingerprint','candidate_model','model_response','candidate_response_sha256','status','latency_ms','token_usage',
            'experiment_kind','response_source_kind','controlled_variant_id','controlled_category','controlled_review_status','hosted_candidate_completion_generated'}
        jf={'request_fingerprint','candidate_request_fingerprint','judge_model','correctness_score','relevance_score','completeness_score','grounding_score','overall_score','reason','verdict','reference_conflict_detected'}
        return dict(experiment_id=experiment_id,case_id=selected[0],selected_candidate=candidate_request_fingerprint,
            candidates=[{k:v for k,v in r.items() if k in cf} for r in candidates],judges=[{k:v for k,v in r.items() if k in jf} for r in judges],provenance=meta['provenance'])

    @app.get(prefix+'/datasets',tags=['datasets'])
    def datasets(limit:Limit=50,offset:Offset=0):return page([catalog.dataset('authored_v1')],offset,limit)

    @app.get(prefix+'/datasets/{dataset_id}',tags=['datasets'])
    def dataset(dataset_id:Identifier):return catalog.dataset(dataset_id)

    @app.get(prefix+'/datasets/{dataset_id}/cases',tags=['datasets'])
    def cases(dataset_id:Identifier,limit:Limit=50,offset:Offset=0,domain:Filter=None,reasoning:Filter=None):
        catalog.dataset(dataset_id)
        fields={'case_id','narrative','question','reference_answer','domain','reasoning_type','difficulty','dataset_partition',
            'source_kind','source_dataset','source_revision','reference_validation_status','reference_type','labels_validated','review_status'}
        data=repo.db.cases(dataset_id,offset,limit,domain,reasoning)
        data['items']=[{k:v for k,v in r.items() if k in fields} for r in data['items']]
        return dict(data,provenance=provenance())

    @app.get(prefix+'/experiments',tags=['experiments'])
    def experiment_list(limit:Limit=50,offset:Offset=0):
        repo.projection.ensure_all()
        return dict(repo.db.experiments(offset,limit),overlapping_snapshots=True,canonical_experiment='task05')

    @app.post(prefix+'/experiments/plan',tags=['experiments'])
    def plan(spec:ExperimentSpec):return experiments.plan(spec)

    @app.post(prefix+'/experiments',tags=['experiments'],dependencies=[Depends(operator)])
    def create(payload:CreateExperiment):
        value,created=experiments.create(payload)
        return JSONResponse(status_code=201 if created else 200,content=value)

    @app.get(prefix+'/experiments/{experiment_id}',tags=['experiments'])
    def experiment(experiment_id:Identifier):return catalog.experiment(experiment_id)

    async def foreground(identifier,payload,request,resume):
        # Keep the ASGI request and writer lock alive until the tracked worker exits.
        # Cancellation does not abandon a running provider request or inference thread.
        with execution.writer.acquire():
            definition,completed=execution.authorize(identifier,payload,resume)
            if completed:return dict(already_completed=True,**execution.status(identifier))
            stop=Event();stop.reason=None;done=Event();result={};deadline=time.monotonic()+payload.max_runtime_seconds
            async def worker():
                try:result.update(await anyio.to_thread.run_sync(execution.run,identifier,definition,stop,resume,abandon_on_cancel=False))
                finally:done.set()
            with anyio.CancelScope(shield=True):
                async with anyio.create_task_group() as group:
                    group.start_soon(worker)
                    while not done.is_set():
                        if not stop.is_set() and await request.is_disconnected():
                            stop.reason='CLIENT_DISCONNECTED';stop.set();execution.log(identifier,'STOP_REQUESTED',reason=stop.reason)
                        if not stop.is_set() and time.monotonic()>=deadline:
                            stop.reason='REQUEST_TIMEOUT';stop.set();execution.log(identifier,'STOP_REQUESTED',reason=stop.reason)
                        await anyio.sleep(.02)
            if stop.reason=='REQUEST_TIMEOUT':return error(408,'EXECUTION_TIMEOUT','Foreground deadline reached; inspect durable status before resuming')
            return result

    @app.post(prefix+'/experiments/{experiment_id}/run',tags=['experiments'],dependencies=[Depends(operator)])
    async def run(experiment_id:Identifier,payload:ExecuteRequest,request:Request):return await foreground(experiment_id,payload,request,False)

    @app.post(prefix+'/experiments/{experiment_id}/resume',tags=['experiments'],dependencies=[Depends(operator)])
    async def resume(experiment_id:Identifier,payload:ExecuteRequest,request:Request):return await foreground(experiment_id,payload,request,True)

    @app.get(prefix+'/experiments/{experiment_id}/status',tags=['experiments'])
    def status(experiment_id:Identifier):return execution.status(experiment_id)

    @app.get(prefix+'/experiments/{experiment_id}/logs',tags=['experiments'])
    def logs(experiment_id:Identifier,limit:Limit=50,offset:Offset=0):
        if repo.historical(experiment_id):
            return page([],offset,limit,read_only=True,message='Historical raw provider/account logs are not exposed')
        repo.definition(experiment_id)
        return page(repo.files.read(repo.directory(experiment_id)/'events.jsonl',True),offset,limit)

    @app.get(prefix+'/experiments/{experiment_id}/results',tags=['results'])
    def results(experiment_id:Identifier,limit:Limit=50,offset:Offset=0,candidate:Filter=None,judge:Filter=None,
                domain:Filter=None,reasoning:Filter=None,
                disagreement_min:Annotated[float,Query(ge=0,le=1,allow_inf_nan=False)]=0,
                disagreement_max:Annotated[float,Query(ge=0,le=1,allow_inf_nan=False)]=1):
        if disagreement_min>disagreement_max:raise ApiError(422,'INVALID_RANGE','Minimum disagreement exceeds maximum')
        meta=catalog.experiment(experiment_id)
        from Scripts.run_models import CANDIDATE_MODELS
        from Scripts.provider_capabilities import capabilities
        cm=CANDIDATE_MODELS.get(candidate,{}).get('model',candidate)
        jm=capabilities()['judge_profiles'].get(judge,{}).get('model',judge)
        fields={'case_id','candidate_model','judge_model','judge_score','raw_cosine_similarity','normalized_similarity',
            'absolute_disagreement','signed_disagreement','disagreement_direction','domain','reasoning_type','difficulty',
            'candidate_request_fingerprint','judge_request_fingerprint','similarity_request_fingerprint','embedding_model','embedding_revision',
            'experiment_mode','execution_mode','synthetic','labels_validated','reference_validation_status','latency_ms','judge_latency_ms','embedding_latency_ms_approx',
            'experiment_kind','response_source_kind','controlled_variant_id','controlled_category','controlled_review_status'}
        data=repo.db.evaluations(experiment_id,offset,limit,cm,jm,domain,reasoning,disagreement_min,disagreement_max)
        data['items']=[{k:v for k,v in r.items() if k in fields} for r in data['items']]
        return dict(data,provenance=meta['provenance'],canonical=meta['canonical'])

    @app.get(prefix+'/experiments/{experiment_id}/metrics',tags=['results'])
    def metrics(experiment_id:Identifier):return catalog.metrics(experiment_id)

    @app.get(prefix+'/experiments/{experiment_id}/artifacts',tags=['results'])
    def artifacts(experiment_id:Identifier,limit:Limit=50,offset:Offset=0):
        group='benchmarks' if experiment_id=='task06' else 'experiments'
        items=[dict(artifact_id=k,filename=v['name'],relative_name=v['relative_name'],bytes=v['bytes'],
            url=f'{prefix}/{group}/{experiment_id}/artifacts/{k}') for k,v in sorted(repo.artifact_catalog(experiment_id).items())]
        kind='ACTUAL_HARDWARE_BENCHMARK' if experiment_id=='task06' else 'ACTUAL' if repo.historical(experiment_id) else repo.definition(experiment_id)['configuration']['spec']['execution_kind']
        return page(items,offset,limit,provenance=provenance(kind))

    @app.get(prefix+'/experiments/{experiment_id}/artifacts/{artifact_id}',tags=['results'])
    def artifact(experiment_id:Identifier,artifact_id:str):
        if len(artifact_id)!=24 or any(c not in '0123456789abcdef' for c in artifact_id):raise ApiError(404,'NOT_FOUND','Artifact not found')
        item=repo.artifact_catalog(experiment_id).get(artifact_id)
        if not item:raise ApiError(404,'NOT_FOUND','Artifact not found')
        return FileResponse(item['path'],filename=item['name'],content_disposition_type='attachment')

    @app.get(prefix+'/benchmarks',tags=['benchmarks'])
    def benchmarks(limit:Limit=50,offset:Offset=0):
        return page([dict(benchmark_id='task06',kind='ACTUAL_HARDWARE_BENCHMARK',scientific_results=False)],offset,limit)

    @app.get(prefix+'/benchmarks/{benchmark_id}',tags=['benchmarks'])
    def benchmark(benchmark_id:Identifier):
        return dict(catalog.benchmark(benchmark_id),scheduler_simulation=repo.files.read(ROOT/'docs/task05/simulation/summary.json'))

    @app.get(prefix+'/benchmarks/{benchmark_id}/artifacts',tags=['benchmarks'])
    def benchmark_artifacts(benchmark_id:Identifier,limit:Limit=50,offset:Offset=0):
        catalog.benchmark(benchmark_id);return artifacts(benchmark_id,limit,offset)

    @app.get(prefix+'/benchmarks/{benchmark_id}/artifacts/{artifact_id}',tags=['benchmarks'])
    def benchmark_artifact(benchmark_id:Identifier,artifact_id:str):
        catalog.benchmark(benchmark_id);return artifact(benchmark_id,artifact_id)

    return app


app=create_app()
