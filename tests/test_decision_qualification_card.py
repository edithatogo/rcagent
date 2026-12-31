"""Tests for Track 17 DM09.3 bounded qualification decision-card evaluator."""

from __future__ import annotations

import pytest

from tools.decision_qualification_card import (
    SCHEMA_VERSION,
    ArmEvaluation,
    FrozenMargins,
    evaluate_qualification_card,
)
from tools.json_shapes import JsonObject, is_array, is_object

MARGIN_DIGEST = "sha256:" + "a" * 64


def _first_outcome(card: JsonObject) -> JsonObject:
    outcomes = card["arm_outcomes"]
    assert is_array(outcomes)
    first = outcomes[0]
    assert is_object(first)
    return first


def _margins(**overrides: object) -> FrozenMargins:
    base: dict[str, object] = {
        "task_id": "dm-f01-intake",
        "margin_spec_sha256": MARGIN_DIGEST,
        "max_material_error_rate": 0.10,
        "max_severe_fnr": 0.05,
        "min_useful_coverage": 0.70,
        "max_brier": 0.20,
        "min_independent_families": 30,
    }
    base.update(overrides)
    return FrozenMargins(
        task_id=str(base["task_id"]),
        margin_spec_sha256=str(base["margin_spec_sha256"]),
        max_material_error_rate=float(str(base["max_material_error_rate"])),
        max_severe_fnr=float(str(base["max_severe_fnr"])),
        min_useful_coverage=float(str(base["min_useful_coverage"])),
        max_brier=(None if base["max_brier"] is None else float(str(base["max_brier"]))),
        min_independent_families=int(str(base["min_independent_families"])),
    )


def _arm(
    arm_id: str = "rules",
    complexity_rank: int = 0,
    evidence_tier: str = "held_out_study",
    independent_families: int = 40,
    material_error_rate_upper: float | None = 0.08,
    severe_fnr_upper: float | None = 0.04,
    useful_coverage_lower: float | None = 0.75,
    brier_upper: float | None = 0.15,
    limitations: tuple[str, ...] = ("synthetic_only",),
) -> ArmEvaluation:
    return ArmEvaluation(
        arm_id=arm_id,
        complexity_rank=complexity_rank,
        evidence_tier=evidence_tier,
        independent_families=independent_families,
        material_error_rate_upper=material_error_rate_upper,
        severe_fnr_upper=severe_fnr_upper,
        useful_coverage_lower=useful_coverage_lower,
        brier_upper=brier_upper,
        limitations=limitations,
    )


def test_selects_simplest_satisfactory_arm_and_preserves_non_clinical_limits() -> None:
    card = evaluate_qualification_card(
        _margins(),
        (
            _arm(arm_id="hybrid", complexity_rank=4, material_error_rate_upper=0.05),
            _arm(arm_id="classical", complexity_rank=1, material_error_rate_upper=0.08),
            _arm(arm_id="decision_only", complexity_rank=2, material_error_rate_upper=0.07),
        ),
    )
    assert card["schema_version"] == SCHEMA_VERSION
    assert card["card_outcome"] == "qualified_bounded"
    assert card["selected_arm_id"] == "classical"
    assert card["model_qualification"] == "bounded_task_config_only"
    assert card["clinical_effectiveness"] == "unestablished"
    assert card["authority_label"] == "advisory_candidate"
    assert card["authorises_action"] is False
    assert isinstance(card["digest"], str)
    assert card["digest"].startswith("sha256:")


def test_tie_breaks_by_arm_id_when_complexity_rank_matches() -> None:
    card = evaluate_qualification_card(
        _margins(),
        (
            _arm(arm_id="beta", complexity_rank=1),
            _arm(arm_id="alpha", complexity_rank=1),
        ),
    )
    assert card["selected_arm_id"] == "alpha"


@pytest.mark.parametrize("tier", ["pilot", "agent_panel", "software_gate"])
def test_non_held_out_evidence_is_always_inconclusive(tier: str) -> None:
    card = evaluate_qualification_card(
        _margins(),
        (_arm(evidence_tier=tier, independent_families=100),),
    )
    assert card["card_outcome"] == "inconclusive"
    assert card["selected_arm_id"] is None
    assert card["model_qualification"] == "unqualified"
    first = _first_outcome(card)
    assert first["outcome"] == "inconclusive"
    assert f"non_held_out_evidence:{tier}" in str(first["reasons"])


