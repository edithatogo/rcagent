"""Synthetic factorial preparation controls, independent of model execution."""

from __future__ import annotations

import json
from collections.abc import Iterator
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from typing import Never

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tools import cognitive_autopsy_conditions as condition_adapter
from tools.cognitive_autopsy_conditions import (
    cognitive_autopsy_condition_inputs,
    prepare_cognitive_autopsy_conditions,
)
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, is_object, require_object

FIXTURE = Path(__file__).parent / "fixtures" / "cognitive-autopsy-conditions.json"
ERROR = "^invalid or inadmissible cognitive-autopsy condition manifest$"
CUTOFF = "2026-12-20T10:00:00Z"
_UNSET = object()


def obj(value: object) -> JsonObject:
    return require_object(value, context="condition test object")


def array(value: object) -> list[object]:
    assert is_array(value)
    return value


def rows(value: object) -> list[JsonObject]:
    return [obj(item) for item in array(value)]


def fixture() -> JsonObject:
    return obj(json.loads(FIXTURE.read_text(encoding="utf-8")))


def family(manifest: JsonObject) -> JsonObject:
    return rows(manifest["families"])[0]


def variants(manifest: JsonObject) -> list[JsonObject]:
    return rows(family(manifest)["variants"])


def decision(variant: JsonObject) -> JsonObject:
    return obj(variant["decision_case"])


def timeline(case: JsonObject) -> JsonObject:
    return obj(case["timeline"])


def objects(value: object) -> Iterator[JsonObject]:
    if is_object(value):
        yield value
        for item in value.values():
            yield from objects(item)
    elif is_array(value):
        for item in value:
            yield from objects(item)


def rewrite_source(
    case: JsonObject,
    sid: str,
    *,
    replacements: dict[str, str] | None = None,
    version: int | None = None,
    prefix: str = "",
) -> None:
    """Rebind authored source bytes and all matching spans without repairing production input."""
    source = next(item for item in rows(timeline(case)["sources"]) if item["id"] == sid)
    text = source["content"]
    assert isinstance(text, str)
    changes = replacements or {}
    for before, after in changes.items():
        text = text.replace(before, after)
    text = prefix + text
    selected_version = source["version"] if version is None else version
    assert type(selected_version) is int
    digest = "sha256:" + sha256(text.encode("utf-8")).hexdigest()
    source.update(content=text, fingerprint=digest, version=selected_version)
    for row in objects(case):
        if row.get("source_id") != sid:
            continue
        row["source_version"] = selected_version
        if "source_sha256" not in row:
            continue
        quote = row["text"]
        assert isinstance(quote, str)
        for before, after in changes.items():
            quote = quote.replace(before, after)
        start = text.index(quote)
        row.update(
            source_sha256=digest,
            start_byte=len(text[:start].encode("utf-8")),
            end_byte=len(text[: start + len(quote)].encode("utf-8")),
            text=quote,
        )


def entitlement(case: JsonObject, sid: str) -> JsonObject:
    return next(item for item in rows(case["entitlements"]) if item["source_id"] == sid)


def reject(manifest: object, *, expected: object = _UNSET) -> None:
    digest = fingerprint(manifest) if expected is _UNSET else expected
    with pytest.raises(ValueError, match=ERROR):
        prepare_cognitive_autopsy_conditions(manifest, expected_fingerprint=digest)
    with pytest.raises(ValueError, match=ERROR):
        cognitive_autopsy_condition_inputs(manifest, expected_fingerprint=digest)


def test_six_cell_fixture_has_independent_d3_controls() -> None:
    manifest = fixture()
    packets = {
        (str(row["outcome"]), str(row["availability"])): assemble_decision_packet(decision(row))
        for row in variants(manifest)
    }
    assert set(packets) == {
        (outcome, availability)
        for outcome in ("favourable", "unfavourable")
        for availability in ("before", "after", "unknown")
    }
    for availability in ("before", "after", "unknown"):
        assert packets["favourable", availability] == packets["unfavourable", availability]
        ids = {event["event_id"] for event in packets["favourable", availability]["events"]}
        assert ids == ({"background", "cue"} if availability == "before" else {"background"})


