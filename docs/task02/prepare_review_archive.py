"""Verify final evidence and package an explicitly selected, secret-scanned review ZIP."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import uuid
import zipfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'docs/task02'


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def main():
    initial=json.loads((HERE/'initial_state.json').read_text())
    protected={name:sha(ROOT/name)==digest for name,digest in initial['hashes'].items()
               if name.startswith(('docs/task01/','docs/task01b/','Scripts/','tests/')) or name=='PROJECT_HANDOVER.md'}
    assert all(protected.values()),'Historical evidence/source/tests changed'
    required=['TASK02_COMPLETION_REPORT.md','ANALYSIS_ARCHITECTURE.md','STATISTICAL_METHODOLOGY.md',
              'ANALYSIS_DATA_CONTRACT.md','VISUALIZATION_CATALOG.md','BREAKPOINT_METHODOLOGY.md',
              'PERFORMANCE_ANALYSIS_CONTRACT.md','SYNTHETIC_VALIDATION_REPORT.md','ANALYSIS_SCALABILITY_BENCHMARK.md',
              'REGRESSION_TEST_REPORT.md','RISK_REGISTER_UPDATE.csv','COMMAND_EXECUTION_LOG.md',
              'PROJECT_STATUS.json','REVIEW_ARCHIVE_MANIFEST.md']
    assert all((HERE/name).is_file() and (HERE/name).stat().st_size for name in required)
    suite=ET.parse(HERE/'regression_tests.xml').getroot().find('testsuite')
    counts={key:int(suite.get(key,'0')) for key in ('tests','failures','errors','skipped')}
    assert counts['tests']>=100 and counts['failures']==counts['errors']==counts['skipped']==0
    assert not (ROOT/'data').exists() and not (ROOT/'Data').exists()
    assert subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True).returncode==0
    for name in ('synthetic_demo','ordered_synthetic_demo'):
        folder=HERE/name
        manifest=json.loads((folder/'manifest.json').read_text())
        assert manifest['synthetic'] is True and manifest['status']=='COMPLETED'
        for relative,digest in manifest['source_sha256'].items():assert sha(ROOT/relative)==digest,'Demo source changed after generation'
        figures=json.loads((folder/'figures/figure_manifest.json').read_text())['figures']
        assert len(figures)==18
        for figure in figures:
            if figure['status']=='GENERATED':
                assert 'SYNTHETIC TEST DATA' in (folder/figure['svg']).read_text(encoding='utf-8')
                assert (folder/figure['png']).stat().st_size>1000
    verification=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),historical_preservation=protected,
        required_documents=required,regression_counts=counts,no_production_data_created=True,
        original_pipeline_sources_and_tests_preserved=True,synthetic_watermarks_verified=True,
        current_source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [ROOT/'Scripts/analyze_results.py',*sorted((ROOT/'Scripts/analysis').glob('*.py'))]},
        git_status=subprocess.run(['git','status','--short'],cwd=ROOT,capture_output=True,text=True).stdout)
    (HERE/'final_verification.json').write_text(json.dumps(verification,indent=2),encoding='utf-8')
    allowed_extensions={'.py','.md','.json','.jsonl','.csv','.txt','.xml','.png','.svg','.ini'}
    allowed_root={'README.md','PROJECT_HANDOVER.md','run_pipeline.py','pytest.ini','.gitignore','.env.example','requirenment.txt'}
    candidates=[]
    for top in ('Scripts','tests','docs'):
        candidates.extend(p for p in (ROOT/top).rglob('*') if p.is_file())
    candidates.extend(p for p in ROOT.iterdir() if p.is_file() and (p.name in allowed_root or p.name.startswith('requirements') and p.suffix=='.txt'))
    excluded=[];included=[]
    forbidden={'.git','.venv','__pycache__','.pytest_cache','.pip-cache','.local-tmp','.cache','.vscode','.idea'}
    for path in sorted(set(candidates)):
        relative=path.relative_to(ROOT)
        reason=None
        if any(part in forbidden or part.startswith('.venv-') or '.previous-' in part or '.staging-' in part for part in relative.parts):reason='environment/cache/previous/staging'
        elif path.name.startswith('.env') and path.name!='.env.example':reason='secret file'
        elif path.suffix.lower() not in allowed_extensions and path.name not in allowed_root:reason='unnecessary binary/archive/installation file'
        elif path.name=='archive_verification.json':reason='external self-digest evidence'
        elif path.stat().st_size>8*1024*1024:reason='large nonessential artifact'
        if reason:excluded.append(dict(path=relative.as_posix(),reason=reason))
        else:included.append(path)
    credential_pattern=re.compile(r'(?:gsk_|sk-proj-|ghp_|github_pat_)[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')
    hits=[]
    for path in included:
        if path.suffix.lower() in ('.png',):continue
        content=path.read_text(encoding='utf-8',errors='replace')
        if credential_pattern.search(content):hits.append(path.relative_to(ROOT).as_posix())
    assert not hits,'Potential secret locations found; values intentionally not printed'
    assert 'GROQ_API_KEY=replace_with_your_own_key' in (ROOT/'.env.example').read_text()
    destination=(ROOT.parent/'JudgeBreakPoint_TASK02_REVIEW.zip').resolve()
    if destination.exists():destination=destination.with_name(destination.stem+'_'+uuid.uuid4().hex[:8]+'.zip')
    assert destination.parent==ROOT.parent.resolve() and not destination.is_relative_to(ROOT)
    temporary=destination.with_name(destination.stem+'.staging-'+uuid.uuid4().hex+'.zip')
    index=dict(artifact='JudgeBreakPoint TASK02 lightweight review',
        note='Current source plus synthetic verification only; index excludes its own self-hash.',
        files=[dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in included])
    with zipfile.ZipFile(temporary,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for path in included:archive.write(path,path.relative_to(ROOT).as_posix())
        archive.writestr('REVIEW_FILE_INDEX.json',json.dumps(index,indent=2))
    with zipfile.ZipFile(temporary) as archive:
        assert archive.testzip() is None
        names=archive.namelist()
        assert len(names)==len(set(names))==len(included)+1
        assert not any(any(part in forbidden or part.startswith('.venv-') for part in Path(name).parts) for name in names)
        assert not any(Path(name).name=='.env' for name in names)
        assert all(name in names for name in ['Scripts/analyze_results.py','tests/test_analysis_statistics.py','README.md',*['docs/task02/'+n for n in required]])
    assert temporary.stat().st_size<50*1024*1024,'Archive unexpectedly exceeds lightweight target'
    temporary.rename(destination)
    digest=sha(destination)
    result=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),archive_path=str(destination),archive_bytes=destination.stat().st_size,
        archive_mib=destination.stat().st_size/1024**2,included_file_count=len(included)+1,sha256=digest,
        opens_successfully=True,zip_crc_test='PASS',credential_pattern_scan='PASS — no matches in selected text files',
        private_data_policy='No data/production results selected; fixture data and demos are explicitly synthetic; prior logs were redacted.',
        included_names=names,excluded_paths=excluded,
        exclusion_policy='No environments/.git/secrets/caches/weights/installed packages/raw data/previous ZIPs/previous run snapshots/large benchmark scratch.',
        manifest_note='Packaged review manifest is pre-packaging; final digest lives outside ZIP to avoid self-reference.')
    (HERE/'archive_verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    with (HERE/'REVIEW_ARCHIVE_MANIFEST.md').open('a',encoding='utf-8') as stream:
        stream.write(f"\n## Final archive verification\n\n- Path: `{destination}`\n- Size: {result['archive_bytes']:,} bytes ({result['archive_mib']:.3f} MiB)\n- Included files: {result['included_file_count']}\n- SHA-256: `{digest}`\n- ZIP open/CRC: PASS\n- Selected text credential scan: PASS (no matches)\n- External verification: archive_verification.json\n\nThe packaged manifest is the pre-packaging snapshot. The final external values above describe the ZIP exactly; no files were deleted.\n")
    destination.with_suffix(destination.suffix+'.sha256').write_text(digest+'  '+destination.name+'\n',encoding='ascii')
    print(json.dumps({key:value for key,value in result.items() if key not in ('included_names','excluded_paths')},indent=2))


if __name__=='__main__':main()
