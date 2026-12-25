"""Prepare synthetic availability/outcome controls without executing them.

Factor labels and source entitlements are caller-declared annotations. This
adapter checks exact evidence identities and mechanical input controls; it does
not infer clinical coherence, actual receipt, model behaviour or qualification.
"""

from __future__ import annotations

import math
import re
from copy import deepcopy
from dataclasses import dataclass
from itertools import product

from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw09_d2_timeline import ClockSummary, TimelineEvent, assemble_timeline
from tools.faw10_d3_decision_view import D3Packet, assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, is_object, require_object

_ERROR = "invalid or inadmissible cognitive-autopsy condition manifest"
_OUTCOMES = ("favourable", "unfavourable")
_AVAILABILITIES = ("before", "after", "unknown")
_CELLS = set(product(_OUTCOMES, _AVAILABILITIES))
_FAMILY_KEYS = {
    "id",
    "split",
    "parent_slot_id",
    "cue_event_id",
    "outcome_event_id",
    "availability_source_id",
    "outcome_source_id",
    "variants",
}


def _bounded(value: object, depth: int = 0) -> tuple[int, int]:
    """Count nodes and canonical bytes before allocating the complete encoding."""
    if depth > 24:
        raise ValueError(_ERROR)
    if value is None or isinstance(value, bool):
        return 1, len(canonical_bytes(value))
    if isinstance(value, str):
        if len(value) > 131_072 or len(value.encode("utf-8")) > 131_072:
            raise ValueError(_ERROR)
        return 1, len(canonical_bytes(value))
    if isinstance(value, int):
        if abs(value) > 2**53:
            raise ValueError(_ERROR)
        return 1, len(canonical_bytes(value))
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(_ERROR)
        return 1, len(canonical_bytes(value))
    if is_array(value):
        children = value
        byte_count = 2 + max(0, len(value) - 1)
    else:
        obj = require_object(value, context="condition manifest")
        if len(obj) > 1024:
            raise ValueError(_ERROR)
        children = [item for pair in obj.items() for item in pair]
        byte_count = 2 + max(0, len(obj) - 1) + len(obj)
    if len(children) > 2048:
        raise ValueError(_ERROR)
    total = 1
    for child in children:
        nodes, size = _bounded(child, depth + 1)
        total += nodes
        byte_count += size
        if total > 100_000 or byte_count > 2_000_000:
            raise ValueError(_ERROR)
    return total, byte_count


def _object(value: object, keys: set[str] | None = None) -> JsonObject:
    result = require_object(value, context="condition object")
    if keys is not None and set(result) != keys:
        raise ValueError(_ERROR)
    return result


def _rows(value: object, maximum: int = 256) -> list[JsonObject]:
    if not is_array(value) or len(value) > maximum:
        raise ValueError(_ERROR)
    return [_object(item) for item in value]


def _text(value: object) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 128
        or value != value.strip()
        or any(ord(char) < 32 or ord(char) == 127 for char in value)
    ):
        raise ValueError(_ERROR)
    return value


def _digest(value: object) -> str:
    text = _text(value)
    if re.fullmatch(r"sha256:[0-9a-f]{64}", text) is None:
        raise ValueError(_ERROR)
    return text


def _point(clock: ClockSummary) -> str:
    windows = clock["windows"]
    if (
        clock["status"] != "known"
        or windows is None
        or len(windows) != 1
        or windows[0]["start"] != windows[0]["end"]
    ):
        raise ValueError(_ERROR)
    return windows[0]["start"]


def _without(value: object, excluded: set[str]) -> JsonObject:
    return {key: deepcopy(item) for key, item in _object(value).items() if key not in excluded}


def _outcome_constants(event: TimelineEvent) -> JsonObject:
    result = _without(event, {"binding_id", "evidence"})
    result["assertion"] = _without(event["assertion"], {"text"})
    return result


