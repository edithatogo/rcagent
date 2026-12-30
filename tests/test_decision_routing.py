"""Unit tests for bounded intake completeness and eligible routing (DM05.1)."""

from __future__ import annotations

from typing import cast

import pytest

from tools.decision_routing import (
    REQUIRED_COMPLETENESS_FIELDS,
    SCHEMA_VERSION,
    CandidateKind,
    ChoiceCandidate,
    IntakeRoutingInput,
    NoulSignal,
    evaluate_intake_routing,
)
from tools.json_shapes import is_object


def _complete_signals() -> tuple[NoulSignal, ...]:
    return tuple(
        NoulSignal(
            criterion=field,
            found_probability=0.9,
            threshold=0.5,
            source_anchor_id=f"src-{field}",
        )
        for field in REQUIRED_COMPLETENESS_FIELDS
    )


def test_complete_clean_intake_routes_permitted_candidates_only() -> None:
    payload = IntakeRoutingInput(
        intake_id="intake-001",
        completeness_signals=_complete_signals(),
        privacy_signals=(
            NoulSignal(
                criterion="patient_identifier",
                found_probability=0.1,
                threshold=0.5,
                source_anchor_id="src-pii-1",
            ),
        ),
        deterministic_pii_detected=False,
        candidates=(
            ChoiceCandidate(
                candidate_id="team-safety",
                kind="team",
                probability=0.82,
                permitted=True,
                owner="safety-office",
            ),
            ChoiceCandidate(
                candidate_id="skill-timeline",
                kind="skill",
                probability=0.91,
                permitted=True,
                owner="clinical-governance",
            ),
            ChoiceCandidate(
                candidate_id="tool-external-send",
                kind="tool",
                probability=0.99,
                permitted=False,
                owner="restricted-ops",
            ),
            ChoiceCandidate(
                candidate_id="team-low-prob",
                kind="team",
                probability=0.25,
                permitted=True,
                owner="triage",
            ),
            ChoiceCandidate(
                candidate_id="skill-unknown-prob",
                kind="skill",
                probability=None,
                permitted=True,
                owner=None,
            ),
        ),
    )

    result = evaluate_intake_routing(payload)

    assert result["schema_version"] == SCHEMA_VERSION
    assert result["intake_id"] == "intake-001"
    assert isinstance(result["digest"], str)
    assert result["digest"].startswith("sha256:")
    assert result["advisory_only"] is True
    assert result["tool_execution_permitted"] is False

    completeness = result["completeness"]
    assert is_object(completeness)
    assert completeness["incomplete_report"] is False
    assert completeness["missing_or_absent_fields"] == []
    assert completeness["unknown_fields"] == []

    privacy = result["privacy"]
    assert is_object(privacy)
    assert privacy["deterministic_pii_detected"] is False
    assert privacy["model_pii_suspected"] is False
    assert privacy["pii_review_required"] is False
    assert privacy["pii_cleared_by_model"] is False

    routing = result["routing"]
    assert is_object(routing)
    assert routing["selected_candidate_ids"] == ["skill-timeline", "team-safety"]
    blocked = routing["blocked_unauthorised_candidates"]
    assert isinstance(blocked, list)
    blocked_rows = cast(list[dict[str, object]], blocked)
    assert blocked_rows == [
        {
            "candidate_id": "tool-external-send",
            "kind": "tool",
            "probability": 0.99,
            "permitted": False,
            "owner": "restricted-ops",
            "reason": "unauthorised",
        }
    ]
    below = routing["below_threshold_or_unknown_candidates"]
    assert isinstance(below, list)
    below_rows = cast(list[dict[str, object]], below)
    assert [row["candidate_id"] for row in below_rows] == [
        "team-low-prob",
        "skill-unknown-prob",
    ]
    assert below_rows[1]["owner"] is None

    escalation = result["escalation"]
    assert is_object(escalation)
    assert escalation["urgent_escalation"] is False
    assert escalation["reasons"] == []


