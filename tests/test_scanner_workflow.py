"""Exercise the scanner workflow's interpreter and virtual-environment guards."""

from __future__ import annotations

import platform
import sys
from pathlib import Path

import pytest
import yaml

from tools.json_shapes import JsonObject, object_rows, require_object

WORKFLOW = Path(__file__).parents[1] / ".github/workflows/opengrep-sast.yml"
ENVIRONMENT_STEP = "Create a fresh verified scanner environment"


def _scanner_steps() -> list[JsonObject]:
    raw = WORKFLOW.read_text(encoding="utf-8")
    # Quote the Actions trigger key for YAML 1.1 readers.
    value: object = yaml.safe_load(raw.replace("\non:\n", "\n'on':\n", 1))
    workflow = require_object(value, context="workflow")
    jobs = require_object(workflow["jobs"], context="jobs")
    job = require_object(jobs["qodana-full-source"], context="scanner job")
    return object_rows(job["steps"])


def _environment_check() -> str:
    step = next(step for step in _scanner_steps() if step.get("name") == ENVIRONMENT_STEP)
    script = step["run"]
    assert isinstance(script, str)
    _, marker, body = script.partition(".venv/bin/python -I - <<'PYTHON'\n")
    assert marker
    source, marker, _ = body.partition("\nPYTHON\n")
    assert marker
    return source


def test_scanner_environment_uses_the_selected_python_version() -> None:
    steps = _scanner_steps()
    setup = next(step for step in steps if step.get("id") == "scanner-python")
    action = setup["uses"]
    assert isinstance(action, str)
    assert action.startswith("actions/setup-python@")
    verification = next(step for step in steps if step.get("name") == ENVIRONMENT_STEP)
    assert verification["env"] == {
        "SCANNER_PYTHON_VERSION": "${{ steps.scanner-python.outputs.python-version }}"
    }


@pytest.mark.parametrize(
    (
        "actual_version",
        "expected_version",
        "implementation",
        "isolated",
        "prefix_name",
        "expected_error",
    ),
    [
        ("3.15.2", "3.15.2", "CPython", True, ".venv", None),
        ("3.15.3", "3.15.3", "CPython", True, ".venv", None),
        ("3.15.4", "3.15.4", "CPython", True, ".venv", None),
        ("3.15.3", "3.15.2", "CPython", True, ".venv", "Expected CPython"),
        ("3.15.2", "3.15.3", "CPython", True, ".venv", "Expected CPython"),
        ("3.15.3", "", "CPython", True, ".venv", "Expected CPython"),
        ("3.15.3", "3.15.3", "PyPy", True, ".venv", "Expected CPython"),
        (
            "3.15.3",
            "3.15.3",
            "CPython",
            False,
            ".venv",
            "Expected the repository scanner environment",
        ),
        (
            "3.15.3",
            "3.15.3",
            "CPython",
            True,
            "different-venv",
            "Expected the repository scanner environment",
        ),
    ],
)
def test_scanner_interpreter_guard(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    actual_version: str,
    expected_version: str,
    implementation: str,
    isolated: bool,
    prefix_name: str,
    expected_error: str | None,
) -> None:
    source = _environment_check()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SCANNER_PYTHON_VERSION", expected_version)
    monkeypatch.setattr(platform, "python_version", lambda: actual_version)
    monkeypatch.setattr(platform, "python_implementation", lambda: implementation)
    prefix = str(tmp_path / prefix_name)
    monkeypatch.setattr(sys, "prefix", prefix)
    monkeypatch.setattr(sys, "base_prefix", str(tmp_path / "base") if isolated else prefix)
    if expected_error is None:
        exec(source, {})
    else:
        with pytest.raises(SystemExit, match=expected_error):
            exec(source, {})
