"""Verify required evidence and create the immutable TASK03 lightweight review ZIP."""
from datetime import datetime,timezone
import ast
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import uuid
import xml.etree.ElementTree as ET
import zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'docs/task03'
REQUIRED=['TASK03_COMPLETION_REPORT.md','DATASET_SOURCE_VERIFICATION.md','DATA_GOVERNANCE_AND_PRIVACY.md',
 'DATA_ACQUISITION_METHODOLOGY.md','PREPROCESSING_CONTRACT.md','DOMAIN_TAXONOMY.md','REASONING_TAXONOMY.md',
 'DIFFICULTY_RUBRIC.md','HUMAN_ANNOTATION_GUIDE.md','REFERENCE_QUALITY_PROTOCOL.md','DATASET_IDENTITY_AND_SPLIT_SPECIFICATION.md',
 'METADATA_PROPAGATION_REPORT.md','DATASET_QUALITY_REPORT.md','DATASET_SCALABILITY_BENCHMARK.md','REGRESSION_TEST_REPORT.md',
 'RISK_REGISTER_UPDATE.csv','COMMAND_EXECUTION_LOG.md','PROJECT_STATUS.json','REVIEW_ARCHIVE_MANIFEST.md']


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert all((HERE/name).is_file() and (HERE/name).stat().st_size for name in REQUIRED)
    initial=json.loads((HERE/'initial_state.json').read_text())
    protected={p:sha(ROOT/p)==digest for p,digest in initial['hashes'].items()
        if p.startswith(('tests/','docs/')) or p in ('Scripts/prompts.py','PROJECT_HANDOVER.md','requirements.txt','requirements-dev.txt','requirements-lock-windows-cpu.txt')}
    assert all(protected.values()),'Historical tests/docs/prompts/dependencies modified'
    assert not (ROOT/'data').exists() and not (ROOT/'Data').exists()
    assert subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True).returncode==0
    status=json.loads((HERE/'PROJECT_STATUS.json').read_text())
    assert status['actual_human_reviews']==0 and status['live_api_calls']==0 and status['real_rows_scanned']==0
    commands=[json.loads(line) for line in (HERE/'commands.jsonl').read_text().splitlines()]
    latest=next(r for r in reversed(commands) if '-m pytest ' in r['command'])
    assert latest['exit_code']==0 and '188 passed' in latest['output']
    figure_checks=[]
    catalog=json.loads((HERE/'synthetic_demo/reports/figure_catalog.json').read_text())['figures']
    for figure in catalog:
        if figure['status']=='SKIPPED':continue
        png=HERE/'synthetic_demo'/figure['png'];svg=HERE/'synthetic_demo'/figure['svg']
        ET.parse(svg);assert 'SYNTHETIC TEST DATA' in svg.read_text(encoding='utf-8')
        header=png.read_bytes()[:24];assert header[:8]==b'\x89PNG\r\n\x1a\n'
        dimensions=struct.unpack('>II',header[16:24]);assert dimensions[0]>=2000 and dimensions[1]>=1500
        figure_checks.append(dict(id=figure['id'],dimensions=dimensions,svg_valid=True,watermark=True))
    assert len(figure_checks)==13 and len(catalog)==14
    syntax_files=list((ROOT/'Scripts').rglob('*.py'))+[ROOT/'tests/test_dataset_task03.py']
    for file in syntax_files:ast.parse(file.read_text(encoding='utf-8-sig'),filename=str(file))
    checks=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),required_documents=REQUIRED,protected_hashes=protected,
        original_149_tests_preserved=True,production_prompts_unchanged=True,no_real_data_directory=True,
        regression=latest['output'].strip().splitlines()[-1],figure_checks=figure_checks,python_ast_files_checked=len(syntax_files),
        git_diff_whitespace_check='PASS',visual_inspection=['01_domain','10_difficulty_coverage'],
        current_source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in syntax_files},
        git_status=subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True))
    (HERE/'packaging_checks.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    allowed_extensions={'.py','.md','.json','.jsonl','.csv','.txt','.xml','.png','.svg','.ini'}
    root_names={'README.md','PROJECT_HANDOVER.md','run_pipeline.py','pytest.ini','.gitignore','.env.example','requirenment.txt'}
    candidates=[p for top in ('Scripts','tests','docs','config') for p in (ROOT/top).rglob('*') if p.is_file()]
    candidates.extend(p for p in ROOT.iterdir() if p.is_file() and (p.name in root_names or p.name.startswith('requirements') and p.suffix=='.txt'))
    forbidden={'.git','.venv','__pycache__','.pytest_cache','.pip-cache','.local-tmp','.cache','data','Data','private','weights','node_modules'}
    included=[];excluded=[]
    for path in sorted(set(candidates)):
        relative=path.relative_to(ROOT);reason=None
        if any(part in forbidden or part.startswith(('.venv-','.task03-')) or '.previous-' in part or '.staging-' in part for part in relative.parts):reason='private/data/environment/cache/scratch'
        elif path.name.startswith('.env') and path.name!='.env.example':reason='secret file'
        elif path.suffix.lower() not in allowed_extensions and path.name not in root_names:reason='unnecessary binary/archive'
        elif path.stat().st_size>8*1024*1024:reason='large nonessential artifact'
        if reason:excluded.append(dict(path=relative.as_posix(),reason=reason))
        else:included.append(path)
    credential=re.compile(r'(?:gsk_|sk-proj-|ghp_|github_pat_)[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')
    assignment=re.compile(r'(?im)^\s*(?:GROQ_API_KEY|OPENAI_API_KEY|AWS_SECRET_ACCESS_KEY)\s*=\s*["\']?([^\s"\']+)')
    hits=[]
    for path in included:
        if path.suffix.lower()=='.png':continue
        content=path.read_text(encoding='utf-8',errors='replace')
        if credential.search(content):hits.append(path.relative_to(ROOT).as_posix())
        for found in assignment.findall(content):
            if not any(marker in found.lower() for marker in ('replace_with','synthetic','example','placeholder','your_')):hits.append(path.relative_to(ROOT).as_posix())
        if path.suffix=='.jsonl' and 'synthetic' in path.parts:
            if path.relative_to(ROOT).as_posix()=='tests/fixtures/synthetic/edge_cases.jsonl':
                # Historical, hash-preserved reject-test fixture intentionally
                # contains blank/non-object/malformed rows. Its provenance is
                # documented in EDGE_CASES_README.txt; do not repair it.
                assert sha(path)==initial['hashes']['tests/fixtures/synthetic/edge_cases.jsonl']
                continue
            for line in content.splitlines():
                record=json.loads(line)
                if any(key in record for key in ('narrative','body','text','model_response','reference_answer')):
                    assert record.get('synthetic') is True,'Unexpected non-synthetic narrative artifact'
    assert not hits,'Potential secret detected; values deliberately withheld'
    destination=ROOT.parent/'JudgeBreakPoint_TASK03_REVIEW.zip'
    assert not destination.exists(),'Existing archive preserved; choose a new explicitly versioned path'
    temporary=destination.with_name(destination.stem+'.staging-'+uuid.uuid4().hex+'.zip')
    index=dict(artifact='JudgeBreakPoint TASK03 review',files=[dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in included],
               note='Excludes its own hash; final ZIP receipt is external. No real narratives or real private annotations.')
    with zipfile.ZipFile(temporary,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for path in included:archive.write(path,path.relative_to(ROOT).as_posix())
        archive.writestr('REVIEW_CONTENTS.json',json.dumps(index,indent=2))
    with zipfile.ZipFile(temporary) as archive:
        assert archive.testzip() is None
        names=archive.namelist();assert len(names)==len(set(names))==len(included)+1
        for item in index['files']:assert hashlib.sha256(archive.read(item['path'])).hexdigest()==item['sha256']
        assert not any(any(part in forbidden or part.startswith(('.venv-','.task03-')) for part in Path(n).parts) for n in names)
        assert all('docs/task03/'+name in names for name in REQUIRED)
    assert temporary.stat().st_size<50*1024*1024
    temporary.rename(destination)
    result=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),archive_path=str(destination),archive_bytes=destination.stat().st_size,
        archive_mib=destination.stat().st_size/2**20,file_count=len(names),sha256=sha(destination),zip_open='PASS',crc='PASS',member_sha256='PASS',
        secret_pattern_scan='PASS - no non-placeholder credential matches',sensitive_dataset_exclusion='PASS - no real data/private annotation paths selected; narrative fixtures synthetic',
        included_names=names,excluded_paths=excluded,notes='Pattern scanning is not proof against all possible secrets. Original files and old ZIPs retained.')
    destination.with_suffix('.verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    destination.with_suffix('.sha256').write_text(result['sha256']+'  '+destination.name+'\n',encoding='ascii')
    print(json.dumps({k:v for k,v in result.items() if k not in ('included_names','excluded_paths')},indent=2))


if __name__=='__main__':main()
