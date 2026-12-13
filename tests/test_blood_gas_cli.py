from __future__ import annotations

import json
from pathlib import Path

import pytest

from adapters.blood_gas_evidence import __main__ as cli
from adapters.blood_gas_evidence.adapter import build_receipt
from adapters.blood_gas_evidence.contracts import BloodGasEvidenceReceipt, Context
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
