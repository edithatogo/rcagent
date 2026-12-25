"""Synthetic mortality-learning profiles over existing D3 and CAW20 contracts.

Topic and support links are caller declarations. Source membership is verified;
clinical meaning, policy applicability and authorised decisions are not.
"""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Protocol, cast

from jsonschema import Draft202012Validator

from tools.cognitive_autopsy_concerns import trace_concern_responses
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import D3Packet, DecisionEvent, assemble_decision_packet
from tools.interface_actions import sanitize_export, validate_recommendation
from tools.json_shapes import JsonObject, is_array, require_object

ROOT = Path(__file__).parents[1]
SCHEMA = ROOT / "conductor/schemas/death-review-profile.schema.json"
SOURCES = ROOT / "conductor/research/death-review/sources.json"
SOURCE_WATCH = ROOT / "conductor/research/death-review/policy-watch-20261220.json"
QUESTIONS = {
    "mortality_screening": "What do the attributed expectedness account and available evidence leave for mortality screening?",
    "care_quality": "What care-quality concerns and opposing accounts require review independently of the death outcome?",
    "causal_hypotheses": "Which competing explanations need support, contrary evidence or further information?",
    "preventability": "What evidence and counterfactual assumptions would an authorised preventability assessment require?",
}
ROUTE_SOURCES: dict[str, dict[str, tuple[str, ...]]] = {
    "AU-NSW": {
        "mortality_screening": ("NSW-DS",),
        "morbidity_mortality": ("NSW-MM",),
        "clinical_incident": ("NSW-IM", "NSW-OD"),
        "certification": ("NSW-VD",),
        "coronial": ("NSW-COR",),
        "maternal": ("NSW-MAT",),
        "perinatal": ("NSW-PERI",),
        "paediatric": (),
        "surgical": ("NSW-CHASM",),
        "anaesthetic": ("NSW-SCIDUA",),
        "mental_health": (),
    },
    "AU-QLD": {
        "mortality_screening": ("QLD-MM-INDEX",),
        "morbidity_mortality": ("QLD-MM-INDEX", "QLD-CIM"),
        "clinical_incident": ("QLD-PS", "QLD-CIM", "QLD-PSN"),
        "certification": ("QLD-COR",),
        "coronial": ("QLD-COR", "QLD-COR-ACT", "QLD-COR-FORM"),
        "maternal": ("QLD-MP", "QLD-MP-FORMS"),
        "perinatal": ("QLD-MP", "QLD-MP-FORMS"),
        "paediatric": ("QLD-PAED",),
        "surgical": ("QLD-QASM",),
        "anaesthetic": ("QLD-ANA",),
        "mental_health": (),
    },
}
LIMITATIONS = [
    "Generated synthetic engineering only; declarations do not prove actual synthetic origin or authorise private records.",
    "Exact source membership, caller topic labels and declared links do not establish semantic truth, adequate care, causation or preventability.",
    "Not documented in the permitted view does not establish absent care, consultation or response.",
    "Expectedness is an attributed account and never excludes a death from learning.",
    "Source references and retrieval do not resolve incident-time applicability, local instruments, policy deadlines or statutory decisions.",
    "No clinical, cultural, legal or organisational authority is supplied; actual care and escalation proceed independently of this packet.",
    "Action proposals and implementation do not establish effectiveness; shared approval and outcome-evidence gates remain required.",
    "D3 bounds and caller-declared recipient/availability labels apply; no clinical qualification or clinician correction-time measurement is established.",
]


class _ProfileValidator(Protocol):
    def is_valid(self, instance: object) -> bool: ...


def _object(value: object) -> JsonObject:
    return require_object(value, context="death-review object")


def _objects(value: object) -> list[JsonObject]:
    if not is_array(value):
        raise ValueError("death-review collection must be an array")
    return [_object(row) for row in value]


def _ids(value: object) -> list[str]:
    if not is_array(value) or not all(type(item) is str for item in value):
        raise ValueError("death-review references must be identifiers")
    return [item for item in value if isinstance(item, str)]


def _scope(packet: D3Packet) -> JsonObject:
    return {
        "case_id": packet["case_id"],
        "permitted_view": packet["permitted_view"],
        "recipient_id": packet["recipient_id"],
        "cutoff_utc": packet["cutoff_utc"],
        "view_fingerprint": packet["view_fingerprint"],
    }


