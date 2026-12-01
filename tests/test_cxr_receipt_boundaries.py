"""Public receipt admission rejects contradictory and resource-heavy synthetic input."""

from __future__ import annotations

import json

import pytest

from adapters.cxr_evidence import CxrEvidenceReceipt, CxrImage, build_receipt
from tests.cxr_helpers import (
    SyntheticBackend,
    accepted_image,
    evidence_context,
    first_row,
    mapping,
    result_document,
)
from tools.json_shapes import JsonObject


@pytest.fixture(scope="module")
def image() -> CxrImage:
    return accepted_image()


@pytest.fixture(scope="module")
def completed_receipt(image: CxrImage) -> CxrEvidenceReceipt:
    return build_receipt(image, context=evidence_context(image), backend=SyntheticBackend())


def reject_document(document: JsonObject, message: str) -> None:
    """Both supported import routes must reject the same contradictory evidence."""
    with pytest.raises(ValueError, match=message):
        CxrEvidenceReceipt.from_document(document)
    with pytest.raises(ValueError, match=message):
        CxrEvidenceReceipt(json.dumps(document).encode())


def test_pixel_review_cannot_be_rebound_to_another_source(
    completed_receipt: CxrEvidenceReceipt,
) -> None:
    document = completed_receipt.to_dict()
    review = mapping(mapping(document["image"])["pixel_review"])
    review["source_sha256"] = "a" * 64
    reject_document(document, "CXR pixel review source hash mismatch")


def test_png_provenance_cannot_claim_a_dicom_window_transform(
    completed_receipt: CxrEvidenceReceipt,
) -> None:
    document = completed_receipt.to_dict()
    mapping(document["image"])["transform"] = (
        "dicom-linear-gray8-v1;center=128;width=256;slope=1;intercept=0;signed=0"
    )
    reject_document(document, "CXR PNG transform mismatch")


@pytest.mark.parametrize("projection", ["lateral", "unknown"])
def test_saved_completed_result_requires_a_supported_projection(
    completed_receipt: CxrEvidenceReceipt, projection: str
) -> None:
    document = completed_receipt.to_dict()
    mapping(document["image"])["projection"] = projection
    reject_document(document, "CXR completed status has unsupported projection")


@pytest.mark.parametrize("field", ["rotation", "inspiration"])
@pytest.mark.parametrize("quality", ["limited", "unknown"])
def test_saved_completed_result_requires_reviewed_image_quality(
    completed_receipt: CxrEvidenceReceipt, field: str, quality: str
) -> None:
    document = completed_receipt.to_dict()
    mapping(document["image"])[field] = quality
    reject_document(document, "CXR completed status has unreviewed image quality")


@pytest.mark.parametrize(("field", "kind"), [("backend", "identity"), ("result", "result")])
def test_completed_receipt_cannot_omit_its_identity_or_result(
    completed_receipt: CxrEvidenceReceipt, field: str, kind: str
) -> None:
    document = completed_receipt.to_dict()
    document[field] = None
    reject_document(document, f"invalid CXR {kind} schema")


@pytest.mark.parametrize(
    ("status", "reasons"),
    [
        ("failed", ["backend_failed"]),
        ("unsupported_view", ["unsupported_projection"]),
        ("quality_abstention", ["limited_quality"]),
    ],
)
def test_non_completed_status_cannot_preserve_a_model_result(
    completed_receipt: CxrEvidenceReceipt, status: str, reasons: list[str]
) -> None:
    document = completed_receipt.to_dict()
    document.update(backend_status=status, abstentions=reasons)
    reject_document(document, "non-completed CXR backend status cannot contain results")


@pytest.mark.parametrize("field", ["backend", "result", "abstentions"])
def test_unconfigured_receipt_cannot_acquire_backend_evidence(
    image: CxrImage, completed_receipt: CxrEvidenceReceipt, field: str
) -> None:
    document = build_receipt(image, context=evidence_context(image)).to_dict()
    document[field] = completed_receipt.to_dict()[field]
    reject_document(document, "inconsistent CXR backend status")


@pytest.mark.parametrize("reasons", [[], ["backend_unavailable"], ["no_observed_signals"]])
def test_failed_backend_cannot_be_relabelled_as_an_empty_or_missing_backend(
    image: CxrImage, reasons: list[str]
) -> None:
    document = build_receipt(
        image, context=evidence_context(image), backend=SyntheticBackend(failure=OSError())
    ).to_dict()
    document["abstentions"] = reasons
    reject_document(document, "inconsistent CXR failed backend status")


@pytest.mark.parametrize("projection", ["AP", "PA", "unknown"])
def test_unsupported_view_reason_must_match_the_projection(projection: str) -> None:
    image = accepted_image(projection="lateral")
    document = build_receipt(
        image, context=evidence_context(image), backend=SyntheticBackend()
    ).to_dict()
    mapping(document["image"])["projection"] = projection
    reject_document(document, "inconsistent CXR unsupported projection status")


def test_quality_abstention_requires_an_actual_quality_limitation() -> None:
    image = accepted_image(rotation="limited")
    document = build_receipt(
        image, context=evidence_context(image), backend=SyntheticBackend()
    ).to_dict()
    mapping(document["image"])["rotation"] = "acceptable"
    reject_document(document, "inconsistent CXR quality abstention status")


def test_observed_signals_cannot_also_claim_no_observations(
    completed_receipt: CxrEvidenceReceipt,
) -> None:
    document = completed_receipt.to_dict()
    document["abstentions"] = ["no_observed_signals"]
    reject_document(document, "inconsistent CXR signal abstention status")


