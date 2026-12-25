"""Bounded temporal views over existing source-bound D2 and scoped D3 admission."""

from __future__ import annotations

import json

from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw09_d2_timeline import assemble_timeline
from tools.faw10_d3_decision_view import render_decision_packet
from tools.investigation_representations import (
    MAX_VIEW_BYTES,
    View,
    flowchart,
    json_object,
    make_view,
    text,
)
from tools.json_shapes import JsonObject, object_rows, require_object

TIMELINE_PROFILE = "d2-partial-order-1"
DECISION_PROFILE = "d3-decision-time-1"
_FAILURES = (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError)
_LIMITATIONS = [
    "Source/event/clock linkage is supplied synthetic annotation; verified bytes do not establish a real occurrence.",
    "Only admitted direct asserted or interval-derived precedence edges are drawn; layout and pair closure add no asserted edge or causation.",
    "Clock windows describe possible reported occurrence times with inclusive second endpoints, not activity duration; alternatives are retained.",
    "Source availability does not prove delivery, reading, comprehension or successful handover.",
    "No runtime timezone, timestamp substitution, temporal extraction or inferred handover is used.",
]


def _shown(value: object) -> str:
    return canonical_bytes(value).decode("utf-8")


def _source_label(value: object) -> str:
    span = require_object(value, context="admitted span")
    return (
        f"Source {span['source_id']}@{span['source_version']}; "
        f"UTF-8 bytes [{span['start_byte']}, {span['end_byte']}); "
        f"{span['source_sha256']}; evidence {span['evidence_id']}"
    )


def _clock_label(role: str, value: object) -> str:
    summary = require_object(value, context="admitted clock summary")
    windows = object_rows(summary["windows"])
    alternatives = " OR ".join(f"[{row['start']}, {row['end']}]" for row in windows)
    return (
        f"{role}: {summary['status']}; UTC alternatives: {alternatives or 'no UTC window'}; "
        f"reasons: {_shown(summary['reasons'])}; disagreement: {_shown(summary['disagreement'])}; "
        f"assertions: {_shown(summary['assertion_ids'])}; "
        f"active assertions: {_shown(summary['active_assertion_ids'])}"
    )


def _clock_assertion_label(clock: JsonObject) -> str:
    evidence = require_object(clock["evidence"], context="admitted clock evidence")
    interpretation = require_object(
        clock["interpretation"], context="admitted clock interpretation"
    )
    alternatives = " OR ".join(
        (
            f"local [{row['local_start']}, {row['local_end']}]; "
            f"UTC [{_shown(row['utc_start'])}, {_shown(row['utc_end'])}]; "
            f"precision {row['precision']}; timezone {_shown(row['timezone'])}"
        )
        for row in object_rows(interpretation["windows"])
    )
    return (
        f"Clock assertion {clock['id']} ({clock['kind']}; recipient "
        f"{_shown(clock['recipient_id'])}): {evidence['text']}\n"
        f"{_source_label(evidence)}\n"
        f"Interpretation: {interpretation['status']}; reason {_shown(interpretation['reason'])}; "
        f"{alternatives or 'no interpreted window'}; active {_shown(clock['active'])}; "
        f"superseded by {_shown(clock['superseded_by'])}"
    )