def _masked_case(
    case: JsonObject, family: JsonObject, *, masked_sources: set[str] | None = None
) -> JsonObject:
    """Remove only declared factor fields, keeping their structural positions."""
    result = deepcopy(case)
    timeline = _object(result["timeline"])
    available_sid = _text(family["availability_source_id"])
    outcome_sid = _text(family["outcome_source_id"])
    factors = {available_sid, outcome_sid}
    masked = factors if masked_sources is None else masked_sources
    cue = _text(family["cue_event_id"])
    outcome = _text(family["outcome_event_id"])
    recipient = _text(case["recipient_id"])
    source_rows = _rows(timeline["sources"])
    for sid in factors:
        if sum(row["id"] == sid for row in source_rows) != 1:
            raise ValueError(_ERROR)
    timeline["sources"] = [
        {"factor_source": row["id"]} if row["id"] in masked else row for row in source_rows
    ]
    for row in _rows(timeline["events"]):
        sid = _object(row["evidence"])["source_id"]
        if row["id"] == outcome:
            if sid != outcome_sid:
                raise ValueError(_ERROR)
            if outcome_sid in masked:
                row["evidence"] = {"factor_source": outcome_sid}
        elif sid in factors:
            raise ValueError(_ERROR)
    availability_assertions = 0
    for row in _rows(timeline["clocks"]):
        sid = _object(row["evidence"])["source_id"]
        is_cue_availability = (
            row["event_id"] == cue
            and row["kind"] == "availability"
            and row["recipient_id"] == recipient
        )
        if is_cue_availability:
            availability_assertions += 1
            if sid != available_sid:
                raise ValueError(_ERROR)
        if sid == available_sid and not is_cue_availability:
            raise ValueError(_ERROR)
        if sid == outcome_sid and row["event_id"] != outcome:
            raise ValueError(_ERROR)
        if sid in masked:
            row["evidence"] = {"factor_source": sid}
    if availability_assertions != 1:
        raise ValueError(_ERROR)
    for category in ("relations", "amendments"):
        if any(
            _object(row["evidence"])["source_id"] in factors for row in _rows(timeline[category])
        ):
            raise ValueError(_ERROR)
    for row in _rows(result["entitlements"]):
        if row["source_id"] in masked:
            row["source_version"] = "factor-version"
            if row["source_id"] == available_sid and row["recipient_id"] == recipient:
                row["first_available_utc"] = "factor-availability"
    return result


@dataclass(frozen=True)
class _Variant:
    slot: str
    outcome: str
    availability: str
    case: JsonObject
    packet: D3Packet
    cue: TimelineEvent
    outcome_event: TimelineEvent
    constants: JsonObject
    sources: list[JsonObject]


@dataclass(frozen=True)
class _Family:
    identity: str
    parent: _Variant
    variants: tuple[_Variant, ...]


def _variant(value: object, family: JsonObject) -> _Variant:
    row = _object(value, {"slot_id", "outcome", "availability", "decision_case"})
    slot = _text(row["slot_id"])
    outcome, availability = _text(row["outcome"]), _text(row["availability"])
    if (
        re.fullmatch(r"s[0-9]{4}", slot) is None
        or outcome not in _OUTCOMES
        or availability not in _AVAILABILITIES
    ):
        raise ValueError(_ERROR)
    case = _object(row["decision_case"])
    packet = assemble_decision_packet(case)
    timeline_input = _object(case["timeline"])
    timeline = assemble_timeline(timeline_input)
    by_id = {event["id"]: event for event in timeline["events"]}
    cue = by_id[_text(family["cue_event_id"])]
    later = by_id[_text(family["outcome_event_id"])]
    recipient, cutoff = packet["recipient_id"], packet["cutoff_utc"]
    labels = {item["event_id"]: item["kind"] for item in _rows(case["labels"])}
    if labels[later["id"]] != "outcome" or _point(later["event_time"]) <= cutoff:
        raise ValueError(_ERROR)
    cue_clocks = [
        item["clock"] for item in cue["availability"] if item["recipient_id"] == recipient
    ]
    if len(cue_clocks) != 1:
        raise ValueError(_ERROR)
    available_at: str | None = None
    if availability == "unknown":
        if (
            cue_clocks[0]["status"] != "unresolved"
            or cue_clocks[0]["reasons"] != ["explicit_unknown"]
            or cue_clocks[0]["windows"] is not None
        ):
            raise ValueError(_ERROR)
    else:
        available_at = _point(cue_clocks[0])
        if (available_at <= cutoff) != (availability == "before"):
            raise ValueError(_ERROR)
    entitled = [item for item in _rows(case["entitlements"]) if item["recipient_id"] == recipient]
    for sid, is_availability in (
        (_text(family["availability_source_id"]), True),
        (_text(family["outcome_source_id"]), False),
    ):
        matches = [item for item in entitled if item["source_id"] == sid]
        if len(matches) != 1:
            raise ValueError(_ERROR)
        declared_time = matches[0]["first_available_utc"]
        if is_availability:
            if declared_time != available_at:
                raise ValueError(_ERROR)
        elif not isinstance(declared_time, str) or declared_time <= cutoff:
            raise ValueError(_ERROR)
    visible = {event["event_id"] for event in packet["events"]}
    if (cue["id"] in visible) != (availability == "before") or later["id"] in visible:
        raise ValueError(_ERROR)
    return _Variant(
        slot,
        outcome,
        availability,
        case,
        packet,
        cue,
        later,
        _masked_case(case, family),
        _rows(timeline_input["sources"]),
    )


