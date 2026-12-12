"""The CLI is a bounded synthetic-only path through the actual adapter."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adapters.spirometry_evidence.__main__ import main
from adapters.spirometry_evidence.configuration import parse_layout, parse_ocr, read_configuration
from adapters.spirometry_evidence.serialization import canonical_json, json_value
from tests.fixtures.synthetic_spirometry import generate_report, report_layout


def test_layout_round_trip_retains_all_template_declarations() -> None:
    layout = report_layout()
    assert parse_layout(json_value(layout)) == layout


@pytest.mark.parametrize("value", [None, [], {}, {"version": "v1", "traces": [], "unexpected": 1}])
def test_configuration_requires_known_fields(value: object) -> None:
    with pytest.raises(ValueError, match="configuration"):
        parse_layout(value)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("page_index", True),
        ("render_scale", "one"),
        ("version", 1),
        ("traces", {}),
        ("tables", False),
    ],
)
def test_wrong_json_types_cannot_be_coerced_into_layout(field: str, value: object) -> None:
    document: object = json.loads(canonical_json(report_layout()))
    from tools.json_shapes import require_object

    data = require_object(document, context="layout")
    data[field] = value
    with pytest.raises(ValueError, match="configuration"):
        parse_layout(data)


def test_duplicate_or_oversized_configuration_fails(tmp_path: Path) -> None:
    path = tmp_path / "configuration.json"
    path.write_text('{"version":"one","version":"two"}', encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate fields"):
        read_configuration(path)
    path.write_bytes(b" " * 200001)
    with pytest.raises(ValueError, match="byte bound"):
        read_configuration(path)


def test_native_pdf_cli_writes_exact_receipt_and_refuses_overwrite(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fixture = generate_report(tmp_path)
    layout = tmp_path / "layout.json"
    layout.write_text(canonical_json(fixture.layout), encoding="utf-8")
    output = tmp_path / "receipt.json"
    args = [
        "--input",
        str(fixture.pdf_path),
        "--layout",
        str(layout),
        "--age-years",
        "40",
        "--generated-synthetic",
        "--output",
        str(output),
    ]
    assert main(args) == 0
    assert '"clinical_qualification": "none"' in capsys.readouterr().out
    original = output.read_bytes()
    assert b'"printed_values":' in original
    assert main(args) == 2
    assert output.read_bytes() == original
    stdout = capsys.readouterr().out
    assert str(tmp_path) not in stdout
    assert "not_completed" in stdout


def test_cli_requires_explicit_synthetic_declaration() -> None:
    with pytest.raises(SystemExit) as raised:
        main(
            [
                "--input",
                "input.pdf",
                "--layout",
                "layout.json",
                "--age-years",
                "40",
                "--output",
                "output.json",
            ]
        )
    assert raised.value.code == 2


def test_ocr_configuration_is_pinned_and_keeps_paths_out_of_identity(tmp_path: Path) -> None:
    ocr = parse_ocr(
        {
            "executable": str(tmp_path / "tesseract"),
            "expected_sha256": "a" * 64,
            "traineddata_directory": str(tmp_path),
            "traineddata_sha256": "b" * 64,
            "engine_version": "synthetic-1",
        }
    )
    assert ocr.identity.artifact_sha256 == "a" * 64
    assert ocr.identity.traineddata_sha256 == "b" * 64
    assert str(tmp_path) not in canonical_json(ocr.identity)
