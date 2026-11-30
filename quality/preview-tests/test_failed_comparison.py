"""A consumed shadow attempt must retain negative evidence."""
from pathlib import Path
import json
import os
import subprocess
import sys

import pytest
from quality import testmon_shadow as shadow


def prepare(tmp_path, monkeypatch, *, route='full'):
    root = tmp_path / 'root'
    root.mkdir()
    state = tmp_path / 'state'
    state.mkdir()
    (state / 'testmon.sqlite').write_bytes(b'synthetic')
    node = 'test_case.py::test_case'
    baseline = {'exit': 0, 'observed': [node], 'selected': [node], 'reports': [[node, phase, 'passed'] for phase in ('setup', 'call', 'teardown')], 'collection_errors': []}
    (state / 'baseline.native.json').write_text(json.dumps(baseline))
    (state / 'baseline.json').write_text(json.dumps({'head': 'a'*40, 'root': str(root), 'environment': 'synthetic', 'database_sha256': shadow.digest(state / 'testmon.sqlite'), 'baseline_sha256': shadow.digest(state / 'baseline.native.json')}))
    monkeypatch.chdir(root)
    monkeypatch.setattr(sys, 'argv', ['shadow', 'compare', '--state', str(state)])
    monkeypatch.setattr(shadow, 'clean_head', lambda root: 'b'*40)
    monkeypatch.setattr(shadow, 'environment_identity', lambda: 'synthetic')
    monkeypatch.setattr(shadow, 'diff', lambda *args: b'')
    monkeypatch.setattr(shadow, 'classify', lambda *args: route)
    return root, state, baseline


def test_real_collection_failure_retains_receipt(tmp_path, monkeypatch):
    root, state, _ = prepare(tmp_path, monkeypatch)
    (root / 'test_case.py').write_text('def test_case(:\n')
    def run(root, state, label, *options):
        env = dict(os.environ, RCAGENT_NATIVE_RECEIPT=str(state / f'{label}.native.json'), PYTHONPATH=str(Path(__file__).resolve().parents[2]))
        result = subprocess.run([sys.executable, '-m', 'pytest', '-p', 'quality.native_receipt', '-q'], cwd=root, env=env, capture_output=True)
        return result.returncode, 1.0
    monkeypatch.setattr(shadow, 'run_pytest', run)
    assert shadow.main() == 1
    receipt = json.loads((state / 'comparison.json').read_text())
    assert receipt['full_exit'] == 2 and receipt['full_error'] == 'invalid_receipt'
    assert receipt['full_seconds'] == 1.0 and receipt['acceptance'] is False
    assert receipt['comparison'] is None and not receipt['collection_stable']
    assert (state / 'attempt').is_dir()
    with pytest.raises(ValueError, match='consumed'):
        shadow.main()


@pytest.mark.parametrize('mode', ['timeout', 'missing', 'invalid', 'changed_head'])
def test_other_failure_receipts(tmp_path, monkeypatch, mode):
    root, state, baseline = prepare(tmp_path, monkeypatch)
    def run(root, state, label, *options):
        if mode == 'timeout':
            raise subprocess.TimeoutExpired('synthetic command', 1)
        if mode != 'missing':
            (state / 'full.native.json').write_text('malformed' if mode == 'invalid' else json.dumps(baseline))
        return 0, 0.1
    if mode == 'changed_head':
        heads = iter(['b'*40, 'c'*40])
        monkeypatch.setattr(shadow, 'clean_head', lambda root: next(heads))
    monkeypatch.setattr(shadow, 'run_pytest', run)
    assert shadow.main() == 1
    receipt = json.loads((state / 'comparison.json').read_text())
    assert receipt['acceptance'] is False
    if mode == 'changed_head':
        assert receipt['stable'] is False and receipt['full_error'] is None
    else:
        assert receipt['full_error'] == ('execution_error' if mode == 'timeout' else 'invalid_receipt')
        assert receipt['full_exit'] == (None if mode == 'timeout' else 0)
        assert not receipt['collection_stable']
