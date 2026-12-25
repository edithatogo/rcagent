"""Synthetic controls for advisory composition; no clinical support labels."""

from __future__ import annotations

import copy
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest

from tests.test_decision_model_contract_matrix import (
    choice_decision,
    decision_payload,
    sample_decision,
    score_decision,
    typed_decision,
)
from tools import decision_model_contracts as dm
from tools.decision_comparison import DecisionAttempt, compare_decisions, eligible_routes
from tools.evidence_core import fingerprint
from tools.json_shapes import object_rows, require_object
from tools.rust_decision_gate import RustGate


def attempt(
    method: str = "rules", probability: float = 0.9
) -> tuple[DecisionAttempt, dm.ContractContext]:
    request, result, capability, context = sample_decision()
    answer = object_rows(result["answers"])[0]
    require_object(answer["output"], context="fixture")["p_yes"] = probability
    return (
        DecisionAttempt(method, "model-family", "source-family", request, result, capability),
        context,
    )


def test_agreement_retains_duplicate_lineage_without_corroboration() -> None:
    first, context = attempt()
    second, _ = attempt("critic")
    original = copy.deepcopy(first.result)
    result = compare_decisions([first, second], context, expected_methods=("rules", "critic"))
    assert result["disposition"] == "candidate_for_review"
    assert result["distinct_source_families"] == 1
    assert result["distinct_method_families"] == 1
    assert result["question_states"] == {"q-severe": "agreement"}
    assert result["independent_corroboration_claimed"] is False
    assert result["authorises_action"] is False
    assert first.result == original


def test_opposing_results_escalate_without_majority_vote() -> None:
    first, context = attempt()
    second, _ = attempt("critic", 0.1)
    third, _ = attempt("repeat")
    result = compare_decisions(
        [first, second, third], context, expected_methods=("rules", "critic", "repeat")
    )
    assert result["question_states"] == {"q-severe": "conflict"}
    assert result["disposition"] == "escalate"


def test_missing_and_tied_results_remain_unknown() -> None:
    first, context = attempt(probability=0.5)
    second, _ = attempt("critic")
    result = compare_decisions(
        [first, replace(second, result=None)], context, expected_methods=("rules", "critic")
    )
    assert (result["planned"], result["valid"], result["missing"]) == (2, 1, 1)
    assert result["question_states"] == {"q-severe": "unknown"}
    assert result["disposition"] == "abstain"


@pytest.mark.parametrize("methods", [("rules", "critic"), ("other",), (), ("rules", "rules")])
def test_omitted_reordered_or_duplicate_methods_fail(methods: tuple[str, ...]) -> None:
    first, context = attempt()
    with pytest.raises(ValueError, match="method_plan"):
        compare_decisions([first], context, expected_methods=methods)


def test_cross_view_and_source_withdrawal_invalidate_old_results() -> None:
    first, context = attempt()
    for changed in (
        replace(context, view_id="later"),
        replace(context, source_manifest_hash=fingerprint("withdrawn")),
        replace(context, anchors={}),
    ):
        result = compare_decisions([first], changed, expected_methods=("rules",))
        assert result["invalid"] == 1
        assert result["disposition"] == "abstain"
        assert "Report" not in str(result)


def test_privacy_and_authority_veto_outrank_urgent_review() -> None:
    first, context = attempt()
    for changed in (
        replace(context, hard_review=True, privacy_veto=True),
        replace(context, hard_review=True, authority_veto=True),
    ):
        result = compare_decisions([first], changed, expected_methods=("rules",))
        assert result["disposition"] == "abstain"


def test_missing_model_does_not_suppress_urgent_review() -> None:
    first, context = attempt()
    result = compare_decisions(
        [replace(first, result=None)],
        replace(context, hard_review=True),
        expected_methods=("rules",),
    )
    assert result["disposition"] == "escalate"


def test_required_calibration_cannot_be_bypassed() -> None:
    first, context = attempt()
    result = compare_decisions(
        [first],
        replace(context, calibration_required=True, eligible_continue=True),
        expected_methods=("rules",),
    )
    assert result["disposition"] == "abstain"


def test_native_failure_has_no_python_fallback() -> None:
    first, context = attempt()
    gate = RustGate(Path(__file__).resolve().parent / "absent-native-gate", "0" * 64)
    result = compare_decisions(
        [first], replace(context, rust_gate=gate), expected_methods=("rules",)
    )
    assert result["disposition"] == "abstain"
    assert result["native_errors"]


