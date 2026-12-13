"""Expose train-only clock labels and bind supplied scores to original witnesses.

This is a synthetic candidate-selection seam, not span discovery or a model
trainer. The existing comparison contract checks the whole frozen manifest.
Only explicitly complete training clock labels reach training records; supplied
scores and model digests are not proof of fitting, inference or calibration.
"""

from __future__ import annotations

import re
from collections import Counter
from math import isfinite

from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw09_d2_clock import interpret_clock
from tools.json_shapes import JsonObject, is_array, is_object
from tools.timeline_comparison import comparison_inputs

ROLES = ("event_time", "recording_time", "availability_time", "none")
FEATURE_POLICY = "clock-context-l80-r40-iso-mask-1.0"
_ERROR = "invalid or inadmissible timeline learning"
_ISO = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
    r"(?:[T ][0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]+)?)?)?"
    r"(?:Z|[+-][0-9]{2}:[0-9]{2})?"
)


def _object(value: object, keys: set[str] | None = None) -> JsonObject:
    kind = type(value)
    if kind is not dict or not is_object(value) or len(value) > 16:
        raise ValueError(_ERROR)
    if any(type(key) is not str for key in value) or (keys is not None and set(value) != keys):
        raise ValueError(_ERROR)
    return value


def _rows(value: object, maximum: int = 64) -> list[JsonObject]:
    kind = type(value)
    if kind is not list or not is_array(value) or len(value) > maximum:
        raise ValueError(_ERROR)
    return [_object(item) for item in value]


def _text(value: object, maximum: int = 16_384) -> str:
    if type(value) is not str or not value or len(value.encode("utf-8")) > maximum:
        raise ValueError(_ERROR)
    return value


def _digest(value: object) -> str:
    text = _text(value, 71)
    if re.fullmatch(r"sha256:[0-9a-f]{64}", text) is None:
        raise ValueError(_ERROR)
    return text


def _integer(value: object) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(_ERROR)
    return value


def _masked_region(text: str, low: int, high: int) -> str:
    """Mask full-source ISO matches, including those clipped by the window."""
    parts: list[str] = []
    cursor = low
    for match in _ISO.finditer(text):
        if match.end() <= low or match.start() >= high:
            continue
        parts.extend((text[cursor : max(low, match.start())], "[OTHER_CLOCK]"))
        cursor = min(high, match.end())
    parts.append(text[cursor:high])
    return "".join(parts)


def _features(source: str, start: int, end: int) -> str:
    raw = source.encode("utf-8")
    left = len(raw[:start].decode("utf-8"))
    right = len(raw[:end].decode("utf-8"))
    return (
        _masked_region(source, max(0, left - 80), left)
        + "[CLOCK]"
        + _masked_region(source, right, min(len(source), right + 40))
    )


def _candidates(source_case: JsonObject) -> list[JsonObject]:
    sources = {
        (_text(row["id"]), _integer(row["version"]), _text(row["fingerprint"])): _text(
            row["content"]
        )
        for row in _rows(source_case["sources"], 4)
    }
    grouped: dict[str, JsonObject] = {}
    witnesses: dict[str, list[str]] = {}
    for span in _rows(source_case["evidence"]):
        value = _text(span["text"])
        if len(value.encode("utf-8")) > 512 or _ISO.fullmatch(value) is None:
            continue
        if interpret_clock(value)["status"] != "resolved":
            continue
        identity = fingerprint({key: item for key, item in span.items() if key != "id"})
        source = sources[
            (
                _text(span["source_id"]),
                _integer(span["source_version"]),
                _text(span["source_sha256"]),
            )
        ]
        grouped[identity] = {
            "candidate_id": identity,
            "value": value,
            "feature_text": _features(
                source, _integer(span["start_byte"]), _integer(span["end_byte"])
            ),
        }
        witnesses.setdefault(identity, []).append(_text(span["id"]))
    return [
        {**grouped[identity], "evidence_ids": sorted(witnesses[identity])}
        for identity in sorted(grouped)
    ]


