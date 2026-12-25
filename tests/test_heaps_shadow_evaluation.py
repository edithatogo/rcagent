"""Synthetic HEAPS shadow metrics retain failures and unknown assessments."""

from __future__ import annotations

import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.heaps_shadow_evaluation import evaluate_shadow, main
from tools.heaps_validation import json_bytes, obj, raw_hash, rows
from tools.json_shapes import JsonObject

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/heaps-shadow"


def _inputs() -> tuple[JsonObject, JsonObject]:
    return (
        obj(json.loads((FIXTURES / "plan.json").read_bytes())),
        obj(json.loads((FIXTURES / "observations.json").read_bytes())),
    )


def _run(plan: JsonObject, observations: JsonObject) -> JsonObject:
    encoded = json_bytes(plan)
    return evaluate_shadow(
        encoded,
        json_bytes({**observations, "plan_sha256": raw_hash(encoded)}),
        expected_plan_sha256=raw_hash(encoded),
    )


def test_counts_keep_all_attempts_and_missingness() -> None:
    plan, observations = _inputs()
    result = _run(plan, observations)
    assert result["planned_slots"] == 4
    assert result["case_families"] == 1
    assert result["attempt_states"] == {"completed": 2, "failed": 1, "abstained": 0, "not_run": 1}
    assert result["clinical_acceptance"] == "not_established"
    assert result["local_conformity"] == "unverified"
    assert result["measurement_scope"] == "supplied_synthetic_assessments_not_verified_source_truth"
    assisted = obj(obj(result["conditions"])["assisted"])
    assert assisted["material_items"] == {
        "expected": 4,
        "retained": 1,
        "omitted": 1,
        "uncertain": 0,
        "unassessed": 2,
    }
    assert assisted["claims"] == {"supported": 1, "unsupported": 1, "uncertain": 1}
    assert assisted["concerns"] == {
        "expected": 2,
        "faithful": 0,
        "distorted": 1,
        "omitted": 0,
        "uncertain": 0,
        "unassessed": 1,
    }
    assert obj(assisted["rates"])["material_omission"] == {
        "numerator": 1,
        "denominator": 2,
        "value": 0.5,
    }
    assert obj(assisted["rates"])["unsupported_claims"] == {
        "numerator": 1,
        "denominator": 2,
        "value": 0.5,
    }
    assert obj(assisted["escalations"])["missed"] == 1
    assert obj(assisted["escalations"])["false_alerts"] == 1
    assert obj(assisted["escalations"])["unassessed_required"] == 1
    assert obj(assisted["rates"])["required_escalation_reliability"] == {
        "numerator": 0,
        "denominator": 2,
        "value": 0.0,
    }
    reference = obj(obj(result["conditions"])["reference"])
    assert obj(reference["effort"])["workload_seconds"] == {
        "total": 205.0,
        "measured_slots": 2,
        "missing_slots": 0,
    }
    assert obj(assisted["effort"])["correction_seconds"] == {
        "total": 60.0,
        "measured_slots": 1,
        "missing_slots": 1,
    }


def test_action_completion_does_not_prove_observations_or_effectiveness() -> None:
    plan, observations = _inputs()
    result = _run(plan, observations)
    actions = obj(obj(obj(result["conditions"])["reference"])["actions"])
    assert actions["expected"] == 2
    assert actions["unassessed"] == 1
    assert actions["implementation"] == {"completed": 1, "not_completed": 0, "unknown": 0}
    assert actions["outcome_observation"] == {"observed": 0, "not_observed": 0, "unknown": 1}
    assert actions["balancing_observation"] == {"observed": 0, "not_observed": 0, "unknown": 1}
    assert actions["effectiveness"] == {"demonstrated": 0, "not_demonstrated": 0, "unknown": 1}


def test_oversized_integer_effort_rejects_with_bounded_diagnostic() -> None:
    plan, observations = _inputs()
    rows(observations["attempts"])[0]["review_seconds"] = 10**400
    with pytest.raises(ValueError, match="shadow: effort"):
        _run(plan, observations)


def test_empty_attempts_leave_expected_denominators_and_null_rates() -> None:
    plan, observations = _inputs()
    observations["attempts"] = []
    result = _run(plan, observations)
    assert result["attempt_states"] == {"completed": 0, "failed": 0, "abstained": 0, "not_run": 4}
    condition = obj(obj(result["conditions"])["reference"])
    assert obj(condition["material_items"])["unassessed"] == 4
    assert obj(condition["rates"])["unsupported_claims"] == {
        "numerator": 0,
        "denominator": 0,
        "value": None,
    }
    assert obj(condition["effort"])["workload_seconds"] == {
        "total": None,
        "measured_slots": 0,
        "missing_slots": 2,
    }


