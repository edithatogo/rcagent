"""Checked JSON boundaries for synthetic CXR evidence; no clinical interpretation."""

from __future__ import annotations

import json
import math
from collections.abc import Iterable
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Protocol, cast

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError

from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, is_array, is_object, require_object


class _SchemaValidator(Protocol):
    def iter_errors(self, instance: object, /) -> Iterable[ValidationError]: ...


def rows(value: object) -> list[JsonObject]:
    if not is_array(value) or not all(is_object(item) for item in value):
        raise ValueError("invalid CXR object array")
    return [require_object(item, context="CXR row") for item in value]


def text_field(value: JsonObject, key: str) -> str:
    item = value.get(key)
    if not isinstance(item, str):
        raise ValueError("invalid CXR string field")
    return item


def number(value: object) -> float:
    # Narrow for static checking, then exclude bool and numeric subclasses.
    if not isinstance(value, (int, float)) or type(value) not in (int, float):
        raise ValueError("invalid CXR numeric field")
    if not math.isfinite(value):
        raise ValueError("non-finite CXR number")
    return float(value)


def _json_boundary(value: object, depth: int = 0) -> None:
    if depth > 20:
        raise ValueError("CXR JSON nesting limit exceeded")
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, str):
        if len(value) > 16_384:
            raise ValueError("CXR JSON string limit exceeded")
        return
    if isinstance(value, int):
        if abs(value) > 2**53 - 1:
            raise ValueError("CXR JSON integer limit exceeded")
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite CXR number")
        return
    if is_object(value):
        if len(value) > 64:
            raise ValueError("CXR JSON object limit exceeded")
        for item in value.values():
            _json_boundary(item, depth + 1)
        return
    if is_array(value):
        if len(value) > 30_000:
            raise ValueError("CXR JSON array limit exceeded")
        for item in value:
            _json_boundary(item, depth + 1)
        return
    raise ValueError("CXR evidence must contain JSON values only")


@lru_cache(maxsize=8)
def _validator(kind: str) -> _SchemaValidator:
    schema = require_object(
        json.loads(Path(__file__).with_name("receipt.schema.json").read_text(encoding="utf-8")),
        context="CXR schema",
    )
    selected = (
        schema if kind == "receipt" else {"$ref": f"#/$defs/{kind}", "$defs": schema["$defs"]}
    )
    # The library validates arbitrary objects; its legacy overload has an
    # incomplete annotation. This narrows its API, never the external payload.
    return cast(_SchemaValidator, Draft202012Validator(selected, format_checker=FormatChecker()))


def checked(kind: str, value: object) -> JsonObject:
    """Reject raw external shapes without echoing possibly sensitive values."""
    _json_boundary(value)
    if next(iter(_validator(kind).iter_errors(value)), None) is not None:
        raise ValueError(f"invalid CXR {kind} schema")
    return require_object(value, context=f"CXR {kind}")


def instant(anchor: JsonObject) -> datetime | None:
    value = anchor.get("timestamp")
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("invalid CXR timestamp")
    if value.endswith("-00:00"):
        raise ValueError("CXR timestamp with unknown offset is not a precise instant")
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("timezone required")
        return parsed.astimezone(UTC)
    except (ValueError, OverflowError) as exc:
        raise ValueError("invalid CXR timestamp with timezone") from exc


def time_field(document: JsonObject, key: str) -> JsonObject:
    return require_object(document.get(key), context="CXR time")


