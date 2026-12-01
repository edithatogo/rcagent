"""Exercise the archived replay setup-to-metadata handoff without external execution."""

from __future__ import annotations

import importlib.util
import io
import json
import runpy
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
from types import FunctionType, ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest

from tests.prospective_fixture_types import mapping

BUNDLE = Path(__file__).parents[1] / "evaluation/results/granite-docling-500m-20261202"


def _load_script(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_fresh_replay_setup_allows_frozen_downloader_metadata_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    replay = tmp_path / "fresh-replay"
    replay.mkdir()
    for name in ("replay_setup.py", "setup_env.py", "download_model.py", "requirements.lock"):
        shutil.copyfile(BUNDLE / name, replay / name)
    interpreter = tmp_path / "python3.12"
    interpreter.touch()
    uv = str(tmp_path / "uv")
    version = Mock(return_value="3.12.16\n")
    process = Mock(return_value=subprocess.CompletedProcess([], 0))
    monkeypatch.setattr(shutil, "which", Mock(return_value=uv))
    monkeypatch.setattr(shutil, "disk_usage", Mock(return_value=SimpleNamespace(free=8 * 1024**3)))
    monkeypatch.setattr(subprocess, "check_output", version)
    monkeypatch.setattr(subprocess, "run", process)
    setup = _load_script("setup_env", replay / "setup_env.py")
    monkeypatch.setitem(sys.modules, "setup_env", setup)
    monkeypatch.setattr(sys, "argv", ["replay_setup.py", "--python", str(interpreter)])
    assert not (replay / "source-review").exists()

    runpy.run_path(str(replay / "replay_setup.py"), run_name="__main__")

    version.assert_called_once_with(
        [str(interpreter.resolve()), "-c", "import platform; print(platform.python_version())"],
        text=True,
        timeout=10,
    )
    assert process.call_count == 2
    assert process.call_args_list[0].args[0] == [
        uv,
        "venv",
        "--python",
        str(interpreter.resolve()),
        ".venv",
    ]
    assert process.call_args_list[1].args[0] == [
        uv,
        "pip",
        "sync",
        "--python",
        str(replay / ".venv/bin/python"),
        "--require-hashes",
        "--no-cache",
        "requirements.lock",
    ]
    receipt = mapping(json.loads((replay / "receipts/setup.json").read_text()))
    assert receipt["failure"] is None
    assert receipt["model_executed"] is False
    assert (replay / "logs/replay-venv.log").is_file()
    assert (replay / "logs/replay-install.log").is_file()

    metadata: dict[str, object] = {
        "id": "ibm-granite/granite-docling-v2-500m",
        "sha": "54ee27705cf09546fe711a6641a30fc65db52bf9",
        "gated": False,
        "siblings": [],
    }
    raw = json.dumps(metadata).encode()
    response = Mock(return_value=io.BytesIO(raw))
    monkeypatch.setattr(urllib.request, "urlopen", response)
    downloader = _load_script("granite_replay_downloader", replay / "download_model.py")
    get_metadata: object = vars(downloader)["get_metadata"]
    assert isinstance(get_metadata, FunctionType)
    observed: object = get_metadata()

    assert observed == metadata
    response.assert_called_once_with(
        "https://huggingface.co/api/models/ibm-granite/granite-docling-v2-500m/"
        "revision/54ee27705cf09546fe711a6641a30fc65db52bf9?blobs=true",
        timeout=30,
    )
    assert (replay / "source-review/model-api.json").read_bytes() == raw
    assert not list((replay / "model").iterdir())
    assert not (replay / ".venv").exists()
