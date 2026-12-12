"""Independent synthetic boundary checks for retrospective CXR evidence."""

from __future__ import annotations

import hashlib
import json
import socket
from copy import deepcopy
from dataclasses import fields
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st
from jsonschema import Draft202012Validator, FormatChecker, validate

from adapters.cxr_evidence import CxrEvidenceReceipt, CxrRaster, build_receipt
from adapters.cxr_evidence.images import CxrImage, admit_image
from tests.cxr_helpers import (
    REPORT_HASH,
    REPORT_REF,
    SyntheticBackend,
    accepted_image,
    backend_identity,
    comparisons,
    evidence_context,
    first_row,
    mapping,
    result_document,
    sequence,
    time_anchor,
)
from tests.fixtures.synthetic_cxr import phantom_dicom, synthetic_review


@pytest.fixture(scope="module")
def image() -> CxrImage:
    return accepted_image()


def test_receipt_has_independently_valid_schema_and_separate_signal_semantics(
    image: CxrImage,
) -> None:
    backend = SyntheticBackend()
    receipt = build_receipt(image, context=evidence_context(image), backend=backend)
    document = receipt.to_dict()
    schema: object = json.loads(
        (Path(__file__).parents[1] / "adapters/cxr_evidence/receipt.schema.json").read_text(
            encoding="utf-8"
        )
    )
    assert (
        validate(
            document, mapping(schema), cls=Draft202012Validator, format_checker=FormatChecker()
        )
        is None
    )
    assert document["clinical_status"] == "research_only"
    assert document["human_review_required"] is True
    assert document["model_signals_are_retrospective"] is True
    assert document["backend_status"] == "completed"
    result = mapping(document["result"])
    assert result["score_semantics"] == "uncalibrated_research_signal"
    tube = first_row(result, "tube_signals")
    abnormality = first_row(result, "abnormality_signals")
    assert tube["localisation_confidence"] == 0.8
    assert "score" not in tube
    assert abnormality["score"] == 0.9
    assert "localisation_confidence" not in abnormality
    assert "diagnosis" not in document
    assert "safe_to_feed" not in tube


def test_backend_receives_only_a_bound_raster_and_runs_without_network(
    image: CxrImage, monkeypatch: pytest.MonkeyPatch
) -> None:
    def deny_connect(_socket: socket.socket, _address: object) -> None:
        raise AssertionError("network access is prohibited in this synthetic test")

    monkeypatch.setattr(socket.socket, "connect", deny_connect)
    backend = SyntheticBackend()
    build_receipt(image, context=evidence_context(image), backend=backend)
    assert len(backend.seen) == 1
    seen = backend.seen[0]
    assert {field.name for field in fields(CxrRaster)} == {
        "width",
        "height",
        "pixels",
        "raster_sha256",
    }
    assert seen.width == image.width
    assert seen.height == image.height
    assert seen.pixels == image.pixels
    assert seen.raster_sha256 == image.raster_sha256
    assert not hasattr(seen, "context")
    assert not hasattr(seen, "source_sha256")
    assert not hasattr(seen, "pixel_review")


def test_no_backend_has_an_explicit_unavailable_receipt(image: CxrImage) -> None:
    document = build_receipt(image, context=evidence_context(image)).to_dict()
    assert document["backend_status"] == "not_configured"
    assert document["backend"] is None
    assert document["result"] is None
    assert document["abstentions"] == ["backend_unavailable"]
    assert not comparisons(document, kind="signal_account_disagreement")


@pytest.mark.parametrize("failure", [RuntimeError, OSError, TimeoutError])
def test_backend_failure_does_not_leak_error_bodies(
    image: CxrImage, failure: type[Exception]
) -> None:
    backend = SyntheticBackend(failure=failure("synthetic-private-log-marker"))
    receipt = build_receipt(image, context=evidence_context(image), backend=backend)
    document = receipt.to_dict()
    assert document["backend_status"] == "failed"
    assert document["result"] is None
    assert document["abstentions"] == ["backend_failed"]
    assert "synthetic-private-log-marker" not in receipt.to_json()