def _training(case: JsonObject) -> list[JsonObject]:
    candidates = _candidates(_object(case["source_case"]))
    labels: dict[str, str] = {}
    clocks: dict[str, JsonObject] = {}
    for target in _rows(case["references"], 32):
        field = _text(target["field"])
        if field not in ROLES[:3]:
            continue
        if field in clocks:
            raise ValueError(_ERROR)
        clocks[field] = target
    if set(clocks) != set(ROLES[:3]):
        raise ValueError(_ERROR)
    by_witness: dict[str, JsonObject] = {}
    for candidate in candidates:
        ids = candidate["evidence_ids"]
        kind = type(ids)
        if kind is not list or not is_array(ids) or len(ids) != 1:
            raise ValueError(_ERROR)
        by_witness[_text(ids[0])] = candidate
    for role, target in clocks.items():
        ids = target["evidence_ids"]
        kind = type(ids)
        if kind is not list or not is_array(ids) or len(ids) != 1:
            raise ValueError(_ERROR)
        identity = _text(ids[0])
        candidate = by_witness.get(identity)
        if (
            candidate is None
            or target["expected"] is None
            or candidate["value"] != target["expected"]
            or identity in labels
        ):
            raise ValueError(_ERROR)
        labels[identity] = role
    return [
        {
            "case_id": case["case_id"],
            **candidate,
            "role": labels.get(_text(_object_ids(candidate)[0]), "none"),
        }
        for candidate in candidates
    ]


def _object_ids(candidate: JsonObject) -> list[object]:
    ids = candidate["evidence_ids"]
    kind = type(ids)
    if kind is not list or not is_array(ids):
        raise ValueError(_ERROR)
    return ids


def learning_inputs(manifest: object, *, expected_fingerprint: object) -> JsonObject:
    """Build train-only labels and reference-free test candidates.

    Every training case must explicitly label one distinct supplied witness for
    each of the three clock slots. Other resolved clock witnesses are declared
    distractors for that single-event task, not universal negative annotations.
    Development and calibration partitions do not reach fitting or prediction.
    """
    try:
        views = comparison_inputs(manifest, expected_fingerprint=expected_fingerprint)
        record = _object(manifest)
        training: list[JsonObject] = []
        for case in sorted(_rows(record["cases"], 32), key=lambda row: _text(row["case_id"])):
            if case["partition"] == "train":
                training.extend(_training(case))
        if not training:
            raise ValueError(_ERROR)
        training.sort(key=canonical_bytes)
        result: JsonObject = {
            "schema_version": "timeline-learning-inputs-1.0",
            "manifest_fingerprint": expected_fingerprint,
            "harness_fingerprint": record["harness_fingerprint"],
            "feature_policy": FEATURE_POLICY,
            "training_fingerprint": fingerprint(
                {"feature_policy": FEATURE_POLICY, "training": training}
            ),
            "training": training,
            "test_views": [
                {**view, "candidates": _candidates(_object(view["source_case"]))} for view in views
            ],
        }
        result["inputs_fingerprint"] = fingerprint(result)
        return result
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None


def _scores(value: object) -> dict[str, float]:
    supplied = _object(value, set(ROLES))
    result: dict[str, float] = {}
    for role in ROLES:
        number = supplied[role]
        if type(number) is not int and type(number) is not float:
            raise ValueError(_ERROR)
        if not isfinite(number):
            raise ValueError(_ERROR)
        result[role] = float(number)
    return result


def _selected(
    candidates: list[JsonObject], scores: dict[str, dict[str, float]]
) -> dict[str, JsonObject]:
    contenders: dict[str, list[JsonObject]] = {role: [] for role in ROLES[:3]}
    for candidate in candidates:
        if len(_object_ids(candidate)) != 1:
            continue
        values = scores[_text(candidate["candidate_id"])]
        highest = max(values.values())
        winners = [role for role in ROLES if values[role] == highest]
        if highest > 0 and len(winners) == 1 and winners[0] != "none":
            contenders[winners[0]].append(candidate)
    # Two candidates bearing the same role are an unresolved slot ambiguity,
    # irrespective of the magnitude of their uncalibrated classifier scores.
    return {role: rows[0] for role, rows in contenders.items() if len(rows) == 1}


