"""Independent clock-role examples and attacks on train/test separation."""

from __future__ import annotations

from hashlib import sha256

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools import timeline_learning as learning
from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, require_object
from tools.timeline_comparison import compare_timeline_attempts

ERROR = "invalid or inadmissible timeline learning"
MODEL = "sha256:" + "3" * 64


def obj(value: object) -> JsonObject:
    return require_object(value, context="learning test object")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(row) for row in value]


def make_case(identity: str, partition: str, day: int) -> JsonObject:
    stamps = [f"2026-12-{day:02d}T{clock}:00Z" for clock in ("09:00", "09:10", "09:20", "08:00")]
    content = (
        f"[Clínician A] performed handover at {stamps[0]}; "
        f"recorded at {stamps[1]}; available to [RN B] at {stamps[2]}; "
        f"an unrelated appointment was at {stamps[3]}."
    )
    digest = "sha256:" + sha256(content.encode("utf-8")).hexdigest()
    evidence: list[JsonObject] = []
    for i, stamp in enumerate(stamps):
        start = len(content[: content.index(stamp)].encode("utf-8"))
        evidence.append(
            {
                "id": f"e{i}",
                "case_id": identity,
                "source_id": "s",
                "source_version": 1,
                "source_sha256": digest,
                "coordinate_system": "utf8-byte",
                "start_byte": start,
                "end_byte": start + len(stamp),
                "text": stamp,
            }
        )
    return {
        "case_id": identity,
        "root_family_id": f"family-{identity}",
        "partition": partition,
        "source_case": {
            "case_id": identity,
            "sources": [
                {
                    "id": "s",
                    "version": 1,
                    "case_id": identity,
                    "state": "present",
                    "content": content,
                    "fingerprint": digest,
                }
            ],
            "evidence": evidence,
        },
        "references": [
            {"id": f"q{i}", "field": field, "evidence_ids": [f"e{i}"], "expected": stamps[i]}
            for i, field in enumerate(learning.ROLES[:3])
        ],
    }


def fixture() -> JsonObject:
    return {
        "schema_version": "timeline-comparison-1.0",
        "data_class": "caller-declared-synthetic-only",
        "reference_origin": "separately-authored-visible-development-fixture",
        "harness_fingerprint": "sha256:" + "4" * 64,
        "arms": ["linear", "control"],
        "cases": [
            make_case("train", "train", 1),
            make_case("test", "test", 2),
            make_case("dev", "development", 3),
            make_case("cal", "calibration", 4),
        ],
    }


def inputs(manifest: JsonObject) -> JsonObject:
    return learning.learning_inputs(manifest, expected_fingerprint=fingerprint(manifest))


def case(manifest: JsonObject, identity: str = "test") -> JsonObject:
    return next(row for row in rows(manifest["cases"]) if row["case_id"] == identity)


def candidates(manifest: JsonObject) -> list[JsonObject]:
    return rows(rows(inputs(manifest)["test_views"])[0]["candidates"])


def predictions(manifest: JsonObject) -> list[JsonObject]:
    roles = {
        "09:00:00Z": "event_time",
        "09:10:00Z": "recording_time",
        "09:20:00Z": "availability_time",
    }
    result: list[JsonObject] = []
    for view in rows(inputs(manifest)["test_views"]):
        for candidate in rows(view["candidates"]):
            value = candidate["value"]
            assert isinstance(value, str)
            truth = next((role for suffix, role in roles.items() if value.endswith(suffix)), "none")
            result.append(
                {
                    "case_id": view["case_id"],
                    "candidate_id": candidate["candidate_id"],
                    "scores": {role: 2.0 if role == truth else -1.0 for role in learning.ROLES},
                }
            )
    return result


def run(manifest: JsonObject, supplied: object | None = None, **kwargs: object) -> JsonObject:
    options: dict[str, object] = {
        "expected_fingerprint": fingerprint(manifest),
        "arm_id": "linear",
        "model_fingerprint": MODEL,
        "training_fingerprint": inputs(manifest)["training_fingerprint"],
    }
    options.update(kwargs)
    return learning.timeline_learning_attempts(
        manifest, predictions(manifest) if supplied is None else supplied, **options
    )


def attempt(receipt: JsonObject) -> JsonObject:
    return rows(receipt["attempt_ledger"])[0]