@pytest.mark.parametrize(
    ("rotation", "inspiration", "expected"),
    [
        ("limited", "acceptable", "limited_quality"),
        ("acceptable", "limited", "limited_quality"),
        ("unknown", "acceptable", "unknown_quality"),
        ("acceptable", "unknown", "unknown_quality"),
    ],
)
def test_quality_abstention_precedes_inference(
    rotation: str, inspiration: str, expected: str
) -> None:
    assert rotation in ("acceptable", "limited", "unknown")
    assert inspiration in ("acceptable", "limited", "unknown")
    image = accepted_image(rotation=rotation, inspiration=inspiration)
    backend = SyntheticBackend()
    document = build_receipt(image, context=evidence_context(image), backend=backend).to_dict()
    assert not backend.seen
    assert document["backend_status"] == "quality_abstention"
    assert expected in sequence(document["abstentions"])
    assert document["result"] is None


@pytest.mark.parametrize(
    ("projection", "expected"),
    [("unknown", "unknown_projection"), ("lateral", "unsupported_projection")],
)
def test_unknown_or_unsupported_projection_never_runs_inference(
    projection: str, expected: str
) -> None:
    assert projection in ("unknown", "lateral")
    image = accepted_image(projection=projection)
    backend = SyntheticBackend()
    document = build_receipt(image, context=evidence_context(image), backend=backend).to_dict()
    assert not backend.seen
    assert document["backend_status"] == "unsupported_view"
    assert expected in sequence(document["abstentions"])


@pytest.mark.parametrize("payload", [None, [], "synthetic arbitrary text", b"not-json"])
def test_non_object_model_outputs_are_rejected(image: CxrImage, payload: object) -> None:
    with pytest.raises(ValueError, match=r"invalid CXR result schema|JSON values only"):
        build_receipt(
            image, context=evidence_context(image), backend=SyntheticBackend(output=payload)
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("schema_version", "99.0.0"),
        ("geometry_transform", "centre_crop"),
        ("coordinate_system", "model_patch_grid"),
        ("score_semantics", "diagnostic_probability"),
        ("diagnosis", "synthetic invalid output"),
    ],
)
def test_unqualified_semantics_and_unknown_result_fields_are_rejected(
    image: CxrImage, field: str, value: object
) -> None:
    output = result_document(image.raster_sha256)
    output[field] = value
    with pytest.raises(ValueError, match="invalid CXR result schema"):
        build_receipt(
            image, context=evidence_context(image), backend=SyntheticBackend(output=output)
        )


def test_backend_output_for_another_raster_is_rejected(image: CxrImage) -> None:
    output = result_document("f" * 64)
    with pytest.raises(ValueError, match="raster hash mismatch"):
        build_receipt(
            image, context=evidence_context(image), backend=SyntheticBackend(output=output)
        )


INVALID_SCORES: list[object] = [True, False, -0.01, 1.01, float("nan"), float("inf"), -float("inf")]


@pytest.mark.parametrize("score", INVALID_SCORES)
@pytest.mark.parametrize(
    ("group", "field"),
    [("tube_signals", "localisation_confidence"), ("abnormality_signals", "score")],
)
def test_nonfinite_boolean_and_out_of_range_scores_are_rejected(
    image: CxrImage, score: object, group: str, field: str
) -> None:
    output = result_document(image.raster_sha256)
    first_row(output, group)[field] = score
    with pytest.raises(ValueError, match=r"invalid CXR result schema|non-finite CXR number"):
        build_receipt(
            image, context=evidence_context(image), backend=SyntheticBackend(output=output)
        )


@pytest.mark.parametrize("box", [[0.5, 0.2, 0.5, 0.8], [0.8, 0.2, 0.2, 0.8], [0.1, 0.8, 0.9, 0.2]])
def test_zero_or_reversed_boxes_are_rejected(image: CxrImage, box: list[float]) -> None:
    output = result_document(image.raster_sha256)
    first_row(output, "tube_signals")["tip_box"] = box
    with pytest.raises(ValueError, match="box must have positive area"):
        build_receipt(
            image, context=evidence_context(image), backend=SyntheticBackend(output=output)
        )


