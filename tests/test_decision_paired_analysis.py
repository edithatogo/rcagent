"""TDD tests for Track 17 DM09.2 paired analysis and control evaluator."""

from __future__ import annotations

import pytest

from tools.decision_paired_analysis import (
    CaseArmOutcome,
    ControlPair,
    analyze_paired_comparison,
    evaluate_controls,
    wilson_interval,
)


def _outcome(
    case_id: str,
    family_id: str,
    arm_id: str,
    *,
    predicted_label: str = "yes",
    reference_label: str = "yes",
    abstained: bool = False,
    invalid: bool = False,
    material_error: bool = False,
    severe_event: bool = False,
    severe_missed: bool = False,
    probability: float | None = None,
) -> CaseArmOutcome:
    return CaseArmOutcome(
        case_id=case_id,
        family_id=family_id,
        arm_id=arm_id,
        predicted_label=predicted_label,
        reference_label=reference_label,
        abstained=abstained,
        invalid=invalid,
        material_error=material_error,
        severe_event=severe_event,
        severe_missed=severe_missed,
        probability=probability,
    )


def test_wilson_interval_empty_and_known_values() -> None:
    assert wilson_interval(0, 0) == (None, None)
    low, high = wilson_interval(5, 10)
    assert low is not None
    assert high is not None
    assert 0.23 < low < 0.25
    assert 0.75 < high < 0.77
    low_zero, high_zero = wilson_interval(0, 10)
    assert low_zero == 0.0
    assert high_zero is not None
    assert high_zero > 0.25


def test_wilson_interval_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="negative"):
        wilson_interval(-1, 5)
    with pytest.raises(ValueError, match="exceed"):
        wilson_interval(6, 5)


def test_paired_analysis_family_clustered_difference_and_joint_errors() -> None:
    arm_a = [
        _outcome(
            "c1",
            "f1",
            "A",
            material_error=False,
            severe_event=True,
            severe_missed=False,
            probability=0.9,
        ),
        _outcome(
            "c2",
            "f1",
            "A",
            material_error=True,
            severe_event=False,
            probability=0.8,
        ),
        _outcome(
            "c3",
            "f2",
            "A",
            material_error=False,
            severe_event=True,
            severe_missed=False,
            probability=0.8,
        ),
        _outcome(
            "c4",
            "f2",
            "A",
            abstained=True,
            material_error=False,
            severe_event=False,
            probability=None,
        ),
    ]
    arm_b = [
        _outcome(
            "c1",
            "f1",
            "B",
            material_error=True,
            severe_event=True,
            severe_missed=True,
            probability=0.2,
        ),
        _outcome(
            "c2",
            "f1",
            "B",
            material_error=True,
            severe_event=False,
            probability=0.7,
        ),
        _outcome(
            "c3",
            "f2",
            "B",
            invalid=True,
            material_error=True,
            severe_event=True,
            severe_missed=True,
            probability=None,
        ),
        _outcome(
            "c4",
            "f2",
            "B",
            material_error=False,
            severe_event=False,
            probability=0.1,
        ),
    ]

    result = analyze_paired_comparison(arm_a, arm_b, split_id="dev-split-1")
    assert result["arm_a_id"] == "A"
    assert result["arm_b_id"] == "B"
    assert result["n_cases"] == 4
    assert result["n_families"] == 2
    assert result["joint_material_errors"] == 1
    assert result["paired_material_error_diff"] == pytest.approx(-0.5)
    assert result["paired_diff_ci_low"] is not None
    assert result["paired_diff_ci_high"] is not None
    assert result["clinical_effectiveness_claimed"] is False
    assert result["reproduces_private_aa_symmetry"] is False
    assert result["holdout_replication_status"] == "pending_external_holdout"

    summary_a = result["arm_a"]
    summary_b = result["arm_b"]
    assert isinstance(summary_a, dict)
    assert isinstance(summary_b, dict)
    assert summary_a["useful_coverage"] == pytest.approx(0.75)
    assert summary_b["useful_coverage"] == pytest.approx(0.75)
    assert summary_a["invalid_count"] == 0
    assert summary_b["invalid_count"] == 1
    assert summary_a["severe_fnr"] == pytest.approx(0.0)
    assert summary_b["severe_fnr"] == pytest.approx(1.0)
    assert summary_a["severe_sensitivity"] == pytest.approx(1.0)
    assert summary_b["severe_sensitivity"] == pytest.approx(0.0)
    assert summary_a["brier_score"] is not None
    assert isinstance(result["digest"], str)
    assert result["digest"].startswith("sha256:")
    assert len(result["digest"]) == 71


