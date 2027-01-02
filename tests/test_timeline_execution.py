"""Execute fixed rules against separately frozen literal development references."""

from __future__ import annotations

import json
import platform
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from tools import timeline_execution as execution
from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

FIXTURE = Path(__file__).parent / "fixtures/timeline-execution.json"
FROZEN_SHA256 = "22f6e4b1342d4ca6e62de9ba58736bd824044b9bd2efca17a37661ae6dc12909"
ERROR = "invalid or inadmissible timeline execution"


def obj(value: object) -> JsonObject:
    return require_object(value, context="execution test object")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(item) for item in value]


def fixture() -> tuple[JsonObject, str, JsonObject]:
    payload = obj(json.loads(FIXTURE.read_text(encoding="utf-8")))
    frozen = payload["expected_fingerprint"]
    assert isinstance(frozen, str)
    return obj(payload["manifest"]), frozen, obj(payload["expected"])


def run(manifest: JsonObject, frozen: str | None = None) -> JsonObject:
    return execution.execute_timeline_baselines(
        manifest, expected_fingerprint=frozen if frozen is not None else fingerprint(manifest)
    )


def case(manifest: JsonObject, identity: str = "explicit-clocks") -> JsonObject:
    return next(row for row in rows(manifest["cases"]) if row["case_id"] == identity)


def score(result: JsonObject, arm: str = "linkage-rules-v1") -> JsonObject:
    return obj(obj(obj(result["comparison"])["scores"])[arm])


def attempt(result: JsonObject, identity: str) -> JsonObject:
    return next(
        row
        for row in rows(result["attempt_ledger"])
        if row["case_id"] == identity and row["arm_id"] == "linkage-rules-v1"
    )


def prediction(result: JsonObject, identity: str, field: str) -> JsonObject:
    return next(
        row for row in rows(attempt(result, identity)["predictions"]) if row["field"] == field
    )


def test_literal_fixture_and_execution_contract_are_frozen() -> None:
    assert sha256(FIXTURE.read_bytes()).hexdigest() == FROZEN_SHA256
    payload = obj(json.loads(FIXTURE.read_text(encoding="utf-8")))
    manifest, frozen, expected = fixture()
    assert fingerprint(manifest) == frozen
    assert fingerprint(obj(payload["design"])["profile"]) == execution.HARNESS_FINGERPRINT
    assert len(rows(manifest["cases"])) == expected["all_cases"] == 17
    assert manifest["arms"] == list(execution.ARMS)


def test_actual_rules_complete_attempts_and_literal_metrics() -> None:
    manifest, frozen, expected = fixture()
    original = canonical_bytes(manifest)
    result = run(manifest, frozen)
    assert canonical_bytes(manifest) == original
    assert run(manifest, frozen) == result
    comparison = obj(result["comparison"])
    assert comparison["test_cases"] == expected["test_cases"] == 14
    assert comparison["declared_test_families"] == expected["test_families"] == 13
    assert comparison["attempts"] == expected["attempts"] == 28
    rules, control = score(result), score(result, "abstain-control-v1")
    for arm in (rules, control):
        assert arm["eligible_known"] == expected["known_per_arm"] == 44
        assert arm["unknown_targets"] == expected["unknown_per_arm"] == 40
        assert arm["unknown_overclaims"] == 0
    assert rules["correct_known"] == expected["rules_correct"] == 39
    assert rules["answered_known"] == expected["rules_answered"] == 39
    assert rules["states"] == expected["rules_states"]
    assert rules["accuracy_full_denominator"] == pytest.approx(39 / 44)
    assert control["states"] == expected["control_states"]
    assert (control["correct_known"], control["answered_known"]) == (0, 0)
    assert control["accuracy_answered_only"] is None
    assert len(rows(result["executions"])) == 28
    assert all(row["invoked"] is True for row in rows(result["executions"]))
    assert result["model_executed"] is result["llm_executed"] is False
    assert result["resource_measurements"] is None
    assert comparison["confidence_intervals"] is None
    assert result["receipt_fingerprint"] == fingerprint(
        {key: value for key, value in result.items() if key != "receipt_fingerprint"}
    )


