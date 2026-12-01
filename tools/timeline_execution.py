"""Execute the existing invented-clause parser through the frozen slot scorer.

Only reference-free retrospective source views reach the fixed methods. This is
an observable software execution, not a learned model or decision-time view.
Labels remain in the separate comparison call; no fixture is loaded here.
"""

from __future__ import annotations

import platform
from collections import Counter
from hashlib import sha256
from pathlib import Path

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, is_object
from tools.timeline_comparison import compare_timeline_attempts, comparison_inputs
from tools.timeline_linkage import RULE_VERSION as LINKAGE_RULE_VERSION
from tools.timeline_linkage import VIEW as LINKAGE_VIEW
from tools.timeline_linkage import link_narrative

HARNESS_FINGERPRINT = "sha256:f2e415a7d42074b658cd90226dc44199de5e4cc0e5e97def6a4946381c40f1fd"
ARMS = ("abstain-control-v1", "linkage-rules-v1")
_ERROR = "invalid or inadmissible timeline execution"
_SPAN_KEYS = (
    "case_id",
    "source_id",
    "source_version",
    "source_sha256",
    "coordinate_system",
    "start_byte",
    "end_byte",
    "text",
)
_SOURCE_FILES = (
    "tools/timeline_execution.py",
    "tools/timeline_comparison.py",
    "tools/timeline_linkage.py",
    "tools/faw07_d0_demo.py",
    "tools/faw09_d2_clock.py",
    "tools/faw09_d2_timeline.py",
    "tools/evidence_core.py",
    "tools/json_shapes.py",
)


def _object(value: object) -> JsonObject:
    kind = type(value)
    if kind is not dict or not is_object(value) or any(type(key) is not str for key in value):
        raise ValueError(_ERROR)
    return value


def _array(value: object, maximum: int = 64) -> list[object]:
    kind = type(value)
    if kind is not list or not is_array(value) or len(value) > maximum:
        raise ValueError(_ERROR)
    return value


def _text(value: object) -> str:
    if type(value) is not str or not value or len(value.encode("utf-8")) > 16_384:
        raise ValueError(_ERROR)
    return value


def _span_identity(value: object) -> str:
    span = _object(value)
    identity: JsonObject = {}
    for key in _SPAN_KEYS:
        item = span[key]
        if key in ("source_version", "start_byte", "end_byte"):
            if type(item) is not int or item < 0 or item >= 2**31:
                raise ValueError(_ERROR)
            identity[key] = item
        else:
            identity[key] = _text(item)
    return fingerprint(identity)


def _answer(value: str, span: object, index: dict[str, list[str]]) -> JsonObject:
    witnesses = index.get(_span_identity(span), [])
    if len(witnesses) != 1:
        return {"value": None, "evidence_ids": []}
    return {"value": value, "evidence_ids": witnesses}


def _predictions(view: JsonObject, produced: JsonObject) -> list[JsonObject]:
    produced = _object(produced)
    if (
        _text(produced["case_id"]) != view["case_id"]
        or _text(produced["rule_version"]) != "synthetic-clause-linkage-1.0"
        or _text(produced["permitted_view"]) != LINKAGE_VIEW
    ):
        raise ValueError(_ERROR)
    annotations = _array(produced["annotations"], 16)
    segments = _array(produced["segments"], 16)
    queries = [_object(query) for query in _array(view["queries"], 32)]
    frequencies = Counter(_text(query["field"]) for query in queries)
    candidates: dict[str, JsonObject] = {}
    # Other lines can contain unrecognised events; never silently discard them
    # to turn one recognised clause into a claim of unique event selection.
    if len(annotations) == len(segments) == 1:
        annotation = _object(annotations[0])
        source = _object(view["source_case"])
        index: dict[str, list[str]] = {}
        for value in _array(source["evidence"]):
            span = _object(value)
            index.setdefault(_span_identity(span), []).append(_text(span["id"]))
        actor = _text(annotation["actor"])
        if actor != _object(annotation["actor_evidence"])["text"]:
            raise ValueError(_ERROR)
        assertion = _text(annotation["assertion"])
        if assertion not in ("affirmed", "negated", "planned", "uncertain"):
            raise ValueError(_ERROR)
        candidates["actor"] = _answer(actor, annotation["actor_evidence"], index)
        candidates["assertion"] = _answer(assertion, annotation["assertion_evidence"], index)
        clocks = [_object(clock) for clock in _array(annotation["clock_links"], 32)]
        for role in ("event", "recording", "availability"):
            matching = [clock for clock in clocks if _text(clock["kind"]) == role]
            if len(matching) != 1:
                continue
            clock = matching[0]
            if _text(_object(clock["normalisation"])["status"]) != "resolved":
                continue
            time_span = _object(clock["time_evidence"])
            candidates[f"{role}_time"] = _answer(_text(time_span["text"]), time_span, index)
    return [
        {
            "id": query["id"],
            "field": query["field"],
            **(
                candidates.get(_text(query["field"]), {"value": None, "evidence_ids": []})
                if frequencies[_text(query["field"])] == 1
                else {"value": None, "evidence_ids": []}
            ),
        }
        for query in queries
    ]


