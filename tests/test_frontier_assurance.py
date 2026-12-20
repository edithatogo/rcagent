"""Composition invariants; independent Checkpoint B labels live in its frozen oracle."""

from __future__ import annotations

from copy import deepcopy

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tests.test_faw10_d3_decision_view import case_input
from tests.test_interface_actions import recommendation
from tools import frontier_assurance
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.frontier_assurance import (
    compose_packet,
    public_summary,
    reconcile_packet_change,
    recurrence_handoff,
    render_packet,
    research_handoff,
    retrieve_opposing_evidence,
)
from tools.json_shapes import JsonObject, is_array, require_object


def specification(case: object) -> JsonObject:
    return {
        "schema_version": "frontier-assurance-1.0",
        "view_fingerprint": assemble_decision_packet(case)["view_fingerprint"],
        "critical_event_ids": ["early"],
        "opposition": [],
        "outputs": [
            {"id": "view-one", "kind": "view", "claim_ids": ["claim-one"], "depends_on": []},
            {"id": "export-one", "kind": "export", "claim_ids": [], "depends_on": ["view-one"]},
            {
                "id": "action-one",
                "kind": "action_justification",
                "claim_ids": [],
                "depends_on": ["export-one"],
            },
        ],
        "repair_limit": 2,
    }


def candidates() -> list[JsonObject]:
    return [
        {
            "claim_id": "claim-one",
            "attempts": [{"event_id": "early", "statement": "Mother raised concerns about pain."}],
        }
    ]


def compose(case: object, spec: JsonObject, attempts: object) -> JsonObject:
    return compose_packet(
        case, spec, attempts, expected_specification_fingerprint=fingerprint(spec)
    )


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [require_object(row, context="test row") for row in value]


def test_replayed_quotes_outputs_and_metadata_only_export() -> None:
    case = case_input()
    spec = specification(case)
    original = deepcopy((case, spec, candidates()))
    result = compose(case, spec, candidates())
    assert result["status"] == "awaiting_authorised_review"
    assert result["clinical_qualification"] == "none"
    assert result["omitted_critical_event_ids"] == []
    assert result["useful_coverage"] == 1.0
    assert {row["status"] for row in rows(result["outputs"])} == {"current"}
    assert (case, spec, candidates()) == original
    rendered = render_packet(
        case, spec, candidates(), result, expected_specification_fingerprint=fingerprint(spec)
    )
    assert "Mother raised concerns about pain." in rendered
    assert "Later test result" not in rendered
    assert "Internal note intentionally" not in rendered
    summary = public_summary(
        case, spec, candidates(), result, expected_specification_fingerprint=fingerprint(spec)
    )
    assert "Mother" not in str(summary)
    assert "synthetic-decision-case" not in str(summary)
    assert summary["admitted_claim_count"] == 1


def test_repair_preserves_failure_without_exposing_unsupported_text() -> None:
    case = case_input()
    spec = specification(case)
    attempts = candidates()
    history = rows(attempts[0]["attempts"])
    attempts[0]["attempts"] = [{"event_id": "early", "statement": "UNSUPPORTED-CANARY"}, *history]
    result = compose(case, spec, attempts)
    claim = rows(result["claims"])[0]
    assert [row["status"] for row in rows(claim["attempts"])] == ["text_mismatch", "admitted_quote"]
    assert "UNSUPPORTED-CANARY" not in str(result)
    assert len(str(rows(claim["attempts"])[0]["candidate_fingerprint"])) == 71
    attempts[0]["attempts"] = [*history, *history]
    with pytest.raises(ValueError, match="invalid frontier assurance input"):
        compose(case, spec, attempts)


