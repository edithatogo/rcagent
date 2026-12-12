"""Typed source-linked receipt and explicit supplemental evidence declarations."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal, TypeGuard

from . import ADAPTER_VERSION
from .extraction import ExtractionResult, Phase
from .models import ModelAssessment, require_digest, require_identifier
from .quality import CurveDiagnostics, Estimate, OperatorObservations, SessionQuality
from .reference import (
    BronchodilatorAssessment,
    PatternAssessment,
    ReferenceValues,
    assess_bronchodilator,
    assess_pattern,
)
from .serialization import canonical_json, digest


def _typed(value: object, expected: type[object], label: str) -> None:
    if not isinstance(value, expected):
        raise ValueError(f"{label} has an invalid type")


def _tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return isinstance(value, tuple)


def _items(value: object, expected: type[object], label: str, maximum: int) -> None:
    if not _tuple(value) or len(value) > maximum:
        raise ValueError(f"{label} must be a bounded immutable tuple")
    for item in value:
        _typed(item, expected, label)


def _phase(value: object) -> None:
    if value not in ("pre", "post"):
        raise ValueError("phase must be pre or post")


def _finite(value: object, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number")


@dataclass(frozen=True)
class QualityEvidence:
    """Caller-supplied synthetic observer/device evidence, never inferred from pixels."""

    manoeuvre_id: str
    phase: Phase
    evidence_id: str
    source_sha256: str
    baseline_complete: bool = False
    time_zero_s: float | None = None
    observations: OperatorObservations = field(default_factory=OperatorObservations)
    bev_l: Estimate | None = None
    expiration_s: Estimate | None = None
    last_second_change_l: Estimate | None = None
    fivc_l: Estimate | None = None

    def __post_init__(self) -> None:
        require_identifier(self.manoeuvre_id, "manoeuvre identity")
        require_identifier(self.evidence_id, "supplemental evidence identity")
        require_digest(self.source_sha256, "supplemental source identity")
        _phase(self.phase)
        _typed(self.baseline_complete, bool, "baseline completeness")
        _typed(self.observations, OperatorObservations, "operator observations")
        if self.time_zero_s is not None:
            _finite(self.time_zero_s, "time zero")
        for value in (self.bev_l, self.expiration_s, self.last_second_change_l, self.fivc_l):
            if value is not None:
                _typed(value, Estimate, "supplemental measurement")
                if value.value < 0:
                    raise ValueError("supplemental measurements must be nonnegative")


@dataclass(frozen=True)
class SessionDeclaration:
    """Explicit source evidence for inventory and order; source layout is not order."""

    phase: Phase
    manoeuvre_order: tuple[str, ...]
    evidence_id: str
    source_sha256: str
    complete_inventory: bool = False

    def __post_init__(self) -> None:
        _phase(self.phase)
        require_identifier(self.evidence_id, "inventory evidence identity")
        require_digest(self.source_sha256, "inventory source identity")
        _typed(self.complete_inventory, bool, "inventory completeness")
        _items(self.manoeuvre_order, str, "manoeuvre order", 64)
        if not self.manoeuvre_order or len(set(self.manoeuvre_order)) != len(self.manoeuvre_order):
            raise ValueError("manoeuvre order must be nonempty and unique")
        for identifier in self.manoeuvre_order:
            require_identifier(identifier, "ordered manoeuvre identity")


@dataclass(frozen=True)
class CurveEvidence:
    manoeuvre_id: str
    phase: Phase
    diagnostics: CurveDiagnostics | None
    unavailable_reason: str | None = None
    flow_volume_pef_l_s: Estimate | None = None
    flow_volume_span_l: Estimate | None = None
    geometry_flags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        require_identifier(self.manoeuvre_id, "curve manoeuvre identity")
        _phase(self.phase)
        if self.diagnostics is not None:
            _typed(self.diagnostics, CurveDiagnostics, "curve diagnostics")
            if self.unavailable_reason is not None:
                raise ValueError("available curve diagnostics cannot have an unavailable reason")
        elif self.unavailable_reason is None:
            raise ValueError("unavailable curve diagnostics require a reason")
        if self.unavailable_reason is not None:
            require_identifier(self.unavailable_reason, "curve unavailable reason")
        for value in (self.flow_volume_pef_l_s, self.flow_volume_span_l):
            if value is not None:
                _typed(value, Estimate, "flow-volume estimate")
        _items(self.geometry_flags, str, "geometric candidate flags", 16)


@dataclass(frozen=True)
class MeasurementDiscrepancy:
    manoeuvre_id: str
    phase: Phase
    metric: str
    printed: Estimate
    curve: Estimate
    status: Literal["review_required"] = "review_required"

    def __post_init__(self) -> None:
        require_identifier(self.manoeuvre_id, "discrepancy manoeuvre identity")
        _phase(self.phase)
        if (
            self.metric not in ("FEV1", "FVC", "FEV1/FVC", "PEF")
            or self.status != "review_required"
        ):
            raise ValueError("discrepancy metric or review state is invalid")
        _typed(self.printed, Estimate, "printed estimate")
        _typed(self.curve, Estimate, "curve estimate")


@dataclass(frozen=True)
class ExecutionIdentity:
    python_version: str
    pillow_version: str
    pypdfium2_version: str
    adapter_version: str = ADAPTER_VERSION
    technical_rules: str = "ATS-ERS-2019-tables-7-10-bounded-v1"
    pattern_rules: str = "ERS-ATS-2022-LLN-bounded-v1"

    def __post_init__(self) -> None:
        for value in (
            self.python_version,
            self.pillow_version,
            self.pypdfium2_version,
            self.adapter_version,
            self.technical_rules,
            self.pattern_rules,
        ):
            require_identifier(value, "execution version identity")


@dataclass(frozen=True)
class SpirometryEvidenceReceipt:
    extraction: ExtractionResult
    curves: tuple[CurveEvidence, ...]
    sessions: tuple[SessionQuality, ...]
    patterns: tuple[PatternAssessment, ...]
    discrepancies: tuple[MeasurementDiscrepancy, ...]
    execution: ExecutionIdentity
    analysis_configuration_sha256: str
    supplemental_quality: tuple[QualityEvidence, ...] = ()
    session_declarations: tuple[SessionDeclaration, ...] = ()
    reference: ReferenceValues | None = None
    bronchodilator: BronchodilatorAssessment | None = None
    bronchodilator_comparable: bool = False
    model_assessments: tuple[ModelAssessment, ...] = ()
    limitations: tuple[str, ...] = ()
    schema_version: Literal["1.0"] = "1.0"
    data_class: Literal["generated_synthetic"] = "generated_synthetic"
    clinician_interpretation: Literal["not_performed"] = "not_performed"
    clinical_qualification: Literal["none"] = "none"
    requires_authorised_review: Literal[True] = True

    def __post_init__(self) -> None:
        if self.schema_version != "1.0" or self.data_class != "generated_synthetic":
            raise ValueError("unsupported receipt schema or data class")
        if (
            self.clinician_interpretation != "not_performed"
            or self.clinical_qualification != "none"
            or self.requires_authorised_review is not True
        ):
            raise ValueError("receipt cannot grant clinical authority or remove review")
        _typed(self.extraction, ExtractionResult, "extraction result")
        if self.extraction.data_class != self.data_class:
            raise ValueError("extraction data class differs from receipt")
        for value in (
            self.extraction.source_sha256,
            self.extraction.render_sha256,
            self.extraction.configuration_sha256,
            self.analysis_configuration_sha256,
        ):
            require_digest(value, "receipt source/configuration identity")
        _typed(self.execution, ExecutionIdentity, "execution identity")
        _items(self.curves, CurveEvidence, "curve diagnostics", 32)
        _items(self.sessions, SessionQuality, "sessions", 2)
        _items(self.patterns, PatternAssessment, "patterns", 2)
        _items(self.discrepancies, MeasurementDiscrepancy, "discrepancies", 128)
        _items(self.supplemental_quality, QualityEvidence, "supplemental quality", 64)
        _items(self.session_declarations, SessionDeclaration, "session declarations", 2)
        _items(self.model_assessments, ModelAssessment, "model assessments", 4)
        _items(self.limitations, str, "limitations", 256)
        if self.reference is not None:
            _typed(self.reference, ReferenceValues, "reference values")
        if self.bronchodilator is not None:
            _typed(self.bronchodilator, BronchodilatorAssessment, "bronchodilator assessment")
        _typed(self.bronchodilator_comparable, bool, "bronchodilator comparability")
        phase_ids = tuple(session.phase for session in self.sessions)
        if len(phase_ids) != len(set(phase_ids)) or not phase_ids:
            raise ValueError("receipt sessions must have unique phases")
        if tuple(pattern.phase for pattern in self.patterns) != phase_ids:
            raise ValueError("receipt patterns must match the assessed phases")
        if self.patterns != tuple(
            assess_pattern(session, self.reference) for session in self.sessions
        ):
            raise ValueError("receipt patterns differ from the deterministic reference assessment")
        curve_ids = {(curve.phase, curve.manoeuvre_id) for curve in self.extraction.curves}
        if set(phase_ids) != {phase for phase, _ in curve_ids}:
            raise ValueError("receipt sessions must cover every extracted phase")
        supplemental_ids = [(item.phase, item.manoeuvre_id) for item in self.supplemental_quality]
        if (
            len(set(supplemental_ids)) != len(supplemental_ids)
            or not set(supplemental_ids) <= curve_ids
        ):
            raise ValueError("supplemental quality identities are absent or duplicated")
        if any(item.phase not in phase_ids for item in self.session_declarations):
            raise ValueError("session declaration refers to an absent phase")
        if any(
            value.association == "manoeuvre" and (value.phase, value.manoeuvre_id) not in curve_ids
            for value in self.extraction.printed_values
        ):
            raise ValueError("printed manoeuvre table refers to an absent source trace")
        diagnostic_ids = [(item.phase, item.manoeuvre_id) for item in self.curves]
        if len(diagnostic_ids) != len(curve_ids) or set(diagnostic_ids) != curve_ids:
            raise ValueError("curve diagnostics must match the unique source manoeuvres")
        for diagnostic in self.curves:
            if (diagnostic.phase, diagnostic.manoeuvre_id) not in curve_ids:
                raise ValueError("curve diagnostics refer to an absent source manoeuvre")
        for session in self.sessions:
            for assessment in session.manoeuvres:
                if (
                    assessment.phase != session.phase
                    or (assessment.phase, assessment.manoeuvre_id) not in curve_ids
                ):
                    raise ValueError("technical assessment refers to an absent source manoeuvre")
            actual_ids = tuple(item.manoeuvre_id for item in session.manoeuvres)
            expected_ids = {identifier for phase, identifier in curve_ids if phase == session.phase}
            if len(actual_ids) != len(expected_ids) or set(actual_ids) != expected_ids:
                raise ValueError("technical session inventory differs from the source manoeuvres")
            declarations = tuple(
                item for item in self.session_declarations if item.phase == session.phase
            )
            if len(declarations) > 1:
                raise ValueError("receipt contains duplicate session declarations")
            declaration = declarations[0] if declarations else None
            if declaration is not None and declaration.manoeuvre_order != actual_ids:
                raise ValueError("technical session order differs from its declaration")
            if session.complete_inventory != bool(declaration and declaration.complete_inventory):
                raise ValueError("session completeness differs from its source declaration")
            if session.acquisition_order_confirmed != (declaration is not None):
                raise ValueError("session acquisition order lacks a matching declaration")
        for item in self.discrepancies:
            if (item.phase, item.manoeuvre_id) not in curve_ids:
                raise ValueError("discrepancy refers to an absent source manoeuvre")
        phases = {session.phase: session for session in self.sessions}
        expected_response = (
            assess_bronchodilator(
                phases["pre"],
                phases["post"],
                self.reference,
                comparable=self.bronchodilator_comparable,
            )
            if "pre" in phases and "post" in phases
            else None
        )
        if self.bronchodilator != expected_response:
            raise ValueError("receipt bronchodilator assessment differs from its evidence")
        age = self.sessions[0].age_years
        if any(session.age_years != age for session in self.sessions):
            raise ValueError("receipt sessions have different age contexts")
        if self.analysis_configuration_sha256 != digest(
            {
                "age_years": float(age),
                "supplemental_quality": self.supplemental_quality,
                "session_declarations": self.session_declarations,
                "reference": self.reference,
                "bronchodilator_comparable": self.bronchodilator_comparable,
            }
        ):
            raise ValueError("analysis configuration digest differs from the retained evidence")
        for model in self.model_assessments:
            if (
                model.source_sha256 != self.extraction.source_sha256
                or model.extraction_sha256 != self.extraction_sha256
            ):
                raise ValueError(
                    "model assessment is bound to different source or extraction bytes"
                )
        # Exercise the complete JSON boundary now, not only when writing a file.
        _ = canonical_json(self)

    @property
    def extraction_sha256(self) -> str:
        return digest(self.extraction)

    @property
    def receipt_sha256(self) -> str:
        return digest(self)

    def to_json(self) -> str:
        return canonical_json(self) + "\n"
