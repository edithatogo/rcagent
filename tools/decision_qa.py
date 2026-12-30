"""Bounded QA rubric evaluation and deterministic context selection for DM05.4.

This module provides model-free, deterministic helpers only. It never emits
composite "good RCA" scores or action effectiveness, approval, or blame labels,
and does not qualify any model, rubric, or clinical workflow.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject

SCHEMA_VERSION = "dm05.4-bounded-qa-1"

CONCERN_CRITERIA: tuple[str, ...] = (
    "evidence_linkage",
    "uncertainty_preservation",
    "alternative_explanations",
    "patient_family_concern_coverage",
    "systemic_mechanisms",
)

ACTION_CRITERIA: tuple[str, ...] = (
    "recommendation_specificity",
    "owner_timeframe",
    "process_outcome_balancing_measures",
)

ALL_QA_CRITERIA: tuple[str, ...] = CONCERN_CRITERIA + ACTION_CRITERIA
_CONCERN_SET: frozenset[str] = frozenset(CONCERN_CRITERIA)
_ALL_SET: frozenset[str] = frozenset(ALL_QA_CRITERIA)

FORBIDDEN_LABELS: frozenset[str] = frozenset(
    {
        "effective",
        "ineffective",
        "approved",
        "rejected",
        "blame",
        "blameless",
    }
)


@dataclass(frozen=True, slots=True)
class CriterionScore:
    """Single auditable Noul or ordinal Score entry bound to a source span."""

    criterion: str
    kind: str
    value: float | int | None
    source_anchor_id: str
    question: str
    critical: bool = False
    max_score: int = 4


@dataclass(frozen=True, slots=True)
class RiskRubricResult:
    """Per-criterion scores for one risk statement under a named rubric."""

    statement_id: str
    rubric_id: str
    scores: Mapping[str, float | int | None]


@dataclass(frozen=True, slots=True)
class ContextItem:
    """Candidate context entry for deterministic budget-bounded QA selection."""

    item_id: str
    text: str
    source_anchor_id: str
    critical: bool = False
    opposing: bool = False
    priority: int = 0
    terminal: bool = False


def _require_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _require_int(value: object, name: str, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return value


def _require_real_number(value: object, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must not be a boolean")
    if not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _validate_criterion_score(
    item: CriterionScore,
    *,
    noul_fail_threshold: float,
    score_fail_threshold: int,
) -> tuple[JsonObject, str]:
    if item.criterion not in _ALL_SET:
        raise ValueError(f"unknown QA criterion: {item.criterion}")
    anchor_id = _require_text(item.source_anchor_id, "source_anchor_id")
    question = _require_text(item.question, "question")
    max_score = _require_int(item.max_score, "max_score", minimum=1)

    if item.kind == "noul":
        if item.value is None:
            outcome = "unassessed"
            recorded: float | int | None = None
        else:
            numeric = _require_real_number(item.value, f"{item.criterion}.value")
            if numeric < 0.0 or numeric > 1.0:
                raise ValueError(f"{item.criterion}.value out of range [0.0, 1.0]: {numeric}")
            outcome = "fail" if numeric < noul_fail_threshold else "pass_advisory"
            recorded = numeric
    elif item.kind == "score":
        if item.value is None:
            outcome = "unassessed"
            recorded = None
        else:
            if isinstance(item.value, bool):
                raise ValueError(f"{item.criterion}.value must not be a boolean")
            if not isinstance(item.value, int):
                raise ValueError(f"{item.criterion}.value must be an integer for kind='score'")
            if item.value < 0 or item.value > max_score:
                raise ValueError(
                    f"{item.criterion}.value out of range [0, {max_score}]: {item.value}"
                )
            outcome = "fail" if item.value <= score_fail_threshold else "pass_advisory"
            recorded = item.value
    else:
        raise ValueError(f"unsupported criterion kind: {item.kind}")

    entry: JsonObject = {
        "criterion": item.criterion,
        "kind": item.kind,
        "value": recorded,
        "max_score": max_score if item.kind == "score" else None,
        "source_anchor_id": anchor_id,
        "question": question,
        "critical": bool(item.critical),
        "outcome": outcome,
    }
    return entry, outcome


def evaluate_qa_rubrics(
    scores: Sequence[CriterionScore],
    *,
    noul_fail_threshold: float = 0.5,
    score_fail_threshold: int = 1,
) -> JsonObject:
    """Evaluate separate concern-coverage and corrective-action QA rubrics.

    A composite "good RCA" score is intentionally withheld so critical failures
    cannot be masked by high scores on unrelated criteria.
    """
    noul_threshold = _require_real_number(noul_fail_threshold, "noul_fail_threshold")
    if noul_threshold < 0.0 or noul_threshold > 1.0:
        raise ValueError("noul_fail_threshold must be in [0.0, 1.0]")
    checked_score_threshold = _require_int(score_fail_threshold, "score_fail_threshold", minimum=0)

    seen: set[str] = set()
    concern_coverage: JsonObject = {}
    corrective_action_criteria: JsonObject = {}
    critical_failures: list[str] = []
    unassessed_criteria: list[str] = []
    non_critical_failures: list[str] = []

    for item in scores:
        if item.criterion in seen:
            raise ValueError(f"duplicate criterion: {item.criterion}")
        seen.add(item.criterion)

        entry, outcome = _validate_criterion_score(
            item,
            noul_fail_threshold=noul_threshold,
            score_fail_threshold=checked_score_threshold,
        )
        if item.criterion in _CONCERN_SET:
            concern_coverage[item.criterion] = entry
        else:
            corrective_action_criteria[item.criterion] = entry

        if outcome == "unassessed":
            unassessed_criteria.append(item.criterion)
            if item.critical:
                critical_failures.append(item.criterion)
        elif outcome == "fail":
            if item.critical:
                critical_failures.append(item.criterion)
            else:
                non_critical_failures.append(item.criterion)

    if critical_failures:
        status = "critical_failure"
    elif unassessed_criteria:
        status = "incomplete"
    elif non_critical_failures:
        status = "review_required"
    else:
        status = "criteria_met_advisory"

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "composite_score_withheld": True,
        "derived_labels": [],
        "concern_coverage": concern_coverage,
        "corrective_action_criteria": corrective_action_criteria,
        "critical_failures": sorted(critical_failures),
        "unassessed_criteria": sorted(unassessed_criteria),
    }
    payload["digest"] = fingerprint(payload)
    return payload


def compare_risk_statements(a: RiskRubricResult, b: RiskRubricResult) -> JsonObject:
    """Compare two risk statements scored under the exact same rubric identity."""
    statement_a = _require_text(a.statement_id, "a.statement_id")
    statement_b = _require_text(b.statement_id, "b.statement_id")
    rubric_a = _require_text(a.rubric_id, "a.rubric_id")
    rubric_b = _require_text(b.rubric_id, "b.rubric_id")
    if rubric_a != rubric_b:
        raise ValueError(f"rubric_id mismatch: {rubric_a} != {rubric_b}")

    keys_a = set(a.scores.keys())
    keys_b = set(b.scores.keys())
    if keys_a != keys_b:
        raise ValueError("criterion keys must match across compared risk statements")

    deltas: dict[str, float | int | None] = {}
    missing_pairs: list[str] = []
    for key in sorted(keys_a):
        left = a.scores[key]
        right = b.scores[key]
        if left is None or right is None:
            deltas[key] = None
            missing_pairs.append(key)
            continue
        left_num = _require_real_number(left, f"a.scores.{key}")
        right_num = _require_real_number(right, f"b.scores.{key}")
        diff = right_num - left_num
        if isinstance(left, int) and isinstance(right, int):
            deltas[key] = int(diff)
        else:
            deltas[key] = round(diff, 12)

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "rubric_id": rubric_a,
        "statement_a": statement_a,
        "statement_b": statement_b,
        "composite_score_withheld": True,
        "derived_labels": [],
        "compared_criteria": sorted(keys_a),
        "deltas": deltas,
        "missing_pairs": missing_pairs,
    }
    payload["digest"] = fingerprint(payload)
    return payload


def select_qa_context(items: Sequence[ContextItem], *, max_chars: int) -> JsonObject:
    """Select QA context deterministically while prioritising protected evidence."""
    budget = _require_int(max_chars, "max_chars", minimum=0)

    seen: set[str] = set()
    validated: list[ContextItem] = []
    for item in items:
        item_id = _require_text(item.item_id, "item_id")
        anchor_id = _require_text(item.source_anchor_id, "source_anchor_id")
        priority = _require_int(item.priority, f"priority for {item_id}")
        if item_id in seen:
            raise ValueError(f"duplicate item_id: {item_id}")
        seen.add(item_id)
        validated.append(
            ContextItem(
                item_id=item_id,
                text=item.text,
                source_anchor_id=anchor_id,
                critical=bool(item.critical),
                opposing=bool(item.opposing),
                priority=priority,
                terminal=bool(item.terminal),
            )
        )

    ordered = sorted(
        validated,
        key=lambda entry: (
            not (entry.terminal or entry.critical or entry.opposing),
            not entry.terminal,
            not entry.critical,
            not entry.opposing,
            -entry.priority,
            entry.item_id,
        ),
    )

    used_chars = 0
    selected_ids: list[str] = []
    omitted_ids: list[str] = []
    unfitted_protected_ids: list[str] = []
    preserved_critical_ids: list[str] = []
    preserved_opposing_ids: list[str] = []
    preserved_terminal_ids: list[str] = []

    for entry in ordered:
        cost = len(entry.text)
        protected = entry.terminal or entry.critical or entry.opposing
        if used_chars + cost <= budget:
            selected_ids.append(entry.item_id)
            used_chars += cost
            if entry.critical:
                preserved_critical_ids.append(entry.item_id)
            if entry.opposing:
                preserved_opposing_ids.append(entry.item_id)
            if entry.terminal:
                preserved_terminal_ids.append(entry.item_id)
        else:
            omitted_ids.append(entry.item_id)
            if protected:
                unfitted_protected_ids.append(entry.item_id)

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "max_chars": budget,
        "used_chars": used_chars,
        "selected_ids": selected_ids,
        "omitted_ids": omitted_ids,
        "unfitted_protected_ids": unfitted_protected_ids,
        "budget_exhausted_for_protected": bool(unfitted_protected_ids),
        "preserved_critical_ids": preserved_critical_ids,
        "preserved_opposing_ids": preserved_opposing_ids,
        "preserved_terminal_ids": preserved_terminal_ids,
    }
    payload["digest"] = fingerprint(payload)
    return payload
