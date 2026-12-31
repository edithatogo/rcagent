"""Paired family-clustered analysis and control evaluator for Track 17 (DM09.2).

Model-free, deterministic analysis helper reporting case-family paired
material-error differences, severe-event sensitivity/FNR with Wilson 95% CIs,
binary Brier calibration, useful coverage, joint material errors, and original
symmetry-invariance versus changed-evidence sensitivity controls.

Never claims clinical effectiveness or reproduction of private AA-Symmetry.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject

_Z_95 = 1.959963984540054

ControlKind = Literal["symmetry_invariance", "changed_evidence"]


@dataclass(frozen=True, slots=True)
class CaseArmOutcome:
    """Single case outcome for one evaluation arm."""

    case_id: str
    family_id: str
    arm_id: str
    predicted_label: str
    reference_label: str
    abstained: bool
    invalid: bool
    material_error: bool
    severe_event: bool
    severe_missed: bool
    probability: float | None = None


@dataclass(frozen=True, slots=True)
class ControlPair:
    """Original symmetry-invariance or changed-evidence control pair."""

    pair_id: str
    family_id: str
    control_kind: ControlKind
    base_label: str
    variant_label: str


def wilson_interval(
    successes: int, total: int, z: float = _Z_95
) -> tuple[float | None, float | None]:
    """Return the Wilson score interval for ``successes / total``, or ``(None, None)`` if empty."""
    if successes < 0 or total < 0:
        raise ValueError("successes and total must be non-negative")
    if successes > total:
        raise ValueError("successes must not exceed total")
    if total == 0:
        return (None, None)
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def _validate_rows(
    rows: Sequence[CaseArmOutcome], label: str
) -> dict[tuple[str, str], CaseArmOutcome]:
    if not rows:
        raise ValueError(f"{label} must not be empty")
    arm_ids = {row.arm_id for row in rows}
    if len(arm_ids) != 1:
        raise ValueError(f"{label} must contain exactly one arm_id")
    indexed: dict[tuple[str, str], CaseArmOutcome] = {}
    for row in rows:
        key = (row.family_id, row.case_id)
        if key in indexed:
            raise ValueError(f"{label} contains duplicate (family_id, case_id): {key}")
        if row.probability is not None and (
            not math.isfinite(row.probability) or row.probability < 0.0 or row.probability > 1.0
        ):
            raise ValueError("probability must be finite and within [0.0, 1.0]")
        indexed[key] = row
    return indexed


def _summarize_arm(rows: Sequence[CaseArmOutcome]) -> JsonObject:
    total = len(rows)
    abstained = sum(1 for row in rows if row.abstained)
    invalid = sum(1 for row in rows if row.invalid)
    material_errors = sum(1 for row in rows if row.material_error)
    severe_rows = [row for row in rows if row.severe_event]
    severe_total = len(severe_rows)
    severe_missed = sum(1 for row in severe_rows if row.severe_missed)
    severe_detected = severe_total - severe_missed

    fnr_low, fnr_high = wilson_interval(severe_missed, severe_total)
    sens_low, sens_high = wilson_interval(severe_detected, severe_total)
    prob_rows = [row for row in rows if row.probability is not None]
    brier: float | None = None
    if prob_rows:
        brier = sum(
            (
                (row.probability if row.probability is not None else 0.0)
                - (1.0 if row.severe_event else 0.0)
            )
            ** 2
            for row in prob_rows
        ) / len(prob_rows)

    return {
        "n_cases": total,
        "material_error_rate": material_errors / total,
        "useful_coverage": (total - abstained - invalid) / total,
        "abstained_count": abstained,
        "invalid_count": invalid,
        "severe_event_count": severe_total,
        "severe_missed_count": severe_missed,
        "severe_fnr": (severe_missed / severe_total) if severe_total else None,
        "severe_fnr_ci_low": fnr_low,
        "severe_fnr_ci_high": fnr_high,
        "severe_sensitivity": (severe_detected / severe_total) if severe_total else None,
        "severe_sensitivity_ci_low": sens_low,
        "severe_sensitivity_ci_high": sens_high,
        "brier_score": brier,
        "brier_denominator": len(prob_rows),
    }


def evaluate_controls(controls: Sequence[ControlPair]) -> JsonObject:
    """Evaluate original symmetry-invariance and changed-evidence control pairs."""
    invariance_pairs = [c for c in controls if c.control_kind == "symmetry_invariance"]
    changed_pairs = [c for c in controls if c.control_kind == "changed_evidence"]

    invariance_rate = (
        sum(1 for c in invariance_pairs if c.base_label == c.variant_label) / len(invariance_pairs)
        if invariance_pairs
        else None
    )
    cue_sensitivity_rate = (
        sum(1 for c in changed_pairs if c.base_label != c.variant_label) / len(changed_pairs)
        if changed_pairs
        else None
    )
    degenerate = invariance_rate == 1.0 and cue_sensitivity_rate == 0.0
    return {
        "invariance_count": len(invariance_pairs),
        "invariance_rate": invariance_rate,
        "changed_evidence_count": len(changed_pairs),
        "cue_sensitivity_rate": cue_sensitivity_rate,
        "degenerate_invariance": degenerate,
        "reproduces_private_aa_symmetry": False,
    }


def analyze_paired_comparison(
    arm_a_rows: Sequence[CaseArmOutcome],
    arm_b_rows: Sequence[CaseArmOutcome],
    *,
    split_id: str,
    is_holdout: bool = False,
    controls: Sequence[ControlPair] | None = None,
) -> JsonObject:
    """Compute family-clustered paired material-error differences and arm summaries."""
    if not split_id.strip():
        raise ValueError("split_id must not be blank")
    map_a = _validate_rows(arm_a_rows, "arm_a_rows")
    map_b = _validate_rows(arm_b_rows, "arm_b_rows")

    arm_a_id = arm_a_rows[0].arm_id
    arm_b_id = arm_b_rows[0].arm_id
    if arm_a_id == arm_b_id:
        raise ValueError("arm_a_rows and arm_b_rows must have distinct arm_id values")
    if set(map_a.keys()) != set(map_b.keys()):
        raise ValueError(
            "arm_a_rows and arm_b_rows must contain identical paired (family_id, case_id) keys"
        )

    family_diffs: dict[str, list[float]] = defaultdict(list)
    joint_errors = 0
    for key in sorted(map_a.keys()):
        ra = map_a[key]
        rb = map_b[key]
        diff = (1.0 if ra.material_error else 0.0) - (1.0 if rb.material_error else 0.0)
        family_diffs[key[0]].append(diff)
        if ra.material_error and rb.material_error:
            joint_errors += 1

    family_means = [sum(vals) / len(vals) for _, vals in sorted(family_diffs.items())]
    n_families = len(family_means)
    mean_diff = sum(family_means) / n_families
    if n_families >= 2:
        variance = sum((x - mean_diff) ** 2 for x in family_means) / (n_families - 1)
        se = math.sqrt(variance / n_families)
        ci_low: float | None = mean_diff - _Z_95 * se
        ci_high: float | None = mean_diff + _Z_95 * se
    else:
        ci_low = None
        ci_high = None

    payload: JsonObject = {
        "schema_version": "1.0",
        "track": "decision-models-dm09-2",
        "split_id": split_id,
        "holdout_replication_status": "observed_holdout"
        if is_holdout
        else "pending_external_holdout",
        "arm_a_id": arm_a_id,
        "arm_b_id": arm_b_id,
        "n_cases": len(map_a),
        "n_families": n_families,
        "paired_material_error_diff": mean_diff,
        "paired_diff_ci_low": ci_low,
        "paired_diff_ci_high": ci_high,
        "joint_material_errors": joint_errors,
        "arm_a": _summarize_arm(arm_a_rows),
        "arm_b": _summarize_arm(arm_b_rows),
        "controls": evaluate_controls(controls) if controls is not None else None,
        "reproduces_private_aa_symmetry": False,
        "clinical_effectiveness_claimed": False,
    }
    payload["digest"] = fingerprint(payload)
    return payload
