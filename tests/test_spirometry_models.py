"""The model port cannot promote signals into technical or clinical decisions."""

from __future__ import annotations

from dataclasses import replace

import pytest

from adapters.spirometry_evidence.models import (
    ModelAssessment,
    ModelCurve,
    ModelIdentity,
    ModelInput,
    ModelSignal,
    SpirometryModelPort,
)


def identity() -> ModelIdentity:
    return ModelIdentity("synthetic-model", "revision-1", "a" * 64, "MIT", "test", "1", "b" * 64)


def test_plugin_contract_retains_digests_without_running_a_real_model() -> None:
    class SyntheticPlugin:
        def describe(self) -> ModelIdentity:
            return identity()

        def assess(self, inputs: ModelInput) -> ModelAssessment:
            return ModelAssessment(
                self.describe(), inputs.source_sha256, inputs.extraction_sha256, (), "abstained"
            )

    port: SpirometryModelPort = SyntheticPlugin()
    inputs = ModelInput(
        "c" * 64,
        "d" * 64,
        (ModelCurve("synthetic-1", "pre", "volume_time", ((0.0, 0.0), (1.0, 2.0))),),
    )
    result = port.assess(inputs)
    assert result.status == "abstained"
    assert result.source_sha256 == inputs.source_sha256
    assert result.extraction_sha256 == inputs.extraction_sha256
    assert result.clinical_qualification == "none"


@pytest.mark.parametrize("score", [float("nan"), float("inf"), -0.1, 1.1, True])
def test_model_score_is_bounded_and_cannot_be_nonfinite(score: float) -> None:
    with pytest.raises(ValueError, match="score must be finite"):
        ModelSignal("artefact_candidate", score)


@pytest.mark.parametrize("score", [None, 0.0, 0.5, 1.0])
def test_valid_scores_remain_unqualified_signals(score: float | None) -> None:
    signal = ModelSignal("artefact_candidate", score)
    assessment = ModelAssessment(identity(), "c" * 64, "d" * 64, (signal,), "research_signal")
    assert assessment.signals == (signal,)
    assert assessment.clinical_qualification == "none"


def test_contradictory_abstentions_and_duplicate_signals_fail() -> None:
    signal = ModelSignal("low_volume_candidate")
    with pytest.raises(ValueError, match="abstention must have no signals"):
        ModelAssessment(identity(), "c" * 64, "d" * 64, (signal,), "abstained")
    with pytest.raises(ValueError, match="research result must have signals"):
        ModelAssessment(identity(), "c" * 64, "d" * 64, (), "research_signal")
    with pytest.raises(ValueError, match="duplicate signals"):
        ModelAssessment(identity(), "c" * 64, "d" * 64, (signal, signal), "research_signal")


@pytest.mark.parametrize("digest", ["", "a" * 63, "G" * 64, "A" * 64])
def test_invalid_model_identity_is_rejected(digest: str) -> None:
    with pytest.raises(ValueError, match="SHA-256"):
        replace(identity(), weights_sha256=digest)


def test_model_curve_origin_is_preserved_and_points_are_bounded() -> None:
    curve = ModelCurve("synthetic-1", "post", "flow_volume", ((0.0, 0.0), (1.0, 2.0)))
    assert curve.origin == "digitised_scan"
    with pytest.raises(ValueError, match="2 to 20000"):
        replace(curve, points=())
    with pytest.raises(ValueError, match="finite numbers"):
        replace(curve, points=((0.0, 0.0), (1.0, float("nan"))))
    with pytest.raises(ValueError, match="1 to 64"):
        ModelInput("c" * 64, "d" * 64, ())
    with pytest.raises(ValueError, match="bounded identifier"):
        replace(identity(), model_id="invalid identifier\n")