def timeline_learning_attempts(
    manifest: object,
    predictions: object,
    *,
    expected_fingerprint: object,
    arm_id: object,
    model_fingerprint: object,
    training_fingerprint: object,
    failures: object = None,
) -> JsonObject:
    """Bind a complete supplied-score ledger to newly validated original views.

    A role is emitted only for one uniquely winning, positive-score candidate.
    Ties, multiple candidate winners, duplicate witnesses, duplicate queries and
    unsupported fields abstain. Scores are arbitrary finite decision values,
    never asserted probabilities. Model/training digests are provenance claims;
    actual fitting, artifact verification and execution need a separate receipt.
    Explicit failed/timeout/invalid case declarations require zero score rows;
    other cases require a complete candidate ledger. Declarations alone do not
    authenticate a process failure.
    """
    try:
        inputs = learning_inputs(manifest, expected_fingerprint=expected_fingerprint)
        arm, model, trained = (
            _text(arm_id, 128),
            _digest(model_fingerprint),
            _digest(training_fingerprint),
        )
        record = _object(manifest)
        arms = record["arms"]
        if not is_array(arms) or arm not in arms or trained != inputs["training_fingerprint"]:
            raise ValueError(_ERROR)
        views = _rows(inputs["test_views"], 32)
        case_ids = {_text(view["case_id"]) for view in views}
        failed: dict[str, str] = {}
        for row in _rows([] if failures is None else failures, 32):
            row = _object(row, {"case_id", "status"})
            identity, status = _text(row["case_id"], 128), _text(row["status"], 128)
            if (
                identity not in case_ids
                or identity in failed
                or status not in ("failed", "timeout", "invalid")
            ):
                raise ValueError(_ERROR)
            failed[identity] = status
        expected = {
            (_text(view["case_id"]), _text(candidate["candidate_id"]))
            for view in views
            if _text(view["case_id"]) not in failed
            for candidate in _rows(view["candidates"])
        }
        ledger: dict[tuple[str, str], dict[str, float]] = {}
        score_rows = _rows(predictions, 2_048)
        for row in score_rows:
            row = _object(row, {"case_id", "candidate_id", "scores"})
            key = (_text(row["case_id"], 128), _digest(row["candidate_id"]))
            if key not in expected or key in ledger:
                raise ValueError(_ERROR)
            ledger[key] = _scores(row["scores"])
        if set(ledger) != expected:
            raise ValueError(_ERROR)
        attempts: list[JsonObject] = []
        for view in views:
            identity = _text(view["case_id"])
            if identity in failed:
                attempts.append(
                    {
                        "arm_id": arm,
                        "case_id": identity,
                        "view_fingerprint": view["view_fingerprint"],
                        "harness_fingerprint": view["harness_fingerprint"],
                        "status": failed[identity],
                        "predictions": [],
                    }
                )
                continue
            candidates = _rows(view["candidates"])
            selected = _selected(
                candidates,
                {
                    _text(candidate["candidate_id"]): ledger[
                        identity, _text(candidate["candidate_id"])
                    ]
                    for candidate in candidates
                },
            )
            queries = _rows(view["queries"], 32)
            frequencies = Counter(_text(query["field"]) for query in queries)
            answers: list[JsonObject] = []
            for query in queries:
                field = _text(query["field"])
                candidate = selected.get(field) if frequencies[field] == 1 else None
                answers.append(
                    {
                        "id": query["id"],
                        "field": field,
                        "value": candidate["value"] if candidate is not None else None,
                        "evidence_ids": candidate["evidence_ids"] if candidate is not None else [],
                    }
                )
            answered = any(answer["value"] is not None for answer in answers)
            attempts.append(
                {
                    "arm_id": arm,
                    "case_id": identity,
                    "view_fingerprint": view["view_fingerprint"],
                    "harness_fingerprint": view["harness_fingerprint"],
                    "status": "completed" if answered else "abstained",
                    "predictions": answers if answered else [],
                }
            )
        declared_failures: list[JsonObject] = [
            {"case_id": identity, "status": failed[identity]} for identity in sorted(failed)
        ]
        result: JsonObject = {
            "schema_version": "timeline-learning-attempts-1.0",
            "scope": "supplied-scores-on-synthetic-clock-witnesses",
            "manifest_fingerprint": expected_fingerprint,
            "inputs_fingerprint": inputs["inputs_fingerprint"],
            "feature_policy": FEATURE_POLICY,
            "training_fingerprint": trained,
            "model_fingerprint": model,
            "scores_fingerprint": fingerprint(sorted(score_rows, key=canonical_bytes)),
            "failures_fingerprint": fingerprint(declared_failures),
            "declared_failures": declared_failures,
            "supplied_candidate_scores": len(ledger),
            "attempt_ledger": attempts,
            "model_executed": False,
            "fitting_verified": False,
            "calibration": None,
            "limitations": [
                "Supplied candidate witnesses and complete single-event training slots are required; this is not event or span discovery.",
                "Only training labels are exposed. Test, development and calibration labels do not determine candidate features or score conversion.",
                "Positive unique decision scores are not calibrated probabilities; ties, duplicate witnesses and multiple role winners abstain.",
                "Model fingerprints and supplied scores do not prove model bytes, fitting, actual execution, clinical validity or independent case families.",
                "Failed/timeout/invalid cases retain empty predictions and full denominators; failure declarations require separate process evidence.",
            ],
        }
        result["receipt_fingerprint"] = fingerprint(result)
        return result
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
