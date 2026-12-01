"""Frozen literal labels and adverse provenance/decision-time controls."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.faw09_d2_timeline import assemble_timeline, verify_timeline
from tools.faw10_d3_decision_view import VIEW as D3_VIEW
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, require_object
from tools.timeline_linkage import link_narrative, verify_linkage

FIXTURE = Path(__file__).parent / "fixtures/timeline-linkage.json"
FROZEN_SHA256 = "0d5ecf5f9cfa4b9a9672b9200d20fa39e30f302b7774bcd4e36ae30785a3568e"


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(item) for item in value]


CASES = rows(obj(json.loads(FIXTURE.read_text(encoding="utf-8")))["cases"])


def case_input(name: str) -> JsonObject:
    return deepcopy(obj(next(case for case in CASES if case["case_id"] == name)["input"]))


def test_fixture_frozen_before_implementation() -> None:
    assert sha256(FIXTURE.read_bytes()).hexdigest() == FROZEN_SHA256
    assert len(CASES) == 13
    assert {case["split"] for case in CASES} == {"development"}


@pytest.mark.parametrize("case", CASES)
def test_literal_claims_clocks_abstentions_and_exact_spans(case: JsonObject) -> None:
    result = link_narrative(case["input"])
    segments, expected = rows(result["segments"]), rows(case["expected"])
    annotations = {row["event_id"]: row for row in rows(result["annotations"])}
    assert len(segments) == len(expected) == result["source_line_count"]
    assert len(annotations) == sum(row["status"] != "abstained" for row in expected)
    for segment, truth in zip(segments, expected, strict=True):
        assert (segment["status"], segment["reasons"]) == (truth["status"], truth["reasons"])
        evidence = obj(segment["evidence"])
        assert all(
            evidence[key] == truth[key]
            for key in ("source_id", "source_version", "start_byte", "end_byte", "text")
        )
        if segment["status"] == "abstained":
            assert segment["event_id"] is None
            continue
        annotation = annotations[segment["event_id"]]
        for key in ("actor", "action", "assertion"):
            assert annotation[key] == truth[key]
        for key in ("actor", "action"):
            assert obj(annotation[f"{key}_evidence"])["text"] == truth[key]
        verb_by_status = {
            "affirmed": "performed",
            "negated": "did not perform",
            "planned": "planned",
            "uncertain": "may have performed",
        }
        assertion = truth["assertion"]
        assert isinstance(assertion, str)
        assert obj(annotation["assertion_evidence"])["text"] == verb_by_status[assertion]
        links = rows(annotation["clock_links"])
        assert [
            {
                "kind": link["kind"],
                "recipient_id": link["recipient_id"],
                "text": obj(link["time_evidence"])["text"],
                "status": obj(link["normalisation"])["status"],
            }
            for link in links
        ] == truth["clocks"]
        for link, expected_clock in zip(links, rows(truth["clocks"]), strict=True):
            recipient = expected_clock["recipient_id"]
            if recipient is None:
                assert link["recipient_evidence"] is None
                prefix = "at " if expected_clock["kind"] == "event" else "recorded at "
            else:
                assert obj(link["recipient_evidence"])["text"] == recipient
                prefix = f"available to {recipient} at "
            assert obj(link["clause_evidence"])["text"] == f"{prefix}{expected_clock['text']}"
        source = next(
            source
            for source in rows(obj(case["input"])["sources"])
            if (source["id"], source["version"]) == (truth["source_id"], truth["source_version"])
        )
        content = source["content"]
        assert isinstance(content, str)
        spans = [
            obj(annotation[key])
            for key in ("evidence", "actor_evidence", "action_evidence", "assertion_evidence")
        ]
        spans.extend(
            obj(link[key])
            for link in links
            for key in ("time_evidence", "clause_evidence", "recipient_evidence")
            if link[key] is not None
        )
        for span in spans:
            low, high, text = span["start_byte"], span["end_byte"], span["text"]
            assert isinstance(low, int)
            assert isinstance(high, int)
            assert isinstance(text, str)
            assert content.encode()[low:high] == text.encode()
    assert verify_timeline(result["d2_input"], result["timeline"])
    assert verify_linkage(case["input"], result)
    timeline = obj(result["timeline"])
    assert timeline["linkage_basis"] == "caller-declared-synthetic-annotations"
    assert all(
        obj(event["assertion"])["polarity"] == "not_interpreted"
        for event in rows(timeline["events"])
    )


def test_recipient_confusion_repetition_and_missing_clock() -> None:
    result = link_narrative(case_input("actor-confusion"))
    assert obj(result["timeline"])["recipients"] == ["[RN C]"]
    for name in ("repeated-events", "source-revision-disagreement"):
        timeline = obj(link_narrative(case_input(name))["timeline"])
        events = rows(timeline["events"])
        assert len(events) == 2
        assert events[0]["id"] != events[1]["id"]
        assert timeline["amendments"] == []
        assert events[0]["evidence"] != events[1]["evidence"]
    missing = rows(obj(link_narrative(case_input("missing-event-clock"))["timeline"])["events"])[0]
    assert obj(missing["event_time"])["status"] == "unknown"
    assert obj(missing["recording_time"])["status"] == "known"


def test_future_availability_stays_out_of_earlier_d3_packet() -> None:
    result = link_narrative(case_input("future-availability"))
    d2 = obj(result["d2_input"])
    packet: JsonObject = {
        "permitted_view": D3_VIEW,
        "recipient_id": "[RN B]",
        "cutoff_utc": "2026-12-01T10:00:00Z",
        "timeline": d2,
        "labels": [
            {"event_id": rows(d2["events"])[0]["id"], "kind": "observation", "speaker_role": None}
        ],
        "entitlements": [
            {
                "source_id": "note",
                "source_version": 1,
                "recipient_id": "[RN B]",
                "first_available_utc": "2026-12-01T09:00:00Z",
            }
        ],
    }
    assert assemble_decision_packet(packet)["event_count"] == 0
    packet["cutoff_utc"] = "2026-12-01T12:00:00Z"
    assert assemble_decision_packet(packet)["event_count"] == 1


@given(shift=st.integers(min_value=1, max_value=128))
def test_forged_byte_evidence_is_rejected(shift: int) -> None:
    case = case_input("three-clocks-complete")
    result = link_narrative(case)
    d2 = obj(result["d2_input"])
    evidence = obj(rows(d2["clocks"])[0]["evidence"])
    start = evidence["start_byte"]
    assert isinstance(start, int)
    evidence["start_byte"] = start + shift
    with pytest.raises(ValueError, match="D2 span admission failed"):
        assemble_timeline(d2)
    assert not verify_linkage(case, result)


def test_source_digest_sidecar_forgery_and_resource_limits() -> None:
    case = case_input("three-clocks-complete")
    result = link_narrative(case)
    rows(result["annotations"])[0]["actor"] = "[RN B]"
    assert not verify_linkage(case, result)
    source = rows(case["sources"])[0]
    source["fingerprint"] = "sha256:" + "0" * 64
    with pytest.raises(ValueError, match="D2 source admission failed"):
        link_narrative(case)
    source["content"] = "unsupported\n" * 17
    source["fingerprint"] = "sha256:" + sha256(str(source["content"]).encode()).hexdigest()
    with pytest.raises(ValueError, match="linkage exceeds 16 source lines"):
        link_narrative(case)


def test_reading_is_an_unsupported_qualifier_not_availability() -> None:
    case = case_input("three-clocks-complete")
    source = rows(case["sources"])[0]
    text = '[Clinician A] performed "check" at 2026-12-01T09:00:00Z; read by [RN B].'
    source.update(content=text, fingerprint="sha256:" + sha256(text.encode()).hexdigest())
    result = link_narrative(case)
    assert result["status"] == "abstained"
    assert result["recognised_claim_count"] == 0
    assert obj(rows(result["segments"])[0]["evidence"])["text"] == text