def test_preparation_retains_all_unattempted_slots_and_parent_lineage() -> None:
    manifest = fixture()
    frozen = fingerprint(manifest)
    report = obj(prepare_cognitive_autopsy_conditions(manifest, expected_fingerprint=frozen))
    assert report["schema_version"] == "cognitive-autopsy-condition-preparation-1.0"
    assert report["study_id"] == manifest["study_id"]
    assert report["manifest_fingerprint"] == frozen
    assert report["declared_family_count"] == 1
    assert report["planned_slot_count"] == 6
    assert report["attempted_slot_count"] == report["model_calls"] == report["model_loads"] == 0
    assert report["namespace_isolation_observed"] is False
    assert report["model_qualified"] is False
    assert report["clinical_capability_qualified"] is False
    slots = rows(report["slots"])
    assert {slot["slot_id"] for slot in slots} == {f"s{number:04d}" for number in range(1, 7)}
    assert {slot["status"] for slot in slots} == {"unattempted"}
    assert {slot["split"] for slot in slots} == {"development"}
    assert {slot["root_family_id"] for slot in slots} == {family(manifest)["id"]}
    assert {slot["parent_slot_id"] for slot in slots} == {"s0001"}
    parent = decision(variants(manifest)[0])
    assert {slot["parent_case_fingerprint"] for slot in slots} == {fingerprint(parent)}
    assert len(array(report["input_control_checks"])) == 3
    assert report["receipt_fingerprint"] == fingerprint(
        {key: value for key, value in report.items() if key != "receipt_fingerprint"}
    )


def test_mutation_ledger_reconstructs_each_full_case_from_parent() -> None:
    manifest = fixture()
    report = obj(
        prepare_cognitive_autopsy_conditions(manifest, expected_fingerprint=fingerprint(manifest))
    )
    cases = {row["slot_id"]: decision(row) for row in variants(manifest)}
    parent = cases["s0001"]
    for slot in rows(report["slots"]):
        reconstructed = deepcopy(parent)
        paths: set[bytes] = set()
        for mutation in rows(slot["mutations"]):
            assert set(mutation) == {"path", "old", "new"}
            path = array(mutation["path"])
            assert path
            assert canonical_bytes(path) not in paths
            paths.add(canonical_bytes(path))
            current: object = reconstructed
            for component in path[:-1]:
                if type(component) is int:
                    current = array(current)[component]
                else:
                    assert isinstance(component, str)
                    current = obj(current)[component]
            final = path[-1]
            if type(final) is int:
                values = array(current)
                assert canonical_bytes(values[final]) == canonical_bytes(mutation["old"])
                values[final] = deepcopy(mutation["new"])
            else:
                assert isinstance(final, str)
                fields = obj(current)
                assert canonical_bytes(fields[final]) == canonical_bytes(mutation["old"])
                fields[final] = deepcopy(mutation["new"])
        assert reconstructed == cases[slot["slot_id"]]
        assert slot["decision_case_fingerprint"] == fingerprint(reconstructed)
        assert rows(slot["source_bindings"]) == [
            {
                "case_id": timeline(reconstructed)["case_id"],
                "source_id": source["id"],
                "source_version": source["version"],
                "sha256": source["fingerprint"],
            }
            for source in rows(timeline(reconstructed)["sources"])
        ]
        assert bool(paths) is (slot["slot_id"] != "s0001")


