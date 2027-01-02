"""Real timeout regression; only the subprocess time budget is shortened."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

parser = argparse.ArgumentParser()
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=False)
source = Path(__file__).resolve().parents[1] / 'run-integration.py'
spec = importlib.util.spec_from_file_location('reviewed_pmr04', source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
actual_run = subprocess.run
command = [sys.executable, '-u', '-c', "import sys,time; print('retained stdout', flush=True); print('retained stderr', file=sys.stderr, flush=True); time.sleep(2)"]
started = datetime.now(timezone.utc).isoformat()
receipt = {'scope': 'Development regression, not a scientific or original integration rerun.', 'sourceSha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'startedAt': started, 'command': command, 'actualTimeoutSeconds': 0.4}
def with_short_budget(*positional, **keywords):
    keywords['timeout'] = 0.4
    return actual_run(*positional, **keywords)
try:
    with patch.object(module.subprocess, 'run', side_effect=with_short_budget):
        try:
            module.run(args.output, 'real-timeout', command, args.output)
        except subprocess.TimeoutExpired:
            receipt['timeoutPropagated'] = True
        else:
            raise AssertionError('Actual subprocess timeout was not propagated')
    assert (args.output / 'real-timeout.stdout').read_bytes() == b'retained stdout\n'
    assert (args.output / 'real-timeout.stderr').read_bytes() == b'retained stderr\n'
    command_receipt = json.loads((args.output / 'real-timeout.json').read_text())
    assert command_receipt['status'] == 'timed_out'
    assert command_receipt['timeout_seconds'] == 0.4
    assert command_receipt['exit_code'] is None
    assert command_receipt['expected_exit'] == 0
    assert command_receipt['expectation_met'] is False
    assert command_receipt['command'] == command
    receipt['status'] = 'passed'
    receipt['checks'] = 9
except Exception as error:
    receipt['status'] = 'failed'
    receipt['errorType'] = type(error).__name__
    receipt['error'] = str(error)
finally:
    receipt['completedAt'] = datetime.now(timezone.utc).isoformat()
    (args.output / 'regression-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt))
raise SystemExit(0 if receipt['status'] == 'passed' else 1)
