"""Strict, bounded JSON layout parsing for the optional command-line adapter."""

from __future__ import annotations

import json
from pathlib import Path

from tools.json_shapes import is_array, require_object

from .extraction import (
    AxisSpec,
    AxisTick,
    Branch,
    CurveKind,
    Phase,
    Rect,
    ReportLayout,
    TableSpec,
    TesseractOCR,
    TraceSpec,
)


def read_configuration(path: Path) -> object:
    with path.open("rb") as handle:
        payload = handle.read(200001)
    if len(payload) > 200000:
        raise ValueError("configuration exceeds the supported byte bound")
    return json.loads(payload, object_pairs_hook=_unique_fields)


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("configuration contains duplicate fields")
        result[name] = value
    return result


def _fields(
    value: object, required: set[str], optional: set[str] | None = None
) -> dict[str, object]:
    record = require_object(value, context="configuration")
    allowed = required | (optional or set())
    if not required <= record.keys() or not record.keys() <= allowed:
        raise ValueError("configuration has missing or unsupported fields")
    return record


def _number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError("configuration number has an invalid type")
    return float(value)


def _integer(value: object) -> int:
    if type(value) is not int:
        raise ValueError("configuration integer has an invalid type")
    return value


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("configuration string has an invalid type")
    return value


def _array(value: object) -> list[object]:
    if not is_array(value):
        raise ValueError("configuration array has an invalid type")
    return value


def _phase(value: object) -> Phase:
    if value == "pre":
        return "pre"
    if value == "post":
        return "post"
    raise ValueError("configuration phase must be pre or post")


def _kind(value: object) -> CurveKind:
    if value == "flow_volume":
        return "flow_volume"
    if value == "volume_time":
        return "volume_time"
    raise ValueError("configuration curve kind is unsupported")


def _branch(value: object) -> Branch:
    if value == "expiration":
        return "expiration"
    if value == "inspiration":
        return "inspiration"
    raise ValueError("configuration curve branch is unsupported")


def _rect(value: object) -> Rect:
    record = _fields(value, {"left", "top", "right", "bottom"})
    return Rect(*(_integer(record[name]) for name in ("left", "top", "right", "bottom")))


def _axis(value: object) -> AxisSpec:
    record = _fields(value, {"unit", "ticks"}, {"max_residual_units"})
    ticks: list[AxisTick] = []
    for item in _array(record["ticks"]):
        tick = _fields(item, {"pixel", "value"})
        ticks.append(AxisTick(_number(tick["pixel"]), _number(tick["value"])))
    return AxisSpec(
        _text(record["unit"]), tuple(ticks), _number(record.get("max_residual_units", 0.02))
    )


def _trace(value: object) -> TraceSpec:
    record = _fields(
        value,
        {"phase", "manoeuvre_id", "kind", "branch", "region", "x_axis", "y_axis", "colour_rgb"},
        {"colour_tolerance", "max_gap_pixels", "max_thickness_pixels", "zero_flow_deadband_pixels"},
    )
    colour = _array(record["colour_rgb"])
    if len(colour) != 3:
        raise ValueError("configuration colour must have three channels")
    return TraceSpec(
        _phase(record["phase"]),
        _text(record["manoeuvre_id"]),
        _kind(record["kind"]),
        _branch(record["branch"]),
        _rect(record["region"]),
        _axis(record["x_axis"]),
        _axis(record["y_axis"]),
        (_integer(colour[0]), _integer(colour[1]), _integer(colour[2])),
        _integer(record.get("colour_tolerance", 45)),
        _integer(record.get("max_gap_pixels", 2)),
        _integer(record.get("max_thickness_pixels", 16)),
        _integer(record.get("zero_flow_deadband_pixels", 2)),
    )


def _table(value: object) -> TableSpec:
    record = _fields(value, {"region", "phase", "manoeuvre_id"}, {"association"})
    association = record.get("association", "manoeuvre")
    if association not in ("manoeuvre", "session_summary"):
        raise ValueError("configuration table association is unsupported")
    return TableSpec(
        _rect(record["region"]),
        _phase(record["phase"]),
        _text(record["manoeuvre_id"]),
        "manoeuvre" if association == "manoeuvre" else "session_summary",
    )


def parse_layout(value: object) -> ReportLayout:
    record = _fields(value, {"version", "traces"}, {"tables", "page_index", "render_scale"})
    return ReportLayout(
        _text(record["version"]),
        tuple(_trace(item) for item in _array(record["traces"])),
        tuple(_table(item) for item in _array(record.get("tables", []))),
        _integer(record.get("page_index", 0)),
        _number(record.get("render_scale", 1.0)),
    )


def parse_ocr(value: object) -> TesseractOCR:
    record = _fields(
        value,
        {
            "executable",
            "expected_sha256",
            "traineddata_directory",
            "traineddata_sha256",
            "engine_version",
        },
        {"timeout_seconds"},
    )
    return TesseractOCR(
        executable=Path(_text(record["executable"])),
        expected_sha256=_text(record["expected_sha256"]),
        traineddata_directory=Path(_text(record["traineddata_directory"])),
        traineddata_sha256=_text(record["traineddata_sha256"]),
        engine_version=_text(record["engine_version"]),
        timeout_seconds=_number(record.get("timeout_seconds", 10.0)),
    )