def answer(receipt: JsonObject, field: str) -> JsonObject:
    return next(row for row in rows(attempt(receipt)["predictions"]) if row["field"] == field)


def change_source(case_value: JsonObject, before: str, after: str) -> None:
    source_case = obj(case_value["source_case"])
    source = rows(source_case["sources"])[0]
    original = source["content"]
    assert isinstance(original, str)
    content = original.replace(before, after)
    source["content"] = content
    source["fingerprint"] = "sha256:" + sha256(content.encode("utf-8")).hexdigest()
    for span in rows(source_case["evidence"]):
        text = span["text"]
        assert isinstance(text, str)
        text = text.replace(before, after)
        low = len(content[: content.index(text)].encode("utf-8"))
        span.update(
            text=text,
            source_sha256=source["fingerprint"],
            start_byte=low,
            end_byte=low + len(text.encode("utf-8")),
        )
    for reference in rows(case_value["references"]):
        expected = reference["expected"]
        if isinstance(expected, str):
            reference["expected"] = expected.replace(before, after)


def test_train_only_views_features_and_literal_clock_roles() -> None:
    manifest = fixture()
    original = canonical_bytes(manifest)
    prepared = inputs(manifest)
    training = rows(prepared["training"])
    assert len(training) == 4
    assert {row["case_id"] for row in training} == {"train"}
    assert {row["role"] for row in training} == set(learning.ROLES)
    assert {row["role"]: row["evidence_ids"] for row in training} == {
        "event_time": ["e0"],
        "recording_time": ["e1"],
        "availability_time": ["e2"],
        "none": ["e3"],
    }
    test_views = rows(prepared["test_views"])
    assert [row["case_id"] for row in test_views] == ["test"]
    assert b'"expected"' not in canonical_bytes(test_views)
    assert b'"references"' not in canonical_bytes(test_views)
    assert b'"role"' not in canonical_bytes(test_views)
    assert prepared["feature_policy"] == learning.FEATURE_POLICY
    for candidate in rows(test_views[0]["candidates"]):
        feature = candidate["feature_text"]
        assert isinstance(feature, str)
        assert feature.count("[CLOCK]") == 1
        assert "2026" not in feature
        assert "09:" not in feature
    event = next(row for row in training if row["role"] == "event_time")
    assert str(event["feature_text"]).startswith("[Clínician A] performed handover at [CLOCK]")
    assert canonical_bytes(manifest) == original
    assert inputs(manifest) == prepared
    assert prepared["inputs_fingerprint"] == fingerprint(
        {key: value for key, value in prepared.items() if key != "inputs_fingerprint"}
    )


def test_training_distractors_are_scoped_to_complete_single_event_slots() -> None:
    manifest = fixture()
    training_case = case(manifest, "train")
    fields = rows(training_case["references"])
    fields[0]["expected"] = None
    with pytest.raises(ValueError, match=ERROR):
        inputs(manifest)


@pytest.mark.parametrize(
    "mutation", ["missing", "duplicate", "wrong_value", "shared", "two_ids", "nonclock"]
)
def test_invalid_training_labels_reject(mutation: str) -> None:
    manifest = fixture()
    train_case = case(manifest, "train")
    references = rows(train_case["references"])
    if mutation == "missing":
        train_case["references"] = references[1:]
    elif mutation == "duplicate":
        references[1]["field"] = references[0]["field"]
    elif mutation == "wrong_value":
        references[0]["expected"] = "not its witness"
    elif mutation == "shared":
        references[1]["evidence_ids"] = references[0]["evidence_ids"]
        references[1]["expected"] = references[0]["expected"]
    elif mutation == "two_ids":
        references[0]["evidence_ids"] = ["e0", "e3"]
    else:
        change_source(train_case, "2026-12-01T09:00:00Z", "yesterday")
    with pytest.raises(ValueError, match=ERROR):
        inputs(manifest)


def test_no_train_partition_and_family_leakage_reject() -> None:
    manifest = fixture()
    case(manifest, "train")["partition"] = "development"
    with pytest.raises(ValueError, match=ERROR):
        inputs(manifest)
    manifest = fixture()
    case(manifest)["root_family_id"] = "family-train"
    with pytest.raises(ValueError, match=ERROR):
        inputs(manifest)