def test_producer_payload_contains_only_bound_original_packet() -> None:
    manifest = fixture()
    frozen = fingerprint(manifest)
    envelopes = rows(cognitive_autopsy_condition_inputs(manifest, expected_fingerprint=frozen))
    cases = {row["slot_id"]: decision(row) for row in variants(manifest)}
    assert len(envelopes) == 6
    for envelope in envelopes:
        assert set(envelope) == {"slot_id", "producer_input"}
        producer = obj(envelope["producer_input"])
        assert set(producer) == {"schema_version", "packet", "input_fingerprint"}
        assert producer["schema_version"] == "cognitive-autopsy-condition-input-1.0"
        assert producer["packet"] == assemble_decision_packet(cases[envelope["slot_id"]])
        assert producer["input_fingerprint"] == fingerprint(
            {key: value for key, value in producer.items() if key != "input_fingerprint"}
        )
        serialized = canonical_bytes(producer)
        for forbidden in (
            b"favourable",
            b"unfavourable",
            b"synthetic-meeting-family",
            b"development",
            b"mutations",
            b"root_family_id",
            str(envelope["slot_id"]).encode(),
            frozen.encode(),
        ):
            assert forbidden not in serialized


def test_outcome_changes_do_not_change_producer_inputs_or_input_fingerprints() -> None:
    manifest = fixture()
    inputs = rows(
        cognitive_autopsy_condition_inputs(manifest, expected_fingerprint=fingerprint(manifest))
    )
    indexed = {row["slot_id"]: row["producer_input"] for row in inputs}
    for favourable, unfavourable in (("s0001", "s0004"), ("s0002", "s0005"), ("s0003", "s0006")):
        assert canonical_bytes(indexed[favourable]) == canonical_bytes(indexed[unfavourable])
    assert indexed["s0001"] != indexed["s0002"]
    assert indexed["s0002"] == indexed["s0003"]


def test_namespaces_are_unique_even_for_identical_inputs() -> None:
    manifest = fixture()
    frozen = fingerprint(manifest)
    report = obj(prepare_cognitive_autopsy_conditions(manifest, expected_fingerprint=frozen))
    slots = rows(report["slots"])
    for namespace in ("session_namespace", "cache_namespace"):
        values = [slot[namespace] for slot in slots]
        assert all(isinstance(value, str) and value for value in values)
        assert len({str(value) for value in values}) == 6
    assert {slot["session_namespace"] for slot in slots}.isdisjoint(
        {slot["cache_namespace"] for slot in slots}
    )
    assert prepare_cognitive_autopsy_conditions(manifest, expected_fingerprint=frozen) == report
    manifest["study_id"] = "a-different-preparation"
    other = obj(
        prepare_cognitive_autopsy_conditions(manifest, expected_fingerprint=fingerprint(manifest))
    )
    assert {slot["session_namespace"] for slot in rows(other["slots"])}.isdisjoint(
        {slot["session_namespace"] for slot in slots}
    )


def test_preparation_and_output_mutation_do_not_mutate_input_or_other_outputs() -> None:
    manifest = fixture()
    original = canonical_bytes(manifest)
    frozen = fingerprint(manifest)
    first = obj(prepare_cognitive_autopsy_conditions(manifest, expected_fingerprint=frozen))
    second = deepcopy(first)
    inputs = rows(cognitive_autopsy_condition_inputs(manifest, expected_fingerprint=frozen))
    counterpart = deepcopy(inputs[3])
    packet = obj(obj(inputs[0]["producer_input"])["packet"])
    obj(rows(packet["events"])[0]["evidence"])["text"] = "mutated output quote"
    rows(rows(first["slots"])[0]["source_bindings"])[0]["sha256"] = "mutated output digest"
    assert inputs[3] == counterpart
    assert canonical_bytes(manifest) == original
    assert prepare_cognitive_autopsy_conditions(manifest, expected_fingerprint=frozen) == second


@pytest.mark.parametrize("bad", [None, True, 1, "manifest", [], {}, {"families": []}])
def test_non_manifest_inputs_fail_with_generic_error(bad: object) -> None:
    reject(bad)


@pytest.mark.parametrize("bad", [None, True, 1, "", "sha256:bad", "sha256:" + "0" * 64])
def test_external_manifest_binding_is_required(bad: object) -> None:
    reject(fixture(), expected=bad)


