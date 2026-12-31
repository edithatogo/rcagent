"""Bounded qualification decision-card evaluator for Track 17 DM09.3.

Evaluates prospectively frozen study margins against observed arm uncertainty
bounds and retains the simplest satisfactory arm. Small pilots, agent panels,
software gates, missing metrics, and insufficient independent families always
remain inconclusive and never confer model or clinical qualification.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject

SCHEMA_VERSION = "dm09.3-qualification-card-1"
VALID_EVIDENCE_TIERS: frozenset[str] = frozenset(
    {"held_out_study", "pilot", "agent_panel", "software_gate"}
)
_SHA256_RE = re.compile(r"sha256:[0-9a-f]{64}")


@dataclass(frozen=True, slots=True)
class FrozenMargins:
    """Prospectively frozen acceptance margins for a bounded decision task."""

    task_id: str
    margin_spec_sha256: str
    max_material_error_rate: float
    max_severe_fnr: float
    min_useful_coverage: float
    max_brier: float | None = None
    min_independent_families: int = 30


@dataclass(frozen=True, slots=True)
class ArmEvaluation:
    """Observed uncertainty bounds for one evaluated arm."""

    arm_id: str
    complexity_rank: int
    evidence_tier: str
    independent_families: int
    material_error_rate_upper: float | None
    severe_fnr_upper: float | None
    useful_coverage_lower: float | None
    brier_upper: float | None = None
    limitations: tuple[str, ...] = ()


def _require_non_empty(value: str, label: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{label} must be a non-empty string")
    return stripped


def _require_unit_interval(value: float, label: str) -> float:
    if not math.isfinite(value) or value < 0.0 or value > 1.0:
        raise ValueError(f"{label} must be finite and within [0.0, 1.0]")
    return value


def _validate_margins(margins: FrozenMargins) -> None:
    _require_non_empty(margins.task_id, "task_id")
    if not _SHA256_RE.fullmatch(margins.margin_spec_sha256):
        raise ValueError("margin_spec_sha256 must match sha256:<64 lowercase hex>")
    _require_unit_interval(margins.max_material_error_rate, "max_material_error_rate")
    _require_unit_interval(margins.max_severe_fnr, "max_severe_fnr")
    _require_unit_interval(margins.min_useful_coverage, "min_useful_coverage")
    if margins.max_brier is not None:
        _require_unit_interval(margins.max_brier, "max_brier")
    if margins.min_independent_families < 1:
        raise ValueError("min_independent_families must be at least 1")


def _validate_arm(arm: ArmEvaluation) -> None:
    _require_non_empty(arm.arm_id, "arm_id")
    if arm.complexity_rank < 0:
        raise ValueError("complexity_rank must be non-negative")
    if arm.evidence_tier not in VALID_EVIDENCE_TIERS:
        raise ValueError(f"unsupported evidence_tier: {arm.evidence_tier}")
    if arm.independent_families < 0:
        raise ValueError("independent_families must be non-negative")
    if arm.material_error_rate_upper is not None:
        _require_unit_interval(arm.material_error_rate_upper, "material_error_rate_upper")
    if arm.severe_fnr_upper is not None:
        _require_unit_interval(arm.severe_fnr_upper, "severe_fnr_upper")
    if arm.useful_coverage_lower is not None:
        _require_unit_interval(arm.useful_coverage_lower, "useful_coverage_lower")
    if arm.brier_upper is not None:
        _require_unit_interval(arm.brier_upper, "brier_upper")
    for limitation in arm.limitations:
        _require_non_empty(limitation, "limitation")


def _evaluate_arm(margins: FrozenMargins, arm: ArmEvaluation) -> JsonObject:
    rejected_reasons: list[str] = []
    inconclusive_reasons: list[str] = []

    if arm.evidence_tier != "held_out_study":
        inconclusive_reasons.append(f"non_held_out_evidence:{arm.evidence_tier}")
    if arm.independent_families < margins.min_independent_families:
        inconclusive_reasons.append("insufficient_independent_families")

    if arm.material_error_rate_upper is None:
        inconclusive_reasons.append("missing_material_error_rate_upper")
    elif arm.material_error_rate_upper > margins.max_material_error_rate:
        rejected_reasons.append("margin_exceeded_material_error_rate")

    if arm.severe_fnr_upper is None:
        inconclusive_reasons.append("missing_severe_fnr_upper")
    elif arm.severe_fnr_upper > margins.max_severe_fnr:
        rejected_reasons.append("margin_exceeded_severe_fnr")

    if arm.useful_coverage_lower is None:
        inconclusive_reasons.append("missing_useful_coverage_lower")
    elif arm.useful_coverage_lower < margins.min_useful_coverage:
        rejected_reasons.append("margin_exceeded_useful_coverage")

    if margins.max_brier is not None:
        if arm.brier_upper is None:
            inconclusive_reasons.append("missing_brier_upper")
        elif arm.brier_upper > margins.max_brier:
            rejected_reasons.append("margin_exceeded_brier")

    if rejected_reasons:
        outcome = "rejected"
    elif inconclusive_reasons:
        outcome = "inconclusive"
    else:
        outcome = "qualified_bounded"

    return {
        "arm_id": arm.arm_id,
        "complexity_rank": arm.complexity_rank,
        "evidence_tier": arm.evidence_tier,
        "independent_families": arm.independent_families,
        "outcome": outcome,
        "reasons": [*rejected_reasons, *inconclusive_reasons],
        "limitations": list(arm.limitations),
    }


def evaluate_qualification_card(
    margins: FrozenMargins, arms: tuple[ArmEvaluation, ...]
) -> JsonObject:
    """Evaluate a DM09.3 qualification card without running or promoting models."""
    _validate_margins(margins)
    if not arms:
        raise ValueError("at least one arm is required")
    seen_ids: set[str] = set()
    for arm in arms:
        _validate_arm(arm)
        if arm.arm_id in seen_ids:
            raise ValueError(f"duplicate arm_id: {arm.arm_id}")
        seen_ids.add(arm.arm_id)

    arm_outcomes = [_evaluate_arm(margins, arm) for arm in arms]
    qualified = [
        arm
        for arm, result in zip(arms, arm_outcomes, strict=True)
        if result["outcome"] == "qualified_bounded"
    ]
    if qualified:
        selected = min(qualified, key=lambda item: (item.complexity_rank, item.arm_id))
        selected_arm_id: str | None = selected.arm_id
        card_outcome = "qualified_bounded"
        model_qualification = "bounded_task_config_only"
    elif all(result["outcome"] == "rejected" for result in arm_outcomes):
        selected_arm_id = None
        card_outcome = "rejected"
        model_qualification = "unqualified"
    else:
        selected_arm_id = None
        card_outcome = "inconclusive"
        model_qualification = "unqualified"

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "task_id": margins.task_id,
        "margin_spec_sha256": margins.margin_spec_sha256,
        "min_independent_families": margins.min_independent_families,
        "card_outcome": card_outcome,
        "selected_arm_id": selected_arm_id,
        "arm_outcomes": arm_outcomes,
        "model_qualification": model_qualification,
        "clinical_effectiveness": "unestablished",
        "authority_label": "advisory_candidate",
        "authorises_action": False,
    }
    payload["digest"] = fingerprint(payload)
    return payload
