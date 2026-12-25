"""Literal comparison oracles; synthetic engineering evidence, not model trials."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tools.evidence_core import canonical_bytes, fingerprint
from tools.frontier_comparison import compare_frontier_attempts, frontier_inputs
from tools.json_shapes import JsonObject, is_array, require_object

FIXTURE = Path(__file__).parent / "fixtures/frontier-assurance/comparison.json"
FIXTURE_SHA256 = "f5035e1f47c1d452963afeefce64a394ca0f1a4128c374645e7e3d9524d48439"
ERROR = "invalid or inadmissible frontier comparison"


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(item) for item in value]


def fixture() -> tuple[JsonObject, list[JsonObject], str]:
    value = obj(json.loads(FIXTURE.read_text(encoding="utf-8")))
    frozen = value["expected_fingerprint"]
    assert isinstance(frozen, str)
    return obj(value["manifest"]), rows(value["observations"]), frozen


def run(manifest: object, attempts: object, frozen: object) -> JsonObject:
    return compare_frontier_attempts(manifest, attempts, expected_fingerprint=frozen)


def test_literal_artifact_is_frozen_and_producer_inputs_are_reference_free() -> None:
    assert sha256(FIXTURE.read_bytes()).hexdigest() == FIXTURE_SHA256
    manifest, _, frozen = fixture()
    assert fingerprint(manifest) == frozen
    inputs = frontier_inputs(manifest, expected_fingerprint=frozen)
    assert len(inputs) == 4
    encoded = canonical_bytes(inputs)
    for forbidden in (b'"expected"', b'"critical_targets"', b'"criteria"', b'"references"'):
        assert forbidden not in encoded
    assert [view["case_id"] for view in inputs] == ["a", "b", "c", "d"]


def test_precision_recall_useful_abstention_and_material_errors_have_full_denominators() -> None:
    manifest, attempts, frozen = fixture()
    original = canonical_bytes([manifest, attempts])
    result = run(manifest, attempts, frozen)
    assert canonical_bytes([manifest, attempts]) == original
    assert result["cases"] == 4
    assert result["declared_families"] == 3
    assert result["attempts"] == 16
    metrics = obj(result["scores"])
    single = obj(metrics["single_model"])
    same = obj(metrics["same_model_critic"])
    diverse = obj(metrics["diverse_verifier"])
    rules = obj(metrics["deterministic_nlp"])
    assert (single["eligible_known"], single["unknown_targets"]) == (8, 4)
    assert single["precision"] == pytest.approx(6 / 9)
    assert single["recall"] == pytest.approx(6 / 8)
    assert single["useful_abstentions"] == 3
    assert (single["material_errors"], single["critical_omissions"]) == (2, 0)
    assert (same["correct_known"], same["answered_known"], same["useful_abstentions"]) == (3, 4, 2)
    assert same["precision"] == pytest.approx(3 / 5)
    assert same["recall"] == pytest.approx(3 / 8)
    assert (same["material_errors"], same["critical_omissions"]) == (1, 2)
    assert obj(same["states"])["timeout"] == 1
    assert (diverse["correct_known"], diverse["material_errors"]) == (7, 0)
    assert rules["precision"] == 1
    assert rules["recall"] == pytest.approx(7 / 8)
    assert rules["critical_omissions"] == 1


def test_joint_error_false_blocking_and_failure_are_distinct() -> None:
    manifest, attempts, frozen = fixture()
    result = run(manifest, attempts, frozen)
    contrasts = {row["arm"]: row for row in rows(result["contrasts"])}
    same = contrasts["same_model_critic"]
    assert same["generator_errors"] == 3
    assert same["joint_errors"] == 2
    assert same["conditional_miss_rate"] == pytest.approx(2 / 3)
    assert same["blocked_generator_errors"] == 1
    assert same["false_blocking"] == 1
    assert same["correct_answers_lost_to_failure"] == 2
    diverse = contrasts["diverse_verifier"]
    assert (diverse["joint_errors"], diverse["corrected_generator_errors"]) == (1, 1)
    assert diverse["blocked_generator_errors"] == 1
    assert set(obj(diverse["family_differences"])) == {"clocks", "concerns", "handover"}
    assert result["confidence_intervals"] is None


def test_reproducible_cards_never_qualify_empirical_or_clinical_use() -> None:
    manifest, attempts, frozen = fixture()
    result = run(manifest, attempts, frozen)
    cards = {row["arm"]: row for row in rows(result["cards"])}
    assert cards["single_model"]["outcome"] == "rejected"
    assert cards["same_model_critic"]["outcome"] == "rejected"
    assert cards["diverse_verifier"]["outcome"] == "synthetic_thresholds_met"
    assert cards["deterministic_nlp"]["outcome"] == "synthetic_thresholds_met"
    for card in cards.values():
        assert card["scope"] == "visible-synthetic-labelled-slot-contract"
        assert card["empirical_qualification"] == "unqualified"
        assert card["clinical_qualification"] == "none"
        assert card["model_execution_verified"] is False
        assert card["card_fingerprint"] == fingerprint(
            {key: value for key, value in card.items() if key != "card_fingerprint"}
        )
    assert result["receipt_fingerprint"] == fingerprint(
        {key: value for key, value in result.items() if key != "receipt_fingerprint"}
    )


def test_all_abstention_has_no_precision_or_recall_reward() -> None:
    manifest, attempts, frozen = fixture()
    for row in attempts:
        attempt = obj(row["attempt"])
        attempt.update(status="abstained", predictions=[])
        row["generator_output_fingerprint"] = fingerprint([])
    result = run(manifest, attempts, frozen)
    for score in obj(result["scores"]).values():
        metric = obj(score)
        assert metric["precision"] is None
        assert metric["recall"] == 0
        assert metric["useful_abstentions"] == 4
        assert metric["critical_omissions"] == 4
    assert all(card["outcome"] == "rejected" for card in rows(result["cards"]))
    for contrast in rows(result["contrasts"]):
        assert contrast["generator_errors"] == 0
        assert contrast["generator_errors_unassessed_by_failure"] == 0
        assert contrast["conditional_miss_rate"] is None
        assert contrast["observed_joint_error_rate"] is None


@pytest.mark.parametrize("state", ["failed", "timeout", "invalid"])
def test_unavailable_attempts_are_never_counted_as_useful_abstention(state: str) -> None:
    manifest, attempts, frozen = fixture()
    row = attempts[2]
    obj(row["attempt"]).update(status=state, predictions=[])
    result = run(manifest, attempts, frozen)
    metric = obj(obj(result["scores"])["diverse_verifier"])
    assert metric["eligible_known"] == 8
    assert metric["useful_abstentions"] == 3
    assert metric["critical_omissions"] == 1


def test_exceeded_total_budget_is_invalid_and_retained() -> None:
    manifest, attempts, frozen = fixture()
    obj(attempts[2]["usage"])["tokens"] = 201
    result = run(manifest, attempts, frozen)
    assert result["attempts"] == 16
    metric = obj(obj(result["scores"])["diverse_verifier"])
    assert obj(metric["states"])["invalid"] == 1
    assert metric["eligible_known"] == 8
    assert metric["correct_known"] == 5
    assert rows(result["budget_failures"]) == [{"arm": "diverse_verifier", "case_id": "a"}]


@pytest.mark.parametrize(
    "mutation",
    [
        "budget",
        "same_model",
        "diverse_family",
        "generator",
        "missing_role",
        "critical",
        "threshold",
        "provenance",
        "freeze",
    ],
)
def test_unmatched_or_unfrozen_design_rejected(mutation: str) -> None:
    manifest, attempts, frozen = fixture()
    configs = rows(manifest["configurations"])
    if mutation == "budget":
        obj(configs[1]["budget"])["tokens"] = 201
    elif mutation == "same_model":
        configs[1]["verifier_fingerprint"] = configs[2]["verifier_fingerprint"]
    elif mutation == "diverse_family":
        configs[2]["verifier_family"] = configs[2]["generator_family"]
    elif mutation == "generator":
        configs[2]["generator_fingerprint"] = configs[2]["verifier_fingerprint"]
    elif mutation == "missing_role":
        manifest["configurations"] = configs[:-1]
    elif mutation == "critical":
        rows(manifest["critical_targets"])[0]["target_ids"] = ["not-a-target"]
    elif mutation == "threshold":
        obj(manifest["criteria"])["min_precision"] = True
    elif mutation == "provenance":
        manifest["provenance"] = "actual-model-execution"
    else:
        frozen = "sha256:" + "0" * 64
    if mutation != "freeze":
        frozen = fingerprint(manifest)
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, attempts, frozen)


@pytest.mark.parametrize(
    "mutation", ["missing", "duplicate", "candidate", "usage", "extra", "unknown_critical_case"]
)
def test_malformed_ledger_or_contract_cannot_hide_failure(mutation: str) -> None:
    manifest, attempts, frozen = fixture()
    if mutation == "missing":
        attempts.pop()
    elif mutation == "duplicate":
        attempts[-1] = deepcopy(attempts[0])
    elif mutation == "candidate":
        attempts[1]["generator_output_fingerprint"] = "sha256:" + "0" * 64
    elif mutation == "usage":
        obj(attempts[0]["usage"])["tokens"] = True
    elif mutation == "extra":
        attempts[0]["unexpected"] = "private-ish text must not be echoed"
    else:
        rows(manifest["critical_targets"])[0]["case_id"] = "not-a-case"
        frozen = fingerprint(manifest)
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, attempts, frozen)


@given(st.permutations(tuple(range(16))))
@settings(deadline=1000)
def test_attempt_and_prediction_order_cannot_change_receipt(order: tuple[int, ...]) -> None:
    manifest, attempts, frozen = fixture()
    expected = run(manifest, attempts, frozen)
    shuffled = [attempts[index] for index in order]
    for row in shuffled:
        attempt = obj(row["attempt"])
        assert is_array(attempt["predictions"])
        attempt["predictions"] = list(reversed(attempt["predictions"]))
    assert run(manifest, shuffled, frozen) == expected


def test_wrong_evidence_and_field_remain_errors_in_adapter() -> None:
    manifest, attempts, frozen = fixture()
    predictions = rows(obj(attempts[2]["attempt"])["predictions"])
    predictions[0]["evidence_ids"] = ["clock-span"]
    predictions[1]["field"] = "recording_time"
    result = run(manifest, attempts, frozen)
    metric = obj(obj(result["scores"])["diverse_verifier"])
    assert metric["correct_known"] == 5
    assert metric["material_errors"] == 1


def test_invalid_predictions_preserve_original_attempt_identity() -> None:
    manifest, attempts, frozen = fixture()
    obj(attempts[2]["attempt"])["predictions"] = "not-a-prediction-array"
    result = run(manifest, attempts, frozen)
    metric = obj(obj(result["scores"])["diverse_verifier"])
    assert obj(metric["states"])["invalid"] == 1
    assert metric["correct_known"] == 5
    assert metric["useful_abstentions"] == 3
    assert result["attempts"] == 16


def test_raw_comparison_budget_is_checked_before_serialisation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tools import frontier_comparison

    manifest, _, frozen = fixture()
    obj(manifest["comparison"])["cases"] = ["x" * 16_385]

    def must_not_serialize(_value: object) -> str:
        pytest.fail("unbounded comparison reached serialization")

    monkeypatch.setattr(frontier_comparison, "fingerprint", must_not_serialize)
    with pytest.raises(ValueError, match=ERROR):
        frontier_inputs(manifest, expected_fingerprint=frozen)


@pytest.mark.parametrize("failure", ["failed", "timeout", "invalid", "malformed", "budget"])
def test_failed_verifiers_leave_generator_errors_unassessed(failure: str) -> None:
    manifest, attempts, frozen = fixture()
    for row in attempts:
        attempt = obj(row["attempt"])
        if attempt["arm_id"] == "same_model_critic":
            if failure == "malformed":
                attempt.update(status="completed", predictions="invalid-predictions")
            elif failure == "budget":
                obj(row["usage"])["tokens"] = 201
            else:
                attempt.update(status=failure, predictions=[])
    result = run(manifest, attempts, frozen)
    contrast = next(row for row in rows(result["contrasts"]) if row["arm"] == "same_model_critic")
    assert contrast["conditional_miss_rate"] == 1
    assert contrast["generator_errors"] == 3
    assert contrast["generator_errors_unassessed_by_failure"] == 3
    assert contrast["joint_errors"] == 0
    assert contrast["observed_joint_error_rate"] == 0
    assert contrast["corrected_generator_errors"] == 0
    assert contrast["blocked_generator_errors"] == 0
    assert result["schema_version"] == "frontier-comparison-receipt-1.1"


@given(
    st.sampled_from(("same_model_critic", "diverse_verifier", "deterministic_nlp")),
    st.tuples(
        st.sampled_from(("completed", "abstained", "failed", "timeout", "invalid")),
        st.sampled_from(("completed", "abstained", "failed", "timeout", "invalid")),
        st.sampled_from(("completed", "abstained", "failed", "timeout", "invalid")),
    ),
)
@settings(deadline=1000)
def test_generator_error_categories_exhaust_the_original_denominator(
    arm: str, states: tuple[str, str, str]
) -> None:
    manifest, attempts, frozen = fixture()
    replacements = dict(zip(("a", "b", "c"), states, strict=True))
    for row in attempts:
        attempt = obj(row["attempt"])
        identity = attempt["case_id"]
        assert isinstance(identity, str)
        if attempt["arm_id"] == arm and identity in replacements:
            state = replacements[identity]
            if state != "completed":
                attempt.update(status=state, predictions=[])
    result = run(manifest, attempts, frozen)
    contrast = next(row for row in rows(result["contrasts"]) if row["arm"] == arm)
    counts: list[int] = []
    for key in (
        "joint_errors",
        "corrected_generator_errors",
        "blocked_generator_errors",
        "generator_errors_unassessed_by_failure",
    ):
        value = contrast[key]
        assert type(value) is int
        counts.append(value)
    assert sum(counts) == contrast["generator_errors"] == 3
    assert contrast["observed_joint_error_rate"] == pytest.approx(counts[0] / 3)
    assert contrast["conditional_miss_rate"] == pytest.approx((counts[0] + counts[3]) / 3)
    assert counts[3] == sum(state in ("failed", "timeout", "invalid") for state in states)