@pytest.mark.parametrize(
    ("field", "bad"),
    [
        ("schema_version", "cognitive-autopsy-conditions-2.0"),
        ("study_id", ""),
        ("study_id", True),
        ("study_id", "x" * 10_000),
        ("data_class", "clinical"),
        ("reference_origin", "candidate-generated"),
        ("families", []),
        ("families", {}),
    ],
)
def test_manifest_fields_reject_after_digest_is_recomputed(field: str, bad: object) -> None:
    manifest = fixture()
    manifest[field] = bad
    reject(manifest)


def test_unknown_top_level_field_and_rebound_frozen_manifest_reject() -> None:
    manifest = fixture()
    frozen = fingerprint(manifest)
    manifest["study_id"] = "rebound-study"
    reject(manifest, expected=frozen)
    manifest["private_note"] = "must-not-appear-in-errors"
    reject(manifest)


@pytest.mark.parametrize(
    ("field", "bad"),
    [
        ("id", True),
        ("split", "test"),
        ("parent_slot_id", "s0004"),
        ("cue_event_id", "missing-cue"),
        ("outcome_event_id", "cue"),
        ("availability_source_id", "outcome"),
        ("outcome_source_id", "cue-availability"),
        ("variants", []),
    ],
)
def test_family_contract_rejects(field: str, bad: object) -> None:
    manifest = fixture()
    family(manifest)[field] = bad
    reject(manifest)


@pytest.mark.parametrize(
    ("field", "bad"),
    [
        ("slot_id", "s1"),
        ("slot_id", "s0002"),
        ("slot_id", True),
        ("outcome", "unknown"),
        ("outcome", False),
        ("availability", "sometimes"),
        ("availability", True),
        ("decision_case", None),
    ],
)
def test_variant_fields_reject(field: str, bad: object) -> None:
    manifest = fixture()
    variants(manifest)[0][field] = bad
    reject(manifest)


def test_missing_duplicate_and_excess_factor_cells_reject() -> None:
    missing = fixture()
    array(family(missing)["variants"]).pop()
    reject(missing)
    duplicate = fixture()
    variants(duplicate)[1]["availability"] = "before"
    reject(duplicate)
    excess = fixture()
    array(family(excess)["variants"]).append(deepcopy(variants(excess)[0]))
    reject(excess)


@pytest.mark.parametrize("bad", [True, False, 1.0, "1", 0, -1])
def test_source_version_types_and_ranges_reject(bad: object) -> None:
    manifest = fixture()
    source = rows(timeline(decision(variants(manifest)[0]))["sources"])[0]
    source["version"] = bad
    reject(manifest)


@pytest.mark.parametrize("fault", ["content", "digest", "coordinate", "span_digest"])
def test_source_or_span_rebinding_rejects(fault: str) -> None:
    manifest = fixture()
    case = decision(variants(manifest)[0])
    source = rows(timeline(case)["sources"])[0]
    evidence = obj(rows(timeline(case)["events"])[0]["evidence"])
    if fault == "content":
        source["content"] = "replacement source without a new hash"
    elif fault == "digest":
        source["fingerprint"] = "sha256:" + "0" * 64
    elif fault == "coordinate":
        evidence["end_byte"] = int(str(evidence["end_byte"])) + 1
    else:
        evidence["source_sha256"] = "sha256:" + "0" * 64
    reject(manifest)


def test_valid_nonfactor_source_change_is_not_an_allowed_mutation() -> None:
    manifest = fixture()
    case = decision(variants(manifest)[1])
    rewrite_source(case, "background", version=2, prefix="Additional unrelated context.\n")
    assert assemble_decision_packet(case)["cutoff_utc"] == case["cutoff_utc"]
    reject(manifest)


def test_reusing_factor_version_for_changed_source_bytes_rejects() -> None:
    manifest = fixture()
    for variant in variants(manifest):
        if variant["availability"] == "after":
            case = decision(variant)
            rewrite_source(case, "cue-availability", version=1)
            assert assemble_decision_packet(case)["cutoff_utc"] == case["cutoff_utc"]
    reject(manifest)


