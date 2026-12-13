"""Traceable ASCII-space proposals around unchanged synthetic blood-gas receipts."""

from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import Literal, TypedDict

from adapters.blood_gas_evidence.adapter import extraction_from_source, validate_receipt
from adapters.blood_gas_evidence.clocks import clock_check
from adapters.blood_gas_evidence.contracts import (
    BloodGasEvidenceReceipt,
    ClockSkewAlert,
    Context,
    TimelineBinding,
    strict_json_loads,
    validate_shape,
)
from adapters.blood_gas_evidence.evidence import verify_evidence_bundle
from adapters.blood_gas_evidence.imaging import OCRLine
from adapters.blood_gas_evidence.parsing import parse_lines
from tools.evidence_core import canonical_bytes
from tools.faw09_d2_clock import ClockInterpretation
from tools.json_shapes import require_object

_MAX_RECEIPT_BYTES = 1_048_576
_MAX_CLOCK_BYTES = 512
_ISO_T = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}"
    r"(?::[0-9]{2})?(?:Z|[+-][0-9]{2}:[0-9]{2})?"
)


class ClockReviewSourceSpan(TypedDict):
    line_index: int
    char_start: int
    char_end: int
    bbox: list[int]
    ocr_confidence: float


class ClockWhitespaceDeletion(TypedDict):
    start: int
    end: int
    removed: str


class ClockReviewNormalisation(TypedDict):
    profile: Literal["iso-t-ascii-space-1.0"]
    status: Literal["unchanged", "proposed", "not_applicable", "unavailable"]
    printed_timestamp: str | None
    candidate_timestamp: str | None
    timestamp_line_count: int
    source_span: ClockReviewSourceSpan | None
    edits: list[ClockWhitespaceDeletion]
    edit_coordinate_system: Literal["printed_timestamp_unicode_codepoints"]
    reasons: list[str]


class ClockReviewAssessment(TypedDict):
    status: Literal["within_threshold", "timestamp_discrepancy", "not_assessable"]
    interpreted_timestamp: str | None
    note_timestamp: str | None
    analyzer_clock: ClockInterpretation
    note_clock: ClockInterpretation
    note_minus_analyzer_seconds: list[float] | None
    threshold_seconds: float
    calibration: str
    clock_role: str
    reasons: list[str]
    clock_skew_proven: Literal[False]


class ClockReviewReceipt(TypedDict):
    schema_version: Literal["blood-gas-clock-review-1.0"]
    data_class: Literal["generated_synthetic_only"]
    interpretation_allowed: Literal[False]
    blood_gas: BloodGasEvidenceReceipt
    normalisation: ClockReviewNormalisation
    comparison_basis: Literal["original_receipt", "normalised_candidate"]
    assessment: ClockReviewAssessment
    timeline: TimelineBinding
    review_required: Literal[True]
    receipt_sha256: str


def _normalisation(lines: tuple[OCRLine, ...], context: Context) -> ClockReviewNormalisation:
    # Reuse the actual label parser on each original line. The complete-slip
    # parse below still owns ambiguity, confidence, role and slip-boundary gates.
    recognised: list[tuple[str, ClockReviewSourceSpan]] = []
    offset = 0
    for index, line in enumerate(lines):
        printed = parse_lines((line,), context).timestamp
        if printed is not None:
            # The parser copies and strips a suffix of this exact OCR line.
            # Locate that suffix, not a potentially repeated substring in its label.
            end = len(line.text.rstrip())
            recognised.append(
                (
                    printed,
                    {
                        "line_index": index,
                        "char_start": offset + end - len(printed),
                        "char_end": offset + end,
                        "bbox": list(line.bbox),
                        "ocr_confidence": float(line.confidence),
                    },
                )
            )
        offset += len(line.text) + 1
    result: ClockReviewNormalisation = {
        "profile": "iso-t-ascii-space-1.0",
        "status": "unavailable",
        "printed_timestamp": None,
        "candidate_timestamp": None,
        "timestamp_line_count": len(recognised),
        "source_span": None,
        "edits": [],
        "edit_coordinate_system": "printed_timestamp_unicode_codepoints",
        "reasons": [],
    }
    if len(recognised) != 1:
        result["reasons"] = ["missing_or_ambiguous_timestamp"]
        return result
    printed, span = recognised[0]
    if len(printed.encode("utf-8")) > _MAX_CLOCK_BYTES:
        raise ValueError("printed timestamp exceeds the 512-byte clock-review boundary")
    result["printed_timestamp"] = printed
    result["source_span"] = span
    candidate = printed.replace(" ", "")
    if _ISO_T.fullmatch(candidate) is None:
        result["status"] = "not_applicable"
        result["reasons"] = ["outside_iso_t_ascii_space_profile"]
        return result
    result["candidate_timestamp"] = candidate
    if candidate == printed:
        result["status"] = "unchanged"
        return result
    result["status"] = "proposed"
    result["edits"] = [
        {"start": match.start(), "end": match.end(), "removed": match.group()}
        for match in re.finditer(" +", printed)
    ]
    result["reasons"] = ["ascii_space_deletion_candidate_requires_source_review"]
    return result


