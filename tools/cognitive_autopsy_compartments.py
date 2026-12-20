"""Prepare synthetic retrospective views over the unchanged CAW12 six-cell manifest.

Appraisal labels and source entitlements are caller declarations. Namespace
allocation does not execute or prove independent model sessions.
"""

from __future__ import annotations

from copy import deepcopy

from tools.cognitive_autopsy_conditions import prepare_cognitive_autopsy_conditions
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import D3Packet, assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, require_object

_ERROR = "invalid or inadmissible cognitive-autopsy compartments"
_CONDITIONS = ("A", "A+B", "A+B+C")


def _object(value: object) -> JsonObject:
    return require_object(value, context="compartments")


def _rows(value: object) -> list[JsonObject]:
    if not is_array(value):
        raise ValueError(_ERROR)
    return [_object(row) for row in value]


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError(_ERROR)
    return value


def _source_key(value: object) -> tuple[str, int]:
    evidence = _object(value)
    version = evidence["source_version"]
    if type(version) is not int:
        raise ValueError(_ERROR)
    return _text(evidence["source_id"]), version


def _appraisal_sources(case: JsonObject) -> set[tuple[str, int]]:
    """Reject mixed-source and cross-compartment annotations, after D3 admission."""
    timeline = _object(case["timeline"])
    events = {_text(row["event_id"]): row["kind"] == "appraisal" for row in _rows(case["labels"])}
    clocks = {_text(row["id"]): events[_text(row["event_id"])] for row in _rows(timeline["clocks"])}
    source_roles: dict[tuple[str, int], bool] = {}
    for category, fields, roles in (
        ("events", ("id",), events),
        ("clocks", ("event_id",), events),
        ("relations", ("before_event_id", "after_event_id"), events),
        ("amendments", ("earlier_clock_id", "later_clock_id"), clocks),
    ):
        for row in _rows(timeline[category]):
            selected = {roles[_text(row[field])] for field in fields}
            if len(selected) != 1:
                raise ValueError(_ERROR)
            role = next(iter(selected))
            source = _source_key(row["evidence"])
            if source_roles.setdefault(source, role) != role:
                raise ValueError(_ERROR)
    return {source for source, appraisal in source_roles.items() if appraisal}


def _unchanged_a(original: D3Packet, later: D3Packet) -> None:
    admitted = {event["event_id"]: canonical_bytes(event) for event in later["events"]}
    if any(
        event["kind"] == "appraisal" or admitted.get(event["event_id"]) != canonical_bytes(event)
        for event in original["events"]
    ):
        raise ValueError(_ERROR)


def _retrospective(
    case: JsonObject, original: D3Packet, cutoff: str
) -> tuple[JsonObject, JsonObject]:
    if cutoff <= original["cutoff_utc"]:
        raise ValueError(_ERROR)
    c_sources = _appraisal_sources(case)
    later_case = {**case, "cutoff_utc": cutoff}
    full = assemble_decision_packet(later_case)
    without_c = {
        **later_case,
        "entitlements": [
            row
            for row in _rows(case["entitlements"])
            if (_text(row["source_id"]), row["source_version"]) not in c_sources
        ],
    }
    ab = assemble_decision_packet(without_c)
    _unchanged_a(original, ab)
    _unchanged_a(original, full)
    a_ids = {event["event_id"] for event in original["events"]}
    b_events = [event for event in ab["events"] if event["event_id"] not in a_ids]
    ordinary = [event for event in full["events"] if event["kind"] != "appraisal"]
    if canonical_bytes(ordinary) != canonical_bytes(ab["events"]):
        raise ValueError(_ERROR)
    b: JsonObject = {
        "availability_cutoff_utc": cutoff,
        "events": b_events,
        "partial_order": ab["partial_order"],
    }
    c: JsonObject = {
        "availability_cutoff_utc": cutoff,
        "events": [event for event in full["events"] if event["kind"] == "appraisal"],
        "partial_order": full["partial_order"],
    }
    return b, c


