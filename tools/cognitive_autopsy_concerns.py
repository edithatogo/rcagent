"""Caller-declared concern/response traces over replayed synthetic D3 packets.

Exact evidence membership is checked; semantic relevance and adequacy of care
are not. Rejected references retain opaque inventory slots, never source text.
"""

from __future__ import annotations

import re
from typing import Literal, TypedDict

from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import D3Packet, DecisionEvent, assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, is_object

MAX_CONCERNS = 64
MAX_RESPONSES = 128
LINKAGE_BASIS = "caller-declared-not-semantic-verification"
_IDENTITY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")
Adjudication = Literal["not_adjudicated", "caller_adjudicated", "disputed"]
Uncertainty = Literal["not_assessed", "declared_uncertain", "none_declared"]


class InventoryProvenance(TypedDict):
    creator_class: str
    reviewer_class: str | None
    adjudication_status: Adjudication
    uncertainty: Uncertainty


class InventoryIdentity(TypedDict):
    inventory_id: str
    inventory_version: int
    provenance: InventoryProvenance


class TraceScope(TypedDict):
    case_id: str
    permitted_view: Literal["synthetic-d3-decision-only"]
    recipient_id: str
    cutoff_utc: str
    view_fingerprint: str


class ResponseTrace(TypedDict):
    response_id: str
    status: Literal["visible_caller_declared_link", "unknown_or_inadmissible_evidence"]
    response_event: DecisionEvent | None


class ConcernTrace(TypedDict):
    concern_id: str
    status: Literal[
        "visible_caller_declared_response",
        "no_visible_linked_response",
        "unknown_or_inadmissible_evidence",
    ]
    concern_event: DecisionEvent | None
    responses: list[ResponseTrace]


class TraceCounts(TypedDict):
    supplied_concerns: int
    admitted_concerns: int
    concerns_with_visible_caller_declared_response: int
    supplied_response_links: int
    visible_caller_declared_response_links: int
    visible_d3_concerns: int
    represented_visible_d3_concerns: int


class ConcernTraceReport(TypedDict):
    schema_version: Literal["caw20-concern-trace-1.0"]
    scope: TraceScope
    inventory: InventoryIdentity
    linkage_basis: Literal["caller-declared-not-semantic-verification"]
    source_entitlement_basis: Literal["caller-declared-not-delivery-proof"]
    event_labels_basis: Literal["caller-declared-not-semantic-verification"]
    authorises_action: Literal[False]
    assesses_adequacy_of_care: Literal[False]
    status: Literal[
        "no_documented_concern_in_permitted_view",
        "documented_concerns_outside_inventory",
        "concern_trace",
    ]
    counts: TraceCounts
    represented_visible_concern_event_ids: list[str]
    unlisted_visible_concern_event_ids: list[str]
    concerns: list[ConcernTrace]
    output_fingerprint: str


def _object(value: object, fields: set[str]) -> JsonObject:
    if not is_object(value) or set(value) != fields:
        raise ValueError("invalid concern inventory structure")
    return value


def _identity(value: object) -> str:
    if type(value) is not str or _IDENTITY.fullmatch(value) is None:
        raise ValueError("invalid opaque inventory identity")
    return value


def _rows(value: object, fields: set[str], limit: int) -> list[JsonObject]:
    if not is_array(value) or len(value) > limit:
        raise ValueError("invalid concern inventory collection")
    return [_object(row, fields) for row in value]


def _adjudication(value: object) -> Adjudication:
    if value == "not_adjudicated":
        return "not_adjudicated"
    if value == "caller_adjudicated":
        return "caller_adjudicated"
    if value == "disputed":
        return "disputed"
    raise ValueError("invalid inventory adjudication declaration")


def _uncertainty(value: object) -> Uncertainty:
    if value == "not_assessed":
        return "not_assessed"
    if value == "declared_uncertain":
        return "declared_uncertain"
    if value == "none_declared":
        return "none_declared"
    raise ValueError("invalid inventory uncertainty declaration")


def _inventory_identity(row: JsonObject) -> InventoryIdentity:
    version = row["inventory_version"]
    if type(version) is not int or version < 1:
        raise ValueError("inventory version must be a positive integer")
    provenance = _object(
        row["provenance"],
        {"creator_class", "reviewer_class", "adjudication_status", "uncertainty"},
    )
    reviewer = provenance["reviewer_class"]
    return {
        "inventory_id": _identity(row["inventory_id"]),
        "inventory_version": version,
        "provenance": {
            "creator_class": _identity(provenance["creator_class"]),
            "reviewer_class": None if reviewer is None else _identity(reviewer),
            "adjudication_status": _adjudication(provenance["adjudication_status"]),
            "uncertainty": _uncertainty(provenance["uncertainty"]),
        },
    }


def _equal(left: object, right: object) -> bool:
    try:
        return canonical_bytes(left) == canonical_bytes(right)
    except (TypeError, ValueError, RecursionError, UnicodeError, OverflowError):
        return False


def _packet(case: object, packet: object) -> D3Packet:
    try:
        expected = assemble_decision_packet(case)
        if not _equal(packet, expected):
            raise ValueError("unbound packet")
    except (TypeError, ValueError, RecursionError, UnicodeError, OverflowError):
        raise ValueError("invalid or unbound concern-trace packet") from None
    return expected


def _reference(value: object, events: dict[str, DecisionEvent]) -> DecisionEvent | None:
    if not is_object(value) or set(value) != {"event_id", "evidence"}:
        return None
    event_id = value["event_id"]
    if type(event_id) is not str:
        return None
    event = events.get(event_id)
    if event is None or not _equal(value["evidence"], event["evidence"]):
        return None
    return event


