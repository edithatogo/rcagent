"""Bounded AHA 17-segment left-ventricular polar map validator (Track 18 CM07).

Validates myocardial segment identity, canonical anatomical naming, ring/polar
geometry under the declared view orientation, legend/unit ranges, and explicit
missing/unassessed encodings without defaulting absent values to normal or
inferring patient-specific coronary vascular territories.

Emits a deterministic canonical summary, permutation-invariant SHA-256
``result_fingerprint``, and an accessible companion Markdown table.

Does not add a new Mermaid renderer and establishes no clinical qualification.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

SCHEMA_VERSION = "cm07-lv-polar-map-1"
MODEL_ID = "aha-17-segment-myocardium-2002"
VALID_VIEW_ORIENTATIONS: frozenset[str] = frozenset({"anterior_top_septal_left"})
VALID_SEGMENT_STATUSES: frozenset[str] = frozenset({"observed", "missing", "unassessed"})

_TOP_KEYS: frozenset[str] = frozenset(
    {
        "schema_version",
        "fixture_id",
        "model_id",
        "view_orientation",
        "legend",
        "segments",
        "limitations",
    }
)
_LEGEND_KEYS: frozenset[str] = frozenset(
    {"label", "unit", "min_value", "max_value", "missing_encoding"}
)
_SEGMENT_KEYS: frozenset[str] = frozenset(
    {"segment_number", "segment_id", "name", "status", "value", "source_refs"}
)
_SAFE_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")


@dataclass(frozen=True)
class SegmentSpec:
    """Canonical AHA 17-segment definition and schematic polar geometry."""

    segment_number: int
    segment_id: str
    name: str
    ring: str
    start_deg: int
    end_deg: int


AHA_17_SEGMENTS: dict[int, SegmentSpec] = {
    1: SegmentSpec(1, "aha17:1", "basal anterior", "basal", 330, 30),
    2: SegmentSpec(2, "aha17:2", "basal anteroseptal", "basal", 270, 330),
    3: SegmentSpec(3, "aha17:3", "basal inferoseptal", "basal", 210, 270),
    4: SegmentSpec(4, "aha17:4", "basal inferior", "basal", 150, 210),
    5: SegmentSpec(5, "aha17:5", "basal inferolateral", "basal", 90, 150),
    6: SegmentSpec(6, "aha17:6", "basal anterolateral", "basal", 30, 90),
    7: SegmentSpec(7, "aha17:7", "mid anterior", "mid", 330, 30),
    8: SegmentSpec(8, "aha17:8", "mid anteroseptal", "mid", 270, 330),
    9: SegmentSpec(9, "aha17:9", "mid inferoseptal", "mid", 210, 270),
    10: SegmentSpec(10, "aha17:10", "mid inferior", "mid", 150, 210),
    11: SegmentSpec(11, "aha17:11", "mid inferolateral", "mid", 90, 150),
    12: SegmentSpec(12, "aha17:12", "mid anterolateral", "mid", 30, 90),
    13: SegmentSpec(13, "aha17:13", "apical anterior", "apical", 315, 45),
    14: SegmentSpec(14, "aha17:14", "apical septal", "apical", 225, 315),
    15: SegmentSpec(15, "aha17:15", "apical inferior", "apical", 135, 225),
    16: SegmentSpec(16, "aha17:16", "apical lateral", "apical", 45, 135),
    17: SegmentSpec(17, "aha17:17", "apex", "apical_cap", 0, 360),
}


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


def _require_finite_number(value: object, context: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"{context} must be a finite number")
    num = float(value)
    if not math.isfinite(num):
        raise ValueError(f"{context} must be a finite number")
    return num


def _require_text_list(value: object, context: str) -> list[str]:
    if not is_array(value) or not value:
        raise ValueError(f"{context} must be a non-empty list of strings")
    return [_require_text(item, context) for item in value]


def _format_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _render_markdown_table(rows: list[JsonObject], unit: str, missing_encoding: str) -> str:
    lines = [
        "| # | Segment ID | Anatomical name | Ring | Polar sector (deg) | Status | Value |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        sector = f"{row['start_deg']}-{row['end_deg']}"
        raw_value = row["value"]
        value_cell = (
            f"{raw_value} {unit}" if isinstance(raw_value, float) else f"null ({missing_encoding})"
        )
        lines.append(
            f"| {row['segment_number']} "
            f"| {_format_cell(str(row['segment_id']))} "
            f"| {_format_cell(str(row['name']))} "
            f"| {_format_cell(str(row['ring']))} "
            f"| {sector} "
            f"| {_format_cell(str(row['status']))} "
            f"| {_format_cell(value_cell)} |"
        )
    return "\n".join(lines)


def _validate_legend(raw: object) -> tuple[JsonObject, float, float, str, str]:
    legend = _require_mapping(raw, "legend", _LEGEND_KEYS)
    label = _require_text(legend["label"], "legend.label")
    unit = _require_text(legend["unit"], "legend.unit")
    min_value = _require_finite_number(legend["min_value"], "legend.min_value")
    max_value = _require_finite_number(legend["max_value"], "legend.max_value")
    if min_value >= max_value:
        raise ValueError("legend.min_value must be < max_value")
    missing_encoding = _require_text(legend["missing_encoding"], "legend.missing_encoding")
    canonical: JsonObject = {
        "label": label,
        "unit": unit,
        "min_value": min_value,
        "max_value": max_value,
        "missing_encoding": missing_encoding,
    }
    return canonical, min_value, max_value, unit, missing_encoding


def _validate_segment(raw: object, min_value: float, max_value: float) -> JsonObject:
    seg = _require_mapping(raw, "segment", _SEGMENT_KEYS)
    raw_num = seg["segment_number"]
    if isinstance(raw_num, bool) or not isinstance(raw_num, int) or raw_num not in AHA_17_SEGMENTS:
        raise ValueError("segment_number must be an integer between 1 and 17")
    spec = AHA_17_SEGMENTS[raw_num]

    segment_id = _require_text(seg["segment_id"], "segment_id")
    if segment_id != spec.segment_id:
        raise ValueError(f"segment_id for segment {raw_num} must equal {spec.segment_id!r}")

    name = _require_text(seg["name"], "name")
    if name != spec.name:
        raise ValueError(f"segment name for segment {raw_num} must equal {spec.name!r}")

    status = _require_enum(seg["status"], VALID_SEGMENT_STATUSES, "status")
    raw_value = seg["value"]
    if status == "observed":
        if raw_value is None:
            raise ValueError("observed segment requires a numeric value")
        value: float | None = _require_finite_number(raw_value, "value")
        if value < min_value or value > max_value:
            raise ValueError(
                f"segment {raw_num} value {value} is outside legend range [{min_value}, {max_value}]"
            )
    else:
        if raw_value is not None:
            raise ValueError("missing/unassessed segment value must be null")
        value = None

    source_refs = sorted(set(_require_text_list(seg["source_refs"], "source_refs")))

    return {
        "segment_number": spec.segment_number,
        "segment_id": spec.segment_id,
        "name": spec.name,
        "ring": spec.ring,
        "start_deg": spec.start_deg,
        "end_deg": spec.end_deg,
        "status": status,
        "value": value,
        "source_refs": source_refs,
    }


def _segment_sort_key(row: JsonObject) -> int:
    num = row["segment_number"]
    if isinstance(num, bool) or not isinstance(num, int):
        raise ValueError("segment_number must be an integer between 1 and 17")
    return num


def evaluate_lv_polar_map(payload: object) -> JsonObject:
    """Validate a CM07 AHA 17-segment LV polar map fixture."""
    data = _require_mapping(payload, "payload", _TOP_KEYS)
    if data["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"schema_version must equal {SCHEMA_VERSION!r}")
    fixture_id = _require_text(data["fixture_id"], "fixture_id")
    if not _SAFE_ID_RE.match(fixture_id):
        raise ValueError("fixture_id must match safe identifier pattern")
    if data["model_id"] != MODEL_ID:
        raise ValueError(f"model_id must equal {MODEL_ID!r}")
    view_orientation = _require_enum(
        data["view_orientation"], VALID_VIEW_ORIENTATIONS, "view_orientation"
    )
    legend, min_value, max_value, unit, missing_encoding = _validate_legend(data["legend"])
    limitations = sorted(set(_require_text_list(data["limitations"], "limitations")))

    raw_segments = data["segments"]
    if not is_array(raw_segments) or not raw_segments:
        raise ValueError("segments must be a non-empty list")

    validated: list[JsonObject] = []
    seen_numbers: set[int] = set()
    for raw_seg in raw_segments:
        item = _validate_segment(raw_seg, min_value, max_value)
        num = _segment_sort_key(item)
        if num in seen_numbers:
            raise ValueError(f"duplicate segment_number: {num}")
        seen_numbers.add(num)
        validated.append(item)

    validated.sort(key=_segment_sort_key)

    observed_count = sum(1 for row in validated if row["status"] == "observed")
    missing_count = sum(1 for row in validated if row["status"] == "missing")
    unassessed_count = sum(1 for row in validated if row["status"] == "unassessed")
    absent_segment_numbers = [n for n in range(1, 18) if n not in seen_numbers]

    result: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": fixture_id,
        "model_id": MODEL_ID,
        "view_orientation": view_orientation,
        "legend": legend,
        "segment_count": len(validated),
        "observed_count": observed_count,
        "missing_count": missing_count,
        "unassessed_count": unassessed_count,
        "defaulted_to_normal_count": 0,
        "complete_17_coverage": not absent_segment_numbers,
        "absent_segment_numbers": absent_segment_numbers,
        "segments": validated,
        "markdown_table": _render_markdown_table(validated, unit, missing_encoding),
        "limitations": limitations,
        "vascular_territory_inferred": False,
        "new_renderer_added": False,
        "clinical_qualification": "none",
    }
    result["result_fingerprint"] = fingerprint(result)
    return result