def _prepare(manifest: object, expected: object) -> tuple[JsonObject, list[JsonObject]]:
    try:
        record = _object(manifest)
        cutoff = record.get("retrospective_cutoff_utc")
        if (
            set(record)
            != {
                "schema_version",
                "conditions",
                "conditions_fingerprint",
                "retrospective_cutoff_utc",
            }
            or record["schema_version"] != "cognitive-autopsy-compartments-1.0"
            or type(cutoff) is not str
            or not isinstance(cutoff, str)
            or len(cutoff) != 20
            or type(expected) is not str
        ):
            raise ValueError(_ERROR)
        # Reuse the full bounded six-cell admission before whole-profile hashing.
        prepared = prepare_cognitive_autopsy_conditions(
            record["conditions"], expected_fingerprint=record["conditions_fingerprint"]
        )
        frozen = fingerprint(record)
        if frozen != expected:
            raise ValueError(_ERROR)
        planned = {_text(row["slot_id"]): row for row in _rows(prepared["slots"])}
        slots: list[JsonObject] = []
        dispatch: list[JsonObject] = []
        for family in _rows(_object(record["conditions"])["families"]):
            for variant in _rows(family["variants"]):
                identity = _text(variant["slot_id"])
                case = _object(variant["decision_case"])
                original = assemble_decision_packet(case)
                b, c = _retrospective(case, original, cutoff)
                for condition in _CONDITIONS:
                    # ponytail: finite synthetic projections; no new retrieval/runtime layer.
                    payload: JsonObject = {
                        "schema_version": "cognitive-autopsy-compartment-input-1.0",
                        "A": deepcopy(original),
                    }
                    if condition != "A":
                        payload["B"] = deepcopy(b)
                    if condition == "A+B+C":
                        payload["C"] = deepcopy(c)
                    payload["input_fingerprint"] = fingerprint(payload)
                    slot_id = identity + "." + condition
                    dispatch.append(
                        {
                            "slot_id": slot_id,
                            "condition_slot_id": identity,
                            "condition": condition,
                            "producer_input": payload,
                        }
                    )
                    slots.append(
                        {
                            "slot_id": slot_id,
                            "condition_slot_id": identity,
                            "condition": condition,
                            "root_family_id": planned[identity]["root_family_id"],
                            "input_fingerprint": payload["input_fingerprint"],
                            "status": "unattempted",
                            "session_namespace": fingerprint(
                                {"manifest": frozen, "slot": slot_id, "purpose": "session"}
                            ),
                            "cache_namespace": fingerprint(
                                {"manifest": frozen, "slot": slot_id, "purpose": "cache"}
                            ),
                        }
                    )
        slots.sort(key=lambda slot: _text(slot["slot_id"]))
        dispatch.sort(key=lambda row: _text(row["slot_id"]))
        receipt: JsonObject = {
            "schema_version": "cognitive-autopsy-compartment-preparation-1.0",
            "manifest_fingerprint": frozen,
            "conditions_preparation_fingerprint": prepared["receipt_fingerprint"],
            "condition_slot_count": len(planned),
            "planned_slot_count": len(slots),
            "attempted_slot_count": 0,
            "slots": slots,
            "model_calls": 0,
            "namespace_isolation_observed": False,
            "clinical_capability_qualified": False,
            "limitations": [
                "Caller-declared synthetic development only; appraisal labels are not human validation.",
                "A remains decision-time evidence; B/C are separately labelled retrospective additions.",
                "Source sharing across appraisal/non-appraisal and later changes to A are rejected.",
                "Unknown or unavailable retrospective evidence remains excluded, not false.",
                "Independent namespaces are planned requirements, not observed runtime isolation.",
                "No judgment rubric, model execution, empirical score or clinical qualification.",
            ],
        }
        receipt["receipt_fingerprint"] = fingerprint(receipt)
        return receipt, dispatch
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None


def prepare_cognitive_autopsy_compartments(
    manifest: object, *, expected_fingerprint: object
) -> JsonObject:
    """Return all planned slots; controller-only labels never enter producer inputs."""
    return _prepare(manifest, expected_fingerprint)[0]


def cognitive_autopsy_compartment_inputs(
    manifest: object, *, expected_fingerprint: object
) -> list[JsonObject]:
    """Return dispatch envelopes; give a model only each producer_input value."""
    return _prepare(manifest, expected_fingerprint)[1]
