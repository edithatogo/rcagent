"""Source-linked, retrospective chart auditing with explicit time uncertainty."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from .models import (
    ChartContext,
    ColumnAudit,
    DocumentedEscalation,
    EscalationBreachEvent,
    EvidenceGap,
    ObsChartReceipt,
    ObservationColumn,
    ResponseLevel,
    elapsed_seconds,
    validate_record,
    validate_records,
)
from .rules import QADDS_PROFILE, SAGO_PROFILE, evaluate_column
from .timing import compare_response_times

# Only uncertainty about the covered chart criteria changes their earliest
# observed timestamp. Contextual criteria remain explicitly outside this scope.
_INFORMATIONAL_GAPS = frozenset(
    {
        "contextual_trigger_coverage",
        "sedation_not_qualified",
        "written_total_missing",
        "total_not_applicable",
        "missing_score",
    }
)


def _earlier_unknown(
    column: ObservationColumn,
    columns: tuple[ObservationColumn, ...],
    audits: tuple[ColumnAudit, ...],
    extraction_gaps: tuple[EvidenceGap, ...],
) -> bool:
    if column.timestamp is None:
        return True
    cutoff = column.timestamp.astimezone(UTC)
    by_id = {item.column_id: item for item in columns}
    for gap in extraction_gaps:
        if gap.code in _INFORMATIONAL_GAPS:
            continue
        location = by_id.get(gap.column_id) if gap.column_id is not None else None
        if (
            location is None
            or location.timestamp is None
            or location.timestamp.astimezone(UTC) < cutoff
        ):
            return True
    for other, audit in zip(columns, audits, strict=True):
        if other.column_id == column.column_id:
            continue
        if other.timestamp is None:
            return True
        if other.timestamp.astimezone(UTC) < cutoff and (
            audit.score_status in ("incomplete", "withheld")
            or any(gap.code not in _INFORMATIONAL_GAPS for gap in audit.gaps)
        ):
            return True
    return False


def audit_columns(
    columns: tuple[ObservationColumn, ...],
    context: ChartContext,
    *,
    source_sha256: str,
    template_id: str,
    width: int,
    height: int,
    documented_escalations: tuple[DocumentedEscalation, ...] = (),
    extraction_gaps: tuple[EvidenceGap, ...] = (),
    engine_versions: tuple[tuple[str, str], ...] = (),
) -> ObsChartReceipt:
    """Audit accepted extraction without finding, interpolating or imputing data.

    Calls are linked explicitly by column and response category. A call is never
    assigned to a different episode merely because it is nearby in time.
    """
    validate_records(columns, ObservationColumn, "observation columns")
    validate_record(context, ChartContext, "chart context")
    validate_records(documented_escalations, DocumentedEscalation, "escalation records")
    validate_records(extraction_gaps, EvidenceGap, "extraction gaps")
    ids = {column.column_id for column in columns}
    if len(ids) != len(columns):
        raise ValueError("duplicate observation column id")
    documents: dict[tuple[str, str], DocumentedEscalation] = {}
    for document in documented_escalations:
        key = (document.column_id, document.response_level)
        if key in documents:
            raise ValueError(
                "multiple escalation records for one column and response; resolve the conflict"
            )
        if document.column_id not in ids:
            raise ValueError("escalation references an unknown observation column")
        documents[key] = document
    audits = tuple(evaluate_column(column, context) for column in columns)
    timings = compare_response_times(columns, audits, context, documented_escalations)
    first: dict[ResponseLevel, datetime] = {}
    for column, audit in zip(columns, audits, strict=True):
        if column.timestamp is None:
            continue
        instant = column.timestamp.astimezone(UTC)
        for trigger in audit.triggers:
            prior = first.get(trigger.response_level)
            if prior is None or instant < prior:
                first[trigger.response_level] = instant

    breaches: list[EscalationBreachEvent] = []
    gaps = list(extraction_gaps)
    if not columns:
        gaps.append(
            EvidenceGap(
                "no_observation_columns",
                "No observation columns were extracted; no trigger audit is possible.",
            )
        )
    seen_times: set[datetime] = set()
    for column, audit in zip(columns, audits, strict=True):
        if column.timestamp is not None:
            instant = column.timestamp.astimezone(UTC)
            if instant in seen_times:
                gaps.append(
                    EvidenceGap(
                        "duplicate_observation_time",
                        "Multiple columns share this instant; source order does not resolve their relationship.",
                        column.column_id,
                        region=column.timestamp_region,
                    )
                )
            seen_times.add(instant)
        elif not any(
            gap.code in ("missing_timestamp", "invalid_timestamp", "timestamp_unavailable")
            for gap in column.gaps
        ):
            gaps.append(
                EvidenceGap(
                    "missing_timestamp",
                    "Observation time is unknown; no calendar date or rollover was imputed.",
                    column.column_id,
                    region=column.timestamp_region,
                )
            )
        levels: dict[ResponseLevel, list[str]] = {}
        for trigger in audit.triggers:
            levels.setdefault(trigger.response_level, []).append(trigger.rule_id)
        for level, rule_ids in sorted(levels.items()):
            document = documents.get((column.column_id, level))
            requested_at = None if document is None else document.requested_at
            attended_at = None if document is None else document.attended_at
            if document is None:
                gaps.append(
                    EvidenceGap(
                        "escalation_documentation_missing",
                        "No linked escalation record was supplied for this criterion; this does not establish that escalation did not occur.",
                        column.column_id,
                    )
                )
            elif requested_at is None:
                gaps.append(
                    EvidenceGap(
                        "escalation_time_unknown",
                        "The linked escalation record has no exact request time; elapsed time is unknown.",
                        column.column_id,
                    )
                )
            to_request = elapsed_seconds(column.timestamp, requested_at)
            to_attendance = elapsed_seconds(requested_at, attended_at)
            if to_request is not None and to_request < 0:
                gaps.append(
                    EvidenceGap(
                        "request_precedes_observation",
                        "The linked request predates this observation; retain the signed interval and review episode linkage.",
                        column.column_id,
                    )
                )
            if to_attendance is not None and to_attendance < 0:
                gaps.append(
                    EvidenceGap(
                        "attendance_precedes_request",
                        "Recorded attendance precedes the request; retain the conflicting timestamps for review.",
                        column.column_id,
                    )
                )
            breaches.append(
                EscalationBreachEvent(
                    column.column_id,
                    level,
                    tuple(sorted(rule_ids)),
                    column.timestamp,
                    column.timestamp is not None
                    and column.timestamp.astimezone(UTC) == first.get(level),
                    _earlier_unknown(column, columns, audits, extraction_gaps),
                    requested_at,
                    attended_at,
                    to_request,
                    to_attendance,
                    None if document is None else document.evidence_id,
                )
            )

    # Stable output order follows explicit instants, not page or argument order.
    breaches.sort(
        key=lambda event: (
            event.observed_at is None,
            datetime.max.replace(tzinfo=UTC)
            if event.observed_at is None
            else event.observed_at.astimezone(UTC),
            event.column_id,
            event.response_level,
        )
    )
    return ObsChartReceipt(
        source_sha256,
        template_id,
        "obs-chart-v1",
        width,
        height,
        context,
        columns,
        audits,
        tuple(breaches),
        tuple(gaps),
        engine_versions,
        documented_escalations,
        response_timings=timings,
        extraction_gaps=extraction_gaps,
    )


def verify_receipt(receipt: ObsChartReceipt) -> tuple[str, ...]:
    """Re-derive computed claims from preserved observations and linked records."""
    validate_record(receipt, ObsChartReceipt, "observation chart receipt")
    errors: list[str] = []
    expected = audit_columns(
        receipt.columns,
        receipt.context,
        source_sha256=receipt.source_sha256,
        template_id=receipt.template_id,
        width=receipt.width,
        height=receipt.height,
        documented_escalations=receipt.documented_escalations,
        extraction_gaps=receipt.extraction_gaps,
        engine_versions=receipt.engine_versions,
    )
    expected_audits = json.dumps([asdict(item) for item in expected.audits], sort_keys=True)
    actual_audits = json.dumps([asdict(item) for item in receipt.audits], sort_keys=True)
    if expected_audits != actual_audits:
        errors.append("column audits do not match the preserved observations and rule profile")
    # ISO serialisation preserves offsets, including different DST fold instants;
    # dataclass datetime equality alone can collapse distinct local timestamps.
    expected_events = json.dumps(
        [asdict(item) for item in expected.breaches], default=_json_default, sort_keys=True
    )
    actual_events = json.dumps(
        [asdict(item) for item in receipt.breaches], default=_json_default, sort_keys=True
    )
    if expected_events != actual_events:
        errors.append(
            "breach claims do not match the preserved times, criteria and escalation evidence"
        )
    expected_timings = json.dumps(
        [asdict(item) for item in expected.response_timings], default=_json_default, sort_keys=True
    )
    actual_timings = json.dumps(
        [asdict(item) for item in receipt.response_timings], default=_json_default, sort_keys=True
    )
    if expected_timings != actual_timings:
        errors.append(
            "response timing comparisons do not match the preserved source records and targets"
        )
    actual_gaps = {json.dumps(asdict(gap), sort_keys=True) for gap in receipt.gaps}
    if any(json.dumps(asdict(gap), sort_keys=True) not in actual_gaps for gap in expected.gaps):
        errors.append("receipt omits an audit-generated evidence gap")
    return tuple(errors)


def _json_default(value: object) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError("unsupported receipt field")


def receipt_json(receipt: ObsChartReceipt) -> str:
    """Export deterministic JSON with rule-source and implementation fixity."""
    errors = verify_receipt(receipt)
    if errors:
        raise ValueError("; ".join(errors))
    payload: dict[str, object] = asdict(receipt)
    source_ids = (
        (("SW150-v6-2016-09", "8e82d963f4e11bd9b5e1968bae2aca7414ca05f74eab5eca178549eae14c5f68"),)
        if receipt.context.profile_id == QADDS_PROFILE
        else (
            (
                "SAGO-SMR110010-NH606512-061125",
                "c0d20ede85b89a18e1b1685cfce5022f72bb272b06174cf1754becbb901d1d8f",
            ),
            ("NSW-PD2025_014", "decf6a4e04026823eb054aefab074544a0ae4c9d8183a767eeabdc0b0d3359ed"),
        )
        if receipt.context.profile_id == SAGO_PROFILE
        else ()
    )
    payload["rule_source_snapshots"] = [
        {"source_id": name, "sha256": value, "retrieved_date": "2026-12-02"}
        for name, value in source_ids
    ]
    implementation = Path(__file__).parent
    payload["verification_implementation_sha256"] = {
        name: hashlib.sha256((implementation / name).read_bytes()).hexdigest()
        for name in ("models.py", "rules.py", "audit.py", "timing.py")
    }
    unsigned = json.dumps(payload, default=_json_default, sort_keys=True, separators=(",", ":"))
    payload["receipt_sha256"] = hashlib.sha256(unsigned.encode("utf-8")).hexdigest()
    return json.dumps(payload, default=_json_default, sort_keys=True, indent=2) + "\n"