@pytest.mark.parametrize("identity", ["late", "not-present"])
def test_unavailable_evidence_cannot_be_repaired_or_disclosed(identity: str) -> None:
    case = case_input()
    spec = specification(case)
    attempt: JsonObject = {"event_id": identity, "statement": "HIDDEN-CANARY"}
    result = compose(case, spec, [{"claim_id": "claim-one", "attempts": [attempt]}])
    claim = rows(result["claims"])[0]
    assert claim["status"] == "withheld"
    assert rows(claim["attempts"])[0]["status"] == "not_in_decision_view"
    assert claim["event"] is None
    assert identity not in canonical_bytes(claim).decode()
    assert "HIDDEN-CANARY" not in str(result)
    with pytest.raises(ValueError, match="invalid frontier assurance input"):
        compose(
            case,
            spec,
            [
                {
                    "claim_id": "claim-one",
                    "attempts": [attempt, rows(candidates()[0]["attempts"])[0]],
                }
            ],
        )


def test_omitted_concern_and_all_abstain_are_incomplete() -> None:
    case = case_input()
    spec = specification(case)
    spec["critical_event_ids"] = []
    result = compose(
        case,
        spec,
        [{"claim_id": "claim-one", "attempts": [{"event_id": "early", "statement": "Wrong."}]}],
    )
    assert result["status"] == "incomplete"
    assert result["omitted_critical_event_ids"] == ["early"]
    assert result["useful_coverage"] == 0.0
    assert {row["status"] for row in rows(result["outputs"])} == {"withheld"}


def test_declared_opposition_is_retained_without_semantic_inference() -> None:
    case = case_input()
    case["cutoff_utc"] = "2026-11-17T13:00:00Z"
    spec = specification(case)
    spec["opposition"] = [{"event_id": "early", "opposing_event_ids": ["late"]}]
    result = compose(case, spec, candidates())
    assert [row["event_id"] for row in rows(result["opposing_evidence"])] == ["late"]
    assert result["opposition_basis"] == "caller-declared-not-semantic-adjudication"
    spec["opposition"] = [{"event_id": "early", "opposing_event_ids": ["missing"]}]
    with pytest.raises(ValueError, match="invalid frontier assurance input"):
        compose(case, spec, candidates())


@pytest.mark.parametrize(
    "change",
    ["digest", "extra", "budget", "duplicate", "cycle", "unknown_dependency", "wrong_kind"],
)
def test_bad_contracts_fail_closed(change: str) -> None:
    case = case_input()
    spec = specification(case)
    expected = fingerprint(spec)
    if change == "digest":
        expected = "sha256:" + "0" * 64
    elif change == "extra":
        spec["clinical_approval"] = True
    elif change == "budget":
        spec["repair_limit"] = True
    elif change == "duplicate":
        spec["critical_event_ids"] = ["early", "early"]
    elif change == "cycle":
        rows(spec["outputs"])[0]["depends_on"] = ["action-one"]
    elif change == "unknown_dependency":
        rows(spec["outputs"])[0]["depends_on"] = ["unknown"]
    else:
        rows(spec["outputs"])[0]["kind"] = "finding_accepted"
    if change != "digest":
        expected = fingerprint(spec)
    with pytest.raises(ValueError, match="invalid frontier assurance input"):
        compose_packet(case, spec, candidates(), expected_specification_fingerprint=expected)


def test_render_rejects_tampering_and_stale_source_bindings() -> None:
    case = case_input()
    spec = specification(case)
    result = compose(case, spec, candidates())
    rows(result["claims"])[0]["status"] = "accepted_finding"
    with pytest.raises(ValueError, match="invalid or stale frontier packet"):
        render_packet(
            case, spec, candidates(), result, expected_specification_fingerprint=fingerprint(spec)
        )
    case["cutoff_utc"] = "2026-11-17T13:00:00Z"
    with pytest.raises(ValueError, match="invalid frontier assurance input"):
        compose(case, spec, candidates())