@given(st.floats(min_value=-1_000, max_value=-0.000001, allow_nan=False, allow_infinity=False))
def test_generated_negative_overlay_coordinates_fail_before_rendering(coordinate: float) -> None:
    image = accepted_image(width=64, height=80)
    output = result_document(image.raster_sha256)
    first_row(output, "abnormality_signals")["region"] = [coordinate, 0.1, 0.8, 0.9]
    with pytest.raises(ValueError, match="invalid CXR result schema"):
        build_receipt(
            image, context=evidence_context(image), backend=SyntheticBackend(output=output)
        )


@pytest.mark.parametrize("values", [[], [0.1], [0.0, 0.1, 0.2, 0.3, 0.4]])
def test_heatmap_shape_is_bound_to_sample_count(image: CxrImage, values: list[float]) -> None:
    output = result_document(image.raster_sha256)
    mapping(first_row(output, "abnormality_signals")["heatmap"])["values"] = values
    with pytest.raises(ValueError, match="heatmap dimensions do not match"):
        build_receipt(
            image, context=evidence_context(image), backend=SyntheticBackend(output=output)
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("width", True),
        ("height", 65),
        ("values", [0.0, 0.1, True, 0.4]),
        ("values", [0.0, 0.1, 2.0, 0.4]),
    ],
)
def test_heatmap_types_ranges_and_bounds_are_checked(
    image: CxrImage, field: str, value: object
) -> None:
    output = result_document(image.raster_sha256)
    mapping(first_row(output, "abnormality_signals")["heatmap"])[field] = value
    with pytest.raises(ValueError, match="invalid CXR result schema"):
        build_receipt(
            image, context=evidence_context(image), backend=SyntheticBackend(output=output)
        )


@pytest.mark.parametrize("duplicate_kind", ["id", "label", "cross_group"])
def test_duplicate_signal_identities_are_rejected(image: CxrImage, duplicate_kind: str) -> None:
    output = result_document(image.raster_sha256)
    if duplicate_kind == "cross_group":
        first_row(output, "abnormality_signals")["signal_id"] = "synthetic:ngt-signal"
    else:
        duplicate = deepcopy(first_row(output, "tube_signals"))
        duplicate["device" if duplicate_kind == "id" else "signal_id"] = (
            "ETT" if duplicate_kind == "id" else "synthetic:other-tip"
        )
        sequence(output["tube_signals"]).append(duplicate)
    with pytest.raises(ValueError, match="duplicate CXR signal"):
        build_receipt(
            image, context=evidence_context(image), backend=SyntheticBackend(output=output)
        )


@pytest.mark.parametrize("status", ["abstained", "unsupported"])
def test_abstained_signals_cannot_retain_scores_or_geometry(image: CxrImage, status: str) -> None:
    output = result_document(image.raster_sha256)
    first_row(output, "tube_signals").update(status=status, reason="not_assessed")
    with pytest.raises(ValueError, match="abstained CXR signal status"):
        build_receipt(
            image, context=evidence_context(image), backend=SyntheticBackend(output=output)
        )


def test_abstention_is_not_a_zero_score_or_negative_finding(image: CxrImage) -> None:
    output = result_document(image.raster_sha256)
    for group, score_key, box_key in (
        ("tube_signals", "localisation_confidence", "tip_box"),
        ("abnormality_signals", "score", "region"),
    ):
        first_row(output, group).update(
            {
                "status": "abstained",
                score_key: None,
                box_key: None,
                "heatmap": None,
                "reason": "not_assessed",
            }
        )
    document = build_receipt(
        image, context=evidence_context(image), backend=SyntheticBackend(output=output)
    ).to_dict()
    assert "no_observed_signals" in sequence(document["abstentions"])
    assert not comparisons(document, kind="signal_account_agreement")
    assert not comparisons(document, kind="signal_account_disagreement")
    result = mapping(document["result"])
    assert first_row(result, "tube_signals")["localisation_confidence"] is None
    assert first_row(result, "abnormality_signals")["score"] is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("network_access", "enabled"),
        ("data_boundary", "patient_data"),
        ("weights_sha256", "unpinned"),
        ("supported_projections", ["AP", "AP"]),
    ],
)
def test_invalid_backend_identity_is_rejected_before_inference(
    image: CxrImage, field: str, value: object
) -> None:
    identity = backend_identity()
    identity[field] = value
    backend = SyntheticBackend(identity=identity)
    with pytest.raises(ValueError, match="invalid CXR identity schema"):
        build_receipt(image, context=evidence_context(image), backend=backend)
    assert not backend.seen


