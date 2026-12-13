"""Source-bound receipts and deterministic semantic replay for synthetic slips."""

from __future__ import annotations

import hashlib
from pathlib import Path

from adapters.blood_gas_evidence.clocks import clock_check
from adapters.blood_gas_evidence.consistency import consistency_checks
from adapters.blood_gas_evidence.contracts import (
    BloodGasEvidenceReceipt,
    Context,
    number,
    strict_json_loads,
    validate_shape,
)
from adapters.blood_gas_evidence.imaging import ImageExtraction, OCRLine, extract_image
from adapters.blood_gas_evidence.parsing import parse_lines
from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, is_array, require_object


def _source(extraction: ImageExtraction) -> JsonObject:
    return {
        "source_sha256": extraction.source_sha256,
        "processed_sha256": extraction.processed_sha256,
        "transcript_sha256": extraction.transcript_sha256,
        "tsv_sha256": extraction.tsv_sha256 or None,
        "width": extraction.width,
        "height": extraction.height,
        "source_width": extraction.source_width,
        "source_height": extraction.source_height,
        "rotation_degrees": float(extraction.rotation_degrees),
        "engine_version": extraction.engine_version,
        "preprocessing_version": extraction.preprocessing_version,
        "ocr_configuration": extraction.ocr_configuration,
        "coordinate_system": "processed_image_pixels",
        "text_coordinate_system": "unicode_codepoints",
        "simulation": extraction.simulation,
        "parent_transcript_sha256": extraction.parent_transcript_sha256,
        "lines": [
            {"text": line.text, "confidence": float(line.confidence), "bbox": list(line.bbox)}
            for line in extraction.lines
        ],
    }


def build_receipt(extraction: ImageExtraction, context: Context) -> BloodGasEvidenceReceipt:
    """Checks may withhold candidates; none can promote them to verified numbers."""
    context.validate()
    source = _source(extraction)
    validate_shape(source, "Source")
    slip = parse_lines(extraction.lines, context)
    checks = consistency_checks(slip, context)
    alert, timeline = clock_check(slip, context)
    receipt: BloodGasEvidenceReceipt = {
        "schema_version": "blood-gas-1.0",
        "data_class": "generated_synthetic_only",
        "interpretation_allowed": False,
        "context": context.as_dict(),
        "source": source,
        "specimen": slip.specimen,
        "observations": slip.observations,
        "extraction_issues": slip.issues,
        "checks": checks,
        "clock_alert": alert,
        "timeline": timeline,
        "confidence": "unverified",
        "review_required": True,
        "receipt_sha256": "0" * 64,
    }
    if not slip.observations:
        receipt["confidence"] = "withheld"
    elif (
        slip.issues
        or any(row["status"] != "candidate" for row in slip.observations)
        or any(check["status"] == "inconsistent" for check in checks)
    ):
        receipt["confidence"] = "low"
    body = {key: value for key, value in receipt.items() if key != "receipt_sha256"}
    receipt["receipt_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    validate_shape(receipt, "BloodGasEvidenceReceipt")
    return receipt


def extract_receipt(
    path: Path, context: Context, *, evidence_directory: Path | None = None
) -> BloodGasEvidenceReceipt:
    context.validate()  # Privacy/configuration rejection precedes file access and OCR.
    return build_receipt(extract_image(path, evidence_directory=evidence_directory), context)


def _text(data: JsonObject, field: str) -> str:
    value = data[field]
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text")
    return value


def _integer(data: JsonObject, field: str) -> int:
    value = data[field]
    if type(value) is not int:
        raise ValueError(f"{field} must be an integer")
    return value


def extraction_from_source(source: JsonObject) -> ImageExtraction:
    """Reconstruct strict embedded OCR metadata for semantic or physical replay."""
    validate_shape(source, "Source")
    raw_lines = source["lines"]
    if not is_array(raw_lines):
        raise ValueError("source lines must be an array")
    lines: list[OCRLine] = []
    for raw_line in raw_lines:
        row = require_object(raw_line, context="OCR line")
        bbox = row["bbox"]
        if not is_array(bbox) or len(bbox) != 4:
            raise ValueError("OCR bbox must have four coordinates")
        coordinates: list[int] = []
        for coordinate in bbox:
            if type(coordinate) is not int:
                raise ValueError("OCR bbox coordinates must be integers")
            coordinates.append(coordinate)
        lines.append(
            OCRLine(
                _text(row, "text"),
                number(row["confidence"], "confidence"),
                (coordinates[0], coordinates[1], coordinates[2], coordinates[3]),
            )
        )
    parent = source["parent_transcript_sha256"]
    if parent is not None and not isinstance(parent, str):
        raise ValueError("parent transcript digest must be text or null")
    simulation = _text(source, "simulation")
    if simulation not in ("none", "ph_digit_corruption"):
        raise ValueError("unsupported synthetic simulation")
    return ImageExtraction(
        source_sha256=_text(source, "source_sha256"),
        processed_sha256=_text(source, "processed_sha256"),
        transcript_sha256=_text(source, "transcript_sha256"),
        lines=tuple(lines),
        width=_integer(source, "width"),
        height=_integer(source, "height"),
        rotation_degrees=number(source["rotation_degrees"], "rotation"),
        engine_version=_text(source, "engine_version"),
        source_width=_integer(source, "source_width"),
        source_height=_integer(source, "source_height"),
        tsv_sha256="" if source["tsv_sha256"] is None else _text(source, "tsv_sha256"),
        preprocessing_version=_text(source, "preprocessing_version"),
        ocr_configuration=_text(source, "ocr_configuration"),
        simulation=simulation,
        parent_transcript_sha256=parent,
    )


def validate_receipt(
    value: object, *, expected_source_sha256: str | None = None
) -> BloodGasEvidenceReceipt:
    """Recompute semantics and digest; an unkeyed digest is not authentication.

    A caller can additionally bind the receipt to an independently retained
    original image digest. Complete source replacement requires that external
    identity check; a self-consistent receipt cannot authenticate its own origin.
    """
    validate_shape(value, "BloodGasEvidenceReceipt")
    received = require_object(value, context="blood-gas receipt")
    source = require_object(received["source"], context="blood-gas source")
    if expected_source_sha256 is not None and source["source_sha256"] != expected_source_sha256:
        raise ValueError("receipt source differs from independently retained image digest")
    expected = build_receipt(extraction_from_source(source), Context.from_dict(received["context"]))
    if canonical_bytes(expected) != canonical_bytes(received):
        raise ValueError("receipt differs from deterministic source replay")
    return expected


def read_receipt(
    path: Path, *, expected_source_sha256: str | None = None
) -> BloodGasEvidenceReceipt:
    with path.open("rb") as stream:
        encoded = stream.read(1_048_577)
    if len(encoded) > 1_048_576:
        raise ValueError("receipt exceeds 1 MiB")
    value = strict_json_loads(encoded)
    return validate_receipt(value, expected_source_sha256=expected_source_sha256)