def test_score_conversion_preserves_exact_witnesses_and_denominators() -> None:
    manifest = fixture()
    receipt = run(manifest)
    actual = attempt(receipt)
    assert actual["status"] == "completed"
    for i, role in enumerate(learning.ROLES[:3]):
        assert answer(receipt, role)["evidence_ids"] == [f"e{i}"]
        assert answer(receipt, role)["value"] == rows(case(manifest)["references"])[i]["expected"]
    control: JsonObject = {**actual, "arm_id": "control", "status": "abstained", "predictions": []}
    scored = compare_timeline_attempts(
        manifest, [actual, control], expected_fingerprint=fingerprint(manifest)
    )
    linear = obj(obj(scored["scores"])["linear"])
    assert (linear["eligible_known"], linear["correct_known"], linear["attempts"]) == (3, 3, 1)
    assert receipt["model_executed"] is receipt["fitting_verified"] is False
    assert receipt["calibration"] is None
    assert receipt["model_fingerprint"] == MODEL
    assert receipt["training_fingerprint"] == inputs(manifest)["training_fingerprint"]
    assert receipt["supplied_candidate_scores"] == 4
    assert receipt["receipt_fingerprint"] == fingerprint(
        {key: value for key, value in receipt.items() if key != "receipt_fingerprint"}
    )


def test_blind_test_labels_do_not_change_training_features_or_attempts() -> None:
    manifest = fixture()
    before_inputs, before_attempt = inputs(manifest), attempt(run(manifest))
    references = rows(case(manifest)["references"])
    references[0]["expected"] = None
    references[1]["expected"] = "a deliberately false target"
    after_inputs, after_attempt = inputs(manifest), attempt(run(manifest))
    assert before_inputs["training"] == after_inputs["training"]
    assert before_inputs["training_fingerprint"] == after_inputs["training_fingerprint"]
    assert before_inputs["test_views"] == after_inputs["test_views"]
    assert before_attempt == after_attempt
    assert before_inputs["manifest_fingerprint"] != after_inputs["manifest_fingerprint"]


def test_dev_calibration_labels_have_no_training_or_prediction_effect() -> None:
    manifest = fixture()
    before = inputs(manifest)
    for identity in ("dev", "cal"):
        rows(case(manifest, identity)["references"])[0]["expected"] = "changed non-training label"
    after = inputs(manifest)
    assert before["training"] == after["training"]
    assert before["test_views"] == after["test_views"]
    assert before["training_fingerprint"] == after["training_fingerprint"]


@pytest.mark.parametrize(
    "role_scores",
    [
        dict.fromkeys(learning.ROLES, 1.0),
        dict.fromkeys(learning.ROLES, 0),
        dict.fromkeys(learning.ROLES, -1),
        {"event_time": 0, "recording_time": -1, "availability_time": -2, "none": -3},
        {"event_time": 1, "recording_time": -1, "availability_time": -1, "none": 1},
    ],
)
def test_ties_nonpositive_winners_and_none_ties_abstain(role_scores: JsonObject) -> None:
    manifest = fixture()
    supplied = predictions(manifest)
    for row in supplied:
        row["scores"] = role_scores
    assert attempt(run(manifest, supplied))["status"] == "abstained"
    assert attempt(run(manifest, supplied))["predictions"] == []


def test_multiple_candidates_for_one_role_abstain_despite_score_magnitude() -> None:
    manifest = fixture()
    supplied = predictions(manifest)
    for row in supplied:
        row["scores"] = {
            "event_time": 10,
            "recording_time": -1,
            "availability_time": -1,
            "none": -1,
        }
    obj(supplied[0]["scores"])["event_time"] = 999
    assert attempt(run(manifest, supplied))["status"] == "abstained"


def test_duplicate_witnesses_abstain_and_training_duplicates_reject() -> None:
    manifest = fixture()
    source_case = obj(case(manifest)["source_case"])
    evidence = rows(source_case["evidence"])
    source_case["evidence"] = [*evidence, {**evidence[0], "id": "duplicate"}]
    assert len(candidates(manifest)) == 4
    receipt = run(manifest)
    assert answer(receipt, "event_time")["value"] is None
    assert answer(receipt, "recording_time")["value"] is not None
    train_source = obj(case(manifest, "train")["source_case"])
    evidence = rows(train_source["evidence"])
    train_source["evidence"] = [*evidence, {**evidence[0], "id": "duplicate"}]
    with pytest.raises(ValueError, match=ERROR):
        inputs(manifest)