def test_backend_cannot_return_an_undeclared_task(image: CxrImage) -> None:
    identity = backend_identity()
    identity["supported_tasks"] = ["tube_localisation"]
    with pytest.raises(ValueError, match="unsupported backend task"):
        build_receipt(
            image, context=evidence_context(image), backend=SyntheticBackend(identity=identity)
        )


@pytest.mark.parametrize("role", ["ED", "ward", "radiology"])
def test_contemporaneous_account_polarity_is_preserved(image: CxrImage, role: str) -> None:
    context = evidence_context(image)
    first_row(context, "accounts")["role"] = role
    document = build_receipt(image, context=context, backend=SyntheticBackend()).to_dict()
    disagreements = comparisons(document, kind="signal_account_disagreement")
    assert len(disagreements) == 1
    assert disagreements[0]["signal_id"] == "synthetic:pleural-signal"
    assert disagreements[0]["account_id"] == "synthetic:account-a"
    assert disagreements[0]["action_id"] == "synthetic:action-a"
    assert disagreements[0]["knowledge_status"] == "available_by_action"
    agreements = comparisons(document, kind="signal_account_agreement")
    assert len(agreements) == 1
    assert agreements[0]["signal_id"] == "synthetic:ngt-signal"


@pytest.mark.parametrize(
    ("polarity", "expected"),
    [
        ("affirmed", "signal_account_agreement"),
        ("uncertain", "account_uncertain"),
        ("not_mentioned", "signal_not_documented"),
    ],
)
def test_uncertain_and_missing_mentions_never_become_negative_findings(
    image: CxrImage, polarity: str, expected: str
) -> None:
    context = evidence_context(image)
    first_row(context, "accounts")["assertions"] = [{"topic": "pneumothorax", "polarity": polarity}]
    document = build_receipt(image, context=context, backend=SyntheticBackend()).to_dict()
    matches = [
        row
        for row in comparisons(document, kind=expected)
        if row["signal_id"] == "synthetic:pleural-signal"
    ]
    assert len(matches) == 1
    assert not comparisons(document, kind="signal_account_disagreement")


def test_low_scores_do_not_generate_review_disagreements(image: CxrImage) -> None:
    output = result_document(image.raster_sha256)
    first_row(output, "abnormality_signals")["score"] = 0.49
    document = build_receipt(
        image, context=evidence_context(image), backend=SyntheticBackend(output=output)
    ).to_dict()
    assert not comparisons(document, kind="signal_account_disagreement")
    assert first_row(mapping(document["result"]), "abnormality_signals")["score"] == 0.49


@pytest.mark.parametrize("timestamp", ["2040-01-01T10:08:00Z", None])
def test_later_or_unknown_account_availability_is_not_contemporaneous_knowledge(
    image: CxrImage, timestamp: str | None
) -> None:
    context = evidence_context(image)
    first_row(context, "accounts")["available_at"] = time_anchor(timestamp)
    document = build_receipt(image, context=context, backend=SyntheticBackend()).to_dict()
    assert not comparisons(document, kind="signal_account_disagreement")
    assert not comparisons(document, kind="signal_account_agreement")
    assert comparisons(document, kind="account_not_available_at_action")
    assert first_row(mapping(document["context"]), "accounts")["assertions"]


def test_later_documentation_cannot_be_backdated_by_earlier_availability(image: CxrImage) -> None:
    context = evidence_context(image)
    first_row(context, "accounts")["documented_at"] = time_anchor("2040-01-01T10:08:00Z")
    document = build_receipt(image, context=context, backend=SyntheticBackend()).to_dict()
    assert not comparisons(document, kind="signal_account_disagreement")
    assert comparisons(document, kind="chronology_conflict")


@pytest.mark.parametrize("timestamp", ["2040-01-01T10:08:00Z", None])
def test_report_availability_is_distinct_from_report_signature_and_acquisition(
    image: CxrImage, timestamp: str | None
) -> None:
    context = evidence_context(image)
    context["report_available"] = time_anchor(timestamp)
    document = build_receipt(image, context=context).to_dict()
    expected = (
        "report_availability_unknown"
        if timestamp is None
        else "action_precedes_report_availability"
    )
    assert comparisons(document, kind=expected)
    assert not comparisons(document, kind="report_available_by_action")
    acquisition = comparisons(document, kind="action_relative_to_acquisition")
    assert acquisition[0]["elapsed_seconds"] == 360.0