def test_withdrawal_invalidates_transitive_outputs_and_preserves_history() -> None:
    old = case_input()
    old_spec = specification(old)
    current = deepcopy(old)
    timeline = require_object(current["timeline"], context="timeline")
    # D3 consumes the current admitted source ledger; withdrawn originals stay
    # in the previous snapshot, with all their active bindings removed here.
    timeline["sources"] = [row for row in rows(timeline["sources"]) if row["id"] != "a"]
    current["entitlements"] = [
        row for row in rows(current["entitlements"]) if row["source_id"] != "a"
    ]
    timeline["events"] = [row for row in rows(timeline["events"]) if row["id"] != "early"]
    timeline["clocks"] = [row for row in rows(timeline["clocks"]) if row["event_id"] != "early"]
    timeline["relations"] = []
    current["labels"] = [row for row in rows(current["labels"]) if row["event_id"] != "early"]
    current_spec = specification(current)
    current_spec["critical_event_ids"] = ["early"]
    before = deepcopy((old, current))
    change = reconcile_packet_change(
        old,
        old_spec,
        candidates(),
        current,
        current_spec,
        candidates(),
        expected_previous_fingerprint=fingerprint(old_spec),
        expected_current_fingerprint=fingerprint(current_spec),
    )
    assert change["invalidated_claim_ids"] == ["claim-one"]
    assert change["invalidated_output_ids"] == ["action-one", "export-one", "view-one"]
    assert change["source_change_kind"] == "source_or_entitlement_change"
    assert change["history_preserved"] is True
    assert (old, current) == before
    assert "Mother" not in str(change)
    assert "Mother" not in str(compose(current, current_spec, candidates()))


def test_research_handoff_preserves_uncertainty_and_has_no_external_action() -> None:
    case = case_input()
    spec = specification(case)
    result = research_handoff(
        case,
        spec,
        candidates(),
        evidence_budget=1,
        expected_specification_fingerprint=fingerprint(spec),
    )
    assert (
        require_object(result["process"], context="process")["display_order_is_temporal_evidence"]
        is False
    )
    assert result["external_action"] is False
    assert result["process_conformance_qualified"] is False
    assert result["effectiveness_inferred"] is False
    assert result["evidence_acquired"] == 0
    with pytest.raises(ValueError, match="evidence budget"):
        research_handoff(
            case,
            spec,
            candidates(),
            evidence_budget=True,
            expected_specification_fingerprint=fingerprint(spec),
        )


@given(st.permutations(["sources", "events", "clocks", "relations"]))
@settings(deadline=1000, max_examples=100)
def test_input_order_does_not_change_composition(order: list[str]) -> None:
    case = case_input()
    spec = specification(case)
    expected = compose(case, spec, candidates())
    timeline = require_object(case["timeline"], context="timeline")
    for key in order:
        value = timeline[key]
        assert is_array(value)
        value.reverse()
    assert compose(case, spec, candidates()) == expected


def test_opposing_retrieval_never_leaves_decision_view() -> None:
    case = case_input()
    spec = specification(case)
    result = retrieve_opposing_evidence(
        case,
        spec,
        ["Mother", "result"],
        expected_specification_fingerprint=fingerprint(spec),
    )
    assert [row["event_id"] for row in rows(result["matches"])] == ["early"]
    assert result["semantic_opposition_verified"] is False
    assert result["external_action"] is False
    assert "Later test result" not in str(result)


def test_recurrence_uses_existing_effectiveness_gate() -> None:
    case = case_input()
    action = recommendation()
    action["evidence_ids"] = ["early"]
    action["status"] = "implemented"
    action["effectiveness_state"] = "pending_evidence"
    result = recurrence_handoff(case, recurrence_input(action), evaluated_at="2026-12-20T00:00:00Z")
    assert result["source_bound_observation_count"] == 1
    assert result["effectiveness_inferred"] is False
    assert result["causal_effect_qualified"] is False
    action["effectiveness_state"] = "effective"
    with pytest.raises(ValueError, match="invalid recurrence handoff"):
        recurrence_handoff(case, recurrence_input(action), evaluated_at="2026-12-20T00:00:00Z")