def _concerns(rows: list[JsonObject], events: dict[str, DecisionEvent]) -> dict[str, ConcernTrace]:
    traces: dict[str, ConcernTrace] = {}
    represented: set[str] = set()
    for row in rows:
        identity = _identity(row["concern_id"])
        if identity in traces:
            raise ValueError("duplicate concern inventory identity")
        event = _reference(row["reference"], events)
        if event is not None and event["kind"] != "patient_family_concern":
            event = None
        if event is not None:
            if event["event_id"] in represented:
                raise ValueError("duplicate visible concern reference")
            represented.add(event["event_id"])
        traces[identity] = {
            "concern_id": identity,
            "status": (
                "unknown_or_inadmissible_evidence"
                if event is None
                else "no_visible_linked_response"
            ),
            "concern_event": event,
            "responses": [],
        }
    return traces


def _responses(
    rows: list[JsonObject],
    events: dict[str, DecisionEvent],
    concerns: dict[str, ConcernTrace],
) -> int:
    identities: set[str] = set()
    links: set[tuple[str, str]] = set()
    visible_count = 0
    for row in rows:
        identity = _identity(row["response_id"])
        if identity in identities:
            raise ValueError("duplicate response inventory identity")
        identities.add(identity)
        concern_id = _identity(row["concern_id"])
        if concern_id not in concerns:
            raise ValueError("response must name a supplied concern")
        concern = concerns[concern_id]
        event = _reference(row["reference"], events)
        concern_event = concern["concern_event"]
        # A self-link cannot count as a response. Other distinct visible events
        # remain caller declarations; no inference establishes their relevance.
        if concern_event is None or (
            event is not None and event["event_id"] == concern_event["event_id"]
        ):
            event = None
        if event is not None:
            key = (concern_id, event["event_id"])
            if key in links:
                raise ValueError("duplicate caller-declared response link")
            links.add(key)
            visible_count += 1
            concern["status"] = "visible_caller_declared_response"
        concern["responses"].append(
            {
                "response_id": identity,
                "status": (
                    "unknown_or_inadmissible_evidence"
                    if event is None
                    else "visible_caller_declared_link"
                ),
                "response_event": event,
            }
        )
    return visible_count


def trace_concern_responses(case: object, packet: object, inventory: object) -> ConcernTraceReport:
    """Replay D3 and trace an explicit inventory without reading excluded events.

    The raw case is used only by the existing D3 admission boundary. Inventory
    structure/scope errors reject the request. Bad evidence references instead
    retain unresolved supplied slots. Counts describe this inventory and view,
    not clinical omission, reference completeness, or response quality.
    """
    admitted = _packet(case, packet)
    row = _object(
        inventory,
        {
            "schema_version",
            "inventory_id",
            "inventory_version",
            "provenance",
            "scope",
            "concerns",
            "responses",
        },
    )
    if row["schema_version"] != "caw20-concern-inventory-1.0":
        raise ValueError("unsupported concern inventory schema")
    scope: TraceScope = {
        "case_id": admitted["case_id"],
        "permitted_view": admitted["permitted_view"],
        "recipient_id": admitted["recipient_id"],
        "cutoff_utc": admitted["cutoff_utc"],
        "view_fingerprint": admitted["view_fingerprint"],
    }
    if not _equal(row["scope"], scope):
        raise ValueError("concern inventory scope does not match decision packet")
    identity = _inventory_identity(row)
    events = {event["event_id"]: event for event in admitted["events"]}
    concerns = _concerns(_rows(row["concerns"], {"concern_id", "reference"}, MAX_CONCERNS), events)
    response_rows = _rows(
        row["responses"], {"response_id", "concern_id", "reference"}, MAX_RESPONSES
    )
    visible_links = _responses(response_rows, events, concerns)
    represented = sorted(
        concern["concern_event"]["event_id"]
        for concern in concerns.values()
        if concern["concern_event"] is not None
    )
    visible = admitted["family_concern_event_ids"]
    status: Literal[
        "no_documented_concern_in_permitted_view",
        "documented_concerns_outside_inventory",
        "concern_trace",
    ] = "concern_trace"
    if not concerns:
        status = (
            "documented_concerns_outside_inventory"
            if visible
            else "no_documented_concern_in_permitted_view"
        )
    report: ConcernTraceReport = {
        "schema_version": "caw20-concern-trace-1.0",
        "scope": scope,
        "inventory": identity,
        "linkage_basis": "caller-declared-not-semantic-verification",
        "source_entitlement_basis": admitted["source_entitlement_basis"],
        "event_labels_basis": admitted["event_labels_basis"],
        "authorises_action": False,
        "assesses_adequacy_of_care": False,
        "status": status,
        "counts": {
            "supplied_concerns": len(concerns),
            "admitted_concerns": len(represented),
            "concerns_with_visible_caller_declared_response": sum(
                concern["status"] == "visible_caller_declared_response"
                for concern in concerns.values()
            ),
            "supplied_response_links": len(response_rows),
            "visible_caller_declared_response_links": visible_links,
            "visible_d3_concerns": len(visible),
            "represented_visible_d3_concerns": len(represented),
        },
        "represented_visible_concern_event_ids": represented,
        "unlisted_visible_concern_event_ids": sorted(set(visible) - set(represented)),
        "concerns": list(concerns.values()),
        "output_fingerprint": "",
    }
    # Bind only the admitted view and public inventory projection. Rejected
    # reference contents and the unscoped case never enter this fingerprint.
    report["output_fingerprint"] = fingerprint(
        {key: value for key, value in report.items() if key != "output_fingerprint"}
    )
    return report