def test_recipient_mismatch_does_not_imply_action_team_knew_the_report(image: CxrImage) -> None:
    context = evidence_context(image)
    context["report_recipient_ref"] = "synthetic:other-team"
    first_row(context, "accounts")["recipient_ref"] = "synthetic:other-team"
    document = build_receipt(image, context=context, backend=SyntheticBackend()).to_dict()
    assert comparisons(document, kind="report_recipient_mismatch")
    assert not comparisons(document, kind="report_available_by_action")
    assert not comparisons(document, kind="signal_account_disagreement")


def test_different_deidentification_time_bases_are_not_subtracted(image: CxrImage) -> None:
    context = evidence_context(image)
    for key in ("report_signed", "report_available"):
        mapping(context[key])["time_basis"] = "synthetic:different-clock"
    for key in ("documented_at", "available_at"):
        mapping(first_row(context, "accounts")[key])["time_basis"] = "synthetic:different-clock"
    document = build_receipt(image, context=context, backend=SyntheticBackend()).to_dict()
    mismatches = comparisons(document, kind="time_basis_mismatch")
    assert mismatches
    assert all(row["elapsed_seconds"] is None for row in mismatches)
    assert not comparisons(document, kind="report_available_by_action")
    assert not comparisons(document, kind="signal_account_disagreement")


def test_absent_accounts_are_explicit_and_do_not_become_report_negatives(image: CxrImage) -> None:
    context = evidence_context(image)
    context["accounts"] = []
    document = build_receipt(image, context=context, backend=SyntheticBackend()).to_dict()
    assert comparisons(document, kind="no_contemporaneous_account")
    assert not comparisons(document, kind="signal_account_disagreement")


@pytest.mark.parametrize("group", ["accounts", "actions"])
@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("case_ref", "synthetic:different-case", "case reference mismatch"),
        ("image_source_sha256", "a" * 64, "image hash mismatch"),
        ("source_span", {"start_byte": 2, "end_byte": 2}, "source span must be nonempty"),
    ],
)
def test_context_rows_must_bind_to_case_image_and_nonempty_source_span(
    image: CxrImage, group: str, field: str, value: object, error: str
) -> None:
    context = evidence_context(image)
    first_row(context, group)[field] = value
    backend = SyntheticBackend()
    with pytest.raises(ValueError, match=error):
        build_receipt(image, context=context, backend=backend)
    assert not backend.seen


def test_one_source_reference_cannot_have_conflicting_content_hashes(image: CxrImage) -> None:
    context = evidence_context(image)
    mapping(context["report_available"])["source_sha256"] = "b" * 64
    with pytest.raises(ValueError, match="conflicting CXR source reference hash"):
        build_receipt(image, context=context)


def test_documentation_time_must_identify_the_accounts_own_source(image: CxrImage) -> None:
    context = evidence_context(image)
    mapping(first_row(context, "accounts")["documented_at"])["source_ref"] = (
        "synthetic:other-source"
    )
    with pytest.raises(ValueError, match="documentation time source reference mismatch"):
        build_receipt(image, context=context)


@pytest.mark.parametrize("group", ["accounts", "actions"])
def test_duplicate_account_and_action_identifiers_are_rejected(image: CxrImage, group: str) -> None:
    context = evidence_context(image)
    sequence(context[group]).append(deepcopy(first_row(context, group)))
    with pytest.raises(ValueError, match="duplicate CXR account/action identifier"):
        build_receipt(image, context=context)


def test_duplicate_assertion_topics_are_rejected(image: CxrImage) -> None:
    context = evidence_context(image)
    first_row(context, "accounts")["assertions"] = [
        {"topic": "pneumothorax", "polarity": "affirmed"},
        {"topic": "pneumothorax", "polarity": "negated"},
    ]
    with pytest.raises(ValueError, match="duplicate CXR account assertion topic"):
        build_receipt(image, context=context)