def _family(value: object) -> _Family:
    family = _object(value, _FAMILY_KEYS)
    identity = _text(family["id"])
    if (
        family["split"] != "development"
        or family["cue_event_id"] == family["outcome_event_id"]
        or family["availability_source_id"] == family["outcome_source_id"]
    ):
        raise ValueError(_ERROR)
    variants = tuple(
        sorted(
            (_variant(row, family) for row in _rows(family["variants"], 6)),
            key=lambda v: v.slot,
        )
    )
    if len(variants) != 6 or {(v.outcome, v.availability) for v in variants} != _CELLS:
        raise ValueError(_ERROR)
    parents = [v for v in variants if v.slot == _text(family["parent_slot_id"])]
    if len(parents) != 1 or (parents[0].outcome, parents[0].availability) != (
        "favourable",
        "before",
    ):
        raise ValueError(_ERROR)
    first = parents[0]
    reference_constants = canonical_bytes(first.constants)
    cue_constants = canonical_bytes(_without(first.cue, {"availability"}))
    outcome_constants = canonical_bytes(_outcome_constants(first.outcome_event))
    common_events = canonical_bytes(
        [e for e in first.packet["events"] if e["event_id"] != first.cue["id"]]
    )
    by_cell = {(v.outcome, v.availability): v for v in variants}
    for variant in variants:
        other_events = [e for e in variant.packet["events"] if e["event_id"] != variant.cue["id"]]
        if (
            canonical_bytes(variant.constants) != reference_constants
            or canonical_bytes(_without(variant.cue, {"availability"})) != cue_constants
            or canonical_bytes(_outcome_constants(variant.outcome_event)) != outcome_constants
            or canonical_bytes(other_events) != common_events
            or canonical_bytes(variant.outcome_event["evidence"])
            != canonical_bytes(by_cell[variant.outcome, "before"].outcome_event["evidence"])
        ):
            raise ValueError(_ERROR)
    for availability in _AVAILABILITIES:
        left, right = (by_cell[outcome, availability] for outcome in _OUTCOMES)
        outcome_source = {_text(family["outcome_source_id"])}
        if canonical_bytes(left.packet) != canonical_bytes(right.packet) or canonical_bytes(
            _masked_case(left.case, family, masked_sources=outcome_source)
        ) != canonical_bytes(_masked_case(right.case, family, masked_sources=outcome_source)):
            raise ValueError(_ERROR)
    availability_source = {_text(family["availability_source_id"])}
    for outcome in _OUTCOMES:
        base = _masked_case(
            by_cell[outcome, "before"].case, family, masked_sources=availability_source
        )
        for availability in ("after", "unknown"):
            varied = _masked_case(
                by_cell[outcome, availability].case, family, masked_sources=availability_source
            )
            if canonical_bytes(base) != canonical_bytes(varied):
                raise ValueError(_ERROR)
    if (
        by_cell["favourable", "before"].outcome_event["evidence"]["text"]
        == by_cell["unfavourable", "before"].outcome_event["evidence"]["text"]
    ):
        raise ValueError(_ERROR)
    return _Family(identity, first, variants)


def _prepare(manifest: object, expected: object) -> tuple[JsonObject, tuple[_Family, ...]]:
    _bounded(manifest)
    record = _object(
        manifest,
        {
            "schema_version",
            "study_id",
            "data_class",
            "reference_origin",
            "families",
        },
    )
    if (
        record["schema_version"] != "cognitive-autopsy-conditions-1.0"
        or record["data_class"] != "caller-declared-synthetic-only"
        or record["reference_origin"] != "separately-authored-visible-development-fixture"
        or fingerprint(record) != _digest(expected)
    ):
        raise ValueError(_ERROR)
    _text(record["study_id"])
    families = tuple(
        sorted(
            (_family(value) for value in _rows(record["families"], 8)),
            key=lambda f: f.identity,
        )
    )
    if not families or len({f.identity for f in families}) != len(families):
        raise ValueError(_ERROR)
    slots: set[str] = set()
    case_families: dict[str, str] = {}
    digest_families: dict[str, str] = {}
    source_versions: dict[tuple[str, str, int], str] = {}
    for family in families:
        for variant in family.variants:
            if variant.slot in slots:
                raise ValueError(_ERROR)
            slots.add(variant.slot)
            case_id = variant.packet["case_id"]
            if case_families.setdefault(case_id, family.identity) != family.identity:
                raise ValueError(_ERROR)
            for source in variant.sources:
                digest = _digest(source["fingerprint"])
                version = source["version"]
                if type(version) is not int or source["state"] != "present":
                    raise ValueError(_ERROR)
                key = (case_id, _text(source["id"]), version)
                if (
                    source_versions.setdefault(key, digest) != digest
                    or digest_families.setdefault(digest, family.identity) != family.identity
                ):
                    raise ValueError(_ERROR)
    return record, families


