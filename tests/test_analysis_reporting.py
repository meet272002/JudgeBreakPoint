import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import pytest
from Scripts.common import ROOT,ContractError
from Scripts.analyze_results import parse_args,run
from Scripts.analysis.performance import summarize_operations,enrich_and_verify
from Scripts.analysis.reporting import publish_directory,staging_directory,write_json,ARTIFACT_TYPE
from tests.fixtures.synthetic.generate import create,rows


def arguments(tmp_path,figures=False):
    source=tmp_path/'synthetic_input';create(source,80)
    args=['--input',str(source/'merged.jsonl'),'--reconciliation',str(source/'reconciliation.json'),
          '--condition-spec',str(source/'condition.json'),'--output-dir',str(tmp_path/'synthetic_output'),
          '--synthetic','--min-samples','3','--bootstrap-repetitions','10']
    if not figures:args.append('--no-figures')
    return parse_args(args)


def test_analysis_outputs_and_privacy(tmp_path):
    args=arguments(tmp_path);result=run(args)
    assert result['status']=='COMPLETED'
    report=(args.output_dir/'ANALYSIS_REPORT.md').read_text(encoding='utf-8')
    assert 'SYNTHETIC TEST DATA' in report and 'universal breaking point' in report
    for name in ['summary.json','coverage_summary.json','validation_summary.json','breakpoint_summary.json','threshold_sensitivity.csv']:
        assert (args.output_dir/name).is_file()
    assert json.loads((args.output_dir/'breakpoint_summary.json').read_text())['crossing']==2
    assert 'narrative' not in (args.output_dir/'anomalies/high_disagreement.jsonl').read_text()


def test_missing_artifact_unavailable_without_generated_data(tmp_path):
    args=parse_args(['--input',str(tmp_path/'missing.jsonl'),'--output-dir',str(tmp_path/'analysis')])
    with pytest.raises(ContractError):run(args)
    manifest=json.loads((args.output_dir/'manifest.json').read_text())
    assert manifest['status']=='UNAVAILABLE' and manifest['missing_inputs']==['input']
    assert not (args.output_dir/'summary.json').exists()


def test_failed_replacement_preserves_prior_analysis(tmp_path):
    args=arguments(tmp_path);run(args);original=(args.output_dir/'summary.json').read_bytes()
    args.overwrite=True;args.allow_replace=True
    args.input.write_text('[]\n')
    with pytest.raises(ContractError):run(args)
    assert (args.output_dir/'summary.json').read_bytes()==original


def test_output_refuses_silent_overwrite(tmp_path):
    args=arguments(tmp_path);run(args)
    with pytest.raises(ContractError):run(args)


def test_directory_publication_rolls_back_on_failure(tmp_path,monkeypatch):
    import Scripts.analysis.reporting as reporting
    output=tmp_path/'run';output.mkdir();write_json(output/'manifest.json',{'artifact_type':ARTIFACT_TYPE})
    (output/'original.txt').write_text('SYNTHETIC original')
    _,stage=staging_directory(output,overwrite=True,allow_replace=True)
    real=reporting.os.replace
    def fail(source,destination):
        if Path(source)==stage:raise OSError('SYNTHETIC publication failure')
        return real(source,destination)
    monkeypatch.setattr(reporting.os,'replace',fail)
    with pytest.raises(OSError):publish_directory(stage,output)
    assert (output/'original.txt').read_text()=='SYNTHETIC original'


def test_protected_or_input_containing_outputs_refused(tmp_path):
    with pytest.raises(ContractError):staging_directory(ROOT)
    with pytest.raises(ContractError):staging_directory(tmp_path,inputs=[tmp_path/'input.jsonl'])


def test_multiconfiguration_statistics_not_implicitly_pooled(tmp_path):
    args=arguments(tmp_path);create(args.input.parent,160,multiple_evaluators=True)
    run(args)
    summary=json.loads((args.output_dir/'summary.json').read_text())
    assert len(summary['partitions'])>1 and summary['overall'] is None


def test_operational_unavailable_and_latency_aggregation():
    assert summarize_operations(None,'candidate')['throughput'] is None
    records=[dict(request_fingerprint=str(i),status='success',latency_ms=x,attempts=1,
                  token_usage=None) for i,x in enumerate([100,200,300])]
    result=summarize_operations(records,'candidate')
    assert result['latency_ms']['mean']==200 and result['latency_ms']['p90']==280
    assert result['latency_ms']['p99'] is None and result['throughput'] is None and result['cost'] is None