@pytest.mark.parametrize("reference", ["synthetic:absent-account", "synthetic:account-a"])
def test_dangling_and_self_superseding_accounts_are_rejected(
    image: CxrImage, reference: str
) -> None:
    context = evidence_context(image)
    first_row(context, "accounts")["supersedes"] = reference
    with pytest.raises(ValueError, match="invalid CXR supersedes reference"):
        build_receipt(image, context=context)


def test_cyclic_account_supersession_is_rejected(image: CxrImage) -> None:
    context = evidence_context(image)
    first = first_row(context, "accounts")
    second = deepcopy(first)
    first["supersedes"] = "synthetic:account-b"
    second.update(account_id="synthetic:account-b", supersedes="synthetic:account-a")
    sequence(context["accounts"]).append(second)
    with pytest.raises(ValueError, match="cyclic CXR supersedes reference"):
        build_receipt(image, context=context)


@pytest.mark.parametrize(
    ("documented", "available", "expected_id", "expected_kind"),
    [
        (
            "2040-01-01T10:05:00Z",
            "2040-01-01T10:05:30Z",
            "synthetic:account-revision",
            "signal_account_agreement",
        ),
        (
            "2040-01-01T10:08:00Z",
            "2040-01-01T10:09:00Z",
            "synthetic:account-a",
            "signal_account_disagreement",
        ),
    ],
)
def test_supersession_uses_only_the_revision_available_at_the_action(
    image: CxrImage,
    documented: str,
    available: str,
    expected_id: str,
    expected_kind: str,
) -> None:
    context = evidence_context(image)
    revised = deepcopy(first_row(context, "accounts"))
    revision_ref = "synthetic:revision-source"
    revision_hash = hashlib.sha256(b"invented revised account").hexdigest()
    revised.update(
        account_id="synthetic:account-revision",
        source_ref=revision_ref,
        source_sha256=revision_hash,
        documented_at=time_anchor(documented, source_ref=revision_ref, source_sha256=revision_hash),
        available_at=time_anchor(available, source_ref=revision_ref, source_sha256=revision_hash),
        supersedes="synthetic:account-a",
        assertions=[{"topic": "pneumothorax", "polarity": "affirmed"}],
    )
    sequence(context["accounts"]).append(revised)
    document = build_receipt(image, context=context, backend=SyntheticBackend()).to_dict()
    known_comparisons = [
        row
        for row in comparisons(document)
        if row["signal_id"] == "synthetic:pleural-signal"
        and row["kind"] in {"signal_account_agreement", "signal_account_disagreement"}
    ]
    assert len(known_comparisons) == 1
    assert known_comparisons[0]["kind"] == expected_kind
    assert known_comparisons[0]["account_id"] == expected_id
    assert len(sequence(mapping(document["context"])["accounts"])) == 2


@pytest.mark.parametrize("timestamp", ["2040-01-01T10:00:00", "2040-01-01", "not-a-time"])
def test_partial_or_naive_timestamps_are_rejected(image: CxrImage, timestamp: str) -> None:
    context = evidence_context(image)
    mapping(context["acquisition"])["timestamp"] = timestamp
    with pytest.raises(ValueError, match="invalid CXR context schema"):
        build_receipt(image, context=context)


@pytest.mark.parametrize(
    ("timestamp", "reason"), [(None, None), ("2040-01-01T10:00:00Z", "not_documented")]
)
def test_unknown_time_requires_a_reason_and_known_time_cannot_have_one(
    image: CxrImage, timestamp: str | None, reason: str | None
) -> None:
    context = evidence_context(image)
    mapping(context["acquisition"]).update(timestamp=timestamp, unknown_reason=reason)
    with pytest.raises(
        ValueError, match=r"unknown CXR timestamp requires a reason|known CXR timestamp cannot have"
    ):
        build_receipt(image, context=context)


def test_offsets_normalise_to_the_same_evidence_instants(image: CxrImage) -> None:
    original = evidence_context(image)
    shifted = deepcopy(original)
    mapping(shifted["acquisition"])["timestamp"] = "2040-01-01T20:00:00+10:00"
    before = build_receipt(image, context=original, backend=SyntheticBackend())
    after = build_receipt(image, context=shifted, backend=SyntheticBackend())
    assert before.to_json() == after.to_json()


