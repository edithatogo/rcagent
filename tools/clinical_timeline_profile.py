"""Bounded clinical event/interval gap-study contract validator (Track 18 CM03).

Evaluates synthetic acute, diagnostic-journey, and swimmer-style timeline
fixtures against native Mermaid ``gantt`` and ``timeline`` representation limits
while preserving occurrence/availability/document clock axes, uncertainty,
missingness, conflicting clocks, and relative-time anchors.

Emits a deterministic gap summary, permutation-invariant SHA-256
``result_fingerprint``, and an accessible companion Markdown table.

Does not add a new Mermaid renderer and establishes no clinical qualification.
"""

from __future__ import annotations

import re
from datetime import datetime

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

SCHEMA_VERSION = "cm03-clinical-timeline-profile-1"

VALID_FIXTURE_KINDS: frozenset[str] = frozenset({"acute", "diagnostic_journey", "swimmer"})
VALID_CLOCK_AXES: frozenset[str] = frozenset({"occurrence", "availability", "document"})
VALID_TEMPORAL_STATUSES: frozenset[str] = frozenset(
    {"observed", "uncertain", "missing", "conflicting"}
)
VALID_ENTRY_KINDS: frozenset[str] = frozenset({"event", "interval", "milestone"})
VALID_PRECISIONS: frozenset[str] = frozenset(
    {"second", "minute", "hour", "day", "relative_day", "unknown"}
)

_TOP_KEYS: frozenset[str] = frozenset(
    {"schema_version", "fixture_id", "fixture_kind", "entries", "limitations"}
)
_ENTRY_KEYS: frozenset[str] = frozenset(
    {
        "entry_id",
        "label",
        "lane",
        "kind",
        "clock_axis",
        "status",
        "precision",
        "start",
        "end",
        "relative_offset_days",
        "alternative_windows",
        "source_refs",
    }
)
_LOSSY_GAPS: frozenset[str] = frozenset(
    {
        "bitemporal_axis_loss",
        "conflicting_clocks",
        "missing_endpoint",
        "relative_time_without_anchor",
        "uncertain_window_alternative",
    }
)
_SAFE_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ISO_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def _require_mapping(value: object, context: str, expected_keys: frozenset[str]) -> JsonObject:
    mapping = require_object(value, context=context)
    actual = frozenset(mapping)
    if actual != expected_keys:
        raise ValueError(f"{context} keys must equal {sorted(expected_keys)}")
    return mapping