def test_known_omissions_and_real_parser_failure_remain_eligible() -> None:
    manifest, frozen, expected = fixture()
    result = run(manifest, frozen)
    for identity, known in obj(expected["known_omissions"]).items():
        row = next(
            row
            for row in rows(obj(result["comparison"])["case_scores"])
            if row["case_id"] == identity and row["arm_id"] == "linkage-rules-v1"
        )
        assert row["eligible_known"] == known
        assert row["correct_known"] == row["answered_known"] == 0
    failure = next(
        row
        for row in rows(result["executions"])
        if row["case_id"] == "parser-resource-failure" and row["arm_id"] == "linkage-rules-v1"
    )
    assert failure["failure"] == "bounded_producer_rejection"
    assert failure["output_fingerprint"] is None
    assert attempt(result, "parser-resource-failure")["status"] == "failed"


def test_literal_clocks_roles_and_assertions_are_not_conflated() -> None:
    manifest, frozen, _ = fixture()
    result = run(manifest, frozen)
    for identity in ("explicit-clocks", "offset-clocks", "negated", "planned", "uncertain"):
        expected = {row["field"]: row for row in rows(case(manifest, identity)["references"])}
        for actual in rows(attempt(result, identity)["predictions"]):
            reference = expected[actual["field"]]
            assert actual["value"] == reference["expected"]
            if actual["value"] is not None:
                assert actual["evidence_ids"] == reference["evidence_ids"]
    assert prediction(result, "offset-clocks", "event_time")["value"] == "2026-12-02T09:00:00+10:00"
    assert prediction(result, "missing-event-clock", "event_time")["value"] is None
    assert (
        prediction(result, "missing-event-clock", "recording_time")["value"]
        == "2026-12-02T12:20:00Z"
    )
    for identity in ("clock-alternatives", "unknown-zone", "invalid-date"):
        assert prediction(result, identity, "event_time")["value"] is None
    assert prediction(result, "recipient-ambiguity", "availability_time")["value"] is None
    assert prediction(result, "unicode-clause", "actor")["value"] == "[Clínician Ñ]"


def test_reference_labels_never_reach_or_change_execution(monkeypatch: pytest.MonkeyPatch) -> None:
    manifest, frozen, _ = fixture()
    inputs: list[JsonObject] = []
    producer = execution.link_narrative

    def observe(value: object) -> JsonObject:
        inputs.append(deepcopy(obj(value)))
        return producer(value)

    monkeypatch.setattr(execution, "link_narrative", observe)
    original = run(manifest, frozen)
    assert len(inputs) == 14
    assert all(set(value) == {"case_id", "permitted_view", "sources"} for value in inputs)
    assert not any("excluded" in str(value["case_id"]) for value in inputs)
    assert b'"references"' not in canonical_bytes(inputs)
    assert b'"expected"' not in canonical_bytes(inputs)
    rows(case(manifest)["references"])[0]["expected"] = "[A deliberately wrong reference]"
    changed = run(manifest)
    assert inputs[:14] == inputs[14:]
    assert original["attempt_ledger"] == changed["attempt_ledger"]
    assert original["executions"] == changed["executions"]
    assert score(changed)["correct_known"] == 38


def test_actual_producer_failure_cannot_be_replaced_by_fixture_stubs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest, frozen, _ = fixture()
    calls: list[str] = []

    def fail(value: object) -> JsonObject:
        calls.append(str(obj(value)["case_id"]))
        raise ValueError("controlled producer failure")

    monkeypatch.setattr(execution, "link_narrative", fail)
    result = run(manifest, frozen)
    assert len(calls) == 14
    assert score(result)["correct_known"] == score(result)["answered_known"] == 0
    assert score(result)["eligible_known"] == 44
    assert obj(score(result)["states"])["failed"] == 14
    assert obj(result["comparison"])["attempts"] == 28


