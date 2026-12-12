"""Synthetic CTG contracts; no image or model dependency is imported here."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol, TypedDict

from tools.faw09_d2_clock import ClockInterpretation

SampleStatus = Literal["observed", "missing", "ambiguous"]
Affine = tuple[float, float, float, float, float, float]
Region = tuple[float, float, float, float]


@dataclass(frozen=True)
class Calibration:
    source_sha256: str
    paper_speed_cm_min: float | None
    pixels_per_cm: float | None
    fhr_min_bpm: float | None
    fhr_max_bpm: float | None
    x_start: float
    x_end: float
    fhr_top: float
    fhr_bottom: float
    toco_top: float
    toco_bottom: float
    confidence: float
    axes_visible: bool
    evidence_ref: str
    affine: Affine = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
    toco_max: float = 100.0


@dataclass(frozen=True)
class StickerAnnotation:
    source_sha256: str
    region: Region
    text: str
    author_role: Literal["midwife", "obstetrician"]
    recorded_at: str = "unknown"
    available_at: str = "unknown"


@dataclass(frozen=True)
class PanelReview:
    source_sha256: str
    text: str
    reviewed_at: str = "unknown"


class ChannelEvidence(TypedDict):
    units: Literal["bpm", "relative"]
    values: list[float | None]
    sample_status: list[SampleStatus]
    sample_count: int
    missing_samples: int
    ambiguous_samples: int
    signal_loss_percent: float
    ambiguous_percent: float


class WaveformEvidence(TypedDict):
    sample_rate_hz: Literal[4]
    relative_time_origin: Literal["first_digitized_sample"]
    relative_seconds: list[float]
    effective_pixel_rate_hz: float
    output_oversamples_pixels: bool
    fhr: ChannelEvidence
    toco: ChannelEvidence
    waveform_sha256: str


class SourceEvidence(TypedDict):
    source_sha256: str
    byte_count: int
    media_type: str
    data_class: Literal["generated_synthetic"]


class CalibrationEvidence(TypedDict):
    status: Literal["accepted", "rejected", "missing"]
    confidence: float | None
    confidence_basis: Literal["caller_declared_not_probability"]
    parameters: dict[str, object] | None
    calibration_sha256: str | None


class TimeEvidence(TypedDict):
    anchor: ClockInterpretation
    strip_offset_seconds: float
    clock_correction_seconds: float
    correction_evidence_ref: str | None
    start_utc: str | None
    status: Literal["resolved", "unresolved"]


class DecelerationFeature(TypedDict):
    start_seconds: float
    end_seconds: float
    nadir_bpm: float


class CtgFeatureScores(TypedDict):
    baseline_bpm: float | None
    variability_bpm: float | None
    decelerations: list[DecelerationFeature] | None
    acidosis_risk: float | None
    risk_endpoint: str | None


@dataclass(frozen=True)
class CtgModelInput:
    """Only raster-derived technical evidence; no narrative or outcome context."""

    sample_rate_hz: int
    fhr_bpm: tuple[float | None, ...]
    toco_relative: tuple[float | None, ...]
    fhr_status: tuple[SampleStatus, ...]
    toco_status: tuple[SampleStatus, ...]
    effective_pixel_rate_hz: float
    input_sha256: str


@dataclass(frozen=True)
class CtgModelSpec:
    repository_revision: str
    weights_sha256: str
    preprocessing_revision: str
    sample_rate_hz: int
    window_samples: int
    endpoint: str


class CtgFeatureModel(Protocol):
    """Future separately qualified backends; the digitiser never invokes this."""

    @property
    def spec(self) -> CtgModelSpec: ...

    def extract(self, waveform: CtgModelInput) -> CtgFeatureScores: ...


class ModelEvidence(TypedDict):
    status: Literal["not_run"]
    reason: Literal["no_qualified_backend"]
    model_identity: None
    features: CtgFeatureScores


class StickerEvidence(TypedDict):
    source_sha256: str
    region: Region
    text: str
    author_role: Literal["midwife", "obstetrician"]
    recorded_at: ClockInterpretation
    available_at: ClockInterpretation
    verification: Literal["caller_transcription_unverified"]


class PanelEvidence(TypedDict):
    source_sha256: str
    text: str
    reviewed_at: ClockInterpretation
    verification: Literal["caller_appraisal_unverified"]


class OverlayEvidence(TypedDict):
    source_sha256: str
    calibration_sha256: str
    waveform_sha256: str
    overlay_sha256: str
    renderer: str
    verification: Literal["visual_review_required"]


class CtgEvidenceReceipt(TypedDict):
    schema_version: Literal["ctg-evidence-0.1"]
    algorithm_version: Literal["synthetic-affine-dark-ink-0.1"]
    status: Literal["accepted_synthetic", "negative_evidence"]
    reasons: list[str]
    source: SourceEvidence
    calibration: CalibrationEvidence
    timing: TimeEvidence
    waveform: WaveformEvidence | None
    model: ModelEvidence
    contemporaneous_annotations: list[StickerEvidence]
    retrospective_panel_review: list[PanelEvidence]
    overlay: OverlayEvidence | None
    clinical_interpretation: Literal["disabled"]
    receipt_sha256: str


@dataclass(frozen=True)
class CtgResult:
    receipt: CtgEvidenceReceipt
    overlay_png: bytes | None