def test_canonical_receipt_roundtrip_and_reordered_evidence_are_stable(image: CxrImage) -> None:
    context = evidence_context(image)
    second = deepcopy(first_row(context, "accounts"))
    second["account_id"] = "synthetic:account-b"
    sequence(context["accounts"]).append(second)
    context_reordered = dict(reversed(list(deepcopy(context).items())))
    sequence(context_reordered["accounts"]).reverse()
    for row in sequence(context_reordered["accounts"]):
        sequence(mapping(row)["assertions"]).reverse()
    output = result_document(image.raster_sha256)
    second_signal = deepcopy(first_row(output, "tube_signals"))
    second_signal.update(signal_id="synthetic:ett-signal", device="ETT")
    sequence(output["tube_signals"]).append(second_signal)
    reversed_output = deepcopy(output)
    sequence(reversed_output["tube_signals"]).reverse()
    first = build_receipt(image, context=context, backend=SyntheticBackend(output=output))
    second_receipt = build_receipt(
        image, context=context_reordered, backend=SyntheticBackend(output=reversed_output)
    )
    assert first.to_json() == second_receipt.to_json()
    assert first.sha256 == hashlib.sha256(first.to_json().encode("utf-8")).hexdigest()
    assert not first.to_json().endswith("\n")
    assert first.to_json() == json.dumps(
        first.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
    assert CxrEvidenceReceipt.from_document(first.to_dict()).to_json() == first.to_json()


def test_receipt_is_detached_from_backend_context_and_returned_dict(image: CxrImage) -> None:
    context = evidence_context(image)
    output = result_document(image.raster_sha256)
    identity = backend_identity()
    receipt = build_receipt(
        image, context=context, backend=SyntheticBackend(identity=identity, output=output)
    )
    before = receipt.to_json()
    context["case_ref"] = "synthetic:mutated"
    first_row(output, "tube_signals")["localisation_confidence"] = 0.01
    identity["model_revision"] = "mutated"
    returned = receipt.to_dict()
    mapping(returned["context"])["case_ref"] = "synthetic:mutated-return"
    first_row(mapping(returned["result"]), "abnormality_signals")["score"] = 0.01
    assert receipt.to_json() == before
    assert receipt.to_dict() != returned


@pytest.mark.parametrize("kind", ["comparison", "status", "image_hash", "review", "unknown_field"])
def test_rehydration_revalidates_integrity_instead_of_trusting_a_saved_dict(
    image: CxrImage, kind: str
) -> None:
    document = build_receipt(
        image, context=evidence_context(image), backend=SyntheticBackend()
    ).to_dict()
    if kind == "comparison":
        document["comparisons"] = []
        error = "comparison"
    elif kind == "status":
        document["backend_status"] = "not_configured"
        error = "status"
    elif kind == "image_hash":
        mapping(document["image"])["raster_sha256"] = "d" * 64
        error = "hash"
    elif kind == "review":
        document["human_review_required"] = False
        error = "schema"
    else:
        document["diagnosis"] = "invalid synthetic claim"
        error = "schema"
    with pytest.raises(ValueError, match=error):
        CxrEvidenceReceipt.from_document(document)


def test_metadata_free_dicom_provenance_is_serialisable_as_a_receipt() -> None:
    data = phantom_dicom()
    image = admit_image(
        data,
        review=synthetic_review(data),
        projection="PA",
        rotation="acceptable",
        inspiration="acceptable",
    )
    receipt = build_receipt(image, context=evidence_context(image))
    provenance = mapping(receipt.to_dict()["image"])
    assert provenance["source_format"] == "DICOM"
    assert provenance["source_sha256"] == hashlib.sha256(data).hexdigest()
    assert CxrEvidenceReceipt.from_document(receipt.to_dict()).to_json() == receipt.to_json()


def test_valid_documentation_times_retain_the_declared_source_identity(image: CxrImage) -> None:
    document = build_receipt(image, context=evidence_context(image)).to_dict()
    account = first_row(mapping(document["context"]), "accounts")
    anchor = mapping(account["documented_at"])
    assert anchor["source_ref"] == REPORT_REF
    assert anchor["source_sha256"] == REPORT_HASH
