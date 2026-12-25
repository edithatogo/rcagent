"""Independent temporal semantics and complete scoped-view regression checks."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tests.test_faw10_d3_decision_view import case_input
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw09_d2_timeline import assemble_timeline
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.investigation_representations import View
from tools.investigation_timeline import (
    DECISION_PROFILE,
    TIMELINE_PROFILE,
    project_decision_time,
    project_timeline,
    verify_decision_time_view,
    verify_timeline_view,
)
from tools.json_shapes import JsonObject, object_rows, require_object

ORACLE_PATH = Path(__file__).parent / "fixtures" / "faw09_independent" / "d2_oracle.json"
ORACLE_SHA256 = "dd3947ac70d54ccb5436040b1a190e19bba4f5b657a7b4781574eac76be13b92"
_raw_oracle: object = json.loads(ORACLE_PATH.read_text(encoding="utf-8"))
ORACLE_CASES = object_rows(require_object(_raw_oracle, context="frozen oracle")["cases"])
FIXTURE_NAMES = (
    "timeline_partial_order",
    "timeline_uncertainty",
    "timeline_inconsistent",
    "decision_time",
    "decision_time_empty",
)


def _oracle_input(name: str) -> JsonObject:
    row = next(item for item in ORACLE_CASES if item["id"] == name)
    return deepcopy(require_object(row["input"], context="oracle case"))


def _timeline(request: JsonObject) -> JsonObject:
    return require_object(request["timeline"], context="decision fixture timeline")


def _observation(view: View) -> JsonObject:
    return require_object(view["reading"]["verified_observation"], context="admitted observation")


def fixture(name: str) -> View:
    """Build one named, original/frozen synthetic consumer fixture with real admission."""
    retrospective = {
        "timeline_partial_order": "asserted-transitive-closure",
        "timeline_uncertainty": "conflicting-event-accounts",
        "timeline_inconsistent": "self-cycle",
    }
    if name in retrospective:
        return project_timeline(_oracle_input(retrospective[name]))
    if name not in {"decision_time", "decision_time_empty"}:
        raise ValueError("unknown temporal fixture")
    request = case_input()
    if name == "decision_time_empty":
        request["recipient_id"] = "rn-b"
    packet = assemble_decision_packet(request)
    return project_decision_time(request, packet)


def _source(case_id: str, identity: str, content: str, version: int = 1) -> JsonObject:
    return {
        "case_id": case_id,
        "id": identity,
        "version": version,
        "state": "present",
        "content": content,
        "fingerprint": "sha256:" + sha256(content.encode("utf-8")).hexdigest(),
    }


def _span(source: JsonObject, quote: str) -> JsonObject:
    content = source["content"]
    assert isinstance(content, str)
    raw, quoted = content.encode("utf-8"), quote.encode("utf-8")
    start = raw.index(quoted)
    return {
        "case_id": source["case_id"],
        "source_id": source["id"],
        "source_version": source["version"],
        "source_sha256": source["fingerprint"],
        "coordinate_system": "utf8-byte",
        "start_byte": start,
        "end_byte": start + len(quoted),
        "text": quote,
    }


def _replace_source(timeline: JsonObject, identity: str, old: str, new: str) -> JsonObject:
    source = next(row for row in object_rows(timeline["sources"]) if row["id"] == identity)
    original = source["content"]
    assert isinstance(original, str)
    assert old in original
    revised = original.replace(old, new)
    source["content"] = revised
    source["fingerprint"] = "sha256:" + sha256(revised.encode("utf-8")).hexdigest()
    for category in ("events", "clocks", "relations", "amendments"):
        for row in object_rows(timeline[category]):
            evidence = require_object(row["evidence"], context="fixture evidence")
            if (evidence["source_id"], evidence["source_version"]) == (
                source["id"],
                source["version"],
            ):
                quote = evidence["text"]
                assert isinstance(quote, str)
                row["evidence"] = _span(source, quote.replace(old, new))
    return source


def _future_variant(mutation: str) -> JsonObject:
    request = case_input()
    timeline = _timeline(request)
    if mutation == "text":
        _replace_source(timeline, "b", "an adverse outcome", "a different future result")
    elif mutation == "label":
        object_rows(request["labels"])[1]["kind"] = "appraisal"
    elif mutation == "clock":
        _replace_source(timeline, "b", "2026-11-17T12:00:00Z", "2026-11-17T15:00:00Z")
    elif mutation == "other_recipient_clock":
        for clock in object_rows(timeline["clocks"]):
            if clock["id"] == "early-b":
                clock["id"] = "other-recipient-clock"
    elif mutation == "cycle":
        source = next(row for row in object_rows(timeline["sources"]) if row["id"] == "b")
        original = source["content"]
        assert isinstance(original, str)
        source = _replace_source(timeline, "b", original, original + "\nLate before early.")
        timeline["relations"] = [
            *object_rows(timeline["relations"]),
            {
                "id": "future-reverse",
                "before_event_id": "late",
                "after_event_id": "early",
                "evidence": _span(source, "Late before early."),
            },
        ]
    elif mutation == "amendment":
        source = _source(
            "synthetic-decision-case",
            "a",
            "Corrected availability: 2026-11-17T13:00:00Z",
            2,
        )
        timeline["sources"] = [*object_rows(timeline["sources"]), source]
        timeline["clocks"] = [
            *object_rows(timeline["clocks"]),
            {
                "id": "future-corrected",
                "event_id": "early",
                "kind": "availability",
                "recipient_id": "rn-a",
                "evidence": _span(source, "2026-11-17T13:00:00Z"),
            },
        ]
        timeline["amendments"] = [
            *object_rows(timeline["amendments"]),
            {
                "id": "future-amendment",
                "earlier_clock_id": "early-a",
                "later_clock_id": "future-corrected",
                "evidence": _span(source, "Corrected availability"),
            },
        ]
        request["entitlements"] = [
            *object_rows(request["entitlements"]),
            {
                "source_id": "a",
                "source_version": 2,
                "recipient_id": "rn-a",
                "first_available_utc": "2026-11-17T13:00:00Z",
            },
        ]
    elif mutation == "extra_event":
        source = _source(
            "synthetic-decision-case",
            "future-extra-source",
            "Future extra assertion.\n2026-11-17T14:00:00Z",
        )
        timeline["sources"] = [*object_rows(timeline["sources"]), source]
        timeline["events"] = [
            *object_rows(timeline["events"]),
            {"id": "future-extra-event", "evidence": _span(source, "Future extra assertion.")},
        ]
        timeline["clocks"] = [
            *object_rows(timeline["clocks"]),
            {
                "id": "future-extra-clock",
                "event_id": "future-extra-event",
                "kind": "availability",
                "recipient_id": "rn-a",
                "evidence": _span(source, "2026-11-17T14:00:00Z"),
            },
        ]
        request["labels"] = [
            *object_rows(request["labels"]),
            {"event_id": "future-extra-event", "kind": "observation", "speaker_role": None},
        ]
        request["entitlements"] = [
            *object_rows(request["entitlements"]),
            {
                "source_id": "future-extra-source",
                "source_version": 1,
                "recipient_id": "rn-a",
                "first_available_utc": "2026-11-17T14:00:00Z",
            },
        ]
    elif mutation == "remove_future":
        timeline["sources"] = [row for row in object_rows(timeline["sources"]) if row["id"] != "b"]
        timeline["events"] = [row for row in object_rows(timeline["events"]) if row["id"] != "late"]
        timeline["clocks"] = [
            row for row in object_rows(timeline["clocks"]) if row["event_id"] != "late"
        ]
        timeline["relations"] = []
        request["labels"] = [
            row for row in object_rows(request["labels"]) if row["event_id"] != "late"
        ]
        request["entitlements"] = [
            row for row in object_rows(request["entitlements"]) if row["source_id"] != "b"
        ]
    elif mutation == "permutation":
        for key in ("sources", "events", "clocks", "relations", "amendments"):
            timeline[key] = list(reversed(object_rows(timeline[key])))
        for key in ("labels", "entitlements"):
            request[key] = list(reversed(object_rows(request[key])))
    else:
        raise ValueError("unknown future mutation")
    return request


def _rehashed(view: View) -> JsonObject:
    changed: JsonObject = deepcopy(dict(view))
    changed["reading_json"] = canonical_bytes(changed["reading"]).decode("utf-8")
    changed["view_fingerprint"] = fingerprint(
        {key: value for key, value in changed.items() if key not in {"reading", "view_fingerprint"}}
    )
    return changed


def test_independent_oracle_identity_is_unchanged() -> None:
    assert sha256(ORACLE_PATH.read_bytes()).hexdigest() == ORACLE_SHA256
    assert len(ORACLE_CASES) == 34


@pytest.mark.parametrize("case", ORACLE_CASES, ids=[str(row["id"]) for row in ORACLE_CASES])
def test_all_frozen_literal_temporal_semantics_and_exact_source_bindings(case: JsonObject) -> None:
    raw = require_object(case["input"], context="literal input")
    expected = require_object(case["expected"], context="literal expectations")
    before = canonical_bytes(raw)
    view = project_timeline(raw)
    observation = _observation(view)
    assert canonical_bytes(raw) == before
    assert view["method"] == "timeline"
    assert view["profile"] == TIMELINE_PROFILE
    assert view["reading"]["clock_detail_scope"] == "source_assertions"
    assert view["reading"]["presentation_order_is_temporal_evidence"] is False
    assert [
        {key: row[key] for key in ("id", "event_time", "recording_time", "availability")}
        for row in object_rows(observation["events"])
    ] == expected["events"]
    assert [
        {key: row[key] for key in ("id", "interpretation", "active", "superseded_by")}
        for row in object_rows(observation["clock_assertions"])
    ] == expected["clocks"]
    assert observation["pairs"] == expected["pairs"]
    assert observation["consistency"] == expected["consistency"]
    assert (observation["display_order"] is not None) == expected["display_order_present"]
    assert observation["display_order_is_temporal_evidence"] is False

    direct = [*object_rows(expected["asserted_edges"]), *object_rows(expected["interval_edges"])]
    assert sorted(canonical_bytes(row) for row in object_rows(observation["edges"])) == sorted(
        canonical_bytes(row) for row in direct
    )
    rendered = object_rows(view["reading"]["relationships"])
    assert sorted(
        canonical_bytes(
            {key: row[key] for key in ("before_event_id", "after_event_id", "kind", "support_ids")}
        )
        for row in rendered
    ) == sorted(canonical_bytes(row) for row in direct)

    sources = {(row["id"], row["version"]): row["content"] for row in object_rows(raw["sources"])}
    labels = {
        row["event_id"]: row["display_label"] for row in object_rows(view["reading"]["bindings"])
    }
    for input_key, result_key in (
        ("events", "events"),
        ("clocks", "clock_assertions"),
        ("relations", "relations"),
        ("amendments", "amendments"),
    ):
        actual = {row["id"]: row for row in object_rows(observation[result_key])}
        for original in object_rows(raw[input_key]):
            span = require_object(original["evidence"], context="literal source span")
            preserved = require_object(actual[original["id"]]["evidence"], context="preserved span")
            assert {key: preserved[key] for key in span} == span
            assert preserved["verified"] is True
            content = sources[(span["source_id"], span["source_version"])]
            start, end, quote = span["start_byte"], span["end_byte"], span["text"]
            assert isinstance(content, str)
            assert isinstance(start, int)
            assert isinstance(end, int)
            assert isinstance(quote, str)
            assert content.encode("utf-8")[start:end].decode("utf-8") == quote
            if input_key == "events":
                label = labels[original["id"]]
                assert isinstance(label, str)
                assert quote in label
            if input_key == "clocks":
                label = labels[original["event_id"]]
                assert isinstance(label, str)
                assert quote in label
    assert verify_timeline_view(raw, view)


def test_transitive_pair_is_not_drawn_as_a_direct_assertion() -> None:
    view = fixture("timeline_partial_order")
    observation = _observation(view)
    relationships = object_rows(view["reading"]["relationships"])
    assert [(row["before_event_id"], row["after_event_id"]) for row in relationships] == [
        ("A", "B"),
        ("B", "C"),
    ]
    pair = next(
        row
        for row in object_rows(observation["pairs"])
        if (row["left_event_id"], row["right_event_id"]) == ("A", "C")
    )
    assert pair["order"] == "before"
    assert pair["basis"] == ["transitive"]
    assert all("not causation" in str(row["meaning"]) for row in relationships)


def test_self_cycle_remains_an_edge_when_pair_table_is_empty() -> None:
    view = fixture("timeline_inconsistent")
    observation = _observation(view)
    assert observation["pairs"] == []
    assert observation["display_order"] is None
    assert observation["consistency"] == {
        "status": "inconsistent",
        "cycle_event_ids": ["A"],
        "infeasible_event_ids": [],
    }
    relation = object_rows(view["reading"]["relationships"])[0]
    assert relation["from_id"] == relation["to_id"] == "n0"
    assert "Chronology inconsistent; no accepted display order" in str(
        object_rows(view["reading"]["bindings"])[0]["display_label"]
    )


@pytest.mark.parametrize(
    ("name", "markers"),
    [
        ("no-clock-substitution", ("Occurrence: unknown", "Recording: known")),
        ("named-dst-fold", ("named_timezone_unresolved", "Occurrence: unresolved")),
        ("named-dst-gap", ("named_timezone_unresolved", "Occurrence: unresolved")),
        ("explicit-fold-alternatives", ("Occurrence: ambiguous", " OR ")),
        ("conflicting-event-accounts", ("Occurrence: conflicting", "conflicting_clock_assertions")),
        ("known-and-unknown-account", ("Occurrence: unresolved", "explicit_unknown")),
    ],
)
def test_clock_uncertainty_is_visible_without_timezone_or_clock_substitution(
    name: str, markers: tuple[str, ...]
) -> None:
    view = project_timeline(_oracle_input(name))
    labels = "\n".join(
        str(row["display_label"]) for row in object_rows(view["reading"]["bindings"])
    )
    for marker in markers:
        assert marker in labels
    if name == "no-clock-substitution":
        assert view["reading"]["relationships"] == []


@pytest.mark.parametrize("name", FIXTURE_NAMES)
def test_named_consumer_fixtures_preserve_complete_observation(name: str) -> None:
    view = fixture(name)
    fixture_path = (
        Path(__file__).parents[1]
        / "packages"
        / "mermaid-investigation-diagrams"
        / "examples"
        / "canonical"
        / f"{name}.json"
    )
    committed: object = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert canonical_bytes(committed) == canonical_bytes(dict(view))
    assert json.loads(view["reading_json"]) == view["reading"]
    assert view["record_fingerprint"] == fingerprint(_observation(view))
    assert view["input_fingerprint"] == fingerprint(
        {"observation": _observation(view), "profile": view["profile"]}
    )
    assert view["mermaid"].startswith("flowchart TB\n")
    assert view["data_class"] == "generated_synthetic"


def test_decision_view_contains_only_the_public_replayed_packet() -> None:
    request = case_input()
    packet = assemble_decision_packet(request)
    view = project_decision_time(request, packet)
    assert view["profile"] == DECISION_PROFILE
    assert _observation(view) == dict(packet)
    assert view["reading"]["clock_detail_scope"] == "summary_only"
    assert set(view["reading"]) == {
        "scope",
        "verified_observation",
        "bindings",
        "relationships",
        "clock_detail_scope",
        "fingerprint_scope",
        "presentation_order_is_temporal_evidence",
    }
    exported = canonical_bytes(dict(view)).decode("utf-8")
    for hidden in (
        "Later test result confirms an adverse outcome.",
        "Internal note intentionally not included.",
        "late-time",
        "late-record",
        "late-a",
        "early-b",
        '"entitlements"',
        '"first_available_utc"',
        '"clock_assertions"',
    ):
        assert hidden not in exported
    assert "not proof that no concern existed" in exported
    assert "per-span secrecy is not established" in exported
    assert verify_decision_time_view(request, packet, view)


@pytest.mark.parametrize(
    "mutation",
    [
        "text",
        "label",
        "clock",
        "other_recipient_clock",
        "cycle",
        "amendment",
        "extra_event",
        "remove_future",
        "permutation",
    ],
)
def test_valid_hidden_changes_leave_the_entire_view_unchanged(mutation: str) -> None:
    baseline = fixture("decision_time")
    request = _future_variant(mutation)
    packet = assemble_decision_packet(request)
    view = project_decision_time(request, packet)
    assert canonical_bytes(dict(view)) == canonical_bytes(dict(baseline))
    assert verify_decision_time_view(request, packet, view)


@settings(max_examples=20)
@given(st.text(alphabet=["a", "é", "🙂", ":", ";", "&", " ", "\n", "\r"], min_size=1, max_size=40))
def test_valid_future_source_text_noninterference_includes_all_fingerprints(value: str) -> None:
    request = case_input()
    _replace_source(_timeline(request), "b", "an adverse outcome", value)
    packet = assemble_decision_packet(request)
    assert canonical_bytes(dict(project_decision_time(request, packet))) == canonical_bytes(
        dict(fixture("decision_time"))
    )


@pytest.mark.parametrize("change", ["visible_text", "cutoff", "entitled_unquoted_bytes"])
def test_permitted_changes_are_positive_controls_and_source_version_scope_is_explicit(
    change: str,
) -> None:
    baseline = fixture("decision_time")
    request = case_input()
    if change == "visible_text":
        _replace_source(_timeline(request), "a", "Mother raised concerns", "Family raised concerns")
    elif change == "cutoff":
        request["cutoff_utc"] = "2026-11-17T13:00:00Z"
    else:
        _replace_source(
            _timeline(request),
            "a",
            "Internal note intentionally not included.",
            "Another entitled but unquoted source section.",
        )
    packet = assemble_decision_packet(request)
    view = project_decision_time(request, packet)
    assert canonical_bytes(dict(view)) != canonical_bytes(dict(baseline))
    assert view["record_fingerprint"] != baseline["record_fingerprint"]
    if change == "cutoff":
        assert [row["event_id"] for row in packet["events"]] == ["early", "late"]
    if change == "entitled_unquoted_bytes":
        assert packet["events"][0]["evidence"]["text"] == ("Mother raised concerns about pain.")
    assert not verify_decision_time_view(request, packet, baseline)


@pytest.mark.parametrize("change", ["actor", "cutoff", "source", "forged_packet"])
def test_stale_forged_or_cross_scope_packets_are_rejected(change: str) -> None:
    request = case_input()
    packet: JsonObject = dict(assemble_decision_packet(request))
    if change == "actor":
        request["recipient_id"] = "rn-b"
    elif change == "cutoff":
        request["cutoff_utc"] = "2026-11-17T13:00:00Z"
    elif change == "source":
        _replace_source(_timeline(request), "a", "Mother raised concerns", "Family raised concerns")
    else:
        packet["event_count"] = 99
    with pytest.raises(ValueError, match=r"^invalid or inadmissible decision-time representation$"):
        project_decision_time(request, packet)
    assert not verify_decision_time_view(request, packet, fixture("decision_time"))


def test_hidden_invalid_input_raises_only_a_generic_error() -> None:
    request = case_input()
    packet = assemble_decision_packet(request)
    late = object_rows(_timeline(request)["events"])[1]
    require_object(late["evidence"], context="future evidence")["source_id"] = (
        "UNENTITLED_PRIVATE_MARKER"
    )
    with pytest.raises(
        ValueError, match=r"^invalid or inadmissible decision-time representation$"
    ) as captured:
        project_decision_time(request, packet)
    assert "UNENTITLED_PRIVATE_MARKER" not in str(captured.value)
    assert captured.value.__suppress_context__ is True
    assert captured.value.__cause__ is None


def test_empty_decision_forms_have_identical_zero_event_views() -> None:
    no_sources = case_input()
    no_sources["entitlements"] = []
    no_events = case_input()
    timeline = _timeline(no_events)
    timeline["clocks"] = [row for row in object_rows(timeline["clocks"]) if row["id"] != "early-a"]
    views = [
        project_decision_time(request, assemble_decision_packet(request))
        for request in (no_sources, no_events)
    ]
    assert canonical_bytes(dict(views[0])) == canonical_bytes(dict(views[1]))
    for view in views:
        observation = _observation(view)
        assert observation["events"] == []
        assert observation["event_count"] == 0
        assert observation["family_concern_status"] == "not_documented_at_cutoff"
        assert view["reading"]["relationships"] == []
        binding = object_rows(view["reading"]["bindings"])[0]
        assert binding["kind"] == "status"
        assert binding["event_id"] is None
        assert binding["binding_id"] is None
        assert "No event assertions admitted" in str(binding["display_label"])
        assert "not proof that no concern existed" in str(binding["display_label"])


def test_empty_retrospective_view_is_status_only() -> None:
    raw = _oracle_input("asserted-transitive-closure")
    for key in ("events", "clocks", "relations", "amendments"):
        raw[key] = []
    view = project_timeline(raw)
    assert _observation(view)["event_count"] == 0
    assert object_rows(view["reading"]["bindings"])[0]["kind"] == "status"
    assert view["reading"]["relationships"] == []
    assert verify_timeline_view(raw, view)


@pytest.mark.parametrize("kind", ["observation", "outcome", "appraisal"])
def test_unknown_occurrence_is_not_substituted_for_outcome_time(kind: str) -> None:
    request = case_input()
    timeline = _timeline(request)
    timeline["clocks"] = [
        row for row in object_rows(timeline["clocks"]) if row["id"] != "early-time"
    ]
    label = object_rows(request["labels"])[0]
    label.update(kind=kind, speaker_role=None)
    view = project_decision_time(request, assemble_decision_packet(request))
    events = object_rows(_observation(view)["events"])
    if kind == "observation":
        assert len(events) == 1
        assert (
            require_object(events[0]["event_time"], context="event summary")["status"] == "unknown"
        )
    else:
        assert events == []


def test_absent_recording_and_unresolved_recording_remain_distinct() -> None:
    absent = case_input()
    timeline = _timeline(absent)
    timeline["clocks"] = [
        row for row in object_rows(timeline["clocks"]) if row["id"] != "early-record"
    ]
    absent_view = project_decision_time(absent, assemble_decision_packet(absent))
    assert _observation(absent_view)["event_count"] == 1

    unresolved = case_input()
    _replace_source(_timeline(unresolved), "a", "2026-11-17T08:20:00Z", "2026-11-17T08:20:00")
    unresolved_view = project_decision_time(unresolved, assemble_decision_packet(unresolved))
    assert _observation(unresolved_view)["event_count"] == 0


@pytest.mark.parametrize("profile", ["timeline", "decision"])
@pytest.mark.parametrize("field", ["binding_label", "scope", "observation", "unexpected"])
def test_rehashed_view_changes_cannot_replace_external_source_replay(
    profile: str, field: str
) -> None:
    view = fixture("timeline_partial_order" if profile == "timeline" else "decision_time")
    changed = deepcopy(view)
    reading = changed["reading"]
    if field == "binding_label":
        object_rows(reading["bindings"])[0]["display_label"] = "A substituted assertion"
    elif field == "scope":
        require_object(reading["scope"], context="scope")["recipient_id"] = "other"
    elif field == "observation":
        require_object(reading["verified_observation"], context="observation")["event_count"] = 99
    else:
        reading["unexpected_raw_request"] = {"hidden": "not admitted"}
    forged = _rehashed(changed)
    if profile == "timeline":
        assert not verify_timeline_view(_oracle_input("asserted-transitive-closure"), forged)
    else:
        request = case_input()
        assert not verify_decision_time_view(request, assemble_decision_packet(request), forged)


@pytest.mark.parametrize("declaration", ["real", "public", ""])
def test_only_generated_synthetic_declarations_are_accepted(declaration: str) -> None:
    raw = _oracle_input("asserted-transitive-closure")
    with pytest.raises(ValueError, match=r"^invalid or inadmissible timeline representation$"):
        project_timeline(raw, data_class=declaration)
    assert not verify_timeline_view(raw, fixture("timeline_partial_order"), data_class=declaration)
    request = case_input()
    packet = assemble_decision_packet(request)
    with pytest.raises(ValueError, match=r"^invalid or inadmissible decision-time representation$"):
        project_decision_time(request, packet, data_class=declaration)
    assert not verify_decision_time_view(
        request, packet, fixture("decision_time"), data_class=declaration
    )


def test_full_label_overflow_rejects_without_truncating_or_mutating_source() -> None:
    raw = _oracle_input("self-cycle")
    _replace_source(
        raw,
        "note",
        "A: synthetic assertion, occurrence and polarity not verified",
        "Synthetic complete assertion " + "x" * 4096,
    )
    before = canonical_bytes(raw)
    assert assemble_timeline(raw)["event_count"] == 1
    with pytest.raises(ValueError, match=r"^invalid or inadmissible timeline representation$"):
        project_timeline(raw)
    assert canonical_bytes(raw) == before


@pytest.mark.parametrize("limit", ["events", "source_bytes"])
def test_existing_d2_admission_limits_remain_effective(limit: str) -> None:
    raw = _oracle_input("self-cycle")
    if limit == "events":
        template = object_rows(raw["events"])[0]
        raw["relations"] = []
        raw["clocks"] = []
        raw["amendments"] = []
        raw["events"] = [{**template, "id": f"event-{index}"} for index in range(16)]
        accepted = project_timeline(raw)
        assert _observation(accepted)["event_count"] == 16
        assert len(object_rows(accepted["reading"]["bindings"])) == 16
        raw["events"] = [*object_rows(raw["events"]), {**template, "id": "event-16"}]
    else:
        source = object_rows(raw["sources"])[0]
        original = source["content"]
        assert isinstance(original, str)
        remaining = 65_536 - len(original.encode("utf-8"))
        padded = original + "é" * (remaining // 2) + "x" * (remaining % 2)
        assert len(padded.encode("utf-8")) == 65_536
        assert len(padded) < 65_536
        _replace_source(raw, "note", original, padded)
        accepted = project_timeline(raw)
        assert _observation(accepted)["event_count"] == 1
        assert object_rows(_observation(accepted)["sources"])[0]["bytes"] == 65_536
        oversized = padded + "x"
        assert len(oversized.encode("utf-8")) == 65_537
        assert len(oversized) < 65_536
        _replace_source(raw, "note", padded, oversized)
    with pytest.raises(ValueError, match=r"^invalid or inadmissible timeline representation$"):
        project_timeline(raw)


def test_malformed_export_and_source_inputs_do_not_verify() -> None:
    raw = _oracle_input("self-cycle")
    cyclic: JsonObject = {}
    cyclic["cycle"] = cyclic
    assert not verify_timeline_view(raw, cyclic)
    assert not verify_timeline_view({}, fixture("timeline_inconsistent"))
    request = case_input()
    packet = assemble_decision_packet(request)
    assert not verify_decision_time_view(request, packet, cyclic)
    assert not verify_decision_time_view({}, packet, fixture("decision_time"))


def test_fixture_factory_rejects_unknown_names() -> None:
    with pytest.raises(ValueError, match=r"^unknown temporal fixture$"):
        fixture("unregistered")
