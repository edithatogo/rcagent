"""Bounded synthetic-reference consumer of Rust4PM ordinary trace alignment.

This is a native library adapter, not a process engine or clinical reference
model. The original D3 packet and caller declarations remain in the receipt.
"""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from typing import Protocol, runtime_checkable

from tools.cognitive_autopsy_trace_projection import prepare_trace_projection
from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, is_object, require_object

NATIVE_SIZE = 62_344_344
NATIVE_SHA256 = "ca124645209d54f75218b29e23da9a20e0b77bc1290dd93273ce70aadfc4cfae"
WHEEL_SHA256 = "e6608bfcf53cd266f2a2a8ad5f2a834280a233baa13ea8f0610580536d4123d1"
BINDING_REVISION = "c9a2b9c611f9062c2bdffbbf505189924b1a7146"
CORE_REVISION = "450650ae612c0f1dd217db45b99249350c86d4b4"
_ERROR = "invalid synthetic alignment attempt"

# Topology adapted from the MIT-licensed upstream test_conformance.handmade_net.
# The complete notice and exact source identity are retained in this PR's evidence.
_TRANSITIONS: tuple[tuple[str, str | None, int, int], ...] = (
    ("ta", "a", 0, 1),
    ("tb", "b", 1, 2),
    ("tc", "c", 1, 2),
    ("skip1", None, 1, 2),
    ("td", "d", 2, 3),
    ("skip2", None, 2, 3),
    ("loop", None, 3, 1),
    ("te", "e", 3, 4),
)


def synthetic_reference() -> JsonObject:
    """Return a fresh copy of the one admitted synthetic qualification model."""
    return {
        "places": [{"name": f"p{i}"} for i in range(5)],
        "transitions": [
            {"name": name, "label": label, "inputs": [[src, 1]], "outputs": [[dst, 1]]}
            for name, label, src, dst in _TRANSITIONS
        ],
        "initial_marking": {"0": 1},
        "final_marking": {"4": 1},
    }


@runtime_checkable
class _NativeCall(Protocol):
    """Callable presence only; the native result still requires validation."""

    def __call__(self, name: str, arguments: str, threads: int, progress: object) -> object: ...


def _load_native() -> _NativeCall:
    module: object = import_module("r4pm.r4pm")
    version: object = getattr(module, "__version__", None)
    variant: object = getattr(module, "__variant__", None)
    filename: object = getattr(module, "__file__", None)
    call: object = getattr(module, "call_binding", None)
    if (
        version != "0.7.1"
        or variant != "default"
        or type(filename) is not str
        or not isinstance(call, _NativeCall)
        or not callable(call)
    ):
        raise ValueError(_ERROR)
    path = Path(filename)
    if path.stat().st_size != NATIVE_SIZE:
        raise ValueError(_ERROR)
    with path.open("rb") as stream:
        raw = stream.read(NATIVE_SIZE + 1)
    if len(raw) != NATIVE_SIZE or sha256(raw).hexdigest() != NATIVE_SHA256:
        raise ValueError(_ERROR)
    return call


def _object(value: object, keys: set[str]) -> JsonObject:
    if not is_object(value) or type(value) is not dict or set(value) != keys:
        raise ValueError(_ERROR)
    return value


def _integer(value: object, maximum: int) -> int:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(_ERROR)
    return value


def _result(raw: object, activities: list[str]) -> JsonObject:
    if type(raw) is not str or len(raw) > 65_536:
        raise ValueError(_ERROR)
    decoded: object = json.loads(raw)
    result = _object(decoded, {"cost", "states_visited", "moves"})
    cost = _integer(result["cost"], 128)
    _integer(result["states_visited"], 1_000_000)
    moves = result["moves"]
    if not is_array(moves) or type(moves) is not list or len(moves) > 128:
        raise ValueError(_ERROR)
    consumed: list[int] = []
    counted_cost = 0
    for item in moves:
        if not is_object(item) or type(item) is not dict or len(item) != 1:
            raise ValueError(_ERROR)
        kind = next(iter(item))
        if kind == "LogMove":
            move = _object(item[kind], {"trace_event_index"})
            consumed.append(_integer(move["trace_event_index"], len(activities) - 1))
            counted_cost += 1
        elif kind in ("SyncMove", "ModelMove"):
            value = item[kind]
            if kind == "SyncMove":
                move = _object(value, {"transition", "trace_event_index", "label"})
                index = _integer(move["trace_event_index"], len(activities) - 1)
                consumed.append(index)
                if move["label"] != activities[index]:
                    raise ValueError(_ERROR)
            else:
                if not is_object(value) or set(value) not in (
                    {"transition"},
                    {"transition", "label"},
                ):
                    raise ValueError(_ERROR)
                move = value
                counted_cost += move.get("label") is not None
            transition = _integer(move["transition"], len(_TRANSITIONS) - 1)
            if move.get("label") != _TRANSITIONS[transition][1]:
                raise ValueError(_ERROR)
        else:
            raise ValueError(_ERROR)
    if consumed != list(range(len(activities))) or counted_cost != cost:
        raise ValueError(_ERROR)
    # These checks bind move indices and default costs, not Petri-net replay or optimality.
    return result


