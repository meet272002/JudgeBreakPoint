"""Derive portable candidate pins from the accepted snapshot; no pip/network."""
import argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def content():
    lines=['# Derived from requirements-lock-windows-cpu.txt; Linux resolution is unverified.',
           '# Install the chosen CPU/CUDA torch profile first, then these common pins.',
           '# Linux-specific transitive dependencies still come from pinned wheel metadata.']
    for line in (ROOT/'requirements-lock-windows-cpu.txt').read_text().splitlines():
        if not line or line.startswith(('#','--')):continue
        if line.startswith('torch=='):line='torch==2.10.0'
        if line.startswith('colorama=='):line+='; sys_platform == "win32"'
        lines.append(line)
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');args=p.parse_args()
    target=ROOT/'deployment/requirements-linux-common.txt';expected=content()
    if args.check:
        if not target.is_file() or target.read_text()!=expected:raise SystemExit('Derived pins differ from accepted lock')
        print('Derived pins match the accepted lock.')
    else:target.write_text(expected,encoding='utf-8');print('Candidate Linux pins derived; no dependency installation performed.')


if __name__=='__main__':main()
