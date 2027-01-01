"""Tests for replay-validated `timeline-comparison-receipt-1.0` batch aggregation."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, require_object
from tools.timeline_comparison import STATES, compare_timeline_attempts
from tools.timeline_ledger_summary import MAX_RECEIPTS, summarise_timeline_receipts

FIXTURE = Path(__file__).parent / "fixtures/timeline-comparison.json"
ERROR = "invalid timeline comparison receipt"


def _obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def _rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [_obj(item) for item in value]


def _make_receipt(
    *,
    attempt_overrides: dict[tuple[str, str], str] | None = None,
) -> JsonObject:
    payload = _obj(json.loads(FIXTURE.read_text(encoding="utf-8")))
    manifest = _obj(payload["manifest"])
    attempts = deepcopy(_rows(payload["attempts"]))
    frozen = payload["expected_fingerprint"]
    assert type(frozen) is str
    if attempt_overrides:
        for attempt in attempts:
            arm_id = attempt["arm_id"]
            case_id = attempt["case_id"]
            assert type(arm_id) is str
            assert type(case_id) is str
            key = (arm_id, case_id)
            if key in attempt_overrides:
                new_status = attempt_overrides[key]
                attempt["status"] = new_status
                if new_status != "completed":
                    attempt["predictions"] = []
    return compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)


def _resign(receipt: JsonObject) -> JsonObject:
    unsigned = {key: value for key, value in receipt.items() if key != "receipt_fingerprint"}
    signed = dict(unsigned)
    signed["receipt_fingerprint"] = fingerprint(unsigned)
    return signed


def test_single_receipt_aggregates_all_states_and_arms() -> None:
    receipt = _make_receipt()
    original = canonical_bytes(receipt)
    summary = summarise_timeline_receipts([receipt])
    assert canonical_bytes(receipt) == original

    assert summary["schema_version"] == "timeline-ledger-summary-1.0"
    assert summary["receipt_count"] == 1
    assert summary["total_test_cases"] == 3
    assert summary["total_attempts"] == 9
    assert summary["unique_manifests"] == [receipt["manifest_fingerprint"]]
    assert summary["unique_harnesses"] == [receipt["harness_fingerprint"]]
    assert summary["model_executed"] is False
    assert summary["clinical_qualification"] == "none"

    state_counts = summary["state_counts"]
    assert set(state_counts) == set(STATES)
    assert sum(state_counts.values()) == 9
    assert state_counts["failed"] == 1
    assert state_counts["timeout"] == 1

    per_arm = {row["arm_id"]: row for row in summary["per_arm"]}
    assert list(per_arm) == sorted(per_arm)
    assert set(per_arm) == {"abstain-control", "candidate-stub", "rules-stub"}
    assert per_arm["rules-stub"]["receipt_count"] == 1
    assert per_arm["rules-stub"]["attempts"] == 3
    assert per_arm["rules-stub"]["states"]["failed"] == 1
    assert per_arm["candidate-stub"]["states"]["timeout"] == 1

    assert summary["receipt_fingerprints"] == [receipt["receipt_fingerprint"]]
    assert summary["summary_fingerprint"] == fingerprint(
        {key: value for key, value in summary.items() if key != "summary_fingerprint"}
    )


def test_multiple_receipts_are_permutation_invariant() -> None:
    r1 = _make_receipt()
    r2 = _make_receipt(attempt_overrides={("rules-stub", "test-a"): "abstained"})
    assert r1["receipt_fingerprint"] != r2["receipt_fingerprint"]

    forward = summarise_timeline_receipts([r1, r2])
    reverse = summarise_timeline_receipts([r2, r1])
    assert forward == reverse
    assert forward["receipt_count"] == 2
    assert forward["total_test_cases"] == 6
    assert forward["total_attempts"] == 18
    assert len(forward["unique_manifests"]) == 1
    assert len(forward["unique_harnesses"]) == 1
    abstained_total = 0
    for r in (r1, r2):
        for arm_score in _obj(r["scores"]).values():
            count = _obj(_obj(arm_score)["states"])["abstained"]
            assert type(count) is int
            abstained_total += count
    assert forward["state_counts"]["abstained"] == abstained_total
    per_arm = {row["arm_id"]: row for row in forward["per_arm"]}
    assert per_arm["rules-stub"]["receipt_count"] == 2
    assert per_arm["rules-stub"]["attempts"] == 6


def test_rejects_empty_non_list_or_oversized_batch() -> None:
    receipt = _make_receipt()
    bad_inputs: list[object] = [[], (), "not-a-list", {}, None, [receipt] * (MAX_RECEIPTS + 1)]
    for bad in bad_inputs:
        with pytest.raises(ValueError, match=ERROR):
            summarise_timeline_receipts(bad)


def test_rejects_duplicate_receipt_fingerprint() -> None:
    receipt = _make_receipt()
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([receipt, deepcopy(receipt)])


def test_rejects_tampered_fingerprint_or_extra_missing_keys() -> None:
    receipt = _make_receipt()
    tampered = deepcopy(receipt)
    tampered["test_cases"] = 4
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([tampered])

    extra = deepcopy(receipt)
    extra["unexpected"] = True
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([extra])

    missing = deepcopy(receipt)
    del missing["limitations"]
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([missing])

    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts(["not-a-dict"])


def test_rejects_unqualified_flags_and_wrong_schema_metadata() -> None:
    mutations: list[tuple[str, object]] = [
        ("schema_version", "timeline-comparison-receipt-2.0"),
        ("scope", "clinical-holdout"),
        ("model_executed", True),
        ("clinical_qualification", "qualified"),
        ("confidence_intervals", {"low": 0.1, "high": 0.9}),
        ("manifest_fingerprint", "sha256:bad"),
        ("harness_fingerprint", "not-a-digest"),
        ("attempts_fingerprint", 123),
        ("test_cases", 0),
        ("test_cases", True),
        ("declared_test_families", 0),
        ("attempts", 0),
        ("limitations", []),
        ("limitations", [123]),
        ("case_scores", []),
    ]
    for key, value in mutations:
        receipt = _make_receipt()
        receipt[key] = value
        with pytest.raises(ValueError, match=ERROR):
            summarise_timeline_receipts([_resign(receipt)])


def test_rejects_inconsistent_arm_scores_and_state_denominators() -> None:
    # Empty scores dict
    r_empty = _make_receipt()
    r_empty["scores"] = {}
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([_resign(r_empty)])

    # Non-dict arm entry
    r_bad_arm = _make_receipt()
    scores = deepcopy(_obj(r_bad_arm["scores"]))
    scores["rules-stub"] = "bad"
    r_bad_arm["scores"] = scores
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([_resign(r_bad_arm)])

    # Arm attempts != test_cases
    r_mismatch_arm = _make_receipt()
    scores = deepcopy(_obj(r_mismatch_arm["scores"]))
    rules = dict(_obj(scores["rules-stub"]))
    rules["attempts"] = 2
    scores["rules-stub"] = rules
    r_mismatch_arm["scores"] = scores
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([_resign(r_mismatch_arm)])

    # Missing state key
    r_missing_state = _make_receipt()
    scores = deepcopy(_obj(r_missing_state["scores"]))
    rules = dict(_obj(scores["rules-stub"]))
    states = dict(_obj(rules["states"]))
    del states["invalid"]
    rules["states"] = states
    scores["rules-stub"] = rules
    r_missing_state["scores"] = scores
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([_resign(r_missing_state)])

    # State count sum != arm.attempts
    r_bad_sum = _make_receipt()
    scores = deepcopy(_obj(r_bad_sum["scores"]))
    rules = dict(_obj(scores["rules-stub"]))
    states = dict(_obj(rules["states"]))
    states["completed"] = 99
    rules["states"] = states
    scores["rules-stub"] = rules
    r_bad_sum["scores"] = scores
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([_resign(r_bad_sum)])

    # Negative state count
    r_neg = _make_receipt()
    scores = deepcopy(_obj(r_neg["scores"]))
    rules = dict(_obj(scores["rules-stub"]))
    states = dict(_obj(rules["states"]))
    states["invalid"] = -1
    rules["states"] = states
    scores["rules-stub"] = rules
    r_neg["scores"] = scores
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([_resign(r_neg)])

    # Receipt attempts != len(case_scores)
    r_bad_total = _make_receipt()
    r_bad_total["attempts"] = 10
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([_resign(r_bad_total)])

    # Non-string / blank arm_id
    r_blank_arm = _make_receipt()
    scores = deepcopy(_obj(r_blank_arm["scores"]))
    scores[" "] = scores.pop("rules-stub")
    r_blank_arm["scores"] = scores
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([_resign(r_blank_arm)])

    # case_scores matches attempts but total arm attempts does not
    r_bad_case_scores = _make_receipt()
    r_bad_case_scores["case_scores"] = list(_rows(r_bad_case_scores["case_scores"]))[:-1]
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([_resign(r_bad_case_scores)])

    # arm row missing required keys
    r_missing_arm_keys = _make_receipt()
    scores = deepcopy(_obj(r_missing_arm_keys["scores"]))
    rules = dict(_obj(scores["rules-stub"]))
    del rules["states"]
    scores["rules-stub"] = rules
    r_missing_arm_keys["scores"] = scores
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([_resign(r_missing_arm_keys)])

    # attempts and len(case_scores) both inflated relative to sum of arm attempts
    r_bad_arm_sum = _make_receipt()
    r_bad_arm_sum["attempts"] = 10
    case_scores = list(_rows(r_bad_arm_sum["case_scores"]))
    case_scores.append(deepcopy(case_scores[0]))
    r_bad_arm_sum["case_scores"] = case_scores
    with pytest.raises(ValueError, match=ERROR):
        summarise_timeline_receipts([_resign(r_bad_arm_sum)])