def align_synthetic_trace(
    case: object,
    manifest: object,
    *,
    expected_fingerprint: object,
    attempt_id: object,
    max_states: object = 10_000,
) -> JsonObject:
    """Retain one planned attempt, including invalid, ineligible and failed slots."""
    if (
        type(attempt_id) is not str
        or not attempt_id.strip()
        or len(attempt_id) > 128
        or type(max_states) is not int
        or not 1 <= max_states <= 10_000
    ):
        raise ValueError(_ERROR)
    model = synthetic_reference()
    options: JsonObject = {
        "cost_fn": {
            "model_move_cost": 1,
            "log_move_cost": 1,
            "sync_move_cost": 0,
            "silent_move_cost": 0,
        },
        "max_states": max_states,
        "max_memory_mib": 16,
        "retry_out_of_memory": False,
    }
    report: JsonObject = {
        "schema_version": "caw17-rust4pm-synthetic-attempt-1.0",
        "attempt_id": attempt_id,
        "status": "invalid_input",
        "scope": "one_published_synthetic_reference_ordinary_alignment",
        "planned_trace_count": 1,
        "eligible_trace_count": 0,
        "engine_attempt_count": 0,
        "aligned_trace_count": 0,
        "source_projection": None,
        "native_result": None,
        "native_response_sha256": None,
        "native_result_fingerprint": None,
        "runtime_identity_status": "not_checked",
        "runtime_profile": {
            "package": "r4pm",
            "version": "0.7.1",
            "variant": "default",
            "wheel_sha256": WHEEL_SHA256,
            "native_sha256": NATIVE_SHA256,
            "source_revision": BINDING_REVISION,
            "core_revision": CORE_REVISION,
            "binary_build_attested": False,
            "transitive_closure_audited": False,
        },
        "model_fingerprint": fingerprint(model),
        "model_provenance": {
            "repository": "aarkue/r4pm",
            "revision": BINDING_REVISION,
            "path": "tests/test_conformance.py",
            "function": "handmade_net",
            "adaptation": "same_topology_in_upstream_native_JSON_shape",
        },
        "options": options,
        "num_threads": 1,
        "normative_model_admitted": False,
        "clinical_qualification": "none",
        "uncertain_conformance_assessed": False,
        "result_validation": "bounded_shape_activity_indices_labels_default_move_costs",
    }

    def finish() -> JsonObject:
        report["receipt_fingerprint"] = fingerprint(report)
        return report

    try:
        projection = prepare_trace_projection(
            case, manifest, expected_fingerprint=expected_fingerprint
        )
    except ValueError:
        return finish()
    report["source_projection"] = projection
    projected = projection["alignment_projection"]
    if projected is None:
        report["status"] = "unsupported_projection"
        return finish()
    values = require_object(projected, context=_ERROR)["activities"]
    if not is_array(values) or not all(type(value) is str for value in values):
        raise ValueError(_ERROR)
    activities = [str(value) for value in values]
    report["eligible_trace_count"] = 1
    try:
        native = _load_native()
    except ImportError:
        report["status"] = "runtime_unavailable"
        return finish()
    except (OSError, TypeError, ValueError, AttributeError):
        report["status"] = "runtime_mismatch"
        return finish()
    report["runtime_identity_status"] = "matched_pinned_native_binary"
    request = canonical_bytes({"net": model, "trace": activities, "options": options}).decode()
    report["engine_attempt_count"] = 1
    try:
        raw = native("process_mining::align_trace", request, 1, None)
    except (TypeError, ValueError, RuntimeError, OSError) as exc:
        report["status"] = "resource_limit" if "LimitReached" in str(exc) else "engine_error"
        return finish()
    try:
        result = _result(raw, activities)
    except (TypeError, ValueError, RecursionError, OverflowError):
        report["status"] = "invalid_engine_result"
        return finish()
    report["status"] = "aligned"
    report["aligned_trace_count"] = 1
    report["native_result"] = deepcopy(result)
    report["native_result_fingerprint"] = fingerprint(result)
    # _result has checked that the native response is a bounded string.
    if type(raw) is str:
        report["native_response_sha256"] = sha256(raw.encode()).hexdigest()
    return finish()