@pytest.mark.parametrize("mutation", ["case", "actor", "annotations", "span_bool", "span_nan"])
def test_invalid_producer_output_remains_an_attempt(
    monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    manifest, frozen, _ = fixture()
    producer = execution.link_narrative

    def damage(value: object) -> JsonObject:
        result = producer(value)
        if obj(value)["case_id"] != "explicit-clocks":
            return result
        annotation = rows(result["annotations"])[0]
        if mutation == "case":
            result["case_id"] = "foreign-case"
        elif mutation == "actor":
            annotation["actor"] = "[Wrong actor]"
        elif mutation == "annotations":
            result["annotations"] = "not an array"
        elif mutation == "span_bool":
            obj(annotation["actor_evidence"])["source_version"] = True
        else:
            obj(annotation["actor_evidence"])["start_byte"] = float("nan")
        return result

    monkeypatch.setattr(execution, "link_narrative", damage)
    result = run(manifest, frozen)
    assert attempt(result, "explicit-clocks")["status"] == "invalid"
    assert obj(score(result)["states"])["invalid"] == 1
    assert score(result)["correct_known"] == 34
    assert score(result)["eligible_known"] == 44
    assert obj(result["comparison"])["attempts"] == 28


def test_swapped_clock_roles_lose_credit(monkeypatch: pytest.MonkeyPatch) -> None:
    manifest, frozen, _ = fixture()
    producer = execution.link_narrative

    def swap(value: object) -> JsonObject:
        result = producer(value)
        if obj(value)["case_id"] == "explicit-clocks":
            clocks = rows(rows(result["annotations"])[0]["clock_links"])
            clocks[0]["kind"], clocks[1]["kind"] = clocks[1]["kind"], clocks[0]["kind"]
        return result

    monkeypatch.setattr(execution, "link_narrative", swap)
    result = run(manifest, frozen)
    assert score(result)["answered_known"] == 39
    assert score(result)["correct_known"] == 37


@pytest.mark.parametrize("mutation", ["duplicate", "missing", "wrong_source"])
def test_exact_source_witness_is_required_without_arbitrary_selection(
    monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    manifest, frozen, _ = fixture()
    if mutation == "wrong_source":
        producer = execution.link_narrative

        def alter(value: object) -> JsonObject:
            result = producer(value)
            if obj(value)["case_id"] == "explicit-clocks":
                obj(rows(result["annotations"])[0]["actor_evidence"])["source_id"] = "foreign"
            return result

        monkeypatch.setattr(execution, "link_narrative", alter)
    else:
        source = obj(case(manifest)["source_case"])
        evidence = rows(source["evidence"])
        if mutation == "duplicate":
            source["evidence"] = [*evidence, {**evidence[0], "id": "second-exact-witness"}]
        else:
            source["evidence"] = evidence[1:]
            rows(case(manifest)["references"])[0]["evidence_ids"] = [evidence[1]["id"]]
        frozen = fingerprint(manifest)
    result = run(manifest, frozen)
    assert prediction(result, "explicit-clocks", "actor")["value"] is None
    assert prediction(result, "explicit-clocks", "actor")["evidence_ids"] == []
    assert score(result)["correct_known"] == score(result)["answered_known"] == 38
    assert score(result)["eligible_known"] == 44


def test_multiple_target_slots_for_one_field_do_not_receive_an_arbitrary_match() -> None:
    manifest, _, _ = fixture()
    selected = case(manifest)
    references = rows(selected["references"])
    selected["references"] = [*references, {**references[0], "id": "other-actor-question"}]
    result = run(manifest)
    actor_predictions = [
        row
        for row in rows(attempt(result, "explicit-clocks")["predictions"])
        if row["field"] == "actor"
    ]
    assert len(actor_predictions) == 2
    assert all(row["value"] is None for row in actor_predictions)
    assert score(result)["eligible_known"] == 45
    assert score(result)["correct_known"] == 38


def test_unsupported_extra_source_line_cannot_be_silently_discarded() -> None:
    manifest, _, _ = fixture()
    source_case = obj(case(manifest)["source_case"])
    source = rows(source_case["sources"])[0]
    content = source["content"]
    assert isinstance(content, str)
    content += '\n[Other actor] completed "another event" at 2026-12-02T09:40:00Z.'
    digest = "sha256:" + sha256(content.encode()).hexdigest()
    source.update(content=content, fingerprint=digest)
    for span in rows(source_case["evidence"]):
        span["source_sha256"] = digest
    result = run(manifest)
    assert attempt(result, "explicit-clocks")["status"] == "abstained"
    assert score(result)["eligible_known"] == 44
    assert score(result)["correct_known"] == 34


@settings(deadline=200)
@example(prefix="78djb76\xe97bjd\xe9")
@given(st.text(alphabet="abcdefghij0123456789é", min_size=1, max_size=24))
def test_evidence_and_query_ids_are_opaque(prefix: str) -> None:
    manifest, frozen, _ = fixture()
    original = run(manifest, frozen)
    for selected in rows(manifest["cases"]):
        source = obj(selected["source_case"])
        evidence = rows(source["evidence"])
        replacements = {str(row["id"]): f"{prefix}-{index}" for index, row in enumerate(evidence)}
        for row in evidence:
            row["id"] = replacements[str(row["id"])]
        for index, reference in enumerate(rows(selected["references"])):
            reference["id"] = f"opaque-{prefix}-{index}"
            anchors = reference["evidence_ids"]
            assert is_array(anchors)
            reference["evidence_ids"] = [replacements[str(anchor)] for anchor in anchors]
        source["evidence"] = list(reversed(evidence))
    changed = run(manifest)
    assert obj(original["comparison"])["scores"] == obj(changed["comparison"])["scores"]
    assert obj(original["comparison"])["case_scores"] == obj(changed["comparison"])["case_scores"]


def test_case_query_and_arm_order_does_not_change_execution() -> None:
    manifest, frozen, _ = fixture()
    original = run(manifest, frozen)
    manifest["cases"] = list(reversed(rows(manifest["cases"])))
    manifest["arms"] = list(reversed(execution.ARMS))
    for selected in rows(manifest["cases"]):
        selected["references"] = list(reversed(rows(selected["references"])))
    changed = run(manifest)
    assert original["attempt_ledger"] == changed["attempt_ledger"]
    assert original["executions"] == changed["executions"]


@pytest.mark.parametrize(
    "mutation", ["source_hash", "byte_span", "harness", "arm", "freeze", "extra"]
)
def test_unbound_or_wrong_execution_profile_rejects_before_producer(
    monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    manifest, frozen, _ = fixture()
    calls: list[object] = []

    def forbidden(value: object) -> JsonObject:
        calls.append(value)
        return {}

    monkeypatch.setattr(execution, "link_narrative", forbidden)
    if mutation == "source_hash":
        rows(obj(case(manifest)["source_case"])["sources"])[0]["fingerprint"] = "sha256:" + "0" * 64
    elif mutation == "byte_span":
        rows(obj(case(manifest)["source_case"])["evidence"])[0]["start_byte"] = 1
    elif mutation == "harness":
        manifest["harness_fingerprint"] = "sha256:" + "0" * 64
        frozen = fingerprint(manifest)
    elif mutation == "arm":
        manifest["arms"] = ["abstain-control-v1", "pretend-classical-model"]
        frozen = fingerprint(manifest)
    elif mutation == "freeze":
        frozen = "sha256:" + "0" * 64
    else:
        manifest["run_callback"] = "not permitted"
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, frozen)
    assert calls == []


class DeceptiveString(str):
    __slots__ = ()

    def __eq__(self, _other: object) -> bool:
        return True

    __hash__ = str.__hash__


def test_raw_python_equality_override_is_rejected() -> None:
    manifest, frozen, _ = fixture()
    manifest["harness_fingerprint"] = DeceptiveString("forged")
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, frozen)


def test_missing_software_snapshot_stops_before_execution(monkeypatch: pytest.MonkeyPatch) -> None:
    manifest, frozen, _ = fixture()

    def unavailable(_path: Path) -> bytes:
        raise OSError("unavailable local source snapshot")

    monkeypatch.setattr(Path, "read_bytes", unavailable)
    with pytest.raises(ValueError, match=ERROR):
        run(manifest, frozen)


def test_software_identity_matches_observed_files_without_resource_claims() -> None:
    manifest, frozen, _ = fixture()
    result = run(manifest, frozen)
    software = obj(result["software"])
    root = FIXTURE.parents[2]
    assert software["dependency_lock_sha256"] == sha256((root / "uv.lock").read_bytes()).hexdigest()
    files = obj(software["source_file_sha256"])
    assert len(files) == 8
    assert all(
        value == sha256((root / name).read_bytes()).hexdigest() for name, value in files.items()
    )
    assert obj(software["runtime"])["python"] == platform.python_version()
    assert result["resource_measurements"] is None
