"""Tests for DM08.3 paired analysis and cost ledger."""

from __future__ import annotations

import math

import pytest

from tools.decision_cost_ledger import (
    ArmCode,
    PairedArmPlan,
    ResourceSample,
    build_paired_cost_ledger,
    percentile,
    summarise_arm_cost,
)


def _sample(
    *,
    cold_latency_ms: float | None = 100.0,
    warm_latency_ms: float | None = 20.0,
    queue_wait_ms: float | None = 5.0,
    preprocessing_ms: float | None = 2.0,
    ram_mb: float | None = 256.0,
    vram_mb: float | None = None,
    retries: int = 0,
    errored: bool = False,
    fell_back: bool = False,
    human_review_seconds: float | None = 10.0,
) -> ResourceSample:
    return ResourceSample(
        cold_latency_ms=cold_latency_ms,
        warm_latency_ms=warm_latency_ms,
        queue_wait_ms=queue_wait_ms,
        preprocessing_ms=preprocessing_ms,
        ram_mb=ram_mb,
        vram_mb=vram_mb,
        retries=retries,
        errored=errored,
        fell_back=fell_back,
        human_review_seconds=human_review_seconds,
    )


def _plan(arm: ArmCode = "R", *, is_ablation: bool = False) -> PairedArmPlan:
    return PairedArmPlan(
        arm=arm,
        arm_label=f"arm-{arm}",
        is_ablation=is_ablation,
        primary_metrics=("material_error_rate", "severe_event_fnr"),
        exploratory_metrics=("warm_p95_ms", "human_review_mean_seconds"),
        subgroup_scope="all-synthetic-families",
        multiplicity_adjustment="holm-bonferroni",
        stopping_rule="fixed-sample-freeze",
        exclusion_rule="exclude-only-corrupt-input",
        case_family_id="fam-001",
    )


class TestPercentile:
    def test_empty_returns_none(self) -> None:
        assert percentile([], 50.0) is None

    def test_single_value(self) -> None:
        assert percentile([42.0], 95.0) == 42.0

    def test_linear_interpolation(self) -> None:
        assert percentile([10.0, 20.0, 30.0, 40.0], 50.0) == pytest.approx(25.0)
        assert percentile([10.0, 20.0, 30.0, 40.0], 95.0) == pytest.approx(38.5)
        assert percentile([10.0, 20.0, 30.0, 40.0], 99.0) == pytest.approx(39.7)

    def test_rejects_out_of_range_or_non_finite(self) -> None:
        with pytest.raises(ValueError):
            percentile([1.0], -1.0)
        with pytest.raises(ValueError):
            percentile([1.0], 101.0)
        with pytest.raises(ValueError):
            percentile([math.nan], 50.0)
        with pytest.raises(ValueError):
            percentile([math.inf], 50.0)


class TestResourceSampleValidation:
    def test_rejects_negative_values(self) -> None:
        with pytest.raises(ValueError):
            _sample(cold_latency_ms=-0.1)
        with pytest.raises(ValueError):
            _sample(retries=-1)

    def test_rejects_bool_as_int(self) -> None:
        with pytest.raises(TypeError):
            ResourceSample(
                cold_latency_ms=1.0,
                warm_latency_ms=1.0,
                queue_wait_ms=None,
                preprocessing_ms=None,
                ram_mb=None,
                vram_mb=None,
                retries=True,  # type: ignore[arg-type]
                errored=False,
                fell_back=False,
                human_review_seconds=None,
            )


class TestSummariseArmCost:
    def test_empty_samples_preserves_unmeasured_fields(self) -> None:
        summary = summarise_arm_cost("D", [])
        assert summary.attempt_count == 0
        assert summary.error_count == 0
        assert summary.warm_p50_ms is None
        assert summary.ram_peak_mb is None
        assert summary.vram_peak_mb is None
        assert summary.human_review_mean_seconds is None
        assert "warm_latency_ms" in summary.unmeasured_fields
        assert "vram_mb" in summary.unmeasured_fields

    def test_computes_percentiles_peaks_and_error_counts(self) -> None:
        samples = [
            _sample(
                cold_latency_ms=100.0,
                warm_latency_ms=10.0,
                ram_mb=128.0,
                retries=1,
                errored=False,
                fell_back=False,
                human_review_seconds=12.0,
            ),
            _sample(
                cold_latency_ms=200.0,
                warm_latency_ms=20.0,
                ram_mb=256.0,
                retries=0,
                errored=True,
                fell_back=True,
                human_review_seconds=24.0,
            ),
            _sample(
                cold_latency_ms=300.0,
                warm_latency_ms=30.0,
                ram_mb=192.0,
                retries=2,
                errored=False,
                fell_back=False,
                human_review_seconds=None,
            ),
        ]
        summary = summarise_arm_cost("H", samples)
        assert summary.attempt_count == 3
        assert summary.error_count == 1
        assert summary.retry_total == 3
        assert summary.fallback_count == 1
        assert summary.cold_p50_ms == pytest.approx(200.0)
        assert summary.warm_p50_ms == pytest.approx(20.0)
        assert summary.ram_peak_mb == 256.0
        assert summary.vram_peak_mb is None
        assert "vram_mb" in summary.unmeasured_fields
        assert summary.human_review_total_seconds == pytest.approx(36.0)
        assert summary.human_review_mean_seconds == pytest.approx(18.0)


class TestBuildPairedCostLedger:
    def test_rejects_empty_plans(self) -> None:
        with pytest.raises(ValueError):
            build_paired_cost_ledger([], {})

    def test_rejects_duplicate_arm_plans(self) -> None:
        with pytest.raises(ValueError):
            build_paired_cost_ledger([_plan("R"), _plan("R")], {})

    def test_rejects_unregistered_arm_samples(self) -> None:
        with pytest.raises(ValueError):
            build_paired_cost_ledger([_plan("R")], {"G": [_sample()]})

    def test_deterministic_digest_and_preserves_unmeasured_arm(self) -> None:
        plans = [_plan("R"), _plan("C"), _plan("G"), _plan("D"), _plan("H")]
        samples: dict[ArmCode, list[ResourceSample]] = {
            "R": [_sample(warm_latency_ms=5.0)],
            "D": [_sample(warm_latency_ms=15.0)],
        }
        ledger_a = build_paired_cost_ledger(plans, samples)
        ledger_b = build_paired_cost_ledger(plans, samples)
        assert ledger_a.ledger_digest == ledger_b.ledger_digest
        assert ledger_a.ledger_digest.startswith("sha256:")
        assert len(ledger_a.summaries) == 5
        by_arm = {s.arm: s for s in ledger_a.summaries}
        assert by_arm["G"].attempt_count == 0
        assert by_arm["R"].attempt_count == 1