def test_unknown_route_question_is_rejected() -> None:
    first, context = attempt()
    with pytest.raises(ValueError, match="route_question"):
        eligible_routes(first, context, question_id="absent", permitted_ids=frozenset())


def test_confident_forbidden_route_cannot_acquire_permission() -> None:
    request, result, capability, context = sample_decision()
    context = choice_decision(request, result, context)
    decision_payload(result)["probabilities"] = {"alpha": 0.999, "beta": 0.001}
    first = DecisionAttempt("choice", "model", "source", request, result, capability)
    report = eligible_routes(
        first, context, question_id="q-other", permitted_ids=frozenset({"beta"})
    )
    assert report["disposition"] == "abstain"
    assert report["candidate_ids"] == []
    assert report["authorises_action"] is False


def test_permitted_choice_remains_advisory_and_tie_abstains() -> None:
    request, result, capability, context = sample_decision()
    context = choice_decision(request, result, context)
    first = DecisionAttempt("choice", "model", "source", request, result, capability)
    report = eligible_routes(
        first, context, question_id="q-other", permitted_ids=frozenset({"alpha"})
    )
    assert report["candidate_ids"] == ["alpha"]
    assert report["authorises_action"] is False
    decision_payload(result)["probabilities"] = {"alpha": 0.5, "beta": 0.5}
    tied = eligible_routes(
        first, context, question_id="q-other", permitted_ids=frozenset({"alpha"})
    )
    assert tied["candidate_ids"] == []


def test_source_linked_unicode_extraction_does_not_claim_entailment() -> None:
    request, result, capability, context = sample_decision()
    context = typed_decision(request, result, context)
    first = DecisionAttempt("extract", "model", "source", request, result, capability)
    report = compare_decisions([first], context, expected_methods=("extract",))
    assert report["question_states"] == {"q-other": "agreement"}
    assert report["semantic_support_verified"] is False
    decision_payload(result)["value"] = "unsupported text"
    rejected = compare_decisions([first], context, expected_methods=("extract",))
    assert rejected["invalid"] == 1
    assert "unsupported text" not in str(rejected)


def test_missing_typed_value_is_unknown_not_false() -> None:
    request, result, capability, context = sample_decision()
    context = typed_decision(request, result, context)
    decision_payload(result).update(found=0.49, value=None, source_anchor_id=None)
    first = DecisionAttempt("extract", "model", "source", request, result, capability)
    report = compare_decisions([first], context, expected_methods=("extract",))
    assert report["question_states"] == {"q-other": "unknown"}
    assert report["disposition"] == "abstain"


def test_ordinal_comparison_preserves_provider_values_and_ties() -> None:
    request, result, capability, context = sample_decision()
    context = score_decision(request, result, context)
    original = copy.deepcopy(result)
    first = DecisionAttempt("score", "model", "source", request, result, capability)
    report = compare_decisions([first], context, expected_methods=("score",))
    assert report["question_states"] == {"q-other": "agreement"}
    assert result == original
    decision_payload(result)["probabilities"] = {"high": 0.5, "low": 0.5}
    tied = compare_decisions([first], context, expected_methods=("score",))
    assert tied["question_states"] == {"q-other": "unknown"}


def test_multilabel_order_is_not_a_conflict() -> None:
    request, result, capability, context = sample_decision()
    context = choice_decision(request, result, context, multiple=True)
    decision_payload(result).update(
        probabilities={"alpha": 0.9, "beta": 0.8}, selected_ids=["beta", "alpha"]
    )
    first = DecisionAttempt("first", "model", "source", request, result, capability)
    second_result = copy.deepcopy(result)
    decision_payload(second_result)["selected_ids"] = ["alpha", "beta"]
    second = replace(first, method_id="second", result=second_result)
    report = compare_decisions([first, second], context, expected_methods=("first", "second"))
    assert report["question_states"] == {"q-other": "agreement"}


def test_timeout_remains_an_explicit_unavailable_attempt() -> None:
    request, result, capability, context = sample_decision()
    result["status"] = "timeout"
    object_rows(result["answers"])[0].update(status="timeout", output=None)
    require_object(result["policy"], context="fixture")["disposition"] = "abstain"
    first = DecisionAttempt("timeout", "model", "source", request, result, capability)
    report = compare_decisions([first], context, expected_methods=("timeout",))
    assert report["unavailable"] == 1
    assert object_rows(report["attempts"])[0]["status"] == "timeout"


