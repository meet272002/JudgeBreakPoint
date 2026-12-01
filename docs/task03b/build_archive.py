"""Verify the finished readiness package; exclude all downloaded weights/caches."""
from datetime import datetime,timezone
import ast,csv,hashlib,json,re,struct,subprocess,sys,uuid,zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'docs/task03b';sys.path.insert(0,str(ROOT))
REQUIRED=['TASK03B_COMPLETION_REPORT.md','DATASET_GOVERNANCE_DECISION.md','ALTERNATIVE_DATASET_COMPARISON.md',
 'CONTROLLED_BENCHMARK_METHODOLOGY.md','HUMAN_REVIEW_INSTRUCTIONS.md','JUDGE_VALIDATION_PROTOCOL.md',
 'PROVIDER_CAPABILITY_REPORT.md','EMBEDDING_RUNTIME_READINESS.md','FIRST_EXPERIMENT_PLAN.md','PREFLIGHT_REPORT.json',
 'REGRESSION_TEST_REPORT.md','PROJECT_STATUS.json','RISK_REGISTER_UPDATE.csv','REVIEW_ARCHIVE_MANIFEST.md']


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=='__main__':
    assert all((HERE/name).is_file() and (HERE/name).stat().st_size for name in REQUIRED)
    initial=json.loads((HERE/'initial_state.json').read_text())
    protected={name:sha(ROOT/name)==digest for name,digest in initial['hashes'].items()
        if name.startswith(('tests/','docs/')) or name in ('Scripts/prompts.py','PROJECT_HANDOVER.md','requirements.txt','requirements-dev.txt','requirements-lock-windows-cpu.txt','config/dataset/source_policy.json')}
    assert all(protected.values()),'Historical evidence/tests/prompts/source policy changed'
    suite=ET.parse(HERE/'regression_tests.xml').getroot().find('testsuite')
    counts={k:int(suite.get(k,'0')) for k in ('tests','errors','failures','skipped')}
    assert counts['tests']>=216 and counts['errors']==counts['failures']==counts['skipped']==0
    assert not (ROOT/'data').exists() and not (ROOT/'experiment_runs').exists()
    assert subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True).returncode==0
    from Scripts.common import read_jsonl
    from Scripts.dataset.manifest import verify_membership,verify_manifest
    from Scripts.review_challenges import verify_variants
    cases=read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0]
    manifest=read_jsonl(ROOT/'benchmarks/authored_v1/dataset_manifest.json')[0][0];verify_manifest(manifest)
    assert len(cases)==50 and all(verify_membership(r,manifest) and r['source_kind']=='ai_assisted_authored' and not r['labels_validated'] for r in cases)
    variants=read_jsonl(ROOT/'benchmarks/authored_v1/controlled_responses/author_key.jsonl')[0]
    assert len(variants)==109 and verify_variants(variants,manifest)
    blank_files=[]
    for file in (ROOT/'benchmarks/authored_v1/review').rglob('*.csv'):
        with file.open(encoding='utf-8',newline='') as stream:
            reader=csv.DictReader(stream);rows=list(reader)
            assert all(None not in row for row in rows)
            if 'reviewer_id' in reader.fieldnames:
                assert all(not r['reviewer_id'] and not r.get('reviewed_at_utc') and not r.get('approval_status') for r in rows)
                blank_files.append(dict(path=file.relative_to(ROOT).as_posix(),rows=len(rows)))
    figures=[]
    for name in ('gpt_oss_baseline_bounded','qwen_independent_proposed'):
        folder=HERE/'mocked_demo'/(name+'.analysis')
        catalog=json.loads((folder/'figures/figure_manifest.json').read_text())['figures']
        for item in catalog:
            if item['status']!='GENERATED':continue
            png=folder/item['png'];svg=folder/item['svg'];ET.parse(svg)
            assert 'SYNTHETIC TEST DATA' in svg.read_text(encoding='utf-8')
            header=png.read_bytes()[:24];assert header[:8]==b'\x89PNG\r\n\x1a\n'
            dimensions=struct.unpack('>II',header[16:24]);assert min(dimensions)>=1000
            figures.append(dict(profile=name,id=item['id'],png_dimensions=dimensions,svg_valid=True,synthetic_watermark=True))
        assert json.loads((folder/'coverage_summary.json').read_text())['complete'] is True
        assert json.loads((folder/'breakpoint_summary.json').read_text())['status']=='UNVALIDATED_CONDITION_LABELS'
    assert len(figures)==30
    for file in [*list((ROOT/'Scripts').rglob('*.py')),*list(HERE.glob('*.py')),ROOT/'tests/test_readiness_task03b.py']:
        ast.parse(file.read_text(encoding='utf-8-sig'),filename=str(file))
    checks=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),required_documents=REQUIRED,protected_hashes=protected,
        regression=counts,authored_cases=50,challenge_variants=109,actual_human_reviews=0,blank_files=blank_files,
        figures=figures,no_real_source_data=True,no_live_experiment_outputs=True,downloaded_weights_excluded=True,
        git_status=subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True))
    (HERE/'packaging_checks.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    allowed={'.py','.md','.json','.jsonl','.csv','.txt','.xml','.png','.svg','.ini'}
    root_names={'README.md','PROJECT_HANDOVER.md','run_pipeline.py','pytest.ini','.gitignore','.env.example','requirenment.txt'}
    candidates=[p for top in ('Scripts','tests','docs','config','benchmarks') for p in (ROOT/top).rglob('*') if p.is_file()]
    candidates += [p for p in ROOT.iterdir() if p.is_file() and (p.name in root_names or p.name.startswith('requirements') and p.suffix=='.txt')]
    forbidden={'.git','.venv','__pycache__','.pytest_cache','.cache','.local-tmp','data','Data','experiment_runs','private','weights','node_modules','.pip-cache'}
    included=[];excluded=[]
    for path in sorted(set(candidates)):
        relative=path.relative_to(ROOT);reason=None
        if any(part in forbidden or part.startswith(('.venv-','.task03','.task03b')) or '.previous-' in part or '.staging-' in part for part in relative.parts):reason='environment/cache/scratch/private/data'
        elif path.name.startswith('.env') and path.name!='.env.example':reason='secret file'
        elif path.suffix.lower() not in allowed and path.name not in root_names:reason='unnecessary binary/archive/model weights'
        elif path.stat().st_size>8*1024*1024:reason='large nonessential artifact'
        if reason:excluded.append(dict(path=relative.as_posix(),reason=reason))
        else:included.append(path)
    credential=re.compile(r'(?:gsk_|sk-proj-|ghp_|github_pat_)[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')
    assignment=re.compile(r'(?im)^\s*(?:GROQ_API_KEY|OPENAI_API_KEY|AWS_SECRET_ACCESS_KEY)\s*=\s*["\']?([^\s"\']+)')
    hits=[]
    for path in included:
        if path.suffix=='.png':continue
        content=path.read_text(encoding='utf-8',errors='replace')
        if credential.search(content):hits.append(path.relative_to(ROOT).as_posix())
        for val in assignment.findall(content):
            if not any(x in val.lower() for x in ('replace_with','synthetic','example','placeholder','your_')):hits.append(path.relative_to(ROOT).as_posix())
    assert not hits,'Possible credentials; values intentionally withheld'
    destination=ROOT.parent/'JudgeBreakPoint_TASK03B_REVIEW.zip'
    assert not destination.exists(),'Existing archive preserved'
    temporary=destination.with_name(destination.stem+'.staging-'+uuid.uuid4().hex+'.zip')
    index=dict(artifact='JudgeBreakPoint TASK03B readiness review',files=[dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in included],
        note='Original AI-assisted drafts, software mock controls and real CPU embedding measurements are distinct. No weights, real Reddit or completed private annotations. Self-hash excluded.')
    with zipfile.ZipFile(temporary,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for path in included:archive.write(path,path.relative_to(ROOT).as_posix())
        archive.writestr('REVIEW_CONTENTS.json',json.dumps(index,indent=2))
    with zipfile.ZipFile(temporary) as archive:
        assert archive.testzip() is None
        names=archive.namelist();assert len(names)==len(set(names))==len(included)+1
        assert all(hashlib.sha256(archive.read(item['path'])).hexdigest()==item['sha256'] for item in index['files'])
        assert all('docs/task03b/'+name in names for name in REQUIRED)
        assert not any(any(part in forbidden for part in Path(name).parts) or Path(name).suffix.lower() in ('.zip','.bin','.safetensors','.onnx','.pt','.pth','.whl') for name in names)
    assert temporary.stat().st_size<50*1024*1024
    temporary.rename(destination)
    result=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),archive_path=str(destination),archive_bytes=destination.stat().st_size,
        archive_mib=destination.stat().st_size/2**20,file_count=len(names),sha256=sha(destination),zip_open='PASS',crc='PASS',member_sha256='PASS',
        credential_screening='PASS - no non-placeholder matches',sensitive_data_exclusion='PASS - no model weights/caches/real Reddit/private completed reviews selected',
        included_names=names,excluded_paths=excluded,limitations='Pattern checks cannot certify absence of every possible secret; curator author key is not reviewer-blinded.')
    destination.with_suffix('.verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    destination.with_suffix('.sha256').write_text(result['sha256']+'  '+destination.name+'\n',encoding='ascii')
    print(json.dumps({k:v for k,v in result.items() if k not in ('included_names','excluded_paths')},indent=2))