def _attempt(view: JsonObject, arm: str, state: str, predictions: list[JsonObject]) -> JsonObject:
    return {
        "arm_id": arm,
        "case_id": view["case_id"],
        "view_fingerprint": view["view_fingerprint"],
        "harness_fingerprint": view["harness_fingerprint"],
        "status": state,
        "predictions": predictions,
    }


def _control(view: JsonObject) -> tuple[JsonObject, JsonObject]:
    return _attempt(view, ARMS[0], "abstained", []), {
        "arm_id": ARMS[0],
        "case_id": view["case_id"],
        "producer": "explicit-abstention-control-1.0",
        "invoked": True,
        "input_fingerprint": fingerprint(view),
        "output_fingerprint": fingerprint([]),
        "failure": None,
    }


def _rules(view: JsonObject) -> tuple[JsonObject, JsonObject]:
    source = _object(view["source_case"])
    producer_input: JsonObject = {
        "case_id": view["case_id"],
        "permitted_view": LINKAGE_VIEW,
        "sources": source["sources"],
    }
    trace: JsonObject = {
        "arm_id": ARMS[1],
        "case_id": view["case_id"],
        "producer": "tools.timeline_linkage.link_narrative",
        "invoked": True,
        "input_fingerprint": fingerprint(producer_input),
        "output_fingerprint": None,
        "failure": None,
    }
    try:
        produced = link_narrative(producer_input)
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError, OverflowError):
        trace["failure"] = "bounded_producer_rejection"
        return _attempt(view, ARMS[1], "failed", []), trace
    try:
        predictions = _predictions(view, produced)
        trace["output_fingerprint"] = fingerprint(produced)
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError, OverflowError):
        trace["failure"] = "invalid_producer_output"
        return _attempt(view, ARMS[1], "invalid", []), trace
    if all(prediction["value"] is None for prediction in predictions):
        return _attempt(view, ARMS[1], "abstained", []), trace
    return _attempt(view, ARMS[1], "completed", predictions), trace


def _software_identity() -> JsonObject:
    root = Path(__file__).resolve().parents[1]
    return {
        "runner_revision": "timeline-execution-1.0",
        "linkage_revision": LINKAGE_RULE_VERSION,
        "source_file_sha256": {
            name: sha256((root / name).read_bytes()).hexdigest() for name in _SOURCE_FILES
        },
        "dependency_lock_sha256": sha256((root / "uv.lock").read_bytes()).hexdigest(),
        "runtime": {
            "implementation": platform.python_implementation(),
            "python": platform.python_version(),
            "system": platform.system(),
            "machine": platform.machine(),
        },
    }


def execute_timeline_baselines(manifest: object, *, expected_fingerprint: object) -> JsonObject:
    """Run two fixed methods and score every declared case/arm, without models.

    The external freeze fingerprint is required. Exact plain input boundaries
    and source admission are supplied by comparison_inputs. Unsupported source
    grammar abstains; bounded parser failures remain eligible failed attempts.
    No resource limits are disabled and no arbitrary callback can be supplied.
    """
    try:
        views = comparison_inputs(manifest, expected_fingerprint=expected_fingerprint)
        record = _object(manifest)
        if (
            sorted(_text(arm) for arm in _array(record["arms"], 8)) != list(ARMS)
            or record["harness_fingerprint"] != HARNESS_FINGERPRINT
            or LINKAGE_RULE_VERSION != "synthetic-clause-linkage-1.0"
        ):
            raise ValueError(_ERROR)
        software = _software_identity()
        attempts: list[JsonObject] = []
        executions: list[JsonObject] = []
        for view in views:
            for method in (_control, _rules):
                attempt, trace = method(view)
                attempts.append(attempt)
                executions.append(trace)
        comparison = compare_timeline_attempts(
            manifest, attempts, expected_fingerprint=expected_fingerprint
        )
        result: JsonObject = {
            "schema_version": "timeline-execution-receipt-1.0",
            "scope": "visible-invented-development-retrospective-labelled-slots",
            "manifest_fingerprint": expected_fingerprint,
            "harness_fingerprint": HARNESS_FINGERPRINT,
            "software": software,
            "methods_invoked": list(ARMS),
            "executions": executions,
            "attempt_ledger": attempts,
            "comparison": comparison,
            "resource_measurements": None,
            "model_executed": False,
            "llm_executed": False,
            "limitations": [
                "The existing grammar was visible before the bridge fixture freeze; this is visible development execution, not a blinded holdout.",
                "Case-family IDs are authored grouping declarations, not demonstrated independent data families or a basis for confidence intervals/generalisation.",
                "Only one recognised source line, one target per field and one resolved clock per role are supported; other source/target ambiguity abstains.",
                "Order queries are unsupported. Exact source clock literals are scored, not semantic time normalisation or event/span discovery.",
                "Source spans are supplied candidate witnesses; no D3 recipient/cutoff entitlement, clinical truth or policy authority is established.",
                "The abstention control is an explicit denominator control, not a competing language or classical model.",
                "Source-file SHA256 values are on-disk snapshots at execution, not authenticated proof against imports, monkeypatching or file races; resource performance is unmeasured.",
            ],
        }
        result["receipt_fingerprint"] = fingerprint(result)
        return result
    except (OSError, KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
