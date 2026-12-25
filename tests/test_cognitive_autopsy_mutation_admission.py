"""Candidate-admission denominators over protected CE01/CE02 preparation."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tools.cognitive_autopsy_conditions import prepare_cognitive_autopsy_conditions
from tools.cognitive_autopsy_mutation_admission import audit_mutation_candidates
from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

ERROR = "invalid mutation admission envelope"
FIXTURE = Path(__file__).parent / "fixtures" / "cognitive-autopsy-conditions.json"


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(item) for item in value]


def conditions() -> JsonObject:
    return obj(json.loads(FIXTURE.read_text(encoding="utf-8")))


def plan(payloads: list[JsonObject]) -> JsonObject:
    first = conditions()
    family = rows(first["families"])[0]
    parent = next(
        variant
        for variant in rows(family["variants"])
        if variant["slot_id"] == family["parent_slot_id"]
    )
    return {
        "schema_version": "cognitive-autopsy-mutation-plan-1.0",
        "data_class": "caller-declared-synthetic-only",
        "study_id": "mutation-admission-development",
        "root_family_id": family["id"],
        "parent_case_fingerprint": fingerprint(parent["decision_case"]),
        "candidates": [
            {"candidate_id": f"m{i + 1:04d}", "input_fingerprint": fingerprint(payload)}
            for i, payload in enumerate(payloads)
        ],
    }


def submitted(candidate_id: str, payload: object) -> JsonObject:
    return {
        "candidate_id": candidate_id,
        "status": "submitted",
        "conditions": payload,
        "rejection_reason": None,
    }


def audit(frozen: JsonObject, submissions: object = None) -> JsonObject:
    return audit_mutation_candidates(frozen, submissions, expected_fingerprint=fingerprint(frozen))


def test_complete_roster_retains_admitted_invalid_rejected_and_unattempted() -> None:
    valid = conditions()
    invalid: JsonObject = {"raw": "PRIVATE_SENTINEL", "schema_version": "bad"}
    frozen = plan([valid, invalid, valid, valid, valid])
    supplied: list[JsonObject] = [
        submitted("m0001", valid),
        submitted("m0002", invalid),
        {
            "candidate_id": "m0003",
            "status": "rejected",
            "conditions": None,
            "rejection_reason": "source_fidelity_check_failed",
        },
        {
            "candidate_id": "m0004",
            "status": "unattempted",
            "conditions": None,
            "rejection_reason": None,
        },
    ]
    original = deepcopy((frozen, supplied))
    report = audit(frozen, supplied)
    ledger = rows(report["candidate_ledger"])
    assert [row["status"] for row in ledger] == [
        "admitted",
        "invalid",
        "rejected",
        "unattempted",
        "unattempted",
    ]
    assert report["candidate_counts"] == {
        "planned": 5,
        "admitted": 1,
        "invalid": 1,
        "rejected": 1,
        "unattempted": 2,
    }
    assert report["attempted_candidate_count"] == 3
    assert report["preparation_call_count"] == 2
    assert report["declared_family_count"] == 1
    assert ledger[1]["reason_code"] == "conditions_not_admitted"
    assert ledger[2]["reason_code"] == "source_fidelity_check_failed"
    assert ledger[2]["rejection_basis"] == "caller-declared-not-independent-verification"
    assert all(row["lineage_verified"] is False for row in ledger[1:])
    assert "PRIVATE_SENTINEL" not in canonical_bytes(report).decode()
    assert (frozen, supplied) == original


def test_admitted_lineage_replays_existing_preparer_and_omits_raw_changes() -> None:
    payload = conditions()
    frozen = plan([payload])
    report = audit(frozen, [submitted("m0001", payload)])
    row = rows(report["candidate_ledger"])[0]
    previous = prepare_cognitive_autopsy_conditions(
        payload, expected_fingerprint=fingerprint(payload)
    )
    assert row["lineage_verified"] is True
    assert row["preparation_receipt_fingerprint"] == previous["receipt_fingerprint"]
    lineage = rows(row["lineage"])
    assert len(lineage) == 6
    for retained, original in zip(lineage, rows(previous["slots"]), strict=True):
        assert retained == {
            "slot_id": original["slot_id"],
            "parent_slot_id": original["parent_slot_id"],
            "parent_case_fingerprint": original["parent_case_fingerprint"],
            "decision_case_fingerprint": original["decision_case_fingerprint"],
            "source_bindings": original["source_bindings"],
            "changed_field_count": len(rows(original["mutations"])),
        }
    encoded = canonical_bytes(report).decode()
    assert "fictional later result" not in encoded
    assert (
        report["mutation_execution_count"]
        == report["model_calls"]
        == report["rendering_calls"]
        == 0
    )
    assert report["clinical_qualification"] == "none"
    assert report["expected_judgment_responses_admitted"] is False
    assert report["receipt_fingerprint"] == fingerprint(
        {key: value for key, value in report.items() if key != "receipt_fingerprint"}
    )


def test_all_unattempted_and_input_order_are_explicit() -> None:
    payload = conditions()
    frozen = plan([payload, payload])
    empty = audit(frozen)
    assert empty["candidate_counts"] == {
        "planned": 2,
        "admitted": 0,
        "invalid": 0,
        "rejected": 0,
        "unattempted": 2,
    }
    assert empty["attempted_candidate_count"] == empty["preparation_call_count"] == 0
    supplied = [submitted("m0001", payload), submitted("m0002", payload)]
    assert audit(frozen, supplied) == audit(frozen, list(reversed(supplied)))
    assert audit(frozen, supplied)["declared_family_count"] == 1


@pytest.mark.parametrize("field", ["root_family_id", "parent_case_fingerprint"])
def test_prepared_candidate_cannot_rebind_frozen_family_or_parent(field: str) -> None:
    payload = conditions()
    frozen = plan([payload])
    frozen[field] = "another-family" if field == "root_family_id" else fingerprint("other-parent")
    report = audit(frozen, [submitted("m0001", payload)])
    row = rows(report["candidate_ledger"])[0]
    assert row["status"] == "invalid"
    assert row["reason_code"] == "lineage_mismatch"
    assert row["lineage_verified"] is False
    assert report["preparation_call_count"] == 1


def test_changed_frozen_payload_is_invalid_not_relabelled_as_a_new_candidate() -> None:
    payload = conditions()
    frozen = plan([payload])
    payload["study_id"] = "changed-after-freeze"
    report = audit(frozen, [submitted("m0001", payload)])
    assert rows(report["candidate_ledger"])[0]["status"] == "invalid"
    assert report["candidate_counts"] == {
        "planned": 1,
        "admitted": 0,
        "invalid": 1,
        "rejected": 0,
        "unattempted": 0,
    }


def conflicting_outcome() -> JsonObject:
    value = conditions()
    family = rows(value["families"])[0]
    for variant in rows(family["variants"]):
        if variant["outcome"] != "unfavourable":
            continue
        case = obj(variant["decision_case"])
        timeline = obj(case["timeline"])
        source = next(item for item in rows(timeline["sources"]) if item["id"] == "outcome")
        content = source["content"]
        assert isinstance(content, str)
        source["content"] = content.replace("fictional", "imaginary")
        source["fingerprint"] = "sha256:" + sha256(str(source["content"]).encode()).hexdigest()
        for key in ("events", "clocks", "relations", "amendments"):
            for item in rows(timeline[key]):
                evidence = obj(item["evidence"])
                if evidence["source_id"] == "outcome":
                    evidence["source_sha256"] = source["fingerprint"]
                    text = evidence["text"]
                    assert isinstance(text, str)
                    evidence["text"] = text.replace("fictional", "imaginary")
    return value


def test_cross_candidate_source_version_rebinding_invalidates_all_owners() -> None:
    original, changed = conditions(), conflicting_outcome()
    # Each proposed candidate separately satisfies the existing six-cell checks.
    for payload in (original, changed):
        assert (
            prepare_cognitive_autopsy_conditions(
                payload, expected_fingerprint=fingerprint(payload)
            )["planned_slot_count"]
            == 6
        )
    frozen = plan([original, changed])
    supplied = [submitted("m0001", original), submitted("m0002", changed)]
    report = audit(frozen, supplied)
    assert [row["status"] for row in rows(report["candidate_ledger"])] == ["invalid", "invalid"]
    assert all(
        row["reason_code"] == "source_identity_rebound" for row in rows(report["candidate_ledger"])
    )
    assert report["candidate_counts"] == {
        "planned": 2,
        "admitted": 0,
        "invalid": 2,
        "rejected": 0,
        "unattempted": 0,
    }
    assert report["preparation_call_count"] == 2
    assert audit(frozen, list(reversed(supplied))) == report


@pytest.mark.parametrize(
    "mutation",
    [
        "extra",
        "status",
        "status_type",
        "rejection_reason",
        "payload_on_rejection",
        "payload_on_unattempted",
        "missing",
    ],
)
def test_associable_malformed_submissions_remain_invalid(mutation: str) -> None:
    payload = conditions()
    frozen = plan([payload])
    row = submitted("m0001", payload)
    if mutation == "extra":
        row["diagnostic"] = "PRIVATE_SENTINEL"
    elif mutation == "status":
        row["status"] = "clinically-qualified"
    elif mutation == "status_type":
        row["status"] = ["PRIVATE_SENTINEL"]
    elif mutation == "rejection_reason":
        row.update(status="rejected", conditions=None, rejection_reason="PRIVATE_SENTINEL")
    elif mutation == "payload_on_rejection":
        row.update(status="rejected", rejection_reason="coherence_check_failed")
    elif mutation == "payload_on_unattempted":
        row["status"] = "unattempted"
    else:
        del row["conditions"]
    report = audit(frozen, [row])
    assert rows(report["candidate_ledger"])[0]["reason_code"] == "invalid_submission"
    assert report["candidate_counts"] == {
        "planned": 1,
        "admitted": 0,
        "invalid": 1,
        "rejected": 0,
        "unattempted": 0,
    }
    assert report["preparation_call_count"] == 0
    assert "PRIVATE_SENTINEL" not in canonical_bytes(report).decode()


@pytest.mark.parametrize(
    "mutation", ["unknown", "duplicate", "bad_id", "non_object", "too_many", "wrong_type"]
)
def test_unassociable_submissions_fail_atomically(mutation: str) -> None:
    payload = conditions()
    frozen = plan([payload])
    supplied: object = [submitted("m0001", payload)]
    if mutation == "unknown":
        supplied = [submitted("m9999", payload)]
    elif mutation == "duplicate":
        supplied = [submitted("m0001", payload), submitted("m0001", payload)]
    elif mutation == "bad_id":
        supplied = [submitted("PRIVATE_SENTINEL", payload)]
    elif mutation == "non_object":
        supplied = [None]
    elif mutation == "too_many":
        supplied = [submitted(f"m{i:04d}", payload) for i in range(9)]
    else:
        supplied = {}
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        audit(frozen, supplied)


@pytest.mark.parametrize(
    "mutation",
    [
        "extra",
        "schema",
        "data_class",
        "family",
        "parent",
        "empty",
        "many",
        "duplicate",
        "digest",
        "long",
    ],
)
def test_invalid_frozen_plans_fail_before_candidate_preparation(mutation: str) -> None:
    payload = conditions()
    frozen = plan([payload])
    if mutation == "extra":
        frozen["secret"] = "PRIVATE_SENTINEL"
    elif mutation == "schema":
        frozen["schema_version"] = "future"
    elif mutation == "data_class":
        frozen["data_class"] = "clinical"
    elif mutation == "family":
        frozen["root_family_id"] = ""
    elif mutation == "parent":
        frozen["parent_case_fingerprint"] = "bad"
    elif mutation == "empty":
        frozen["candidates"] = []
    elif mutation == "many":
        frozen = plan([payload] * 9)
    elif mutation == "duplicate":
        frozen["candidates"] = [*rows(frozen["candidates"]), *rows(frozen["candidates"])]
    elif mutation == "digest":
        rows(frozen["candidates"])[0]["input_fingerprint"] = "bad"
    else:
        frozen["study_id"] = "x" * 129
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        audit(frozen)


def test_stale_plan_and_non_json_candidate_boundaries_fail_without_raw_errors() -> None:
    payload = conditions()
    frozen = plan([payload])
    previous = fingerprint(frozen)
    frozen["study_id"] = "changed"
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        audit_mutation_candidates(frozen, [], expected_fingerprint=previous)
    frozen = plan([payload])
    report = audit(frozen, [submitted("m0001", {"bad": object()})])
    assert rows(report["candidate_ledger"])[0]["reason_code"] == "conditions_not_admitted"


@given(
    st.lists(
        st.sampled_from(["submitted", "invalid", "rejected", "unattempted"]), min_size=1, max_size=8
    )
)
@settings(max_examples=12, deadline=None)
def test_every_planned_candidate_has_exactly_one_terminal_or_unattempted_status(
    states: list[str],
) -> None:
    valid = conditions()
    invalid: JsonObject = {"bad": "invalid"}
    payloads = [invalid if state == "invalid" else valid for state in states]
    frozen = plan(payloads)
    supplied: list[JsonObject] = []
    for index, (state, payload) in enumerate(zip(states, payloads, strict=True)):
        candidate_id = f"m{index + 1:04d}"
        if state in ("submitted", "invalid"):
            supplied.append(submitted(candidate_id, payload))
        elif state == "rejected":
            supplied.append(
                {
                    "candidate_id": candidate_id,
                    "status": "rejected",
                    "conditions": None,
                    "rejection_reason": "coherence_check_failed",
                }
            )
    report = audit(frozen, supplied)
    counts = obj(report["candidate_counts"])
    assert counts["planned"] == len(states)
    assert counts["admitted"] == states.count("submitted")
    assert counts["invalid"] == states.count("invalid")
    assert counts["rejected"] == states.count("rejected")
    assert counts["unattempted"] == states.count("unattempted")
    assert len(rows(report["candidate_ledger"])) == len(states)
