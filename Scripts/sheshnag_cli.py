"""Offline preparation by default; explicit campus-only foreground smoke flow."""
import argparse,json,os,sys
from datetime import datetime,timezone,timedelta
from pathlib import Path
from dotenv import dotenv_values
from .common import ROOT,ContractError,atomic_jsonl,strict_loads,utc_now
from .identity import fingerprint
from .sheshnag import BASE_URL,Configuration,Client,Batch,safe_id
from .sheshnag_experiment import selected_cases,plan,Experiment,REVISION

STATE=ROOT/'.local-tmp/sheshnag'

def settings():
    # Read privately; never export/log the contents or change the existing Groq key.
    values={**dotenv_values(ROOT/'.env'),**os.environ}
    return dict(api_key=values.get('SHESHNAG_API_KEY',''),base_url=values.get('SHESHNAG_BASE_URL',BASE_URL),candidates=[s.strip() for s in values.get('SHESHNAG_CANDIDATE_MODELS','').split(',') if s.strip()],judges=[s.strip() for s in values.get('SHESHNAG_JUDGE_MODELS','').split(',') if s.strip()],backend_state=Path(values.get('JBP_STATE_DIR',str(ROOT/'.local-tmp/backend'))),policy=Path(values.get('SHESHNAG_POLICY_FILE',str(STATE/'policy.json'))))

def timestamp(value):
    try:
        result=datetime.fromisoformat(value.replace('Z','+00:00'))
        if result.tzinfo is None:raise ValueError()
        return result
    except (ValueError,TypeError,AttributeError):raise ContractError('Genuine timezone-aware policy timestamps required') from None

def policy_check(policy,planned,now=None):
    now=now or datetime.now(timezone.utc);c=planned['configuration']
    if policy.get('config_sha256')!=planned['config_sha256'] or policy.get('catalogue_sha256')!=c['provider_context']['catalogue_sha256']:raise ContractError('Policy evidence must bind the exact prepared plan and catalogue')
    if policy.get('institution_authorized') is not True or type(policy.get('applicable_cost_usd')) not in {int,float} or policy['applicable_cost_usd']!=0:raise ContractError('Institution authorization and verified zero applicable cost required; paid service is not authorized')
    for key in ['verified_by','quota_evidence','cost_evidence','parameter_compatibility_evidence']:
        if not isinstance(policy.get(key),str) or not policy[key].strip() or policy[key].startswith(('COPY_','REPLACE_')):raise ContractError('Genuine institutional quota/cost/compatibility evidence required')
    verified=timestamp(policy.get('verified_at'));expires=timestamp(policy.get('expires_at'))
    if not verified<=now<expires or now-verified>timedelta(hours=24) or expires-verified>timedelta(hours=24):raise ContractError('Institution policy evidence is stale or has invalid validity window')
    if c.get('schema')=='jbp-sheshnag-smoke-v2':
        budget=c['resource_budget']
        if c.get('application_retries')!=0 or budget['application_retries']!=0 or policy.get('worker_retry_allowance')!=3:raise ContractError('Bounded smoke permits zero application retries and reserves three upstream attempts')
        if policy.get('quota_mode')!='UNKNOWN_SERVER_ENFORCED' or policy.get('reserved_tokens')!=budget['reserved_tokens'] or policy.get('reserved_requests')!=budget['reserved_requests']:raise ContractError('Prompt-derived reservation and honest server-enforced unknown quota evidence required')
        if not isinstance(policy.get('published_policy_sources'),list) or not policy['published_policy_sources']:raise ContractError('Published institutional policy evidence required')
        return True
    retry=policy.get('worker_retry_allowance')
    if type(retry) is not int or not 3<=retry<=10:raise ContractError('Confirm allowance for upstream worker requeues; at least three prompt attempts per nominal request')
    catalogue={m['id']:m for m in planned['catalogue']['data']};n=3*len(c['candidate_models'])
    reserve=3*sum(catalogue[m]['context_length'] for m in c['candidate_models'])+n*sum(catalogue[m]['context_length'] for m in c['judge_models'])
    if type(policy.get('remaining_requests')) is not int or policy['remaining_requests']<planned['counts']['provider_completions']*retry or type(policy.get('remaining_tokens')) is not int or policy['remaining_tokens']<reserve*retry:raise ContractError('Confirmed remaining quota cannot cover conservative full-context and worker-retry reservations')
    return True

