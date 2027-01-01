"""Fixed-denominator regression checks for ingestion changes to existing D1/D2."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest

from tools.document_information_loss import compare_document_text, summarise_document_loss
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object


def _compare(
    original: str,
    derivative: str | None,
    *,
    status: str = "completed",
    chronology: bool = False,
) -> JsonObject:
    raw = original.encode("utf-8")
    derived = None if derivative is None else derivative.encode("utf-8")
    return compare_document_text(
        raw,
        derived,
        reference_sha256=sha256(raw).hexdigest(),
        derived_sha256=None if derived is None else sha256(derived).hexdigest(),
        case_id="synthetic-document-loss",
        extraction_status=status,
        compare_chronology=chronology,
    )


def _row(result: JsonObject, name: str) -> JsonObject:
    return require_object(result[name], context=name)


def _metric(result: JsonObject, name: str) -> JsonObject:
    return require_object(_row(result, "features")[name], context=name)


def test_identical_text_preserves_observations_and_exact_source_bindings() -> None:
    text = "Mother reports patient did not receive 5 mg on 2024-04-14."
    result = _compare(text, text)
    assert _metric(result, "observations")["lost"] == 0
    assert _metric(result, "contexts")["lost"] == 0
    assert _row(result, "text_fidelity")["exact"] is True
    assert result["reading_order_preserved"] is True
    assert result["clinical_accuracy_established"] is False
    assert _row(result, "reference")["sha256"] == sha256(text.encode()).hexdigest()
    assert _row(result, "derived")["sha256"] == sha256(text.encode()).hexdigest()
    assert result["result_fingerprint"] == fingerprint(
        {key: value for key, value in result.items() if key != "result_fingerprint"}
    )


def test_negation_loss_is_separate_from_numeric_retention() -> None:
    result = _compare("[Patient A] did not receive 5 mg.", "[Patient A] did receive 5 mg.")
    assert _metric(result, "quantity_value")["retained"] == 1
    assert _metric(result, "polarity")["lost"] == 1
    assert _metric(result, "contexts")["lost"] == 1


def test_unit_change_preserves_value_but_loses_unit() -> None:
    result = _compare("[Patient A] received 5 mg.", "[Patient A] received 5 g.")
    assert _metric(result, "quantity_value")["retained"] == 1
    assert _metric(result, "unit")["lost"] == 1
    assert _metric(result, "unit")["introduced"] == 1


def test_actor_swap_cannot_pass_with_the_same_value_bag() -> None:
    original = "[Patient A] received 5 mg.\n[Patient B] received 2 mg."
    swapped = "[Patient B] received 5 mg.\n[Patient A] received 2 mg."
    result = _compare(original, swapped)
    assert _metric(result, "quantity_value")["retained"] == 2
    assert _metric(result, "attribution")["lost"] == 2
    assert _metric(result, "contexts")["lost"] == 2


def test_same_actor_dose_date_swap_fails_context_binding() -> None:
    original = "[Patient A] received 5 mg on 2024-04-14.\n[Patient A] received 2 mg on 2024-04-15."
    swapped = "[Patient A] received 5 mg on 2024-04-15.\n[Patient A] received 2 mg on 2024-04-14."
    result = _compare(original, swapped)
    assert _metric(result, "date")["retained"] == 2
    assert _metric(result, "quantity_value")["retained"] == 2
    assert _metric(result, "contexts")["reference"] == 2
    assert _metric(result, "contexts")["lost"] == 2


def test_duplicate_reference_occurrences_keep_their_multiplicity() -> None:
    text = "[Patient A] received 5 mg."
    result = _compare(text + "\n" + text, text)
    assert _metric(result, "quantity_value")["reference"] == 2
    assert _metric(result, "quantity_value")["retained"] == 1
    assert _metric(result, "quantity_value")["lost"] == 1


FIRST = '[RN A] performed "first" at 2024-04-14T09:00+00:00.'
SECOND = '[RN A] performed "second" at 2024-04-14T10:00+00:00.'


def test_reordering_source_lines_does_not_change_event_chronology() -> None:
    result = _compare(FIRST + "\n" + SECOND, SECOND + "\n" + FIRST, chronology=True)
    assert result["reading_order_preserved"] is False
    chronology = _row(result, "chronology")
    assert chronology["status"] == "scored"
    assert chronology["reference_pairs"] == 1
    assert chronology["retained_pairs"] == 1
    assert chronology["lost_pairs"] == 0


def test_clock_reassignment_changes_chronology_without_losing_clock_tokens() -> None:
    original = FIRST + "\n" + SECOND
    swapped = FIRST.replace("09:00", "10:00") + "\n" + SECOND.replace("10:00", "09:00")
    result = _compare(original, swapped, chronology=True)
    assert _metric(result, "clock")["retained"] == 2
    assert _row(result, "chronology")["lost_pairs"] == 1


def test_duplicate_event_keys_abstain_without_losing_the_planned_pair() -> None:
    text = FIRST + "\n" + FIRST.replace("09:00", "10:00")
    result = _compare(text, text, chronology=True)
    chronology = _row(result, "chronology")
    assert chronology["status"] == "reference_identity_ambiguous"
    assert chronology["reference_pairs"] == 1
    assert chronology["retained_pairs"] == 0
    assert chronology["unscorable_pairs"] == 1


@pytest.mark.parametrize("status", ["missing", "failed", "truncated", "unsupported"])
def test_unsuccessful_extractions_retain_all_reference_denominators(status: str) -> None:
    text = "[Patient A] received 5 mg on 2024-04-14."
    result = _compare(text, None if status == "missing" else text, status=status)
    assert result["extraction_status"] == status
    assert _metric(result, "date")["reference"] == 1
    assert _metric(result, "date")["retained"] == 0
    assert _metric(result, "date")["lost"] == 1
    assert _metric(result, "quantity_value")["lost"] == 1
    assert result["reading_order_preserved"] is None


def test_empty_completed_output_is_a_measured_loss() -> None:
    result = _compare("[Patient A] received 5 mg.", "")
    assert _metric(result, "quantity_value")["lost"] == 1
    assert result["downstream_status"] == "empty_text"
    assert _row(result, "text_fidelity")["exact"] is False


def test_no_supported_reference_features_are_unavailable_not_perfect() -> None:
    result = _compare("Administrative checklist completed.", "Administrative checklist completed.")
    assert _metric(result, "quantity_value")["reference"] == 0
    assert _metric(result, "quantity_value")["retention_fraction"] is None
    assert result["reading_order_preserved"] is None


def test_derivative_d1_overflow_is_retained_as_failure() -> None:
    result = _compare("Pulse was 90 bpm.", "\n".join(["Pulse was 90 bpm."] * 33))
    assert result["downstream_status"] == "rejected"
    assert _metric(result, "quantity_value")["reference"] == 1
    assert _metric(result, "quantity_value")["lost"] == 1
    byte_count = _row(result, "derived")["bytes"]
    assert isinstance(byte_count, int)
    assert byte_count > 0


def test_multibyte_derivative_has_fresh_verified_spans() -> None:
    original = "Café 🧪: [Patient A] received 5 mg."
    result = _compare(original, original.replace("Café", "Cafe"))
    extraction = require_object(_row(result, "derived")["d1"], context="d1")
    observations = extraction["observations"]
    assert is_array(observations)
    assert observations
    observation = require_object(observations[0], context="observation")
    raw = original.replace("Café", "Cafe").encode()
    start, end = observation["start_byte"], observation["end_byte"]
    assert isinstance(start, int)
    assert isinstance(end, int)
    assert raw[start:end].decode() == observation["text"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("reference_sha256", "0" * 64),
        ("derived_sha256", "0" * 64),
        ("extraction_status", "success"),
        ("case_id", ""),
        ("compare_chronology", 1),
    ],
)
def test_invalid_comparison_metadata_rejects(field: str, value: object) -> None:
    raw = b"Pulse was 90 bpm."
    arguments: JsonObject = {
        "reference_sha256": sha256(raw).hexdigest(),
        "derived_sha256": sha256(raw).hexdigest(),
        "case_id": "synthetic",
        "extraction_status": "completed",
        "compare_chronology": False,
    }
    arguments[field] = value
    with pytest.raises(ValueError, match="invalid synthetic document comparison"):
        compare_document_text(raw, raw, **arguments)


def test_missing_completed_output_rejects_inconsistent_status() -> None:
    with pytest.raises(ValueError, match="invalid synthetic document comparison"):
        compare_document_text(
            b"Pulse was 90 bpm.",
            None,
            reference_sha256=sha256(b"Pulse was 90 bpm.").hexdigest(),
            derived_sha256=None,
            case_id="synthetic",
        )


def test_z_suffix_is_outside_d1_clock_recognition_and_is_not_silently_repaired() -> None:
    text = FIRST.replace("+00:00", "Z") + "\n" + SECOND.replace("+00:00", "Z")
    result = _compare(text, text, chronology=True)
    assert _metric(result, "clock")["reference"] == 0
    assert _metric(result, "clock")["retention_fraction"] is None
    assert _row(result, "chronology")["retained_pairs"] == 1


def test_unknown_chronology_becoming_known_is_a_certainty_change() -> None:
    original = FIRST.replace("2024-04-14T09:00+00:00", "unknown") + "\n" + SECOND
    result = _compare(original, FIRST + "\n" + SECOND, chronology=True)
    assert _row(result, "chronology")["certainty_changes"] == 1
    assert _row(result, "chronology")["lost_pairs"] == 1


def test_absent_and_duplicate_derivative_timeline_preserve_pair_denominator() -> None:
    original = FIRST + "\n" + SECOND
    absent = _row(_compare(original, None, status="missing", chronology=True), "chronology")
    assert absent["status"] == "derived_unavailable"
    assert absent["lost_pairs"] == 1
    ambiguous = _row(_compare(original, FIRST + "\n" + FIRST, chronology=True), "chronology")
    assert ambiguous["status"] == "derived_identity_ambiguous"
    assert ambiguous["unscorable_pairs"] == 1


def test_no_reference_timeline_pairs_does_not_claim_chronological_accuracy() -> None:
    result = _compare("Administrative checklist completed.", FIRST, chronology=True)
    assert _row(result, "chronology")["status"] == "no_reference_pairs"
    assert _row(result, "chronology")["reference_pairs"] == 0


def test_linkage_rejection_is_retained_as_unavailable_with_reference_pairs() -> None:
    result = _compare(FIRST + "\n" + SECOND, "\n".join([FIRST] * 17), chronology=True)
    assert _row(result, "chronology")["status"] == "derived_unavailable"
    assert _row(result, "chronology")["lost_pairs"] == 1


@pytest.mark.parametrize("raw", [b"", b"\xff", b"x" * 65_537, bytearray(b"text")])
def test_invalid_reference_bytes_reject(raw: object) -> None:
    expected = sha256(raw).hexdigest() if isinstance(raw, (bytes, bytearray)) else ""
    with pytest.raises(ValueError, match="invalid synthetic document comparison"):
        compare_document_text(
            raw,
            None,
            reference_sha256=expected,
            derived_sha256=None,
            case_id="synthetic",
            extraction_status="missing",
        )


def test_missing_status_with_supplied_text_rejects() -> None:
    with pytest.raises(ValueError, match="invalid synthetic document comparison"):
        _compare("Pulse was 90 bpm.", "Pulse was 90 bpm.", status="missing")


def test_new_relation_is_counted_when_reference_has_no_pairs() -> None:
    result = _compare(FIRST, FIRST + "\n" + SECOND, chronology=True)
    chronology = _row(result, "chronology")
    assert chronology["status"] == "no_reference_pairs"
    assert chronology["reference_pairs"] == 0
    assert chronology["introduced_pairs"] == 1


def test_content_change_does_not_become_a_reading_order_error() -> None:
    result = _compare("[Patient A] received 5 mg.", "[Patient A] received 6 mg.")
    assert result["reading_order_preserved"] is None
    assert result["reading_order_unavailable_reason"] == "context_content_changed"
    assert _metric(result, "contexts")["lost"] == 1


def _compare_case(
    case_id: str,
    original: str,
    derivative: str | None,
    *,
    status: str = "completed",
    chronology: bool = False,
) -> JsonObject:
    raw = original.encode("utf-8")
    derived = None if derivative is None else derivative.encode("utf-8")
    return compare_document_text(
        raw,
        derived,
        reference_sha256=sha256(raw).hexdigest(),
        derived_sha256=None if derived is None else sha256(derived).hexdigest(),
        case_id=case_id,
        extraction_status=status,
        compare_chronology=chronology,
    )


def test_summarise_document_loss_preserves_all_denominators_and_fingerprints() -> None:
    exact = _compare_case("c1", FIRST + "\n" + SECOND, FIRST + "\n" + SECOND, chronology=True)
    reordered = _compare_case("c2", FIRST + "\n" + SECOND, SECOND + "\n" + FIRST, chronology=True)
    missing = _compare_case("c3", "[Patient A] received 5 mg.", None, status="missing")
    empty = _compare_case("c4", "[Patient A] did not receive 5 mg.", "")
    receipts = [exact, reordered, missing, empty]
    snapshot = deepcopy(receipts)

    summary = summarise_document_loss(receipts)
    assert receipts == snapshot
    assert summary["schema_version"] == "document-information-loss-summary-1.0"
    assert summary["privacy_mode"] == "generated-synthetic-only"
    assert summary["cases"] == 4
    assert summary["clinical_accuracy_established"] is False
    assert summary["extraction_statuses"] == {
        "completed": 3,
        "missing": 1,
        "failed": 0,
        "truncated": 0,
        "unsupported": 0,
    }
    assert summary["downstream_statuses"] == {
        "not_attempted": 1,
        "empty_text": 1,
        "parsed": 2,
        "rejected": 0,
    }
    assert summary["text_fidelity"] == {
        "exact_matches": 1,
        "exact_mismatches": 2,
        "unavailable": 1,
    }
    reading_order = _row(summary, "reading_order")
    assert reading_order["preserved"] == 1
    assert reading_order["changed"] == 1
    assert reading_order["unavailable"] == 2
    assert reading_order["unavailable_reasons"] == {"derived_contexts_unavailable": 2}

    features = _row(summary, "features")
    qty = require_object(features["quantity_value"], context="quantity_value")
    assert qty == {
        "reference": 2,
        "derived": 0,
        "retained": 0,
        "lost": 2,
        "introduced": 0,
        "retention_fraction": 0.0,
    }
    clocks = require_object(features["clock"], context="clock")
    assert clocks["reference"] == 4
    assert clocks["retained"] == 4
    assert clocks["retention_fraction"] == 1.0

    chronology = _row(summary, "chronology")
    assert chronology["not_requested"] == 2
    assert chronology["statuses"] == {
        "not_requested": 2,
        "scored": 2,
        "reference_identity_ambiguous": 0,
        "derived_identity_ambiguous": 0,
        "derived_unavailable": 0,
        "no_reference_pairs": 0,
    }
    assert chronology["reference_pairs"] == 2
    assert chronology["retained_pairs"] == 2
    assert chronology["lost_pairs"] == 0
    assert chronology["unscorable_pairs"] == 0
    assert chronology["introduced_pairs"] == 0
    assert chronology["introduced_pairs_unavailable_cases"] == 0
    assert chronology["certainty_changes"] == 0
    assert chronology["retention_fraction"] == 1.0

    assert summary["summary_fingerprint"] == fingerprint(
        {key: value for key, value in summary.items() if key != "summary_fingerprint"}
    )
    permuted = summarise_document_loss([empty, missing, exact, reordered])
    assert permuted["summary_fingerprint"] == summary["summary_fingerprint"]


def test_summarise_document_loss_zero_denominators_and_unavailable_chronology() -> None:
    admin = _compare_case(
        "admin",
        "Administrative checklist completed.",
        "Administrative checklist completed.",
        chronology=True,
    )
    absent_chrono = _compare_case(
        "absent", FIRST + "\n" + SECOND, None, status="missing", chronology=True
    )
    summary = summarise_document_loss([admin, absent_chrono])
    qty = require_object(_row(summary, "features")["quantity_value"], context="quantity_value")
    assert qty["reference"] == 0
    assert qty["retention_fraction"] is None
    reading_order = _row(summary, "reading_order")
    assert reading_order["unavailable_reasons"] == {
        "no_reference_contexts": 1,
        "derived_contexts_unavailable": 1,
    }
    chronology = _row(summary, "chronology")
    assert chronology["reference_pairs"] == 1
    assert chronology["retained_pairs"] == 0
    assert chronology["lost_pairs"] == 1
    assert chronology["introduced_pairs"] == 0
    assert chronology["introduced_pairs_unavailable_cases"] == 1
    assert chronology["retention_fraction"] == 0.0


def test_summarise_document_loss_zero_chronology_denominator_is_none() -> None:
    summary = summarise_document_loss(
        [_compare_case("c1", "[Patient A] received 5 mg.", None, status="missing")]
    )
    assert _row(summary, "chronology")["retention_fraction"] is None


@pytest.mark.parametrize(
    "bad_input",
    [
        [],
        "not-a-list",
        ["not-a-dict"],
    ],
)
def test_summarise_document_loss_rejects_invalid_container(bad_input: object) -> None:
    with pytest.raises(ValueError, match="invalid synthetic document comparison"):
        summarise_document_loss(bad_input)


def test_summarise_document_loss_rejects_duplicate_tampered_and_invalid_receipts() -> None:
    first = _compare_case("dup", "[Patient A] received 5 mg.", "[Patient A] received 5 mg.")
    with pytest.raises(ValueError, match="invalid synthetic document comparison"):
        summarise_document_loss([first, deepcopy(first)])

    tampered = deepcopy(first)
    tampered["extraction_status"] = "failed"
    with pytest.raises(ValueError, match="invalid synthetic document comparison"):
        summarise_document_loss([tampered])

    wrong_schema = deepcopy(first)
    wrong_schema["schema_version"] = "document-information-loss-0.9"
    wrong_schema["result_fingerprint"] = fingerprint(
        {key: value for key, value in wrong_schema.items() if key != "result_fingerprint"}
    )
    with pytest.raises(ValueError, match="invalid synthetic document comparison"):
        summarise_document_loss([wrong_schema])

    claimed_clinical = deepcopy(first)
    claimed_clinical["clinical_accuracy_established"] = True
    claimed_clinical["result_fingerprint"] = fingerprint(
        {key: value for key, value in claimed_clinical.items() if key != "result_fingerprint"}
    )
    with pytest.raises(ValueError, match="invalid synthetic document comparison"):
        summarise_document_loss([claimed_clinical])

    wrong_privacy = deepcopy(first)
    wrong_privacy["privacy_mode"] = "clinical"
    wrong_privacy["result_fingerprint"] = fingerprint(
        {key: value for key, value in wrong_privacy.items() if key != "result_fingerprint"}
    )
    with pytest.raises(ValueError, match="invalid synthetic document comparison"):
        summarise_document_loss([wrong_privacy])