def test_paired_analysis_single_family_omits_ci_and_empty_severe_omits_fnr() -> None:
    arm_a = [_outcome("c1", "f1", "A", material_error=False, severe_event=False)]
    arm_b = [_outcome("c1", "f1", "B", material_error=True, severe_event=False)]

    result = analyze_paired_comparison(arm_a, arm_b, split_id="holdout-1", is_holdout=True)
    assert result["n_families"] == 1
    assert result["paired_diff_ci_low"] is None
    assert result["paired_diff_ci_high"] is None
    assert result["holdout_replication_status"] == "observed_holdout"
    summary_a = result["arm_a"]
    assert isinstance(summary_a, dict)
    assert summary_a["severe_fnr"] is None
    assert summary_a["severe_fnr_ci_low"] is None
    assert summary_a["severe_sensitivity"] is None
    assert summary_a["brier_score"] is None


def test_paired_analysis_rejects_mismatched_keys_and_bad_probabilities() -> None:
    a = [_outcome("c1", "f1", "A")]
    b = [_outcome("c2", "f1", "B")]
    with pytest.raises(ValueError, match="paired"):
        analyze_paired_comparison(a, b, split_id="s1")

    with pytest.raises(ValueError, match="empty"):
        analyze_paired_comparison([], [], split_id="s1")

    with pytest.raises(ValueError, match="distinct"):
        analyze_paired_comparison(
            [_outcome("c1", "f1", "A")],
            [_outcome("c1", "f1", "A")],
            split_id="s1",
        )

    with pytest.raises(ValueError, match="duplicate"):
        analyze_paired_comparison(
            [_outcome("c1", "f1", "A"), _outcome("c1", "f1", "A")],
            [_outcome("c1", "f1", "B"), _outcome("c1", "f1", "B")],
            split_id="s1",
        )

    with pytest.raises(ValueError, match="probability"):
        analyze_paired_comparison(
            [_outcome("c1", "f1", "A", probability=1.5)],
            [_outcome("c1", "f1", "B")],
            split_id="s1",
        )

    with pytest.raises(ValueError, match="exactly one arm_id"):
        analyze_paired_comparison(
            [_outcome("c1", "f1", "A"), _outcome("c2", "f1", "C")],
            [_outcome("c1", "f1", "B"), _outcome("c2", "f1", "B")],
            split_id="s1",
        )

    with pytest.raises(ValueError, match="blank"):
        analyze_paired_comparison(
            [_outcome("c1", "f1", "A")],
            [_outcome("c1", "f1", "B")],
            split_id="   ",
        )


def test_evaluate_controls_flags_degenerate_invariance_and_tracks_both_kinds() -> None:
    degenerate = [
        ControlPair("p1", "f1", "symmetry_invariance", "yes", "yes"),
        ControlPair("p2", "f2", "changed_evidence", "yes", "yes"),
    ]
    res_deg = evaluate_controls(degenerate)
    assert res_deg["invariance_rate"] == pytest.approx(1.0)
    assert res_deg["cue_sensitivity_rate"] == pytest.approx(0.0)
    assert res_deg["degenerate_invariance"] is True
    assert res_deg["reproduces_private_aa_symmetry"] is False

    good = [
        ControlPair("p1", "f1", "symmetry_invariance", "yes", "yes"),
        ControlPair("p2", "f2", "changed_evidence", "yes", "no"),
    ]
    res_good = evaluate_controls(good)
    assert res_good["invariance_rate"] == pytest.approx(1.0)
    assert res_good["cue_sensitivity_rate"] == pytest.approx(1.0)
    assert res_good["degenerate_invariance"] is False

    empty = evaluate_controls([])
    assert empty["invariance_rate"] is None
    assert empty["cue_sensitivity_rate"] is None
    assert empty["degenerate_invariance"] is False


def test_paired_analysis_accepts_optional_controls_and_deterministic_digest() -> None:
    arm_a = [_outcome("c1", "f1", "A", material_error=False)]
    arm_b = [_outcome("c1", "f1", "B", material_error=False)]
    controls = [
        ControlPair("p1", "f1", "symmetry_invariance", "no", "no"),
        ControlPair("p2", "f1", "changed_evidence", "no", "yes"),
    ]
    r1 = analyze_paired_comparison(arm_a, arm_b, split_id="s1", controls=controls)
    r2 = analyze_paired_comparison(arm_a, arm_b, split_id="s1", controls=controls)
    assert r1["digest"] == r2["digest"]
    ctrl = r1["controls"]
    assert isinstance(ctrl, dict)
    assert ctrl["invariance_rate"] == pytest.approx(1.0)
    assert ctrl["cue_sensitivity_rate"] == pytest.approx(1.0)


def test_paired_analysis_identical_family_diffs_zero_se() -> None:
    arm_a = [
        _outcome("c1", "f1", "A", material_error=True),
        _outcome("c2", "f2", "A", material_error=True),
    ]
    arm_b = [
        _outcome("c1", "f1", "B", material_error=False),
        _outcome("c2", "f2", "B", material_error=False),
    ]
    res = analyze_paired_comparison(arm_a, arm_b, split_id="s1")
    assert res["paired_material_error_diff"] == pytest.approx(1.0)
    assert res["paired_diff_ci_low"] == pytest.approx(1.0)
    assert res["paired_diff_ci_high"] == pytest.approx(1.0)