def test_insufficient_families_and_missing_metrics_are_inconclusive() -> None:
    card = evaluate_qualification_card(
        _margins(min_independent_families=30),
        (
            _arm(
                arm_id="small",
                independent_families=12,
                material_error_rate_upper=None,
                severe_fnr_upper=None,
                useful_coverage_lower=None,
                brier_upper=None,
            ),
        ),
    )
    assert card["card_outcome"] == "inconclusive"
    assert card["selected_arm_id"] is None
    first = _first_outcome(card)
    reasons = first["reasons"]
    assert is_array(reasons)
    assert "insufficient_independent_families" in reasons
    assert "missing_material_error_rate_upper" in reasons
    assert "missing_severe_fnr_upper" in reasons
    assert "missing_useful_coverage_lower" in reasons
    assert "missing_brier_upper" in reasons


def test_all_arms_exceeding_margins_produces_rejected_card() -> None:
    card = evaluate_qualification_card(
        _margins(),
        (
            _arm(
                arm_id="a",
                material_error_rate_upper=0.15,
                severe_fnr_upper=0.09,
                useful_coverage_lower=0.50,
                brier_upper=0.35,
            ),
        ),
    )
    assert card["card_outcome"] == "rejected"
    assert card["selected_arm_id"] is None
    assert card["model_qualification"] == "unqualified"
    first = _first_outcome(card)
    reasons = first["reasons"]
    assert is_array(reasons)
    assert "margin_exceeded_material_error_rate" in reasons
    assert "margin_exceeded_severe_fnr" in reasons
    assert "margin_exceeded_useful_coverage" in reasons
    assert "margin_exceeded_brier" in reasons


def test_mixed_rejected_and_inconclusive_produces_inconclusive_card() -> None:
    card = evaluate_qualification_card(
        _margins(max_brier=None),
        (
            _arm(arm_id="bad", material_error_rate_upper=0.25),
            _arm(arm_id="pending", brier_upper=None, material_error_rate_upper=None),
        ),
    )
    assert card["card_outcome"] == "inconclusive"
    assert card["selected_arm_id"] is None


def test_validation_rejects_malformed_inputs() -> None:
    with pytest.raises(ValueError, match="task_id"):
        evaluate_qualification_card(_margins(task_id="  "), (_arm(),))
    with pytest.raises(ValueError, match="sha256"):
        evaluate_qualification_card(_margins(margin_spec_sha256="bad"), (_arm(),))
    with pytest.raises(ValueError, match="max_material_error_rate"):
        evaluate_qualification_card(_margins(max_material_error_rate=1.5), (_arm(),))
    with pytest.raises(ValueError, match="max_brier"):
        evaluate_qualification_card(_margins(max_brier=-0.1), (_arm(),))
    with pytest.raises(ValueError, match="min_independent_families"):
        evaluate_qualification_card(_margins(min_independent_families=0), (_arm(),))
    with pytest.raises(ValueError, match="at least one arm"):
        evaluate_qualification_card(_margins(), ())
    with pytest.raises(ValueError, match="duplicate arm_id"):
        evaluate_qualification_card(_margins(), (_arm("x"), _arm("x")))
    with pytest.raises(ValueError, match="complexity_rank"):
        evaluate_qualification_card(_margins(), (_arm(complexity_rank=-1),))
    with pytest.raises(ValueError, match="evidence_tier"):
        evaluate_qualification_card(_margins(), (_arm(evidence_tier="magic"),))
    with pytest.raises(ValueError, match="independent_families"):
        evaluate_qualification_card(_margins(), (_arm(independent_families=-1),))
    with pytest.raises(ValueError, match="material_error_rate_upper"):
        evaluate_qualification_card(_margins(), (_arm(material_error_rate_upper=float("nan")),))
    with pytest.raises(ValueError, match="limitation"):
        evaluate_qualification_card(_margins(), (_arm(limitations=("  ",)),))
