"""A research model port, without a runner, checkpoints, downloads or diagnosis.

SpiroLLM consumes native time series, not paper images. Its code licence and
unverified checkpoint are described in docs/adr/spirometry-adapter.md. This
contract does not admit that model or enforce isolation of a caller's plugin.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Literal, Protocol, TypeGuard

SignalKind = Literal["flow_limitation_candidate", "low_volume_candidate", "artefact_candidate"]


def require_digest(value: object, label: str) -> None:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError(f"{label} must be a lowercase SHA-256 digest")


def require_identifier(value: object, label: str) -> None:
    if (
        not isinstance(value, str)
        or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/+@-]{0,159}", value) is None
    ):
        raise ValueError(f"{label} must be a bounded identifier")


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return isinstance(value, tuple)


def _items(value: object, label: str, minimum: int, maximum: int) -> tuple[object, ...]:
    if not _is_tuple(value) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{label} requires {minimum} to {maximum} immutable items")
    return value


def _finite(value: object) -> bool:
    return isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value)


def _instance(value: object, expected: type[object], label: str) -> None:
    if not isinstance(value, expected):
        raise ValueError(f"{label} has an invalid type")


@dataclass(frozen=True)
class ModelIdentity:
    model_id: str
    revision: str
    weights_sha256: str
    licence_id: str
    runtime_id: str
    runtime_version: str
    admission_receipt_sha256: str

    def __post_init__(self) -> None:
        for value, label in (
            (self.model_id, "model id"),
            (self.revision, "model revision"),
            (self.licence_id, "licence id"),
            (self.runtime_id, "runtime id"),
            (self.runtime_version, "runtime version"),
        ):
            require_identifier(value, label)
        require_digest(self.weights_sha256, "weights identity")
        require_digest(self.admission_receipt_sha256, "admission receipt identity")


@dataclass(frozen=True)
class ModelCurve:
    manoeuvre_id: str
    phase: Literal["pre", "post"]
    kind: Literal["flow_volume", "volume_time"]
    points: tuple[tuple[float, float], ...]
    origin: Literal["digitised_scan"] = "digitised_scan"

    def __post_init__(self) -> None:
        require_identifier(self.manoeuvre_id, "manoeuvre id")
        if self.phase not in ("pre", "post") or self.kind not in ("flow_volume", "volume_time"):
            raise ValueError("model curve phase or kind is invalid")
        if self.origin != "digitised_scan":
            raise ValueError("model input must preserve its digitised-scan origin")
        for point in _items(self.points, "model curve", 2, 20000):
            coordinates = _items(point, "model curve point", 2, 2)
            if not all(_finite(value) for value in coordinates):
                raise ValueError("model curve coordinates must be finite numbers")


@dataclass(frozen=True)
class ModelInput:
    source_sha256: str
    extraction_sha256: str
    curves: tuple[ModelCurve, ...]
    data_class: Literal["generated_synthetic"] = "generated_synthetic"

    def __post_init__(self) -> None:
        require_digest(self.source_sha256, "source identity")
        require_digest(self.extraction_sha256, "extraction identity")
        if self.data_class != "generated_synthetic":
            raise ValueError("model port accepts generated-synthetic inputs only")
        for curve in _items(self.curves, "model input", 1, 64):
            _instance(curve, ModelCurve, "model input curve")


@dataclass(frozen=True)
class ModelSignal:
    kind: SignalKind
    score: float | None = None

    def __post_init__(self) -> None:
        if self.kind not in (
            "flow_limitation_candidate",
            "low_volume_candidate",
            "artefact_candidate",
        ):
            raise ValueError("model signal is outside the non-diagnostic vocabulary")
        if self.score is not None and (not _finite(self.score) or not 0 <= self.score <= 1):
            raise ValueError("model score must be finite and within zero to one")


@dataclass(frozen=True)
class ModelAssessment:
    identity: ModelIdentity
    source_sha256: str
    extraction_sha256: str
    signals: tuple[ModelSignal, ...]
    status: Literal["research_signal", "abstained"]
    clinical_qualification: Literal["none"] = "none"

    def __post_init__(self) -> None:
        _instance(self.identity, ModelIdentity, "model identity")
        require_digest(self.source_sha256, "model source identity")
        require_digest(self.extraction_sha256, "model extraction identity")
        if self.status not in ("research_signal", "abstained"):
            raise ValueError("model assessment status is invalid")
        if self.clinical_qualification != "none":
            raise ValueError("model signals cannot claim clinical qualification")
        for signal in _items(self.signals, "model assessment signals", 0, 3):
            _instance(signal, ModelSignal, "model assessment signal")
        if len({signal.kind for signal in self.signals}) != len(self.signals):
            raise ValueError("model assessment contains duplicate signals")
        if (self.status == "abstained") != (not self.signals):
            raise ValueError("abstention must have no signals; a research result must have signals")


class SpirometryModelPort(Protocol):
    """A caller-supplied local model interface, not a sandbox or an admitted model.

    An external runner must validate identity, rights, device, privacy and task
    compatibility against the referenced admission receipt before calling it.
    This package never invokes the port automatically or through its CLI.
    """

    def describe(self) -> ModelIdentity: ...

    def assess(self, inputs: ModelInput) -> ModelAssessment: ...
