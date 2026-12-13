from __future__ import annotations

import json
from pathlib import Path

import pytest

from adapters.blood_gas_evidence import __main__ as cli
from adapters.blood_gas_evidence.adapter import build_receipt
from adapters.blood_gas_evidence.contracts import BloodGasEvidenceReceipt, Context
from adapters.blood_gas_evidence.document import DocumentExtractionReceipt
from tests.test_blood_gas_evidence import context, extraction


def test_cli_extract_and_validate_preserve_receipt_and_derivative_location(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "synthetic.png"
    configuration = tmp_path / "context.json"
    output = tmp_path / "receipt.json"
    configuration.write_text(json.dumps(context().as_dict()))
    expected = build_receipt(extraction(), context())
    observed: list[Path | None] = []

    def fake_extract(
        path: Path, config: Context, *, evidence_directory: Path | None = None
    ) -> BloodGasEvidenceReceipt:
        assert path == source
        assert config == context()
        observed.append(evidence_directory)
        return expected

    monkeypatch.setattr(cli, "extract_receipt", fake_extract)
    assert (
        cli.main(["extract", str(source), "--context", str(configuration), "--output", str(output)])
        == 0
    )
    assert observed == [output.with_suffix(".evidence")]
    assert json.loads(output.read_text()) == expected
    assert '"confidence": "unverified"' in capsys.readouterr().out
    assert cli.main(["validate", str(output), "--source-sha256", "a" * 64]) == 0
    assert expected["receipt_sha256"] in capsys.readouterr().out
    with pytest.raises(SystemExit) as error:
        cli.main(["extract", str(source), "--context", str(configuration), "--output", str(output)])
    assert error.value.code == 2
    assert json.loads(output.read_text()) == expected
    assert len(observed) == 1


@pytest.mark.parametrize("kind", ["duplicate", "oversized", "real-data", "malformed"])
def test_cli_rejects_bad_context_before_image_access(
    tmp_path: Path, kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    configuration = tmp_path / "context.json"
    encoded = json.dumps(context().as_dict())
    expected = "duplicate JSON object key"
    if kind == "duplicate":
        encoded = encoded.replace(
            '"data_class": "generated_synthetic_only"',
            '"data_class": "private-patient", "data_class": "generated_synthetic_only"',
        )
    elif kind == "oversized":
        encoded = " " * 16_385
        expected = "context exceeds 16 KiB"
    elif kind == "real-data":
        encoded = encoded.replace("generated_synthetic_only", "private-patient")
        expected = "schema violation"
    else:
        encoded = "not JSON"
        expected = "Expecting value"
    configuration.write_text(encoded)
    with pytest.raises(SystemExit) as error:
        cli.main(
            [
                "extract",
                str(tmp_path / "does-not-exist.png"),
                "--context",
                str(configuration),
                "--output",
                str(tmp_path / "output.json"),
            ]
        )
    assert error.value.code == 2
    assert expected in capsys.readouterr().err
    assert not (tmp_path / "output.json").exists()


@pytest.mark.parametrize("provided", ["--source", "--evidence-dir"])
def test_requested_physical_verification_never_falls_back_to_receipt_replay(
    tmp_path: Path, provided: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as error:
        cli.main(["validate", str(tmp_path / "absent.json"), provided, str(tmp_path)])
    assert error.value.code == 2
    assert "requires both --source and --evidence-dir" in capsys.readouterr().err


def test_cli_physical_verification_failure_cannot_emit_a_success_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    receipt = build_receipt(extraction(), context())
    saved = tmp_path / "receipt.json"
    saved.write_text(json.dumps(receipt))

    def reject(
        value: object,
        *,
        source_path: Path,
        evidence_directory: Path,
        expected_source_sha256: str | None = None,
    ) -> BloodGasEvidenceReceipt:
        assert value == receipt
        assert source_path == tmp_path / "original.png"
        assert evidence_directory == tmp_path / "evidence"
        assert expected_source_sha256 == "a" * 64
        raise ValueError("retained processed image digest mismatch")

    monkeypatch.setattr(cli, "verify_evidence_bundle", reject)
    with pytest.raises(SystemExit) as error:
        cli.main(
            [
                "validate",
                str(saved),
                "--source",
                str(tmp_path / "original.png"),
                "--evidence-dir",
                str(tmp_path / "evidence"),
                "--source-sha256",
                "a" * 64,
            ]
        )
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert "digest mismatch" in captured.err
    assert captured.out == ""


def test_cli_explicit_document_selection_and_exclusive_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    configuration = tmp_path / "context.json"
    configuration.write_text(json.dumps(context().as_dict()))
    output = tmp_path / "document.json"
    nested = build_receipt(extraction(), context())
    # A dispatch fixture; actual schema and physical replay are exercised by the
    # document integration tests, including live PDF rendering and OCR.
    selected: DocumentExtractionReceipt = {
        "schema_version": "blood-gas-document-1.0",
        "data_class": "generated_synthetic_only",
        "interpretation_allowed": False,
        "document": {"sha256": "d" * 64, "byte_length": 100, "format": "pdf"},
        "selection": {
            "page_index": 1,
            "render_scale": 2.0,
            "crop_bbox": [20, 30, 1020, 2030],
            "coordinate_system": "rendered_page_pixels_top_left_half_open",
            "authority": "caller_declared",
        },
        "renderer": {
            "wrapper": "blood-gas-page-crop-1.0",
            "pillow": "test",
            "pypdfium2": "test",
            "pdfium": "test",
        },
        "page": {"sha256": "c" * 64, "width": 1500, "height": 2400, "mode": "RGB"},
        "crop": {"sha256": "a" * 64, "width": 1000, "height": 2000, "mode": "RGB"},
        "blood_gas": nested,
        "review_required": True,
        "receipt_sha256": "e" * 64,
    }
    calls: list[str] = []

    def extract_document(
        path: Path,
        config: Context,
        *,
        page_index: int,
        crop_bbox: tuple[int, int, int, int],
        render_scale: float,
        evidence_directory: Path,
    ) -> DocumentExtractionReceipt:
        assert path == tmp_path / "packet.pdf"
        assert config == context()
        assert page_index == 1
        assert crop_bbox == (20, 30, 1020, 2030)
        assert render_scale == 2.0
        assert evidence_directory == output.with_suffix(".evidence")
        calls.append("extract")
        return selected

    def read_document(
        path: Path,
        *,
        source_path: Path,
        evidence_directory: Path,
        expected_document_sha256: str | None = None,
    ) -> DocumentExtractionReceipt:
        assert path == output
        assert source_path == tmp_path / "packet.pdf"
        assert evidence_directory == output.with_suffix(".evidence")
        assert expected_document_sha256 == "d" * 64
        calls.append("verify")
        return selected

    monkeypatch.setattr(cli, "extract_document_receipt", extract_document)
    monkeypatch.setattr(cli, "read_document_receipt", read_document)
    arguments = [
        "extract-document",
        str(tmp_path / "packet.pdf"),
        "--context",
        str(configuration),
        "--output",
        str(output),
        "--page-index",
        "1",
        "--render-scale",
        "2",
        "--crop",
        "20",
        "30",
        "1020",
        "2030",
    ]
    assert cli.main(arguments) == 0
    assert json.loads(output.read_text()) == selected
    assert (
        cli.main(
            [
                "validate-document",
                str(output),
                "--source",
                str(tmp_path / "packet.pdf"),
                "--evidence-dir",
                str(output.with_suffix(".evidence")),
                "--source-sha256",
                "d" * 64,
            ]
        )
        == 0
    )
    assert calls == ["extract", "verify"]
    assert "document_page_crop_and_ocr" in capsys.readouterr().out
    with pytest.raises(SystemExit) as error:
        cli.main(arguments)
    assert error.value.code == 2
    assert "output already exists" in capsys.readouterr().err
    assert calls == ["extract", "verify"]
    assert json.loads(output.read_text()) == selected
