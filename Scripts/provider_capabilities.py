"""Published capability constraints; no account entitlement or live activation inferred."""
from copy import deepcopy
import json
from .common import ROOT,ContractError


def capabilities():return json.loads((ROOT/'config/experiments/groq_capabilities.json').read_text(encoding='utf-8'))


def validate_parameters(model,parameters,strict_schema=True):
    spec=capabilities()['models'].get(model)
    if spec is None:raise ContractError('model has no verified capability profile')
    if set(parameters)-set(spec['allowed_parameters']):raise ContractError('unsupported completion parameter for model profile')
    if parameters.get('reasoning_effort') is not None and parameters['reasoning_effort'] not in spec['reasoning_efforts']:
        raise ContractError('unsupported reasoning effort')
    if parameters.get('stream') is not False:raise ContractError('structured judge requires stream=false')
    if strict_schema and not spec['strict_json_schema']:raise ContractError('strict structured output unsupported')
    if parameters.get('reasoning_format') is not None and parameters['reasoning_format'] not in ('hidden','parsed'):
        raise ContractError('reasoning format incompatible with structured output')
    cap=parameters.get('max_completion_tokens')
    if type(cap) is not int or not 1<=cap<=spec['max_completion_tokens']:raise ContractError('explicit valid completion token cap required')
    if 'include_reasoning' in parameters and not isinstance(parameters['include_reasoning'],bool):raise ContractError('invalid include_reasoning flag')
    if type(parameters.get('temperature')) not in (int,float) or not 0<=parameters['temperature']<=2:raise ContractError('invalid temperature')
    return deepcopy(parameters)


def judge_profile(name,model=None):
    profile=capabilities()['judge_profiles'].get(name)
    if profile is None:raise ContractError('unknown judge capability profile')
    if model is not None and profile['model']!=model:raise ContractError('judge profile/model mismatch')
    return profile['model'],validate_parameters(profile['model'],profile['parameters'])
