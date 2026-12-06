"""Validated, immutable contracts; this module uses only the standard library."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timezone
from typing import Literal, TypeGuard
from zoneinfo import ZoneInfo

Vital = Literal[
    "rr",
    "spo2",
    "oxygen_flow",
    "fio2",
    "sbp",
    "dbp",
    "hr",
    "temperature",
    "consciousness",
    "sedation",
]
ResponseLevel = Literal[
    "team_leader",
    "nurse_in_charge",
    "clinical_review",
    "senior_review",
    "rapid_response",
]
ScoreStatus = Literal["complete", "incomplete", "emergency", "not_applicable", "withheld"]
UNITS: dict[str, str] = {
    "rr": "breaths/min",
    "spo2": "%",
    "oxygen_flow": "L/min",
    "fio2": "%",
    "sbp": "mmHg",
    "dbp": "mmHg",
    "hr": "beats/min",
    "temperature": "degC",
    "consciousness": "ACVPU",
    "sedation": "score",
}
RESPONSE_LEVELS = (
    "team_leader",
    "nurse_in_charge",
    "clinical_review",
    "senior_review",
    "rapid_response",
)
OXYGEN_MODES = ("RA", "NP", "FM", "NRM", "HF", "NIV")


def _instance(value: object, expected: type[object], label: str) -> None:
    if type(value) is not expected:
        raise ValueError(f"{label} must be a concrete {expected.__name__}")


def validate_record(value: object, expected: type[object], label: str) -> None:
    """Admit a concrete record and recheck its preserved field values.

    Python subclasses can override equality, iteration, attribute access and
    construction. They are not evidence records, even when static typing accepts
    them. Revalidation also catches field changes made after construction.
    """
    _instance(value, expected, label)
    if isinstance(value, _RECORD_TYPES):
        value.__post_init__()


def _concrete_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


def validate_records(value: object, expected: type[object], label: str) -> None:
    if not _concrete_tuple(value):
        raise ValueError(f"{label} must be a tuple of {expected.__name__} records")
    # Only the tuple container is narrowed here; every element is checked below.
    for item in value:
        validate_record(item, expected, label)


def identifier(value: object, label: str) -> None:
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}", value):
        raise ValueError(f"{label} must be a bounded identifier")


def digest(value: object) -> None:
    if type(value) is not str or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("source SHA-256 must be 64 lowercase hexadecimal characters")


def integer(value: object, label: str, minimum: int = 0, maximum: int = 10000) -> None:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{label} must be an integer in [{minimum}, {maximum}]")


def number(value: object, label: str, minimum: float = 0, maximum: float = 10000) -> None:
    if (
        type(value) not in (float, int)
        or not isinstance(value, (float, int))
        or not math.isfinite(value)
        or not minimum <= value <= maximum
    ):
        raise ValueError(f"{label} must be a finite number in [{minimum}, {maximum}]")


def text_field(value: object, label: str, maximum: int = 256) -> None:
    if type(value) is not str or len(value) > maximum:
        raise ValueError(f"{label} must be bounded text")


def aware_time(value: object) -> None:
    if value is not None and (
        type(value) is not datetime
        or type(value.tzinfo) not in (timezone, ZoneInfo)
        or value.utcoffset() is None
    ):
        raise ValueError(
            "time must be an explicit timezone-aware datetime with a concrete fixed-offset or ZoneInfo zone, or unknown"
        )


def elapsed_seconds(start: datetime | None, end: datetime | None) -> float | None:
    """Compare instants, including offset changes; never subtract local wall times."""
    if start is None or end is None:
        return None
    return (end.astimezone(UTC) - start.astimezone(UTC)).total_seconds()


def same_instant(left: datetime | None, right: datetime | None) -> bool:
    if left is None or right is None:
        return left is right
    return left.astimezone(UTC) == right.astimezone(UTC)


@dataclass(frozen=True, slots=True)
class SourceRegion:
    """Half-open crop in original image pixels; pages are one-based."""

    source_sha256: str
    x0: int
    y0: int
    x1: int
    y1: int
    page: int = 1

    def __post_init__(self) -> None:
        _instance(self, SourceRegion, "source region")
        digest(self.source_sha256)
        for coordinate in (self.x0, self.y0, self.x1, self.y1):
            integer(coordinate, "coordinate", maximum=20000)
        integer(self.page, "page", 1, 100)
        if self.x0 >= self.x1 or self.y0 >= self.y1:
            raise ValueError("source region must have positive width and height")


@dataclass(frozen=True, slots=True)
class EvidenceGap:
    code: str
    message: str
    column_id: str | None = None
    vital: Vital | None = None
    region: SourceRegion | None = None

    def __post_init__(self) -> None:
        _instance(self, EvidenceGap, "evidence gap")
        identifier(self.code, "gap code")
        text_field(self.message, "gap message", 500)
        if not self.message:
            raise ValueError("gap message must not be empty")
        if self.column_id is not None:
            identifier(self.column_id, "column id")
        if self.vital is not None and (type(self.vital) is not str or self.vital not in UNITS):
            raise ValueError("unknown vital")
        if self.region is not None:
            validate_record(self.region, SourceRegion, "gap region")


@dataclass(frozen=True, slots=True)
class VitalObservationPoint:
    vital: Vital
    unit: str
    region: SourceRegion
    lower: float | None = None
    upper: float | None = None
    category: str | None = None
    raw_text: str = ""
    method: Literal["plot", "ocr", "structured_synthetic"] = "plot"
    confidence: float = 1.0

    def __post_init__(self) -> None:
        _instance(self, VitalObservationPoint, "observation point")
        if (
            type(self.vital) is not str
            or type(self.unit) is not str
            or self.vital not in UNITS
            or self.unit != UNITS[self.vital]
        ):
            raise ValueError("vital and unit must match the observation contract")
        validate_record(self.region, SourceRegion, "observation region")
        text_field(self.raw_text, "raw text")
        if type(self.method) is not str or self.method not in (
            "plot",
            "ocr",
            "structured_synthetic",
        ):
            raise ValueError("unsupported extraction method")
        number(self.confidence, "confidence", 0, 1)
        if self.vital == "consciousness":
            if (
                type(self.category) is not str
                or self.category not in ("A", "C", "V", "P", "U")
                or self.lower is not None
                or self.upper is not None
            ):
                raise ValueError("consciousness requires one ACVPU category and no numeric value")
        else:
            number(self.lower, "lower value")
            number(self.upper, "upper value")
            if (
                self.lower is None
                or self.upper is None
                or self.lower > self.upper
                or self.category is not None
            ):
                raise ValueError("numeric observation requires an ordered interval and no category")
            if self.vital in ("spo2", "fio2") and self.upper > 100:
                raise ValueError("percentage must be at most 100")
            if self.vital == "sedation" and (
                self.upper > 3 or self.lower != int(self.lower) or self.upper != int(self.upper)
            ):
                raise ValueError("sedation requires an integer score from zero to three")


@dataclass(frozen=True, slots=True)
class ObservationColumn:
    column_id: str
    points: tuple[VitalObservationPoint, ...]
    timestamp: datetime | None = None
    raw_timestamp: str = ""
    timestamp_region: SourceRegion | None = None
    written_total: int | None = None
    written_total_region: SourceRegion | None = None
    oxygen_mode: str | None = None
    oxygen_mode_region: SourceRegion | None = None
    gaps: tuple[EvidenceGap, ...] = ()
    raw_written_total: str = ""
    raw_oxygen_mode: str = ""
    timestamp_anchor_regions: tuple[SourceRegion, ...] = ()
    recorded_at: None = field(default=None, init=False)
    available_at: None = field(default=None, init=False)

    def __post_init__(self) -> None:
        _instance(self, ObservationColumn, "observation column")
        if self.recorded_at is not None or self.available_at is not None:
            raise ValueError("recording and availability clocks remain unknown in this contract")
        identifier(self.column_id, "column id")
        aware_time(self.timestamp)
        text_field(self.raw_timestamp, "raw timestamp")
        text_field(self.raw_written_total, "raw written total")
        text_field(self.raw_oxygen_mode, "raw oxygen mode")
        validate_records(self.timestamp_anchor_regions, SourceRegion, "timestamp anchor regions")
        validate_records(self.points, VitalObservationPoint, "points")
        if len({point.vital for point in self.points}) != len(self.points):
            raise ValueError("duplicate vital in observation column")
        if self.written_total is not None:
            integer(self.written_total, "written total", 0, 99)
        if self.oxygen_mode is not None and (
            type(self.oxygen_mode) is not str or self.oxygen_mode not in OXYGEN_MODES
        ):
            raise ValueError("unknown oxygen mode")
        for region in (self.timestamp_region, self.written_total_region, self.oxygen_mode_region):
            if region is not None:
                validate_record(region, SourceRegion, "column region")
        validate_records(self.gaps, EvidenceGap, "gaps")
        if any(gap.column_id not in (None, self.column_id) for gap in self.gaps):
            raise ValueError("gap belongs to a different column")


@dataclass(frozen=True, slots=True)
class ChartContext:
    profile_id: str
    adult_scope_confirmed: bool = False
    standard_criteria_confirmed: bool = False
    bp_reference: str | None = None
    data_class: Literal["generated_synthetic_only"] = "generated_synthetic_only"

    def __post_init__(self) -> None:
        _instance(self, ChartContext, "chart context")
        identifier(self.profile_id, "profile id")
        if (
            type(self.adult_scope_confirmed) is not bool
            or type(self.standard_criteria_confirmed) is not bool
        ):
            raise ValueError("applicability confirmations must be booleans")
        if self.bp_reference is not None:
            text_field(self.bp_reference, "BP reference", 40)
        if type(self.data_class) is not str or self.data_class != "generated_synthetic_only":
            raise ValueError("only declared generated synthetic input is admitted")


@dataclass(frozen=True, slots=True)
class ComponentScore:
    vital: Vital
    score: int | None
    emergency: bool = False
    rule_id: str = "unavailable"

    def __post_init__(self) -> None:
        _instance(self, ComponentScore, "component score")
        if type(self.vital) is not str or self.vital not in UNITS:
            raise ValueError("unknown scored vital")
        if self.score is not None:
            integer(self.score, "component score", 0, 4)
        if type(self.emergency) is not bool or (self.emergency and self.score is not None):
            raise ValueError("emergency is separate from a numeric score")
        identifier(self.rule_id, "rule id")


@dataclass(frozen=True, slots=True)
class RuleTrigger:
    rule_id: str
    response_level: ResponseLevel
    reason: str
    review_within_minutes: int | None = None
    timing_basis: Literal["observation", "request", "not_specified"] = "not_specified"

    def __post_init__(self) -> None:
        _instance(self, RuleTrigger, "rule trigger")
        identifier(self.rule_id, "rule id")
        if type(self.response_level) is not str or self.response_level not in RESPONSE_LEVELS:
            raise ValueError("unknown response level")
        text_field(self.reason, "trigger reason", 500)
        if self.review_within_minutes is not None:
            integer(self.review_within_minutes, "review interval", 1, 1440)
        if type(self.timing_basis) is not str or self.timing_basis not in (
            "observation",
            "request",
            "not_specified",
        ):
            raise ValueError("unknown timing basis")


@dataclass(frozen=True, slots=True)
class ColumnAudit:
    column_id: str
    score_status: ScoreStatus
    calculated_total: int | None
    written_total: int | None
    discrepancy: int | None
    components: tuple[ComponentScore, ...] = ()
    triggers: tuple[RuleTrigger, ...] = ()
    gaps: tuple[EvidenceGap, ...] = ()

    def __post_init__(self) -> None:
        _instance(self, ColumnAudit, "column audit")
        identifier(self.column_id, "column id")
        if type(self.score_status) is not str or self.score_status not in (
            "complete",
            "incomplete",
            "emergency",
            "not_applicable",
            "withheld",
        ):
            raise ValueError("unknown score status")
        for score in (self.calculated_total, self.written_total):
            if score is not None:
                integer(score, "total", 0, 99)
        if (self.score_status == "complete") != (self.calculated_total is not None):
            raise ValueError("only a complete numeric score has a calculated total")
        expected = (
            None
            if self.calculated_total is None or self.written_total is None
            else self.calculated_total - self.written_total
        )
        if self.discrepancy != expected or isinstance(self.discrepancy, bool):
            raise ValueError("discrepancy must be calculated total minus written total")
        if self.discrepancy is not None:
            integer(self.discrepancy, "discrepancy", -99, 99)
        validate_records(self.components, ComponentScore, "components")
        validate_records(self.triggers, RuleTrigger, "triggers")
        validate_records(self.gaps, EvidenceGap, "audit gaps")
        names = {item.vital for item in self.components}
        if len(names) != len(self.components):
            raise ValueError("duplicate scored component")
        if self.score_status == "complete":
            required = {"rr", "spo2", "sbp", "hr", "temperature", "consciousness"}
            if (
                len(self.components) != 7
                or not required <= names
                or len(names & {"oxygen_flow", "fio2"}) != 1
            ):
                raise ValueError("complete score requires exactly seven Q-ADDS components")
            if any(item.score is None or item.emergency for item in self.components):
                raise ValueError("complete score cannot contain missing or emergency components")
            if (
                sum(item.score for item in self.components if item.score is not None)
                != self.calculated_total
            ):
                raise ValueError("calculated total must equal the component sum")
        if self.score_status == "emergency" and not any(item.emergency for item in self.components):
            raise ValueError("emergency score status requires an E component")
        if any(gap.column_id not in (None, self.column_id) for gap in self.gaps):
            raise ValueError("audit gap belongs to another column")


@dataclass(frozen=True, slots=True)
class DocumentedEscalation:
    """An explicit link to one column/response episode, never nearest-time matching."""

    evidence_id: str
    column_id: str
    response_level: ResponseLevel
    source_sha256: str
    requested_at: datetime | None
    attended_at: datetime | None = None
    source_location: str = "structured-synthetic-record"

    def __post_init__(self) -> None:
        _instance(self, DocumentedEscalation, "documented escalation")
        identifier(self.evidence_id, "escalation evidence id")
        identifier(self.column_id, "column id")
        digest(self.source_sha256)
        if type(self.response_level) is not str or self.response_level not in RESPONSE_LEVELS:
            raise ValueError("unknown response level")
        aware_time(self.requested_at)
        aware_time(self.attended_at)
        text_field(self.source_location, "escalation source location")
        if not self.source_location:
            raise ValueError("escalation source location must not be empty")


@dataclass(frozen=True, slots=True)
class EscalationBreachEvent:
    column_id: str
    response_level: ResponseLevel
    rule_ids: tuple[str, ...]
    observed_at: datetime | None
    first_observed_for_level: bool
    earlier_breach_not_excluded: bool
    documented_request_at: datetime | None = None
    documented_attendance_at: datetime | None = None
    seconds_to_request: float | None = None
    seconds_request_to_attendance: float | None = None
    documentation_id: str | None = None
    requires_authorised_review: bool = field(default=True, init=False)

    def __post_init__(self) -> None:
        _instance(self, EscalationBreachEvent, "escalation breach")
        if self.requires_authorised_review is not True:
            raise ValueError("breach evidence requires authorised review")
        identifier(self.column_id, "column id")
        if type(self.response_level) is not str or self.response_level not in RESPONSE_LEVELS:
            raise ValueError("unknown response level")
        validate_records(self.rule_ids, str, "rule identifiers")
        if not self.rule_ids:
            raise ValueError("breach requires rule identifiers")
        for rule_id in self.rule_ids:
            identifier(rule_id, "rule id")
        for moment in (self.observed_at, self.documented_request_at, self.documented_attendance_at):
            aware_time(moment)
        if (
            type(self.first_observed_for_level) is not bool
            or type(self.earlier_breach_not_excluded) is not bool
        ):
            raise ValueError("breach uncertainty flags must be booleans")
        if self.first_observed_for_level and self.observed_at is None:
            raise ValueError("an undated breach cannot be the first observed timestamp")
        for interval in (self.seconds_to_request, self.seconds_request_to_attendance):
            if interval is not None:
                number(interval, "elapsed seconds", -31536000, 31536000)
        if self.documentation_id is not None:
            identifier(self.documentation_id, "escalation evidence id")
        elif self.documented_request_at is not None or self.documented_attendance_at is not None:
            raise ValueError("documented times require an escalation evidence id")
        if self.seconds_to_request != elapsed_seconds(self.observed_at, self.documented_request_at):
            raise ValueError("request interval must equal the documented timestamp difference")
        if self.seconds_request_to_attendance != elapsed_seconds(
            self.documented_request_at, self.documented_attendance_at
        ):
            raise ValueError("attendance interval must equal the documented timestamp difference")


@dataclass(frozen=True, slots=True)
class ResponseTimingComparison:
    """A measured source target comparison, never a clinical timeliness verdict."""

    evidence_id: str
    column_id: str
    response_level: ResponseLevel
    target_minutes: int | None
    timing_basis: Literal["observation", "request", "not_specified"]
    start_at: datetime | None
    attended_at: datetime | None
    elapsed_seconds: float | None
    status: Literal[
        "within_target", "exceeds_target", "unknown_time", "unknown_target", "conflicting_times"
    ]
    requested_at: datetime | None = None
    requires_authorised_review: bool = field(default=True, init=False)

    def __post_init__(self) -> None:
        _instance(self, ResponseTimingComparison, "response timing")
        if self.requires_authorised_review is not True:
            raise ValueError("response timing requires authorised review")
        identifier(self.evidence_id, "escalation evidence id")
        identifier(self.column_id, "column id")
        if type(self.response_level) is not str or self.response_level not in RESPONSE_LEVELS:
            raise ValueError("unknown response level")
        if type(self.timing_basis) is not str or self.timing_basis not in (
            "observation",
            "request",
            "not_specified",
        ):
            raise ValueError("unknown timing basis")
        aware_time(self.start_at)
        aware_time(self.attended_at)
        aware_time(self.requested_at)
        if self.target_minutes is not None:
            integer(self.target_minutes, "review target", 1, 1440)
            if self.timing_basis == "not_specified":
                raise ValueError("a review target requires an explicit timing basis")
        elif self.timing_basis != "not_specified" or self.start_at is not None:
            raise ValueError("an unknown target must not assert a timing basis or start")
        if self.elapsed_seconds is not None:
            number(self.elapsed_seconds, "elapsed seconds", -31536000, 31536000)
        if self.elapsed_seconds != elapsed_seconds(self.start_at, self.attended_at):
            raise ValueError("response interval must equal the documented timestamp difference")
        request_interval = elapsed_seconds(self.requested_at, self.attended_at)
        expected = "unknown_target"
        if (self.elapsed_seconds is not None and self.elapsed_seconds < 0) or (
            request_interval is not None and request_interval < 0
        ):
            expected = "conflicting_times"
        elif self.target_minutes is not None:
            if self.elapsed_seconds is None:
                expected = "unknown_time"
            else:
                expected = (
                    "within_target"
                    if self.elapsed_seconds <= self.target_minutes * 60
                    else "exceeds_target"
                )
        if type(self.status) is not str or self.status != expected:
            raise ValueError("response status differs from the measured source target comparison")


@dataclass(frozen=True, slots=True)
class ObsChartReceipt:
    source_sha256: str
    template_id: str
    extractor_version: str
    width: int
    height: int
    context: ChartContext
    columns: tuple[ObservationColumn, ...]
    audits: tuple[ColumnAudit, ...]
    breaches: tuple[EscalationBreachEvent, ...]
    gaps: tuple[EvidenceGap, ...]
    engine_versions: tuple[tuple[str, str], ...] = ()
    documented_escalations: tuple[DocumentedEscalation, ...] = ()
    response_timings: tuple[ResponseTimingComparison, ...] = ()
    extraction_gaps: tuple[EvidenceGap, ...] = ()
    schema_version: str = field(default="1.0", init=False)
    qualification: str = field(default="bounded_synthetic_engineering_only", init=False)
    clinical_use: bool = field(default=False, init=False)
    network_used: bool = field(default=False, init=False)
    contextual_trigger_coverage: str = field(
        default="incomplete_requires_record_review", init=False
    )

    def __post_init__(self) -> None:
        _instance(self, ObsChartReceipt, "observation chart receipt")
        fixed_fields = (
            (self.schema_version, "1.0"),
            (self.qualification, "bounded_synthetic_engineering_only"),
            (self.contextual_trigger_coverage, "incomplete_requires_record_review"),
        )
        if (
            any(type(value) is not str or value != expected for value, expected in fixed_fields)
            or self.clinical_use is not False
            or self.network_used is not False
        ):
            raise ValueError("receipt qualification and fixed capability fields must be preserved")
        digest(self.source_sha256)
        identifier(self.template_id, "template id")
        identifier(self.extractor_version, "extractor version")
        integer(self.width, "width", 1, 20000)
        integer(self.height, "height", 1, 20000)
        validate_record(self.context, ChartContext, "receipt context")
        collections = (
            (self.columns, ObservationColumn),
            (self.audits, ColumnAudit),
            (self.breaches, EscalationBreachEvent),
            (self.gaps, EvidenceGap),
            (self.documented_escalations, DocumentedEscalation),
            (self.response_timings, ResponseTimingComparison),
            (self.extraction_gaps, EvidenceGap),
        )
        for values, record_type in collections:
            validate_records(values, record_type, "receipt collection")
        ids = [column.column_id for column in self.columns]
        if len(ids) > 64:
            raise ValueError("receipt exceeds the 64-column bound")
        if (
            len(ids) != len(set(ids))
            or {audit.column_id for audit in self.audits} != set(ids)
            or len(self.audits) != len(ids)
        ):
            raise ValueError("receipt requires unique columns and exactly one audit per column")
        if any(breach.column_id not in ids for breach in self.breaches):
            raise ValueError("breach references an unknown column")
        columns = {column.column_id: column for column in self.columns}
        audits = {audit.column_id: audit for audit in self.audits}
        if any(
            audit.written_total != columns[audit.column_id].written_total for audit in self.audits
        ):
            raise ValueError("audit written total differs from its source column")
        documents = {item.evidence_id: item for item in self.documented_escalations}
        if len(documents) != len(self.documented_escalations) or any(
            item.column_id not in ids for item in documents.values()
        ):
            raise ValueError("escalation evidence must have unique ids and known columns")
        for breach in self.breaches:
            if not same_instant(breach.observed_at, columns[breach.column_id].timestamp):
                raise ValueError("breach timestamp differs from its source column")
            applicable = {
                trigger.rule_id
                for trigger in audits[breach.column_id].triggers
                if trigger.response_level == breach.response_level
            }
            if set(breach.rule_ids) != applicable:
                raise ValueError("breach rule identifiers differ from the column audit")
            if breach.documentation_id is not None:
                doc = documents.get(breach.documentation_id)
                if (
                    doc is None
                    or doc.column_id != breach.column_id
                    or doc.response_level != breach.response_level
                    or not same_instant(doc.requested_at, breach.documented_request_at)
                    or not same_instant(doc.attended_at, breach.documented_attendance_at)
                ):
                    raise ValueError(
                        "breach documentation does not match its preserved source record"
                    )
        if len({item.evidence_id for item in self.response_timings}) != len(self.response_timings):
            raise ValueError("duplicate response timing comparison")
        for timing in self.response_timings:
            doc = documents.get(timing.evidence_id)
            if (
                doc is None
                or doc.column_id != timing.column_id
                or doc.response_level != timing.response_level
                or not same_instant(doc.attended_at, timing.attended_at)
                or not same_instant(doc.requested_at, timing.requested_at)
            ):
                raise ValueError("response timing does not match its preserved source record")
            start = (
                columns[timing.column_id].timestamp
                if timing.timing_basis == "observation"
                else doc.requested_at
                if timing.timing_basis == "request"
                else None
            )
            if not same_instant(start, timing.start_at):
                raise ValueError("response timing start differs from its stated clock")
        regions = [point.region for column in self.columns for point in column.points]
        for column in self.columns:
            regions.extend(column.timestamp_anchor_regions)
            regions.extend(
                region
                for region in (
                    column.timestamp_region,
                    column.written_total_region,
                    column.oxygen_mode_region,
                )
                if region is not None
            )
        all_gaps = (
            *self.gaps,
            *self.extraction_gaps,
            *(gap for column in self.columns for gap in column.gaps),
            *(gap for audit in self.audits for gap in audit.gaps),
        )
        regions.extend(gap.region for gap in all_gaps if gap.region is not None)
        if any(gap.column_id is not None and gap.column_id not in ids for gap in all_gaps):
            raise ValueError("gap references an unknown column")
        if any(
            region.source_sha256 != self.source_sha256
            or region.page != 1
            or region.x1 > self.width
            or region.y1 > self.height
            for region in regions
        ):
            raise ValueError(
                "source region is outside the receipt image or belongs to another source"
            )
        validate_records(self.engine_versions, tuple, "engine versions")
        if len(self.engine_versions) > 12:
            raise ValueError("engine versions must be a bounded tuple")
        for pair in self.engine_versions:
            if len(pair) != 2:
                raise ValueError("engine version entries must be immutable pairs")
            name, version = pair
            identifier(name, "engine name")
            text_field(version, "engine version", 100)
            if not version:
                raise ValueError("engine version must not be empty")
        if len({pair[0] for pair in self.engine_versions}) != len(self.engine_versions):
            raise ValueError("duplicate engine name")


_RECORD_TYPES = (
    SourceRegion,
    EvidenceGap,
    VitalObservationPoint,
    ObservationColumn,
    ChartContext,
    ComponentScore,
    RuleTrigger,
    ColumnAudit,
    DocumentedEscalation,
    EscalationBreachEvent,
    ResponseTimingComparison,
    ObsChartReceipt,
)
