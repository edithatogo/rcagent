"""Synthetic output preservation and optimized-input guards for audit v3."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import audit_original_ms_train_v3 as audit
import pytest


def test_repository_output_is_rejected_before_creation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(audit, "REPOSITORY_ROOT", tmp_path)
    destination = tmp_path / "forbidden"
    with pytest.raises(ValueError, match=r"^audit output must stay outside the repository$"):
        audit.write_audit_outputs(destination, b"inventory", b"context", b"report")
    assert not destination.exists()


def test_existing_directory_and_inventory_bytes_are_preserved(tmp_path: Path) -> None:
    destination = tmp_path / "existing"
    destination.mkdir()
    before = {
        "medec-original-train-derived-inventory.jsonl": b"prior inventory",
        "medec-original-train-context-inventory.jsonl": b"prior context",
        "medec-original-train-complete-audit.json": b"prior receipt",
    }
    for name, payload in before.items():
        (destination / name).write_bytes(payload)
    with pytest.raises(FileExistsError):
        audit.write_audit_outputs(
            destination, b"changed inventory", b"changed context", b"changed report"
        )
    assert {name: (destination / name).read_bytes() for name in before} == before


def test_fresh_output_directory_and_files_are_private(tmp_path: Path) -> None:
    destination = tmp_path / "new"
    audit.write_audit_outputs(destination, b"inventory", b"context", b"report")
    assert destination.stat().st_mode & 0o777 == 0o700
    expected = {
        "medec-original-train-derived-inventory.jsonl": b"inventory",
        "medec-original-train-context-inventory.jsonl": b"context",
        "medec-original-train-complete-audit.json": b"report",
    }
    for name, payload in expected.items():
        path = destination / name
        assert path.read_bytes() == payload
        assert path.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("optimized", [False, True])
@pytest.mark.parametrize("size_delta", [0, 1])
def test_wrong_pinned_bytes_fail_before_output_even_under_optimization(
    tmp_path: Path, optimized: bool, size_delta: int
) -> None:
    source = tmp_path / "source.csv"
    marker = b"SYNTHETIC_PRIVATE_SENTINEL"
    source.write_bytes(marker + b"x" * (4_682_637 + size_delta - len(marker)))
    destination = tmp_path / "must-stay-absent"
    command = [
        sys.executable,
        *(["-O"] if optimized else []),
        str(Path(audit.__file__).resolve()),
        str(source),
        str(destination),
    ]
    result = subprocess.run(command, check=False, capture_output=True, timeout=15)
    assert result.returncode != 0
    assert result.stdout == b""
    assert marker not in result.stderr
    assert b"invalid pinned MEDEC-MS training source" in result.stderr
    assert not destination.exists()


def test_cli_requires_explicit_output_directory(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["audit", "missing-source.csv"])
    with pytest.raises(ValueError, match=r"^invalid pinned MEDEC-MS training source$"):
        audit.main()


def test_output_guard_does_not_create_parent_directories(tmp_path: Path) -> None:
    destination = tmp_path / "missing-parent" / "nested"
    with pytest.raises(FileNotFoundError):
        audit.write_audit_outputs(destination, b"inventory", b"context", b"report")
    assert not destination.parent.exists()