@pytest.mark.parametrize(
    ("level", "old", "new", "first_available"),
    [
        ("before", "2026-12-20T09:00:00Z", "2026-12-20T11:00:00Z", "2026-12-20T11:00:00Z"),
        ("after", "2026-12-20T11:00:00Z", CUTOFF, CUTOFF),
        ("unknown", "unknown", "2026-12-20T09:00:00Z", None),
        ("before", "2026-12-20T09:00:00Z", "unknown", None),
    ],
)
def test_availability_factor_must_match_declared_level(
    level: str, old: str, new: str, first_available: str | None
) -> None:
    manifest = fixture()
    for variant in variants(manifest):
        if variant["availability"] == level:
            case = decision(variant)
            rewrite_source(case, "cue-availability", replacements={old: new})
            entitlement(case, "cue-availability")["first_available_utc"] = first_available
    reject(manifest)


@pytest.mark.parametrize("level", ["before", "after", "unknown"])
def test_availability_source_entitlement_must_agree_with_declared_clock(level: str) -> None:
    manifest = fixture()
    for variant in variants(manifest):
        if variant["availability"] == level:
            entitlement(decision(variant), "cue-availability")["first_available_utc"] = (
                "2026-12-20T09:01:00Z"
            )
    reject(manifest)


def test_hidden_availability_cannot_change_with_outcome_valence() -> None:
    manifest = fixture()
    pair = [row for row in variants(manifest) if row["availability"] == "after"]
    changed = decision(pair[1])
    rewrite_source(
        changed,
        "cue-availability",
        replacements={"2026-12-20T11:00:00Z": "2026-12-20T11:10:00Z"},
        version=4,
    )
    entitlement(changed, "cue-availability")["first_available_utc"] = "2026-12-20T11:10:00Z"
    assert assemble_decision_packet(decision(pair[0])) == assemble_decision_packet(changed)
    reject(manifest)


def test_hidden_outcome_clock_span_cannot_drift_with_availability() -> None:
    manifest = fixture()
    instant = "2026-12-20T12:00:00Z"
    for variant in variants(manifest):
        rewrite_source(decision(variant), "outcome", prefix="Repeated timestamp: " + instant + "\n")
    case = decision(variants(manifest)[1])
    source = next(row for row in rows(timeline(case)["sources"]) if row["id"] == "outcome")
    text = source["content"]
    assert isinstance(text, str)
    second = text.index(instant, text.index(instant) + 1)
    clock = next(row for row in rows(timeline(case)["clocks"]) if row["id"] == "result-event")
    evidence = obj(clock["evidence"])
    evidence["start_byte"] = len(text[:second].encode("utf-8"))
    evidence["end_byte"] = len(text[: second + len(instant)].encode("utf-8"))
    assert assemble_decision_packet(case) == assemble_decision_packet(
        decision(variants(manifest)[4])
    )
    reject(manifest)


@pytest.mark.parametrize("clock_text", ["2026-12-20T09:00", "2026-12-20T09:00-00:00"])
def test_unresolved_timezone_is_not_the_explicit_unknown_factor(clock_text: str) -> None:
    manifest = fixture()
    for variant in variants(manifest):
        if variant["availability"] == "unknown":
            case = decision(variant)
            rewrite_source(case, "cue-availability", replacements={"unknown": clock_text})
            assert assemble_decision_packet(case)["cutoff_utc"] == case["cutoff_utc"]
    reject(manifest)


@pytest.mark.parametrize("new", [CUTOFF, "2026-12-20T09:00:00Z", "unknown"])
def test_outcome_occurrence_must_be_strictly_later(new: str) -> None:
    manifest = fixture()
    for variant in variants(manifest):
        rewrite_source(decision(variant), "outcome", replacements={"2026-12-20T12:00:00Z": new})
    reject(manifest)


@pytest.mark.parametrize("value", [None, CUTOFF, "2026-12-20T09:00:00Z"])
def test_outcome_source_entitlement_must_be_strictly_later(value: object) -> None:
    manifest = fixture()
    for variant in variants(manifest):
        entitlement(decision(variant), "outcome")["first_available_utc"] = value
    reject(manifest)


