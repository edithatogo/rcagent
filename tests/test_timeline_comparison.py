"""Literal synthetic reference/attempt fixtures and independent failure oracles."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, require_object
from tools.timeline_comparison import compare_timeline_attempts, comparison_inputs

FIXTURE = Path(__file__).parent / "fixtures/timeline-comparison.json"
FROZEN_SHA256 = "fb2c4ebfb147f6d406b38aa3b47e456c206f30deb478bb0ac07b3720af554adb"
ERROR = "invalid or inadmissible timeline comparison"


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(item) for item in value]


def fixture() -> tuple[JsonObject, list[JsonObject], str]:
    value = obj(json.loads(FIXTURE.read_text(encoding="utf-8")))
    frozen = value["expected_fingerprint"]
    assert isinstance(frozen, str)
    return obj(value["manifest"]), rows(value["attempts"]), frozen


def test_frozen_literal_reference_and_prediction_artifact() -> None:
    assert sha256(FIXTURE.read_bytes()).hexdigest() == FROZEN_SHA256
    manifest, attempts, frozen = fixture()
    assert fingerprint(manifest) == frozen
    assert len(rows(manifest["cases"])) == 6
    assert len(attempts) == 9
    assert rows(manifest["cases"])[3]["root_family_id"] == "clock-family"


def test_reference_free_projection_excludes_partition_siblings_and_aliases() -> None:
    manifest, _, frozen = fixture()
    original = canonical_bytes(manifest)
    views = comparison_inputs(manifest, expected_fingerprint=frozen)
    assert [view["case_id"] for view in views] == ["test-a", "test-b", "test-c"]
    assert all(
        set(view)
        == {"case_id", "harness_fingerprint", "source_case", "queries", "view_fingerprint"}
        for view in views
    )
    assert all(set(query) == {"id", "field"} for view in views for query in rows(view["queries"]))
    encoded = canonical_bytes(views)
    for forbidden in (
        b'"expected"',
        b'"references"',
        b'"root_family_id"',
        b"train-only",
        b"development-only",
        b"calibration-only",
    ):
        assert forbidden not in encoded
    source = rows(obj(views[0]["source_case"])["sources"])[0]
    source["content"] = "mutated returned projection"
    assert canonical_bytes(manifest) == original


def test_full_denominators_unknown_overclaims_and_literal_metrics() -> None:
    manifest, attempts, frozen = fixture()
    original = canonical_bytes([manifest, attempts])
    result = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    assert canonical_bytes([manifest, attempts]) == original
    assert (result["test_cases"], result["declared_test_families"], result["attempts"]) == (3, 2, 9)
    scores = obj(result["scores"])
    rules, candidate, abstain = (
        obj(scores[key]) for key in ("rules-stub", "candidate-stub", "abstain-control")
    )
    for score in (rules, candidate, abstain):
        assert score["eligible_known"] == 14
        assert score["unknown_targets"] == 3
        assert score["attempts"] == 3
    assert (rules["correct_known"], rules["answered_known"]) == (10, 12)
    assert rules["accuracy_full_denominator"] == pytest.approx(10 / 14)
    assert (
        candidate["correct_known"],
        candidate["answered_known"],
        candidate["unknown_overclaims"],
    ) == (8, 8, 1)
    assert obj(candidate["states"])["timeout"] == 1
    assert obj(rules["states"])["failed"] == 1
    assert (
        abstain["correct_known"],
        abstain["answered_known"],
        abstain["accuracy_full_denominator"],
    ) == (0, 0, 0)
    assert abstain["accuracy_answered_only"] is None
    fields = obj(rules["fields"])
    assert obj(fields["event_time"])["correct_known"] == 1
    assert obj(fields["recording_time"])["correct_known"] == 1
    assert result["model_executed"] is False
    assert result["confidence_intervals"] is None
    assert result["clinical_qualification"] == "none"
    assert result["receipt_fingerprint"] == fingerprint(
        {k: v for k, v in result.items() if k != "receipt_fingerprint"}
    )


def test_pairing_keeps_case_and_family_weighting_distinct() -> None:
    manifest, attempts, frozen = fixture()
    result = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    pair = next(
        row
        for row in rows(result["paired_differences"])
        if row["left_arm"] == "candidate-stub" and row["right_arm"] == "rules-stub"
    )
    assert obj(pair["case_differences"]) == {
        "test-a": 0,
        "test-b": pytest.approx(-2 / 3),
        "test-c": 1,
    }
    assert obj(pair["family_differences"]) == {
        "clock-family": pytest.approx(-1 / 3),
        "negation-family": 1,
    }
    assert pair["mean_case_difference"] == pytest.approx(1 / 9)
    assert pair["mean_family_difference"] == pytest.approx(1 / 3)


def test_wrong_field_and_wrong_valid_span_lose_credit() -> None:
    manifest, attempts, frozen = fixture()
    actor = rows(attempts[0]["predictions"])[0]
    actor["field"] = "event_time"
    result = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    assert obj(obj(result["scores"])["rules-stub"])["correct_known"] == 9
    actor["field"] = "actor"
    actor["evidence_ids"] = ["assertion-span"]
    result = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    assert obj(obj(result["scores"])["rules-stub"])["correct_known"] == 9


@pytest.mark.parametrize(
    "mutation",
    [
        "missing",
        "duplicate",
        "unknown_id",
        "unbound_span",
        "missing_field",
        "bad_value",
        "nonlist",
        "noncompleted_predictions",
    ],
)
def test_bad_prediction_is_invalid_and_remains_in_denominator(mutation: str) -> None:
    manifest, attempts, frozen = fixture()
    predictions = rows(attempts[0]["predictions"])
    if mutation == "missing":
        attempts[0]["predictions"] = predictions[1:]
    elif mutation == "duplicate":
        attempts[0]["predictions"] = [*predictions, deepcopy(predictions[0])]
    elif mutation == "unknown_id":
        predictions[0]["id"] = "not-a-target"
    elif mutation == "unbound_span":
        predictions[0]["evidence_ids"] = ["not-a-span"]
    elif mutation == "missing_field":
        predictions[0].pop("field")
    elif mutation == "bad_value":
        predictions[1]["value"] = "certainly"
    elif mutation == "nonlist":
        attempts[0]["predictions"] = "not an array"
    else:
        attempts[0]["status"] = "failed"
    result = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    rules = obj(obj(result["scores"])["rules-stub"])
    assert (rules["correct_known"], rules["eligible_known"], rules["attempts"]) == (4, 14, 3)
    assert obj(rules["states"])["invalid"] == 1


@pytest.mark.parametrize(
    "mutation", ["missing", "duplicate", "arm", "train", "view", "harness", "status", "extra_field"]
)
def test_incomplete_or_unbound_attempt_roster_rejected(mutation: str) -> None:
    manifest, attempts, frozen = fixture()
    if mutation == "missing":
        attempts.pop()
    elif mutation == "duplicate":
        attempts[-1] = deepcopy(attempts[0])
    elif mutation == "arm":
        attempts[0]["arm_id"] = "undeclared"
    elif mutation == "train":
        attempts[0]["case_id"] = "train-only"
    elif mutation == "view":
        attempts[0]["view_fingerprint"] = "sha256:" + "0" * 64
    elif mutation == "harness":
        attempts[0]["harness_fingerprint"] = "sha256:" + "0" * 64
    elif mutation == "status":
        attempts[0]["status"] = "succeeded"
    else:
        attempts[0]["trace"] = "must not be echoed"
    with pytest.raises(ValueError, match=ERROR):
        compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)


@pytest.mark.parametrize("mutation", ["label", "source", "span", "origin", "digest", "field"])
def test_tampered_frozen_material_rejected(mutation: str) -> None:
    manifest, attempts, frozen = fixture()
    case = rows(manifest["cases"])[3]
    if mutation == "label":
        rows(case["references"])[0]["expected"] = "[Other actor]"
    elif mutation == "source":
        rows(obj(case["source_case"])["sources"])[0]["content"] = "replacement"
    elif mutation == "span":
        rows(obj(case["source_case"])["evidence"])[0]["start_byte"] = 0
    elif mutation == "origin":
        manifest["reference_origin"] = "producer-derived-labels"
    elif mutation == "digest":
        frozen = "sha256:" + "0" * 64
    else:
        rows(case["references"])[0]["field"] = "event_time"
    with pytest.raises(ValueError, match=ERROR):
        compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)


@pytest.mark.parametrize(
    "mutation",
    [
        "family_split",
        "source_split",
        "source_family",
        "unreferenced_source",
        "duplicate_case",
        "duplicate_arm",
        "unknown_only",
        "no_test",
        "no_arm",
        "unbound_reference",
        "duplicate_reference",
        "foreign_case",
        "unknown_source",
        "extra_source_field",
    ],
)
def test_manifest_semantic_failures_even_with_new_digest(mutation: str) -> None:
    manifest, _, _ = fixture()
    cases = rows(manifest["cases"])
    if mutation == "family_split":
        cases[0]["root_family_id"] = "clock-family"
    elif mutation in ("source_split", "source_family"):
        clone = deepcopy(cases[3])
        clone["case_id"] = "renamed-clone"
        clone["root_family_id"] = "renamed-family"
        clone["partition"] = "train" if mutation == "source_split" else "test"
        source = obj(clone["source_case"])
        source["case_id"] = "renamed-clone"
        for row in rows(source["sources"]) + rows(source["evidence"]):
            row["case_id"] = "renamed-clone"
        manifest["cases"] = [*cases, clone]
    elif mutation == "unreferenced_source":
        source = obj(cases[0]["source_case"])
        stolen = deepcopy(rows(obj(cases[3]["source_case"])["sources"])[0])
        stolen.update({"case_id": "train-only", "id": "extra"})
        source["sources"] = [*rows(source["sources"]), stolen]
    elif mutation == "duplicate_case":
        manifest["cases"] = [*cases, deepcopy(cases[3])]
    elif mutation == "duplicate_arm":
        manifest["arms"] = ["same", "same"]
    elif mutation == "unknown_only":
        rows(cases[0]["references"])[0]["expected"] = None
    elif mutation == "no_test":
        manifest["cases"] = cases[:3]
    elif mutation == "no_arm":
        manifest["arms"] = ["alone"]
    elif mutation == "unbound_reference":
        rows(cases[0]["references"])[0]["evidence_ids"] = ["absent"]
    elif mutation == "duplicate_reference":
        refs = rows(cases[0]["references"])
        cases[0]["references"] = [*refs, deepcopy(refs[0])]
    elif mutation == "foreign_case":
        obj(cases[0]["source_case"])["case_id"] = "foreign"
    elif mutation == "unknown_source":
        rows(obj(cases[0]["source_case"])["sources"])[0]["state"] = "unknown"
    else:
        rows(obj(cases[0]["source_case"])["sources"])[0]["reference_answer"] = "leak"
    with pytest.raises(ValueError, match=ERROR):
        comparison_inputs(manifest, expected_fingerprint=fingerprint(manifest))


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        2**31,
        -(2**31) - 1,
        object(),
        "\ud800",
        "x" * 16385,
        "é" * 8193,
    ],
)
def test_non_json_and_unbounded_values_rejected(value: object) -> None:
    manifest, attempts, frozen = fixture()
    rows(attempts[0]["predictions"])[0]["value"] = value
    with pytest.raises(ValueError, match=ERROR):
        compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)


@pytest.mark.parametrize("value", [True, False, 1.5])
def test_bounded_json_wrong_type_is_invalid_with_complete_denominators(value: object) -> None:
    manifest, attempts, frozen = fixture()
    rows(attempts[0]["predictions"])[0]["value"] = value
    result = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    rules = obj(obj(result["scores"])["rules-stub"])
    assert result["attempts"] == 9
    assert (rules["correct_known"], rules["eligible_known"], rules["attempts"]) == (4, 14, 3)
    assert obj(rules["states"])["invalid"] == 1
    assert all(obj(score)["eligible_known"] == 14 for score in obj(result["scores"]).values())


@pytest.mark.parametrize(
    "mutation",
    [
        "many_arms",
        "many_cases",
        "many_attempts",
        "deep",
        "wide_object",
        "wide_key",
        "bad_hash",
        "bad_partition",
        "empty_id",
        "long_id",
        "bad_order",
        "duplicate_anchor",
    ],
)
def test_bounded_record_failures(mutation: str) -> None:
    manifest, _, frozen = fixture()
    if mutation == "many_arms":
        manifest["arms"] = [f"arm-{i}" for i in range(9)]
    elif mutation == "many_cases":
        manifest["cases"] = [rows(manifest["cases"])[0]] * 33
    elif mutation == "many_attempts":
        manifest["cases"] = [None] * 257
    elif mutation == "deep":
        nested: object = None
        for _ in range(14):
            nested = [nested]
        manifest["cases"] = nested
    elif mutation == "wide_object":
        manifest.update({f"extra-{i}": None for i in range(20)})
    elif mutation == "wide_key":
        manifest["x" * 129] = None
    elif mutation == "bad_hash":
        manifest["harness_fingerprint"] = "sha256:not-a-digest"
    elif mutation == "bad_partition":
        rows(manifest["cases"])[0]["partition"] = "testing"
    elif mutation in ("empty_id", "long_id"):
        manifest["arms"] = ["", "valid"] if mutation == "empty_id" else ["x" * 129, "valid"]
    elif mutation == "bad_order":
        rows(rows(manifest["cases"])[3]["references"])[5]["expected"] = "caused"
    else:
        rows(rows(manifest["cases"])[0]["references"])[0]["evidence_ids"] = [
            "actor-span",
            "actor-span",
        ]
    with pytest.raises(ValueError, match=ERROR):
        comparison_inputs(manifest, expected_fingerprint=frozen)


@given(st.permutations(tuple(range(9))))
def test_attempt_order_does_not_change_receipt(order: tuple[int, ...]) -> None:
    manifest, attempts, frozen = fixture()
    baseline = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    reordered = [attempts[index] for index in order]
    for attempt in reordered:
        predictions = attempt["predictions"]
        assert is_array(predictions)
        attempt["predictions"] = list(reversed(predictions))
    assert compare_timeline_attempts(manifest, reordered, expected_fingerprint=frozen) == baseline


def test_aggregate_input_budget_rejects_before_manifest_processing() -> None:
    manifest, _, frozen = fixture()
    manifest["cases"] = [["x" * 16_384] * 64]
    with pytest.raises(ValueError, match=ERROR):
        comparison_inputs(manifest, expected_fingerprint=frozen)


def test_explicit_invalid_attempt_has_zero_credit_and_complete_roster() -> None:
    manifest, attempts, frozen = fixture()
    attempts[0]["status"] = "invalid"
    attempts[0]["predictions"] = []
    result = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    score = obj(obj(result["scores"])["rules-stub"])
    assert score["eligible_known"] == 14
    assert score["correct_known"] == 4
    assert obj(score["states"])["invalid"] == 1
    assert result["attempts"] == 9


def test_missing_external_freeze_is_not_replaced_by_self_hashing() -> None:
    manifest, _, _ = fixture()
    with pytest.raises(ValueError, match=ERROR):
        comparison_inputs(manifest, expected_fingerprint=None)


class EqualAnswer(str):
    __slots__ = ()

    def __eq__(self, _other: object) -> bool:
        return True

    __hash__ = str.__hash__


class ForeignString(str):
    __slots__ = ()


class ForeignList(list[object]):
    pass


class ForeignDict(dict[str, object]):
    pass


class ForeignInt(int):
    pass


def test_overridden_equality_cannot_turn_wrong_actor_into_correct_answer() -> None:
    manifest, attempts, frozen = fixture()
    rows(attempts[0]["predictions"])[0]["value"] = "[Wrong actor]"
    ordinary = compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)
    assert obj(obj(ordinary["scores"])["rules-stub"])["correct_known"] == 9
    rows(attempts[0]["predictions"])[0]["value"] = EqualAnswer("[Wrong actor]")
    with pytest.raises(ValueError, match=ERROR):
        compare_timeline_attempts(manifest, attempts, expected_fingerprint=frozen)


@pytest.mark.parametrize(
    "location",
    [
        "manifest_string",
        "digest_string",
        "case_dict",
        "source_list",
        "string_key",
        "version_int",
        "attempt_dict",
        "attempt_list",
        "predictions_list",
    ],
)
def test_python_subclasses_rejected_at_raw_object_boundary(location: str) -> None:
    manifest, attempts, frozen = fixture()
    supplied_attempts: object = attempts
    supplied_frozen: object = frozen
    if location == "manifest_string":
        manifest["data_class"] = ForeignString("caller-declared-synthetic-only")
    elif location == "digest_string":
        supplied_frozen = ForeignString(frozen)
    elif location == "case_dict":
        cases = rows(manifest["cases"])
        manifest["cases"] = [ForeignDict(cases[0]), *cases[1:]]
    elif location == "source_list":
        source = obj(rows(manifest["cases"])[0]["source_case"])
        source["sources"] = ForeignList(rows(source["sources"]))
    elif location == "string_key":
        case = rows(manifest["cases"])[0]
        value = case.pop("case_id")
        case[ForeignString("case_id")] = value
    elif location == "version_int":
        source = rows(obj(rows(manifest["cases"])[0]["source_case"])["sources"])[0]
        source["version"] = ForeignInt(1)
    elif location == "attempt_dict":
        attempts[0] = ForeignDict(attempts[0])
    elif location == "attempt_list":
        supplied_attempts = ForeignList(attempts)
    else:
        attempts[0]["predictions"] = ForeignList(rows(attempts[0]["predictions"]))
    with pytest.raises(ValueError, match=ERROR):
        compare_timeline_attempts(manifest, supplied_attempts, expected_fingerprint=supplied_frozen)
