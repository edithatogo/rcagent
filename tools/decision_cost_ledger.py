"""Paired analysis and cost ledger for Track 17 decision models (DM08.3)."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Literal

ArmCode = Literal["R", "C", "G", "D", "H"]
_VALID_ARMS: frozenset[str] = frozenset({"R", "C", "G", "D", "H"})

_OPTIONAL_NUMERIC_FIELDS: tuple[str, ...] = (
    "cold_latency_ms",
    "warm_latency_ms",
    "queue_wait_ms",
    "preprocessing_ms",
    "ram_mb",
    "vram_mb",
    "human_review_seconds",
)


def _validate_optional_non_negative(name: str, value: object) -> None:
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a non-negative float or None")
    if not math.isfinite(value) or value < 0.0:
        raise ValueError(f"{name} must be finite and >= 0.0")


def _validate_non_negative_int(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a non-negative int")
    if value < 0:
        raise ValueError(f"{name} must be >= 0")


def _require_bool(name: str, value: object) -> None:
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be a bool")


def _require_number(value: object, message: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(message)
    return float(value)


def percentile(values: Sequence[float], q: float) -> float | None:
    """Return the linear-interpolated percentile in [0, 100], or None if empty."""
    q_val = _require_number(q, "q must be a float in [0, 100]")
    if not math.isfinite(q_val) or q_val < 0.0 or q_val > 100.0:
        raise ValueError("q must be finite and within [0, 100]")
    if not values:
        return None
    cleaned: list[float] = []
    for item in values:
        fval = _require_number(item, "percentile values must be numeric")
        if not math.isfinite(fval):
            raise ValueError("percentile values must be finite")
        cleaned.append(fval)
    cleaned.sort()
    if len(cleaned) == 1:
        return cleaned[0]
    rank = (q_val / 100.0) * (len(cleaned) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    weight = rank - low
    return cleaned[low] + (cleaned[high] - cleaned[low]) * weight


@dataclass(frozen=True, slots=True)
class ResourceSample:
    """Single attempt's measured latency, resource, error, and review-burden sample."""

    cold_latency_ms: float | None = None
    warm_latency_ms: float | None = None
    queue_wait_ms: float | None = None
    preprocessing_ms: float | None = None
    ram_mb: float | None = None
    vram_mb: float | None = None
    retries: int = 0
    errored: bool = False
    fell_back: bool = False
    human_review_seconds: float | None = None

    def __post_init__(self) -> None:
        _validate_optional_non_negative("cold_latency_ms", self.cold_latency_ms)
        _validate_optional_non_negative("warm_latency_ms", self.warm_latency_ms)
        _validate_optional_non_negative("queue_wait_ms", self.queue_wait_ms)
        _validate_optional_non_negative("preprocessing_ms", self.preprocessing_ms)
        _validate_optional_non_negative("ram_mb", self.ram_mb)
        _validate_optional_non_negative("vram_mb", self.vram_mb)
        _validate_optional_non_negative("human_review_seconds", self.human_review_seconds)
        _validate_non_negative_int("retries", self.retries)
        _require_bool("errored", self.errored)
        _require_bool("fell_back", self.fell_back)


@dataclass(frozen=True, slots=True)
class PairedArmPlan:
    """Frozen analysis plan metadata for a single R/C/G/D/H arm or ablation."""

    arm: ArmCode
    arm_label: str
    is_ablation: bool
    primary_metrics: tuple[str, ...]
    exploratory_metrics: tuple[str, ...]
    subgroup_scope: str
    multiplicity_adjustment: str
    stopping_rule: str
    exclusion_rule: str
    case_family_id: str

    def __post_init__(self) -> None:
        if self.arm not in _VALID_ARMS:
            raise ValueError(f"Unsupported arm code: {self.arm!r}")
        if not self.arm_label.strip():
            raise ValueError("arm_label must be non-empty")
        _require_bool("is_ablation", self.is_ablation)
        if not self.primary_metrics:
            raise ValueError("primary_metrics must be non-empty")


