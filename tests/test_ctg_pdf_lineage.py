"""Exercise real synthetic PNG extraction and replay separate PDF/CTG identities."""

from __future__ import annotations

import json
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import pytest

from adapters.ctg_evidence import Calibration, receipt_bytes
from adapters.ctg_evidence import pdf_ctg_lineage as lineage
from tools.json_shapes import JsonObject, require_object

FIXTURES = Path(__file__).parent / "fixtures/ctg_pdf"
PDF = (FIXTURES / "vector.pdf").read_bytes()
PNG_1 = (FIXTURES / "vector-1.png").read_bytes()
PNG_6 = (FIXTURES / "vector-6.png").read_bytes()
PAGE_1 = (FIXTURES / "vector-1.json").read_bytes()
PAGE_6 = (FIXTURES / "vector-6.json").read_bytes()


def digest(data: bytes) -> str:
    return "sha256:" + sha256(data).hexdigest()


def obj(data: bytes) -> JsonObject:
    return require_object(json.loads(data), context="test receipt")


def calibration(png: bytes) -> Calibration:
    # Independently declared synthetic scales; the PDF canvas is not physical paper.
    return Calibration(
        source_sha256=digest(png),
        paper_speed_cm_min=1.0,
        pixels_per_cm=60.0,
        fhr_min_bpm=30.0,
        fhr_max_bpm=240.0,
        x_start=15.0,
        x_end=105.0,
        fhr_top=10.0,
        fhr_bottom=45.0,
        toco_top=60.0,
        toco_bottom=90.0,
        confidence=1.0,
        axes_visible=True,
        evidence_ref="synthetic-vector-axis-v1",
    )


@pytest.fixture(scope="module")
def extracted() -> lineage.PdfCtgResult:
    return lineage.digitize_bound_pdf_page(PDF, PNG_6, PAGE_6, calibration=calibration(PNG_6))


def test_bound_page_uses_existing_digitiser_and_preserves_receipt_bytes(
    extracted: lineage.PdfCtgResult,
) -> None:
    child = obj(extracted.ctg_receipt_bytes)
    record = extracted.lineage_receipt
    assert child["status"] == record["ctg_status"] == "accepted_synthetic"
    assert record["pdf_sha256"] == digest(PDF)
    assert record["pdf_receipt_file_sha256"] == digest(PAGE_6)
    assert record["pdf_receipt_sha256"] == obj(PAGE_6)["receipt_sha256"]
    assert record["page_png_sha256"] == digest(PNG_6)
    assert record["ctg_receipt_file_sha256"] == digest(extracted.ctg_receipt_bytes)
    assert record["ctg_receipt_sha256"] == child["receipt_sha256"]
    calibration_evidence = require_object(child["calibration"], context="calibration")
    assert record["calibration_sha256"] == calibration_evidence["calibration_sha256"]
    assert extracted.overlay_png is not None
    assert record["overlay_sha256"] == digest(extracted.overlay_png)
    assert require_object(child["source"], context="source")["source_sha256"] == digest(PNG_6)
    assert require_object(child["model"], context="model")["status"] == "not_run"
    assert require_object(child["timing"], context="timing")["start_utc"] is None
    assert record["clinical_interpretation"] == "disabled"
    assert record["timeline_admission"] == "blocked"
    assert record["native_runtime_qualified"] is False
    assert record["execution_authenticated"] is False
    assert record == lineage.build_pdf_ctg_lineage(
        PDF, PNG_6, PAGE_6, extracted.ctg_receipt_bytes, extracted.overlay_png
    )
    body = {key: value for key, value in record.items() if key != "receipt_sha256"}
    assert record["receipt_sha256"] == digest(receipt_bytes(body))


def test_reencoding_requires_explicit_page_calibration(extracted: lineage.PdfCtgResult) -> None:
    # The frozen PNGs encode the same RGB pixels but are different source bytes.
    assert PNG_1 != PNG_6
    rejected = lineage.digitize_bound_pdf_page(PDF, PNG_1, PAGE_1, calibration=calibration(PNG_6))
    assert rejected.lineage_receipt["ctg_status"] == "negative_evidence"
    assert rejected.lineage_receipt["ctg_reasons"] == ("calibration_source_mismatch",)
    assert rejected.overlay_png is None
    assert rejected.lineage_receipt["calibration_sha256"] is None
    with pytest.raises(ValueError, match="CTG source does not match page"):
        lineage.build_pdf_ctg_lineage(
            PDF, PNG_1, PAGE_1, extracted.ctg_receipt_bytes, extracted.overlay_png
        )
    fresh = lineage.digitize_bound_pdf_page(PDF, PNG_1, PAGE_1, calibration=calibration(PNG_1))
    assert fresh.lineage_receipt["ctg_status"] == "accepted_synthetic"
    assert obj(fresh.ctg_receipt_bytes)["waveform"] == obj(extracted.ctg_receipt_bytes)["waveform"]
    first, second = extracted.lineage_receipt, fresh.lineage_receipt
    assert second["calibration_sha256"] != first["calibration_sha256"]
    assert second["ctg_receipt_sha256"] != first["ctg_receipt_sha256"]