def test_duplicate_queries_and_unsupported_fields_abstain() -> None:
    manifest = fixture()
    references = rows(case(manifest)["references"])
    case(manifest)["references"] = [
        *references,
        {**references[0], "id": "second-event"},
        {"id": "actor", "field": "actor", "evidence_ids": ["e0"], "expected": "[Clinician A]"},
        {"id": "order", "field": "order", "evidence_ids": ["e0"], "expected": "before"},
    ]
    receipt = run(manifest)
    assert answer(receipt, "event_time")["value"] is None
    assert answer(receipt, "actor")["value"] is None
    assert answer(receipt, "order")["value"] is None
    assert answer(receipt, "availability_time")["value"] is not None


@pytest.mark.parametrize(
    "replacement",
    [
        "2026-12-02T09:00:00",
        "2026-13-02T09:00:00Z",
        "unknown",
        "2026-12-02T09:00:00Z or 2026-12-02T10:00:00Z",
        "2026-12-02T09:00:00Z to 2026-12-02T10:00:00Z",
        "x" * 513,
    ],
)
def test_unresolved_nonliteral_or_oversized_clock_witnesses_not_candidates(
    replacement: str,
) -> None:
    manifest = fixture()
    change_source(case(manifest), "2026-12-02T09:00:00Z", replacement)
    # Long text remains a supplied witness, but references are separately bounded.
    if len(replacement) > 256:
        rows(case(manifest)["references"])[0]["expected"] = None
    assert len(candidates(manifest)) == 3
    assert answer(run(manifest), "event_time")["value"] is None


def test_zero_candidate_case_is_retained_as_abstention() -> None:
    manifest = fixture()
    for clock in ("09:00", "09:10", "09:20", "08:00"):
        change_source(case(manifest), f"2026-12-02T{clock}:00Z", f"unresolved {clock}")
    assert candidates(manifest) == []
    receipt = run(manifest, [])
    assert receipt["supplied_candidate_scores"] == 0
    assert len(rows(receipt["attempt_ledger"])) == 1
    assert attempt(receipt)["status"] == "abstained"


@pytest.mark.parametrize(
    "bad", [None, True, "1", float("nan"), float("inf"), -float("inf"), 10**1000, [], {}]
)
def test_nonfinite_and_nonprimitive_score_values_reject(bad: object) -> None:
    manifest = fixture()
    supplied = predictions(manifest)
    obj(supplied[0]["scores"])["event_time"] = bad
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, supplied)


@pytest.mark.parametrize(
    "mutation",
    [
        "missing",
        "duplicate",
        "unknown_case",
        "unknown_candidate",
        "extra_key",
        "missing_role",
        "extra_role",
        "not_rows",
        "too_many",
        "oversized_row",
    ],
)
def test_incomplete_or_unbound_score_ledgers_reject(mutation: str) -> None:
    manifest = fixture()
    supplied: object = predictions(manifest)
    actual = rows(supplied)
    if mutation == "missing":
        supplied = actual[1:]
    elif mutation == "duplicate":
        supplied = [*actual, actual[0]]
    elif mutation == "unknown_case":
        actual[0]["case_id"] = "train"
    elif mutation == "unknown_candidate":
        actual[0]["candidate_id"] = "sha256:" + "f" * 64
    elif mutation == "extra_key":
        actual[0]["answer"] = "hidden"
    elif mutation == "missing_role":
        del obj(actual[0]["scores"])["none"]
    elif mutation == "extra_role":
        obj(actual[0]["scores"])["actor"] = 1.0
    elif mutation == "not_rows":
        supplied = {"scores": actual}
    elif mutation == "oversized_row":
        actual[0].update({str(i): i for i in range(17)})
    else:
        supplied = [actual[0]] * 2_049
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, supplied)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("expected_fingerprint", "sha256:" + "0" * 64),
        ("training_fingerprint", MODEL),
        ("model_fingerprint", "unbound"),
        ("model_fingerprint", None),
        ("arm_id", "absent"),
        ("arm_id", ""),
        ("arm_id", "x" * 129),
    ],
)
def test_external_binding_and_arm_membership_reject(key: str, value: object) -> None:
    with pytest.raises(ValueError, match=ERROR):
        run(fixture(), **{key: value})


