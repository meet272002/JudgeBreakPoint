"""Run an explicit foreground verification command and retain redacted output."""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import time

path = Path(__file__).with_name('commands.jsonl')
def clean(value):
    value = re.sub(r'(https?://)[^\s/@]+:[^\s/@]+@', r'\1[REDACTED]@', value)
    return re.sub(r'\b(?:gsk_|sk-proj-|ghp_)[A-Za-z0-9_-]{12,}', '[REDACTED]', value)

if __name__ == '__main__':
    args = sys.argv[1:]
    start = time.perf_counter()
    timestamp = datetime.now(timezone.utc).isoformat()
    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, errors='replace', bufsize=1)
    output = []
    for line in p.stdout:
        line = clean(line)
        print(line, end='', flush=True)
        output.append(line)
    p.wait()
    with path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(dict(timestamp=timestamp, command=clean(subprocess.list2cmdline(args)),
                                exit_code=p.returncode, seconds=time.perf_counter()-start,
                                output=''.join(output))) + '\n')
    sys.exit(p.returncode)
