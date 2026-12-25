"""Synthetic CAW09 source, semantic and attempt-boundary regression checks."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.cognitive_autopsy_support import (
    assess_support,
    support_control_inputs,
    support_inputs,
)
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, require_object

POSITIVE = "[Subject A] has [Property X] at [Time T]."
NEGATIVE = "[Subject A] does not have [Property X] at [Time T]."
ERROR = "invalid or inadmissible support assessment"
AVAILABLE = "2026-12-20T09:00:00Z"


def obj(value: object) -> JsonObject:
    return require_object(value, context="fixture")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(row) for row in value]


def case(texts: tuple[str, ...] = (POSITIVE,), *, late_last: bool = False) -> JsonObject:
    sources: list[JsonObject] = []
    events: list[JsonObject] = []
    clocks: list[JsonObject] = []
    entitlements: list[JsonObject] = []
    labels: list[JsonObject] = []
    for i, text in enumerate(texts):
        sid = f"source-{i}"
        clock = "2026-12-20T11:00:00Z" if late_last and i == len(texts) - 1 else AVAILABLE
        content = text + "\n" + clock
        digest = "sha256:" + sha256(content.encode()).hexdigest()
        source: JsonObject = {
            "case_id": "synthetic-support",
            "id": sid,
            "version": 1,
            "state": "present",
            "content": content,
            "fingerprint": digest,
        }
        binding: JsonObject = {
            "case_id": "synthetic-support",
            "source_id": sid,
            "source_version": 1,
            "source_sha256": digest,
            "coordinate_system": "utf8-byte",
            "start_byte": 0,
            "end_byte": len(text.encode()),
            "text": text,
        }
        sources.append(source)
        events.append({"id": f"event-{i}", "evidence": binding})
        clocks.append(
            {
                "id": f"clock-{i}",
                "event_id": f"event-{i}",
                "kind": "availability",
                "recipient_id": "[Reviewer A]",
                "evidence": {
                    **binding,
                    "start_byte": len(text.encode()) + 1,
                    "end_byte": len(content.encode()),
                    "text": clock,
                },
            }
        )
        entitlements.append(
            {
                "source_id": sid,
                "source_version": 1,
                "recipient_id": "[Reviewer A]",
                "first_available_utc": AVAILABLE,
            }
        )
        labels.append({"event_id": f"event-{i}", "kind": "observation", "speaker_role": None})
    return {
        "permitted_view": "synthetic-d3-decision-only",
        "recipient_id": "[Reviewer A]",
        "cutoff_utc": "2026-12-20T10:00:00Z",
        "timeline": {
            "case_id": "synthetic-support",
            "permitted_view": "synthetic-d2-timeline-only",
            "sources": sources,
            "recipients": ["[Reviewer A]"],
            "events": events,
            "clocks": clocks,
            "relations": [],
            "amendments": [],
        },
        "entitlements": entitlements,
        "labels": labels,
    }


def claim(raw: JsonObject, text: str = POSITIVE) -> list[JsonObject]:
    event = assemble_decision_packet(raw)["events"][0]
    return [
        {
            "id": "claim-0",
            "text": text,
            "citations": [{"event_id": event["event_id"], "evidence": deepcopy(event["evidence"])}],
        }
    ]


def profile() -> JsonObject:
    return {
        "schema_version": "cognitive-autopsy-support-profile-1.0",
        "model_fingerprint": fingerprint("synthetic-model-declaration"),
        "calibration_fingerprint": fingerprint("synthetic-threshold-declaration"),
        "calibration_status": "declared_not_empirically_verified",
        "minimum_probability": 0.8,
        "minimum_margin": 0.2,
    }


def prediction(
    raw: JsonObject, claims: list[JsonObject], probabilities: object = None
) -> JsonObject:
    item = support_inputs(raw, assemble_decision_packet(raw), claims)[0]
    return {
        "claim_id": claims[0]["id"],
        "input_fingerprint": item["input_fingerprint"],
        "profile_fingerprint": fingerprint(profile()),
        "state": "completed",
        "probabilities": probabilities
        or {"supported": 0.9, "contradicted": 0.05, "insufficient": 0.05},
    }


def assess(raw: JsonObject, claims: list[JsonObject], predictions: object = None) -> JsonObject:
    kwargs: dict[str, object] = {}
    if predictions is not None:
        kwargs = {
            "predictions": predictions,
            "profile": profile(),
            "expected_profile_fingerprint": fingerprint(profile()),
        }
    return assess_support(raw, assemble_decision_packet(raw), claims, **kwargs)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (POSITIVE, "supported"),
        (NEGATIVE, "contradicted"),
        ("[Subject B] has [Property X] at [Time T].", "insufficient"),
        ("[Subject A] has [Property Y] at [Time T].", "insufficient"),
        ("[Subject A] has [Property X] at [Time U].", "insufficient"),
        ("No concern was documented.", "insufficient"),
    ],
)
def test_controlled_assertions_require_same_subject_property_and_time(
    text: str, expected: str
) -> None:
    raw = case()
    result = assess(raw, claim(raw, text))
    assert rows(result["results"])[0]["baseline_label"] == expected
    assert result["supplied_attempts"] == 0
    assert result["model_execution_verified"] is False


def test_conflicting_uncited_visible_assertion_prevents_false_support() -> None:
    raw = case((POSITIVE, NEGATIVE))
    claims = claim(raw)
    result = rows(assess(raw, claims, [prediction(raw, claims)])["results"])[0]
    assert result["baseline_label"] == result["checked_candidate_label"] == "insufficient"
    assert result["gate_reason"] == "conflicting_visible_assertions"
    assert len(rows(support_inputs(raw, assemble_decision_packet(raw), claims)[0]["events"])) == 2


def test_unrelated_exact_citation_cannot_borrow_uncited_support() -> None:
    raw = case(("[Subject B] has [Property Y] at [Time U].", POSITIVE))
    claims = claim(raw)
    result = rows(assess(raw, claims, [prediction(raw, claims)])["results"])[0]
    assert result["baseline_label"] == result["checked_candidate_label"] == "insufficient"
    assert result["baseline_reason"] == "no_cited_matching_assertion"


def test_hypothesis_control_is_independent_of_original_evidence() -> None:
    left, right = case((POSITIVE,)), case((NEGATIVE,))
    first = support_control_inputs(
        left, assemble_decision_packet(left), claim(left), control="hypothesis_only"
    )
    second = support_control_inputs(
        right, assemble_decision_packet(right), claim(right), control="hypothesis_only"
    )
    assert first == second
    assert "source_view_fingerprint" not in first[0]
    assert "recipient_id" not in first[0]
    assert "cutoff_utc" not in first[0]


def test_shuffled_control_is_independent_of_original_evidence() -> None:
    left, right = case((POSITIVE,)), case((NEGATIVE,))
    donor = case(("[Subject Z] has [Property Z] at [Time Z].",))
    outputs = [
        support_control_inputs(
            raw,
            assemble_decision_packet(raw),
            claim(raw),
            control="shuffled_evidence",
            donor_case=donor,
            donor_packet=assemble_decision_packet(donor),
        )
        for raw in (left, right)
    ]
    assert outputs[0] == outputs[1]


def test_future_text_is_noninterfering() -> None:
    left, right = (
        case((POSITIVE, "hidden-old"), late_last=True),
        case((POSITIVE, "hidden-new"), late_last=True),
    )
    claims = claim(left)
    assert support_inputs(left, assemble_decision_packet(left), claims) == support_inputs(
        right, assemble_decision_packet(right), claims
    )
    assert assess(left, claims) == assess(right, claims)


@pytest.mark.parametrize(
    "field",
    [
        "source_id",
        "source_version",
        "source_sha256",
        "start_byte",
        "end_byte",
        "text",
        "coordinate_system",
    ],
)
def test_exact_binding_mutations_are_unresolved(field: str) -> None:
    raw = case()
    claims = claim(raw)
    citation = rows(claims[0]["citations"])[0]
    obj(citation["evidence"])[field] = "wrong"
    item = support_inputs(raw, assemble_decision_packet(raw), claims)[0]
    assert item["citation_status"] == "unresolved_binding"
    assert item["cited_event_ids"] == []
    assert "wrong" not in canonical_bytes(item).decode()
    observed = prediction(raw, claims)
    assert (
        rows(assess(raw, claims, [observed])["results"])[0]["checked_candidate_label"]
        == "insufficient"
    )


def test_unavailable_and_missing_references_are_opaque() -> None:
    raw = case((POSITIVE, NEGATIVE), late_last=True)
    outputs: list[list[JsonObject]] = []
    for eid in ("event-1", "not-a-source"):
        claims = claim(raw)
        claims[0]["citations"] = [{"event_id": eid, "evidence": {"text": "hidden"}}]
        outputs.append(support_inputs(raw, assemble_decision_packet(raw), claims))
    assert outputs[0] == outputs[1]


def test_uncited_claim_cannot_be_promoted() -> None:
    raw = case()
    claims = claim(raw)
    claims[0]["citations"] = []
    assert (
        rows(assess(raw, claims, [prediction(raw, claims)])["results"])[0][
            "checked_candidate_label"
        ]
        == "insufficient"
    )


@pytest.mark.parametrize("mutation", ["packet", "recipient", "cutoff", "claim", "citation"])
def test_forgery_and_duplicate_identities_rejected(mutation: str) -> None:
    raw = case()
    packet = assemble_decision_packet(raw)
    claims = claim(raw)
    if mutation == "packet":
        packet["events"] = []
    elif mutation == "recipient":
        raw["recipient_id"] = "[Reviewer B]"
    elif mutation == "cutoff":
        raw["cutoff_utc"] = "2026-12-20T08:00:00Z"
    elif mutation == "claim":
        claims.append(deepcopy(claims[0]))
    else:
        claims[0]["citations"] = rows(claims[0]["citations"]) * 2
    with pytest.raises(ValueError, match=ERROR):
        support_inputs(raw, packet, claims)


@pytest.mark.parametrize(
    ("scores", "expected"),
    [
        ({"supported": 0.9, "contradicted": 0.05, "insufficient": 0.05}, "supported"),
        ({"supported": 0.05, "contradicted": 0.9, "insufficient": 0.05}, "insufficient"),
        ({"supported": 0.5, "contradicted": 0.5, "insufficient": 0}, "insufficient"),
        ({"supported": 0.7, "contradicted": 0.1, "insufficient": 0.2}, "insufficient"),
        ({"supported": 0.05, "contradicted": 0.05, "insufficient": 0.9}, "insufficient"),
    ],
)
def test_thresholds_and_symbolic_disagreement(scores: JsonObject, expected: str) -> None:
    raw = case()
    claims = claim(raw)
    result = rows(assess(raw, claims, [prediction(raw, claims, scores)])["results"])[0]
    assert result["checked_candidate_label"] == expected


def test_supplied_assessor_can_evaluate_language_outside_rules() -> None:
    raw = case(("A wholly synthetic narrative says the cue was present.",))
    claims = claim(raw, "The cue was described.")
    result = rows(assess(raw, claims, [prediction(raw, claims)])["results"])[0]
    assert result["baseline_label"] == "insufficient"
    assert result["checked_candidate_label"] == "supported"


@pytest.mark.parametrize("state", ["failed", "timeout", "invalid", "abstained"])
def test_all_failed_states_remain_in_denominator(state: str) -> None:
    raw = case()
    claims = claim(raw)
    claims.append({**deepcopy(claims[0]), "id": "claim-1"})
    record = prediction(raw, claims)
    record.update({"state": state, "probabilities": None})
    result = assess(raw, claims, [record])
    assert result["planned_claims"] == 2
    assert result["supplied_attempts"] == 1
    assert result["attempt_states"] == {state: 1, "unattempted": 1}
    assert all(row["checked_candidate_label"] == "insufficient" for row in rows(result["results"]))


@pytest.mark.parametrize(
    "bad",
    [
        {"supported": True, "contradicted": 0, "insufficient": 0},
        {"supported": float("nan"), "contradicted": 0, "insufficient": 0},
        {"supported": float("inf"), "contradicted": 0, "insufficient": 0},
        {"supported": -0.1, "contradicted": 0.1, "insufficient": 1},
        {"supported": 0.9, "contradicted": 0.1, "insufficient": 0.1},
        {"supported": 0.9, "contradicted": 0.1},
        {"supported": "0.9", "contradicted": 0.1, "insufficient": 0},
    ],
)
def test_invalid_probabilities_rejected(bad: JsonObject) -> None:
    raw = case()
    claims = claim(raw)
    with pytest.raises(ValueError, match=ERROR):
        assess(raw, claims, [prediction(raw, claims, bad)])


@pytest.mark.parametrize("field", ["claim_id", "input_fingerprint", "profile_fingerprint", "state"])
def test_observation_binding_rejected(field: str) -> None:
    raw = case()
    claims = claim(raw)
    record = prediction(raw, claims)
    record[field] = "wrong"
    with pytest.raises(ValueError, match=ERROR):
        assess(raw, claims, [record])


def test_duplicate_attempts_rejected() -> None:
    raw = case()
    claims = claim(raw)
    observed = prediction(raw, claims)
    with pytest.raises(ValueError, match=ERROR):
        assess(raw, claims, [observed, deepcopy(observed)])


@pytest.mark.parametrize(
    "field", ["minimum_probability", "minimum_margin", "model_fingerprint", "calibration_status"]
)
def test_profile_frozen_binding(field: str) -> None:
    raw = case()
    claims = claim(raw)
    changed = profile()
    changed[field] = "changed"
    with pytest.raises(ValueError, match=ERROR):
        assess_support(
            raw,
            assemble_decision_packet(raw),
            claims,
            predictions=[],
            profile=changed,
            expected_profile_fingerprint=fingerprint(profile()),
        )


@pytest.mark.parametrize("control", ["hypothesis_only", "evidence_only", "shuffled_evidence"])
def test_controls_are_separate_inputs_and_cannot_be_admitted(control: str) -> None:
    raw = case()
    donor = case((NEGATIVE,))
    claims = claim(raw)
    kwargs: dict[str, object] = (
        {"donor_case": donor, "donor_packet": assemble_decision_packet(donor)}
        if control == "shuffled_evidence"
        else {}
    )
    controls = support_control_inputs(
        raw, assemble_decision_packet(raw), claims, control=control, **kwargs
    )
    control_input = controls[0]
    assert control_input["citation_status"] == "diagnostic_only"
    if control == "hypothesis_only":
        assert control_input["events"] == []
    elif control == "evidence_only":
        assert control_input["claim_text"] == ""
    else:
        assert (
            rows(control_input["events"])[0]["evidence"]
            != rows(support_inputs(raw, assemble_decision_packet(raw), claims)[0]["events"])[0][
                "evidence"
            ]
        )
    observed = prediction(raw, claims)
    observed["input_fingerprint"] = control_input["input_fingerprint"]
    with pytest.raises(ValueError, match=ERROR):
        assess(raw, claims, [observed])


def test_unbound_or_identical_shuffled_donor_rejected() -> None:
    raw = case()
    packet = assemble_decision_packet(raw)
    with pytest.raises(ValueError, match=ERROR):
        support_control_inputs(
            raw,
            packet,
            claim(raw),
            control="shuffled_evidence",
            donor_case=raw,
            donor_packet=packet,
        )
    with pytest.raises(ValueError, match=ERROR):
        support_control_inputs(raw, packet, claim(raw), control="unexpected")


@pytest.mark.parametrize(
    "bad", [[], None, "x", [{"id": "x", "text": "x", "citations": [], "extra": "x"}]]
)
def test_malformed_claims_rejected(bad: object) -> None:
    raw = case()
    with pytest.raises(ValueError, match=ERROR):
        support_inputs(raw, assemble_decision_packet(raw), bad)


def test_size_and_depth_caps_precede_serialisation() -> None:
    raw = case()
    packet = assemble_decision_packet(raw)
    for huge in ("x" * 65_537, [{"x": "x"}] * 513, {str(i): i for i in range(65)}):
        with pytest.raises(ValueError, match=ERROR):
            support_inputs(raw, packet, huge)
    recursive: list[object] = []
    recursive.append(recursive)
    with pytest.raises(ValueError, match=ERROR):
        support_inputs(raw, packet, recursive)


@given(st.text(max_size=30))
def test_arbitrary_unmatched_text_is_not_a_contradiction(text: str) -> None:
    raw = case()
    claims = claim(raw, "Unmatched " + text)
    result = rows(assess(raw, claims)["results"])[0]
    assert result["baseline_label"] == "insufficient"
