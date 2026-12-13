from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import NoReturn

import pytest

from adapters.blood_gas_evidence import __main__ as cli
from adapters.blood_gas_evidence import imaging
from adapters.blood_gas_evidence.adapter import read_receipt
from adapters.blood_gas_evidence.clock_review import (
    ClockReviewReceipt,
    build_clock_review,
    read_clock_review,
)
from adapters.blood_gas_evidence.contracts import strict_json_loads
from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, require_object

_RETAINED = (
    Path(__file__).resolve().parents[1] / "evaluation/blood-gas/thermal-development-v1/run-20261213"
)
_PARENT = _RETAINED / "clean/receipt.json"


@pytest.fixture(autouse=True)
def _no_ocr(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> NoReturn:
        raise AssertionError("clock-review CLI must not execute OCR")

    monkeypatch.setattr(imaging, "run_ocr_process", forbidden)


def _summary(text: str) -> JsonObject:
    return require_object(strict_json_loads(text), context="CLI summary")


def _review_file(tmp_path: Path) -> Path:
    review = build_clock_review(read_receipt(_PARENT))
    path = tmp_path / "review.json"
    path.write_text(json.dumps(review), encoding="utf-8")
    return path


def test_review_clock_roundtrip_preserves_parent_and_reports_receipt_only(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    original = _PARENT.read_bytes()
    output = tmp_path / "review.json"
    assert cli.main(["review-clock", str(_PARENT), "--output", str(output)]) == 0
    review = read_clock_review(output)
    parent = read_receipt(_PARENT)
    summary = _summary(capsys.readouterr().out)
    assert review["blood_gas"] == parent
    assert _PARENT.read_bytes() == original
    assert review["assessment"]["analyzer_clock"]["status"] == "resolved"
    assert review["timeline"]["status"] == "withheld"
    assert summary["receipt_sha256"] == review["receipt_sha256"]
    assert summary["parent_receipt_sha256"] == parent["receipt_sha256"]
    assert summary["proposal_status"] == "proposed"
    assert summary["comparison_basis"] == "normalised_candidate"
    assert summary["verification"] == "receipt_only"
    assert summary["review_required"] is True
    assert summary["confidence"] == parent["confidence"]
    source_digest = parent["source"]["source_sha256"]
    assert isinstance(source_digest, str)
    assert (
        cli.main(
            [
                "validate-clock-review",
                str(output),
                "--source-sha256",
                source_digest,
                "--parent-receipt-sha256",
                parent["receipt_sha256"],
            ]
        )
        == 0
    )
    assert _summary(capsys.readouterr().out) == summary


@pytest.mark.parametrize("kind", ["file", "directory"])
def test_review_clock_existing_output_is_rejected_before_parent_access(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], kind: str
) -> None:
    output = tmp_path / "existing"
    if kind == "file":
        output.write_bytes(b"preserved output")
    else:
        output.mkdir()
    with pytest.raises(SystemExit) as error:
        cli.main(["review-clock", str(tmp_path / "absent-parent.json"), "--output", str(output)])
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert "output already exists" in captured.err
    assert captured.out == ""
    if kind == "file":
        assert output.read_bytes() == b"preserved output"
    else:
        assert list(output.iterdir()) == []


def test_review_clock_exclusive_write_preserves_a_destination_created_during_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "review.json"

    def raced_build(value: object) -> ClockReviewReceipt:
        result = build_clock_review(value)
        output.write_bytes(b"concurrent writer")
        return result

    monkeypatch.setattr(cli, "build_clock_review", raced_build)
    with pytest.raises(SystemExit) as error:
        cli.main(["review-clock", str(_PARENT), "--output", str(output)])
    assert error.value.code == 2
    assert output.read_bytes() == b"concurrent writer"
    captured = capsys.readouterr()
    assert "File exists" in captured.err
    assert captured.out == ""


@pytest.mark.parametrize("provided", ["--source", "--evidence-dir"])
def test_clock_review_physical_arguments_must_be_paired_before_reading(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], provided: str
) -> None:
    with pytest.raises(SystemExit) as error:
        cli.main(["validate-clock-review", str(tmp_path / "absent.json"), provided, str(tmp_path)])
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert "requires both --source and --evidence-dir" in captured.err
    assert captured.out == ""


@pytest.mark.parametrize("option", ["--source-sha256", "--parent-receipt-sha256"])
def test_clock_review_external_digest_mismatch_cannot_emit_success(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], option: str
) -> None:
    review = _review_file(tmp_path)
    with pytest.raises(SystemExit) as error:
        cli.main(["validate-clock-review", str(review), option, "f" * 64])
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert "differs from independently retained" in captured.err
    assert captured.out == ""


def test_clock_review_semantic_tamper_fails_after_rehashing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _review_file(tmp_path)
    value = require_object(strict_json_loads(path.read_bytes()), context="clock-review fixture")
    proposal = require_object(value["normalisation"], context="normalisation fixture")
    proposal["candidate_timestamp"] = "2026-01-15T12:00:00+10:00"
    body = {key: entry for key, entry in value.items() if key != "receipt_sha256"}
    value["receipt_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    path.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        cli.main(["validate-clock-review", str(path)])
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert "clock review differs from deterministic source replay" in captured.err
    assert captured.out == ""


def test_review_clock_rejects_duplicate_parent_keys_without_creating_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    parent = tmp_path / "parent.json"
    parent.write_text('{"receipt_sha256":"a","receipt_sha256":"b"}', encoding="utf-8")
    output = tmp_path / "review.json"
    with pytest.raises(SystemExit) as error:
        cli.main(["review-clock", str(parent), "--output", str(output)])
    assert error.value.code == 2
    assert not output.exists()
    captured = capsys.readouterr()
    assert "duplicate JSON object key" in captured.err
    assert captured.out == ""


def test_review_clock_requires_a_regular_parent_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "review.json"
    with pytest.raises(SystemExit) as error:
        cli.main(["review-clock", str(tmp_path), "--output", str(output)])
    assert error.value.code == 2
    assert not output.exists()
    captured = capsys.readouterr()
    assert "parent receipt must be an existing regular file" in captured.err
    assert captured.out == ""


def test_clock_review_physical_verification_uses_retained_source_and_sidecars(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _review_file(tmp_path)
    original = path.read_bytes()
    assert (
        cli.main(
            [
                "validate-clock-review",
                str(path),
                "--source",
                str(_RETAINED / "clean/source.png"),
                "--evidence-dir",
                str(_RETAINED / "clean/evidence"),
            ]
        )
        == 0
    )
    summary = _summary(capsys.readouterr().out)
    assert summary["verification"] == "physical_bundle"
    assert summary["timeline_status"] == "withheld"
    assert summary["review_required"] is True
    assert path.read_bytes() == original


def test_clock_review_physical_source_mismatch_cannot_emit_success(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _review_file(tmp_path)
    with pytest.raises(SystemExit) as error:
        cli.main(
            [
                "validate-clock-review",
                str(path),
                "--source",
                str(_RETAINED / "faded/source.png"),
                "--evidence-dir",
                str(_RETAINED / "clean/evidence"),
            ]
        )
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert "source image bytes differ from the recorded digest" in captured.err
    assert captured.out == ""
