"""Numerical and denominator oracles for the frozen-ledger analysis layer."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object
from tools.timeline_analysis import (
    analyse_cognitive_autopsy,
    analyse_timeline_attempts,
    paired_family_summary,
    summarise_resources,
)
from tools.timeline_comparison import compare_timeline_attempts
from tools.timeline_resource_summary import summarise_resources_by_arm

ROOT = Path(__file__).parents[1]
ERROR = "invalid timeline analysis input"


def obj(value: object) -> JsonObject:
    return require_object(value, context="test record")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(item) for item in value]


def read(path: str) -> JsonObject:
    return obj(json.loads((ROOT / path).read_text(encoding="utf-8")))


def delta(case: str, family: str, value: object) -> JsonObject:
    return {"case_id": case, "root_family_id": family, "difference": value}


def test_family_weight_is_unchanged_by_repeated_equal_variants() -> None:
    first = paired_family_summary([delta("a", "f1", 0), delta("b", "f2", 1)], seed=7)
    repeated = [delta(f"a{i}", "f1", 0) for i in range(20)] + [delta("b", "f2", 1)]
    second = paired_family_summary(repeated, seed=7)
    assert first["mean_family_difference"] == second["mean_family_difference"] == 0.5
    assert second["mean_case_difference"] == pytest.approx(1 / 21)
    assert first["interval_95"] == second["interval_95"] == [0.0, 1.0]
    assert second["families_with_defined_difference"] == 2
    assert second["resampling_unit"] == "root_family_id"


def test_one_family_unknown_only_and_empty_metric_do_not_invent_precision() -> None:
    result = paired_family_summary([delta("a", "f", 0.5), delta("b", "f", None)])
    assert result["case_count"] == 2
    assert result["cases_with_defined_difference"] == 1
    assert result["undefined_case_ids"] == ["b"]
    assert result["interval_95"] is None
    assert result["interval_unavailable_reason"] == "fewer_than_two_declared_families"
    empty = paired_family_summary([delta("a", "f", None)])
    assert empty["mean_family_difference"] is None
    assert empty["interval_unavailable_reason"] == "no_defined_case_differences"


@given(st.permutations((0, 1, 2, 3)))
def test_seeded_bootstrap_is_permutation_invariant(order: tuple[int, ...]) -> None:
    values = [
        delta("a", "f1", -1),
        delta("b", "f1", 0),
        delta("c", "f2", 0.5),
        delta("d", "f3", None),
    ]
    assert paired_family_summary(
        [values[i] for i in order], resamples=100
    ) == paired_family_summary(values, resamples=100)


@pytest.mark.parametrize("value", [True, "0.5", float("nan"), float("inf"), -1.01, 1.01])
def test_bad_difference_rejected(value: object) -> None:
    with pytest.raises(ValueError, match=ERROR):
        paired_family_summary([delta("a", "f", value)])


@pytest.mark.parametrize("mutation", ["duplicate", "empty", "extra", "missing", "family", "large"])
def test_ambiguous_or_malformed_groups_rejected(mutation: str) -> None:
    values = [delta("a", "f", 0)]
    if mutation == "duplicate":
        values.append(delta("a", "other", 0))
    elif mutation == "empty":
        values = []
    elif mutation == "extra":
        values[0]["extra"] = "unrecognised"
    elif mutation == "missing":
        values[0].pop("difference")
    elif mutation == "family":
        values[0]["root_family_id"] = ""
    else:
        values = [delta(str(i), "f", 0) for i in range(513)]
    with pytest.raises(ValueError, match=ERROR):
        paired_family_summary(values)


@pytest.mark.parametrize(
    ("seed", "resamples"), [(True, 100), (-1, 100), (0, True), (0, 0), (0, 10001)]
)
def test_bootstrap_parameters_are_bounded(seed: int, resamples: int) -> None:
    with pytest.raises(ValueError, match=ERROR):
        paired_family_summary([delta("a", "f", 0)], seed=seed, resamples=resamples)


def test_clock_report_replays_scorer_and_normalises_pair_direction() -> None:
    fixture = read("tests/fixtures/timeline-comparison.json")
    before = deepcopy(fixture)
    manifest, attempts, frozen = (
        fixture[k] for k in ("manifest", "attempts", "expected_fingerprint")
    )
    original = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    result = analyse_timeline_attempts(
        manifest, attempts, expected_fingerprint=frozen, resamples=100
    )
    assert fixture == before
    assert result["comparison_fingerprint"] == original["receipt_fingerprint"]
    assert result["analysis_scope"] == "source_bound_labelled_slots"
    assert result["new_model_calls"] == result["new_statistical_fits"] == 0
    assert result["attempts"] == 9
    pair = next(
        p
        for p in rows(result["paired_differences"])
        if p["left_arm"] == "candidate-stub" and p["right_arm"] == "rules-stub"
    )
    assert pair["direction"] == "right_minus_left"
    assert pair["mean_family_difference"] == pytest.approx(-1 / 3)
    rules = obj(obj(result["scores"])["rules-stub"])
    assert rules["incorrect_answered_known"] == 2
    assert rules["useful_coverage"] == pytest.approx(10 / 14)
    assert obj(rules["states"])["failed"] == 1
    abstain = obj(obj(result["scores"])["abstain-control"])
    assert abstain["useful_coverage"] == 0
    assert abstain["accuracy_answered_only"] is None
    assert obj(result["unmeasured"])["material_errors"]
    assert obj(result["unmeasured"])["reviewer_correction_seconds"]
    assert result["receipt_fingerprint"] == fingerprint(
        {k: v for k, v in result.items() if k != "receipt_fingerprint"}
    )


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "view", "manifest"])
def test_report_cannot_bypass_original_admission(mutation: str) -> None:
    fixture = read("tests/fixtures/timeline-comparison.json")
    attempts = rows(fixture["attempts"])
    if mutation == "missing":
        attempts.pop()
    elif mutation == "duplicate":
        attempts[-1] = deepcopy(attempts[0])
    elif mutation == "view":
        attempts[0]["view_fingerprint"] = "sha256:" + "0" * 64
    else:
        obj(fixture["manifest"])["reference_origin"] = "changed"
    with pytest.raises(ValueError, match="invalid or inadmissible timeline comparison"):
        analyse_timeline_attempts(
            fixture["manifest"], attempts, expected_fingerprint=fixture["expected_fingerprint"]
        )


def test_symbolic_report_retains_same_predictions_and_unknown_only_case() -> None:
    base = "evaluation/results/cognitive-autopsy-neurosymbolic-20261216/"
    manifest = read(base + "manifest.json")
    observations = read(base + "observed-receiving/observations.json")
    frozen = read(base + "protocol.json")["manifest_fingerprint"]
    result = analyse_cognitive_autopsy(
        manifest, observations, expected_fingerprint=frozen, resamples=100
    )
    assert result["analysis_scope"] == "oracle_input_d3_temporal_reasoning"
    assert result["attempts"] == 42
    assert result["declared_families"] == 1
    candidate = obj(obj(result["scores"])["candidate"])
    checked = obj(obj(result["scores"])["candidate_plus_symbolic"])
    assert candidate["correct_known"] == checked["correct_known"] == 4
    assert candidate["incorrect_answered_known"] == 4
    assert checked["incorrect_answered_known"] == 0
    assert (candidate["unknown_overclaims"], checked["unknown_overclaims"]) == (1, 0)
    assert checked["useful_coverage"] == pytest.approx(4 / 13)
    pair = next(
        p
        for p in rows(result["paired_differences"])
        if p["left_arm"] == "candidate" and p["right_arm"] == "candidate_plus_symbolic"
    )
    assert pair["direction"] == "right_minus_left"
    assert pair["mean_family_difference"] == 0
    assert pair["interval_95"] is None
    assert pair["case_count"] == 14
    assert pair["cases_with_defined_difference"] == 13
    assert result["same_predictions_verified"] is True
    assert obj(result["unmeasured"])["source_retraction"]
    temporal = obj(result["temporal_metrics"])
    candidate_orders = obj(temporal["candidate"])
    assert candidate_orders["false_order_claims"] == 5
    assert candidate_orders["order_claims_on_unknown_reference"] == 1
    assert candidate_orders["order_claims_on_inconsistent_reference"] == 1
    assert candidate_orders["correct_inconsistency_classifications"] == 0
    assert obj(temporal["rules"])["correct_inconsistency_classifications"] == 1
    assert obj(temporal["candidate_plus_symbolic"])["false_order_claims"] == 0


def resource(identity: str, status: str, wall: object, rss: object, tokens: object) -> JsonObject:
    return {
        "measurement_id": identity,
        "scope": "process",
        "status": status,
        "wall_seconds": wall,
        "peak_rss_bytes": rss,
        "generated_tokens": tokens,
    }


def test_resources_keep_failures_missingness_and_process_rss_scope() -> None:
    result = summarise_resources(
        [
            resource("a", "completed", 1, 100, 4),
            resource("b", "failed", 3, 200, None),
            resource("c", "timeout", None, None, None),
        ]
    )
    assert result["measurements"] == 3
    assert result["scope"] == "process"
    assert obj(result["states"])["timeout"] == 1
    wall = obj(result["wall_seconds"])
    assert (wall["observed"], wall["missing"], wall["p50"]) == (2, 1, 2)
    assert wall["p95"] == pytest.approx(2.9)
    assert obj(result["peak_rss_bytes"])["maximum"] == 200
    assert "sum" not in obj(result["peak_rss_bytes"])


def test_integer_resource_extrema_keep_the_admitted_exact_count() -> None:
    exact = 2**53 + 1
    result = summarise_resources([resource("a", "completed", 1, exact, exact)])
    for field in ("peak_rss_bytes", "generated_tokens"):
        assert obj(result[field])["minimum"] == exact
        assert obj(result[field])["maximum"] == exact
        assert obj(result[field])["p50"] == exact
        assert obj(result[field])["p95"] == exact


@pytest.mark.parametrize("values", [(2**53 + 1, 2**53 + 1), (2**63 - 2, 2**63 - 1)])
def test_large_integer_quantiles_remain_within_observed_range(values: tuple[int, int]) -> None:
    result = summarise_resources(
        [resource(str(i), "completed", 1, value, value) for i, value in enumerate(values)]
    )
    for field in ("peak_rss_bytes", "generated_tokens"):
        for key in ("p50", "p95"):
            estimate = obj(result[field])[key]
            assert isinstance(estimate, (int, float))
            assert min(values) <= estimate <= max(values)


@pytest.mark.parametrize("value", [True, -1, "unknown", float("inf"), float("nan")])
def test_invalid_resource_value_is_retained_as_missing_measurement(value: object) -> None:
    result = summarise_resources([resource("a", "invalid", value, value, value)])
    assert result["measurements"] == 1
    for field in ("wall_seconds", "peak_rss_bytes", "generated_tokens"):
        row = obj(result[field])
        assert (row["observed"], row["invalid"], row["maximum"]) == (0, 1, None)


@pytest.mark.parametrize("mutation", ["duplicate", "mixed_scope", "extra", "status"])
def test_resource_roster_is_checked(mutation: str) -> None:
    data = [resource("a", "completed", 1, 2, 3), resource("b", "failed", None, None, None)]
    if mutation == "duplicate":
        data[1]["measurement_id"] = "a"
    elif mutation == "mixed_scope":
        data[1]["scope"] = "case"
    elif mutation == "extra":
        data[1]["extra"] = "not echoed"
    else:
        data[1]["status"] = "success"
    with pytest.raises(ValueError, match=ERROR):
        summarise_resources(data)


def arm_resource(
    identity: str,
    arm_id: str,
    status: str,
    wall: object,
    rss: object,
    tokens: object,
    *,
    scope: str = "process",
) -> dict[str, object]:
    row = resource(identity, status, wall, rss, tokens)
    row["arm_id"] = arm_id
    row["scope"] = scope
    return row


def test_resources_by_arm_group_attempts_without_mixing_or_summing_rss() -> None:
    rows = [
        arm_resource("r1", "rules", "completed", 1, 100, 0),
        arm_resource("r2", "rules", "failed", 3, 200, None),
        arm_resource("g1", "gliner", "timeout", None, None, None),
        arm_resource("g2", "gliner", "invalid", -1, "bad", True),
    ]
    snapshot = deepcopy(rows)
    result = summarise_resources_by_arm(rows)
    assert rows == snapshot
    assert result["schema_version"] == "timeline-resource-arm-summary-1.0"
    assert result["scope"] == "process"
    assert result["arm_count"] == 2
    assert result["measurements"] == 4
    assert result["clinical_qualification"] == "none"
    assert obj(result["states"]) == {
        "completed": 1,
        "failed": 1,
        "timeout": 1,
        "invalid": 1,
        "abstained": 0,
    }
    arms = obj(result["arms"])
    assert list(arms) == ["gliner", "rules"]
    rules = obj(arms["rules"])
    assert rules["measurements"] == 2
    assert obj(rules["wall_seconds"])["p50"] == 2
    assert obj(rules["peak_rss_bytes"])["maximum"] == 200
    assert "sum" not in obj(rules["peak_rss_bytes"])
    gliner = obj(arms["gliner"])
    assert gliner["measurements"] == 2
    assert obj(gliner["wall_seconds"])["missing"] == 1
    assert obj(gliner["wall_seconds"])["invalid"] == 1
    assert obj(gliner["peak_rss_bytes"])["observed"] == 0
    payload = deepcopy(result)
    digest = payload.pop("summary_fingerprint")
    assert digest == fingerprint(payload)


def test_resources_by_arm_is_permutation_invariant() -> None:
    rows = [
        arm_resource("r1", "rules", "completed", 1, 100, 0),
        arm_resource("g1", "gliner", "completed", 2, 300, 12),
        arm_resource("r2", "rules", "abstained", 3, 150, 0),
    ]
    forward = summarise_resources_by_arm(rows)
    reversed_result = summarise_resources_by_arm(list(reversed(rows)))
    assert forward == reversed_result


@pytest.mark.parametrize(
    "mutation",
    [
        "empty",
        "duplicate_across_arms",
        "mixed_scope_across_arms",
        "bad_scope",
        "extra",
        "missing_arm",
        "empty_arm",
        "status",
    ],
)
def test_resources_by_arm_rejects_invalid_rosters(mutation: str) -> None:
    data: object
    rows = [
        arm_resource("a", "rules", "completed", 1, 2, 3),
        arm_resource("b", "gliner", "failed", None, None, None),
    ]
    if mutation == "empty":
        data = []
    elif mutation == "duplicate_across_arms":
        rows[1]["measurement_id"] = "a"
        data = rows
    elif mutation == "mixed_scope_across_arms":
        rows[1]["scope"] = "case"
        data = rows
    elif mutation == "bad_scope":
        rows[0]["scope"] = "host"
        rows[1]["scope"] = "host"
        data = rows
    elif mutation == "extra":
        rows[1]["extra"] = "unexpected"
        data = rows
    elif mutation == "missing_arm":
        del rows[1]["arm_id"]
        data = rows
    elif mutation == "empty_arm":
        rows[1]["arm_id"] = ""
        data = rows
    else:
        rows[1]["status"] = "success"
        data = rows
    with pytest.raises(ValueError, match=ERROR):
        summarise_resources_by_arm(data)
