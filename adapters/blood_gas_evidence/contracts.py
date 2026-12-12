"""Typed boundaries for unverified blood-gas evidence, never clinical decisions."""

from __future__ import annotations

import json
import math
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Literal, Protocol, TypedDict, cast

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from tools.faw09_d2_clock import ClockInterpretation, ClockWindow
from tools.json_shapes import JsonObject, require_object


class Profile(StrEnum):
    ISTAT = "istat-ec8-765785-01c"
    ABL90 = "abl90-996-174k"
    RAPIDPOINT = "rapidpoint500e-11537831e"
    UNKNOWN = "unknown"


class GapConvention(StrEnum):
    WITH_K = "with_potassium"
    WITHOUT_K = "without_potassium"
    UNKNOWN = "unknown"


class TemperatureBasis(StrEnum):
    STANDARD = "37C"
    CORRECTED = "temperature_corrected"
    UNKNOWN = "unknown"


class Calibration(StrEnum):
    VERIFIED = "verified"
    UNCALIBRATED = "uncalibrated"
    UNKNOWN = "unknown"


class ClockRole(StrEnum):
    ANALYSIS = "analysis"
    COLLECTION = "collection"
    PRINT = "print"
    UNKNOWN = "unknown"


def _text(value: object, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be text")
    return value


def _optional_text(value: object, label: str) -> str | None:
    return None if value is None else _text(value, label)


def number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite number")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError(f"{label} must be a finite number") from exc
    if not math.isfinite(result):
        raise ValueError(f"{label} must be a finite number")
    return result


def _optional_number(value: object, label: str) -> float | None:
    return None if value is None else number(value, label)


def _unique_pairs(pairs: list[tuple[str, object]]) -> JsonObject:
    result: JsonObject = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key in blood-gas input")
        result[key] = value
    return result


def strict_json_loads(encoded: bytes | str) -> object:
    """Never let last-key-wins parsing conceal conflicting privacy or evidence fields."""
    try:
        return json.loads(encoded, object_pairs_hook=_unique_pairs)
    except RecursionError as exc:
        raise ValueError("blood-gas JSON nesting exceeds the supported boundary") from exc


@lru_cache(maxsize=1)
def _load_schema() -> object:
    """Load and parse the schema once; cache for subsequent calls."""
    return json.loads(Path(__file__).with_name("schema.json").read_text("utf-8"))


class _SchemaValidator(Protocol):
    def iter_errors(self, instance: object, /) -> Iterable[ValidationError]: ...


def validate_shape(value: object, definition: str) -> None:
    """Offline strict schemas; JSON rejects NaN/infinity before schema evaluation."""
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (ValueError, TypeError, OverflowError, RecursionError) as exc:
        raise ValueError("input must contain finite JSON values") from exc
    if len(encoded) > 1_048_576:
        raise ValueError("blood-gas JSON exceeds 1 MiB")
    schema: object = _load_schema()
    # Definitions remain shared and read-only; each caller owns its root $ref.
    document = require_object(schema, context="blood-gas schema").copy()
    document["$ref"] = f"#/$defs/{definition}"
    # Narrow only jsonschema's supported validator API, not unchecked input data.
    validator = cast("_SchemaValidator", Draft202012Validator(document))
    errors = sorted(validator.iter_errors(value), key=lambda e: str(e.path))
    if errors:
        error = errors[0]
        # Do not echo potentially sensitive input values in a public error message.
        location = ".".join(str(part) for part in error.path) or "root"
        raise ValueError(f"{definition} schema violation at {location}: {error.validator}")


@dataclass(frozen=True, slots=True)
class Context:
    source_locator: str
    note_timestamp: str | None
    note_source_ref: str | None
    profile: Profile = Profile.UNKNOWN
    gap_convention: GapConvention = GapConvention.UNKNOWN
    temperature_basis: TemperatureBasis = TemperatureBasis.UNKNOWN
    calibration: Calibration = Calibration.UNKNOWN
    calibration_ref: str | None = None
    clock_role: ClockRole = ClockRole.UNKNOWN
    clock_threshold_seconds: float = 300.0
    minimum_ocr_confidence: float = 80.0
    reference_ag: float | None = None
    reference_hco3: float | None = None
    reference_source: str | None = None
    data_class: Literal["generated_synthetic_only"] = "generated_synthetic_only"

    def as_dict(self) -> JsonObject:
        return {
            "source_locator": self.source_locator,
            "note_timestamp": self.note_timestamp,
            "note_source_ref": self.note_source_ref,
            "profile": self.profile,
            "gap_convention": self.gap_convention,
            "temperature_basis": self.temperature_basis,
            "calibration": self.calibration,
            "calibration_ref": self.calibration_ref,
            "clock_role": self.clock_role,
            "clock_threshold_seconds": number(self.clock_threshold_seconds, "clock threshold"),
            "minimum_ocr_confidence": number(self.minimum_ocr_confidence, "OCR threshold"),
            "reference_ag": _optional_number(self.reference_ag, "reference AG"),
            "reference_hco3": _optional_number(self.reference_hco3, "reference HCO3"),
            "reference_source": self.reference_source,
            "data_class": self.data_class,
        }

    def validate(self) -> None:
        validate_shape(self.as_dict(), "Context")
        if self.note_timestamp is not None and self.note_source_ref is None:
            raise ValueError("note timestamp requires note source provenance")
        if self.calibration == Calibration.VERIFIED and self.calibration_ref is None:
            raise ValueError("verified clock calibration requires source provenance")
        references = (self.reference_ag, self.reference_hco3, self.reference_source)
        if any(item is not None for item in references) and any(
            item is None for item in references
        ):
            raise ValueError("delta references require both values and source provenance")

    @classmethod
    def from_dict(cls, value: object) -> Context:
        validate_shape(value, "Context")
        data = require_object(value, context="blood-gas context")
        result = cls(
            source_locator=_text(data["source_locator"], "source_locator"),
            note_timestamp=_optional_text(data["note_timestamp"], "note_timestamp"),
            note_source_ref=_optional_text(data["note_source_ref"], "note_source_ref"),
            profile=Profile(_text(data["profile"], "profile")),
            gap_convention=GapConvention(_text(data["gap_convention"], "gap_convention")),
            temperature_basis=TemperatureBasis(
                _text(data["temperature_basis"], "temperature_basis")
            ),
            calibration=Calibration(_text(data["calibration"], "calibration")),
            calibration_ref=_optional_text(data["calibration_ref"], "calibration_ref"),
            clock_role=ClockRole(_text(data["clock_role"], "clock_role")),
            clock_threshold_seconds=number(data["clock_threshold_seconds"], "clock threshold"),
            minimum_ocr_confidence=number(data["minimum_ocr_confidence"], "OCR threshold"),
            reference_ag=_optional_number(data["reference_ag"], "reference AG"),
            reference_hco3=_optional_number(data["reference_hco3"], "reference HCO3"),
            reference_source=_optional_text(data["reference_source"], "reference_source"),
        )
        result.validate()
        return result


class Observation(TypedDict):
    observation_id: str
    analyte: str
    raw_label: str
    raw_value: str
    raw_unit: str
    candidate_value: float | None
    canonical_unit: str | None
    half_quantum: float | None
    status: Literal["candidate", "withheld", "unresolved"]
    reasons: list[str]
    raw_line: str
    line_index: int
    char_start: int
    char_end: int
    bbox: list[int]
    ocr_confidence: float
    measurement_origin: Literal["measured", "calculated", "unspecified"]


class PhysiologicalConsistencyCheck(TypedDict):
    check_id: Literal["henderson_hasselbalch", "anion_gap", "delta_delta"]
    status: Literal["consistent", "inconsistent", "computed", "not_assessable"]
    formula: str
    input_ids: list[str]
    observed: float | None
    calculated: float | None
    expected_interval: list[float] | None
    derived: dict[str, float]
    reasons: list[str]


class ClockSkewAlert(TypedDict):
    status: Literal["within_threshold", "timestamp_discrepancy", "not_assessable"]
    printed_timestamp: str | None
    interpreted_timestamp: str | None
    normalisations: list[str]
    note_timestamp: str | None
    analyzer_clock: ClockInterpretation
    note_clock: ClockInterpretation
    note_minus_analyzer_seconds: list[float] | None
    threshold_seconds: float
    calibration: str
    clock_role: str
    reasons: list[str]
    clock_skew_proven: Literal[False]


class TimelineBinding(TypedDict):
    status: Literal["candidate_bound", "withheld"]
    observation_ids: list[str]
    event_role: str
    candidate_event_windows: list[ClockWindow]
    recording_clock: ClockInterpretation
    recipient_availability: Literal["unknown"]
    admitted_values: dict[str, float]
    reasons: list[str]


class BloodGasEvidenceReceipt(TypedDict):
    schema_version: Literal["blood-gas-1.0"]
    data_class: Literal["generated_synthetic_only"]
    interpretation_allowed: Literal[False]
    context: JsonObject
    source: JsonObject
    specimen: Literal["arterial", "venous", "capillary", "unknown"]
    observations: list[Observation]
    extraction_issues: list[str]
    checks: list[PhysiologicalConsistencyCheck]
    clock_alert: ClockSkewAlert
    timeline: TimelineBinding
    confidence: Literal["unverified", "low", "withheld"]
    review_required: Literal[True]
    receipt_sha256: str