@pytest.mark.parametrize("kind", ["plan", "observations", "expected_hash"])
def test_changed_plan_or_wrong_frozen_identity_rejects(kind: str) -> None:
    plan, observations = _inputs()
    encoded = json_bytes(plan)
    frozen = raw_hash(encoded)
    observations["plan_sha256"] = frozen
    if kind == "plan":
        plan["conditions"] = ["replacement"]
        encoded = json_bytes(plan)
    elif kind == "observations":
        observations["plan_sha256"] = "0" * 64
    else:
        frozen = "0" * 64
    with pytest.raises(ValueError, match="frozen plan identity"):
        evaluate_shadow(encoded, json_bytes(observations), expected_plan_sha256=frozen)


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate",
        "unplanned",
        "missing_item",
        "unknown_item",
        "non_synthetic",
        "positive_authority",
        "fake_family",
        "bool_seconds",
        "negative_seconds",
        "nonfinite_seconds",
        "correction_exceeds_review",
        "completed_without_packet",
        "failed_with_scores",
        "missing_observation_basis",
        "unsupported_effectiveness",
    ],
)
def test_invalid_assessments_reject(fault: str) -> None:
    plan, observations = _inputs()
    attempts = rows(observations["attempts"])
    attempt = attempts[0]
    assessment = obj(attempt["assessment"])
    if fault == "duplicate":
        observations["attempts"] = [*attempts, deepcopy(attempt)]
    elif fault == "unplanned":
        attempt["case_id"] = "invented-case"
    elif fault == "missing_item":
        assessment["material_items"] = []
    elif fault == "unknown_item":
        rows(assessment["concerns"])[0]["id"] = "invented-concern"
    elif fault == "non_synthetic":
        observations["data_class"] = "clinical"
    elif fault == "positive_authority":
        observations["clinical_acceptance"] = "approved"
    elif fault == "fake_family":
        rows(plan["cases"])[1]["family_id"] = "independent-family"
    elif fault == "bool_seconds":
        attempt["review_seconds"] = True
    elif fault == "negative_seconds":
        attempt["review_seconds"] = -1
    elif fault == "nonfinite_seconds":
        attempt["review_seconds"] = float("inf")
        with pytest.raises(ValueError, match=r"nonfinite|finite-number"):
            evaluate_shadow(
                json_bytes(plan),
                json.dumps(observations).encode(),
                expected_plan_sha256=raw_hash(json_bytes(plan)),
            )
        return
    elif fault == "correction_exceeds_review":
        attempt["correction_seconds"] = 121
    elif fault == "completed_without_packet":
        attempt["packet_manifest_sha256"] = None
    elif fault == "failed_with_scores":
        attempt["state"] = "failed"
    elif fault == "missing_observation_basis":
        rows(assessment["actions"])[0]["outcome_observation"] = "observed"
    else:
        rows(assessment["actions"])[0]["effectiveness"] = "demonstrated"
    with pytest.raises(ValueError, match="shadow"):
        _run(plan, observations)


@given(st.permutations([0, 1, 2]))
def test_attempt_order_does_not_change_metrics(order: list[int]) -> None:
    plan, observations = _inputs()
    expected = _run(plan, observations)
    attempts = rows(observations["attempts"])
    observations["attempts"] = [attempts[index] for index in order]
    actual = _run(plan, observations)
    del expected["observations_sha256"], actual["observations_sha256"]
    assert actual == expected


def test_cli_replays_api_and_rejects_bad_binding_without_input_mutation() -> None:
    plan = (FIXTURES / "plan.json").read_bytes()
    observations = (FIXTURES / "observations.json").read_bytes()
    expected = evaluate_shadow(plan, observations, expected_plan_sha256=raw_hash(plan))
    command = [
        sys.executable,
        "-m",
        "tools.heaps_shadow_evaluation",
        "--plan",
        str(FIXTURES / "plan.json"),
        "--observations",
        str(FIXTURES / "observations.json"),
        "--plan-sha256",
        raw_hash(plan),
    ]
    completed = subprocess.run(command, check=False, capture_output=True, cwd=ROOT)
    assert completed.returncode == 0, completed.stderr
    assert obj(json.loads(completed.stdout)) == expected
    rejected = subprocess.run([*command[:-1], "0" * 64], check=False, capture_output=True, cwd=ROOT)
    assert rejected.returncode == 2
    assert "frozen plan identity" in rejected.stderr.decode()
    assert (FIXTURES / "plan.json").read_bytes() == plan
    assert (FIXTURES / "observations.json").read_bytes() == observations


@pytest.mark.parametrize(
    "missing", ["implementation", "outcome_observation", "balancing_observation"]
)
def test_declared_effectiveness_needs_separate_observations(missing: str) -> None:
    plan, observations = _inputs()
    action = rows(obj(rows(observations["attempts"])[0]["assessment"])["actions"])[0]
    action.update(
        effectiveness="demonstrated",
        effectiveness_refs=["synthetic-effect-review"],
        outcome_observation="observed",
        outcome_refs=["synthetic-outcome"],
        balancing_observation="observed",
        balancing_refs=["synthetic-balancing"],
    )
    action[missing] = "unknown"
    with pytest.raises(ValueError, match="effectiveness cannot follow completion"):
        _run(plan, observations)


