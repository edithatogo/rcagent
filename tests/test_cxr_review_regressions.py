"""Synthetic faults independently identified during CXR review."""

from __future__ import annotations

import json
import traceback

import pytest

from adapters.cxr_evidence import CxrEvidenceReceipt, build_receipt
from tests.cxr_helpers import SyntheticBackend, accepted_image, evidence_context, mapping


@pytest.mark.parametrize("error", [RuntimeError, OSError])
def test_backend_identity_failure_does_not_echo_its_error_body(error: type[Exception]) -> None:
    class BrokenDescription(SyntheticBackend):
        def describe(self) -> object:
            raise error("synthetic-identity-private-path-canary")

    image = accepted_image()
    backend = BrokenDescription()
    with pytest.raises(ValueError, match="CXR backend identity unavailable") as caught:
        build_receipt(image, context=evidence_context(image), backend=backend)
    assert "private-path-canary" not in "".join(traceback.format_exception(caught.value))
    assert backend.seen == []


def test_unknown_rfc3339_offset_cannot_become_a_known_instant() -> None:
    image = accepted_image()
    context = evidence_context(image)
    mapping(context["report_available"])["timestamp"] = "2040-01-01T10:05:00-00:00"
    backend = SyntheticBackend()
    with pytest.raises(ValueError, match="unknown offset"):
        build_receipt(image, context=context, backend=backend)
    assert backend.seen == []


def test_duplicate_json_keys_cannot_hide_a_contradictory_receipt_field() -> None:
    image = accepted_image()
    receipt = build_receipt(image, context=evidence_context(image))
    payload = receipt.to_json().replace(
        '"clinical_status":"research_only"',
        '"clinical_status":"clinical_diagnosis","clinical_status":"research_only"',
    )
    with pytest.raises(ValueError, match="invalid CXR receipt JSON"):
        CxrEvidenceReceipt(payload.encode())


def test_saved_receipt_rejects_nonfinite_unknown_property_and_invalid_utf8() -> None:
    image = accepted_image()
    receipt = build_receipt(image, context=evidence_context(image))
    document = receipt.to_dict()
    document["not_a_receipt_field"] = float("nan")
    with pytest.raises(ValueError, match="non-finite"):
        CxrEvidenceReceipt(json.dumps(document).encode())
    with pytest.raises(ValueError, match="invalid CXR receipt JSON"):
        CxrEvidenceReceipt(b"\xff")


def test_quality_abstention_order_does_not_change_receipt_identity() -> None:
    image = accepted_image(rotation="limited", inspiration="unknown")
    backend = SyntheticBackend()
    receipt = build_receipt(image, context=evidence_context(image), backend=backend)
    document = receipt.to_dict()
    document["abstentions"] = ["unknown_quality", "limited_quality"]

    restored = CxrEvidenceReceipt.from_document(document)
    assert restored.to_json() == receipt.to_json()
    assert restored.sha256 == receipt.sha256
    assert CxrEvidenceReceipt(json.dumps(document).encode()).to_json() == receipt.to_json()
    assert document["abstentions"] == ["unknown_quality", "limited_quality"]
    assert backend.seen == []


@pytest.mark.parametrize(
    "reasons", [[], ["limited_quality"], ["unknown_quality"], ["backend_unavailable"]]
)
def test_quality_abstention_canonicalisation_still_rejects_incorrect_reasons(
    reasons: list[str],
) -> None:
    image = accepted_image(rotation="limited", inspiration="unknown")
    document = build_receipt(
        image, context=evidence_context(image), backend=SyntheticBackend()
    ).to_dict()
    document["abstentions"] = reasons
    with pytest.raises(ValueError, match="inconsistent CXR quality abstention status"):
        CxrEvidenceReceipt.from_document(document)
