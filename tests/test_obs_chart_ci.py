"""The Linux gate must execute native OCR instead of accepting capability skips."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from tools.json_shapes import JsonObject, object_rows, require_object

WORKFLOW = Path(__file__).parents[1] / ".github/workflows/quality.yml"
INSTALL_STEP = "Install native observation-chart OCR on Linux"
REQUIRE_STEP = "Require native observation-chart OCR on Linux"


def _steps() -> list[JsonObject]:
    source = WORKFLOW.read_text(encoding="utf-8")
    jobs = require_object(yaml.safe_load(source.split("\njobs:\n", 1)[1]), context="jobs")
    validation = require_object(jobs["validate"], context="validation job")
    return object_rows(validation["steps"])


def _step(name: str) -> JsonObject:
    matches = [step for step in _steps() if step.get("name") == name]
    assert len(matches) == 1, name
    return matches[0]


def _preflight_source() -> str:
    command = _step(REQUIRE_STEP)["run"]
    assert isinstance(command, str)
    prefix = "uv run --no-sync python - <<'PY'\n"
    suffix = "PY\n"
    assert command.startswith(prefix)
    assert command.endswith(suffix)
    return command[len(prefix) : -len(suffix)]


def test_linux_native_ocr_is_mandatory_before_the_unchanged_full_gate() -> None:
    install = _step(INSTALL_STEP)
    preflight = _step(REQUIRE_STEP)
    for step in (install, preflight):
        assert step["if"] == "runner.os == 'Linux'"
        assert "continue-on-error" not in step
    assert preflight["shell"] == "bash"
    install_command = install["run"]
    assert isinstance(install_command, str)
    assert "tesseract-ocr" in install_command.split()
    assert "tesseract-ocr-eng" in install_command.split()
    gate = _step("Run deterministic strict repository gate")
    assert "if" not in gate
    assert "continue-on-error" not in gate
    assert gate["run"] == (
        "uv run --no-sync python -m tools.full_validation "
        "${{ runner.os == 'Windows' && '--defer-coverage-floor' || '' }}"
    )
    steps = _steps()
    assert (
        steps.index(_step("Install locked validation dependencies"))
        < steps.index(install)
        < steps.index(preflight)
        < steps.index(gate)
    )


@pytest.mark.parametrize("scenario", ["missing", "missing_english", "exit", "timeout", "ready"])
def test_native_preflight_rejects_unavailable_or_unusable_ocr(
    scenario: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[list[str]] = []

    def locate(executable: str) -> str | None:
        assert executable == "tesseract"
        return None if scenario == "missing" else "/invented/tesseract"

    def run(
        argv: list[str], *, check: bool, capture_output: bool, text: bool, timeout: int
    ) -> subprocess.CompletedProcess[str]:
        assert check
        assert capture_output
        assert text
        assert timeout == 10
        calls.append(argv)
        if scenario == "exit":
            raise subprocess.CalledProcessError(1, argv)
        if scenario == "timeout":
            raise subprocess.TimeoutExpired(argv, timeout)
        output = (
            "tesseract 5.5.0\n"
            if argv[1] == "--version"
            else "List of available languages (1):\n"
            + ("fra\n" if scenario == "missing_english" else "eng\n")
        )
        return subprocess.CompletedProcess(argv, 0, stdout=output, stderr="")

    monkeypatch.setattr(shutil, "which", locate)
    monkeypatch.setattr(subprocess, "run", run)
    # Execute the exact repository-owned workflow preflight, with process calls
    # intercepted. A changed script must still fail for unusable native OCR.
    source = compile(_preflight_source(), str(WORKFLOW), "exec")
    namespace: dict[str, object] = {}
    if scenario == "missing":
        with pytest.raises(SystemExit, match="requires local Tesseract"):
            exec(source, namespace)
        assert calls == []
    elif scenario == "missing_english":
        with pytest.raises(SystemExit, match="requires English traineddata"):
            exec(source, namespace)
    elif scenario == "exit":
        with pytest.raises(subprocess.CalledProcessError):
            exec(source, namespace)
    elif scenario == "timeout":
        with pytest.raises(subprocess.TimeoutExpired):
            exec(source, namespace)
    else:
        exec(source, namespace)
        assert calls == [
            ["/invented/tesseract", "--version"],
            ["/invented/tesseract", "--list-langs"],
        ]
        output = capsys.readouterr().out
        assert "tesseract 5.5.0" in output
        assert "eng" in output.splitlines()
