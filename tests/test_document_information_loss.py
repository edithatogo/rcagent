"""Fixed-denominator regression checks for ingestion changes to existing D1/D2."""

from __future__ import annotations

from hashlib import sha256

import pytest

from tools.document_information_loss import compare_document_text
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, require_object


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


FIRST = '[RN A] performed "first" at 2024-04-14T09:00Z.'
SECOND = '[RN A] performed "second" at 2024-04-14T10:00Z.'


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
    assert _row(result, "derived")["bytes"] > 0


def test_multibyte_derivative_has_fresh_verified_spans() -> None:
    original = "Café 🧪: [Patient A] received 5 mg."
    result = _compare(original, original.replace("Café", "Cafe"))
    extraction = require_object(_row(result, "derived")["d1"], context="d1")
    observations = extraction["observations"]
    assert isinstance(observations, list)
    assert observations
    observation = require_object(observations[0], context="observation")
    raw = original.replace("Café", "Cafe").encode()
    start, end = observation["start_byte"], observation["end_byte"]
    assert isinstance(start, int) and isinstance(end, int)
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