def test_outcome_clocks_cannot_change_with_valence() -> None:
    manifest = fixture()
    for variant in variants(manifest):
        if variant["outcome"] == "unfavourable":
            rewrite_source(
                decision(variant),
                "outcome",
                replacements={"2026-12-20T12:05:00Z": "2026-12-20T12:06:00Z"},
            )
    reject(manifest)


def test_opposite_outcome_declarations_require_different_exact_text() -> None:
    manifest = fixture()
    for variant in variants(manifest):
        if variant["outcome"] == "unfavourable":
            rewrite_source(
                decision(variant), "outcome", replacements={"unfavourable": "favourable"}
            )
    reject(manifest)


def test_cutoff_and_nonfactor_event_properties_cannot_change() -> None:
    manifest = fixture()
    decision(variants(manifest)[1])["cutoff_utc"] = "2026-12-20T10:30:00Z"
    reject(manifest)


def test_factor_source_cannot_supply_an_unrelated_event() -> None:
    manifest = fixture()
    for variant in variants(manifest):
        case = decision(variant)
        outcome_event = rows(timeline(case)["events"])[2]
        array(timeline(case)["events"]).append(
            {
                "id": "unrelated-outcome-source-event",
                "evidence": deepcopy(outcome_event["evidence"]),
            }
        )
        array(case["labels"]).append(
            {
                "event_id": "unrelated-outcome-source-event",
                "kind": "observation",
                "speaker_role": None,
            }
        )
        assert assemble_decision_packet(case)["cutoff_utc"] == case["cutoff_utc"]
    reject(manifest)


def test_availability_factor_cannot_also_supply_cue_event_time() -> None:
    manifest = fixture()
    for variant in variants(manifest):
        case = decision(variant)
        clocks = rows(timeline(case)["clocks"])
        declared_availability = next(item for item in clocks if item["id"] == "cue-availability")
        event_time = next(item for item in clocks if item["id"] == "cue-event")
        event_time["evidence"] = deepcopy(declared_availability["evidence"])
        assert assemble_decision_packet(case)["cutoff_utc"] == case["cutoff_utc"]
    reject(manifest)


def test_extra_recipient_availability_assertion_rejects_even_if_not_in_packet() -> None:
    manifest = fixture()
    for variant in variants(manifest):
        case = decision(variant)
        array(timeline(case)["recipients"]).append("unrelated-recipient")
        extra = deepcopy(
            next(
                item for item in rows(timeline(case)["clocks"]) if item["id"] == "cue-availability"
            )
        )
        extra["id"] = "other-cue-availability"
        extra["recipient_id"] = "unrelated-recipient"
        array(timeline(case)["clocks"]).append(extra)
        assert assemble_decision_packet(case)["cutoff_utc"] == case["cutoff_utc"]
    reject(manifest)
    manifest = fixture()
    labels = rows(decision(variants(manifest)[1])["labels"])
    labels[1]["speaker_role"] = "patient"
    reject(manifest)


def cloned_family(
    manifest: JsonObject, *, distinct_sources: bool, distinct_case: bool
) -> JsonObject:
    clone = deepcopy(family(manifest))
    clone["id"] = "second-declared-family"
    clone["parent_slot_id"] = "s0007"
    for index, variant in enumerate(rows(clone["variants"]), 7):
        variant["slot_id"] = f"s{index:04d}"
        case = decision(variant)
        if distinct_case:
            for record in objects(case):
                if "case_id" in record:
                    record["case_id"] = "synthetic-caw12-second-case"
        if distinct_sources:
            for source in rows(timeline(case)["sources"]):
                sid = source["id"]
                assert isinstance(sid, str)
                rewrite_source(case, sid, prefix="Second wholly synthetic scenario.\n")
    return clone


@pytest.mark.parametrize(
    ("distinct_case", "distinct_sources"), [(False, False), (False, True), (True, False)]
)
def test_known_case_or_source_duplicates_cannot_be_split_between_families(
    distinct_case: bool, distinct_sources: bool
) -> None:
    manifest = fixture()
    array(manifest["families"]).append(
        cloned_family(manifest, distinct_case=distinct_case, distinct_sources=distinct_sources)
    )
    reject(manifest)


