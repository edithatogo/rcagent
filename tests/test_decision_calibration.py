"""Tests for DM08.2 bounded calibration and threshold policy."""

from __future__ import annotations

import pytest

from tools.decision_calibration import (
    BinaryCalibrationExample,
    CalibrationIdentity,
    apply_temperature_scaling,
    fit_temperature_scaling,
    select_operating_threshold,
)


def _sample_identity() -> CalibrationIdentity:
    return CalibrationIdentity(
        task_id="dm-f01-intake",
        model_id="synthetic-test-model",
        runtime_id="python-stdlib-test",
        precision="fp32",
        rubric_id="rubric-v1",
        candidate_procedure_id="proc-v1",
        population_id="synthetic-dev-v1",
    )


def _well_separated_examples() -> list[BinaryCalibrationExample]:
    return [
        BinaryCalibrationExample(probability=0.95, label=1, family_id="f1"),
        BinaryCalibrationExample(probability=0.90, label=1, family_id="f2"),
        BinaryCalibrationExample(probability=0.85, label=1, family_id="f3"),
        BinaryCalibrationExample(probability=0.80, label=1, family_id="f4"),
        BinaryCalibrationExample(probability=0.75, label=1, family_id="f5"),
        BinaryCalibrationExample(probability=0.10, label=0, family_id="f6"),
        BinaryCalibrationExample(probability=0.15, label=0, family_id="f7"),
        BinaryCalibrationExample(probability=0.20, label=0, family_id="f8"),
        BinaryCalibrationExample(probability=0.25, label=0, family_id="f9"),
        BinaryCalibrationExample(probability=0.30, label=0, family_id="f10"),
    ]


def test_identity_digest_is_deterministic_and_sensitive() -> None:
    ident = _sample_identity()
    other = CalibrationIdentity(
        task_id=ident.task_id,
        model_id=ident.model_id,
        runtime_id=ident.runtime_id,
        precision="bf16",
        rubric_id=ident.rubric_id,
        candidate_procedure_id=ident.candidate_procedure_id,
        population_id=ident.population_id,
    )
    assert len(ident.canonical_digest()) == 64
    assert ident.canonical_digest() == _sample_identity().canonical_digest()
    assert ident.canonical_digest() != other.canonical_digest()


def test_insufficient_positives_reported_honestly() -> None:
    ident = _sample_identity()
    examples = [
        BinaryCalibrationExample(probability=0.9, label=1, family_id="f1"),
        BinaryCalibrationExample(probability=0.2, label=0, family_id="f2"),
        BinaryCalibrationExample(probability=0.1, label=0, family_id="f3"),
    ]
    result = fit_temperature_scaling(examples, identity=ident, min_positives=5)
    assert result.status == "insufficient_positives"
    assert result.temperature is None
    assert result.log_loss is None
    assert result.brier_score is None
    assert result.n_positives == 1
    assert result.n_negatives == 2
    assert result.identity_digest == ident.canonical_digest()


def test_temperature_scaling_fits_and_improves_overconfident_logits() -> None:
    ident = _sample_identity()
    # Overconfident: some high-probability predictions are negative.
    examples = [
        BinaryCalibrationExample(probability=0.99, label=1, family_id="f1"),
        BinaryCalibrationExample(probability=0.99, label=1, family_id="f2"),
        BinaryCalibrationExample(probability=0.99, label=1, family_id="f3"),
        BinaryCalibrationExample(probability=0.99, label=1, family_id="f4"),
        BinaryCalibrationExample(probability=0.99, label=1, family_id="f5"),
        BinaryCalibrationExample(probability=0.99, label=0, family_id="f6"),
        BinaryCalibrationExample(probability=0.01, label=0, family_id="f7"),
        BinaryCalibrationExample(probability=0.01, label=0, family_id="f8"),
        BinaryCalibrationExample(probability=0.01, label=0, family_id="f9"),
        BinaryCalibrationExample(probability=0.01, label=0, family_id="f10"),
    ]
    result = fit_temperature_scaling(examples, identity=ident, grid=(0.5, 1.0, 2.0, 4.0))
    assert result.status == "fitted"
    assert result.temperature is not None
    assert result.temperature > 1.0
    assert result.log_loss is not None
    assert result.brier_score is not None
    assert result.n_families == 10
    assert apply_temperature_scaling(0.99, result.temperature) < 0.99


def test_invalid_inputs_raise_value_error() -> None:
    ident = _sample_identity()
    with pytest.raises(ValueError, match="must not be empty"):
        fit_temperature_scaling([], identity=ident)
    with pytest.raises(ValueError, match="probability"):
        apply_temperature_scaling(1.2, 1.0)
    with pytest.raises(ValueError, match="temperature"):
        apply_temperature_scaling(0.5, 0.0)


def test_select_operating_threshold_feasible_and_infeasible() -> None:
    ident = _sample_identity()
    examples = _well_separated_examples()
    feasible = select_operating_threshold(
        examples,
        min_sensitivity=0.8,
        min_coverage=0.4,
        identity=ident,
    )
    assert feasible.status == "frozen"
    assert feasible.threshold == pytest.approx(0.80)
    assert feasible.sensitivity == pytest.approx(0.80)
    assert feasible.coverage == pytest.approx(0.40)
    assert feasible.specificity == pytest.approx(1.0)
    assert feasible.identity_digest == ident.canonical_digest()

    infeasible = select_operating_threshold(
        examples,
        min_sensitivity=1.0,
        min_coverage=0.95,
        min_specificity=1.0,
        identity=ident,
    )
    assert infeasible.status == "no_feasible_threshold"
    assert infeasible.threshold is None
