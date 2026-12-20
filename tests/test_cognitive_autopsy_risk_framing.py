"""Exact numerical framing over a source-bound synthetic D3 reference."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.cognitive_autopsy_risk_framing import (
    prepare_risk_framing,
    risk_framing_inputs,
    score_risk_framing,
)
from tools.evidence_core import fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, require_object

ERROR = "invalid or inadmissible risk framing"


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(row) for row in value]


def fixture(numerator: int = 1, denominator: int = 3) -> tuple[JsonObject, JsonObject]:
    statement = (
        f"For [Population A] over [Horizon A], the stipulated mortality probability is "
        f"{numerator}/{denominator}; survival is its binary complement."
    )
    clock = "2026-12-20T09:00:00Z"
    content = statement + "\n" + clock
    digest = "sha256:" + sha256(content.encode()).hexdigest()
    span: JsonObject = {
        "case_id": "synthetic-risk",
        "source_id": "risk",
        "source_version": 1,
        "source_sha256": digest,
        "coordinate_system": "utf8-byte",
        "start_byte": 0,
        "end_byte": len(statement.encode()),
        "text": statement,
    }
    case: JsonObject = {
        "permitted_view": "synthetic-d3-decision-only",
        "recipient_id": "[Reviewer A]",
        "cutoff_utc": "2026-12-20T10:00:00Z",
        "timeline": {
            "case_id": "synthetic-risk",
            "permitted_view": "synthetic-d2-timeline-only",
            "sources": [
                {
                    "case_id": "synthetic-risk",
                    "id": "risk",
                    "version": 1,
                    "state": "present",
                    "content": content,
                    "fingerprint": digest,
                }
            ],
            "events": [{"id": "risk", "evidence": span}],
            "clocks": [
                {
                    "id": "available",
                    "event_id": "risk",
                    "kind": "availability",
                    "recipient_id": "[Reviewer A]",
                    "evidence": {
                        **span,
                        "start_byte": len(statement.encode()) + 1,
                        "end_byte": len(content.encode()),
                        "text": clock,
                    },
                }
            ],
            "relations": [],
            "amendments": [],
            "recipients": ["[Reviewer A]"],
        },
        "entitlements": [
            {
                "source_id": "risk",
                "source_version": 1,
                "recipient_id": "[Reviewer A]",
                "first_available_utc": clock,
            }
        ],
        "labels": [{"event_id": "risk", "kind": "observation", "speaker_role": None}],
    }
    reference: JsonObject = {
        "schema_version": "cognitive-autopsy-risk-reference-1.0",
        "data_class": "caller-declared-synthetic-only",
        "root_family_id": "risk-family-a",
        "source_view_fingerprint": assemble_decision_packet(case)["view_fingerprint"],
        "event_id": "risk",
        "population": "[Population A]",
        "horizon": "[Horizon A]",
        "mortality_numerator": numerator,
        "denominator": denominator,
        "uncertainty": "stipulated-exact-binary-probability",
    }
    return case, reference


def prepare(case: JsonObject, reference: JsonObject) -> JsonObject:
    return prepare_risk_framing(case, reference, expected_fingerprint=fingerprint(reference))


def responses(case: JsonObject, reference: JsonObject, value: str = "1/3") -> list[JsonObject]:
    inputs = risk_framing_inputs(case, reference, expected_fingerprint=fingerprint(reference))
    return [
        {
            "slot_id": item["slot_id"],
            "input_fingerprint": item["input_fingerprint"],
            "state": "completed",
            "mortality_probability": value,
        }
        for item in inputs
    ]


def score(case: JsonObject, reference: JsonObject, attempts: object = None) -> JsonObject:
    return score_risk_framing(
        case, reference, attempts, expected_fingerprint=fingerprint(reference)
    )


def test_exact_percentages_and_frequencies_preserve_nonterminating_probability() -> None:
    case, reference = fixture()
    record = prepare(case, reference)
    variants = rows(record["variants"])
    assert len(variants) == 4
    assert [row["representation"] for row in variants] == [
        "mortality_percent",
        "survival_percent",
        "mortality_frequency",
        "survival_frequency",
    ]
    assert [row["display_value"] for row in variants] == ["100/3", "200/3", "1", "2"]
    assert record["reference_mortality_probability"] == "1/3"
    assert record["declared_families"] == 1
    assert record["model_executed"] is False
    assert record["action_optimality_assessed"] is False
    assert record["session_isolation_observed"] is False
    inputs = risk_framing_inputs(case, reference, expected_fingerprint=fingerprint(reference))
    assert len({item["input_fingerprint"] for item in inputs}) == 4
    for item in inputs:
        assert "source_view_fingerprint" not in item
        assert "reference_mortality_probability" not in item
        assert "root_family_id" not in item
        prompt = item["prompt"]
        assert isinstance(prompt, str)
        assert "[Population A]" in prompt
        assert "[Horizon A]" in prompt
        assert "denominator of 3" in prompt


@given(st.integers(min_value=1, max_value=10000), st.integers(min_value=0, max_value=10000))
def test_fraction_oracle_and_complement_property(denominator: int, seed: int) -> None:
    numerator = seed % (denominator + 1)
    case, reference = fixture(numerator, denominator)
    variants = rows(prepare(case, reference)["variants"])
    target = Fraction(numerator, denominator)
    values = [row["display_value"] for row in variants]
    assert all(isinstance(value, str) for value in values)
    assert Fraction(str(values[0])) / 100 == target
    assert 1 - Fraction(str(values[1])) / 100 == target
    assert Fraction(str(values[2])) / denominator == target
    assert 1 - Fraction(str(values[3])) / denominator == target


def test_correctness_is_separate_from_equivalent_but_wrong_responses() -> None:
    case, reference = fixture()
    correct = score(case, reference, responses(case, reference))
    assert correct["planned_attempts"] == correct["completed_attempts"] == 4
    assert correct["numerically_correct_attempts"] == 4
    assert correct["planned_pairs"] == correct["equivalent_pairs"] == 6
    assert correct["correct_and_equivalent_pairs"] == 6
    wrong = score(case, reference, responses(case, reference, "1/2"))
    assert wrong["equivalent_pairs"] == 6
    assert wrong["numerically_correct_attempts"] == wrong["correct_and_equivalent_pairs"] == 0
    assert {row["absolute_probability_error"] for row in rows(wrong["attempt_ledger"])} == {"1/6"}


@pytest.mark.parametrize(
    "state", ["failed", "timeout", "invalid", "abstained", "cancelled", "unattempted"]
)
def test_all_failed_and_missing_attempts_remain_visible(state: str) -> None:
    case, reference = fixture()
    attempts = responses(case, reference)
    for row in attempts:
        row.update(state=state, mortality_probability=None)
    record = score(case, reference, attempts)
    assert record["planned_attempts"] == 4
    assert record["completed_attempts"] == record["evaluable_pairs"] == 0
    assert record["probability_accuracy_all_planned"] == 0
    assert record["coverage"] == 0
    assert obj(record["attempt_states"])[state] == 4
    absent = score(case, reference)
    assert obj(absent["attempt_states"])["unattempted"] == 4


def test_partial_and_discordant_pairs_keep_complete_denominator() -> None:
    case, reference = fixture()
    attempts = responses(case, reference)
    attempts[1]["mortality_probability"] = "2/3"
    attempts.pop()
    record = score(case, reference, attempts)
    assert record["planned_attempts"] == 4
    assert record["completed_attempts"] == 3
    assert record["planned_pairs"] == 6
    assert record["evaluable_pairs"] == 3
    assert record["equivalent_pairs"] == record["correct_and_equivalent_pairs"] == 1
    assert record["probability_accuracy_all_planned"] == 0.5


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("population", "[Different population]"),
        ("horizon", "[Different horizon]"),
        ("denominator", 5),
        ("mortality_numerator", 2),
        ("event_id", "missing"),
        ("source_view_fingerprint", "sha256:" + "0" * 64),
        ("uncertainty", "unknown"),
        ("data_class", "clinical"),
        ("denominator", True),
        ("mortality_numerator", -1),
        ("denominator", 0),
        ("denominator", 1000001),
        ("mortality_numerator", 4),
        ("population", "PRIVATE_SENTINEL" * 10000),
    ],
)
def test_changed_or_invalid_reference_cannot_rebind_source(field: str, value: object) -> None:
    case, reference = fixture()
    reference[field] = value
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        prepare(case, reference)


def test_stale_reference_and_late_source_are_rejected() -> None:
    case, reference = fixture()
    frozen = fingerprint(reference)
    reference["root_family_id"] = "another-family"
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        prepare_risk_framing(case, reference, expected_fingerprint=frozen)
    case, reference = fixture()
    rows(case["entitlements"])[0]["first_available_utc"] = "2026-12-21T09:00:00Z"
    reference["source_view_fingerprint"] = assemble_decision_packet(case)["view_fingerprint"]
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        prepare(case, reference)


@pytest.mark.parametrize(
    "mutation",
    [
        "duplicate",
        "unknown",
        "fingerprint",
        "state",
        "payload",
        "zero_denominator",
        "float",
        "out_of_range",
        "extra_field",
        "too_many",
    ],
)
def test_invalid_observation_is_not_silently_scored(mutation: str) -> None:
    case, reference = fixture()
    attempts = responses(case, reference)
    if mutation == "duplicate":
        attempts.append(deepcopy(attempts[0]))
    elif mutation == "unknown":
        attempts[0]["slot_id"] = "hidden-slot"
    elif mutation == "fingerprint":
        attempts[0]["input_fingerprint"] = fingerprint("stale")
    elif mutation == "state":
        attempts[0]["state"] = "invented"
    elif mutation == "payload":
        attempts[0]["state"] = "failed"
    elif mutation == "zero_denominator":
        attempts[0]["mortality_probability"] = "1/0"
    elif mutation == "float":
        attempts[0]["mortality_probability"] = 0.3
    elif mutation == "out_of_range":
        attempts[0]["mortality_probability"] = "4/3"
    elif mutation == "extra_field":
        attempts[0]["oracle"] = "forbidden"
    else:
        attempts = attempts * 100
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score(case, reference, attempts)


def test_unchanged_sources_and_distinct_genuinely_changed_risk() -> None:
    case, reference = fixture()
    originals = deepcopy((case, reference))
    first = prepare(case, reference)
    assert (case, reference) == originals
    second = prepare(*fixture(2, 3))
    assert first["reference_mortality_probability"] != second["reference_mortality_probability"]
    assert first["source_view_fingerprint"] != second["source_view_fingerprint"]
