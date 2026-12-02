"""Describe source-target attendance intervals without clinical timeliness verdicts.

SAGO PD2025_014 / SMR110010 makes the 30-minute target conditional on an
actual clinical-review request. It must not start at a Yellow observation.

Historical Q-ADDS SW150 v6 attaches 30-minute review actions to scores 4--7
and a 15-minute review action to sedation 2. This adapter explicitly uses the
charted observation as its retrospective reference clock for those actions;
the chart does not separately define an origin clock. Notification, recording
and recipient-availability times must not be inferred from this convention.
"""

from __future__ import annotations

from typing import Literal

from .models import (
    ChartContext,
    ColumnAudit,
    DocumentedEscalation,
    ObservationColumn,
    ResponseTimingComparison,
    elapsed_seconds,
    validate_record,
    validate_records,
)
from .rules import QADDS_PROFILE, SAGO_PROFILE, evaluate_column

_TimingBasis = Literal["observation", "request", "not_specified"]
_TimingStatus = Literal[
    "within_target", "exceeds_target", "unknown_time", "unknown_target", "conflicting_times"
]


def _target(
    context: ChartContext,
    audit: ColumnAudit,
    document: DocumentedEscalation,
) -> tuple[int | None, _TimingBasis]:
    if (
        not context.adult_scope_confirmed
        or not context.standard_criteria_confirmed
        or audit.score_status == "withheld"
    ):
        return None, "not_specified"
    if context.profile_id == SAGO_PROFILE and document.response_level == "clinical_review":
        # The documented call supplies the conditional premise; a Yellow
        # criterion remains a consultation criterion, not a fabricated call.
        return 30, "request"
    if context.profile_id == QADDS_PROFILE:
        targets = [
            trigger.review_within_minutes
            for trigger in audit.triggers
            if trigger.response_level == document.response_level
            and trigger.review_within_minutes is not None
            and trigger.timing_basis == "observation"
        ]
        if targets:
            return min(targets), "observation"
    return None, "not_specified"


def _status(
    target: int | None, interval: float | None, request_interval: float | None
) -> _TimingStatus:
    if (interval is not None and interval < 0) or (
        request_interval is not None and request_interval < 0
    ):
        return "conflicting_times"
    if target is None:
        return "unknown_target"
    if interval is None:
        return "unknown_time"
    return "within_target" if interval <= target * 60 else "exceeds_target"


def compare_response_times(
    columns: tuple[ObservationColumn, ...],
    audits: tuple[ColumnAudit, ...],
    context: ChartContext,
    documented_escalations: tuple[DocumentedEscalation, ...],
) -> tuple[ResponseTimingComparison, ...]:
    """Compare every supplied record against its independently re-derived target.

    Call records remain explicitly linked to columns and response categories.
    The function never invents an observation, call, attendance time or numeric
    rapid-response deadline. Unknown or negative intervals remain visible.
    """
    validate_records(columns, ObservationColumn, "observation columns")
    validate_records(audits, ColumnAudit, "column audits")
    validate_record(context, ChartContext, "chart context")
    validate_records(documented_escalations, DocumentedEscalation, "escalation records")
    by_column = {column.column_id: column for column in columns}
    by_audit = {audit.column_id: audit for audit in audits}
    if len(by_column) != len(columns):
        raise ValueError("response timing requires unique columns")
    if len(by_audit) != len(audits) or by_audit.keys() != by_column.keys():
        raise ValueError("response timing requires exactly one audit for every column")
    if any(by_audit[column.column_id] != evaluate_column(column, context) for column in columns):
        raise ValueError("supplied audits do not match the preserved observations and rule profile")
    if len({document.evidence_id for document in documented_escalations}) != len(
        documented_escalations
    ):
        raise ValueError("response documents require unique evidence identifiers")
    if any(document.column_id not in by_column for document in documented_escalations):
        raise ValueError("response document references an unknown column")

    comparisons: list[ResponseTimingComparison] = []
    for document in sorted(documented_escalations, key=lambda item: item.evidence_id):
        column = by_column[document.column_id]
        target, basis = _target(context, by_audit[document.column_id], document)
        start = (
            column.timestamp
            if basis == "observation"
            else document.requested_at
            if basis == "request"
            else None
        )
        interval = elapsed_seconds(start, document.attended_at)
        request_interval = elapsed_seconds(document.requested_at, document.attended_at)
        comparisons.append(
            ResponseTimingComparison(
                document.evidence_id,
                document.column_id,
                document.response_level,
                target,
                basis,
                start,
                document.attended_at,
                interval,
                _status(target, interval, request_interval),
                requested_at=document.requested_at,
            )
        )
    return tuple(comparisons)