def test_original_source_revalidation_prevents_tampered_views() -> None:
    manifest = fixture()
    supplied = predictions(manifest)
    rows(obj(case(manifest)["source_case"])["sources"])[0]["content"] = "tampered"
    with pytest.raises(ValueError, match=ERROR):
        learning.timeline_learning_attempts(
            manifest,
            supplied,
            expected_fingerprint=fingerprint(manifest),
            arm_id="linear",
            model_fingerprint=MODEL,
            training_fingerprint=MODEL,
        )


def test_reordering_preserves_inputs_predictions_and_nonmutation() -> None:
    manifest = fixture()
    before = inputs(manifest)
    score_rows = predictions(manifest)
    original = canonical_bytes([manifest, score_rows])
    received = run(manifest, score_rows)
    assert canonical_bytes([manifest, score_rows]) == original
    assert run(manifest, list(reversed(score_rows))) == received
    manifest["cases"] = list(reversed(rows(manifest["cases"])))
    for value in rows(manifest["cases"]):
        source = obj(value["source_case"])
        source["evidence"] = list(reversed(rows(source["evidence"])))
        value["references"] = list(reversed(rows(value["references"])))
    after = inputs(manifest)
    assert before["training"] == after["training"]
    assert before["training_fingerprint"] == after["training_fingerprint"]
    # The existing comparison view intentionally binds its original evidence order.
    assert candidates(manifest) == rows(rows(before["test_views"])[0]["candidates"])


def test_mutating_returned_inputs_never_mutates_manifest() -> None:
    manifest = fixture()
    frozen = canonical_bytes(manifest)
    returned = inputs(manifest)
    rows(returned["training"])[0]["value"] = "changed"
    rows(rows(returned["test_views"])[0]["candidates"])[0]["feature_text"] = "changed"
    assert canonical_bytes(manifest) == frozen


@given(st.integers(min_value=5, max_value=28))
def test_clock_values_do_not_enter_features(day: int) -> None:
    first = make_case("left", "train", 1)
    second = make_case("right", "test", day)
    manifest = fixture()
    manifest["cases"] = [first, second]
    prepared = inputs(manifest)
    training_features = sorted(str(row["feature_text"]) for row in rows(prepared["training"]))
    test_features = sorted(
        str(row["feature_text"]) for row in rows(rows(prepared["test_views"])[0]["candidates"])
    )
    assert training_features == test_features


def test_masking_uses_actual_utf8_witness_and_clipped_clock_context() -> None:
    manifest = fixture()
    selected = case(manifest)
    prefix = "2020-01-01T01:02:03Z" + "é" * 70 + " current "
    change_source(selected, "[Clínician A] performed handover at ", prefix)
    event = next(row for row in candidates(manifest) if row["evidence_ids"] == ["e0"])
    feature = event["feature_text"]
    assert isinstance(feature, str)
    assert feature.startswith("[OTHER_CLOCK]")
    assert "01:02:03" not in feature
    assert "é" * 70 + " current [CLOCK]" in feature


class _FloatSubclass(float):
    pass


class _ListSubclass(list[object]):
    pass


class _StringSubclass(str):
    __slots__ = ()


def test_custom_builtin_subclasses_reject_without_coercion() -> None:
    manifest = fixture()
    supplied = predictions(manifest)
    obj(supplied[0]["scores"])["event_time"] = _FloatSubclass(1)
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, supplied)
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, _ListSubclass(predictions(manifest)))
    supplied = predictions(manifest)
    supplied[0]["scores"] = {_StringSubclass(role): 1.0 for role in learning.ROLES}
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, supplied)


def test_inputs_accept_nonclock_targets_without_exposing_them_to_training() -> None:
    manifest = fixture()
    train_case = case(manifest, "train")
    train_case["references"] = [
        *rows(train_case["references"]),
        {"id": "actor", "field": "actor", "evidence_ids": ["e0"], "expected": "[Someone]"},
    ]
    assert len(rows(inputs(manifest)["training"])) == 4


