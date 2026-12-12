"""Compare displayed clocks without converting documentation lag into proven skew."""

from __future__ import annotations

import re
from datetime import datetime

from adapters.blood_gas_evidence.contracts import (
    Calibration,
    ClockRole,
    ClockSkewAlert,
    Context,
    TimelineBinding,
)
from adapters.blood_gas_evidence.parsing import ParsedSlip
from tools.faw09_d2_clock import ClockInterpretation, interpret_clock


def _bounds(clock: ClockInterpretation) -> tuple[datetime, datetime] | None:
    if clock["status"] != "resolved" or len(clock["windows"]) != 1:
        return None
    window = clock["windows"][0]
    start, end = window["utc_start"], window["utc_end"]
    if start is None or end is None or window["precision"] == "day":
        return None
    return datetime.fromisoformat(start), datetime.fromisoformat(end)


def clock_check(slip: ParsedSlip, context: Context) -> tuple[ClockSkewAlert, TimelineBinding]:
    interpreted = (
        re.sub(r"(?<=[0-9])([+-])\s+(?=[0-9]{2}:[0-9]{2}$)", r"\1", slip.timestamp)
        if slip.timestamp is not None
        else None
    )
    analyzer = interpret_clock(interpreted or "unknown")
    note = interpret_clock(context.note_timestamp or "unknown")
    alert: ClockSkewAlert = {
        "status": "not_assessable",
        "printed_timestamp": slip.timestamp,
        "interpreted_timestamp": interpreted,
        "normalisations": ["remove_whitespace_after_numeric_offset_sign"]
        if interpreted != slip.timestamp
        else [],
        "note_timestamp": context.note_timestamp,
        "analyzer_clock": analyzer,
        "note_clock": note,
        "note_minus_analyzer_seconds": None,
        "threshold_seconds": float(context.clock_threshold_seconds),
        "calibration": context.calibration,
        "clock_role": context.clock_role,
        "reasons": [],
        "clock_skew_proven": False,
    }
    left, right = _bounds(analyzer), _bounds(note)
    if not slip.timestamp_usable:
        alert["reasons"].append("missing_ambiguous_or_low_score_analyzer_time")
    elif left is None or right is None:
        alert["reasons"].append("clock_comparison_requires_resolved_subday_intervals")
    else:
        lower = (right[0] - left[1]).total_seconds()
        upper = (right[1] - left[0]).total_seconds()
        alert["note_minus_analyzer_seconds"] = [lower, upper]
        threshold = context.clock_threshold_seconds
        if lower > threshold or upper < -threshold:
            alert["status"] = "timestamp_discrepancy"
            alert["reasons"].append("displayed_times_disagree_cause_not_established")
        elif lower >= -threshold and upper <= threshold:
            alert["status"] = "within_threshold"
        else:
            alert["reasons"].append("rounding_interval_crosses_discrepancy_threshold")
    reasons = list(alert["reasons"])
    if context.calibration != Calibration.VERIFIED:
        reasons.append("analyzer_clock_calibration_not_verified")
    if context.clock_role not in (ClockRole.ANALYSIS, ClockRole.COLLECTION):
        reasons.append("analyzer_timestamp_role_not_event")
    if slip.timestamp_role not in ("unknown", "timestamp", context.clock_role):
        reasons.append("printed_timestamp_role_conflicts_with_context")
    if "possible_multiple_slips" in slip.issues:
        reasons.append("ambiguous_slip_boundary")
    usable = alert["status"] == "within_threshold" and not reasons
    timeline: TimelineBinding = {
        "status": "candidate_bound" if usable else "withheld",
        "observation_ids": [row["observation_id"] for row in slip.observations],
        "event_role": context.clock_role,
        "candidate_event_windows": analyzer["windows"] if usable else [],
        "recording_clock": note,
        "recipient_availability": "unknown",
        "admitted_values": {},
        "reasons": [*reasons, "source_review_and_separate_D3_recipient_availability_required"],
    }
    return alert, timeline
