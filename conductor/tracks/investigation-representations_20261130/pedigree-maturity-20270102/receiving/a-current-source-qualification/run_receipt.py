from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import pathlib
import subprocess
import time

parser = argparse.ArgumentParser()
parser.add_argument('--cwd', required=True)
parser.add_argument('--out', required=True)
parser.add_argument('--label', required=True)
parser.add_argument('--timeout', type=int, default=600)
parser.add_argument('command', nargs=argparse.REMAINDER)
args = parser.parse_args()
command = args.command[1:] if args.command[:1] == ['--'] else args.command
out = pathlib.Path(args.out)
out.mkdir(parents=True, exist_ok=True)
start = datetime.datetime.now(datetime.timezone.utc).isoformat()
clock = time.monotonic()
timed_out = False
try:
    result = subprocess.run(command, cwd=args.cwd, capture_output=True, timeout=args.timeout)
    stdout, stderr, code = result.stdout, result.stderr, result.returncode
except subprocess.TimeoutExpired as error:
    stdout, stderr, code = error.stdout or b'', error.stderr or b'', None
    timed_out = True
for suffix, data in [('stdout', stdout), ('stderr', stderr)]:
    (out / f'{args.label}.{suffix}.txt').write_bytes(data)
record = {
    'schema_version': 1, 'label': args.label, 'cwd': args.cwd,
    'command': command, 'started_at_utc': start,
    'elapsed_seconds': time.monotonic() - clock,
    'exit_code': code, 'timed_out': timed_out,
    'stdout': {'path': f'{args.label}.stdout.txt', 'bytes': len(stdout), 'sha256': hashlib.sha256(stdout).hexdigest()},
    'stderr': {'path': f'{args.label}.stderr.txt', 'bytes': len(stderr), 'sha256': hashlib.sha256(stderr).hexdigest()},
}
(out / f'{args.label}.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record))
print(stdout.decode(errors='replace')[-2500:])
print(stderr.decode(errors='replace')[-2500:])
raise SystemExit(124 if timed_out else code)
