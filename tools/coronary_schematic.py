"""Bounded SCCT 18-segment coronary arterial schematic validator (Track 18 CM06).

Validates namespaced coronary segment identity (``scct:<n>``), canonical
anatomical naming, parent-vessel topology, declared dominance
(``right``, ``left``, ``co_dominant``, or ``unknown``), schematic-only
geometry mode, and explicit branch/segment status distinctions (``absent``,
``unassessed``, ``assessed_normal``, ``finding_present``) without defaulting
absent segments to normal, mixing SCCT/SYNTAX/DICOM bare segment numbers, or
computing CAD-RADS/SYNTAX scores.

Grafts, stents, collaterals, and anomalous origins are intentionally rejected
until explicit contracts and fixtures exist.

Emits a deterministic canonical summary, permutation-invariant SHA-256
``result_fingerprint``, and an accessible companion Markdown table.

Does not add a new Mermaid renderer and establishes no clinical qualification.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

SCHEMA_VERSION = "cm06-coronary-schematic-1"
MODEL_ID = "scct-coronary-18-segment-schematic-v1"
VALID_DOMINANCE: frozenset[str] = frozenset({"right", "left", "co_dominant", "unknown"})
VALID_GEOMETRY_MODES: frozenset[str] = frozenset({"schematic"})
VALID_SEGMENT_STATUSES: frozenset[str] = frozenset(
    {"assessed_normal", "finding_present", "absent", "unassessed"}
)

_TOP_KEYS: frozenset[str] = frozenset(
    {
        "schema_version",
        "fixture_id",
        "model_id",
        "dominance",
        "geometry_mode",
        "segments",
        "limitations",
    }
)
_SEGMENT_KEYS: frozenset[str] = frozenset(
    {"segment_number", "segment_id", "name", "status", "finding", "source_refs"}
)
_SAFE_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")


@dataclass(frozen=True)
class CoronarySegmentSpec:
    """Canonical SCCT 18-segment definition and schematic parent topology."""

    segment_number: int
    segment_id: str
    name: str
    vessel: str
    parent_id: str | None


SCCT_18_SEGMENTS: dict[int, CoronarySegmentSpec] = {
    1: CoronarySegmentSpec(1, "scct:1", "Proximal RCA", "RCA", None),
    2: CoronarySegmentSpec(2, "scct:2", "Mid RCA", "RCA", "scct:1"),
    3: CoronarySegmentSpec(3, "scct:3", "Distal RCA", "RCA", "scct:2"),
    4: CoronarySegmentSpec(4, "scct:4", "Right posterior descending artery", "RCA", "scct:3"),
    5: CoronarySegmentSpec(5, "scct:5", "Left main", "LM", None),
    6: CoronarySegmentSpec(6, "scct:6", "Proximal LAD", "LAD", "scct:5"),
    7: CoronarySegmentSpec(7, "scct:7", "Mid LAD", "LAD", "scct:6"),
    8: CoronarySegmentSpec(8, "scct:8", "Distal LAD", "LAD", "scct:7"),
    9: CoronarySegmentSpec(9, "scct:9", "First diagonal", "LAD", "scct:6"),
    10: CoronarySegmentSpec(10, "scct:10", "Second diagonal", "LAD", "scct:7"),
    11: CoronarySegmentSpec(11, "scct:11", "Proximal LCx", "LCx", "scct:5"),
    12: CoronarySegmentSpec(12, "scct:12", "First obtuse marginal", "LCx", "scct:11"),
    13: CoronarySegmentSpec(13, "scct:13", "Mid and distal LCx", "LCx", "scct:11"),
    14: CoronarySegmentSpec(14, "scct:14", "Second obtuse marginal", "LCx", "scct:13"),
    15: CoronarySegmentSpec(15, "scct:15", "Left posterior descending artery", "LCx", "scct:13"),
    16: CoronarySegmentSpec(16, "scct:16", "Right posterolateral branch", "RCA", "scct:3"),
    17: CoronarySegmentSpec(17, "scct:17", "Ramus intermedius", "RI", "scct:5"),
    18: CoronarySegmentSpec(18, "scct:18", "Left posterolateral branch", "LCx", "scct:13"),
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


def _require_text_list(value: object, context: str) -> list[str]:
    if not is_array(value) or not value:
        raise ValueError(f"{context} must be a non-empty list of strings")
    return [_require_text(item, context) for item in value]


def _format_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _render_markdown_table(rows: list[JsonObject]) -> str:
    lines = [
        "| # | Segment ID | Anatomical name | Vessel | Parent ID | Status | Finding |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        parent = row["parent_id"]
        parent_cell = parent if isinstance(parent, str) else "root"
        finding = row["finding"]
        finding_cell = finding if isinstance(finding, str) else "null"
        lines.append(
            f"| {row['segment_number']} "
            f"| {_format_cell(str(row['segment_id']))} "
            f"| {_format_cell(str(row['name']))} "
            f"| {_format_cell(str(row['vessel']))} "
            f"| {_format_cell(parent_cell)} "
            f"| {_format_cell(str(row['status']))} "
            f"| {_format_cell(finding_cell)} |"
        )
    return "\n".join(lines)


def _validate_segment(raw: object) -> JsonObject:
    seg = _require_mapping(raw, "segment", _SEGMENT_KEYS)
    raw_num = seg["segment_number"]
    if isinstance(raw_num, bool) or not isinstance(raw_num, int) or raw_num not in SCCT_18_SEGMENTS:
        raise ValueError("segment_number must be an integer between 1 and 18")
    spec = SCCT_18_SEGMENTS[raw_num]

    segment_id = _require_text(seg["segment_id"], "segment_id")
    if segment_id != spec.segment_id:
        raise ValueError(f"segment_id for segment {raw_num} must equal {spec.segment_id!r}")

    name = _require_text(seg["name"], "name")
    if name != spec.name:
        raise ValueError(f"segment name for segment {raw_num} must equal {spec.name!r}")

    status = _require_enum(seg["status"], VALID_SEGMENT_STATUSES, "status")
    raw_finding = seg["finding"]
    if status == "finding_present":
        if raw_finding is None:
            raise ValueError("finding_present segment requires a non-empty finding")
        finding: str | None = _require_text(raw_finding, "finding")
    else:
        if raw_finding is not None:
            raise ValueError(f"segment finding for status {status!r} must be null")
        finding = None

    source_refs = sorted(set(_require_text_list(seg["source_refs"], "source_refs")))

    return {
        "segment_number": spec.segment_number,
        "segment_id": spec.segment_id,
        "name": spec.name,
        "vessel": spec.vessel,
        "parent_id": spec.parent_id,
        "status": status,
        "finding": finding,
        "source_refs": source_refs,
    }


def _segment_sort_key(row: JsonObject) -> int:
    num = row["segment_number"]
    if isinstance(num, bool) or not isinstance(num, int):
        raise ValueError("segment_number must be an integer between 1 and 18")
    return num


def evaluate_coronary_schematic(payload: object) -> JsonObject:
    """Validate a CM06 SCCT 18-segment coronary arterial schematic fixture."""
    data = _require_mapping(payload, "payload", _TOP_KEYS)
    if data["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"schema_version must equal {SCHEMA_VERSION!r}")
    fixture_id = _require_text(data["fixture_id"], "fixture_id")
    if not _SAFE_ID_RE.match(fixture_id):
        raise ValueError("fixture_id must match safe identifier pattern")
    if data["model_id"] != MODEL_ID:
        raise ValueError(f"model_id must equal {MODEL_ID!r}")
    dominance = _require_enum(data["dominance"], VALID_DOMINANCE, "dominance")
    geometry_mode = _require_enum(data["geometry_mode"], VALID_GEOMETRY_MODES, "geometry_mode")
    limitations = sorted(set(_require_text_list(data["limitations"], "limitations")))

    raw_segments = data["segments"]
    if not is_array(raw_segments) or not raw_segments:
        raise ValueError("segments must be a non-empty list")

    validated: list[JsonObject] = []
    seen_numbers: set[int] = set()
    for raw_seg in raw_segments:
        item = _validate_segment(raw_seg)
        num = _segment_sort_key(item)
        if num in seen_numbers:
            raise ValueError(f"duplicate segment_number: {num}")
        seen_numbers.add(num)
        validated.append(item)

    validated.sort(key=_segment_sort_key)

    assessed_normal_count = sum(1 for row in validated if row["status"] == "assessed_normal")
    finding_present_count = sum(1 for row in validated if row["status"] == "finding_present")
    absent_count = sum(1 for row in validated if row["status"] == "absent")
    unassessed_count = sum(1 for row in validated if row["status"] == "unassessed")
    absent_segment_numbers = [n for n in range(1, 19) if n not in seen_numbers]

    result: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": fixture_id,
        "model_id": MODEL_ID,
        "dominance": dominance,
        "geometry_mode": geometry_mode,
        "segment_count": len(validated),
        "assessed_normal_count": assessed_normal_count,
        "finding_present_count": finding_present_count,
        "absent_count": absent_count,
        "unassessed_count": unassessed_count,
        "defaulted_to_normal_count": 0,
        "complete_18_coverage": not absent_segment_numbers,
        "absent_segment_numbers": absent_segment_numbers,
        "segments": validated,
        "markdown_table": _render_markdown_table(validated),
        "limitations": limitations,
        "score_computed": False,
        "new_renderer_added": False,
        "clinical_qualification": "none",
    }
    result["result_fingerprint"] = fingerprint(result)
    return result
