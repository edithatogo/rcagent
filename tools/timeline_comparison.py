"""Score frozen, source-bound synthetic timeline slots without running a model.

This seam measures supplied labelled-slot answers, not event discovery, semantic
truth, temporal inference or clinical validity. D0 verifies bytes; caller-held
freeze fingerprints bind references. The caller must freeze and protect that
fingerprint before receiving predictions. Source views are caller-selected;
recipient/cutoff admission remains with D3, never inferred here.
Raw Python inputs must use exact plain JSON built-ins. Subclasses with custom
equality, hashing or iteration are rejected, including object keys.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from itertools import combinations
from math import fsum, isfinite

from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw07_d0_demo import inspect_case
from tools.json_shapes import JsonObject, is_array, is_object, require_object

FIELDS = ("actor", "assertion", "event_time", "recording_time", "availability_time", "order")
STATES = ("completed", "failed", "timeout", "invalid", "abstained")
_ERROR = "invalid or inadmissible timeline comparison"


def _bounded(value: object, depth: int = 0) -> int:
    kind = type(value)
    if depth > 12:
        raise ValueError(_ERROR)
    if value is None:
        return 1
    if kind is bool:
        return 5
    if kind is int and isinstance(value, int) and -(2**31) <= value < 2**31:
        return 16
    if kind is float and isinstance(value, float) and isfinite(value):
        return 32
    if kind is str and isinstance(value, str):
        if len(value) > 16_384:
            raise ValueError(_ERROR)
        size = len(value.encode("utf-8"))
        if size > 16_384:
            raise ValueError(_ERROR)
        return size + 1
    if kind is list and is_array(value) and len(value) <= 256:
        children = value
    elif kind is dict and is_object(value) and len(value) <= 16:
        if any(type(key) is not str or len(key.encode("utf-8")) > 128 for key in value):
            raise ValueError(_ERROR)
        children = list(value.values())
    else:
        raise ValueError(_ERROR)
    total = 1
    for child in children:
        total += _bounded(child, depth + 1)
        if total > 1_048_576:
            raise ValueError(_ERROR)
    return total


def comparison_fingerprint(manifest: object) -> str:
    """Apply the native raw-JSON budget before hashing a nested manifest.

    This identity does not prove a prior freeze or validate domain references;
    the consuming adapter still binds an external design and calls the scorer.
    """
    try:
        _bounded(manifest)
        return fingerprint(manifest)
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None


def _record(value: object, fields: set[str]) -> JsonObject:
    kind = type(value)
    if kind is not dict:
        raise ValueError(_ERROR)
    row = require_object(value, context="comparison record")
    if any(type(key) is not str for key in row) or set(row) != fields:
        raise ValueError(_ERROR)
    return row


def _text(value: object, limit: int = 128) -> str:
    if type(value) is not str or not value or len(value.encode("utf-8")) > limit:
        raise ValueError(_ERROR)
    return value


def _digest(value: object) -> str:
    text = _text(value)
    if re.fullmatch(r"sha256:[0-9a-f]{64}", text) is None:
        raise ValueError(_ERROR)
    return text


def _rows(value: object, maximum: int, *, empty: bool = False) -> list[object]:
    kind = type(value)
    if kind is not list or not is_array(value) or len(value) > maximum or (not empty and not value):
        raise ValueError(_ERROR)
    return value


@dataclass(frozen=True)
class _Target:
    field: str
    evidence_ids: tuple[str, ...]
    value: str | None


@dataclass(frozen=True)
class _Case:
    identity: str
    family: str
    partition: str
    view: JsonObject
    view_fingerprint: str
    evidence_ids: set[str]
    sources: set[str]
    references: dict[str, _Target]


def _targets(value: object, evidence: set[str], *, reference: bool) -> dict[str, _Target]:
    answer_key = "expected" if reference else "value"
    result: dict[str, _Target] = {}
    for item in _rows(value, 32):
        row = _record(item, {"id", "field", "evidence_ids", answer_key})
        identity, field = _text(row["id"]), _text(row["field"])
        answer = row[answer_key]
        if answer is not None:
            answer = _text(answer, 256)
        anchors = tuple(
            sorted(
                _text(x)
                for x in _rows(row["evidence_ids"], 8, empty=answer is None and not reference)
            )
        )
        if (
            identity in result
            or field not in FIELDS
            or len(anchors) != len(set(anchors))
            or not set(anchors) <= evidence
        ):
            raise ValueError(_ERROR)
        if answer is not None and (
            (field == "assertion" and answer not in ("affirmed", "negated", "planned", "uncertain"))
            or (field == "order" and answer not in ("before", "after", "equal", "overlap"))
        ):
            raise ValueError(_ERROR)
        result[identity] = _Target(field, anchors, answer)
    return result


def _case(value: object, harness: str) -> _Case:
    row = _record(value, {"case_id", "root_family_id", "partition", "source_case", "references"})
    identity, family, partition = (
        _text(row[k]) for k in ("case_id", "root_family_id", "partition")
    )
    if partition not in ("train", "development", "calibration", "test"):
        raise ValueError(_ERROR)
    source = _record(row["source_case"], {"case_id", "sources", "evidence"})
    if source["case_id"] != identity:
        raise ValueError(_ERROR)
    source_rows = [
        _record(x, {"id", "version", "case_id", "state", "content", "fingerprint"})
        for x in _rows(source["sources"], 4)
    ]
    spans = [
        _record(
            x,
            {
                "id",
                "case_id",
                "source_id",
                "source_version",
                "source_sha256",
                "coordinate_system",
                "start_byte",
                "end_byte",
                "text",
            },
        )
        for x in _rows(source["evidence"], 64)
    ]
    for item in source_rows:
        for key in ("id", "case_id", "state", "fingerprint"):
            _text(item[key])
        if item["state"] != "present":
            raise ValueError(_ERROR)
    for item in spans:
        for key in ("id", "case_id", "source_id", "source_sha256", "coordinate_system"):
            _text(item[key])
    checked = inspect_case(source)
    if checked["status"] != "accepted":
        raise ValueError(_ERROR)
    evidence = {span["evidence_id"] for span in checked["spans"]}
    references = _targets(row["references"], evidence, reference=True)
    if not any(target.value is not None for target in references.values()):
        raise ValueError(_ERROR)
    view: JsonObject = {
        "case_id": identity,
        "harness_fingerprint": harness,
        "source_case": {
            "case_id": identity,
            "sources": [dict(x) for x in source_rows],
            "evidence": [dict(x) for x in spans],
        },
        "queries": [{"id": key, "field": references[key].field} for key in sorted(references)],
    }
    return _Case(
        identity,
        family,
        partition,
        view,
        fingerprint(view),
        evidence,
        {_digest(item["fingerprint"]) for item in source_rows},
        references,
    )


def _prepare(manifest: object, expected: object) -> tuple[str, list[str], list[_Case]]:
    _bounded(manifest)
    frozen = _digest(expected)
    row = _record(
        manifest,
        {
            "schema_version",
            "data_class",
            "reference_origin",
            "harness_fingerprint",
            "arms",
            "cases",
        },
    )
    if (
        row["schema_version"] != "timeline-comparison-1.0"
        or row["data_class"] != "caller-declared-synthetic-only"
        or row["reference_origin"] != "separately-authored-visible-development-fixture"
    ):
        raise ValueError(_ERROR)
    harness = _digest(row["harness_fingerprint"])
    arms = sorted(_text(x) for x in _rows(row["arms"], 8))
    if len(arms) < 2 or len(set(arms)) != len(arms):
        raise ValueError(_ERROR)
    cases = [_case(item, harness) for item in _rows(row["cases"], 32)]
    seen: set[str] = set()
    families: dict[str, str] = {}
    sources: dict[str, tuple[str, str]] = {}
    for case in cases:
        if case.identity in seen or families.get(case.family, case.partition) != case.partition:
            raise ValueError(_ERROR)
        seen.add(case.identity)
        families[case.family] = case.partition
        for digest in case.sources:
            group = (case.family, case.partition)
            if sources.get(digest, group) != group:
                raise ValueError(_ERROR)
            sources[digest] = group
    tests = sorted((case for case in cases if case.partition == "test"), key=lambda x: x.identity)
    if not tests or fingerprint(manifest) != frozen:
        raise ValueError(_ERROR)
    return harness, arms, tests


def comparison_inputs(manifest: object, *, expected_fingerprint: object) -> list[JsonObject]:
    """Return only test views, omitting answers, family IDs and other partitions."""
    try:
        _, _, cases = _prepare(manifest, expected_fingerprint)
        return [{**case.view, "view_fingerprint": case.view_fingerprint} for case in cases]
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None


@dataclass
class _Counts:
    known: int = 0
    answered: int = 0
    correct: int = 0
    unknown: int = 0
    overclaims: int = 0


def _metrics(counts: list[_Counts]) -> JsonObject:
    known = sum(x.known for x in counts)
    answered = sum(x.answered for x in counts)
    correct = sum(x.correct for x in counts)
    unknown = sum(x.unknown for x in counts)
    overclaims = sum(x.overclaims for x in counts)
    return {
        "eligible_known": known,
        "answered_known": answered,
        "correct_known": correct,
        "unanswered_known": known - answered,
        "unknown_targets": unknown,
        "unknown_overclaims": overclaims,
        "coverage": answered / known if known else None,
        "accuracy_full_denominator": correct / known if known else None,
        "accuracy_answered_only": correct / answered if answered else None,
    }


@dataclass(frozen=True)
class _Score:
    case: _Case
    arm: str
    state: str
    counts: _Counts
    fields: dict[str, _Counts]

    def accuracy(self) -> float:
        return self.counts.correct / self.counts.known


def _score(case: _Case, arm: str, attempt: JsonObject) -> _Score:
    state = _text(attempt["status"])
    if state not in STATES:
        raise ValueError(_ERROR)
    predictions: dict[str, _Target] = {}
    try:
        if state == "completed":
            predictions = _targets(attempt["predictions"], case.evidence_ids, reference=False)
            if set(predictions) != set(case.references):
                raise ValueError(_ERROR)
        elif attempt["predictions"] != []:
            raise ValueError(_ERROR)
    except (ValueError, TypeError):
        state, predictions = "invalid", {}
    counts = _Counts()
    fields = {field: _Counts() for field in FIELDS}
    for identity, target in case.references.items():
        answer = predictions.get(identity)
        answered = answer is not None and answer.value is not None
        for tally in (counts, fields[target.field]):
            if target.value is None:
                tally.unknown += 1
                tally.overclaims += int(answered)
            else:
                tally.known += 1
                tally.answered += int(answered)
                tally.correct += int(answered and answer == target)
    return _Score(case, arm, state, counts, fields)


def _compare(manifest: object, attempts: object, expected: object) -> JsonObject:
    harness, arms, cases = _prepare(manifest, expected)
    _bounded(attempts)
    by_case = {case.identity: case for case in cases}
    scores: dict[tuple[str, str], _Score] = {}
    bound_attempts: list[JsonObject] = []
    for item in _rows(attempts, 256):
        row = _record(
            item,
            {
                "arm_id",
                "case_id",
                "view_fingerprint",
                "harness_fingerprint",
                "status",
                "predictions",
            },
        )
        arm, identity = _text(row["arm_id"]), _text(row["case_id"])
        key = (arm, identity)
        if (
            arm not in arms
            or identity not in by_case
            or key in scores
            or _digest(row["harness_fingerprint"]) != harness
            or _digest(row["view_fingerprint"]) != by_case[identity].view_fingerprint
        ):
            raise ValueError(_ERROR)
        scores[key] = _score(by_case[identity], arm, row)
        predictions = row["predictions"]
        bound_attempts.append(
            {
                **row,
                "predictions": sorted(predictions, key=canonical_bytes)
                if is_array(predictions)
                else predictions,
            }
        )
    if set(scores) != {(arm, case.identity) for arm in arms for case in cases}:
        raise ValueError(_ERROR)
    families = sorted({case.family for case in cases})
    summaries: dict[str, JsonObject] = {}
    for arm in arms:
        selected = [scores[arm, case.identity] for case in cases]
        summaries[arm] = {
            **_metrics([x.counts for x in selected]),
            "attempts": len(selected),
            "states": {state: sum(x.state == state for x in selected) for state in STATES},
            "fields": {field: _metrics([x.fields[field] for x in selected]) for field in FIELDS},
        }
    paired: list[JsonObject] = []
    for left, right in combinations(arms, 2):
        differences = {
            case.identity: scores[left, case.identity].accuracy()
            - scores[right, case.identity].accuracy()
            for case in cases
        }
        # Built-in float summation changed in Python 3.12. Keep the same
        # reduction on every supported interpreter for exact receipt replay.
        grouped = {
            family: fsum(differences[case.identity] for case in cases if case.family == family)
            / sum(case.family == family for case in cases)
            for family in families
        }
        paired.append(
            {
                "left_arm": left,
                "right_arm": right,
                "difference": "left_minus_right_accuracy_full_denominator",
                "case_differences": differences,
                "family_differences": grouped,
                "mean_case_difference": fsum(differences.values()) / len(cases),
                "mean_family_difference": fsum(grouped.values()) / len(families),
            }
        )
    result: JsonObject = {
        "schema_version": "timeline-comparison-receipt-1.0",
        "scope": "supplied-synthetic-labelled-slot-answers",
        "manifest_fingerprint": expected,
        "harness_fingerprint": harness,
        "attempts_fingerprint": fingerprint(sorted(bound_attempts, key=canonical_bytes)),
        "test_cases": len(cases),
        "declared_test_families": len(families),
        "attempts": len(scores),
        "scores": summaries,
        "case_scores": [
            {
                "arm_id": arm,
                "case_id": case.identity,
                "root_family_id": case.family,
                "status": scores[arm, case.identity].state,
                **_metrics([scores[arm, case.identity].counts]),
            }
            for arm in arms
            for case in cases
        ],
        "paired_differences": paired,
        "model_executed": False,
        "clinical_qualification": "none",
        "confidence_intervals": None,
        "limitations": [
            "Visible invented references and supplied predictions are not a sealed scientific holdout or proof of model execution.",
            "D0 proves source byte identity, not semantic labels, clinical truth or independent case families.",
            "Exact predeclared slots do not measure event discovery, span recall, interval equivalence or temporal inference.",
            "Caller-selected source views require separate D3 admission for recipient/cutoff claims; no access authority is granted.",
            "A matching externally supplied digest does not itself prove when the caller froze the manifest.",
            "Unknown labels earn no correctness reward; failed and invalid attempts remain in full denominators.",
            "No runtime, hardware, calibration, statistical significance or clinical benefit is measured.",
        ],
    }
    result["receipt_fingerprint"] = fingerprint(result)
    return result


def compare_timeline_attempts(
    manifest: object, attempts: object, *, expected_fingerprint: object
) -> JsonObject:
    """Score a complete case-by-arm ledger; reject unbound or missing attempts."""
    try:
        return _compare(manifest, attempts, expected_fingerprint)
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