def _profile(value: object, packet: D3Packet) -> JsonObject:
    try:
        schema: object = json.loads(SCHEMA.read_text(encoding="utf-8"))
        row = _object(value)
        validator = cast("_ProfileValidator", Draft202012Validator(_object(schema)))
        if not validator.is_valid(row):
            raise ValueError("invalid profile schema")
        if canonical_bytes(row["scope"]) != canonical_bytes(_scope(packet)):
            raise ValueError("unbound profile scope")
        actions = _objects(row["actions"])
        if len({action["recommendation_id"] for action in actions}) != len(actions):
            raise ValueError("duplicate action identity")
        for action in actions:
            if (action.get("due_date") is None) != (action["due_date_basis"] == "unresolved"):
                raise ValueError("scheduling basis mismatch")
            sanitize_export(action)
        return row
    except (KeyError, TypeError, ValueError, RecursionError, UnicodeError, OverflowError):
        raise ValueError("invalid or unbound death-review profile") from None


def _references(identities: list[str], events: dict[str, DecisionEvent]) -> list[JsonObject]:
    return [
        {
            "slot": index + 1,
            "state": "source_linked" if identity in events else "unknown_or_inadmissible_evidence",
            "event": events.get(identity),
        }
        for index, identity in enumerate(identities)
    ]


def _routes(profile: JsonObject) -> tuple[list[JsonObject], str, JsonObject]:
    raw: object = json.loads(SOURCES.read_text(encoding="utf-8"))
    register = _object(raw)
    index = {source["source_id"]: source for source in _objects(register["sources"])}
    watch = _object(json.loads(SOURCE_WATCH.read_text(encoding="utf-8")))
    latest = {source["id"]: source for source in _objects(watch["observations"])}
    jurisdiction = profile["jurisdiction"]
    if not isinstance(jurisdiction, str):
        raise ValueError("invalid jurisdiction")
    routes: list[JsonObject] = []
    for route in _ids(profile["routes"]):
        identities = ROUTE_SOURCES[jurisdiction][route]
        routes.append(
            {
                "route": route,
                "question": "Does this concurrent route apply, and which current instrument and authorised person resolve it?",
                "applicability": "unresolved",
                "deadline": None,
                "decision": None,
                "responsible_authority": "not_established",
                "source_references": [
                    {
                        "source_id": identity,
                        "registered_observation": deepcopy(index.get(identity)),
                        "latest_watch_observation": deepcopy(latest.get(identity)),
                        "interpretation": "Separate observations; no automatic replacement, incident-time applicability or deadline is established.",
                    }
                    for identity in identities
                ],
                "missing_source": (
                    "Applicable controlled local instrument, exact edition and authorised route owner."
                    if identities
                    else "Current specialty referral instrument, exact edition, destination and local applicability."
                ),
            }
        )
    prefixes = ("CHHHS-", "QLD-") if jurisdiction == "AU-QLD" else ("NSW-",)
    gaps = [
        deepcopy(gap)
        for gap in _objects(watch["missing_sources"])
        if isinstance(gap["id"], str)
        and (gap["id"].startswith(prefixes) or gap["id"] == "CLINICAL-QUALIFICATION")
    ]
    metadata: JsonObject = {
        "receipt": SOURCE_WATCH.relative_to(ROOT).as_posix(),
        "fingerprint": fingerprint(watch),
        "local_date": watch["local_date"],
        "timezone": watch["timezone"],
        "retrieval_timestamp": watch["retrieval_timestamp"],
        "known_source_gaps": gaps,
        "local_applicability": "unresolved; CHHHS gaps are candidate local inputs, not statewide obligations",
    }
    return routes, fingerprint(register), metadata


