"""Source-provenance regressions from the independent three-role review."""

from __future__ import annotations

from copy import deepcopy

import pytest

from tests.test_cognitive_autopsy_comparison import source as synthetic_source
from tests.test_cognitive_autopsy_comparison import span as synthetic_span
from tests.test_faw10_d3_decision_view import case_input
from tests.test_frontier_assurance import candidates, rows, specification
from tools.evidence_core import fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.frontier_assurance import reconcile_packet_change
from tools.json_shapes import JsonObject, require_object


def test_separate_clock_revision_invalidates_only_dependent_outputs() -> None:
    old = case_input()
    old["cutoff_utc"] = "2026-11-17T13:00:00Z"
    timeline = require_object(old["timeline"], context="timeline")
    instant = "2026-11-17T08:00:00Z"
    case_id = "synthetic-decision-case"
    timeline["sources"] = [
        *rows(timeline["sources"]),
        {**synthetic_source("clock-source", instant), "case_id": case_id},
    ]
    for clock in rows(timeline["clocks"]):
        if clock["id"] == "early-time":
            clock["evidence"] = {
                **synthetic_span("clock-source", instant, instant),
                "case_id": case_id,
            }
    old["entitlements"] = [
        *rows(old["entitlements"]),
        {
            "source_id": "clock-source",
            "source_version": 1,
            "recipient_id": "rn-a",
            "first_available_utc": "2026-11-17T09:00:00Z",
        },
    ]
    current = deepcopy(old)
    new_timeline = require_object(current["timeline"], context="timeline")
    for source in rows(new_timeline["sources"]):
        if source["id"] == "clock-source":
            source["version"] = 2
    for clock in rows(new_timeline["clocks"]):
        if clock["id"] == "early-time":
            require_object(clock["evidence"], context="clock evidence")["source_version"] = 2
    for entitlement in rows(current["entitlements"]):
        if entitlement["source_id"] == "clock-source":
            entitlement["source_version"] = 2
    assert assemble_decision_packet(old) == assemble_decision_packet(current)
    old_spec = specification(old)
    old_spec["outputs"] = [
        *rows(old_spec["outputs"]),
        {
            "id": "unaffected-view",
            "kind": "view",
            "claim_ids": ["claim-two"],
            "depends_on": [],
        },
    ]
    attempts = [
        *candidates(),
        {
            "claim_id": "claim-two",
            "attempts": [
                {
                    "event_id": "late",
                    "statement": "Later test result confirms an adverse outcome.",
                }
            ],
        },
    ]
    change = reconcile_packet_change(
        old,
        old_spec,
        attempts,
        current,
        old_spec,
        attempts,
        expected_previous_fingerprint=fingerprint(old_spec),
        expected_current_fingerprint=fingerprint(old_spec),
    )
    assert change["invalidated_claim_ids"] == ["claim-one"]
    assert change["invalidated_output_ids"] == ["action-one", "export-one", "view-one"]
    assert change["unchanged_claim_ids"] == ["claim-two"]
    assert change["unchanged_output_ids"] == ["unaffected-view"]
    assert change["source_change_kind"] == "source_or_entitlement_change"