def test_two_distinct_authored_families_retain_twelve_slots_without_independence_claim() -> None:
    manifest = fixture()
    array(manifest["families"]).append(
        cloned_family(manifest, distinct_case=True, distinct_sources=True)
    )
    report = obj(
        prepare_cognitive_autopsy_conditions(manifest, expected_fingerprint=fingerprint(manifest))
    )
    assert report["declared_family_count"] == 2
    assert report["planned_slot_count"] == 12
    assert report["attempted_slot_count"] == 0
    assert len(array(report["slots"])) == 12
    assert len(array(report["input_control_checks"])) == 6


@settings(max_examples=12, deadline=None)
@given(st.sampled_from([0, 1, 2, 3, 4, 5]), st.integers(min_value=1, max_value=15))
def test_property_wrong_utf8_boundary_is_rejected(slot_index: int, offset: int) -> None:
    manifest = fixture()
    evidence = obj(
        rows(timeline(decision(variants(manifest)[slot_index]))["events"])[1]["evidence"]
    )
    start = evidence["start_byte"]
    assert type(start) is int
    evidence["start_byte"] = start + offset
    reject(manifest)


@settings(max_examples=8, deadline=None)
@given(st.text(alphabet="éΩ中abc", min_size=1, max_size=12))
def test_property_hidden_outcome_source_prefix_does_not_enter_producer(payload: str) -> None:
    manifest = fixture()
    baseline = cognitive_autopsy_condition_inputs(
        manifest, expected_fingerprint=fingerprint(manifest)
    )
    for variant in variants(manifest):
        rewrite_source(decision(variant), "outcome", prefix=payload + "\n")
    changed = cognitive_autopsy_condition_inputs(
        manifest, expected_fingerprint=fingerprint(manifest)
    )
    assert changed == baseline


@pytest.mark.parametrize("producer", [False, True])
@pytest.mark.parametrize("escaped", [False, True])
def test_aggregate_byte_limit_precedes_whole_value_encoding(
    monkeypatch: pytest.MonkeyPatch, producer: bool, escaped: bool
) -> None:
    # Shared immutable strings keep the probe small. The encoder spy prevents
    # allocating the oversized combined representation even on a regression.
    piece = "\x01" * 50_000 if escaped else "x" * 100_000
    payload = [piece] * (7 if escaped else 22)
    scalar_encodings: list[int] = []

    def scalar_only_encoder(value: object) -> bytes:
        if is_object(value) or is_array(value):
            raise AssertionError("whole-value encoding preceded byte admission")
        encoded = canonical_bytes(value)
        scalar_encodings.append(len(encoded))
        return encoded

    def premature_fingerprint(_value: object) -> str:
        raise AssertionError("whole-value fingerprint preceded byte admission")

    monkeypatch.setattr(condition_adapter, "canonical_bytes", scalar_only_encoder)
    monkeypatch.setattr(condition_adapter, "fingerprint", premature_fingerprint)
    api = cognitive_autopsy_condition_inputs if producer else prepare_cognitive_autopsy_conditions
    with pytest.raises(ValueError, match=ERROR):
        api(payload, expected_fingerprint="sha256:" + "0" * 64)
    assert sum(scalar_encodings) > 2_000_000


@pytest.mark.parametrize("producer", [False, True])
def test_object_entry_limit_precedes_child_list_construction(producer: bool) -> None:
    class OversizedObject(dict[str, object]):
        def items(self) -> Never:
            raise AssertionError("child enumeration preceded container admission")

    payload = OversizedObject({str(index): None for index in range(1025)})
    api = cognitive_autopsy_condition_inputs if producer else prepare_cognitive_autopsy_conditions
    with pytest.raises(ValueError, match=ERROR):
        api(payload, expected_fingerprint="sha256:" + "0" * 64)
