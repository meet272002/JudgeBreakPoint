"""Offline TASK12B manifests. This module has no inference submission command."""
from collections import defaultdict
from .common import ROOT, ContractError, atomic_jsonl, read_jsonl, strict_loads
from .identity import fingerprint, candidate_identity
from .sheshnag import BASE_URL, catalogue_check, encode_rows, validate_jsonl
from .sheshnag_budget import estimate_budget
from . import run_models, run_judge


def build(cases, variants, catalogue, completed):
    """Freeze the next 30 new calls; retain all source variants without padding."""
    from .controlled_experiment import validate_sources
    from .dataset.manifest import verify_manifest, verify_membership
    manifest = strict_loads((ROOT/'benchmarks/authored_v1/dataset_manifest.json').read_text())
    verify_manifest(manifest)
    if len(cases) != 50 or len({c['case_id'] for c in cases}) != 50:
        raise ContractError('The existing 50-case authored cohort is required')
    for case in cases:
        verify_membership(case, manifest)
    eligible, excluded = validate_sources(cases, variants)
    if len(eligible) != 109 or excluded:
        raise ContractError('All 109 existing controlled variants must validate')
    model = 'llama3-2-3b-q4km'
    provider = dict(provider='SHESHNAG', base_url=BASE_URL,
                    catalogue_sha256=fingerprint(catalogue), execution_kind='LIVE')
    generation = dict(model=model, temperature=0, max_tokens=512,
                      stream=False, n=1, provider_context=provider)
    by_id = {c['case_id']: c for c in cases}
    cached = set()
    for row in completed:
        case = by_id.get(row['case_id'])
        if case is None or row.get('status') != 'success':
            raise ContractError('Invalid completed source record')
        identity = candidate_identity(case, generation,
            run_models.SYSTEM_PROMPT+'\n'+run_models.USER_TEMPLATE, run_models.PROMPT_VERSION)
        if identity['request_fingerprint'] != row['request_fingerprint']:
            raise ContractError('Prior smoke model/payload/configuration changed; reuse is ineligible')
        cached.add(case['case_id'])
    if len(cached) != 3:
        raise ContractError('Exactly three existing smoke cases must be preserved')
    groups = defaultdict(list)
    for case in sorted(cases, key=lambda c: c['case_id']):
        if case['case_id'] not in cached:
            groups[case['source_group_id']].append(case)
    # One case per family first; no score-based selection or holdout claim.
    selected = [groups[g][0] for g in sorted(groups)][:15]
    if len(selected) != 15:
        raise ContractError('Insufficient new case families')
    wire = []
    for case in selected:
        identity = candidate_identity(case, generation,
            run_models.SYSTEM_PROMPT+'\n'+run_models.USER_TEMPLATE, run_models.PROMPT_VERSION)
        body = {k:v for k,v in generation.items() if k != 'provider_context'}
        body['messages'] = run_models.candidate_messages(case['narrative'], case['question'])
        catalogue_check(catalogue, body, allow_unverified=True)
        wire.append(dict(custom_id=identity['request_fingerprint'], method='POST',
                         url='/v1/chat/completions', body=body))
    chunks = [wire[i:i+6] for i in range(0, len(wire), 6)]
    for chunk in chunks:
        validate_jsonl(encode_rows(chunk), catalogue, allow_unverified=True)
    # The duplicate is a source alias, not a second independent input/job.
    controlled = defaultdict(list)
    for variant in eligible:
        controlled[(variant['case_id'], variant['response_sha256'])].append(variant)
    controlled_groups = [dict(case_id=k[0], answer_sha256=k[1],
        variant_ids=sorted(v['variant_id'] for v in values),
        categories=sorted({v['variant_category'] for v in values}))
        for k, values in sorted(controlled.items())]
    budget = estimate_budget(selected, 1, 1)
    configuration = dict(schema='jbp-sheshnag-scale-plan-v1', stage='A',
        execution_authorized=False, execution_dispatch_supported=False,
        case_ids=[c['case_id'] for c in selected], cases_sha256=fingerprint(selected),
        candidate_models=[model], judge_models=[model], provider_context=provider,
        candidate_max_tokens=512, judge_max_tokens=1024, application_retries=0,
        response_format=run_judge.RESPONSE_FORMAT, experiment_mode='EXPLORATORY_UNREVIEWED',
        candidate_wire_sha256=fingerprint(wire), resource_budget=budget,
        source_manifest_id=manifest['dataset_manifest_id'],
        source_variant_sha256=fingerprint(variants), reused_smoke_case_ids=sorted(cached),
        judge_prompt_sha256=fingerprint([run_judge.SYSTEM_PROMPT,run_judge.USER_TEMPLATE]))
    planned = dict(configuration=configuration, config_sha256=fingerprint(configuration),
        counts=dict(unique_cases=15, distinct_families=15, candidate_generation_requests=15,
            judge_evaluation_requests=15, nominal_new_completions=30,
            repeated_measurements=0, expected_semantic_records=15, expected_merged_records=15,
            planned_remote_batches=6, generated_answer_texts='UNKNOWN_UNTIL_INFERENCE'),
        candidate_input_bytes=sum(len(encode_rows(c)) for c in chunks),
        judge_input_bytes='UNAVAILABLE_UNTIL_CANDIDATE_OUTPUTS',
        missing_gates=['EXACT_OWNER_STAGE_AUTHORIZATION','STAGE_SCOPED_INSTITUTIONAL_RESOURCE_ALLOWANCE',
                       'FRESH_DISPATCH_TIME_CAPACITY_AND_POLICY_CHECK'],
        controlled_source_variants=len(eligible), controlled_unique_prompt_groups=len(controlled),
        controlled_unique_answer_texts=len({v['response_text'] for v in eligible}),
        controlled_unique_cases=len({v['case_id'] for v in eligible}),
        controlled_groups=controlled_groups)
    return planned, chunks


def main():
    state = ROOT/'.local-tmp/task12b'
    cases, bad = read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')
    variants, bad2 = read_jsonl(ROOT/'benchmarks/authored_v1/controlled_responses/author_key.jsonl')
    if bad or bad2:
        raise ContractError('Invalid source JSONL')
    completed, bad = read_jsonl(ROOT/'.local-tmp/sheshnag/runs/08e8275bdf41eacb8198aa4d9ffeb0d0bcd9bf1dffcfbed65fff692e4bdcd46b/candidate.jsonl')
    if bad:
        raise ContractError('Invalid smoke output')
    catalogue = strict_loads((state/'catalogue.json').read_text())['catalogue']
    planned, chunks = build(cases, variants, catalogue, completed)
    destination = state/'plans'/planned['config_sha256']
    atomic_jsonl(destination/'manifest.json', [planned])
    for i, chunk in enumerate(chunks):
        atomic_jsonl(destination/f'candidate_{i}.input.jsonl', chunk)
    public = ROOT/'docs/task12b'
    atomic_jsonl(public/'STAGE_A_MANIFEST.json', [planned])
    print('PREPARED_NO_SUBMISSION '+planned['config_sha256'])


if __name__ == '__main__':
    main()