def _assessment(alert: ClockSkewAlert) -> ClockReviewAssessment:
    # A candidate expression must never be relabelled as printed source text.
    # Deep copy so changing an assessment cannot mutate the preserved parent.
    copied = deepcopy(alert)
    return {
        "status": copied["status"],
        "interpreted_timestamp": copied["interpreted_timestamp"],
        "note_timestamp": copied["note_timestamp"],
        "analyzer_clock": copied["analyzer_clock"],
        "note_clock": copied["note_clock"],
        "note_minus_analyzer_seconds": copied["note_minus_analyzer_seconds"],
        "threshold_seconds": copied["threshold_seconds"],
        "calibration": copied["calibration"],
        "clock_role": copied["clock_role"],
        "reasons": copied["reasons"],
        "clock_skew_proven": copied["clock_skew_proven"],
    }


def _build(parent: BloodGasEvidenceReceipt) -> ClockReviewReceipt:
    extraction = extraction_from_source(parent["source"])
    context = Context.from_dict(parent["context"])
    normalisation = _normalisation(extraction.lines, context)
    alert, timeline = parent["clock_alert"], parent["timeline"]
    basis: Literal["original_receipt", "normalised_candidate"] = "original_receipt"
    if normalisation["status"] == "proposed":
        slip = parse_lines(extraction.lines, context)
        alert, timeline = clock_check(
            replace(slip, timestamp=normalisation["candidate_timestamp"]), context
        )
        basis = "normalised_candidate"
    receipt: ClockReviewReceipt = {
        "schema_version": "blood-gas-clock-review-1.0",
        "data_class": "generated_synthetic_only",
        "interpretation_allowed": False,
        "blood_gas": parent,
        "normalisation": normalisation,
        "comparison_basis": basis,
        "assessment": _assessment(alert),
        "timeline": deepcopy(timeline),
        "review_required": True,
        "receipt_sha256": "0" * 64,
    }
    body = {key: value for key, value in receipt.items() if key != "receipt_sha256"}
    receipt["receipt_sha256"] = sha256(canonical_bytes(body)).hexdigest()
    validate_shape(receipt, "ClockReviewReceipt")
    return receipt


def build_clock_review(value: object) -> ClockReviewReceipt:
    """Propose one bounded lexical interpretation without changing its parent.

    A validated parent is rebuilt into fresh objects. This does not read image
    evidence, execute OCR, authenticate calibration or admit any numeric value.
    """
    return _build(validate_receipt(value))


def validate_clock_review(
    value: object,
    *,
    expected_source_sha256: str | None = None,
    expected_parent_receipt_sha256: str | None = None,
) -> ClockReviewReceipt:
    """Replay the complete envelope; external identities bind its unkeyed hashes."""
    validate_shape(value, "ClockReviewReceipt")
    received = require_object(value, context="blood-gas clock review")
    parent = validate_receipt(received["blood_gas"], expected_source_sha256=expected_source_sha256)
    if (
        expected_parent_receipt_sha256 is not None
        and parent["receipt_sha256"] != expected_parent_receipt_sha256
    ):
        raise ValueError("clock-review parent differs from independently retained receipt digest")
    expected = _build(parent)
    if canonical_bytes(received) != canonical_bytes(expected):
        raise ValueError("clock review differs from deterministic source replay")
    return expected


def read_clock_review(
    path: Path,
    *,
    expected_source_sha256: str | None = None,
    expected_parent_receipt_sha256: str | None = None,
) -> ClockReviewReceipt:
    """Read bounded regular-file JSON, rejecting links, devices and duplicate keys."""
    if path.is_symlink() or not path.is_file():
        raise ValueError("clock-review input must be an existing regular file, not a link")
    with path.open("rb") as stream:
        encoded = stream.read(_MAX_RECEIPT_BYTES + 1)
    if not encoded or len(encoded) > _MAX_RECEIPT_BYTES:
        raise ValueError("clock-review JSON is empty or exceeds 1 MiB")
    return validate_clock_review(
        strict_json_loads(encoded),
        expected_source_sha256=expected_source_sha256,
        expected_parent_receipt_sha256=expected_parent_receipt_sha256,
    )


def verify_clock_review(
    value: object,
    *,
    source_path: Path,
    evidence_directory: Path,
    expected_source_sha256: str | None = None,
    expected_parent_receipt_sha256: str | None = None,
) -> ClockReviewReceipt:
    """Verify the original crop/PNG/TSV only after semantic envelope validation.

    For a document's nested blood-gas receipt, supply its retained crop and OCR
    directory. This API does not replace document-level page/PDF verification.
    """
    receipt = validate_clock_review(
        value,
        expected_source_sha256=expected_source_sha256,
        expected_parent_receipt_sha256=expected_parent_receipt_sha256,
    )
    verify_evidence_bundle(
        receipt["blood_gas"],
        source_path=source_path,
        evidence_directory=evidence_directory,
        expected_source_sha256=expected_source_sha256,
    )
    return receipt
