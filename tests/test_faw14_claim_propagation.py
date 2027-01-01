"""Tests for bounded FAW14 claim admission and withdrawal propagation."""

from __future__ import annotations

import copy

import pytest

from tools.faw14_claim_propagation import (
    evaluate_claim_admission,
    propagate_source_events,
)
from tools.json_shapes import is_array, is_object


def _base_sources() -> list[dict[str, object]]:
    return [
        {"source_id": "src-1", "status": "active"},
        {"source_id": "src-2", "status": "active"},
        {"source_id": "src-3", "status": "active"},
    ]


def test_evaluate_claim_admission_distinguishes_statuses_and_omissions() -> None:
    sources = [
        {"source_id": "src-1", "status": "active"},
        {"source_id": "src-2", "status": "active"},
        {"source_id": "src-3", "status": "withdrawn"},
        {"source_id": "src-4", "status": "corrected", "superseded_by": "src-1"},
        {"source_id": "src-5", "status": "active"},
    ]
    claims: list[dict[str, object]] = [
        {
            "claim_id": "c-admitted",
            "supporting_source_ids": ["src-1"],
            "opposing_source_ids": [],
        },
        {
            "claim_id": "c-contested",
            "supporting_source_ids": ["src-1"],
            "opposing_source_ids": ["src-2"],
        },
        {
            "claim_id": "c-withdrawn",
            "supporting_source_ids": ["src-3"],
            "opposing_source_ids": [],
        },
        {
            "claim_id": "c-corrected",
            "supporting_source_ids": ["src-1", "src-4"],
            "opposing_source_ids": [],
        },
        {
            "claim_id": "c-empty",
            "supporting_source_ids": [],
            "opposing_source_ids": [],
        },
    ]

    result = evaluate_claim_admission(
        claims,
        sources,
        required_critical_source_ids=["src-1", "src-5"],
    )

    assert result["qualification_state"] == "unqualified_synthetic_software"
    assert result["authorises_clinical_action"] is False
    assert result["critical_omissions"] == ["src-5"]
    assert isinstance(result["audit_sha256"], str)
    assert result["audit_sha256"].startswith("sha256:")
    assert len(result["audit_sha256"]) == 71

    evaluations = result["claim_evaluations"]
    assert is_array(evaluations)
    by_id = {row["claim_id"]: row for row in evaluations if is_object(row)}
    assert by_id["c-admitted"]["admission_status"] == "admitted"
    assert by_id["c-contested"]["admission_status"] == "contested"
    assert by_id["c-contested"]["active_opposing_source_ids"] == ["src-2"]
    assert by_id["c-withdrawn"]["admission_status"] == "withdrawn_support"
    assert by_id["c-corrected"]["admission_status"] == "needs_review"
    assert by_id["c-empty"]["admission_status"] == "insufficient_evidence"


def test_evaluate_claim_admission_rejects_invalid_inputs() -> None:
    sources = _base_sources()

    with pytest.raises(ValueError, match="duplicate source_id"):
        evaluate_claim_admission([], [sources[0], sources[0]])

    with pytest.raises(ValueError, match="status"):
        evaluate_claim_admission([], [{"source_id": "s1", "status": "deleted"}])

    with pytest.raises(ValueError, match="source_id"):
        evaluate_claim_admission([], [{"source_id": "   ", "status": "active"}])

    claim = {"claim_id": "c1", "supporting_source_ids": ["src-1"]}
    with pytest.raises(ValueError, match="duplicate claim_id"):
        evaluate_claim_admission([claim, claim], sources)

    with pytest.raises(ValueError, match="unknown source_id"):
        evaluate_claim_admission(
            [{"claim_id": "c1", "supporting_source_ids": ["src-missing"]}],
            sources,
        )

    with pytest.raises(ValueError, match="unknown opposing source_id"):
        evaluate_claim_admission(
            [
                {
                    "claim_id": "c1",
                    "supporting_source_ids": ["src-1"],
                    "opposing_source_ids": ["src-missing"],
                }
            ],
            sources,
        )

    with pytest.raises(ValueError, match="unknown required critical source_id"):
        evaluate_claim_admission([], sources, required_critical_source_ids=["src-missing"])

    with pytest.raises(ValueError, match="must be a list of non-empty strings"):
        evaluate_claim_admission(
            [{"claim_id": "c1", "supporting_source_ids": "src-1"}],
            sources,
        )

    with pytest.raises(ValueError, match="claim_id"):
        evaluate_claim_admission([{"claim_id": "", "supporting_source_ids": []}], sources)