def test_failure_retry_token_and_explicit_wallclock_rates():
    records=[dict(request_fingerprint='SYNTHETIC_A',status='success',candidate_model='SYNTHETIC_MODEL',
                  latency_ms=100,attempts=2,token_usage=dict(prompt_tokens=100,completion_tokens=50)),
             dict(request_fingerprint='SYNTHETIC_B',status='failed',error_code='TimeoutError')]
    price=dict(source='SYNTHETIC PRICING CONTROL',currency='SYNTHETIC',models={'SYNTHETIC_MODEL':dict(input_per_million=2,output_per_million=4)})
    window=dict(start_utc='2000-01-01T00:00:00+00:00',end_utc='2000-01-01T00:00:10+00:00',completed_unique_jobs=1)
    result=summarize_operations(records,'candidate',price,window)
    assert result['observed_terminal_failure_rate']==.5 and result['retry_rate']==1
    assert result['token_usage']['prompt_tokens_total']==100
    assert result['cost']['amount']==pytest.approx(.0004)
    assert result['throughput']['jobs_per_second']==.1


def test_invalid_execution_window_and_pricing():
    records=[dict(request_fingerprint='SYNTHETIC_A',status='success',candidate_model='SYNTHETIC_MODEL',token_usage=dict(prompt_tokens=1,completion_tokens=1))]
    with pytest.raises(ContractError):summarize_operations(records,'candidate',window=dict(start_utc='bad'))
    with pytest.raises(ContractError):summarize_operations(records,'candidate',pricing={'models':{'SYNTHETIC_MODEL':dict(input_per_million=1,output_per_million=2)}})


def test_optional_upstream_identity_mismatch_rejected():
    with pytest.raises(ContractError):enrich_and_verify(rows(2),{'candidate':[]})


def test_full_upstream_payload_verification_and_operations(tmp_path):
    from tests.fixtures.synthetic.generate import create_linked
    source=tmp_path/'linked';create_linked(source,40)
    args=parse_args(['--input',str(source/'merged.jsonl'),'--reconciliation',str(source/'reconciliation.json'),
        '--candidate-outputs',str(source/'candidate.jsonl'),'--judge-outputs',str(source/'judge.jsonl'),
        '--similarity-outputs',str(source/'similarity.jsonl'),'--output-dir',str(tmp_path/'analysis'),
        '--synthetic','--no-figures','--bootstrap-repetitions','5'])
    run(args)
    operations=json.loads((args.output_dir/'performance_summary.json').read_text())
    assert operations['candidate']['completed_unique_jobs']==40
    assert operations['judge']['token_usage']['completion_tokens_total']==40*15
    validation=json.loads((args.output_dir/'validation_summary.json').read_text())
    assert validation['upstream_linkage']['verified_upstream_roles']==['candidate','judge','similarity']


def test_figures_generated_watermarked_and_missing_types_explained(tmp_path):
    args=arguments(tmp_path,figures=True);run(args)
    manifest=json.loads((args.output_dir/'figures/figure_manifest.json').read_text())['figures']
    assert len(manifest)==18
    assert any(f['status']=='SKIPPED' and f.get('reason') for f in manifest)
    for entry in manifest:
        if entry['status']=='GENERATED':
            svg=(args.output_dir/entry['svg']).read_text(encoding='utf-8')
            assert 'SYNTHETIC TEST DATA' in svg and 'NOT EXPERIMENTAL RESULTS' in svg
            assert (args.output_dir/entry['png']).stat().st_size>1000


def test_analysis_help_has_no_heavy_imports_or_side_effects(tmp_path):
    code="""import sys, pathlib
sys.path.insert(0,sys.argv[1])
from Scripts.analyze_results import parse_args
try: parse_args(['--help'])
except SystemExit as exc: assert exc.code==0
assert not any(name in sys.modules for name in ['matplotlib','numpy','scipy','torch','groq'])
assert not list(pathlib.Path('.').iterdir())
"""
    p=subprocess.run([sys.executable,'-B','-c',code,str(ROOT)],cwd=tmp_path,capture_output=True,text=True,timeout=10)
    assert p.returncode==0,p.stderr
