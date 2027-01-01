"""Per-arm resource summary aggregator for TC06/#227.

Kept separate from ``tools/timeline_analysis.py`` so the frozen 2026-12-20
timeline reanalysis receipt keeps its exact verified input hash intact.
"""

from __future__ import annotations

from collections import Counter

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, is_object
from tools.timeline_analysis import summarise_resources
from tools.timeline_comparison import STATES

_ERROR = "invalid timeline analysis input"
_FIELDS = ("wall_seconds", "peak_rss_bytes", "generated_tokens")


def _object(value: object, keys: set[str]) -> JsonObject:
    if not is_object(value) or type(value) is not dict:
        raise ValueError(_ERROR)
    if any(type(key) is not str for key in value) or set(value) != keys:
        raise ValueError(_ERROR)
    return value


def _rows(value: object) -> list[object]:
    if not is_array(value) or not value:
        raise ValueError(_ERROR)
    return list(value)


def _text(value: object) -> str:
    if type(value) is not str or not value or value != value.strip():
        raise ValueError(_ERROR)
    return value


def summarise_resources_by_arm(measurements: object) -> JsonObject:
    """Group supplied resource observations by arm_id without mixing scopes or summing RSS.

    Reuses summarise_resources() per arm while enforcing global measurement_id
    uniqueness and a single measurement scope across the entire batch.
    """
    rows = _rows(measurements)
    seen: set[str] = set()
    scopes: set[str] = set()
    global_states: Counter[str] = Counter()
    grouped: dict[str, list[JsonObject]] = {}
    for item in rows:
        row = _object(item, {"measurement_id", "arm_id", "scope", "status", *_FIELDS})
        identity, arm_id, scope, status = (
            _text(row[key]) for key in ("measurement_id", "arm_id", "scope", "status")
        )
        if identity in seen or scope not in ("case", "process") or status not in STATES:
            raise ValueError(_ERROR)
        seen.add(identity)
        scopes.add(scope)
        global_states[status] += 1
        grouped.setdefault(arm_id, []).append(
            {
                "measurement_id": identity,
                "scope": scope,
                "status": status,
                **{field: row[field] for field in _FIELDS},
            }
        )
    if len(scopes) != 1:
        raise ValueError(_ERROR)
    arms: JsonObject = {arm_id: summarise_resources(grouped[arm_id]) for arm_id in sorted(grouped)}
    result: JsonObject = {
        "schema_version": "timeline-resource-arm-summary-1.0",
        "scope": next(iter(scopes)),
        "arm_count": len(arms),
        "arms": arms,
        "measurements": len(rows),
        "states": {state: global_states[state] for state in STATES},
        "clinical_qualification": "none",
        "interpretation": "Descriptive per-arm observations, not independent repeated trials, device qualification or an end-to-end latency budget. Peak RSS is never summed.",
    }
    result["summary_fingerprint"] = fingerprint(result)
    return result
