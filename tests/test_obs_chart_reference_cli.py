"""Command routing and exclusive output contracts; no native PDF claims."""

from __future__ import annotations

from pathlib import Path
from typing import NoReturn

import pytest

from adapters.obs_chart_evidence import __main__ as cli
from adapters.obs_chart_evidence import sago_reference as reference


class _ContractReceipt:
    """A command-test stub, deliberately distinct from a measured receipt."""

    def to_json(self) -> str:
        return '{"test_double": "command routing only"}\n'


def _arguments(source: Path, output: Path) -> list[str]:
    return [
        "inspect-reference",
        "--pdf",
        str(source),
        "--output",
        str(output),
        "--public-reference",
    ]


def test_reference_cli_requires_explicit_selection_before_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> NoReturn:
        raise AssertionError("reference inspector must not run without explicit selection")

    monkeypatch.setattr(reference, "inspect_sago_reference", forbidden)
    output = tmp_path / "not-created.json"
    args = _arguments(tmp_path / "not-read.pdf", output)
    assert cli.main(args[:-1]) == 2
    assert "--public-reference" in capsys.readouterr().err
    assert not output.exists()


def test_reference_cli_contract_preserves_dispatch_and_existing_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[tuple[Path, bool]] = []

    def command_double(path: Path, *, public_reference: bool = False) -> _ContractReceipt:
        calls.append((path, public_reference))
        return _ContractReceipt()

    monkeypatch.setattr(reference, "inspect_sago_reference", command_double)
    source = tmp_path / "command-test-only.pdf"
    output = tmp_path / "contract.json"
    args = _arguments(source, output)
    assert cli.main(args) == 0
    assert calls == [(source, True)]
    assert output.read_text(encoding="utf-8") == _ContractReceipt().to_json()
    assert capsys.readouterr().out == ""
    output.write_text("existing evidence must survive", encoding="utf-8")
    assert cli.main(args) == 2
    assert output.read_text(encoding="utf-8") == "existing evidence must survive"
    assert "could not" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (reference.ReferenceSourceError("unknown source bytes"), "unknown source bytes"),
        (reference.ReferenceStructureError("grid mismatch"), "grid mismatch"),
        (reference.ReferenceCapabilityError("renderer unavailable"), "renderer unavailable"),
        (ImportError("missing optional module"), "obs-chart-reference extra"),
        (OSError("local read denied"), "could not"),
    ],
)
def test_reference_cli_reports_controlled_errors_without_an_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    error: Exception,
    message: str,
) -> None:
    def failed_inspector(*_args: object, **_kwargs: object) -> NoReturn:
        raise error

    monkeypatch.setattr(reference, "inspect_sago_reference", failed_inspector)
    output = tmp_path / "not-created.json"
    assert cli.main(_arguments(tmp_path / "reference.pdf", output)) == 2
    captured = capsys.readouterr()
    assert message in captured.err
    assert captured.out == ""
    assert not output.exists()


def test_reference_cli_rejects_unknown_bytes_before_optional_import(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> NoReturn:
        raise AssertionError("unadmitted bytes must not reach optional runtime import")

    monkeypatch.setattr(reference.importlib, "import_module", forbidden)
    source = tmp_path / "unknown.pdf"
    source.write_bytes(b"%PDF-unknown synthetic input\n")
    output = tmp_path / "not-created.json"
    assert cli.main(_arguments(source, output)) == 2
    assert "reference" in capsys.readouterr().err
    assert not output.exists()
