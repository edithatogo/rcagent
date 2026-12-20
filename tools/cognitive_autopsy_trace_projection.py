"""Prepare a bounded ordered-activity projection while preserving canonical D3 evidence.

Activity and occurrence labels are frozen caller declarations. This module does
not infer their truth, export XES/OCEL, execute an engine or judge clinical care.
"""

from __future__ import annotations

import re

from tools.evidence_core import fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, is_object

_ERROR = "invalid or inadmissible trace projection"
_KEYS = {"schema_version", "data_class", "root_family_id", "source_view_fingerprint", "annotations"}
_ROW_KEYS = {"event_id", "event_binding_id", "occurrence", "candidate_activities"}
_OCCURRENCE = ("asserted_occurrence", "asserted_nonoccurrence", "uncertain")


def _object(value: object, keys: set[str]) -> JsonObject:
    if (
        type(value) is not dict
        or not is_object(value)
        or len(value) != len(keys)
        or set(value) != keys
    ):
        raise ValueError(_ERROR)
    return value


def _text(value: object) -> str:
    if type(value) is not str or not value.strip() or len(value) > 128:
        raise ValueError(_ERROR)
    return value


def _digest(value: object) -> str:
    if type(value) is not str or re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None:
        raise ValueError(_ERROR)
    return value


def prepare_trace_projection(
    case: object, manifest: object, *, expected_fingerprint: object
) -> JsonObject:
    """Return eligibility, all event annotations and the unchanged permitted packet."""
    try:
        record = _object(manifest, _KEYS)
        if (
            record["schema_version"] != "cognitive-autopsy-trace-projection-1.0"
            or record["data_class"] != "caller-declared-synthetic-only"
        ):
            raise ValueError(_ERROR)
        family = _text(record["root_family_id"])
        view = _digest(record["source_view_fingerprint"])
        frozen = _digest(expected_fingerprint)
        supplied = record["annotations"]
        if type(supplied) is not list or not is_array(supplied) or len(supplied) > 16:
            raise ValueError(_ERROR)
        annotations: dict[str, tuple[str, str, list[str]]] = {}
        for value in supplied:
            row = _object(value, _ROW_KEYS)
            event_id = _text(row["event_id"])
            binding = _digest(row["event_binding_id"])
            occurrence = _text(row["occurrence"])
            choices = row["candidate_activities"]
            if (
                event_id in annotations
                or occurrence not in _OCCURRENCE
                or type(choices) is not list
                or not is_array(choices)
                or len(choices) > 4
            ):
                raise ValueError(_ERROR)
            activities = [_text(item) for item in choices]
            if len(activities) != len(set(activities)):
                raise ValueError(_ERROR)
            annotations[event_id] = binding, occurrence, activities
        # The entire small annotation envelope is validated before canonical hashing.
        if fingerprint(record) != frozen:
            raise ValueError(_ERROR)
        packet = assemble_decision_packet(case)
        events = packet["events"]
        if view != packet["view_fingerprint"] or set(annotations) != {
            event["event_id"] for event in events
        }:
            raise ValueError(_ERROR)
        reasons: set[str] = set()
        ledger: list[JsonObject] = []
        ready = 0
        for event in events:
            binding, occurrence, activities = annotations[event["event_id"]]
            if binding != event["binding_id"]:
                raise ValueError(_ERROR)
            if not activities:
                reasons.add("unknown_activity")
            elif len(activities) > 1:
                reasons.add("ambiguous_activity")
            if occurrence != "asserted_occurrence":
                reasons.add(
                    "asserted_nonoccurrence"
                    if occurrence == "asserted_nonoccurrence"
                    else "uncertain_occurrence"
                )
            single = len(activities) == 1 and occurrence == "asserted_occurrence"
            ready += single
            ledger.append(
                {
                    "event_id": event["event_id"],
                    "event_binding_id": binding,
                    "occurrence": occurrence,
                    "candidate_activities": activities,
                    "single_asserted_activity": single,
                }
            )
        if not events:
            reasons.add("empty_visible_trace")
        order = packet["partial_order"]["display_order"]
        if packet["partial_order"]["consistency"]["status"] != "consistent" or order is None:
            reasons.add("inconsistent_order")
        elif any(
            pair["order"] not in ("before", "after") for pair in packet["partial_order"]["pairs"]
        ):
            reasons.add("unresolved_order")
        projection: JsonObject | None = None
        if not reasons and order is not None:
            # D3's display order is used only after every visible pair is strictly ordered.
            projection = {
                "event_ids": list(order),
                "activities": [annotations[event_id][2][0] for event_id in order],
            }
            projection["projection_fingerprint"] = fingerprint(
                {
                    "source_view_fingerprint": view,
                    "manifest_fingerprint": frozen,
                    "projection": projection,
                }
            )
        report: JsonObject = {
            "schema_version": "cognitive-autopsy-trace-projection-receipt-1.0",
            "manifest_fingerprint": frozen,
            "source_view_fingerprint": view,
            "root_family_id": family,
            "scope": "ordinary_ordered_activity_projection_only",
            "status": "eligible_ordered_activity_projection"
            if projection is not None
            else "unsupported_projection",
            "reason_codes": sorted(reasons),
            "canonical_packet": packet,
            "event_ledger": ledger,
            "alignment_projection": projection,
            "planned_trace_count": 1,
            "source_events": len(events),
            "single_asserted_activity_events": ready,
            "projected_events": len(events) if projection is not None else 0,
            "activity_labels_basis": "caller-declared-not-semantic-verification",
            "ordering_basis": "complete_strict_D3_pair_relations"
            if projection is not None
            else None,
            "timestamp_assignment_performed": False,
            "sequence_omits": [
                "source_text_and_span_provenance",
                "absolute_occurrence_time_and_uncertainty",
                "recording_time_and_uncertainty",
                "recipient_availability_and_cutoff",
                "assertion_status_and_alternatives",
                "partial_order_support",
            ],
            "omitted_fields_retained_in_canonical_packet_or_annotations": True,
            "engine_attempt_count": 0,
            "engine_executed": False,
            "runtime_qualified": False,
            "conformance_assessed": False,
            "normative_model_admitted": False,
            "clinical_qualification": "none",
            "limitations": [
                "Activity and occurrence annotations are source-bound caller declarations, not semantic or clinical verification.",
                "A supported ordering does not supply point timestamps, causation or proof of actual care.",
                "Ordinary activity alignment does not establish uncertain-input conformance bounds.",
                "Pinned engine/artifact/licence, reference-model provenance and loss-aware interoperability fixtures remain required.",
                "Empty or unsupported traces are retained and cannot become perfect alignment observations.",
            ],
        }
        report["receipt_fingerprint"] = fingerprint(report)
        return report
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
