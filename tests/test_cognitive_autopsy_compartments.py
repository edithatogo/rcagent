"""Synthetic checks for independent A, A+B and A+B+C projections."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tools.cognitive_autopsy_compartments import (
    cognitive_autopsy_compartment_inputs,
    prepare_cognitive_autopsy_compartments,
)
from tools.cognitive_autopsy_conditions import cognitive_autopsy_condition_inputs
from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

FIXTURE = Path(__file__).parent / "fixtures" / "cognitive-autopsy-conditions.json"
RETROSPECTIVE = "2026-12-20T16:00:00Z"
ERROR = "invalid or inadmissible cognitive-autopsy compartments"


def obj(value: object) -> JsonObject:
    return require_object(value, context="test fixture")


def rows(value: object) -> list[JsonObject]:
    if not is_array(value):
        raise ValueError("test fixture requires rows")
    return [obj(item) for item in value]


def variants(manifest: JsonObject) -> list[JsonObject]:
    return [
        variant
        for family in rows(obj(manifest["conditions"])["families"])
        for variant in rows(family["variants"])
    ]


def span(case_id: object, source: JsonObject, text: str) -> JsonObject:
    content = source["content"]
    if not isinstance(content, str):
        raise ValueError("test source text")
    data = content.encode("utf-8")
    start = data.index(text.encode("utf-8"))
    return {
        "case_id": case_id,
        "source_id": source["id"],
        "source_version": source["version"],
        "source_sha256": source["fingerprint"],
        "coordinate_system": "utf8-byte",
        "start_byte": start,
        "end_byte": start + len(text.encode("utf-8")),
        "text": text,
    }


def fixture(
    appraisal: str = "A fictional later reviewer suggested clearer explanation.",
    *,
    known_availability: bool = True,
) -> JsonObject:
    conditions = obj(json.loads(FIXTURE.read_text(encoding="utf-8")))
    manifest: JsonObject = {
        "schema_version": "cognitive-autopsy-compartments-1.0",
        "conditions": conditions,
        "conditions_fingerprint": "",
        "retrospective_cutoff_utc": RETROSPECTIVE,
    }
    for variant in variants(manifest):
        case = obj(variant["decision_case"])
        timeline = obj(case["timeline"])
        available = "2026-12-20T14:10:00Z" if known_availability else "unknown"
        content = (
            "Synthetic later appraisal.\n"
            + appraisal
            + "\nEvent 2026-12-20T14:00:00Z.\n"
            + "Recorded 2026-12-20T14:05:00Z.\nAvailable "
            + available
            + "."
        )
        source: JsonObject = {
            "case_id": timeline["case_id"],
            "id": "appraisal-source",
            "version": 1,
            "state": "present",
            "content": content,
            "fingerprint": "sha256:" + sha256(content.encode("utf-8")).hexdigest(),
        }
        timeline["sources"] = [*rows(timeline["sources"]), source]
        timeline["events"] = [
            *rows(timeline["events"]),
            {"id": "appraisal-event", "evidence": span(timeline["case_id"], source, appraisal)},
        ]
        clocks = rows(timeline["clocks"])
        for kind, text in (
            ("event", "2026-12-20T14:00:00Z"),
            ("recording", "2026-12-20T14:05:00Z"),
            ("availability", available),
        ):
            clocks.append(
                {
                    "id": "appraisal-" + kind,
                    "event_id": "appraisal-event",
                    "kind": kind,
                    "recipient_id": case["recipient_id"] if kind == "availability" else None,
                    "evidence": span(timeline["case_id"], source, text),
                }
            )
        timeline["clocks"] = clocks
        case["entitlements"] = [
            *rows(case["entitlements"]),
            {
                "source_id": source["id"],
                "source_version": source["version"],
                "recipient_id": case["recipient_id"],
                "first_available_utc": available if known_availability else None,
            },
        ]
        case["labels"] = [
            *rows(case["labels"]),
            {"event_id": "appraisal-event", "kind": "appraisal", "speaker_role": None},
        ]
    manifest["conditions_fingerprint"] = fingerprint(conditions)
    return manifest


def freeze(manifest: JsonObject) -> None:
    manifest["conditions_fingerprint"] = fingerprint(manifest["conditions"])


def inputs(manifest: JsonObject) -> list[JsonObject]:
    return cognitive_autopsy_compartment_inputs(
        manifest, expected_fingerprint=fingerprint(manifest)
    )


def receipt(manifest: JsonObject) -> JsonObject:
    return prepare_cognitive_autopsy_compartments(
        manifest, expected_fingerprint=fingerprint(manifest)
    )


def producer(envelopes: list[JsonObject], slot: str, condition: str) -> JsonObject:
    return obj(
        next(
            envelope["producer_input"]
            for envelope in envelopes
            if envelope["condition_slot_id"] == slot and envelope["condition"] == condition
        )
    )


def test_complete_eighteen_slot_grid_and_distinct_controller_namespaces() -> None:
    manifest = fixture()
    result = receipt(manifest)
    slots = rows(result["slots"])
    assert result["planned_slot_count"] == len(slots) == 18
    assert result["condition_slot_count"] == 6
    assert result["attempted_slot_count"] == result["model_calls"] == 0
    assert result["namespace_isolation_observed"] is False
    assert result["clinical_capability_qualified"] is False
    assert {slot["status"] for slot in slots} == {"unattempted"}
    assert {slot["condition"] for slot in slots} == {"A", "A+B", "A+B+C"}
    assert len({slot["slot_id"] for slot in slots}) == 18
    assert len({slot["session_namespace"] for slot in slots}) == 18
    assert len({slot["cache_namespace"] for slot in slots}) == 18


def test_original_a_packets_and_cutoffs_are_preserved() -> None:
    manifest = fixture()
    original = deepcopy(manifest)
    prepared = cognitive_autopsy_condition_inputs(
        manifest["conditions"], expected_fingerprint=manifest["conditions_fingerprint"]
    )
    projected = inputs(manifest)
    for row in prepared:
        for condition in ("A", "A+B", "A+B+C"):
            payload = producer(projected, str(row["slot_id"]), condition)
            assert payload["A"] == obj(row["producer_input"])["packet"]
            assert obj(payload["A"])["cutoff_utc"] == "2026-12-20T10:00:00Z"
    assert manifest == original


def test_retrospective_events_are_separate_and_source_bound() -> None:
    manifest = fixture()
    projected = inputs(manifest)
    a = producer(projected, "s0001", "A")
    ab = producer(projected, "s0001", "A+B")
    abc = producer(projected, "s0001", "A+B+C")
    assert set(a) == {"schema_version", "A", "input_fingerprint"}
    assert set(ab) == {"schema_version", "A", "B", "input_fingerprint"}
    assert set(abc) == {"schema_version", "A", "B", "C", "input_fingerprint"}
    assert {event["event_id"] for event in rows(obj(ab["B"])["events"])} == {"later-result"}
    assert {event["event_id"] for event in rows(obj(abc["C"])["events"])} == {"appraisal-event"}
    assert obj(ab["B"])["availability_cutoff_utc"] == RETROSPECTIVE
    assert obj(abc["C"])["availability_cutoff_utc"] == RETROSPECTIVE
    evidence = obj(rows(obj(abc["C"])["events"])[0]["evidence"])
    assert evidence["source_id"] == "appraisal-source"
    assert evidence["source_version"] == 1
    assert evidence["coordinate_system"] == "utf8-byte"
    assert evidence["verified"] is True
    assert ab["B"] == abc["B"]


def test_source_and_scorer_metadata_stay_outside_producer() -> None:
    manifest = fixture()
    projected = inputs(manifest)
    forbidden = (
        "conditions_fingerprint",
        "root_family_id",
        "manifest_fingerprint",
        "decision_case_fingerprint",
        "session_namespace",
        "cache_namespace",
        "mutations",
        "parent_slot_id",
        "separately-authored",
    )
    for envelope in projected:
        text = canonical_bytes(envelope["producer_input"]).decode("utf-8")
        assert all(key not in text for key in forbidden)
    first = variants(manifest)[0]
    appraisal_source = rows(obj(obj(first["decision_case"])["timeline"])["sources"])[-1]
    for condition in ("A", "A+B"):
        text = canonical_bytes(producer(projected, "s0001", condition)).decode("utf-8")
        assert str(appraisal_source["fingerprint"]) not in text
        assert "appraisal-source" not in text
        assert "appraisal-event" not in text


@given(st.text(alphabet="abcdef éΩ", min_size=1, max_size=24))
@settings(max_examples=5, deadline=None)
def test_changed_hidden_appraisal_cannot_change_a_or_ab(text: str) -> None:
    original = inputs(fixture())
    changed = inputs(fixture("Synthetic appraisal " + text))
    for slot in ("s0001", "s0002", "s0003", "s0004", "s0005", "s0006"):
        for condition in ("A", "A+B"):
            assert producer(original, slot, condition) == producer(changed, slot, condition)
        assert producer(original, slot, "A+B+C") != producer(changed, slot, "A+B+C")


def test_outcome_valence_changes_only_retrospective_projection() -> None:
    projected = inputs(fixture())
    for favourable, unfavourable in (("s0001", "s0004"), ("s0002", "s0005"), ("s0003", "s0006")):
        assert producer(projected, favourable, "A") == producer(projected, unfavourable, "A")
        assert producer(projected, favourable, "A+B") != producer(projected, unfavourable, "A+B")


def test_unknown_appraisal_availability_remains_withheld_everywhere() -> None:
    manifest = fixture(known_availability=False)
    projected = inputs(manifest)
    for envelope in projected:
        payload = obj(envelope["producer_input"])
        assert "appraisal-source" not in canonical_bytes(payload).decode("utf-8")
        if "C" in payload:
            assert obj(payload["C"])["events"] == []
    assert receipt(manifest)["planned_slot_count"] == 18


def test_after_and_unknown_a_views_are_not_given_hidden_distinguishing_labels() -> None:
    projected = inputs(fixture())
    assert producer(projected, "s0002", "A") == producer(projected, "s0003", "A")
    later = producer(projected, "s0002", "A+B")
    unknown = producer(projected, "s0003", "A+B")
    assert "cue" in {event["event_id"] for event in rows(obj(later["B"])["events"])}
    assert "cue" not in {event["event_id"] for event in rows(obj(unknown["B"])["events"])}


@pytest.mark.parametrize(
    "cutoff", ["2026-12-20T10:00:00Z", "2026-12-20T09:00:00Z", "bad", 42, "2026-99-99T16:00:00Z"]
)
def test_invalid_retrospective_cutoff_rejected(cutoff: object) -> None:
    manifest = fixture()
    manifest["retrospective_cutoff_utc"] = cutoff
    with pytest.raises(ValueError, match="^" + ERROR + "$"):
        inputs(manifest)


@pytest.mark.parametrize("key", ["schema_version", "conditions_fingerprint"])
def test_changed_profile_or_condition_binding_rejected(key: str) -> None:
    manifest = fixture()
    manifest[key] = "changed"
    with pytest.raises(ValueError, match="^" + ERROR + "$"):
        receipt(manifest)


def test_stale_outer_fingerprint_rejected() -> None:
    manifest = fixture()
    frozen = fingerprint(manifest)
    manifest["retrospective_cutoff_utc"] = "2026-12-20T17:00:00Z"
    with pytest.raises(ValueError, match="^" + ERROR + "$"):
        prepare_cognitive_autopsy_compartments(manifest, expected_fingerprint=frozen)


def test_extra_fields_and_unbounded_profile_rejected() -> None:
    mutations: tuple[JsonObject, ...] = (
        {"hidden_answer": "secret"},
        {"retrospective_cutoff_utc": "x" * 100_000},
        {"conditions": []},
    )
    for mutation in mutations:
        manifest = fixture()
        manifest.update(mutation)
        with pytest.raises(ValueError, match="^" + ERROR + "$"):
            inputs(manifest)


def test_appraisal_and_nonappraisal_cannot_share_source_identity() -> None:
    manifest = fixture()
    for variant in variants(manifest):
        timeline = obj(obj(variant["decision_case"])["timeline"])
        events = rows(timeline["events"])
        events[-1]["evidence"] = deepcopy(events[0]["evidence"])
    freeze(manifest)
    with pytest.raises(ValueError, match="^" + ERROR + "$"):
        inputs(manifest)


def test_cross_compartment_relation_rejected() -> None:
    manifest = fixture()
    for variant in variants(manifest):
        timeline = obj(obj(variant["decision_case"])["timeline"])
        timeline["relations"] = [
            {
                "id": "cross-relation",
                "before_event_id": "background",
                "after_event_id": "appraisal-event",
                "evidence": deepcopy(rows(timeline["events"])[-1]["evidence"]),
            }
        ]
    freeze(manifest)
    with pytest.raises(ValueError, match="^" + ERROR + "$"):
        inputs(manifest)


def test_later_source_cannot_revise_an_original_a_clock() -> None:
    manifest = fixture()
    for variant in variants(manifest):
        case = obj(variant["decision_case"])
        timeline = obj(case["timeline"])
        # A later, non-appraisal source introduces a new recording assertion on A.
        source = deepcopy(rows(timeline["sources"])[-1])
        source["id"] = "later-observation-source"
        rows_to_keep = rows(timeline["sources"])[:-1]
        timeline["sources"] = [*rows_to_keep, source]
        for event in rows(timeline["events"]):
            if event["id"] == "appraisal-event":
                obj(event["evidence"])["source_id"] = source["id"]
        clocks = rows(timeline["clocks"])
        for clock in clocks:
            if clock["event_id"] == "appraisal-event":
                obj(clock["evidence"])["source_id"] = source["id"]
        clocks.append(
            {
                "id": "late-recording-of-background",
                "event_id": "background",
                "kind": "recording",
                "recipient_id": None,
                "evidence": span(timeline["case_id"], source, "2026-12-20T14:05:00Z"),
            }
        )
        timeline["clocks"] = clocks
        rows(case["labels"])[-1]["kind"] = "observation"
        rows(case["entitlements"])[-1]["source_id"] = source["id"]
    freeze(manifest)
    with pytest.raises(ValueError, match="^" + ERROR + "$"):
        inputs(manifest)


def test_reproducible_projection_hashes_and_controller_receipt() -> None:
    manifest = fixture()
    first = inputs(manifest)
    assert inputs(manifest) == first
    assert receipt(manifest) == receipt(manifest)
    for row in first:
        payload = obj(row["producer_input"])
        assert payload["input_fingerprint"] == fingerprint(
            {key: value for key, value in payload.items() if key != "input_fingerprint"}
        )
    prepared = receipt(manifest)
    assert prepared["receipt_fingerprint"] == fingerprint(
        {key: value for key, value in prepared.items() if key != "receipt_fingerprint"}
    )