@pytest.mark.parametrize("failure", ["missing", "outside", "low_confidence"])
def test_failed_calibration_retains_negative_child_without_overlay(failure: str) -> None:
    declared: Calibration | None = calibration(PNG_6)
    if failure == "missing":
        declared = None
        expected = "calibration_missing"
    elif failure == "outside":
        declared = replace(declared, x_end=200.0)
        expected = "calibration_outside_scan"
    else:
        declared = replace(declared, confidence=0.5)
        expected = "insufficient_calibration_confidence"
    result = lineage.digitize_bound_pdf_page(PDF, PNG_6, PAGE_6, calibration=declared)
    assert result.lineage_receipt["ctg_status"] == "negative_evidence"
    assert result.lineage_receipt["ctg_reasons"] == (expected,)
    assert result.overlay_png is None
    assert result.lineage_receipt["overlay_sha256"] is None
    assert obj(result.ctg_receipt_bytes)["waveform"] is None
    assert result.lineage_receipt == lineage.build_pdf_ctg_lineage(
        PDF, PNG_6, PAGE_6, result.ctg_receipt_bytes, None
    )


@pytest.mark.parametrize(
    ("pdf", "png", "page", "message"),
    [
        (PDF + b"changed", PNG_6, PAGE_6, "unadmitted_pdf"),
        (PDF, PNG_6 + b"changed", PAGE_6, "page identity mismatch"),
        (PDF, PNG_1, PAGE_6, "page identity mismatch"),
        (PDF, PNG_6, PAGE_6.replace(b'"blocked"', b'"allowed"'), "receipt binding mismatch"),
        (PDF, PNG_6, b'{"page":null,"page":null}', "invalid PDF page receipt JSON"),
        (PDF, PNG_6, b"\xff", "invalid PDF page receipt JSON"),
        (PDF, PNG_6, b" " * 16_385, "PDF page receipt size"),
        (PDF, PNG_6, b'{"page":null}', "PDF page evidence"),
    ],
)
def test_invalid_page_evidence_never_invokes_digitisation(
    monkeypatch: pytest.MonkeyPatch, pdf: bytes, png: bytes, page: bytes, message: str
) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("digitiser called before page verification")

    monkeypatch.setattr(lineage, "digitize_ctg", forbidden)
    with pytest.raises(ValueError, match=message):
        lineage.digitize_bound_pdf_page(pdf, png, page, calibration=None)


@pytest.mark.parametrize("fault", ["missing", "changed"])
def test_overlay_requires_actual_matching_bytes(
    extracted: lineage.PdfCtgResult, fault: str
) -> None:
    assert extracted.overlay_png is not None
    overlay = None if fault == "missing" else extracted.overlay_png + b"changed"
    with pytest.raises(ValueError, match="CTG overlay bytes do not match"):
        lineage.build_pdf_ctg_lineage(PDF, PNG_6, PAGE_6, extracted.ctg_receipt_bytes, overlay)


def test_negative_child_cannot_gain_an_overlay() -> None:
    result = lineage.digitize_bound_pdf_page(PDF, PNG_6, PAGE_6, calibration=None)
    with pytest.raises(ValueError, match="CTG overlay bytes do not match"):
        lineage.build_pdf_ctg_lineage(PDF, PNG_6, PAGE_6, result.ctg_receipt_bytes, b"invented")


def test_rehashed_wrong_source_length_is_not_admitted(extracted: lineage.PdfCtgResult) -> None:
    raw = obj(extracted.ctg_receipt_bytes)
    source = require_object(raw["source"], context="source")
    source["byte_count"] = len(PNG_6) + 1
    body = {k: v for k, v in raw.items() if k != "receipt_sha256"}
    raw["receipt_sha256"] = digest(receipt_bytes(body))
    with pytest.raises(ValueError, match="CTG source does not match page"):
        lineage.build_pdf_ctg_lineage(PDF, PNG_6, PAGE_6, receipt_bytes(raw), extracted.overlay_png)


def test_rehashed_promoted_model_claim_is_rejected(extracted: lineage.PdfCtgResult) -> None:
    raw = obj(extracted.ctg_receipt_bytes)
    require_object(raw["model"], context="model")["status"] = "run"
    body = {k: v for k, v in raw.items() if k != "receipt_sha256"}
    raw["receipt_sha256"] = digest(receipt_bytes(body))
    with pytest.raises(ValueError, match="model evidence must remain unrun"):
        lineage.build_pdf_ctg_lineage(PDF, PNG_6, PAGE_6, receipt_bytes(raw), extracted.overlay_png)


def test_whitespace_changes_file_not_logical_identity(extracted: lineage.PdfCtgResult) -> None:
    other_page = PAGE_6 + b"\n"
    other_child = extracted.ctg_receipt_bytes + b"\n"
    rebuilt = lineage.build_pdf_ctg_lineage(
        PDF, PNG_6, other_page, other_child, extracted.overlay_png
    )
    original = extracted.lineage_receipt
    assert rebuilt["pdf_receipt_sha256"] == original["pdf_receipt_sha256"]
    assert rebuilt["ctg_receipt_sha256"] == original["ctg_receipt_sha256"]
    assert rebuilt["pdf_receipt_file_sha256"] == digest(other_page)
    assert rebuilt["ctg_receipt_file_sha256"] == digest(other_child)
    assert rebuilt["receipt_sha256"] != original["receipt_sha256"]


@pytest.mark.parametrize("index", [0, 1, 2, 3, 4])
def test_mutable_parent_or_child_bytes_are_rejected(
    extracted: lineage.PdfCtgResult, index: int
) -> None:
    assert extracted.overlay_png is not None
    originals = (PDF, PNG_6, PAGE_6, extracted.ctg_receipt_bytes, extracted.overlay_png)
    supplied: list[object] = list(originals)
    supplied[index] = bytearray(originals[index])
    with pytest.raises(ValueError, match="requires immutable"):
        lineage.build_pdf_ctg_lineage(
            supplied[0], supplied[1], supplied[2], supplied[3], supplied[4]
        )