def _require_text(value: object, context: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{context} must be a non-empty string")
    return value.strip()


def _require_enum(value: object, allowed: frozenset[str], context: str) -> str:
    text = _require_text(value, context)
    if text not in allowed:
        raise ValueError(f"{context} must be one of {sorted(allowed)}")
    return text


def _require_int(value: object, context: str, *, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{context} must be an integer >= {minimum}")
    return value


def _parse_iso_timestamp(value: object, context: str) -> tuple[str | None, datetime | None]:
    if value is None:
        return None, None
    text = _require_text(value, context)
    if _ISO_UTC_RE.match(text):
        parsed = datetime.fromisoformat(text)
        return text, parsed
    if _ISO_DATE_RE.match(text):
        parsed = datetime.fromisoformat(f"{text}T00:00:00+00:00")
        return text, parsed
    raise ValueError(f"{context} must be ISO-8601 date or UTC second timestamp")


def _require_text_list(value: object, context: str) -> list[str]:
    if not is_array(value) or not value:
        raise ValueError(f"{context} must be a non-empty list of strings")
    return [_require_text(item, context) for item in value]


def _format_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _render_markdown_table(rows: list[JsonObject]) -> str:
    lines = [
        "| Entry | Lane | Kind | Clock axis | Status | Precision | Window / offset | Gap codes |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        start = row["start"]
        end = row["end"]
        offset = row["relative_offset_days"]
        if isinstance(start, str) and isinstance(end, str):
            window = f"{start} .. {end}"
        elif isinstance(start, str):
            window = start
        elif isinstance(offset, int):
            window = f"day {offset:+d}"
        else:
            window = "missing"
        raw_gaps = row["gap_codes"]
        gaps = (
            ", ".join(str(code) for code in raw_gaps) if is_array(raw_gaps) and raw_gaps else "none"
        )
        lines.append(
            f"| {_format_cell(str(row['entry_id']))} "
            f"| {_format_cell(str(row['lane']))} "
            f"| {_format_cell(str(row['kind']))} "
            f"| {_format_cell(str(row['clock_axis']))} "
            f"| {_format_cell(str(row['status']))} "
            f"| {_format_cell(str(row['precision']))} "
            f"| {_format_cell(window)} "
            f"| {_format_cell(gaps)} |"
        )
    return "\n".join(lines)


def _validate_entry(raw: object) -> JsonObject:
    entry = _require_mapping(raw, "entry", _ENTRY_KEYS)
    entry_id = _require_text(entry["entry_id"], "entry_id")
    if not _SAFE_ID_RE.match(entry_id):
        raise ValueError("entry_id must match safe identifier pattern")
    label = _require_text(entry["label"], "label")
    lane = _require_text(entry["lane"], "lane")
    kind = _require_enum(entry["kind"], VALID_ENTRY_KINDS, "kind")
    clock_axis = _require_enum(entry["clock_axis"], VALID_CLOCK_AXES, "clock_axis")
    status = _require_enum(entry["status"], VALID_TEMPORAL_STATUSES, "status")
    precision = _require_enum(entry["precision"], VALID_PRECISIONS, "precision")
    start, start_dt = _parse_iso_timestamp(entry["start"], "start")
    end, end_dt = _parse_iso_timestamp(entry["end"], "end")
    if start_dt is not None and end_dt is not None and end_dt < start_dt:
        raise ValueError("entry has end before start")

    raw_offset = entry["relative_offset_days"]
    if raw_offset is None:
        relative_offset_days: int | None = None
    elif isinstance(raw_offset, bool) or not isinstance(raw_offset, int):
        raise ValueError("relative_offset_days must be an integer or null")
    else:
        relative_offset_days = raw_offset

    if precision == "relative_day" and relative_offset_days is None:
        raise ValueError("relative_offset_days is required when precision is relative_day")

    alternative_windows = _require_int(
        entry["alternative_windows"], "alternative_windows", minimum=0
    )
    source_refs = sorted(set(_require_text_list(entry["source_refs"], "source_refs")))

    entry_gaps: list[str] = []
    if status == "uncertain" or alternative_windows > 1:
        entry_gaps.append("uncertain_window_alternative")
    if status == "missing" or (
        kind == "interval" and relative_offset_days is None and (start is None or end is None)
    ):
        entry_gaps.append("missing_endpoint")
    if status == "conflicting":
        entry_gaps.append("conflicting_clocks")
    if relative_offset_days is not None and start is None:
        entry_gaps.append("relative_time_without_anchor")

    return {
        "entry_id": entry_id,
        "label": label,
        "lane": lane,
        "kind": kind,
        "clock_axis": clock_axis,
        "status": status,
        "precision": precision,
        "start": start,
        "end": end,
        "relative_offset_days": relative_offset_days,
        "alternative_windows": alternative_windows,
        "source_refs": source_refs,
        "gap_codes": sorted(set(entry_gaps)),
    }


def evaluate_clinical_timeline_profile(payload: object) -> JsonObject:
    """Validate a CM03 clinical timeline fixture and classify native Mermaid gaps."""
    data = _require_mapping(payload, "payload", _TOP_KEYS)
    if data["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"schema_version must equal {SCHEMA_VERSION!r}")
    fixture_id = _require_text(data["fixture_id"], "fixture_id")
    if not _SAFE_ID_RE.match(fixture_id):
        raise ValueError("fixture_id must match safe identifier pattern")
    fixture_kind = _require_enum(data["fixture_kind"], VALID_FIXTURE_KINDS, "fixture_kind")
    limitations = sorted(set(_require_text_list(data["limitations"], "limitations")))

    raw_entries = data["entries"]
    if not is_array(raw_entries) or not raw_entries:
        raise ValueError("entries must be a non-empty list")

    validated: list[JsonObject] = []
    seen_ids: set[str] = set()
    for raw_entry in raw_entries:
        item = _validate_entry(raw_entry)
        entry_id = str(item["entry_id"])
        if entry_id in seen_ids:
            raise ValueError(f"duplicate entry_id: {entry_id}")
        seen_ids.add(entry_id)
        validated.append(item)

    validated.sort(key=lambda row: str(row["entry_id"]))

    lanes = sorted({str(row["lane"]) for row in validated})
    clock_axes = sorted({str(row["clock_axis"]) for row in validated})
    precisions = sorted({str(row["precision"]) for row in validated})
    status_counts: dict[str, int] = {
        status: sum(1 for row in validated if row["status"] == status)
        for status in sorted(VALID_TEMPORAL_STATUSES)
    }

    gap_codes: set[str] = set()
    for row in validated:
        raw_row_gaps = row["gap_codes"]
        if is_array(raw_row_gaps):
            gap_codes.update(str(code) for code in raw_row_gaps)
    if len(clock_axes) > 1:
        gap_codes.add("bitemporal_axis_loss")
    if len(precisions) > 1:
        gap_codes.add("mixed_precision")

    sorted_gaps = sorted(gap_codes)
    has_lossy_gap = bool(gap_codes & _LOSSY_GAPS)
    has_interval = any(row["kind"] == "interval" for row in validated)

    if has_lossy_gap:
        native_gantt_verdict = "lossy_or_unsupported"
        native_timeline_verdict = "lossy_or_unsupported"
        recommended_route = "companion_table_required"
    else:
        native_gantt_verdict = "compatible"
        native_timeline_verdict = "lossy_interval_collapse" if has_interval else "compatible"
        recommended_route = "native_gantt"

    entry_gaps: list[JsonObject] = [
        {
            "entry_id": row["entry_id"],
            "lane": row["lane"],
            "kind": row["kind"],
            "clock_axis": row["clock_axis"],
            "status": row["status"],
            "gap_codes": row["gap_codes"],
        }
        for row in validated
    ]

    result: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": fixture_id,
        "fixture_kind": fixture_kind,
        "entry_count": len(validated),
        "lanes": lanes,
        "clock_axes": clock_axes,
        "precisions": precisions,
        "status_counts": status_counts,
        "gap_codes": sorted_gaps,
        "entry_gaps": entry_gaps,
        "native_gantt_verdict": native_gantt_verdict,
        "native_timeline_verdict": native_timeline_verdict,
        "recommended_route": recommended_route,
        "markdown_table": _render_markdown_table(validated),
        "limitations": limitations,
        "new_renderer_added": False,
        "clinical_qualification": "none",
    }
    result["result_fingerprint"] = fingerprint(result)
    return result
