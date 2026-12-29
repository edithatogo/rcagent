"""Bounded DM08.2 calibration and operating-threshold policy helpers.

This module provides deterministic, identity-bound temperature scaling and
threshold selection over reserved binary decision examples. It reports
insufficient positive support honestly instead of fabricating a calibrator or
operating point, and never promotes a fitted object to clinical qualification.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Sequence
from dataclasses import dataclass

_PROB_EPS = 1e-6
_DEFAULT_TEMPERATURE_GRID: tuple[float, ...] = (
    0.25,
    0.5,
    0.75,
    1.0,
    1.25,
    1.5,
    2.0,
    3.0,
    4.0,
    6.0,
    8.0,
)


@dataclass(frozen=True, slots=True)
class CalibrationIdentity:
    """Full identity binding required for a calibrator or threshold policy."""

    task_id: str
    model_id: str
    runtime_id: str
    precision: str
    rubric_id: str
    candidate_procedure_id: str
    population_id: str

    def canonical_digest(self) -> str:
        """Return the SHA-256 hex digest of the canonical JSON identity."""
        payload = {
            "candidate_procedure_id": self.candidate_procedure_id,
            "model_id": self.model_id,
            "population_id": self.population_id,
            "precision": self.precision,
            "rubric_id": self.rubric_id,
            "runtime_id": self.runtime_id,
            "task_id": self.task_id,
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class BinaryCalibrationExample:
    """Single reserved binary calibration observation."""

    probability: float
    label: int
    family_id: str


@dataclass(frozen=True, slots=True)
class TemperatureCalibrationResult:
    """Result of fitting a finite-grid temperature scaling calibrator."""

    status: str
    identity_digest: str
    n_samples: int
    n_positives: int
    n_negatives: int
    n_families: int
    temperature: float | None
    log_loss: float | None
    brier_score: float | None


@dataclass(frozen=True, slots=True)
class OperatingPointResult:
    """Result of selecting a frozen binary operating threshold."""

    status: str
    identity_digest: str
    n_samples: int
    n_positives: int
    n_negatives: int
    threshold: float | None
    sensitivity: float | None
    specificity: float | None
    coverage: float | None


def _validate_probability(value: float) -> float:
    if not math.isfinite(value) or value < 0.0 or value > 1.0:
        raise ValueError(f"probability must be finite and in [0.0, 1.0], got {value!r}")
    return value


def _validate_examples(examples: Sequence[BinaryCalibrationExample]) -> tuple[int, int, int]:
    if not examples:
        raise ValueError("examples must not be empty")
    n_positives = 0
    families: set[str] = set()
    for ex in examples:
        _validate_probability(ex.probability)
        if ex.label not in (0, 1):
            raise ValueError(f"label must be 0 or 1, got {ex.label!r}")
        if ex.label == 1:
            n_positives += 1
        families.add(ex.family_id)
    n_negatives = len(examples) - n_positives
    return n_positives, n_negatives, len(families)


def _clipped_logit(probability: float) -> float:
    clipped = min(max(probability, _PROB_EPS), 1.0 - _PROB_EPS)
    return math.log(clipped / (1.0 - clipped))


def _sigmoid(logit: float) -> float:
    if logit >= 0.0:
        exp_neg = math.exp(-logit)
        return 1.0 / (1.0 + exp_neg)
    exp_pos = math.exp(logit)
    return exp_pos / (1.0 + exp_pos)


def apply_temperature_scaling(probability: float, temperature: float) -> float:
    """Apply positive finite temperature scaling to a binary probability."""
    _validate_probability(probability)
    if not math.isfinite(temperature) or temperature <= 0.0:
        raise ValueError(f"temperature must be finite and > 0.0, got {temperature!r}")
    return _sigmoid(_clipped_logit(probability) / temperature)


def _binary_log_loss(probabilities: Sequence[float], labels: Sequence[int]) -> float:
    total = 0.0
    for prob, label in zip(probabilities, labels, strict=True):
        clipped = min(max(prob, _PROB_EPS), 1.0 - _PROB_EPS)
        total += -(label * math.log(clipped) + (1 - label) * math.log(1.0 - clipped))
    return total / len(probabilities)


def _binary_brier(probabilities: Sequence[float], labels: Sequence[int]) -> float:
    total = 0.0
    for prob, label in zip(probabilities, labels, strict=True):
        diff = prob - label
        total += diff * diff
    return total / len(probabilities)


def fit_temperature_scaling(
    examples: Sequence[BinaryCalibrationExample],
    *,
    identity: CalibrationIdentity,
    grid: Sequence[float] | None = None,
    min_positives: int = 5,
) -> TemperatureCalibrationResult:
    """Fit temperature scaling on a finite grid with honest support checks."""
    n_positives, n_negatives, n_families = _validate_examples(examples)
    digest = identity.canonical_digest()
    if n_positives < min_positives or n_negatives == 0:
        return TemperatureCalibrationResult(
            status="insufficient_positives",
            identity_digest=digest,
            n_samples=len(examples),
            n_positives=n_positives,
            n_negatives=n_negatives,
            n_families=n_families,
            temperature=None,
            log_loss=None,
            brier_score=None,
        )

    candidates = _DEFAULT_TEMPERATURE_GRID if grid is None else tuple(grid)
    if not candidates:
        raise ValueError("temperature grid must not be empty")
    for temp in candidates:
        if not math.isfinite(temp) or temp <= 0.0:
            raise ValueError(f"temperature must be finite and > 0.0, got {temp!r}")

    labels = [ex.label for ex in examples]
    best_key: tuple[float, float, float] | None = None
    best_temp = 1.0
    best_loss = 0.0
    best_brier = 0.0
    for temp in candidates:
        scaled = [apply_temperature_scaling(ex.probability, temp) for ex in examples]
        loss = _binary_log_loss(scaled, labels)
        key = (loss, abs(temp - 1.0), temp)
        if best_key is None or key < best_key:
            best_key = key
            best_temp = temp
            best_loss = loss
            best_brier = _binary_brier(scaled, labels)

    return TemperatureCalibrationResult(
        status="fitted",
        identity_digest=digest,
        n_samples=len(examples),
        n_positives=n_positives,
        n_negatives=n_negatives,
        n_families=n_families,
        temperature=best_temp,
        log_loss=best_loss,
        brier_score=best_brier,
    )


def select_operating_threshold(
    examples: Sequence[BinaryCalibrationExample],
    *,
    min_sensitivity: float,
    min_coverage: float,
    identity: CalibrationIdentity,
    min_specificity: float = 0.0,
    temperature: float | None = None,
) -> OperatingPointResult:
    """Select the highest threshold meeting sensitivity, specificity, and coverage floors."""
    n_positives, n_negatives, _ = _validate_examples(examples)
    _validate_probability(min_sensitivity)
    _validate_probability(min_coverage)
    _validate_probability(min_specificity)
    digest = identity.canonical_digest()
    if n_positives == 0:
        return OperatingPointResult(
            status="insufficient_positives",
            identity_digest=digest,
            n_samples=len(examples),
            n_positives=0,
            n_negatives=n_negatives,
            threshold=None,
            sensitivity=None,
            specificity=None,
            coverage=None,
        )

    scored = [
        (
            ex.probability
            if temperature is None
            else apply_temperature_scaling(ex.probability, temperature),
            ex.label,
        )
        for ex in examples
    ]
    thresholds = sorted({0.0, 1.0, *(prob for prob, _ in scored)}, reverse=True)
    n_total = len(scored)
    for threshold in thresholds:
        accepted = 0
        tp = 0
        tn = 0
        for prob, label in scored:
            is_pos = prob >= threshold
            if is_pos:
                accepted += 1
                if label == 1:
                    tp += 1
            elif label == 0:
                tn += 1
        sensitivity = tp / n_positives
        coverage = accepted / n_total
        specificity = (tn / n_negatives) if n_negatives > 0 else None
        spec_ok = specificity is None or specificity >= min_specificity
        if sensitivity >= min_sensitivity and coverage >= min_coverage and spec_ok:
            return OperatingPointResult(
                status="frozen",
                identity_digest=digest,
                n_samples=n_total,
                n_positives=n_positives,
                n_negatives=n_negatives,
                threshold=threshold,
                sensitivity=sensitivity,
                specificity=specificity,
                coverage=coverage,
            )

    return OperatingPointResult(
        status="no_feasible_threshold",
        identity_digest=digest,
        n_samples=n_total,
        n_positives=n_positives,
        n_negatives=n_negatives,
        threshold=None,
        sensitivity=None,
        specificity=None,
        coverage=None,
    )