def test_supplied_positive_effectiveness_stays_a_separate_unverified_judgement() -> None:
    plan, observations = _inputs()
    action = rows(obj(rows(observations["attempts"])[0]["assessment"])["actions"])[0]
    action.update(
        effectiveness="demonstrated",
        effectiveness_refs=["synthetic-effect-review"],
        outcome_observation="observed",
        outcome_refs=["synthetic-outcome"],
        balancing_observation="observed",
        balancing_refs=["synthetic-balancing"],
    )
    result = _run(plan, observations)
    actions = obj(obj(obj(result["conditions"])["reference"])["actions"])
    assert obj(actions["effectiveness"])["demonstrated"] == 1
    assert obj(actions["process_observation"])["unknown"] == 1
    assert result["clinical_acceptance"] == "not_established"
    assert result["reviewer_observation_verification"] == "not_established"


def test_cli_emits_counts_and_content_free_admission_errors(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    plan_bytes = (FIXTURES / "plan.json").read_bytes()
    arguments = [
        "--plan",
        str(FIXTURES / "plan.json"),
        "--observations",
        str(FIXTURES / "observations.json"),
        "--plan-sha256",
        raw_hash(plan_bytes),
    ]
    assert main(arguments) == 0
    assert obj(json.loads(capsys.readouterr().out))["planned_slots"] == 4
    assert main([*arguments[:-1], "0" * 64]) == 2
    assert "frozen plan identity" in capsys.readouterr().err
    assert main(["--plan", str(tmp_path / "missing.json"), *arguments[2:]]) == 2
    assert "regular files" in capsys.readouterr().err


def test_uncertain_assessments_and_abstained_work_keep_their_denominators() -> None:
    plan, observations = _inputs()
    attempts = rows(observations["attempts"])
    for attempt in attempts[:2]:
        assessment = obj(attempt["assessment"])
        for field in ("material_items", "claims", "concerns", "escalations"):
            for item in rows(assessment[field]):
                item["judgement"] = "uncertain"
    attempts[2]["state"] = "abstained"
    result = _run(plan, observations)
    assert obj(result["attempt_states"])["abstained"] == 1
    reference = obj(obj(result["conditions"])["reference"])
    assert reference["material_items"] == {
        "expected": 4,
        "retained": 0,
        "omitted": 0,
        "uncertain": 2,
        "unassessed": 2,
    }
    assert obj(obj(reference["rates"])["material_omission"])["value"] is None
    assert obj(reference["escalations"])["uncertain_required"] == 1
    assert obj(reference["escalations"])["unassessed_required"] == 1
    assert obj(obj(reference["effort"])["workload_seconds"])["total"] == 205.0


@pytest.mark.parametrize(
    "fault",
    [
        "malformed_conditions",
        "duplicate_conditions",
        "wrong_origin",
        "zero_conditions",
        "no_cases",
        "duplicate_case",
        "bad_case_digest",
        "invalid_requirement",
        "invalid_identifier",
        "unknown_assessment_state",
        "duplicate_item",
        "missing_action",
        "fractional_correction_count",
        "completed_with_reason",
        "unrun_with_work",
    ],
)
def test_frozen_design_and_assessment_boundaries_reject(fault: str) -> None:
    plan, observations = _inputs()
    case = rows(plan["cases"])[0]
    attempt = rows(observations["attempts"])[0]
    assessment = obj(attempt["assessment"])
    if fault == "malformed_conditions":
        plan["conditions"] = "reference"
    elif fault == "duplicate_conditions":
        plan["conditions"] = ["reference", "reference"]
    elif fault == "wrong_origin":
        plan["reference_origin"] = "unreviewed"
    elif fault == "zero_conditions":
        plan["conditions"] = []
    elif fault == "no_cases":
        plan["cases"] = []
    elif fault == "duplicate_case":
        plan["cases"] = [case, deepcopy(case)]
    elif fault == "bad_case_digest":
        case["case_sha256"] = "not-a-digest"
    elif fault == "invalid_requirement":
        rows(case["escalations"])[0]["required"] = 1
    elif fault == "invalid_identifier":
        case["id"] = ""
    elif fault == "unknown_assessment_state":
        rows(assessment["concerns"])[0]["judgement"] = "assumed"
    elif fault == "duplicate_item":
        item = rows(assessment["material_items"])[0]
        assessment["material_items"] = [item, deepcopy(item)]
    elif fault == "missing_action":
        assessment["actions"] = []
    elif fault == "fractional_correction_count":
        attempt["correction_count"] = 0.5
    elif fault == "completed_with_reason":
        attempt["reason"] = "synthetic-failure"
    else:
        rows(observations["attempts"])[2]["state"] = "not_run"
    with pytest.raises(ValueError, match="shadow"):
        _run(plan, observations)
