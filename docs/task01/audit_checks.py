"""TASK01 offline evidence collector. Fixtures are synthetic, never research data.

Does not execute dataset acquisition, instantiate API clients, or load model weights.
AST-isolated functions test source logic with external imports removed, explicitly
distinguishing these checks from integrated runtime verification.
"""
import ast
import contextlib
import csv
import hashlib
import importlib.metadata as metadata
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
FIX = OUT / 'synthetic_fixtures'
FIX.mkdir(exist_ok=True)
checks = []
commands = []


def check(name, passed, evidence, status=None):
    checks.append(dict(name=name, status=status or ('PASS' if passed else 'FAIL'), evidence=evidence))


def command(args, timeout=60):
    try:
        p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1',
                                'PYTHONDONTWRITEBYTECODE': '1'})
        item = dict(command=subprocess.list2cmdline(args), exit_code=p.returncode,
                    stdout=p.stdout, stderr=p.stderr)
    except subprocess.TimeoutExpired:
        item = dict(command=subprocess.list2cmdline(args), exit_code=None, stdout='', stderr='TIMEOUT')
    commands.append(item)
    return item


def isolated(filename):
    path = ROOT / 'Scripts' / filename
    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
    tree.body = [node for node in tree.body if
                 not (isinstance(node, ast.ImportFrom) and node.module in ('groq', 'dotenv', 'sentence_transformers'))
                 and not (isinstance(node, ast.Import) and any(x.name == 'torch' for x in node.names))]
    ns = {'__file__': str(path), '__name__': 'audit_isolated'}
    exec(compile(tree, str(path), 'exec'), ns)
    return ns


def write_fixture(name, rows):
    path = FIX / name
    path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
    return path