def _actions(profile: JsonObject, events: dict[str, DecisionEvent]) -> list[JsonObject]:
    result: list[JsonObject] = []
    for action in _objects(profile["actions"]):
        identities = _ids(action["evidence_ids"])
        linked = bool(identities) and all(identity in events for identity in identities)
        gaps = validate_recommendation(action) if linked else ["source_reference_unresolved"]
        result.append(
            {
                "recommendation_id": action["recommendation_id"],
                "state": (
                    "unknown_or_inadmissible_evidence"
                    if not linked
                    else "incomplete_proposal"
                    if gaps
                    else "proposal_ready_for_authorised_review"
                ),
                "proposal": deepcopy(action) if linked else None,
                "evidence": _references(identities, events),
                "validation_gaps": gaps,
                "accepted": False,
                "effectiveness_established": False,
                "lifecycle_contract": "tools.interface_actions.transition_action",
            }
        )
    return result


def assemble_death_review_packet(
    case: object, profile: object, concern_inventory: object
) -> JsonObject:
    """Compose a bounded synthetic profile without changing the D3 factual view."""
    packet = assemble_decision_packet(case)
    row = _profile(profile, packet)
    concerns = trace_concern_responses(case, packet, concern_inventory)
    events = {event["event_id"]: event for event in packet["events"]}
    represented: set[str] = set()
    sections: JsonObject = {}
    for topic, references in _object(row["sections"]).items():
        identities = _ids(references)
        if topic == "family_concerns":
            identities += sorted(set(packet["family_concern_event_ids"]) - set(identities))
        visible = sorted(identity for identity in identities if identity in events)
        represented.update(visible)
        sections[topic] = {
            "state": (
                "unresolved_references"
                if len(visible) != len(identities)
                else "source_linked"
                if visible
                else "no_caller_linked_evidence"
            ),
            "visible_event_ids": visible,
            "references": _references(identities, events),
            "categorisation_basis": "caller_declared_not_semantic_verification",
        }
    assessments: JsonObject = {}
    for kind, value in _object(row["assessments"]).items():
        entry = _object(value)
        assessments[kind] = {
            "state": "requires_authorised_review",
            "question": QUESTIONS[kind],
            "supporting": _references(_ids(entry["supporting_event_ids"]), events),
            "contrary": _references(_ids(entry["contrary_event_ids"]), events),
            "alternatives": _references(_ids(entry["alternative_event_ids"]), events),
            "linkage_basis": "caller_declared_not_semantic_verification",
            "finding": None,
        }
    routes, source_fingerprint, source_watch = _routes(row)
    report: JsonObject = {
        "schema_version": "death-review-packet-1.0",
        "status": "awaiting_authorised_review",
        "data_class": "generated_synthetic",
        "jurisdiction": row["jurisdiction"],
        "scope": _scope(packet),
        "decision_packet": packet,
        "sections": sections,
        "visible_event_ids_outside_topics": sorted(set(events) - represented),
        "concern_trace": concerns,
        "assessments": assessments,
        "statutory_decisions": [],
        "route_questions": routes,
        "source_register_fingerprint": source_fingerprint,
        "source_watch": source_watch,
        "action_register": _actions(row, events),
        "mm_discussion_outline": [
            "Confirm scope, source versions and unresolved local instrument/authority questions.",
            "Inspect the three clocks and partial chronology; retain conflicts and missing records.",
            "Hear documented patient/family/staff accounts separately; identify unanswered concerns.",
            "Review goals, resuscitation, symptom care, cultural/communication wishes and access evidence without imputing needs.",
            *QUESTIONS.values(),
            "Assign proposed evidence-linked actions, owner roles and scheduling for authorised review; define outcome and balancing measures.",
            "Retain disagreements, source gaps and clinician corrections; implementation alone is not evidence of benefit.",
        ],
        "limitations": list(LIMITATIONS),
        "operational_authority": False,
        "clinical_qualification": "none",
    }
    report["packet_fingerprint"] = fingerprint(report)
    return report


def render_death_review_packet(
    case: object, profile: object, concern_inventory: object, packet: object
) -> str:
    """Replay source/profile binding before emitting inert canonical JSON."""
    try:
        expected = assemble_death_review_packet(case, profile, concern_inventory)
        if canonical_bytes(packet) != canonical_bytes(expected):
            raise ValueError("unbound packet")
    except (TypeError, ValueError, RecursionError, UnicodeError, OverflowError):
        raise ValueError("invalid or unbound death-review packet") from None
    return canonical_bytes(expected).decode("utf-8")