def test_high_confidence_cannot_clear_detected_pii_or_run_unauthorised_tool() -> None:
    payload = IntakeRoutingInput(
        intake_id="intake-pii-veto",
        completeness_signals=_complete_signals(),
        privacy_signals=(
            NoulSignal(
                criterion="patient_name",
                found_probability=0.0,
                threshold=0.5,
                source_anchor_id="src-pii-zero",
            ),
            NoulSignal(
                criterion="mrn",
                found_probability=0.01,
                threshold=0.5,
                source_anchor_id="src-mrn-low",
            ),
        ),
        deterministic_pii_detected=True,
        candidates=(
            ChoiceCandidate(
                candidate_id="tool-unauthorised-export",
                kind="tool",
                probability=1.0,
                permitted=False,
                owner="security",
            ),
        ),
    )

    result = evaluate_intake_routing(payload)

    privacy = result["privacy"]
    assert is_object(privacy)
    assert privacy["deterministic_pii_detected"] is True
    assert privacy["model_pii_suspected"] is False
    assert privacy["pii_review_required"] is True
    assert privacy["pii_cleared_by_model"] is False

    routing = result["routing"]
    assert is_object(routing)
    assert routing["selected_candidate_ids"] == []
    assert result["tool_execution_permitted"] is False
    blocked = routing["blocked_unauthorised_candidates"]
    assert isinstance(blocked, list)
    blocked_rows = cast(list[dict[str, object]], blocked)
    assert len(blocked_rows) == 1
    assert blocked_rows[0]["candidate_id"] == "tool-unauthorised-export"

    escalation = result["escalation"]
    assert is_object(escalation)
    assert escalation["urgent_escalation"] is True
    reasons = escalation["reasons"]
    assert isinstance(reasons, list)
    reason_list = cast(list[str], reasons)
    assert "deterministic_pii_detected" in reason_list
    assert "nil_or_insufficient_routing" in reason_list


def test_model_pii_suspicion_triggers_review_and_escalation() -> None:
    payload = IntakeRoutingInput(
        intake_id="intake-pii-model",
        completeness_signals=_complete_signals(),
        privacy_signals=(
            NoulSignal(
                criterion="dob",
                found_probability=0.5,
                threshold=0.5,
                source_anchor_id="src-dob",
            ),
        ),
        deterministic_pii_detected=False,
        candidates=(
            ChoiceCandidate(
                candidate_id="team-privacy",
                kind="team",
                probability=0.7,
                permitted=True,
                owner="privacy-officer",
            ),
        ),
    )

    result = evaluate_intake_routing(payload)
    privacy = result["privacy"]
    assert is_object(privacy)
    assert privacy["model_pii_suspected"] is True
    assert privacy["pii_review_required"] is True
    escalation = result["escalation"]
    assert is_object(escalation)
    assert escalation["urgent_escalation"] is True
    assert escalation["reasons"] == ["model_pii_suspected"]


def test_incomplete_and_unknown_completeness_fields_escalate() -> None:
    payload = IntakeRoutingInput(
        intake_id="intake-incomplete",
        completeness_signals=(
            NoulSignal(
                criterion="incident_summary",
                found_probability=0.8,
                threshold=0.5,
                source_anchor_id="src-1",
            ),
            NoulSignal(
                criterion="event_time",
                found_probability=0.49,
                threshold=0.5,
                source_anchor_id="src-2",
            ),
            NoulSignal(
                criterion="location",
                found_probability=None,
                threshold=0.5,
                source_anchor_id="src-3",
            ),
        ),
        privacy_signals=(),
        deterministic_pii_detected=False,
        candidates=(
            ChoiceCandidate(
                candidate_id="team-triage",
                kind="team",
                probability=0.8,
                permitted=True,
                owner="triage",
            ),
        ),
    )

    result = evaluate_intake_routing(payload)
    completeness = result["completeness"]
    assert is_object(completeness)
    assert completeness["incomplete_report"] is True
    assert completeness["missing_or_absent_fields"] == ["event_time"]
    assert completeness["unknown_fields"] == ["location", "actors"]
    escalation = result["escalation"]
    assert is_object(escalation)
    assert escalation["urgent_escalation"] is True
    assert escalation["reasons"] == ["incomplete_report"]


def test_nil_or_insufficient_withholds_selection_even_for_permitted_high_prob() -> None:
    payload = IntakeRoutingInput(
        intake_id="intake-nil",
        completeness_signals=_complete_signals(),
        privacy_signals=(),
        deterministic_pii_detected=False,
        candidates=(
            ChoiceCandidate(
                candidate_id="team-safety",
                kind="team",
                probability=0.95,
                permitted=True,
                owner="safety-office",
            ),
        ),
        nil_or_insufficient=True,
    )

    result = evaluate_intake_routing(payload)
    routing = result["routing"]
    assert is_object(routing)
    assert routing["selected_candidate_ids"] == []
    assert routing["nil_or_insufficient"] is True
    escalation = result["escalation"]
    assert is_object(escalation)
    assert escalation["urgent_escalation"] is True
    assert escalation["reasons"] == ["nil_or_insufficient_routing"]


