"""Link exact frozen PDF pages and synthetic CTG receipts without promoting either."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Literal, TypedDict

from tools.json_shapes import require_object

from . import Calibration, digitize_ctg, receipt_bytes
from .compatibility import read_ctg_reference
from .pdf_raster import verify_page_binding


class PdfCtgLineage(TypedDict):
    schema_version: Literal["ctg-pdf-lineage-0.1-draft"]
    validation_scope: Literal["supplied_byte_and_receipt_bindings"]
    pdf_sha256: str
    pdf_receipt_file_sha256: str
    pdf_receipt_sha256: str
    page_index: Literal[0]
    page_png_sha256: str
    ctg_receipt_file_sha256: str
    ctg_receipt_sha256: str
    ctg_status: Literal["accepted_synthetic", "negative_evidence"]
    ctg_reasons: tuple[str, ...]
    calibration_sha256: str | None
    overlay_sha256: str | None
    clinical_interpretation: Literal["disabled"]
    timeline_admission: Literal["blocked"]
    native_runtime_qualified: Literal[False]
    execution_authenticated: Literal[False]
    model_executed: Literal[False]
    receipt_sha256: str


@dataclass(frozen=True)
class PdfCtgResult:
    """Exact child receipt and optional overlay; lineage does not replace either parent."""

    lineage_receipt: PdfCtgLineage
    ctg_receipt_bytes: bytes = field(repr=False)
    overlay_png: bytes | None = field(repr=False)


def _digest(data: bytes) -> str:
    return "sha256:" + sha256(data).hexdigest()


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _verify_page(pdf: object, png: object, page_receipt: object) -> tuple[bytes, bytes, bytes, str]:
    if type(pdf) is not bytes or type(png) is not bytes or type(page_receipt) is not bytes:
        raise ValueError("PDF lineage requires immutable source and page receipt bytes")
    if not 0 < len(page_receipt) <= 16_384:
        raise ValueError("unsupported PDF page receipt size")
    try:
        decoded: object = json.loads(page_receipt.decode("utf-8"), object_pairs_hook=_unique_object)
        receipt_bytes(decoded)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ValueError("invalid PDF page receipt JSON") from exc
    receipt = require_object(decoded, context="PDF page receipt")
    page = require_object(receipt.get("page"), context="PDF page evidence")
    verify_page_binding(pdf, png, receipt, compression=page.get("compression"))
    logical_hash = receipt.get("receipt_sha256")
    if not isinstance(logical_hash, str):
        raise ValueError("PDF receipt identity missing")
    return pdf, png, page_receipt, logical_hash


def _build_verified_lineage(
    pdf: bytes,
    png: bytes,
    page_receipt: bytes,
    page_logical_hash: str,
    ctg_receipt: bytes,
    overlay_png: bytes | None,
) -> PdfCtgLineage:
    reference = read_ctg_reference(ctg_receipt)
    status = reference.receipt_status
    logical_hash = reference.logical_receipt_sha256
    if reference.document_kind != "prototype_receipt" or status is None or logical_hash is None:
        raise ValueError("CTG prototype receipt required")
    decoded: object = json.loads(ctg_receipt.decode("utf-8"))
    child = require_object(decoded, context="CTG receipt")
    source = require_object(child["source"], context="CTG source")
    page_hash = _digest(png)
    if (
        reference.source_sha256 != page_hash
        or source["byte_count"] != len(png)
        or source["media_type"] != "image/png"
    ):
        raise ValueError("CTG source does not match page")
    calibration = require_object(child["calibration"], context="CTG calibration")
    calibration_hash = calibration["calibration_sha256"]
    if calibration_hash is not None and not isinstance(calibration_hash, str):
        raise ValueError("invalid CTG calibration identity")
    overlay_hash: str | None = None
    if overlay_png is not None:
        overlay_hash = _digest(overlay_png)
    if status == "accepted_synthetic":
        overlay = require_object(child["overlay"], context="CTG overlay")
        if overlay_hash is None or overlay["overlay_sha256"] != overlay_hash:
            raise ValueError("CTG overlay bytes do not match receipt")
    elif overlay_png is not None:
        raise ValueError("CTG overlay bytes do not match negative receipt")
    result: PdfCtgLineage = {
        "schema_version": "ctg-pdf-lineage-0.1-draft",
        "validation_scope": "supplied_byte_and_receipt_bindings",
        "pdf_sha256": _digest(pdf),
        "pdf_receipt_file_sha256": _digest(page_receipt),
        "pdf_receipt_sha256": page_logical_hash,
        "page_index": 0,
        "page_png_sha256": page_hash,
        "ctg_receipt_file_sha256": reference.document_sha256,
        "ctg_receipt_sha256": logical_hash,
        "ctg_status": status,
        "ctg_reasons": reference.reasons,
        "calibration_sha256": calibration_hash,
        "overlay_sha256": overlay_hash,
        "clinical_interpretation": "disabled",
        "timeline_admission": "blocked",
        "native_runtime_qualified": False,
        "execution_authenticated": False,
        "model_executed": False,
        "receipt_sha256": "",
    }
    result["receipt_sha256"] = _digest(
        receipt_bytes({key: value for key, value in result.items() if key != "receipt_sha256"})
    )
    return result


def build_pdf_ctg_lineage(
    pdf: object,
    png: object,
    page_receipt: object,
    ctg_receipt: object,
    overlay_png: object,
) -> PdfCtgLineage:
    """Replay supplied byte bindings, not rendering, extraction or clinical correctness."""
    pdf_bytes, page_png, page_document, page_hash = _verify_page(pdf, png, page_receipt)
    if type(ctg_receipt) is not bytes or (
        overlay_png is not None and type(overlay_png) is not bytes
    ):
        raise ValueError("CTG lineage requires immutable receipt and overlay bytes")
    return _build_verified_lineage(
        pdf_bytes, page_png, page_document, page_hash, ctg_receipt, overlay_png
    )


def digitize_bound_pdf_page(
    pdf: object, png: object, page_receipt: object, *, calibration: Calibration | None
) -> PdfCtgResult:
    """Verify frozen page first, then use explicit page-bound calibration unchanged.

    No PDF parsing, scale transfer, clock inference, annotation extraction or model call.
    Invalid page bindings fail before digitisation. Negative CTG results retain their reasons.
    """
    pdf_bytes, page_png, page_document, page_hash = _verify_page(pdf, png, page_receipt)
    child = digitize_ctg(page_png, calibration=calibration, data_class="generated_synthetic")
    child_bytes = receipt_bytes(child.receipt)
    linked = _build_verified_lineage(
        pdf_bytes, page_png, page_document, page_hash, child_bytes, child.overlay_png
    )
    return PdfCtgResult(linked, child_bytes, child.overlay_png)