def current_plan(config):
    saved=strict_loads((STATE/'catalogue.json').read_text())
    if not saved.get('authenticated_catalogue_get') or datetime.now(timezone.utc)-timestamp(saved['observed_at'])>timedelta(hours=24):raise ContractError('Fresh authenticated campus catalogue preflight required')
    return plan(selected_cases()[:config.get('case_count',3)],config['candidates'],config['judges'],saved['catalogue'],bounded=config.get('bounded_smoke',False))

def prepare(config):
    planned=current_plan(config);atomic_jsonl(STATE/'plan.json',[planned])
    print(json.dumps(dict(status='PREPARED_NO_SUBMISSION',config_sha256=planned['config_sha256'],catalogue_sha256=planned['configuration']['provider_context']['catalogue_sha256'],counts=planned['counts'],policy_file=str(config['policy']),account_quota_and_cost_verification='PUBLISHED_INSTITUTIONAL_EVIDENCE_OR_VERIFIER_REQUIRED' if config.get('bounded_smoke') else 'MANUAL_INSTITUTIONAL_EVIDENCE_REQUIRED',next_step='Complete private policy.json from institution evidence, then campus/execute with explicit confirmation.'),indent=2))
    return planned

def preflight(client):
    catalogue=client.models()
    if not isinstance(catalogue.get('data'),list) or not catalogue['data']:raise ContractError('Authenticated model catalogue is empty or malformed')
    ids=[safe_id(row['id']) for row in catalogue['data']]
    atomic_jsonl(STATE/'catalogue.json',[dict(observed_at=utc_now(),authenticated_catalogue_get=True,catalogue=catalogue,quota_and_cost_entitlements_verified=False)])
    print(json.dumps(dict(connectivity='PASS',personal_key_authentication='PASS',actual_catalogue_ids=ids,worker_availability='NOT_INFERRED_FROM_CATALOGUE',quota_and_cost='REQUIRE_CURRENT_INSTITUTIONAL_EVIDENCE',no_batch_submitted=True),indent=2))