@pytest.mark.parametrize("revision", ["corrected", "withdrawn"])
def test_opposing_account_revision_preserves_unaffected_output(revision: str) -> None:
    old = case_input()
    old["cutoff_utc"] = "2026-11-17T13:00:00Z"
    timeline = require_object(old["timeline"], context="timeline")
    source = rows(timeline["sources"])[0]
    content = source["content"]
    assert isinstance(content, str)
    quote = "Internal note intentionally not included."
    timeline["events"] = [
        *rows(timeline["events"]),
        {
            "id": "independent",
            "evidence": {
                **synthetic_span("a", content, quote),
                "case_id": "synthetic-decision-case",
            },
        },
    ]
    independent_clocks: list[JsonObject] = []
    for clock in rows(timeline["clocks"]):
        if clock["event_id"] == "early":
            copied = deepcopy(clock)
            copied["id"] = "independent-" + str(clock["id"])
            copied["event_id"] = "independent"
            independent_clocks.append(copied)
    timeline["clocks"] = [*rows(timeline["clocks"]), *independent_clocks]
    old["labels"] = [
        *rows(old["labels"]),
        {
            "event_id": "independent",
            "kind": "observation",
            "speaker_role": None,
        },
    ]
    old_spec = specification(old)
    old_spec["opposition"] = [{"event_id": "early", "opposing_event_ids": ["late"]}]
    old_spec["outputs"] = [
        *rows(old_spec["outputs"]),
        {
            "id": "unaffected-view",
            "kind": "view",
            "claim_ids": ["claim-independent"],
            "depends_on": [],
        },
    ]
    attempts = [
        *candidates(),
        {
            "claim_id": "claim-independent",
            "attempts": [{"event_id": "independent", "statement": quote}],
        },
    ]
    current = deepcopy(old)
    new_timeline = require_object(current["timeline"], context="timeline")
    if revision == "corrected":
        for row in rows(new_timeline["sources"]):
            if row["id"] == "b":
                row["version"] = 2
        for key in ("events", "clocks"):
            for row in rows(new_timeline[key]):
                evidence = require_object(row["evidence"], context="evidence")
                if evidence["source_id"] == "b":
                    evidence["source_version"] = 2
        for entitlement in rows(current["entitlements"]):
            if entitlement["source_id"] == "b":
                entitlement["source_version"] = 2
    else:
        new_timeline["sources"] = [row for row in rows(new_timeline["sources"]) if row["id"] != "b"]
        new_timeline["events"] = [
            row for row in rows(new_timeline["events"]) if row["id"] != "late"
        ]
        new_timeline["clocks"] = [
            row for row in rows(new_timeline["clocks"]) if row["event_id"] != "late"
        ]
        new_timeline["relations"] = []
        current["entitlements"] = [
            row for row in rows(current["entitlements"]) if row["source_id"] != "b"
        ]
        current["labels"] = [row for row in rows(current["labels"]) if row["event_id"] != "late"]
    current_spec = deepcopy(old_spec)
    current_spec["view_fingerprint"] = assemble_decision_packet(current)["view_fingerprint"]
    if revision == "withdrawn":
        current_spec["opposition"] = []
    change = reconcile_packet_change(
        old,
        old_spec,
        attempts,
        current,
        current_spec,
        attempts,
        expected_previous_fingerprint=fingerprint(old_spec),
        expected_current_fingerprint=fingerprint(current_spec),
    )
    assert change["invalidated_claim_ids"] == ["claim-one"]
    assert change["invalidated_output_ids"] == ["action-one", "export-one", "view-one"]
    assert change["unchanged_output_ids"] == ["unaffected-view"]


def test_relation_source_change_invalidates_process_without_invalidating_quote_only_outputs() -> (
    None
):
    old = case_input()
    old["cutoff_utc"] = "2026-11-17T13:00:00Z"
    timeline = require_object(old["timeline"], context="timeline")
    quote = "Early before result."
    case_id = "synthetic-decision-case"
    timeline["sources"] = [
        *rows(timeline["sources"]),
        {**synthetic_source("relation-source", quote), "case_id": case_id},
    ]
    rows(timeline["relations"])[0]["evidence"] = {
        **synthetic_span("relation-source", quote, quote),
        "case_id": case_id,
    }
    old["entitlements"] = [
        *rows(old["entitlements"]),
        {
            "source_id": "relation-source",
            "source_version": 1,
            "recipient_id": "rn-a",
            "first_available_utc": "2026-11-17T09:00:00Z",
        },
    ]
    current = deepcopy(old)
    new_timeline = require_object(current["timeline"], context="timeline")
    for source in rows(new_timeline["sources"]):
        if source["id"] == "relation-source":
            source["version"] = 2
    require_object(rows(new_timeline["relations"])[0]["evidence"], context="evidence")[
        "source_version"
    ] = 2
    for entitlement in rows(current["entitlements"]):
        if entitlement["source_id"] == "relation-source":
            entitlement["source_version"] = 2
    assert assemble_decision_packet(old) == assemble_decision_packet(current)
    spec = specification(old)
    change = reconcile_packet_change(
        old,
        spec,
        candidates(),
        current,
        spec,
        candidates(),
        expected_previous_fingerprint=fingerprint(spec),
        expected_current_fingerprint=fingerprint(spec),
    )
    assert change["invalidated_process_view"] is True
    assert change["invalidated_claim_ids"] == []
    assert change["invalidated_output_ids"] == []
    assert change["unchanged_output_ids"] == ["action-one", "export-one", "view-one"]
    assert change["source_change_kind"] == "source_or_entitlement_change"
    assert change["previous_receipt"] != change["current_receipt"]
