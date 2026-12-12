"""Canonical JSON for evidence records, rejecting non-JSON and non-finite data."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import fields, is_dataclass
from typing import TypeAlias, TypeGuard

from tools.json_shapes import is_object

JsonValue: TypeAlias = bool | int | float | str | list["JsonValue"] | dict[str, "JsonValue"] | None


def _sequence(value: object) -> TypeGuard[tuple[object, ...] | list[object]]:
    return isinstance(value, (tuple, list))


def json_value(value: object, *, _depth: int = 0) -> JsonValue:
    """Convert only checked dataclasses/JSON containers; never coerce arbitrary objects."""
    if _depth > 30:
        raise ValueError("receipt nesting exceeds the supported depth")
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("receipt numbers must be finite")
        return value
    if _sequence(value):
        return [json_value(item, _depth=_depth + 1) for item in value]
    if is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: json_value(getattr(value, field.name), _depth=_depth + 1)
            for field in fields(value)
        }
    if is_object(value):
        return {key: json_value(item, _depth=_depth + 1) for key, item in value.items()}
    raise ValueError("receipt contains an unsupported value")


def canonical_json(value: object) -> str:
    return json.dumps(json_value(value), sort_keys=True, ensure_ascii=True, allow_nan=False)


def digest(value: object) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()