def test_veto_prevents_native_invocation() -> None:
    first, context = attempt()
    gate = RustGate(Path(__file__).resolve().parent / "must-not-run", "0" * 64)
    for denied in (
        replace(context, privacy_veto=True, hard_review=True, rust_gate=gate),
        replace(context, authority_veto=True, hard_review=True, rust_gate=gate),
    ):
        with patch(
            "tools.decision_comparison.verify_rust_gate",
            side_effect=AssertionError("called after veto"),
        ):
            report = compare_decisions([first], denied, expected_methods=("rules",))
        assert report["disposition"] == "abstain"


def test_incompatible_choice_meanings_cannot_agree() -> None:
    request, result, capability, context = sample_decision()
    context = choice_decision(request, result, context)
    first = DecisionAttempt("exclusive", "model", "source", request, result, capability)
    second_request, second_result = copy.deepcopy(request), copy.deepcopy(result)
    choice_decision(second_request, second_result, context, multiple=True)
    second = replace(first, method_id="multilabel", request=second_request, result=second_result)
    assert dm.validate_result(second_result, second_request, context, capability) == []
    report = compare_decisions(
        [first, second], context, expected_methods=("exclusive", "multilabel")
    )
    assert report["question_states"] == {"q-other": "unknown"}
    assert report["question_bindings_match"] is False
    assert report["disposition"] == "abstain"


def test_different_trusted_instructions_do_not_agree() -> None:
    first, context = attempt()
    second_request = copy.deepcopy(first.request)
    second_result = copy.deepcopy(first.result)
    instruction_hash = fingerprint("a different question")
    context = replace(
        context, instructions={**context.instructions, "other-rubric": instruction_hash}
    )
    object_rows(second_request["questions"])[0].update(
        instruction_id="other-rubric", instruction_hash=instruction_hash
    )
    second = replace(first, method_id="other", request=second_request, result=second_result)
    assert dm.validate_result(second_result, second_request, context, first.capability) == []
    report = compare_decisions([first, second], context, expected_methods=("rules", "other"))
    assert report["question_bindings_match"] is False
    assert report["disposition"] == "abstain"


def test_different_trusted_ordinal_rubrics_do_not_agree() -> None:
    request, result, capability, context = sample_decision()
    context = score_decision(request, result, context)
    second_request = copy.deepcopy(request)
    question = object_rows(second_request["questions"])[0]
    question["rubric_id"] = "other-rubric"
    rubric_hash = fingerprint(
        {key: question[key] for key in ("rubric_id", "ordered_levels", "severe_level_ids")}
    )
    question["rubric_hash"] = rubric_hash
    context = replace(
        context, trusted_rubrics={**context.trusted_rubrics, "other-rubric": rubric_hash}
    )
    first = DecisionAttempt("first", "model", "source", request, result, capability)
    second = replace(first, method_id="second", request=second_request)
    assert dm.validate_result(result, second_request, context, capability) == []
    report = compare_decisions([first, second], context, expected_methods=("first", "second"))
    assert report["question_bindings_match"] is False
    assert report["disposition"] == "abstain"


def test_configured_calibrator_cannot_replace_missing_calibrated_values() -> None:
    first, context = attempt()
    context = replace(
        context, calibration_required=True, calibrator_hash=fingerprint("configured-calibrator")
    )
    result = require_object(first.result, context="fixture")
    require_object(result["policy"], context="fixture")["disposition"] = "abstain"
    assert dm.validate_result(result, first.request, context, first.capability) == []
    report = compare_decisions([first], context, expected_methods=("rules",))
    assert report["inherited_abstention"] is True
    assert report["disposition"] == "abstain"