def normalise_context(value: object, image_sha256: str) -> JsonObject:
    context = checked("context", value)
    # A detached JSON copy prevents caller mutation during or after inference.
    context = require_object(json.loads(canonical_bytes(context)), context="CXR context")
    sources: dict[str, str] = {}

    def source(row: JsonObject) -> None:
        ref, digest = text_field(row, "source_ref"), text_field(row, "source_sha256")
        if ref in sources and sources[ref] != digest:
            raise ValueError("conflicting CXR source reference hash")
        sources[ref] = digest

    def time(row: JsonObject) -> None:
        source(row)
        stamp = instant(row)
        if stamp is None:
            if row.get("unknown_reason") is None:
                raise ValueError("unknown CXR timestamp requires a reason")
        else:
            if row.get("unknown_reason") is not None:
                raise ValueError("known CXR timestamp cannot have an unknown reason")
            row["timestamp"] = stamp.isoformat(timespec="microseconds").replace("+00:00", "Z")

    for key in ("acquisition", "report_signed", "report_available"):
        time(time_field(context, key))
    accounts, actions = rows(context["accounts"]), rows(context["actions"])
    identifiers: set[str] = set()
    account_ids = {text_field(row, "account_id") for row in accounts}
    for group, id_key in ((accounts, "account_id"), (actions, "action_id")):
        for row in group:
            identifier = text_field(row, id_key)
            if identifier in identifiers:
                raise ValueError("duplicate CXR account/action identifier")
            identifiers.add(identifier)
            if row["case_ref"] != context["case_ref"]:
                raise ValueError("CXR account/action case reference mismatch")
            if row["image_source_sha256"] != image_sha256:
                raise ValueError("CXR account/action image hash mismatch")
            source(row)
            span = require_object(row["source_span"], context="CXR source span")
            if number(span["start_byte"]) >= number(span["end_byte"]):
                raise ValueError("CXR source span must be nonempty")
            time(time_field(row, "documented_at"))
            document_time = time_field(row, "documented_at")
            if (
                document_time["source_ref"] != row["source_ref"]
                or document_time["source_sha256"] != row["source_sha256"]
            ):
                raise ValueError("CXR documentation time source reference mismatch")
            if id_key == "account_id":
                time(time_field(row, "available_at"))
                previous = row.get("supersedes")
                if previous is not None and (previous not in account_ids or previous == identifier):
                    raise ValueError("invalid CXR supersedes reference")
                assertions = rows(row["assertions"])
                topics = [text_field(item, "topic") for item in assertions]
                if len(set(topics)) != len(topics):
                    raise ValueError("duplicate CXR account assertion topic")
                row["assertions"] = sorted(assertions, key=lambda item: text_field(item, "topic"))
            else:
                time(time_field(row, "occurred_at"))
    by_id = {text_field(row, "account_id"): row for row in accounts}
    for account_id in by_id:
        chain: set[str] = set()
        current: str | None = account_id
        while current is not None:
            if current in chain:
                raise ValueError("cyclic CXR supersedes reference")
            chain.add(current)
            previous = by_id[current].get("supersedes")
            current = previous if isinstance(previous, str) else None
    context["accounts"] = sorted(accounts, key=lambda row: text_field(row, "account_id"))
    context["actions"] = sorted(actions, key=lambda row: text_field(row, "action_id"))
    return context


def _geometry(box: object, heatmap: object) -> None:
    if box is not None:
        if not is_array(box) or len(box) != 4:
            raise ValueError("invalid CXR box")
        x0, y0, x1, y1 = (number(item) for item in box)
        if x0 >= x1 or y0 >= y1:
            raise ValueError("CXR box must have positive area")
    if heatmap is not None:
        heatmap = require_object(heatmap, context="CXR heatmap")
        values = heatmap["values"]
        if not is_array(values) or len(values) != number(heatmap["width"]) * number(
            heatmap["height"]
        ):
            raise ValueError("CXR heatmap dimensions do not match its values")


def normalise_result(value: object, raster_sha256: str, identity: JsonObject) -> JsonObject:
    result = checked("result", value)
    result = require_object(json.loads(canonical_bytes(result)), context="CXR result")
    if result["raster_sha256"] != raster_sha256:
        raise ValueError("CXR backend raster hash mismatch")
    supported = identity.get("supported_tasks")
    if not is_array(supported):
        raise ValueError("invalid CXR backend task support")
    identifiers: set[str] = set()
    for group, label_key, score_key, box_key, task in (
        ("tube_signals", "device", "localisation_confidence", "tip_box", "tube_localisation"),
        ("abnormality_signals", "label", "score", "region", "abnormality_scoring"),
    ):
        signals = rows(result[group])
        labels: set[str] = set()
        if signals and task not in supported:
            raise ValueError("CXR result contains an unsupported backend task")
        for signal in signals:
            identifier, label = text_field(signal, "signal_id"), text_field(signal, label_key)
            if identifier in identifiers or label in labels:
                raise ValueError("duplicate CXR signal identifier or label")
            identifiers.add(identifier)
            labels.add(label)
            if signal["status"] == "observed":
                if signal[score_key] is None or signal["reason"] is not None:
                    raise ValueError("observed CXR signal status requires a score and no reason")
                if group == "tube_signals" and signal[box_key] is None:
                    raise ValueError("observed CXR tip requires a box")
            elif (
                signal[score_key] is not None
                or signal[box_key] is not None
                or signal["heatmap"] is not None
                or signal["reason"] is None
            ):
                raise ValueError("abstained CXR signal status must not carry a score or geometry")
            _geometry(signal[box_key], signal["heatmap"])
        result[group] = sorted(signals, key=lambda signal: text_field(signal, "signal_id"))
    return result
