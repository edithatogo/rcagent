"""Independent synthetic checks for the existing D3 reasoning comparison seam."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest

from tools.cognitive_autopsy_comparison import (
    cognitive_autopsy_inputs,
    compare_cognitive_autopsy,
)
from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

CASE = "synthetic-cognitive-case"
RECIPIENT = "[Reviewer A]"
AVAILABLE = "2026-12-16T09:00:00Z"
CUTOFF = "2026-12-16T10:00:00Z"


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def array(value: object) -> list[object]:
    assert is_array(value)
    return value


def rows(value: object) -> list[JsonObject]:
    return [obj(row) for row in array(value)]


def source(sid: str, content: str, version: int = 1) -> JsonObject:
    return {
        "case_id": CASE,
        "id": sid,
        "version": version,
        "state": "present",
        "content": content,
        "fingerprint": "sha256:" + sha256(content.encode("utf-8")).hexdigest(),
    }


def span(sid: str, content: str, quote: str, version: int = 1) -> JsonObject:
    start = content.index(quote)
    return {
        "case_id": CASE,
        "source_id": sid,
        "source_version": version,
        "source_sha256": source(sid, content, version)["fingerprint"],
        "coordinate_system": "utf8-byte",
        "start_byte": len(content[:start].encode("utf-8")),
        "end_byte": len(content[: start + len(quote)].encode("utf-8")),
        "text": quote,
    }


def add_event(decision: JsonObject, eid: str, available: str = AVAILABLE) -> None:
    timeline = obj(decision["timeline"])
    quote = f"[{eid}] was reported."
    content = f"{quote}\nAvailable: {available}\nUnselected source text."
    array(timeline["sources"]).append(source(eid, content))
    array(timeline["events"]).append({"id": eid, "evidence": span(eid, content, quote)})
    array(timeline["clocks"]).append(
        {
            "id": eid + "-available",
            "event_id": eid,
            "kind": "availability",
            "recipient_id": RECIPIENT,
            "evidence": span(eid, content, available),
        }
    )
    array(decision["entitlements"]).append(
        {
            "source_id": eid,
            "source_version": 1,
            "recipient_id": RECIPIENT,
            "first_available_utc": AVAILABLE,
        }
    )
    array(decision["labels"]).append({"event_id": eid, "kind": "observation", "speaker_role": None})


def add_relation(decision: JsonObject, rid: str, before: str, after: str) -> None:
    timeline = obj(decision["timeline"])
    content = f"[{before}] preceded [{after}]."
    array(timeline["sources"]).append(source(rid, content))
    array(timeline["relations"]).append(
        {
            "id": rid,
            "before_event_id": before,
            "after_event_id": after,
            "evidence": span(rid, content, content),
        }
    )
    array(decision["entitlements"]).append(
        {
            "source_id": rid,
            "source_version": 1,
            "recipient_id": RECIPIENT,
            "first_available_utc": AVAILABLE,
        }
    )


def add_event_clock(raw: JsonObject, eid: str, instant: str, version: int = 1) -> None:
    timeline = obj(raw["timeline"])
    sid, cid = eid + "-time-source", f"{eid}-time-v{version}"
    content = "Reported event time: " + instant
    array(timeline["sources"]).append(source(sid, content, version))
    array(timeline["clocks"]).append(
        {
            "id": cid,
            "event_id": eid,
            "kind": "event",
            "recipient_id": None,
            "evidence": span(sid, content, instant, version),
        }
    )
    array(raw["entitlements"]).append(
        {
            "source_id": sid,
            "source_version": version,
            "recipient_id": RECIPIENT,
            "first_available_utc": AVAILABLE,
        }
    )
    if version > 1:
        array(timeline["amendments"]).append(
            {
                "id": f"{eid}-correction-v{version}",
                "earlier_clock_id": f"{eid}-time-v{version - 1}",
                "later_clock_id": cid,
                "evidence": span(sid, content, "Reported event time", version),
            }
        )


def fixture(intermediate_available: str = AVAILABLE) -> JsonObject:
    decision: JsonObject = {
        "permitted_view": "synthetic-d3-decision-only",
        "recipient_id": RECIPIENT,
        "cutoff_utc": CUTOFF,
        "timeline": {
            "case_id": CASE,
            "permitted_view": "synthetic-d2-timeline-only",
            "sources": [],
            "recipients": [RECIPIENT],
            "events": [],
            "clocks": [],
            "relations": [],
            "amendments": [],
        },
        "entitlements": [],
        "labels": [],
    }
    for eid in ("a", "b", "c", "d"):
        add_event(decision, eid, intermediate_available if eid == "b" else AVAILABLE)
    add_relation(decision, "a-before-b", "a", "b")
    add_relation(decision, "b-before-c", "b", "c")
    return {
        "schema_version": "cognitive-autopsy-comparison-1.0",
        "data_class": "caller-declared-synthetic-only",
        "reference_origin": "separately-authored-visible-development-fixture",
        "cases": [
            {
                "id": "snapshot-a",
                "root_family_id": "family-a",
                "decision_case": decision,
                "queries": [
                    {
                        "id": "forward",
                        "left_event_id": "a",
                        "right_event_id": "c",
                        "expected": "before",
                    },
                    {
                        "id": "reverse",
                        "left_event_id": "c",
                        "right_event_id": "a",
                        "expected": "after",
                    },
                    {
                        "id": "unresolved",
                        "left_event_id": "a",
                        "right_event_id": "d",
                        "expected": "unknown",
                    },
                ],
            }
        ],
    }


def case(manifest: JsonObject) -> JsonObject:
    return rows(manifest["cases"])[0]


def decision(manifest: JsonObject) -> JsonObject:
    return obj(case(manifest)["decision_case"])


def inputs(manifest: JsonObject) -> list[JsonObject]:
    return cognitive_autopsy_inputs(manifest, expected_fingerprint=fingerprint(manifest))


def observations(manifest: JsonObject, status: str = "completed") -> JsonObject:
    attempts: list[JsonObject] = []
    for view in inputs(manifest):
        attempts.append(
            {
                "case_id": view["case_id"],
                "view_fingerprint": view["view_fingerprint"],
                "status": status,
                "answers": [
                    {"query_id": query["id"], "order": "before"} for query in rows(view["queries"])
                ]
                if status == "completed"
                else [],
            }
        )
    return {
        "schema_version": "cognitive-autopsy-observations-1.0",
        "provenance": {"kind": "fixture", "source_fingerprint": fingerprint("authored-test")},
        "attempts": attempts,
    }


def run(manifest: JsonObject, supplied: object | None = None) -> JsonObject:
    return compare_cognitive_autopsy(
        manifest,
        observations(manifest) if supplied is None else supplied,
        expected_fingerprint=fingerprint(manifest),
    )


def scores(receipt: JsonObject, arm: str) -> JsonObject:
    return obj(obj(receipt["scores"])[arm])


def test_literal_comparison_preserves_unknowns_and_full_denominators() -> None:
    result = run(fixture())
    rules, candidate, hybrid = (
        scores(result, arm) for arm in ("rules", "candidate", "candidate_plus_symbolic")
    )
    assert rules["correct_known"] == 2
    assert candidate["correct_known"] == 1
    assert candidate["unknown_overclaims"] == 1
    assert hybrid["correct_known"] == 1
    assert hybrid["answered_known"] == 1
    assert hybrid["unknown_overclaims"] == 0
    assert hybrid["eligible_known"] == candidate["eligible_known"] == 2
    assert result["model_executed"] is False
    assert result["provenance_verified"] is False
    assert result["clinical_qualification"] == "none"


def test_producer_projection_has_no_labels_family_or_manifest_fingerprint() -> None:
    manifest = fixture()
    view = inputs(manifest)[0]
    payload = canonical_bytes(view)
    for forbidden in (
        b"expected",
        b"family-a",
        b"manifest_fingerprint",
        b"partial_order",
        b"Unselected source text",
    ):
        assert forbidden not in payload
    assert b"a-before-b" in payload
    for query in rows(case(manifest)["queries"]):
        query["expected"] = "unknown"
    assert inputs(manifest)[0] == view


def test_transitive_receipt_names_actual_supports_without_new_reasoner() -> None:
    result = run(fixture())
    proof = rows(result["reasoning_receipts"])[0]
    assert proof["order"] == "before"
    assert proof["rule_version"] == "faw09-d2-rules-1.0"
    assert {row["id"] for row in rows(proof["premises"])} == {"a-before-b", "b-before-c"}
    assert all(obj(row["evidence"])["source_sha256"] for row in rows(proof["premises"]))


@pytest.mark.parametrize("state", ["failed", "timeout", "invalid", "abstained"])
def test_failed_candidate_is_not_rescued_by_rules(state: str) -> None:
    manifest = fixture()
    result = run(manifest, observations(manifest, state))
    for arm in ("candidate", "candidate_plus_symbolic"):
        summary = scores(result, arm)
        assert summary["eligible_known"] == 2
        assert summary["correct_known"] == summary["answered_known"] == 0
        assert obj(summary["states"])[state] == 1
    assert scores(result, "rules")["correct_known"] == 2


def test_manifest_and_view_must_match_the_external_freeze() -> None:
    manifest = fixture()
    frozen = fingerprint(manifest)
    rows(case(manifest)["queries"])[0]["expected"] = "after"
    with pytest.raises(ValueError, match="invalid or inadmissible cognitive autopsy comparison"):
        cognitive_autopsy_inputs(manifest, expected_fingerprint=frozen)
    supplied = observations(manifest)
    rows(supplied["attempts"])[0]["view_fingerprint"] = fingerprint("wrong-view")
    with pytest.raises(ValueError, match="invalid or inadmissible cognitive autopsy comparison"):
        run(manifest, supplied)


def test_missing_duplicate_and_unknown_case_attempts_reject() -> None:
    manifest = fixture()
    supplied = observations(manifest)
    supplied["attempts"] = []
    with pytest.raises(ValueError, match="invalid or inadmissible cognitive autopsy comparison"):
        run(manifest, supplied)
    supplied = observations(manifest)
    array(supplied["attempts"]).append(deepcopy(rows(supplied["attempts"])[0]))
    with pytest.raises(ValueError, match="invalid or inadmissible cognitive autopsy comparison"):
        run(manifest, supplied)


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "foreign", "order", "extra"])
def test_malformed_completed_answers_are_invalid_attempts(mutation: str) -> None:
    manifest = fixture()
    supplied = observations(manifest)
    attempt = rows(supplied["attempts"])[0]
    answers = rows(attempt["answers"])
    if mutation == "missing":
        attempt["answers"] = answers[:-1]
    elif mutation == "duplicate":
        attempt["answers"] = [*answers, deepcopy(answers[0])]
    elif mutation == "foreign":
        answers[0]["query_id"] = "foreign"
    elif mutation == "order":
        answers[0]["order"] = "clinically_safe"
    else:
        answers[0]["unexpected"] = True
    result = run(manifest, supplied)
    for arm in ("candidate", "candidate_plus_symbolic"):
        summary = scores(result, arm)
        assert summary["eligible_known"] == 2
        assert summary["correct_known"] == 0
        assert obj(summary["states"])["invalid"] == 1


@pytest.mark.parametrize("kind", ["fixture", "supplied", "replay"])
def test_provenance_is_explicit_without_an_execution_claim(kind: str) -> None:
    manifest = fixture()
    supplied = observations(manifest)
    obj(supplied["provenance"])["kind"] = kind
    result = run(manifest, supplied)
    assert obj(result["observation_provenance"])["kind"] == kind
    assert result["model_executed"] is False
    assert result["provenance_verified"] is False


@pytest.mark.parametrize(
    "available",
    ["unknown", "2026-12-16T09:30:00Z to 2026-12-16T10:30:00Z"],
)
def test_unknown_or_straddling_availability_removes_intermediate_and_its_claims(
    available: str,
) -> None:
    manifest = fixture(available)
    for query in rows(case(manifest)["queries"]):
        query["expected"] = "unknown"
    view = inputs(manifest)[0]
    assert {event["event_id"] for event in rows(view["events"])} == {"a", "c", "d"}
    assert view["asserted_relations"] == []
    result = run(manifest)
    for arm in ("rules", "candidate", "candidate_plus_symbolic"):
        summary = scores(result, arm)
        assert summary["eligible_known"] == 0
        assert summary["unknown_targets"] == 3
        assert summary["accuracy_full_denominator"] is None
    assert scores(result, "candidate")["unknown_overclaims"] == 3
    assert scores(result, "candidate_plus_symbolic")["unknown_overclaims"] == 0
    for proof in rows(result["reasoning_receipts"]):
        assert proof["order"] == "unknown"
        assert proof["premises"] == []
    assert b"a-before-b" not in canonical_bytes(result["reasoning_receipts"])
    assert b"b-available" not in canonical_bytes(view)
    assert all(
        row["family_mean_accuracy_difference"] is None for row in rows(result["paired_differences"])
    )


@pytest.mark.parametrize("mutation", ["future-clock", "other-recipient", "future-entitlement"])
def test_hidden_event_identifiers_content_recipient_and_edges_cannot_change_visible_results(
    mutation: str,
) -> None:
    base = fixture()
    manifest = fixture()
    raw = decision(manifest)
    hidden = "private-future-" + mutation
    add_event(raw, hidden, "2026-12-16T11:00:00Z" if mutation == "future-clock" else AVAILABLE)
    add_relation(raw, "private-edge-one", "c", hidden)
    add_relation(raw, "private-edge-two", hidden, "a")
    if mutation == "other-recipient":
        timeline = obj(raw["timeline"])
        array(timeline["recipients"]).append("[Hidden recipient]")
        for clock in rows(timeline["clocks"]):
            if clock["event_id"] == hidden:
                clock["recipient_id"] = "[Hidden recipient]"
    elif mutation == "future-entitlement":
        for entitlement in rows(raw["entitlements"]):
            if entitlement["source_id"] == hidden:
                entitlement["first_available_utc"] = "2026-12-16T11:00:00Z"
    assert fingerprint(base) != fingerprint(manifest)
    assert inputs(base) == inputs(manifest)
    original = run(base)
    changed = run(manifest, observations(base))
    assert original["reasoning_receipts"] == changed["reasoning_receipts"]
    assert original["scores"] == changed["scores"]
    assert b"private-" not in canonical_bytes(changed["reasoning_receipts"])


def test_visible_cycle_preserves_inconsistency_and_does_not_support_directional_claims() -> None:
    manifest = fixture()
    add_relation(decision(manifest), "c-before-a", "c", "a")
    for query in rows(case(manifest)["queries"]):
        query["expected"] = "inconsistent"
    result = run(manifest)
    assert scores(result, "rules")["correct_known"] == 3
    assert scores(result, "candidate_plus_symbolic")["answered_known"] == 0
    for proof in rows(result["reasoning_receipts"]):
        assert proof["order"] == "inconsistent"
        assert obj(proof["consistency"])["status"] == "inconsistent"
        assert {row["id"] for row in rows(proof["premises"])} == {
            "a-before-b",
            "b-before-c",
            "c-before-a",
        }
    supplied = observations(manifest)
    for answer in rows(rows(supplied["attempts"])[0]["answers"]):
        answer["order"] = "inconsistent"
    assert scores(run(manifest, supplied), "candidate_plus_symbolic")["correct_known"] == 3


def test_independent_supports_recompute_after_each_entitlement_retraction() -> None:
    manifest = fixture()
    add_relation(decision(manifest), "direct-a-before-c", "a", "c")
    original = observations(manifest)
    proof = rows(run(manifest)["reasoning_receipts"])[0]
    assert {row["id"] for row in rows(proof["premises"])} == {
        "a-before-b",
        "b-before-c",
        "direct-a-before-c",
    }
    raw = decision(manifest)
    for entitlement in rows(raw["entitlements"]):
        if entitlement["source_id"] == "a-before-b":
            entitlement["first_available_utc"] = None
    with pytest.raises(ValueError, match="invalid or inadmissible cognitive autopsy comparison"):
        run(manifest, original)
    proof = rows(run(manifest)["reasoning_receipts"])[0]
    assert proof["order"] == "before"
    assert {row["id"] for row in rows(proof["premises"])} == {"direct-a-before-c"}
    for entitlement in rows(raw["entitlements"]):
        if entitlement["source_id"] == "direct-a-before-c":
            entitlement["first_available_utc"] = None
    proof = rows(run(manifest)["reasoning_receipts"])[0]
    assert proof["order"] == "unknown"
    assert proof["premises"] == []


def test_issued_inputs_and_receipts_are_detached_from_caller_objects() -> None:
    manifest = fixture()
    supplied = observations(manifest)
    before_manifest, before_supplied = deepcopy(manifest), deepcopy(supplied)
    first = run(manifest, supplied)
    view = inputs(manifest)[0]
    obj(rows(view["events"])[0]["evidence"])["text"] = "tampered"
    rows(first["reasoning_receipts"])[0]["premises"] = []
    assert manifest == before_manifest
    assert supplied == before_supplied
    assert rows(run(manifest, supplied)["reasoning_receipts"])[0]["premises"] != []


@pytest.mark.parametrize(
    ("second", "expected"),
    [("2026-12-16T08:00:00Z", "same_reported_time"), ("2026-12-16T08:30:00Z", "before")],
)
def test_interval_and_same_time_witnesses_are_source_bound(second: str, expected: str) -> None:
    manifest = fixture()
    raw = decision(manifest)
    obj(raw["timeline"])["relations"] = []
    case(manifest)["queries"] = [
        {"id": "clock-pair", "left_event_id": "a", "right_event_id": "c", "expected": expected}
    ]
    add_event_clock(raw, "a", "2026-12-16T08:00:00Z")
    add_event_clock(raw, "c", second)
    proof = rows(run(manifest)["reasoning_receipts"])[0]
    assert proof["order"] == expected
    assert {row["id"] for row in rows(proof["premises"])} == {"a-time-v1", "c-time-v1"}
    assert all(row["category"] == "clocks" for row in rows(proof["premises"]))


def test_late_clock_correction_retracts_derived_order_only_after_admission() -> None:
    manifest = fixture()
    raw = decision(manifest)
    obj(raw["timeline"])["relations"] = []
    case(manifest)["queries"] = [
        {"id": "clock-pair", "left_event_id": "a", "right_event_id": "c", "expected": "before"}
    ]
    add_event_clock(raw, "a", "2026-12-16T08:00:00Z")
    add_event_clock(raw, "c", "2026-12-16T08:30:00Z")
    first_view = inputs(manifest)
    first_proof = rows(run(manifest)["reasoning_receipts"])[0]
    add_event_clock(raw, "a", "2026-12-16T09:00:00Z", 2)
    for entitlement in rows(raw["entitlements"]):
        if entitlement["source_id"] == "a-time-source" and entitlement["source_version"] == 2:
            entitlement["first_available_utc"] = "2026-12-16T11:00:00Z"
    assert inputs(manifest) == first_view
    assert rows(run(manifest)["reasoning_receipts"])[0] == first_proof
    raw["cutoff_utc"] = "2026-12-16T12:00:00Z"
    rows(case(manifest)["queries"])[0]["expected"] = "after"
    corrected = rows(run(manifest)["reasoning_receipts"])[0]
    assert corrected["order"] == "after"
    assert corrected["receipt_fingerprint"] != first_proof["receipt_fingerprint"]
    assert {row["id"] for row in rows(corrected["premises"])} == {"a-time-v2", "c-time-v1"}
    assert rows(corrected["endpoints"])[0]["event_time"] == {
        "assertion_ids": ["a-time-v1", "a-time-v2"],
        "active_assertion_ids": ["a-time-v2"],
        "status": "known",
        "reasons": [],
        "disagreement": False,
        "windows": [{"start": "2026-12-16T09:00:00Z", "end": "2026-12-16T09:00:00Z"}],
    }


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        2**63,
        -(2**63) - 1,
        b"bytes",
        object(),
        "\ud800",
        "é" * 32_769,
        [None] * 513,
        {str(index): None for index in range(33)},
        {1: "non-string-key"},
        {"k" * 129: None},
    ],
)
def test_unbounded_or_non_json_observations_reject_before_scoring(value: object) -> None:
    manifest = fixture()
    supplied = observations(manifest)
    rows(rows(supplied["attempts"])[0]["answers"])[0]["order"] = value
    with pytest.raises(ValueError, match=r"^invalid or inadmissible cognitive autopsy comparison$"):
        run(manifest, supplied)


@pytest.mark.parametrize("value", [None, True, 1, {}, []])
def test_bounded_wrong_answer_types_become_invalid_full_denominator_attempts(value: object) -> None:
    manifest = fixture()
    supplied = observations(manifest)
    rows(rows(supplied["attempts"])[0]["answers"])[0]["order"] = value
    result = run(manifest, supplied)
    assert scores(result, "candidate")["eligible_known"] == 2
    assert scores(result, "candidate")["correct_known"] == 0
    assert obj(scores(result, "candidate")["states"])["invalid"] == 1


@pytest.mark.parametrize("value", [0.0, 3.0, -1.25, 1e308])
def test_finite_float_answer_keeps_invalid_and_valid_cases_in_full_denominator(
    value: float,
) -> None:
    manifest = fixture()
    second = deepcopy(case(manifest))
    second["id"] = "snapshot-b"
    array(manifest["cases"]).append(second)
    supplied = observations(manifest)
    first_attempt, second_attempt = rows(supplied["attempts"])
    rows(first_attempt["answers"])[0]["order"] = value
    second_attempt["answers"] = [
        {"query_id": "forward", "order": "before"},
        {"query_id": "reverse", "order": "after"},
        {"query_id": "unresolved", "order": "unknown"},
    ]
    result = run(manifest, supplied)
    for arm in ("candidate", "candidate_plus_symbolic"):
        summary = scores(result, arm)
        assert summary["attempts"] == 2
        assert summary["eligible_known"] == 4
        assert summary["correct_known"] == summary["answered_known"] == 2
        assert summary["accuracy_full_denominator"] == 0.5
        assert obj(summary["states"])["invalid"] == 1
        assert obj(summary["states"])["completed"] == 1
        attempts = [row for row in rows(result["attempt_ledger"]) if row["arm"] == arm]
        assert [(row["case_id"], row["status"]) for row in attempts] == [
            ("snapshot-a", "invalid"),
            ("snapshot-b", "completed"),
        ]
    assert scores(result, "rules")["correct_known"] == 4


class ForeignDict(dict[str, object]):
    pass


class ForeignList(list[object]):
    pass


class ForeignString(str):
    __slots__ = ()


class ForeignInt(int):
    pass


@pytest.mark.parametrize("location", ["manifest", "digest", "attempts", "answer", "key", "version"])
def test_python_subclasses_are_rejected_at_public_object_boundaries(location: str) -> None:
    manifest = fixture()
    supplied = observations(manifest)
    frozen: object = fingerprint(manifest)
    if location == "manifest":
        manifest = ForeignDict(manifest)
    elif location == "digest":
        frozen = ForeignString(str(frozen))
    elif location == "attempts":
        supplied["attempts"] = ForeignList(array(supplied["attempts"]))
    elif location == "answer":
        rows(rows(supplied["attempts"])[0]["answers"])[0]["order"] = ForeignString("before")
    elif location == "key":
        manifest[ForeignString("schema_version")] = manifest.pop("schema_version")
    else:
        rows(obj(decision(manifest)["timeline"])["sources"])[0]["version"] = ForeignInt(1)
    with pytest.raises(ValueError, match=r"^invalid or inadmissible cognitive autopsy comparison$"):
        compare_cognitive_autopsy(manifest, supplied, expected_fingerprint=frozen)


def test_recursive_and_aggregate_oversized_payloads_fail_without_echoing_content() -> None:
    manifest = fixture()
    recursive: list[object] = []
    recursive.append(recursive)
    large: list[object] = ["x" * 65_536] * 32
    for malicious in (recursive, large):
        supplied = observations(manifest)
        supplied["attempts"] = malicious
        with pytest.raises(
            ValueError, match=r"^invalid or inadmissible cognitive autopsy comparison$"
        ):
            run(manifest, supplied)


@pytest.mark.parametrize(
    "mutation", ["schema", "provenance", "digest", "status", "foreign-case", "answers-on-failure"]
)
def test_observation_contract_and_failure_payloads_are_not_silently_accepted(mutation: str) -> None:
    manifest = fixture()
    supplied = observations(manifest)
    attempt = rows(supplied["attempts"])[0]
    if mutation == "schema":
        supplied["schema_version"] = "future-schema"
    elif mutation == "provenance":
        obj(supplied["provenance"])["kind"] = "executed-by-this-adapter"
    elif mutation == "digest":
        obj(supplied["provenance"])["source_fingerprint"] = "wrong"
    elif mutation == "status":
        attempt["status"] = "lost"
    elif mutation == "foreign-case":
        attempt["case_id"] = "other-case"
    else:
        attempt["status"] = "failed"
        assert obj(scores(run(manifest, supplied), "candidate")["states"])["invalid"] == 1
        return
    with pytest.raises(ValueError, match=r"^invalid or inadmissible cognitive autopsy comparison$"):
        run(manifest, supplied)


def test_conflicting_active_clocks_remain_explicit_and_do_not_force_an_order() -> None:
    manifest = fixture()
    raw = decision(manifest)
    obj(raw["timeline"])["relations"] = []
    case(manifest)["queries"] = [
        {"id": "clock-pair", "left_event_id": "a", "right_event_id": "c", "expected": "unknown"}
    ]
    add_event_clock(raw, "a", "2026-12-16T08:00:00Z")
    add_event_clock(raw, "c", "2026-12-16T08:30:00Z")
    add_event_clock(raw, "a", "2026-12-16T09:00:00Z", 2)
    obj(raw["timeline"])["amendments"] = []
    result = run(manifest)
    proof = rows(result["reasoning_receipts"])[0]
    assert proof["order"] == "unknown"
    a_clock = obj(rows(proof["endpoints"])[0]["event_time"])
    assert a_clock["status"] == "conflicting"
    assert a_clock["active_assertion_ids"] == ["a-time-v1", "a-time-v2"]
    assert {row["id"] for row in rows(proof["premises"])} == {"a-time-v1", "a-time-v2", "c-time-v1"}
    assert scores(result, "candidate_plus_symbolic")["unknown_overclaims"] == 0


def test_cases_and_shared_sources_cannot_be_split_into_claimed_independent_families() -> None:
    manifest = fixture()
    second = deepcopy(case(manifest))
    second["id"], second["root_family_id"] = "snapshot-b", "family-b"
    array(manifest["cases"]).append(second)
    with pytest.raises(ValueError, match=r"^invalid or inadmissible cognitive autopsy comparison$"):
        inputs(manifest)
    timeline = obj(obj(second["decision_case"])["timeline"])
    timeline["case_id"] = "renamed-case-with-same-source-bytes"
    for row in rows(timeline["sources"]):
        row["case_id"] = timeline["case_id"]
    for category in ("events", "clocks", "relations", "amendments"):
        for row in rows(timeline[category]):
            obj(row["evidence"])["case_id"] = timeline["case_id"]
    with pytest.raises(ValueError, match=r"^invalid or inadmissible cognitive autopsy comparison$"):
        inputs(manifest)
    second["root_family_id"] = "family-a"
    result = run(manifest)
    assert result["cases"] == 2
    assert result["declared_families"] == 1
    assert all(
        row["declared_families_with_known_targets"] == 1
        for row in rows(result["paired_differences"])
    )


@pytest.mark.parametrize(
    "mutation",
    [
        "duplicate-case",
        "no-cases",
        "no-queries",
        "duplicate-query",
        "hidden-endpoint",
        "same-endpoint",
        "too-many-cases",
    ],
)
def test_manifest_case_and_visible_query_rosters_are_admitted_before_scoring(mutation: str) -> None:
    manifest = fixture()
    row = case(manifest)
    query = rows(row["queries"])[0]
    if mutation == "duplicate-case":
        array(manifest["cases"]).append(deepcopy(row))
    elif mutation == "no-cases":
        manifest["cases"] = []
    elif mutation == "no-queries":
        row["queries"] = []
    elif mutation == "duplicate-query":
        array(row["queries"]).append(deepcopy(query))
    elif mutation == "hidden-endpoint":
        add_event(decision(manifest), "hidden", "2026-12-16T11:00:00Z")
        query["right_event_id"] = "hidden"
    elif mutation == "same-endpoint":
        query["right_event_id"] = query["left_event_id"]
    else:
        manifest["cases"] = [deepcopy(row) for _ in range(33)]
    with pytest.raises(ValueError, match=r"^invalid or inadmissible cognitive autopsy comparison$"):
        inputs(manifest)


def separate_cases_with_auxiliary(category: str, visibility: str = "visible") -> JsonObject:
    manifest = fixture()
    manifest["cases"] = []
    for prefix in ("first", "second"):
        raw = decision(fixture())
        timeline = obj(raw["timeline"])
        for key in ("sources", "events", "clocks", "relations", "amendments"):
            timeline[key] = []
        raw["entitlements"], raw["labels"] = [], []
        left, right = prefix + "-a", prefix + "-b"
        add_event(raw, left)
        add_event(raw, right)
        sid: str | None = None
        if category == "clock":
            unique_time = "2026-12-16T08:15:00Z" if prefix == "first" else "2026-12-16T08:45:00Z"
            add_event_clock(
                raw,
                left,
                unique_time
                if visibility in ("unique", "future-version")
                else "2026-12-16T08:00:00Z",
            )
            sid = left + "-time-source"
            if visibility in ("superseded", "future-version"):
                add_event_clock(
                    raw,
                    left,
                    unique_time if visibility == "superseded" else "2026-12-16T08:00:00Z",
                    2,
                )
            if visibility == "future-version":
                rows(raw["entitlements"])[-1]["first_available_utc"] = "2026-12-16T11:00:00Z"
            if visibility == "other-recipient":
                array(timeline["recipients"]).append("[Other recipient]")
                clock = rows(timeline["clocks"])[-1]
                clock["kind"], clock["recipient_id"] = "availability", "[Other recipient]"
        elif category == "relation":
            sid = prefix + "-relation"
            add_relation(raw, sid, left, right)
            shared = "The first listed event preceded the second listed event."
            array(timeline["sources"])[-1] = source(sid, shared)
            rows(timeline["relations"])[-1]["evidence"] = span(sid, shared, shared)
        if sid is not None and visibility in ("future", "unknown-entitlement"):
            for entitlement in rows(raw["entitlements"]):
                if entitlement["source_id"] == sid:
                    entitlement["first_available_utc"] = (
                        "2026-12-16T11:00:00Z" if visibility == "future" else None
                    )
        timeline["case_id"] = prefix + "-case"
        for row in rows(timeline["sources"]):
            row["case_id"] = timeline["case_id"]
        for key in ("events", "clocks", "relations", "amendments"):
            for row in rows(timeline[key]):
                obj(row["evidence"])["case_id"] = timeline["case_id"]
        array(manifest["cases"]).append(
            {
                "id": prefix + "-snapshot",
                "root_family_id": prefix + "-family",
                "decision_case": raw,
                "queries": [
                    {
                        "id": "order",
                        "left_event_id": left,
                        "right_event_id": right,
                        "expected": "before"
                        if category == "relation" and visibility == "visible"
                        else "unknown",
                    }
                ],
            }
        )
    return manifest


@pytest.mark.parametrize("category", ["clock", "relation"])
def test_shared_visible_auxiliary_sources_cannot_be_claimed_as_separate_families(
    category: str,
) -> None:
    manifest = separate_cases_with_auxiliary(category)
    first, second = rows(manifest["cases"])
    first_timeline = obj(obj(first["decision_case"])["timeline"])
    second_timeline = obj(obj(second["decision_case"])["timeline"])
    assert first_timeline["case_id"] != second_timeline["case_id"]
    first_event_hashes = {
        obj(row["evidence"])["source_sha256"] for row in rows(first_timeline["events"])
    }
    second_event_hashes = {
        obj(row["evidence"])["source_sha256"] for row in rows(second_timeline["events"])
    }
    assert first_event_hashes.isdisjoint(second_event_hashes)
    assert (
        rows(first_timeline["sources"])[-1]["fingerprint"]
        == rows(second_timeline["sources"])[-1]["fingerprint"]
    )
    with pytest.raises(ValueError, match=r"^invalid or inadmissible cognitive autopsy comparison$"):
        inputs(manifest)
    second["root_family_id"] = first["root_family_id"]
    receipt = run(manifest)
    assert receipt["cases"] == 2
    assert receipt["declared_families"] == 1


@pytest.mark.parametrize(
    ("category", "visibility"),
    [
        ("clock", "future"),
        ("clock", "unknown-entitlement"),
        ("clock", "other-recipient"),
        ("relation", "future"),
        ("relation", "unknown-entitlement"),
    ],
)
def test_excluded_auxiliary_sources_do_not_merge_families_or_change_visible_results(
    category: str, visibility: str
) -> None:
    baseline = separate_cases_with_auxiliary("none")
    excluded = separate_cases_with_auxiliary(category, visibility)
    assert inputs(excluded) == inputs(baseline)
    before, after = run(baseline), run(excluded, observations(baseline))
    assert before["declared_families"] == after["declared_families"] == 2
    assert before["scores"] == after["scores"]
    assert before["paired_differences"] == after["paired_differences"]
    assert before["reasoning_receipts"] == after["reasoning_receipts"]


def test_admitted_superseded_clock_sources_still_bind_declared_families() -> None:
    manifest = separate_cases_with_auxiliary("clock", "superseded")
    with pytest.raises(ValueError, match=r"^invalid or inadmissible cognitive autopsy comparison$"):
        inputs(manifest)
    first, second = rows(manifest["cases"])
    second["root_family_id"] = first["root_family_id"]
    for view in inputs(manifest):
        event = rows(view["events"])[0]
        clock = obj(event["event_time"])
        assert clock["assertion_ids"] == [
            str(event["event_id"]) + "-time-v1",
            str(event["event_id"]) + "-time-v2",
        ]
        assert clock["active_assertion_ids"] == [str(event["event_id"]) + "-time-v2"]
    assert run(manifest)["declared_families"] == 1


def test_future_shared_replacement_does_not_bind_otherwise_distinct_families() -> None:
    baseline = separate_cases_with_auxiliary("clock", "unique")
    future = separate_cases_with_auxiliary("clock", "future-version")
    assert inputs(future) == inputs(baseline)
    before, after = run(baseline), run(future, observations(baseline))
    assert before["declared_families"] == after["declared_families"] == 2
    assert before["reasoning_receipts"] == after["reasoning_receipts"]
    assert before["paired_differences"] == after["paired_differences"]
