"""Retain exact commands, stdin and raw output within the authorised sidecar."""
import argparse
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
p = argparse.ArgumentParser()
p.add_argument('--label', required=True)
p.add_argument('--cwd', default=str(ROOT))
p.add_argument('--timeout', type=int, default=60)
p.add_argument('--show', type=int, default=16000)
p.add_argument('command', nargs=argparse.REMAINDER)
a = p.parse_args()
cmd = a.command[1:] if a.command[:1] == ['--'] else a.command
if not a.label.replace('-', '').replace('_', '').isalnum():
    raise SystemExit('Invalid log label')
logs = ROOT / 'logs'
if (logs / (a.label + '.stdout.log.gz')).exists():
    raise SystemExit('Log already exists')
payload = sys.stdin.buffer.read() if not sys.stdin.isatty() else None
env = dict(os.environ)
env.update(GIT_OPTIONAL_LOCKS='0', PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(ROOT / 'tmp'))
(ROOT / 'tmp').mkdir(exist_ok=True)
started = datetime.datetime.now(datetime.timezone.utc).isoformat()
t0 = time.monotonic()
try:
    r = subprocess.run(cmd, cwd=a.cwd, env=env, input=payload, capture_output=True, timeout=a.timeout)
    out, err, code = r.stdout, r.stderr, r.returncode
except subprocess.TimeoutExpired as e:
    out, err, code = e.stdout or b'', (e.stderr or b'') + b'\nAUDIT_TIMEOUT\n', 124
except OSError as e:
    out, err, code = b'', str(e).encode(), 127
entry = {'label': a.label, 'argv': cmd, 'cwd': a.cwd, 'started_at_utc': started,
         'elapsed_seconds': time.monotonic() - t0, 'exit_code': code,
         'environment_overrides': {k: env[k] for k in ['GIT_OPTIONAL_LOCKS', 'PYTHONDONTWRITEBYTECODE', 'TMPDIR']},
         'log_encoding': 'gzip; recorded SHA-256 is over uncompressed raw bytes'}
for name, data in [('stdout', out), ('stderr', err), ('stdin', payload)]:
    if data is None:
        continue
    rel = 'logs/' + a.label + '.' + name + '.log.gz'
    (ROOT / rel).write_bytes(gzip.compress(data, mtime=0))
    entry[name + '_path'] = rel
    entry[name + '_sha256'] = hashlib.sha256(data).hexdigest()
with (ROOT / 'new-verification/commands.jsonl').open('a') as f:
    f.write(json.dumps(entry, sort_keys=True) + '\n')
print(json.dumps(entry, sort_keys=True))
if a.show:
    print(out[:a.show].decode(errors='replace'))
    if len(out) > a.show:
        print('[remaining stdout retained in compressed raw log]')
    if err:
        print('STDERR: ' + err[:a.show].decode(errors='replace'))
size = sum(x.stat().st_size for x in ROOT.rglob('*') if x.is_file())
if size > 50_000_000:
    raise SystemExit('Audit output budget exceeded')
raise SystemExit(code)
