"""Synthetic eligibility and loss-accounting checks over the existing D3 packet."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest

from tools.cognitive_autopsy_trace_projection import prepare_trace_projection
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, require_object

ERROR = "invalid or inadmissible trace projection"


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(item) for item in value]


def fixture(order: str = "chain") -> tuple[JsonObject, JsonObject]:
    names = ["e0", "e1", "e2"]
    edges = [("e0", "e1"), ("e1", "e2")] if order in ("chain", "cycle") else []
    if order == "cycle":
        edges.append(("e2", "e0"))
    sources: list[JsonObject] = []
    events: list[JsonObject] = []
    clocks: list[JsonObject] = []
    relations: list[JsonObject] = []
    entitlements: list[JsonObject] = []
    labels: list[JsonObject] = []
    for name in names:
        statement = f"{name} was documented."
        relation_texts = [f"{a} before {b}." for a, b in edges if a == name]
        content = "\n".join(
            [statement, "2026-12-20T09:50:00Z", "2026-12-20T09:00:00Z", *relation_texts]
        )
        digest = "sha256:" + sha256(content.encode()).hexdigest()
        source: JsonObject = {
            "case_id": "trace-case",
            "id": name,
            "version": 1,
            "state": "present",
            "content": content,
            "fingerprint": digest,
        }
        sources.append(source)

        def span(
            text: str, *, source_id: str = name, body: str = content, source_digest: str = digest
        ) -> JsonObject:
            start = body.encode().index(text.encode())
            return {
                "case_id": "trace-case",
                "source_id": source_id,
                "source_version": 1,
                "source_sha256": source_digest,
                "coordinate_system": "utf8-byte",
                "start_byte": start,
                "end_byte": start + len(text.encode()),
                "text": text,
            }

        events.append({"id": name, "evidence": span(statement)})
        clocks.append(
            {
                "id": name + "-available",
                "event_id": name,
                "kind": "availability",
                "recipient_id": "reviewer",
                "evidence": span("2026-12-20T09:50:00Z"),
            }
        )
        if order == "tied":
            clocks.append(
                {
                    "id": name + "-event",
                    "event_id": name,
                    "kind": "event",
                    "recipient_id": None,
                    "evidence": span("2026-12-20T09:00:00Z"),
                }
            )
        for before, after in edges:
            if before == name:
                relations.append(
                    {
                        "id": before + "-" + after,
                        "before_event_id": before,
                        "after_event_id": after,
                        "evidence": span(f"{before} before {after}."),
                    }
                )
        entitlements.append(
            {
                "source_id": name,
                "source_version": 1,
                "recipient_id": "reviewer",
                "first_available_utc": "2026-12-20T09:50:00Z",
            }
        )
        labels.append({"event_id": name, "kind": "observation", "speaker_role": None})
    case: JsonObject = {
        "permitted_view": "synthetic-d3-decision-only",
        "recipient_id": "reviewer",
        "cutoff_utc": "2026-12-20T10:00:00Z",
        "timeline": {
            "case_id": "trace-case",
            "permitted_view": "synthetic-d2-timeline-only",
            "sources": sources,
            "recipients": ["reviewer"],
            "events": events,
            "clocks": clocks,
            "relations": relations,
            "amendments": [],
        },
        "entitlements": entitlements,
        "labels": labels,
    }
    return case, reference(case)


def reference(case: JsonObject) -> JsonObject:
    packet = assemble_decision_packet(case)
    return {
        "schema_version": "cognitive-autopsy-trace-projection-1.0",
        "data_class": "caller-declared-synthetic-only",
        "root_family_id": "trace-family",
        "source_view_fingerprint": packet["view_fingerprint"],
        "annotations": [
            {
                "event_id": event["event_id"],
                "event_binding_id": event["binding_id"],
                "occurrence": "asserted_occurrence",
                "candidate_activities": ["activity-" + event["event_id"]],
            }
            for event in packet["events"]
        ],
    }


def prepare(case: JsonObject, manifest: JsonObject) -> JsonObject:
    return prepare_trace_projection(case, manifest, expected_fingerprint=fingerprint(manifest))


def test_supported_order_preserves_unknown_clocks_and_exact_packet() -> None:
    case, manifest = fixture()
    original = deepcopy((case, manifest))
    report = prepare(case, manifest)
    assert report["status"] == "eligible_ordered_activity_projection"
    projection = obj(report["alignment_projection"])
    assert projection["event_ids"] == ["e0", "e1", "e2"]
    assert projection["activities"] == ["activity-e0", "activity-e1", "activity-e2"]
    packet = obj(report["canonical_packet"])
    assert packet == assemble_decision_packet(case)
    assert all(obj(event["event_time"])["windows"] is None for event in rows(packet["events"]))
    assert report["timestamp_assignment_performed"] is False
    assert (
        report["source_events"]
        == report["single_asserted_activity_events"]
        == report["projected_events"]
        == 3
    )
    assert report["planned_trace_count"] == 1
    assert report["engine_attempt_count"] == 0
    assert (
        report["engine_executed"]
        is report["runtime_qualified"]
        is report["conformance_assessed"]
        is False
    )
    assert report["clinical_qualification"] == "none"
    assert (case, manifest) == original


@pytest.mark.parametrize(
    ("order", "reason"),
    [
        ("unknown", "unresolved_order"),
        ("tied", "unresolved_order"),
        ("cycle", "inconsistent_order"),
    ],
)
def test_uncertain_and_inconsistent_order_is_never_sorted_as_observation(
    order: str, reason: str
) -> None:
    case, manifest = fixture(order)
    report = prepare(case, manifest)
    assert report["status"] == "unsupported_projection"
    assert report["ordering_basis"] is None
    reason_codes = report["reason_codes"]
    assert is_array(reason_codes)
    assert reason in reason_codes
    assert report["alignment_projection"] is None
    assert report["projected_events"] == 0
    assert report["source_events"] == len(rows(report["event_ledger"])) == 3
    assert report["canonical_packet"] == assemble_decision_packet(case)


@pytest.mark.parametrize(
    ("activities", "occurrence", "reason"),
    [
        ([], "asserted_occurrence", "unknown_activity"),
        (["a", "b"], "asserted_occurrence", "ambiguous_activity"),
        (["a"], "asserted_nonoccurrence", "asserted_nonoccurrence"),
        (["a"], "uncertain", "uncertain_occurrence"),
    ],
)
def test_activity_or_occurrence_uncertainty_keeps_full_ledger(
    activities: list[str], occurrence: str, reason: str
) -> None:
    case, manifest = fixture()
    rows(manifest["annotations"])[1].update(candidate_activities=activities, occurrence=occurrence)
    report = prepare(case, manifest)
    reason_codes = report["reason_codes"]
    assert is_array(reason_codes)
    assert reason in reason_codes
    assert report["alignment_projection"] is None
    assert report["source_events"] == len(rows(report["event_ledger"])) == 3
    assert report["single_asserted_activity_events"] == 2
    assert report["projected_events"] == 0


def test_empty_visible_trace_is_not_a_perfect_alignment() -> None:
    case, _ = fixture()
    for row in rows(case["entitlements"]):
        row["first_available_utc"] = None
    report = prepare(case, reference(case))
    assert report["reason_codes"] == ["empty_visible_trace"]
    assert report["planned_trace_count"] == 1
    assert report["source_events"] == report["projected_events"] == 0
    assert report["alignment_projection"] is None
    assert report["conformance_assessed"] is False


def test_source_entitlements_prevent_hidden_activity_projection() -> None:
    case, _ = fixture()
    rows(case["entitlements"])[2]["first_available_utc"] = "2026-12-21T00:00:00Z"
    manifest = reference(case)
    report = prepare(case, manifest)
    assert report["source_events"] == 2
    assert obj(report["alignment_projection"])["event_ids"] == ["e0", "e1"]
    assert "activity-e2" not in canonical_bytes(report).decode()
    assert report["canonical_packet"] == assemble_decision_packet(case)


def test_projection_losses_are_explicit_and_canonical_data_retained() -> None:
    case, manifest = fixture()
    report = prepare(case, manifest)
    assert report["activity_labels_basis"] == "caller-declared-not-semantic-verification"
    assert report["ordering_basis"] == "complete_strict_D3_pair_relations"
    assert report["sequence_omits"] == [
        "source_text_and_span_provenance",
        "absolute_occurrence_time_and_uncertainty",
        "recording_time_and_uncertainty",
        "recipient_availability_and_cutoff",
        "assertion_status_and_alternatives",
        "partial_order_support",
    ]
    assert report["omitted_fields_retained_in_canonical_packet_or_annotations"] is True
    assert report["normative_model_admitted"] is False
    assert report["receipt_fingerprint"] == fingerprint(
        {key: value for key, value in report.items() if key != "receipt_fingerprint"}
    )


@pytest.mark.parametrize(
    "mutation",
    [
        "view",
        "binding",
        "missing",
        "duplicate",
        "extra_event",
        "activity_type",
        "activity_long",
        "activity_duplicates",
        "too_many_activities",
        "occurrence",
        "schema",
        "data_class",
        "family",
        "extra_field",
        "annotations_type",
    ],
)
def test_invalid_or_partial_binding_fails_closed(mutation: str) -> None:
    case, manifest = fixture()
    annotations = rows(manifest["annotations"])
    if mutation == "view":
        manifest["source_view_fingerprint"] = fingerprint("wrong")
    elif mutation == "binding":
        annotations[0]["event_binding_id"] = fingerprint("wrong")
    elif mutation == "missing":
        manifest["annotations"] = annotations[:-1]
    elif mutation == "duplicate":
        manifest["annotations"] = [annotations[0], annotations[0], annotations[2]]
    elif mutation == "extra_event":
        annotations[0]["event_id"] = "hidden"
    elif mutation == "activity_type":
        annotations[0]["candidate_activities"] = [42]
    elif mutation == "activity_long":
        annotations[0]["candidate_activities"] = ["PRIVATE_SENTINEL" * 100]
    elif mutation == "activity_duplicates":
        annotations[0]["candidate_activities"] = ["same", "same"]
    elif mutation == "too_many_activities":
        annotations[0]["candidate_activities"] = ["a", "b", "c", "d", "e"]
    elif mutation == "occurrence":
        annotations[0]["occurrence"] = "clinically-proven"
    elif mutation == "schema":
        manifest["schema_version"] = "unknown"
    elif mutation == "data_class":
        manifest["data_class"] = "clinical"
    elif mutation == "family":
        manifest["root_family_id"] = ""
    elif mutation == "extra_field":
        manifest["oracle"] = "hidden"
    else:
        manifest["annotations"] = {}
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        prepare(case, manifest)


def test_stale_manifest_and_changed_case_are_rejected() -> None:
    case, manifest = fixture()
    frozen = fingerprint(manifest)
    manifest["root_family_id"] = "changed"
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        prepare_trace_projection(case, manifest, expected_fingerprint=frozen)
    case, manifest = fixture()
    case["cutoff_utc"] = "2026-12-20T09:00:00Z"
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        prepare(case, manifest)


def test_source_permutations_do_not_change_projection() -> None:
    case, manifest = fixture()
    expected = prepare(case, manifest)
    timeline = obj(case["timeline"])
    for field in ("sources", "events", "clocks", "relations"):
        timeline[field] = list(reversed(rows(timeline[field])))
    assert prepare(case, manifest) == expected