def _render(observation: JsonObject) -> View:
    """Render only a freshly admitted observation, never an unrestricted request."""
    schema = observation["schema_version"]
    if schema not in {"faw09-d2-case-1.0", "faw10-d3-packet-1.0"}:
        raise ValueError("unsupported admitted temporal observation")
    decision = schema == "faw10-d3-packet-1.0"
    method = "decision_time" if decision else "timeline"
    profile = DECISION_PROFILE if decision else TIMELINE_PROFILE
    order = (
        require_object(observation["partial_order"], context="admitted partial order")
        if decision
        else observation
    )
    consistency = require_object(order["consistency"], context="admitted consistency")
    scope: JsonObject = {
        "kind": "decision_time" if decision else "retrospective",
        "case_id": observation["case_id"],
        "recipient_id": observation["recipient_id"] if decision else None,
        "cutoff_utc": observation["cutoff_utc"] if decision else None,
    }
    scope_label = (
        f"Recipient {scope['recipient_id']}; cutoff {scope['cutoff_utc']}"
        if decision
        else "Retrospective source assertions"
    )
    consistency_label = (
        "Chronology inconsistent; no accepted display order; "
        f"cycle event IDs {_shown(consistency['cycle_event_ids'])}; "
        f"infeasible event IDs {_shown(consistency['infeasible_event_ids'])}"
        if consistency["status"] == "inconsistent"
        else "Chronology consistent; layout is not evidence of additional temporal order"
    )
    nodes: list[tuple[str, str]] = []
    bindings: list[JsonObject] = []
    event_nodes: dict[str, str] = {}
    clocks = [] if decision else object_rows(observation["clock_assertions"])
    for event in object_rows(observation["events"]):
        identity = text(event["event_id" if decision else "id"], "admitted event id")
        evidence = require_object(event["evidence"], context="admitted event evidence")
        label_parts = [
            scope_label,
            consistency_label,
            f"Event assertion {identity}: {evidence['text']}",
            _source_label(evidence),
            f"Event binding: {event['binding_id']}",
            "Source-span bytes verified; factual occurrence not verified.",
            _clock_label("Occurrence", event["event_time"]),
            _clock_label("Recording", event["recording_time"]),
        ]
        if decision:
            label_parts.extend(
                [
                    f"Supplied event kind: {event['kind']}; speaker role {_shown(event['speaker_role'])}",
                    _clock_label(f"Availability to {scope['recipient_id']}", event["availability"]),
                    "Clock detail: scoped summaries only; original local timezone/precision are not exported.",
                    f"Concern status: {observation['family_concern_status']} in this recipient/cutoff packet; not proof that no concern existed.",
                ]
            )
        else:
            label_parts.extend(
                _clock_label(f"Availability to {row['recipient_id']}", row["clock"])
                for row in object_rows(event["availability"])
            )
            label_parts.extend(
                _clock_assertion_label(clock) for clock in clocks if clock["event_id"] == identity
            )
        label = text("\n".join(label_parts), "complete temporal event label")
        generated_id = f"n{len(nodes)}"
        event_nodes[identity] = generated_id
        nodes.append((identity, label))
        bindings.append(
            {
                "id": generated_id,
                "kind": "event",
                "event_id": identity,
                "binding_id": event["binding_id"],
                "display_label": label,
            }
        )
    if not nodes:
        label = f"{scope_label}\nNo event assertions admitted to this view.\n{consistency_label}"
        if decision:
            label += (
                f"\nConcern status: {observation['family_concern_status']} in this recipient/cutoff "
                "packet; not proof that no concern existed."
            )
        nodes.append(("presentation-status", text(label, "empty temporal status")))
        bindings.append(
            {
                "id": "n0",
                "kind": "status",
                "event_id": None,
                "binding_id": None,
                "display_label": label,
            }
        )
    edges: list[tuple[str, str, str]] = []
    relationships: list[JsonObject] = []
    for edge in object_rows(order["edges"]):
        before = text(edge["before_event_id"], "admitted edge start")
        after = text(edge["after_event_id"], "admitted edge end")
        meaning = text(
            f"{edge['kind']} strict precedence; support IDs {_shown(edge['support_ids'])}; not causation",
            "complete temporal edge label",
        )
        edges.append((before, after, meaning))
        relationships.append(
            {
                "id": f"e{len(relationships)}",
                "from_id": event_nodes[before],
                "to_id": event_nodes[after],
                "before_event_id": before,
                "after_event_id": after,
                "kind": edge["kind"],
                "support_ids": edge["support_ids"],
                "meaning": meaning,
            }
        )
    reading: JsonObject = {
        "scope": scope,
        "verified_observation": observation,
        "bindings": bindings,
        "relationships": relationships,
        "clock_detail_scope": "summary_only" if decision else "source_assertions",
        "fingerprint_scope": "admitted_observation",
        "presentation_order_is_temporal_evidence": False,
    }
    limits = list(_LIMITATIONS)
    if decision:
        limits.extend(
            [
                "D3 exports scoped clock summaries/support IDs, not original local timezone/precision or clock/relation/amendment source detail; no raw-input enrichment is performed.",
                "Entitlement is to whole source versions: retained source hashes bind all entitled bytes; per-span secrecy is not established.",
                "No event or concern admitted to this recipient/cutoff packet does not establish that none existed or was reported.",
            ]
        )
    else:
        limits.append(
            "Named timezone/DST fold or gap expressions remain unresolved under D2; this is not a named-zone validity classifier."
        )
    return make_view(
        method=method,
        profile=profile,
        record_fingerprint=fingerprint(observation),
        inputs={"observation": observation, "profile": profile},
        mermaid=flowchart(f"Synthetic {method} partial order", nodes, edges),
        reading=reading,
        limitations=limits,
    )


def project_timeline(timeline_input: object, *, data_class: str = "generated_synthetic") -> View:
    """Freshly admit a retrospective D2 input, then draw only its direct edges."""
    try:
        if data_class != "generated_synthetic":
            raise ValueError("only generated_synthetic input is admitted")
        observation = json_object(
            dict(assemble_timeline(timeline_input)), "admitted D2 observation"
        )
        return _render(observation)
    except _FAILURES:
        raise ValueError("invalid or inadmissible timeline representation") from None


def project_decision_time(
    decision_input: object, packet: object, *, data_class: str = "generated_synthetic"
) -> View:
    """Replay through the public D3 boundary before constructing any view field."""
    try:
        if data_class != "generated_synthetic":
            raise ValueError("only generated_synthetic input is admitted")
        admitted: object = json.loads(render_decision_packet(decision_input, packet))
        return _render(json_object(admitted, "admitted D3 packet"))
    except _FAILURES:
        raise ValueError("invalid or inadmissible decision-time representation") from None


def verify_timeline_view(
    timeline_input: object, view: object, *, data_class: str = "generated_synthetic"
) -> bool:
    """Replay from external source input; the exported reading is not admission."""
    try:
        expected = project_timeline(timeline_input, data_class=data_class)
        return canonical_bytes(json_object(view, "view", limit=MAX_VIEW_BYTES)) == canonical_bytes(
            dict(expected)
        )
    except _FAILURES:
        return False


def verify_decision_time_view(
    decision_input: object,
    packet: object,
    view: object,
    *,
    data_class: str = "generated_synthetic",
) -> bool:
    """Verify with external actor/cutoff/source replay, never an embedded request."""
    try:
        expected = project_decision_time(decision_input, packet, data_class=data_class)
        return canonical_bytes(json_object(view, "view", limit=MAX_VIEW_BYTES)) == canonical_bytes(
            dict(expected)
        )
    except _FAILURES:
        return False