def test_empty_result_requires_an_explicit_no_observations_reason(image: CxrImage) -> None:
    output = result_document(image.raster_sha256)
    output.update(tube_signals=[], abnormality_signals=[])
    receipt = build_receipt(
        image, context=evidence_context(image), backend=SyntheticBackend(output=output)
    )
    document = receipt.to_dict()
    assert document["backend_status"] == "completed"
    assert document["abstentions"] == ["no_observed_signals"]
    assert CxrEvidenceReceipt.from_document(document).sha256 == receipt.sha256
    document["abstentions"] = []
    reject_document(document, "inconsistent CXR signal abstention status")


@pytest.mark.parametrize(
    ("group", "score_field"),
    [("tube_signals", "localisation_confidence"), ("abnormality_signals", "score")],
)
@pytest.mark.parametrize("contradiction", ["missing_score", "abstention_reason"])
def test_observed_signal_requires_a_score_without_an_abstention_reason(
    completed_receipt: CxrEvidenceReceipt, group: str, score_field: str, contradiction: str
) -> None:
    document = completed_receipt.to_dict()
    signal = first_row(mapping(document["result"]), group)
    if contradiction == "missing_score":
        signal[score_field] = None
    else:
        signal["reason"] = "not_assessed"
    reject_document(document, "observed CXR signal status requires a score and no reason")


def test_tip_confidence_without_tip_localisation_is_not_an_observation(
    completed_receipt: CxrEvidenceReceipt,
) -> None:
    document = completed_receipt.to_dict()
    first_row(mapping(document["result"]), "tube_signals")["tip_box"] = None
    reject_document(document, "observed CXR tip requires a box")


@pytest.mark.parametrize(
    ("group", "score_field", "box_field"),
    [
        ("tube_signals", "localisation_confidence", "tip_box"),
        ("abnormality_signals", "score", "region"),
    ],
)
@pytest.mark.parametrize("contradiction", ["box", "heatmap", "missing_reason"])
def test_scoreless_abstention_cannot_retain_geometry_or_lose_its_reason(
    completed_receipt: CxrEvidenceReceipt,
    group: str,
    score_field: str,
    box_field: str,
    contradiction: str,
) -> None:
    document = completed_receipt.to_dict()
    signal = first_row(mapping(document["result"]), group)
    signal.update(
        {
            "status": "abstained",
            score_field: None,
            box_field: None,
            "heatmap": None,
            "reason": "not_assessed",
        }
    )
    if contradiction == "box":
        signal[box_field] = [0.1, 0.2, 0.3, 0.4]
    elif contradiction == "heatmap":
        signal["heatmap"] = {
            "width": 1,
            "height": 1,
            "values": [0.5],
            "method": "synthetic_fixture",
        }
    else:
        signal["reason"] = None
    reject_document(document, "abstained CXR signal status must not carry a score or geometry")


def test_saved_receipt_enforces_its_byte_envelope(
    completed_receipt: CxrEvidenceReceipt,
) -> None:
    payload = completed_receipt.to_json().encode()
    padded = payload + b" " * (16 * 1024 * 1024 - len(payload))
    assert CxrEvidenceReceipt(padded).sha256 == completed_receipt.sha256
    with pytest.raises(ValueError, match="invalid CXR receipt byte envelope"):
        CxrEvidenceReceipt(padded + b" ")


@pytest.mark.parametrize("kind", ["nesting", "string", "object", "array"])
def test_oversized_json_is_rejected_before_evidence_interpretation(
    completed_receipt: CxrEvidenceReceipt, kind: str
) -> None:
    document = completed_receipt.to_dict()
    if kind == "nesting":
        nested: object = None
        for _ in range(21):
            nested = [nested]
        document["context"] = nested
    elif kind == "string":
        mapping(document["context"])["case_ref"] = "synthetic:" + "x" * 16_384
    elif kind == "object":
        document["context"] = {f"synthetic:field-{index}": None for index in range(65)}
    else:
        document["comparisons"] = [None] * 30_001
    reject_document(document, f"CXR JSON {kind} limit exceeded")


def test_source_span_integers_must_remain_exactly_representable_in_json(
    completed_receipt: CxrEvidenceReceipt,
) -> None:
    document = completed_receipt.to_dict()
    span = mapping(first_row(mapping(document["context"]), "accounts")["source_span"])
    span["end_byte"] = 2**53 - 1
    admitted = CxrEvidenceReceipt.from_document(document)
    assert (
        mapping(first_row(mapping(admitted.to_dict()["context"]), "accounts")["source_span"])[
            "end_byte"
        ]
        == 2**53 - 1
    )
    span["end_byte"] = 2**53
    reject_document(document, "CXR JSON integer limit exceeded")


@pytest.mark.parametrize("value", [object(), ("not", "a", "JSON", "array")])
def test_in_memory_receipt_requires_json_values(
    completed_receipt: CxrEvidenceReceipt, value: object
) -> None:
    document = completed_receipt.to_dict()
    mapping(document["context"])["case_ref"] = value
    with pytest.raises(ValueError, match="CXR evidence must contain JSON values only"):
        CxrEvidenceReceipt.from_document(document)


@pytest.mark.parametrize("timestamp", ["0001-01-01T00:00:00+01:00", "9999-12-31T23:59:59-01:00"])
def test_local_dates_outside_the_representable_utc_range_are_rejected_before_inference(
    image: CxrImage, timestamp: str
) -> None:
    context = evidence_context(image)
    mapping(context["acquisition"])["timestamp"] = timestamp
    backend = SyntheticBackend()
    with pytest.raises(ValueError, match="invalid CXR timestamp with timezone"):
        build_receipt(image, context=context, backend=backend)
    assert backend.seen == []