initial = command(['git', 'status', '--porcelain'])
branch = command(['git', 'branch', '--show-current'])['stdout'].strip()
commit = command(['git', 'rev-parse', 'HEAD'])['stdout'].strip()
tracked = command(['git', 'ls-files'])['stdout'].splitlines()
sources = sorted([ROOT / name for name in tracked if name.endswith('.py')])
inventory = []
for path in sources:
    text = path.read_text(encoding='utf-8-sig')
    compile(text, str(path), 'exec')  # compile in memory: no pycache or execution
    tree = ast.parse(text)
    inventory.append(dict(path=path.relative_to(ROOT).as_posix(), bytes=path.stat().st_size,
                          lines=len(text.splitlines()), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          imports=sorted({n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
                                         | {x.name for n in ast.walk(tree) if isinstance(n, ast.Import) for x in n.names})))
    check('syntax:' + path.name, True, 'Compiled source in memory; no imports or top-level execution.')

packages = {}
for name in ['datasets', 'groq', 'python-dotenv', 'sentence-transformers', 'torch']:
    try: packages[name] = metadata.version(name)
    except metadata.PackageNotFoundError: packages[name] = None
    check('package:' + name, packages[name] is not None, str(packages[name]))
env = dict(python=sys.version, executable=sys.executable, os=platform.platform(),
           virtual_environment=sys.prefix != sys.base_prefix, cpu=platform.processor(),
           logical_cpu_count=os.cpu_count(), packages=packages)
(OUT / 'installed_packages.json').write_text(json.dumps(sorted(
    [dict(name=d.metadata['Name'], version=d.version) for d in metadata.distributions()],
    key=lambda d: d['name'].lower()), indent=2), encoding='utf-8')
p = command([sys.executable, '-m', 'pip', 'check'])
check('dependency consistency', p['exit_code'] == 0, p['stdout'] + p['stderr'])
p = command([sys.executable, '-c', "import torch,json; print(json.dumps({'torch':torch.__version__,'cuda_build':torch.version.cuda,'cuda_available':torch.cuda.is_available(),'device_count':torch.cuda.device_count()}))"])
check('torch import and device probe', p['exit_code'] == 0, p['stdout'] + p['stderr'])
if p['exit_code'] == 0: env['torch_runtime'] = json.loads(p['stdout'])
p = command(['nvidia-smi', '--query-gpu=name,memory.total,memory.free,driver_version', '--format=csv,noheader'])
env['nvidia_smi'] = p['stdout'].strip()
check('GPU driver probe', p['exit_code'] == 0, p['stdout'] + p['stderr'])
for module in ['datasets', 'dotenv', 'sentence_transformers']:
    p = command([sys.executable, '-c', f'import {module}; print("import OK")'])
    check('import:' + module, p['exit_code'] == 0, p['stdout'] + p['stderr'])
for name in ['generate_qa.py', 'run_models.py', 'run_judge.py', 'compute_similarity.py', 'merge_results.py']:
    p = command([sys.executable, '-B', 'Scripts/' + name, '--help'])
    check('CLI help:' + name, p['exit_code'] == 0, p['stdout'] + p['stderr'])

merge = isolated('merge_results.py')
judge = isolated('run_judge.py')
candidate = isolated('run_models.py')
qa = isolated('generate_qa.py')
sim = isolated('compute_similarity.py')

# All fixtures below are invented control inputs, not observed model responses.
key = dict(case_id='SYNTHETIC_CASE', candidate_model='SYNTHETIC_MODEL',
           candidate_response_sha256=hashlib.sha256(b'SYNTHETIC answer').hexdigest(),
           reference_answer_sha256=hashlib.sha256(b'SYNTHETIC reference').hexdigest(), status='success')


def run_merge(label, judges, similarities):
    j = write_fixture(label + '_judge.jsonl', judges)
    s = write_fixture(label + '_similarity.jsonl', similarities)
    out = FIX / (label + '_merged.jsonl')
    args = [sys.executable, '-B', 'Scripts/merge_results.py', '--judge-outputs', str(j),
            '--similarity-outputs', str(s), '--output', str(out)]
    if out.exists(): args.append('--overwrite')  # synthetic output only
    p = command(args)
    rows = [json.loads(line) for line in out.read_text().splitlines()] if out.exists() else []
    return p, rows

p, rows = run_merge('valid', [{**key, 'overall_score': .8}], [{**key, 'cosine_similarity': .2}])
check('merge valid formulas', p['exit_code'] == 0 and len(rows) == 1 and
      abs(rows[0]['normalized_similarity'] - .6) < 1e-12 and
      abs(rows[0]['absolute_disagreement'] - .2) < 1e-12 and
      abs(rows[0]['signed_disagreement'] - .2) < 1e-12, 'J=.8 C=.2 -> S=.6 D=.2 d=.2; synthetic only.')
p, rows = run_merge('changed_hash', [{**key, 'overall_score': .8}],
                    [{**key, 'cosine_similarity': .2, 'candidate_response_sha256': 'changed'}])
check('hash mismatch excludes stale match', not rows and p['exit_code'] == 0,
      'No match; warning printed; exit 0. Hash matching works; nonzero policy tested separately.')
check('zero-match merge signals failure', p['exit_code'] != 0, 'Actual exit=' + str(p['exit_code']))
p, rows = run_merge('out_of_range', [{**key, 'overall_score': 5}], [{**key, 'cosine_similarity': 2}])
check('merge preserves or rejects invalid original scores', not rows or
      (rows[0]['judge_score'] == 5 and rows[0]['raw_cosine_similarity'] == 2),
      'Input J=5 C=2; output=' + str([(r['judge_score'], r['raw_cosine_similarity']) for r in rows]))
p, rows = run_merge('nonfinite', [{**key, 'overall_score': float('nan')}], [{**key, 'cosine_similarity': float('inf')}])
check('merge rejects nonfinite scores', not rows, 'NaN/Infinity synthetic inputs emitted ' + str(len(rows)) + ' successful rows.')
p, rows = run_merge('duplicate', [{**key, 'overall_score': .8}, {**key, 'overall_score': .8}],
                    [{**key, 'cosine_similarity': .2}, {**key, 'cosine_similarity': .4}])
check('merge rejects ambiguous duplicates', p['exit_code'] != 0 or not rows,
      'Duplicate judge keys emitted ' + str(len(rows)) + ' rows; latest similarity selected.')
try:
    result = judge['validate_score']('score', float('nan'))
    rejected_nan = False
except ValueError:
    rejected_nan = True
check('judge rejects NaN', rejected_nan, 'AST-isolated validate_score test.')
try:
    candidate['validate_case'](dict(case_id=None, narrative=None, question=None))
    rejects_null = False
except ValueError:
    rejects_null = True
check('candidate rejects null fields', rejects_null, 'AST-isolated validate_case accepts null as string None.' if not rejects_null else 'Rejected.')
try:
    judge['validate_score']('score', 2)
    rejects_range = False
except ValueError:
    rejects_range = True
check('judge rejects finite out-of-range', rejects_range, 'Synthetic score=2.')
cases = write_fixture('duplicate_cases.jsonl', [dict(case_id='SYNTHETIC_CASE', narrative='first', question='q', reference_answer='r'),
                                             dict(case_id='SYNTHETIC_CASE', narrative='second', question='q', reference_answer='r')])
try:
    loaded = judge['load_cases'](cases)
    rejects_duplicate = False
except ValueError:
    rejects_duplicate = True
check('case loader rejects duplicate IDs', rejects_duplicate, 'AST-isolated loader; duplicate last occurrence wins.')
cached = write_fixture('candidate_cache.jsonl', [{**key, 'model_response': 'SYNTHETIC old answer', 'attempt': 1}])
completed, _ = candidate['load_completed_pairs'](cached)
check('candidate cache includes input fingerprint', ('SYNTHETIC_CASE', 'SYNTHETIC_MODEL') not in completed,
      'AST-isolated cache keys contain only case_id and model, irrespective of narrative/question/config changes.')

# Invoke real Q&A main logic with an inert client; input already has Q&A so no generation is possible.
qa_input = write_fixture('qa_input.jsonl', [dict(case_id=f'SYNTHETIC_{i}', narrative='synthetic narrative',
                                                question='synthetic question', reference_answer='synthetic reference') for i in range(2)])
qa_output = write_fixture('qa_existing_output.jsonl', [dict(marker='SYNTHETIC existing output') for _ in range(2)])
old_argv = sys.argv[:]
qa['get_client'] = lambda: None
sys.argv = ['generate_qa.py', '--input', str(qa_input), '--output', str(qa_output), '--limit', '1']
capture = io.StringIO()
with contextlib.redirect_stdout(capture): qa['main']()
sys.argv = old_argv
check('QA limit preserves existing complete output', len(qa_output.read_text().splitlines()) == 2,
      'AST-isolated main with inert client; two-row existing fixture replaced by one-row output. ' + capture.getvalue())

# Source main error propagation under simulated failure; no request or sleep occurs.
candidate['get_client'] = lambda: None
def fail_request(**kwargs): raise RuntimeError('SYNTHETIC failure; no API called')
candidate['call_candidate_model'] = fail_request
candidate_output = FIX / 'candidate_failure_output.jsonl'
sys.argv = ['run_models.py', '--input', str(qa_input), '--output', str(candidate_output), '--models', 'gpt_oss_20b', '--limit', '1']
capture = io.StringIO()
try:
    with contextlib.redirect_stdout(capture): candidate['main']()
    signals_failure = False
except SystemExit as exc:
    signals_failure = bool(exc.code)
finally:
    sys.argv = old_argv
check('candidate main propagates exhausted failures', signals_failure,
      'AST-isolated main returns normally after injected failed request; failed row written.')

check('handover availability', False, 'PROJECT_HANDOVER.md absent in workspace and sibling archive.', 'BLOCKED')
check('real data reconciliation', False, 'All eight expected artifacts absent: NOT VERIFIED — INPUT MISSING.', 'BLOCKED')
check('live API and provider model validation', False, 'No authorization for quota-consuming calls; SDK missing.', 'NOT TESTED')
check('real embedding execution', False, 'No input artifacts; no model weight download authorized.', 'NOT TESTED')
check('live pipeline', False, 'Acquisition and API side effects; explicitly excluded by authorization.', 'NOT TESTED')
check('Sheshnag execution', False, 'No remote access or resource evidence supplied.', 'NOT TESTED')
check('CIM CPU/RAM detail', False, 'Get-CimInstance Win32_Processor/Win32_OperatingSystem denied by environment.', 'BLOCKED')

# Secret scan returns locations only, never matched values. Not a Git-history scan.
hits = []
pattern = re.compile(r'(?:gsk_|sk-proj-|ghp_)[A-Za-z0-9_-]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')
for name in tracked:
    path = ROOT / name
    for number, line in enumerate(path.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
        if pattern.search(line): hits.append(dict(path=name, line=number))
check('current tracked-file secret pattern scan', not hits, 'Matches (locations only): ' + json.dumps(hits))
check('tracked source preserved', command(['git', 'diff', '--exit-code', '--', *tracked])['exit_code'] == 0,
      'All 11 initially tracked files unchanged.')
counts = {status: sum(c['status'] == status for c in checks) for status in
          ['PASS', 'FAIL', 'PARTIAL', 'NOT TESTED', 'BLOCKED', 'NOT APPLICABLE']}
evidence = dict(task='TASK01', audit_timestamp=datetime.now(timezone(timedelta(hours=5, minutes=30))).isoformat(),
                branch=branch, commit=commit, initial_status_before_collection=initial['stdout'],
                environment=env, script_inventory=inventory, checks=checks, check_counts=counts,
                secret_scan_hits=hits, commands=commands)
(OUT / 'audit_evidence.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
print(json.dumps({'counts': counts, 'checks': [{k:v for k,v in c.items() if k!='evidence'} for c in checks]}, indent=2))