def test_digest_is_deterministic_for_identical_inputs() -> None:
    payload = IntakeRoutingInput(
        intake_id="intake-det",
        completeness_signals=_complete_signals(),
        privacy_signals=(),
        deterministic_pii_detected=False,
        candidates=(
            ChoiceCandidate(
                candidate_id="team-a",
                kind="team",
                probability=0.6,
                permitted=True,
                owner="owner-a",
            ),
        ),
    )
    assert evaluate_intake_routing(payload)["digest"] == evaluate_intake_routing(payload)["digest"]


def test_validation_rejects_invalid_inputs() -> None:
    base_sig = _complete_signals()

    with pytest.raises(ValueError, match="non-empty"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="   ",
                completeness_signals=base_sig,
                privacy_signals=(),
                deterministic_pii_detected=False,
                candidates=(),
            )
        )

    with pytest.raises(ValueError, match="Duplicate"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="dup-comp",
                completeness_signals=(base_sig[0], base_sig[0]),
                privacy_signals=(),
                deterministic_pii_detected=False,
                candidates=(),
            )
        )

    with pytest.raises(ValueError, match="Duplicate"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="dup-priv",
                completeness_signals=base_sig,
                privacy_signals=(
                    NoulSignal("mrn", 0.1, 0.5, "a"),
                    NoulSignal("mrn", 0.2, 0.5, "b"),
                ),
                deterministic_pii_detected=False,
                candidates=(),
            )
        )

    with pytest.raises(ValueError, match="Duplicate"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="dup-cand",
                completeness_signals=base_sig,
                privacy_signals=(),
                deterministic_pii_detected=False,
                candidates=(
                    ChoiceCandidate("c1", "team", 0.8, True, "o"),
                    ChoiceCandidate("c1", "skill", 0.9, True, "o"),
                ),
            )
        )

    with pytest.raises(ValueError, match="kind"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="bad-kind",
                completeness_signals=base_sig,
                privacy_signals=(),
                deterministic_pii_detected=False,
                candidates=(ChoiceCandidate("c1", cast(CandidateKind, "invalid"), 0.8, True, "o"),),
            )
        )

    with pytest.raises(ValueError, match="probability"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="bad-prob",
                completeness_signals=(NoulSignal("incident_summary", 1.5, 0.5, "s"),),
                privacy_signals=(),
                deterministic_pii_detected=False,
                candidates=(),
            )
        )

    with pytest.raises(ValueError, match="probability"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="bool-prob",
                completeness_signals=(NoulSignal("incident_summary", cast(float, True), 0.5, "s"),),
                privacy_signals=(),
                deterministic_pii_detected=False,
                candidates=(),
            )
        )

    with pytest.raises(ValueError, match="threshold"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="bad-thr",
                completeness_signals=(NoulSignal("incident_summary", 0.5, 1.0, "s"),),
                privacy_signals=(),
                deterministic_pii_detected=False,
                candidates=(),
            )
        )

    with pytest.raises(ValueError, match="owner"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="bad-owner",
                completeness_signals=base_sig,
                privacy_signals=(),
                deterministic_pii_detected=False,
                candidates=(ChoiceCandidate("c1", "team", 0.8, True, "  "),),
            )
        )

    with pytest.raises(TypeError, match="bool"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="bad-bool",
                completeness_signals=base_sig,
                privacy_signals=(),
                deterministic_pii_detected=cast(bool, "yes"),
                candidates=(),
            )
        )

    with pytest.raises(ValueError, match="required_fields"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="empty-req",
                completeness_signals=base_sig,
                privacy_signals=(),
                deterministic_pii_detected=False,
                candidates=(),
                required_fields=(),
            )
        )

    with pytest.raises(ValueError, match="Duplicate required_fields"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="dup-req",
                completeness_signals=base_sig,
                privacy_signals=(),
                deterministic_pii_detected=False,
                candidates=(),
                required_fields=("incident_summary", "incident_summary"),
            )
        )

    with pytest.raises(ValueError, match="threshold"):
        evaluate_intake_routing(
            IntakeRoutingInput(
                intake_id="bool-thr",
                completeness_signals=(NoulSignal("incident_summary", 0.5, cast(float, True), "s"),),
                privacy_signals=(),
                deterministic_pii_detected=False,
                candidates=(),
            )
        )