def test_distinct_clocks_have_distinct_candidate_ids_even_when_text_repeats() -> None:
    manifest = fixture()
    value = case(manifest)
    source_case = obj(value["source_case"])
    source = rows(source_case["sources"])[0]
    content = source["content"]
    assert isinstance(content, str)
    added = " Copy recorded at 2026-12-02T09:00:00Z."
    source["content"] = content + added
    source["fingerprint"] = "sha256:" + sha256((content + added).encode("utf-8")).hexdigest()
    evidence = rows(source_case["evidence"])
    for span in evidence:
        span["source_sha256"] = source["fingerprint"]
    start = len((content + " Copy recorded at ").encode("utf-8"))
    source_case["evidence"] = [
        *evidence,
        {**evidence[0], "id": "copy", "start_byte": start, "end_byte": start + 20},
    ]
    repeated = [row for row in candidates(manifest) if row["value"] == evidence[0]["text"]]
    assert len(repeated) == 2
    assert repeated[0]["candidate_id"] != repeated[1]["candidate_id"]
    assert repeated[0]["feature_text"] != repeated[1]["feature_text"]
    assert answer(run(manifest), "event_time")["value"] is None


@pytest.mark.parametrize("state", ["failed", "timeout", "invalid"])
def test_mixed_completed_and_failed_cases_retain_complete_denominators(state: str) -> None:
    manifest = fixture()
    manifest["cases"] = [*rows(manifest["cases"]), make_case("test-other", "test", 5)]
    supplied = [row for row in predictions(manifest) if row["case_id"] != "test-other"]
    failures = [{"case_id": "test-other", "status": state}]
    receipt = run(manifest, supplied, failures=failures)
    attempts = rows(receipt["attempt_ledger"])
    assert [row["status"] for row in attempts] == ["completed", state]
    assert attempts[1]["predictions"] == []
    assert receipt["declared_failures"] == failures
    assert receipt["failures_fingerprint"] == fingerprint(failures)
    controls: list[JsonObject] = [
        {**row, "arm_id": "control", "status": "abstained", "predictions": []} for row in attempts
    ]
    scored = compare_timeline_attempts(
        manifest, [*attempts, *controls], expected_fingerprint=fingerprint(manifest)
    )
    actual = obj(obj(scored["scores"])["linear"])
    assert actual["eligible_known"] == 6
    assert actual["correct_known"] == 3
    assert actual["attempts"] == 2
    assert obj(actual["states"])[state] == 1


def test_whole_arm_failure_requires_no_fabricated_candidate_scores() -> None:
    manifest = fixture()
    receipt = run(manifest, [], failures=[{"case_id": "test", "status": "timeout"}])
    assert receipt["supplied_candidate_scores"] == 0
    assert attempt(receipt)["status"] == "timeout"
    assert attempt(receipt)["predictions"] == []


@pytest.mark.parametrize(
    "failure_records",
    [
        [{"case_id": "test", "status": "failed"}, {"case_id": "test", "status": "failed"}],
        [{"case_id": "test", "status": "failed"}, {"case_id": "test", "status": "timeout"}],
        [{"case_id": "train", "status": "failed"}],
        [{"case_id": "missing", "status": "timeout"}],
        [{"case_id": "test", "status": "completed"}],
        [{"case_id": "test", "status": "abstained"}],
        [{"case_id": "test", "status": True}],
        [{"case_id": "test", "status": "invalid", "scores": []}],
        [{"case_id": "test"}],
        {"case_id": "test", "status": "failed"},
    ],
)
def test_invalid_or_duplicate_failure_declarations_reject(failure_records: object) -> None:
    with pytest.raises(ValueError, match=ERROR):
        run(fixture(), [], failures=failure_records)


def test_failed_cases_cannot_carry_scores_or_hide_missing_successful_scores() -> None:
    manifest = fixture()
    failures = [{"case_id": "test", "status": "failed"}]
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, predictions(manifest), failures=failures)
    manifest["cases"] = [*rows(manifest["cases"]), make_case("test-other", "test", 5)]
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, [], failures=failures)


def test_failure_order_and_empty_default_are_stable() -> None:
    manifest = fixture()
    assert run(manifest) == run(manifest, failures=[])
    manifest["cases"] = [*rows(manifest["cases"]), make_case("test-other", "test", 5)]
    failures = [
        {"case_id": "test", "status": "failed"},
        {"case_id": "test-other", "status": "invalid"},
    ]
    original = canonical_bytes(failures)
    assert run(manifest, [], failures=failures) == run(
        manifest, [], failures=list(reversed(failures))
    )
    assert canonical_bytes(failures) == original