def _producer(variant: _Variant) -> JsonObject:
    producer: JsonObject = {
        "schema_version": "cognitive-autopsy-condition-input-1.0",
        "packet": deepcopy(variant.packet),
    }
    producer["input_fingerprint"] = fingerprint(producer)
    return producer


def _differences(old: object, new: object, path: tuple[str | int, ...] = ()) -> list[JsonObject]:
    if canonical_bytes(old) == canonical_bytes(new):
        return []
    if is_object(old) and is_object(new):
        left, right = _object(old), _object(new)
        if set(left) == set(right):
            return [
                delta
                for key in sorted(left)
                for delta in _differences(left[key], right[key], (*path, key))
            ]
    if is_array(old) and is_array(new) and len(old) == len(new):
        return [
            delta
            for index, (a, b) in enumerate(zip(old, new, strict=True))
            for delta in _differences(a, b, (*path, index))
        ]
    return [{"path": list(path), "old": deepcopy(old), "new": deepcopy(new)}]


def cognitive_autopsy_condition_inputs(
    manifest: object, *, expected_fingerprint: object
) -> list[JsonObject]:
    """Return dispatch envelopes; only their producer_input belongs in a model."""
    try:
        _, families = _prepare(manifest, expected_fingerprint)
        return [
            {"slot_id": v.slot, "producer_input": _producer(v)}
            for f in families
            for v in f.variants
        ]
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None


def prepare_cognitive_autopsy_conditions(
    manifest: object, *, expected_fingerprint: object
) -> JsonObject:
    """Return the controller-only lineage/namespace ledger with zero attempted slots."""
    try:
        record, families = _prepare(manifest, expected_fingerprint)
        frozen = fingerprint(record)
        slots: list[JsonObject] = []
        checks: list[JsonObject] = []
        for family in families:
            for variant in family.variants:
                slots.append(
                    {
                        "slot_id": variant.slot,
                        "root_family_id": family.identity,
                        "split": "development",
                        "outcome": variant.outcome,
                        "availability": variant.availability,
                        "status": "unattempted",
                        "decision_case_fingerprint": fingerprint(variant.case),
                        "input_fingerprint": _producer(variant)["input_fingerprint"],
                        "parent_slot_id": family.parent.slot,
                        "parent_case_fingerprint": fingerprint(family.parent.case),
                        "source_bindings": [
                            {
                                "case_id": variant.packet["case_id"],
                                "source_id": source["id"],
                                "source_version": source["version"],
                                "sha256": source["fingerprint"],
                            }
                            for source in variant.sources
                        ],
                        "mutations": _differences(family.parent.case, variant.case),
                        "session_namespace": fingerprint(
                            {"manifest": frozen, "slot": variant.slot, "purpose": "session"}
                        ),
                        "cache_namespace": fingerprint(
                            {"manifest": frozen, "slot": variant.slot, "purpose": "cache"}
                        ),
                    }
                )
            for availability in _AVAILABILITIES:
                pair = [v for v in family.variants if v.availability == availability]
                checks.append(
                    {
                        "root_family_id": family.identity,
                        "availability": availability,
                        "slot_ids": [v.slot for v in pair],
                        "a_packets_identical": True,
                        "cue_visible": availability == "before",
                    }
                )
        receipt: JsonObject = {
            "schema_version": "cognitive-autopsy-condition-preparation-1.0",
            "study_id": record["study_id"],
            "manifest_fingerprint": frozen,
            "data_class": record["data_class"],
            "reference_origin": record["reference_origin"],
            "declared_family_count": len(families),
            "planned_slot_count": len(slots),
            "attempted_slot_count": 0,
            "slots": slots,
            "input_control_checks": checks,
            "model_calls": 0,
            "model_loads": 0,
            "namespace_isolation_observed": False,
            "model_qualified": False,
            "clinical_capability_qualified": False,
            "limitations": [
                "Caller-declared synthetic development conditions; semantic valence and clinical coherence are unverified.",
                "Only decision-time A packets are prepared; no B/C view or model experiment is executed.",
                "Namespace requirements are allocated; actual session and cache isolation remains unobserved.",
                "Declared family grouping and source identity checks do not establish statistical independence.",
            ],
        }
        receipt["receipt_fingerprint"] = fingerprint(receipt)
        return receipt
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