def test_propagate_source_events_traverses_transitively_and_retains_unaffected() -> None:
    sources = _base_sources()
    claims: list[dict[str, object]] = [
        {
            "claim_id": "c-root",
            "supporting_source_ids": ["src-1"],
            "depends_on_claim_ids": [],
        },
        {
            "claim_id": "c-derived",
            "supporting_source_ids": ["src-2"],
            "depends_on_claim_ids": ["c-root"],
        },
        {
            "claim_id": "c-independent",
            "supporting_source_ids": ["src-3"],
            "depends_on_claim_ids": [],
        },
    ]
    dependents: list[dict[str, object]] = [
        {
            "item_id": "view-1",
            "kind": "view",
            "source_claim_ids": ["c-derived"],
            "source_ids": [],
        },
        {
            "item_id": "export-1",
            "kind": "export",
            "source_claim_ids": [],
            "source_ids": ["src-1"],
        },
        {
            "item_id": "action-1",
            "kind": "action_justification",
            "source_claim_ids": ["c-root"],
            "source_ids": [],
        },
        {
            "item_id": "view-safe",
            "kind": "view",
            "source_claim_ids": ["c-independent"],
            "source_ids": ["src-3"],
        },
    ]
    events: list[dict[str, object]] = [
        {
            "event_id": "ev-1",
            "source_id": "src-1",
            "event_type": "withdrawal",
            "reason": "Source retracted after verification.",
        }
    ]

    snapshot_sources = copy.deepcopy(sources)
    snapshot_claims = copy.deepcopy(claims)
    snapshot_dependents = copy.deepcopy(dependents)
    snapshot_events = copy.deepcopy(events)

    result = propagate_source_events(sources, claims, dependents, events)

    # Inputs are never mutated.
    assert sources == snapshot_sources
    assert claims == snapshot_claims
    assert dependents == snapshot_dependents
    assert events == snapshot_events

    assert result["prior_history_mutated"] is False
    assert result["unaffected_outputs_retained"] is True
    assert result["authorises_clinical_action"] is False
    assert result["affected_source_ids"] == ["src-1"]
    assert result["affected_claim_ids"] == ["c-derived", "c-root"]
    assert result["unaffected_claim_ids"] == ["c-independent"]
    assert result["unaffected_dependent_ids"] == ["view-safe"]

    affected_deps = result["affected_dependents"]
    assert is_array(affected_deps)
    dep_ids = {row["item_id"] for row in affected_deps if is_object(row)}
    assert dep_ids == {"view-1", "export-1", "action-1"}
    assert isinstance(result["history_digest_sha256"], str)
    assert isinstance(result["result_sha256"], str)
    assert result["result_sha256"].startswith("sha256:")
    assert len(result["result_sha256"]) == 71


def test_propagate_source_events_handles_corrections_and_cycles() -> None:
    sources = [
        {"source_id": "src-1", "status": "active"},
        {"source_id": "src-2", "status": "active"},
    ]
    claims: list[dict[str, object]] = [
        {
            "claim_id": "c-a",
            "supporting_source_ids": ["src-1"],
            "depends_on_claim_ids": ["c-b"],
        },
        {
            "claim_id": "c-b",
            "supporting_source_ids": ["src-2"],
            "depends_on_claim_ids": ["c-a"],
        },
    ]
    dependents: list[dict[str, object]] = [
        {
            "item_id": "view-cyc",
            "kind": "view",
            "source_claim_ids": ["c-b"],
        }
    ]
    events: list[dict[str, object]] = [
        {
            "event_id": "ev-corr",
            "source_id": "src-1",
            "event_type": "correction",
            "reason": "Timestamp corrected by issuing unit.",
            "replacement_source_id": "src-2",
        },
        {
            "event_id": "ev-corr-no-repl",
            "source_id": "src-2",
            "event_type": "correction",
            "reason": "Minor wording clarification in place.",
        },
    ]

    result = propagate_source_events(sources, claims, dependents, events)
    assert result["affected_claim_ids"] == ["c-a", "c-b"]
    assert result["unaffected_claim_ids"] == []
    assert result["unaffected_dependent_ids"] == []
    updated_sources = result["updated_sources"]
    assert is_array(updated_sources)
    by_id = {row["source_id"]: row for row in updated_sources if is_object(row)}
    assert by_id["src-1"]["status"] == "corrected"
    assert by_id["src-1"]["superseded_by"] == "src-2"
    assert by_id["src-2"]["status"] == "corrected"
    assert "superseded_by" not in by_id["src-2"]


def test_propagate_source_events_rejects_invalid_inputs() -> None:
    sources = _base_sources()
    claims = [{"claim_id": "c1", "supporting_source_ids": ["src-1"]}]

    with pytest.raises(ValueError, match="unknown depends_on_claim_id"):
        propagate_source_events(
            sources,
            [
                {
                    "claim_id": "c1",
                    "supporting_source_ids": ["src-1"],
                    "depends_on_claim_ids": ["c-x"],
                }
            ],
            [],
            [],
        )

    dep = {"item_id": "v1", "kind": "view", "source_claim_ids": ["c1"]}
    with pytest.raises(ValueError, match="duplicate dependent item_id"):
        propagate_source_events(sources, claims, [dep, dep], [])

    with pytest.raises(ValueError, match="dependent kind"):
        propagate_source_events(
            sources,
            claims,
            [{"item_id": "v1", "kind": "unknown_kind", "source_claim_ids": ["c1"]}],
            [],
        )

    with pytest.raises(ValueError, match="unknown source_claim_id"):
        propagate_source_events(
            sources,
            claims,
            [{"item_id": "v1", "kind": "view", "source_claim_ids": ["c-missing"]}],
            [],
        )

    with pytest.raises(ValueError, match="unknown dependent source_id"):
        propagate_source_events(
            sources,
            claims,
            [{"item_id": "v1", "kind": "view", "source_ids": ["src-missing"]}],
            [],
        )

    ev = {
        "event_id": "ev-1",
        "source_id": "src-1",
        "event_type": "withdrawal",
        "reason": "Retracted.",
    }
    with pytest.raises(ValueError, match="duplicate event_id"):
        propagate_source_events(sources, claims, [], [ev, ev])

    with pytest.raises(ValueError, match="event_type"):
        propagate_source_events(
            sources,
            claims,
            [],
            [{"event_id": "ev-1", "source_id": "src-1", "event_type": "erase", "reason": "No."}],
        )

    with pytest.raises(ValueError, match="unknown event source_id"):
        propagate_source_events(
            sources,
            claims,
            [],
            [
                {
                    "event_id": "ev-1",
                    "source_id": "src-missing",
                    "event_type": "withdrawal",
                    "reason": "Missing.",
                }
            ],
        )

    with pytest.raises(ValueError, match="event reason"):
        propagate_source_events(
            sources,
            claims,
            [],
            [{"event_id": "ev-1", "source_id": "src-1", "event_type": "withdrawal", "reason": " "}],
        )
