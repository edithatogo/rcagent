"""Bounded read-only review command recorder; writes only beside this file."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--label', required=True)
    p.add_argument('--cwd', default=str(ROOT))
    p.add_argument('--timeout', type=int, default=60)
    p.add_argument('--display', type=int, default=22000)
    p.add_argument('command', nargs=argparse.REMAINDER)
    args = p.parse_args()
    if not args.label.replace('-', '').replace('_', '').isalnum():
        raise SystemExit('unsafe label')
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    out = ROOT / 'commands'
    out.mkdir(exist_ok=True)
    record_path = out / (args.label + '.json')
    if record_path.exists():
        raise SystemExit('label already used')
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    t0 = time.monotonic()
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1', PYTHONDONTWRITEBYTECODE='1')
    try:
        r = subprocess.run(command, cwd=args.cwd, env=env, capture_output=True, timeout=args.timeout)
        stdout, stderr, exit_code, timed_out = r.stdout, r.stderr, r.returncode, False
    except subprocess.TimeoutExpired as e:
        stdout, stderr, exit_code, timed_out = e.stdout or b'', e.stderr or b'', None, True
    rec = {'label': args.label, 'command': command, 'cwd': args.cwd, 'started_utc': started,
           'duration_seconds': time.monotonic() - t0, 'exit_code': exit_code, 'timed_out': timed_out,
           'environment_overrides': {'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1', 'PYTHONDONTWRITEBYTECODE': '1'}}
    for key, value in [('stdout', stdout), ('stderr', stderr)]:
        dest = out / (args.label + '.' + key + '.txt')
        dest.write_bytes(value)
        rec[key] = {'path': str(dest), 'bytes': len(value), 'sha256': hashlib.sha256(value).hexdigest()}
    record_path.write_text(json.dumps(rec, indent=2) + '\n')
    print(json.dumps(rec, indent=2))
    for key, value in [('stdout', stdout), ('stderr', stderr)]:
        if value:
            print(key + ':\n' + value.decode(errors='replace')[:args.display])
            if len(value.decode(errors='replace')) > args.display:
                print('[display truncated; full output retained]')

if __name__ == '__main__':
    main()