@dataclass(frozen=True, slots=True)
class ArmCostSummary:
    """Aggregated cost, latency percentile, error, and review-burden summary."""

    arm: ArmCode
    attempt_count: int
    error_count: int
    retry_total: int
    fallback_count: int
    cold_p50_ms: float | None
    cold_p95_ms: float | None
    cold_p99_ms: float | None
    warm_p50_ms: float | None
    warm_p95_ms: float | None
    warm_p99_ms: float | None
    queue_p50_ms: float | None
    queue_p95_ms: float | None
    preprocessing_p50_ms: float | None
    preprocessing_p95_ms: float | None
    ram_peak_mb: float | None
    vram_peak_mb: float | None
    human_review_total_seconds: float | None
    human_review_mean_seconds: float | None
    unmeasured_fields: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class PairedCostLedger:
    """Frozen paired analysis plan paired with deterministic cost summaries."""

    plans: tuple[PairedArmPlan, ...]
    summaries: tuple[ArmCostSummary, ...]
    ledger_digest: str


def _collect(samples: Sequence[ResourceSample], attr: str) -> list[float]:
    values: list[float] = []
    for sample in samples:
        raw: float | None = getattr(sample, attr)
        if raw is not None:
            values.append(float(raw))
    return values


def summarise_arm_cost(arm: ArmCode, samples: Sequence[ResourceSample]) -> ArmCostSummary:
    """Summarise resource and error observations without inventing missing zeros."""
    if arm not in _VALID_ARMS:
        raise ValueError(f"Unsupported arm code: {arm!r}")
    cold = _collect(samples, "cold_latency_ms")
    warm = _collect(samples, "warm_latency_ms")
    queue = _collect(samples, "queue_wait_ms")
    preproc = _collect(samples, "preprocessing_ms")
    ram = _collect(samples, "ram_mb")
    vram = _collect(samples, "vram_mb")
    review = _collect(samples, "human_review_seconds")

    unmeasured: list[str] = []
    for field_name in _OPTIONAL_NUMERIC_FIELDS:
        if not _collect(samples, field_name):
            unmeasured.append(field_name)

    return ArmCostSummary(
        arm=arm,
        attempt_count=len(samples),
        error_count=sum(1 for s in samples if s.errored),
        retry_total=sum(s.retries for s in samples),
        fallback_count=sum(1 for s in samples if s.fell_back),
        cold_p50_ms=percentile(cold, 50.0),
        cold_p95_ms=percentile(cold, 95.0),
        cold_p99_ms=percentile(cold, 99.0),
        warm_p50_ms=percentile(warm, 50.0),
        warm_p95_ms=percentile(warm, 95.0),
        warm_p99_ms=percentile(warm, 99.0),
        queue_p50_ms=percentile(queue, 50.0),
        queue_p95_ms=percentile(queue, 95.0),
        preprocessing_p50_ms=percentile(preproc, 50.0),
        preprocessing_p95_ms=percentile(preproc, 95.0),
        ram_peak_mb=max(ram) if ram else None,
        vram_peak_mb=max(vram) if vram else None,
        human_review_total_seconds=sum(review) if review else None,
        human_review_mean_seconds=(sum(review) / len(review)) if review else None,
        unmeasured_fields=tuple(sorted(unmeasured)),
    )


def build_paired_cost_ledger(
    plans: Sequence[PairedArmPlan],
    samples_by_arm: Mapping[ArmCode, Sequence[ResourceSample]],
) -> PairedCostLedger:
    """Validate registered arms, preserve zero-attempt denominators, and digest canonically."""
    if not plans:
        raise ValueError("plans must be non-empty")
    seen_arms: set[ArmCode] = set()
    for plan in plans:
        if plan.arm in seen_arms:
            raise ValueError(f"Duplicate arm plan: {plan.arm!r}")
        seen_arms.add(plan.arm)

    for arm in samples_by_arm:
        if arm not in seen_arms:
            raise ValueError(f"Samples provided for unregistered arm: {arm!r}")

    ordered_plans = tuple(sorted(plans, key=lambda p: p.arm))
    summaries = tuple(
        summarise_arm_cost(plan.arm, samples_by_arm.get(plan.arm, ())) for plan in ordered_plans
    )
    payload = {
        "plans": [asdict(p) for p in ordered_plans],
        "summaries": [asdict(s) for s in summaries],
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = f"sha256:{hashlib.sha256(encoded).hexdigest()}"
    return PairedCostLedger(plans=ordered_plans, summaries=summaries, ledger_digest=digest)
