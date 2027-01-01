"""Bounded frozen-comparison ledger and cascade-attribution evaluator (Track 17 DM09.1).

Deterministic, model-free validator ensuring all comparison arms share the exact
frozen protocol and source identities, preserving every attempted/failed/abstained/
unavailable outcome and missing planned slot in complete denominators, and
attributing fallback successes explicitly to the hybrid cascade arm rather than
the primary arm.

Never executes models or claims clinical or empirical qualification.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject

SCHEMA_VERSION = "dm09.1-frozen-comparison-1"

ArmKind = Literal["rules", "classical", "generative", "decision_only", "hybrid_cascade"]
AttemptStatus = Literal["succeeded", "abstained", "error", "invalid", "timeout", "unavailable"]

VALID_ARM_KINDS: frozenset[str] = frozenset(
    {"rules", "classical", "generative", "decision_only", "hybrid_cascade"}
)
VALID_STATUSES: tuple[AttemptStatus, ...] = (
    "succeeded",
    "abstained",
    "error",
    "invalid",
    "timeout",
    "unavailable",
)
_SHA256_RE = re.compile(r"sha256:[0-9a-f]{64}")


@dataclass(frozen=True, slots=True)
class FrozenComparisonManifest:
    """Immutable manifest binding planned cases, arms, protocol, and source digests."""

    comparison_id: str
    task_id: str
    protocol_sha256: str
    source_manifest_sha256: str
    planned_case_ids: tuple[str, ...]
    arms: tuple[tuple[str, ArmKind], ...]


@dataclass(frozen=True, slots=True)
class ComparisonAttempt:
    """Single planned-slot attempt record in a frozen comparison ledger."""

    case_id: str
    arm_id: str
    protocol_sha256: str
    source_manifest_sha256: str
    status: AttemptStatus
    raw_result_sha256: str | None
    error_code: str | None = None
    fallback_from_arm_id: str | None = None
    fallback_succeeded: bool = False
    material_correct: bool | None = None


def _require_non_empty(value: str, label: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{label} must be a non-empty string")
    return stripped


def _require_sha256(value: str, label: str) -> str:
    if not _SHA256_RE.fullmatch(value):
        raise ValueError(f"{label} must match sha256:<64 lowercase hex>")
    return value


def _validate_manifest(
    manifest: FrozenComparisonManifest,
) -> tuple[frozenset[str], dict[str, ArmKind]]:
    _require_non_empty(manifest.comparison_id, "comparison_id")
    _require_non_empty(manifest.task_id, "task_id")
    _require_sha256(manifest.protocol_sha256, "protocol_sha256")
    _require_sha256(manifest.source_manifest_sha256, "source_manifest_sha256")

    if not manifest.planned_case_ids:
        raise ValueError("planned_case_ids must not be empty (required for arms denominator)")
    case_set: set[str] = set()
    for case_id in manifest.planned_case_ids:
        _require_non_empty(case_id, "planned_case_ids entry")
        if case_id in case_set:
            raise ValueError(f"planned_case_ids contains duplicate case_id: {case_id}")
        case_set.add(case_id)

    if not manifest.arms:
        raise ValueError("arms must not be empty")
    arm_map: dict[str, ArmKind] = {}
    for arm_id, arm_kind in manifest.arms:
        _require_non_empty(arm_id, "arm_id")
        if arm_kind not in VALID_ARM_KINDS:
            raise ValueError(f"unsupported arm_kind: {arm_kind}")
        if arm_id in arm_map:
            raise ValueError(f"duplicate arm_id: {arm_id}")
        arm_map[arm_id] = arm_kind

    return frozenset(case_set), arm_map


def _validate_attempt(
    attempt: ComparisonAttempt,
    manifest: FrozenComparisonManifest,
    case_set: frozenset[str],
    arm_map: dict[str, ArmKind],
) -> None:
    if attempt.case_id not in case_set:
        raise ValueError(f"unknown case_id: {attempt.case_id}")
    if attempt.arm_id not in arm_map:
        raise ValueError(f"unknown arm_id: {attempt.arm_id}")
    if attempt.protocol_sha256 != manifest.protocol_sha256:
        raise ValueError("protocol_sha256 mismatch against frozen manifest")
    if attempt.source_manifest_sha256 != manifest.source_manifest_sha256:
        raise ValueError("source_manifest_sha256 mismatch against frozen manifest")
    if attempt.status not in VALID_STATUSES:
        raise ValueError(f"unsupported status: {attempt.status}")

    if attempt.status == "succeeded":
        if attempt.raw_result_sha256 is None:
            raise ValueError("raw_result_sha256 is required when status is 'succeeded'")
        _require_sha256(attempt.raw_result_sha256, "raw_result_sha256")
    else:
        if attempt.raw_result_sha256 is not None:
            _require_sha256(attempt.raw_result_sha256, "raw_result_sha256")
        if attempt.material_correct is not None:
            raise ValueError("material_correct must be None when status != 'succeeded'")

    if attempt.fallback_from_arm_id is not None:
        if arm_map[attempt.arm_id] != "hybrid_cascade":
            raise ValueError("fallback_from_arm_id is only permitted on hybrid_cascade arms")
        if attempt.fallback_from_arm_id not in arm_map:
            raise ValueError(f"unknown fallback_from_arm_id: {attempt.fallback_from_arm_id}")
        if attempt.fallback_from_arm_id == attempt.arm_id:
            raise ValueError("fallback_from_arm_id must differ from arm_id")

    if attempt.fallback_succeeded and (
        attempt.fallback_from_arm_id is None or attempt.status != "succeeded"
    ):
        raise ValueError(
            "fallback_succeeded requires fallback_from_arm_id and status == 'succeeded'"
        )


def evaluate_frozen_comparison(
    manifest: FrozenComparisonManifest,
    attempts: Sequence[ComparisonAttempt],
) -> JsonObject:
    """Validate a DM09.1 frozen comparison ledger and attribute cascade fallbacks."""
    case_set, arm_map = _validate_manifest(manifest)

    indexed: dict[tuple[str, str], ComparisonAttempt] = {}
    for attempt in attempts:
        _validate_attempt(attempt, manifest, case_set, arm_map)
        key = (attempt.arm_id, attempt.case_id)
        if key in indexed:
            raise ValueError(f"duplicate attempt for (arm_id, case_id): {key}")
        indexed[key] = attempt

    sorted_cases = sorted(case_set)
    sorted_arm_ids = sorted(arm_map.keys())

    missing_slots: list[JsonObject] = []
    arm_summaries: list[JsonObject] = []
    cascade_attributions: list[JsonObject] = []
    attempt_rows: list[JsonObject] = []

    for key in sorted(indexed.keys()):
        row = indexed[key]
        attempt_rows.append(
            {
                "arm_id": row.arm_id,
                "case_id": row.case_id,
                "status": row.status,
                "raw_result_sha256": row.raw_result_sha256,
                "error_code": row.error_code,
                "fallback_from_arm_id": row.fallback_from_arm_id,
                "fallback_succeeded": row.fallback_succeeded,
                "material_correct": row.material_correct,
            }
        )
        if row.fallback_succeeded and row.fallback_from_arm_id is not None:
            cascade_attributions.append(
                {
                    "case_id": row.case_id,
                    "cascade_arm_id": row.arm_id,
                    "fallback_from_arm_id": row.fallback_from_arm_id,
                    "material_correct": row.material_correct,
                    "raw_result_sha256": row.raw_result_sha256,
                }
            )

    for arm_id in sorted_arm_ids:
        status_counts: dict[str, int] = dict.fromkeys(VALID_STATUSES, 0)
        direct_success = 0
        cascade_fallback_success = 0
        direct_only_correct = 0
        material_correct = 0
        material_denom = 0
        attempted_count = 0
        missing_count = 0

        for case_id in sorted_cases:
            row = indexed.get((arm_id, case_id))
            if row is None:
                missing_count += 1
                missing_slots.append({"arm_id": arm_id, "case_id": case_id})
                continue
            attempted_count += 1
            status_counts[row.status] += 1
            if row.status == "succeeded":
                if row.fallback_from_arm_id is not None and row.fallback_succeeded:
                    cascade_fallback_success += 1
                else:
                    direct_success += 1
                    if row.material_correct is True:
                        direct_only_correct += 1
                if row.material_correct is not None:
                    material_denom += 1
                    if row.material_correct:
                        material_correct += 1

        status_counts_json: JsonObject = dict(status_counts.items())
        arm_summaries.append(
            {
                "arm_id": arm_id,
                "arm_kind": arm_map[arm_id],
                "planned_count": len(sorted_cases),
                "attempted_count": attempted_count,
                "missing_count": missing_count,
                "status_counts": status_counts_json,
                "direct_success_count": direct_success,
                "cascade_fallback_success_count": cascade_fallback_success,
                "direct_only_correct_count": direct_only_correct,
                "material_correct_count": material_correct,
                "material_correct_denominator": material_denom,
            }
        )

    total_planned = len(sorted_cases) * len(sorted_arm_ids)
    total_missing = len(missing_slots)

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "comparison_id": manifest.comparison_id,
        "task_id": manifest.task_id,
        "protocol_sha256": manifest.protocol_sha256,
        "source_manifest_sha256": manifest.source_manifest_sha256,
        "total_planned_slots": total_planned,
        "total_attempted_slots": len(indexed),
        "total_missing_slots": total_missing,
        "ledger_complete": total_missing == 0,
        "arms": arm_summaries,
        "cascade_attributions": cascade_attributions,
        "missing_slots": missing_slots,
        "attempts": attempt_rows,
        "actual_model_execution": False,
        "model_qualification": "unqualified",
        "clinical_effectiveness": "unestablished",
        "authority_label": "advisory_candidate",
        "authorises_action": False,
    }
    payload["digest"] = fingerprint(payload)
    return payload
