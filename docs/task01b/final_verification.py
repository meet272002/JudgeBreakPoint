"""Non-destructive submission checks; no package or research workload execution."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from Scripts import prompts
from Scripts.generate_qa import MODEL
from Scripts.run_judge import DEFAULT_JUDGE_MODEL
from Scripts.compute_similarity import DEFAULT_EMBEDDING_MODEL

required=['TASK01B_COMPLETION_REPORT.md','HANDOVER_RECONCILIATION.md','ENVIRONMENT_SETUP_REPORT.md',
          'DEPENDENCY_VERIFICATION.md','DATA_VALIDATION_CONTRACT.md','EXPERIMENT_IDENTITY_SPECIFICATION.md',
          'OUTPUT_AND_RECOVERY_POLICY.md','MERGE_VALIDATION_REPORT.md','REGRESSION_TEST_REPORT.md',
          'RISK_REGISTER_UPDATE.csv','COMMAND_EXECUTION_LOG.md','PROJECT_STATUS.json']
initial=json.loads((HERE/'initial_state.json').read_text())
baseline={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in initial['hashes'].items()
          if name.startswith('docs/task01/') or name in ['PROJECT_HANDOVER.md','requirenment.txt']}
original=json.loads((HERE/'original_prompt_configuration.json').read_text())
prompt_checks={name+'_'+key:getattr(prompts,name.upper()+'_'+key)==value
               for name,values in original.items() for key,value in values.items()}
runtime=json.loads((HERE/'runtime_verification.json').read_text())
tests=ET.parse(HERE/'regression_tests.xml').getroot().find('testsuite')
lock=(ROOT/'requirements-lock-windows-cpu.txt').read_text().lower()
git_diff_check=subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True,text=True)
ignore=subprocess.run(['git','check-ignore','--no-index','.venv/probe','.venv-cuda/probe','.pip-cache/probe',
                       '.local-tmp/probe','.env'],cwd=ROOT,capture_output=True,text=True)
source_paths=[*sorted((ROOT/'Scripts').glob('*.py')),*sorted((ROOT/'tests').glob('*.py')),ROOT/'run_pipeline.py']
for path in source_paths:compile(path.read_text(encoding='utf-8'),str(path),'exec')
result=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),
    required_documents={name:(HERE/name).exists() and (HERE/name).stat().st_size>0 for name in required},
    historical_preservation=baseline,original_research_prompts_and_configs_preserved=prompt_checks,
    model_roles_preserved=MODEL==DEFAULT_JUDGE_MODEL=='openai/gpt-oss-120b' and DEFAULT_EMBEDDING_MODEL=='sentence-transformers/all-mpnet-base-v2',
    virtual_environment_isolated=runtime['prefix']!=runtime['base_prefix'] and 'include-system-site-packages = false' in (ROOT/'.venv/pyvenv.cfg').read_text(),
    all_import_probes_pass=all(x['exit_code']==0 for x in runtime['imports'].values()),
    all_nine_help_probes_pass=len(runtime['cli'])==9 and all(x['exit_code']==0 for x in runtime['cli'].values()),
    pip_check_pass=runtime['pip_check']['exit_code']==0,
    regression_tests={key:int(tests.get(key,'0')) for key in ['tests','failures','errors','skipped']},
    unrelated_distributions_absent=not any(name+'==' in lock for name in ['torchvision','torchaudio','streamlit']),
    git_diff_check_exit=git_diff_check.returncode,ignored_paths=ignore.stdout.splitlines(),
    no_real_data_created=not (ROOT/'data').exists() and not (ROOT/'Data').exists(),
    source_and_test_sha256={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths},
    git_status=subprocess.run(['git','status','--short'],cwd=ROOT,capture_output=True,text=True).stdout)
assert all(result['required_documents'].values()) and all(baseline.values()) and all(prompt_checks.values())
assert result['model_roles_preserved'] and result['virtual_environment_isolated'] and result['all_import_probes_pass']
assert result['all_nine_help_probes_pass'] and result['pip_check_pass'] and result['unrelated_distributions_absent']
assert result['git_diff_check_exit']==0 and len(result['ignored_paths'])==5 and result['no_real_data_created']
assert result['regression_tests']==dict(tests=100,failures=0,errors=0,skipped=0)
(HERE/'final_verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
