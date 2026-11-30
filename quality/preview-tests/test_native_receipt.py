"""Synthetic checks for exact node identity and phase-aware comparison."""
from pathlib import Path
import json
import os
import subprocess
import sys
import pytest
from quality.native_receipt import read_receipt, compare


def execute(tmp_path, source, *args):
    tmp_path.mkdir(exist_ok=True)
    (tmp_path / 'test_case.py').write_text(source, encoding='utf-8')
    receipt = tmp_path / 'receipt.json'
    env = dict(os.environ, RCAGENT_NATIVE_RECEIPT=str(receipt), PYTHONPATH=str(Path(__file__).resolve().parents[2]))
    proc = subprocess.run([sys.executable, '-m', 'pytest', '-p', 'quality.native_receipt', '-q', *args], cwd=tmp_path, env=env, capture_output=True, text=True)
    return read_receipt(receipt, proc.returncode)


SOURCE = '''import pytest
@pytest.mark.parametrize("value", ["a.b", "a/b"])
def test_parameter(value):
    assert value

def test_state():
    pytest.skip("synthetic")
'''


def test_skip_and_xfail_are_distinct(tmp_path):
    base = execute(tmp_path / 'baseline', SOURCE)
    candidate = execute(tmp_path / 'candidate', SOURCE.replace('pytest.skip', 'pytest.xfail'))
    assert set(base.outcomes) == {'test_case.py::test_parameter[a.b]', 'test_case.py::test_parameter[a/b]', 'test_case.py::test_state'}
    assert base.outcomes['test_case.py::test_state'] != candidate.outcomes['test_case.py::test_state']
    assert compare(base, base, candidate)['outcome_mismatches'] == 1


def test_omitted_failure_and_changed_outcome(tmp_path):
    base = execute(tmp_path / 'baseline', SOURCE)
    selected = execute(tmp_path / 'selected', SOURCE, '-k', 'a.b')
    full = execute(tmp_path / 'full', SOURCE.replace('pytest.skip("synthetic")', 'assert False'))
    counts = compare(base, selected, full)
    assert counts['omitted_failures'] == 1
    assert counts['omitted_changed_outcomes'] == 1
    assert counts['unexpected_selected'] == 0


def test_strict_xpass_and_setup_error(tmp_path):
    run = execute(tmp_path, '''import pytest
@pytest.mark.xfail(strict=True)
def test_xpass():
    pass
@pytest.fixture
def broken():
    raise ValueError("synthetic")
def test_error(broken):
    pass
''')
    assert run.exit_code == 1
    assert ('call', 'strict_xpass') in run.outcomes['test_case.py::test_xpass']
    assert ('setup', 'failed') in run.outcomes['test_case.py::test_error']


def test_malformed_duplicate_and_collection_errors(tmp_path):
    path = tmp_path / 'receipt.json'
    path.write_text(json.dumps({'exit': 0, 'observed': ['a', 'a'], 'selected': ['a'], 'reports': [], 'collection_errors': []}))
    with pytest.raises(ValueError):
        read_receipt(path, 0)
    with pytest.raises(ValueError):
        execute(tmp_path / 'broken', 'def test_invalid(:\n')