def ordinal_pair() -> tuple[DecisionAttempt, DecisionAttempt, dm.ContractContext]:
    request, result, capability, context = sample_decision()
    context = score_decision(request, result, context)
    question = object_rows(request["questions"])[0]
    question["ordered_levels"] = [
        {"level_id": "low", "description": "Low", "severity_order": 0},
        {"level_id": "mid", "description": "Middle", "severity_order": 1},
        {"level_id": "high", "description": "High", "severity_order": 2},
    ]
    rubric_hash = fingerprint(
        {key: question[key] for key in ("rubric_id", "ordered_levels", "severe_level_ids")}
    )
    question["rubric_hash"] = rubric_hash
    context = replace(context, trusted_rubrics={"synthetic-rubric": rubric_hash})
    decision_payload(result).update(
        ordered_level_ids=["low", "mid", "high"],
        probabilities={"low": 0.45, "mid": 0.35, "high": 0.20},
        native_semantics="ordinal_median",
        native_summary="mid",
    )
    second_result = copy.deepcopy(result)
    decision_payload(second_result).update(
        probabilities={"low": 0.60, "mid": 0.30, "high": 0.10}, native_summary="low"
    )
    first = DecisionAttempt("first", "model", "source", request, result, capability)
    second = replace(first, method_id="second", result=second_result)
    return first, second, context


def test_same_mode_different_native_medians_conflict() -> None:
    first, second, context = ordinal_pair()
    assert dm.validate_result(first.result, first.request, context, first.capability) == []
    assert dm.validate_result(second.result, second.request, context, second.capability) == []
    report = compare_decisions([first, second], context, expected_methods=("first", "second"))
    assert report["question_states"] == {"q-other": "conflict"}
    assert report["disposition"] == "escalate"


def test_incompatible_native_semantics_remain_unknown() -> None:
    first, second, context = ordinal_pair()
    decision_payload(require_object(second.result, context="fixture")).update(
        native_semantics="category", native_summary="mid"
    )
    assert dm.validate_result(second.result, second.request, context, second.capability) == []
    report = compare_decisions([first, second], context, expected_methods=("first", "second"))
    assert report["question_states"] == {"q-other": "unknown"}
    assert report["native_semantics_match"] is False
    assert report["comparison_errors"] == ["decision.native_semantics_mismatch"]
    assert report["disposition"] == "abstain"


def test_missing_native_summary_remains_unknown() -> None:
    first, _, context = ordinal_pair()
    decision_payload(require_object(first.result, context="fixture")).update(
        native_semantics="unavailable", native_summary=None
    )
    assert dm.validate_result(first.result, first.request, context, first.capability) == []
    report = compare_decisions([first], context, expected_methods=("first",))
    assert report["question_states"] == {"q-other": "unknown"}
    assert report["disposition"] == "abstain"


@pytest.mark.parametrize("semantics", ["unavailable", "category"])
def test_incomparable_third_result_preserves_known_ordinal_conflict(semantics: str) -> None:
    first, second, context = ordinal_pair()
    third_result = copy.deepcopy(require_object(first.result, context="fixture"))
    decision_payload(third_result).update(
        native_semantics=semantics,
        native_summary=None if semantics == "unavailable" else "mid",
    )
    third = replace(first, method_id="third", result=third_result)
    assert dm.validate_result(third_result, third.request, context, third.capability) == []
    report = compare_decisions(
        [first, second, third], context, expected_methods=("first", "second", "third")
    )
    assert report["question_states"] == {"q-other": "conflict"}
    assert report["native_semantics_match"] is False
    assert report["disposition"] == "escalate"


def test_modal_tie_does_not_erase_known_median_conflict() -> None:
    first, second, context = ordinal_pair()
    decision_payload(require_object(first.result, context="fixture"))["probabilities"] = {
        "low": 0.4,
        "mid": 0.4,
        "high": 0.2,
    }
    assert dm.validate_result(first.result, first.request, context, first.capability) == []
    report = compare_decisions([first, second], context, expected_methods=("first", "second"))
    assert report["question_states"] == {"q-other": "conflict"}
    assert report["disposition"] == "escalate"


def test_equivalent_numeric_native_summaries_agree_without_mutating_outputs() -> None:
    first, second, context = ordinal_pair()
    for item in (first, second):
        decision_payload(require_object(item.result, context="fixture")).update(
            probabilities={"low": 0.2, "mid": 0.6, "high": 0.2},
            native_semantics="weighted_position",
            native_summary=1,
        )
    decision_payload(require_object(second.result, context="fixture"))["native_summary"] = 1.0
    original = copy.deepcopy((first.result, second.result))
    assert dm.validate_result(first.result, first.request, context, first.capability) == []
    assert dm.validate_result(second.result, second.request, context, second.capability) == []
    report = compare_decisions([first, second], context, expected_methods=("first", "second"))
    assert report["question_states"] == {"q-other": "agreement"}
    assert (first.result, second.result) == original