def authorize_and_run(client,config,*,poll_timeout=300):
    from backend.execution import SingleWriter
    planned=prepare(config);policy=strict_loads(config['policy'].read_text());policy_check(policy,planned)
    directory=STATE/'runs'/planned['config_sha256'];receipt=directory/'owner_authorization.json'
    run=Experiment(client,directory,planned,selected_cases()[:config.get('case_count',3)])
    def authorized():
        policy_check(strict_loads(config['policy'].read_text()),planned)
        if not receipt.exists():return False
        value=strict_loads(receipt.read_text())
        return value.get('config_sha256')==planned['config_sha256'] and value.get('approved_by') and value.get('confirmation')=='EXPLICIT_CAMPUS_SMOKE_SUBMISSION' and timestamp(value['expires_at'])>datetime.now(timezone.utc)
    if not authorized():
        print('Review the exact three-case counts above. This can upload prompts and start remote inference; no paid or large-scale execution is authorized.')
        owner=input('Approving owner name: ').strip()
        expected='SUBMIT SHESHNAG SMOKE '+planned['config_sha256']
        if not owner or input('Type '+expected+' : ').strip()!=expected:raise ContractError('Live submission was not authorized; no batch submitted')
        atomic_jsonl(receipt,[dict(config_sha256=planned['config_sha256'],approved_by=owner,approved_at=utc_now(),expires_at=policy['expires_at'],confirmation='EXPLICIT_CAMPUS_SMOKE_SUBMISSION')])
    # Only the foreground request owns this worker; Ctrl+C leaves durable remote
    # state. Subsequent calls poll known batches and reuse successful results.
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    os.environ.setdefault('HF_HUB_CACHE',str(ROOT/'.cache/huggingface/hub'))
    from deployment.preflight import inspect
    if not inspect()['embedding']['pinned_files_present']:raise ContractError('Pinned local MPNet cache unavailable; no model download or batch submission')
    with SingleWriter(STATE/'execution.lock').acquire():
        result=run.run(authorized=authorized,poll=dict(timeout=poll_timeout,interval=15))
        result['dashboard_experiment_id']=run.register(config['backend_state'])
    print(json.dumps(dict(status='COMPLETED_ACTUAL_CAMPUS_SMOKE',**result,validated_judge_failure=False),indent=2))

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',nargs='?',default='help',choices=['help','preflight','prepare','campus','resume','reconcile'])
    parser.add_argument('--campus',action='store_true',help='Owner confirms actual DAU campus access; never use VPN/bypass')
    parser.add_argument('--batch-checkpoint',type=Path,help='Private known checkpoint for explicit read-only reconciliation')
    parser.add_argument('--poll-seconds',type=int,default=300)
    parser.add_argument('--bounded-smoke',action='store_true',help='Owner-authorized prompt-derived v2 smoke budget; zero application retries')
    parser.add_argument('--case-count',type=int,choices=[1,3],default=3)
    args=parser.parse_args(argv)
    if args.case_count==1 and not args.bounded_smoke:raise ContractError('One-case smoke requires explicit bounded-smoke scope')
    if args.command=='help':
        print('Offline integration ready. On DAU campus only: Start-Sheshnag-Experiment.cmd preflight --campus, configure catalogue model IDs/private policy, then Start-Sheshnag-Experiment.cmd campus --campus. See docs/task10b/CAMPUS_EXECUTION_GUIDE.md. No remote call made.');return 0
    config=settings();config.update(case_count=args.case_count,bounded_smoke=args.bounded_smoke);STATE.mkdir(parents=True,exist_ok=True)
    if args.command=='prepare':prepare(config);return 0
    if not args.campus:raise ContractError('Campus access is intentionally deferred; --campus is required on the actual DAU network. No network call made.')
    client=Client(Configuration(config['api_key'],config['base_url']),allow_network=True)
    try:
        if args.command=='preflight':preflight(client)
        elif args.command in {'campus','resume'}:
            preflight(client);authorize_and_run(client,config,poll_timeout=args.poll_seconds)
        else:
            path=args.batch_checkpoint.resolve() if args.batch_checkpoint else None
            if path is None or not path.is_relative_to(STATE/'runs') or not path.name.endswith('.batch.json'):raise ContractError('Select a private saved batch checkpoint')
            saved=strict_loads((path.parent/'run_context.json').read_text());wire=path.with_name(path.name.replace('.batch.json','.input.jsonl'))
            rows=[strict_loads(line) for line in wire.read_text().splitlines() if line.strip()]
            batch=Batch(client,path,rows,saved['catalogue'],judge=path.name.startswith('judge'))
            identifier=batch.reconcile_submission();print(json.dumps(dict(status='RECONCILED_KNOWN_REMOTE_ID',batch_id=identifier,ready_for_explicit_resume=True)))
    finally:client.close()
    return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except (KeyboardInterrupt,EOFError):print('Stopped; preserve checkpoint and resume/reconcile. Remote work is not cancelled.',file=sys.stderr);raise SystemExit(130)
    except Exception as exc:
        # Never serialize HTTP request objects, response bodies, private config,
        # tracebacks or arbitrary server text into foreground logs.
        message=str(exc) if isinstance(exc,ContractError) else type(exc).__name__
        print('BLOCKED: '+message,file=sys.stderr);raise SystemExit(2)
