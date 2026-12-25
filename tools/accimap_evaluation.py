"""Descriptive agreement and correction counts for frozen synthetic AcciMaps.

Responses are declarations, not authenticated participant observations. Agreement
does not establish correctness; annotation changes do not measure facilitator work.
"""

from __future__ import annotations

import math
from collections import Counter
from itertools import combinations

from tools.accimap import PROFILES, graph_fingerprint, validate_accimap
from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, object_rows, require_object

_FIELDS = {"analyst_id", "analyst_class", "graph_fingerprint", "status", "nodes", "edges"}
_CLASSES = {"agent", "human", "authored-synthetic"}
_STATES = ("valid", "missing", "invalid", "abstained")


def _text(value: object, context: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 128:
        raise ValueError(f"{context} must be nonempty text of at most 128 characters")
    try:
        value.encode("utf-8")
    except UnicodeError as exc:
        raise ValueError(f"{context} contains invalid Unicode") from exc
    return value


def _frame(graph: object, record: object) -> JsonObject:
    if errors := validate_accimap(graph, record):
        raise ValueError("invalid AcciMap: " + "; ".join(errors))
    return require_object(graph, context="graph")


def _items(graph: JsonObject, domain: str) -> list[str]:
    key = "node_id" if domain == "nodes" else "edge_id"
    return sorted(_text(row[key], key) for row in object_rows(graph[domain]))


def _sheet(value: object, graph: JsonObject) -> JsonObject:
    sheet = require_object(value, context="analyst submission")
    if set(sheet) != _FIELDS:
        raise ValueError("analyst submission fields are invalid")
    _text(sheet["analyst_id"], "analyst_id")
    if not isinstance(sheet["analyst_class"], str) or sheet["analyst_class"] not in _CLASSES:
        raise ValueError("analyst_class must be agent, human or authored-synthetic")
    if sheet["graph_fingerprint"] != graph_fingerprint(graph):
        raise ValueError("analyst submission has a stale graph_fingerprint")
    if not isinstance(sheet["status"], str) or sheet["status"] not in {
        "completed",
        "invalid",
        "abstained",
    }:
        raise ValueError("submission status must be completed, invalid or abstained")
    for domain in ("nodes", "edges"):
        labels = require_object(sheet[domain], context=domain)
        if set(labels) - set(_items(graph, domain)):
            raise ValueError(f"{domain} contain unknown item identities")
        for label in labels.values():
            if label is not None and not isinstance(label, (str, bool, int, float)):
                raise ValueError("annotation values must be JSON scalars")
            if isinstance(label, float) and not math.isfinite(label):
                raise ValueError("annotation values must be finite")
            if isinstance(label, str) and len(label) > 4096:
                raise ValueError("annotation text exceeds 4096 characters")
    try:
        if len(canonical_bytes(sheet)) > 2 * 1024 * 1024:
            raise ValueError("analyst submission exceeds 2 MiB")
    except (TypeError, UnicodeError, OverflowError) as exc:
        raise ValueError("analyst submission cannot be encoded as JSON") from exc
    return sheet


def _cells(
    sheet: JsonObject | None, graph: JsonObject, domain: str
) -> dict[str, tuple[str, str | None]]:
    labels = require_object(sheet[domain], context=domain) if sheet is not None else {}
    levels = {level for level, _ in PROFILES[_text(graph["profile_id"], "profile_id")]}
    choices = levels if domain == "nodes" else {"supported", "hypothesis", "contested", "absent"}
    cells: dict[str, tuple[str, str | None]] = {}
    for identity in _items(graph, domain):
        if sheet is None:
            cell = ("missing", None)
        elif sheet["status"] != "completed":
            cell = (_text(sheet["status"], "status"), None)
        elif identity not in labels:
            cell = ("missing", None)
        elif labels[identity] == "abstain":
            cell = ("abstained", None)
        elif domain == "nodes" and labels[identity] is None:
            cell = ("valid", "unassigned")
        elif isinstance(label := labels[identity], str) and label in choices:
            cell = ("valid", label)
        else:
            cell = ("invalid", None)
        cells[identity] = cell
    return cells


def _agreement(
    graph: JsonObject, domain: str, analysts: list[str], sheets: dict[str, JsonObject]
) -> JsonObject:
    cells = {analyst: _cells(sheets.get(analyst), graph, domain) for analyst in analysts}
    counts = Counter(state for rows in cells.values() for state, _ in rows.values())
    confusion: Counter[tuple[str, str]] = Counter()
    comparable = equal = 0
    items = _items(graph, domain)
    for left, right in combinations(analysts, 2):
        for identity in items:
            left_state, left_label = cells[left][identity]
            right_state, right_label = cells[right][identity]
            if left_state == right_state == "valid":
                if left_label is None or right_label is None:
                    raise ValueError("valid comparison requires labels")
                comparable += 1
                equal += left_label == right_label
                confusion[(left_label, right_label)] += 1
    denominator = len(items) * len(analysts) * (len(analysts) - 1) // 2
    return {
        "item_ids": items,
        "expected_responses": len(items) * len(analysts),
        "response_counts": {state: counts[state] for state in _STATES},
        "pair_denominator": denominator,
        "comparable_pairs": comparable,
        "agreeing_pairs": equal,
        "agreement_over_all_pairs": equal / denominator if denominator else None,
        "agreement_among_comparable": equal / comparable if comparable else None,
        "confusion_counts": [
            {"left": left, "right": right, "count": count}
            for (left, right), count in sorted(confusion.items())
        ],
    }


def evaluate_analyst_agreement(
    graph: object, record: object, expected_analyst_ids: object, submissions: object
) -> JsonObject:
    """Account for every expected response; missing/invalid/abstained pairs never agree."""
    frame = _frame(graph, record)
    if not is_array(expected_analyst_ids) or not 2 <= len(expected_analyst_ids) <= 32:
        raise ValueError("expected_analyst_ids must list two to 32 analysts")
    analysts = sorted(_text(item, "analyst_id") for item in expected_analyst_ids)
    if len(set(analysts)) != len(analysts):
        raise ValueError("duplicate expected analyst identity")
    if not is_array(submissions) or len(submissions) > len(analysts):
        raise ValueError("submissions must be a bounded list")
    sheets: dict[str, JsonObject] = {}
    for submission in submissions:
        sheet = _sheet(submission, frame)
        analyst = _text(sheet["analyst_id"], "analyst_id")
        if analyst not in analysts or analyst in sheets:
            raise ValueError("unknown or duplicate submitted analyst identity")
        sheets[analyst] = sheet
    return {
        "schema_version": "accimap-agreement-1.0",
        "scope": "generated-synthetic-descriptive-only",
        "graph_fingerprint": graph_fingerprint(frame),
        "expected_analyst_ids": analysts,
        "submitted_analyst_ids": sorted(sheets),
        "missing_analyst_ids": sorted(set(analysts) - set(sheets)),
        "response_fingerprints": {key: fingerprint(sheets[key]) for key in sorted(sheets)},
        "declared_analyst_classes": {key: sheets[key]["analyst_class"] for key in sorted(sheets)},
        "participant_identity_authenticated": False,
        "nodes": _agreement(frame, "nodes", analysts, sheets),
        "edges": _agreement(frame, "edges", analysts, sheets),
        "limitations": [
            "Agreement describes submitted annotations, not causal or clinical correctness.",
            "Declared participant classes do not establish actual human evaluation.",
            "No clinical, facilitator or population qualification is established.",
        ],
    }


def compare_corrections(
    graph: object,
    record: object,
    before: object,
    after: object,
    *,
    measured_seconds: object = None,
) -> JsonObject:
    """Count annotation changes; optional time is an explicit caller measurement declaration."""
    frame = _frame(graph, record)
    initial, final = _sheet(before, frame), _sheet(after, frame)
    if (initial["analyst_id"], initial["analyst_class"]) != (
        final["analyst_id"],
        final["analyst_class"],
    ):
        raise ValueError("correction sheets must identify the same analyst and class")
    if measured_seconds is not None:
        if isinstance(measured_seconds, bool) or not isinstance(measured_seconds, (int, float)):
            raise ValueError("measured_seconds must be finite, nonnegative and not boolean")
        try:
            valid_time = math.isfinite(measured_seconds) and measured_seconds >= 0
        except OverflowError:
            valid_time = False
        if not valid_time:
            raise ValueError("measured_seconds must be finite, nonnegative and not boolean")
    domains: JsonObject = {}
    for domain in ("nodes", "edges"):
        left, right = _cells(initial, frame, domain), _cells(final, frame, domain)
        left_values = require_object(initial[domain], context=domain)
        right_values = require_object(final[domain], context=domain)
        changed = [
            identity
            for identity in _items(frame, domain)
            if left[identity] != right[identity]
            or (identity in left_values) != (identity in right_values)
            or canonical_bytes(left_values.get(identity))
            != canonical_bytes(right_values.get(identity))
        ]
        domains[domain] = {
            "item_denominator": len(left),
            "changed_item_ids": changed,
            "changed_item_count": len(changed),
            "became_valid": sum(
                left[key][0] != "valid" and right[key][0] == "valid" for key in left
            ),
            "ceased_valid": sum(
                left[key][0] == "valid" and right[key][0] != "valid" for key in left
            ),
        }
    return {
        "schema_version": "accimap-corrections-1.0",
        "scope": "generated-synthetic-descriptive-only",
        "graph_fingerprint": graph_fingerprint(frame),
        "before_fingerprint": fingerprint(initial),
        "after_fingerprint": fingerprint(final),
        "annotation_changes": domains,
        "caller_declared_measured_seconds": measured_seconds,
        "time_verified": False,
        "limitations": [
            "Changed-item counts are annotation differences, not adjudicated corrections.",
            "Time is caller-declared; annotation counts do not measure human burden.",
            "No clinical or facilitator qualification is established.",
        ],
    }