def test_opposition_changes_invalidate_dependent_views() -> None:
    case = case_input()
    case["cutoff_utc"] = "2026-11-17T13:00:00Z"
    previous = specification(case)
    previous["opposition"] = [{"event_id": "early", "opposing_event_ids": ["late"]}]
    current = specification(case)
    change = reconcile_packet_change(
        case,
        previous,
        candidates(),
        case,
        current,
        candidates(),
        expected_previous_fingerprint=fingerprint(previous),
        expected_current_fingerprint=fingerprint(current),
    )
    assert change["invalidated_claim_ids"] == ["claim-one"]
    assert change["invalidated_output_ids"] == ["action-one", "export-one", "view-one"]


def test_unavailable_critical_account_remains_a_missing_obligation() -> None:
    case = case_input()
    spec = specification(case)
    spec["critical_event_ids"] = ["early", "unavailable-account"]
    result = compose(case, spec, candidates())
    assert result["status"] == "incomplete"
    assert result["useful_coverage"] == 0.5
    assert result["unavailable_critical_event_ids"] == ["unavailable-account"]
    handoff = research_handoff(
        case,
        spec,
        candidates(),
        evidence_budget=1,
        expected_specification_fingerprint=fingerprint(spec),
    )
    assert rows(handoff["proposed_questions"])[0]["event_id"] == "unavailable-account"
    reduced = specification(case)
    with pytest.raises(ValueError, match="retain unavailable critical obligations"):
        reconcile_packet_change(
            case,
            spec,
            candidates(),
            case,
            reduced,
            candidates(),
            expected_previous_fingerprint=fingerprint(spec),
            expected_current_fingerprint=fingerprint(reduced),
        )


def test_output_bounds_apply_before_specification_serialisation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    case = case_input()
    spec = specification(case)
    spec["outputs"] = rows(spec["outputs"]) * 22
    expected = fingerprint(spec)

    def unexpected_fingerprint(value: object) -> str:
        raise AssertionError("unvalidated specification reached serialisation")

    monkeypatch.setattr(frontier_assurance, "fingerprint", unexpected_fingerprint)
    with pytest.raises(ValueError, match="invalid frontier assurance input"):
        compose_packet(case, spec, candidates(), expected_specification_fingerprint=expected)


def test_received_result_is_rejected_before_serialisation(monkeypatch: pytest.MonkeyPatch) -> None:
    case = case_input()
    spec = specification(case)
    received: JsonObject = {"unexpected": []}
    original = canonical_bytes

    def bounded_serialisation(value: object) -> bytes:
        if value is received:
            raise AssertionError("unvalidated result reached serialisation")
        return original(value)

    monkeypatch.setattr(frontier_assurance, "canonical_bytes", bounded_serialisation)
    with pytest.raises(ValueError, match="invalid or stale frontier packet"):
        render_packet(
            case,
            spec,
            candidates(),
            received,
            expected_specification_fingerprint=fingerprint(spec),
        )


def recurrence_input(action: object) -> bytes:
    return canonical_bytes(
        {
            "schema_version": "frontier-recurrence-input-1.0",
            "action": action,
            "effectiveness_review": None,
            "effectiveness_approval": None,
            "effectiveness_records": None,
        }
    )


def test_recurrence_input_is_bounded_before_native_validation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unexpected_validation(value: object, **_kwargs: object) -> list[str]:
        raise AssertionError("over-limit bundle reached native validator")

    monkeypatch.setattr(frontier_assurance, "validate_recommendation", unexpected_validation)
    with pytest.raises(ValueError, match="invalid recurrence handoff"):
        recurrence_handoff(case_input(), b" " * 65_537, evaluated_at="2026-12-20T00:00:00Z")


@pytest.mark.parametrize(
    "raw", [b"{}", b'{"action":1,"action":2}', b'{"schema_version":"unknown"}']
)
def test_recurrence_malformed_bundles_fail_closed(raw: bytes) -> None:
    with pytest.raises(ValueError, match="invalid recurrence handoff"):
        recurrence_handoff(case_input(), raw, evaluated_at="2026-12-20T00:00:00Z")
