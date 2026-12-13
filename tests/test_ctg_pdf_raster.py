"""Source binding and failure controls for the frozen synthetic PDF profile."""

from __future__ import annotations

import json
import platform
from hashlib import sha256
from pathlib import Path

import pytest

from adapters.ctg_evidence import pdf_raster

FIXTURES = Path(__file__).parent / "fixtures/ctg_pdf"
PDF = (FIXTURES / "vector.pdf").read_bytes()


@pytest.mark.parametrize(
    ("data", "index", "compression", "reason"),
    [
        (b"", 0, 6, "invalid_pdf"),
        (b"not PDF", 0, 6, "invalid_pdf"),
        (b"%PDF-1.4\n" + b"x" * 1_000_000, 0, 6, "pdf_size_limit"),
        (PDF + b"changed", 0, 6, "unadmitted_pdf"),
        (PDF, 1, 6, "unsupported_page_index"),
        (PDF, -1, 6, "unsupported_page_index"),
        (PDF, False, 6, "unsupported_page_index"),
        (PDF, 0.0, 6, "unsupported_page_index"),
        (PDF, 0, True, "unsupported_compression"),
        (PDF, 0, 2, "unsupported_compression"),
        (PDF, 0, "6", "unsupported_compression"),
    ],
)
def test_rejects_before_native_import(
    monkeypatch: pytest.MonkeyPatch, data: bytes, index: object, compression: object, reason: str
) -> None:
    def forbidden() -> None:
        raise AssertionError("native runtime reached")

    monkeypatch.setattr(pdf_raster, "_verify_runtime", forbidden)
    result = pdf_raster.render_frozen_page(data, page_index=index, compression=compression)
    assert result.png is None
    assert result.receipt["status"] == "negative_evidence"
    assert result.receipt["reason"] == reason
    assert result.receipt["source_sha256"] == "sha256:" + sha256(data).hexdigest()
    assert result.receipt["source_bytes"] == len(data)
    assert result.receipt["page"] is None
    assert result.receipt["timeline_admission"] == "blocked"


def test_unavailable_runtime_returns_negative_receipt(monkeypatch: pytest.MonkeyPatch) -> None:
    def unavailable() -> None:
        raise ImportError("invented unavailable runtime")

    monkeypatch.setattr(pdf_raster, "_verify_runtime", unavailable)
    result = pdf_raster.render_frozen_page(PDF)
    assert result.png is None
    assert result.receipt["reason"] == "runtime_unavailable_or_mismatch"


@pytest.mark.parametrize("compression", [1, 6])
def test_frozen_page_replay_and_substitution(compression: int) -> None:
    png = (FIXTURES / f"vector-{compression}.png").read_bytes()
    receipt = (FIXTURES / f"vector-{compression}.json").read_bytes()
    parsed: object = json.loads(receipt)
    pdf_raster.verify_page_binding(PDF, png, parsed, compression=compression)
    with pytest.raises(ValueError, match="unadmitted_pdf"):
        pdf_raster.verify_page_binding(PDF + b"changed", png, parsed, compression=compression)
    with pytest.raises(ValueError, match="page identity mismatch"):
        pdf_raster.verify_page_binding(PDF, png + b"changed", parsed, compression=compression)
    changed: object = json.loads(receipt.replace(b'"blocked"', b'"allowed"'))
    with pytest.raises(ValueError, match="receipt binding mismatch"):
        pdf_raster.verify_page_binding(PDF, png, changed, compression=compression)
    other = (FIXTURES / f"vector-{7 - compression}.png").read_bytes()
    with pytest.raises(ValueError, match="page identity mismatch"):
        pdf_raster.verify_page_binding(PDF, other, parsed, compression=compression)


def test_nonbytes_cannot_create_source_identity() -> None:
    with pytest.raises(ValueError, match="PDF must be bytes"):
        pdf_raster.render_frozen_page("not bytes")


def test_platform_mismatch_does_not_render(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(platform, "system", lambda: "unsupported")
    result = pdf_raster.render_frozen_page(PDF)
    assert result.png is None
    assert result.receipt["reason"] == "runtime_unavailable_or_mismatch"


@pytest.mark.parametrize("valid", [True, False])
def test_renderer_output_binding(valid: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    png = (FIXTURES / "vector-6.png").read_bytes()

    def supplied_render(_pdf: bytes, _profile: object, _compression: int) -> bytes:
        return png if valid else png + b"changed"

    # A double exercises the receipt envelope, not native execution or fidelity.
    monkeypatch.setattr(pdf_raster, "_verify_runtime", lambda: None)
    monkeypatch.setattr(pdf_raster, "_render", supplied_render)
    result = pdf_raster.render_frozen_page(PDF)
    if valid:
        assert result.png == png
        pdf_raster.verify_page_binding(PDF, png, result.receipt)
    else:
        assert result.png is None
        assert result.receipt["reason"] == "render_failed_or_identity_mismatch"
        assert result.receipt["page"] is None
    assert result.receipt["execution_authenticated"] is False
    assert result.receipt["native_runtime_qualified"] is False
