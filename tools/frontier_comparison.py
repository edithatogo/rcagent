"""Matched FAW13 observations and bounded D7 cards over the Track 20 scorer.

No runtime or study is created here. Supplied observations remain synthetic;
different declared model families do not prove independent errors. The caller
must protect the complete design fingerprint before observing any outputs.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from math import isfinite

from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, require_object
from tools.timeline_comparison import (
    compare_timeline_attempts,
    comparison_fingerprint,
    comparison_inputs,
)

ROLES = ("single_model", "same_model_critic", "diverse_verifier", "deterministic_nlp")
_ERROR = "invalid or inadmissible frontier comparison"
_RESOURCES = {"tokens", "tool_calls", "time_ms"}
_ATTEMPT_FIELDS = {
    "arm_id",
    "case_id",
    "view_fingerprint",
    "harness_fingerprint",
    "status",
    "predictions",
}


def _object(value: object, keys: set[str] | None = None) -> JsonObject:
    kind = type(value)
    if kind is not dict:
        raise ValueError(_ERROR)
    row = require_object(value, context="frontier record")
    if any(type(key) is not str for key in row) or (keys is not None and set(row) != keys):
        raise ValueError(_ERROR)
    return row


def _rows(value: object, maximum: int) -> list[object]:
    kind = type(value)
    if kind is not list or not is_array(value) or len(value) > maximum:
        raise ValueError(_ERROR)
    return value


def _text(value: object) -> str:
    if type(value) is not str or not value or len(value.encode("utf-8")) > 128:
        raise ValueError(_ERROR)
    return value


def _digest(value: object) -> str:
    text = _text(value)
    if re.fullmatch(r"sha256:[0-9a-f]{64}", text) is None:
        raise ValueError(_ERROR)
    return text


def _integer(value: object) -> int:
    if type(value) is not int or not 0 <= value <= 2**31 - 1:
        raise ValueError(_ERROR)
    return value


def _resources(value: object) -> dict[str, int]:
    return {key: _integer(item) for key, item in _object(value, _RESOURCES).items()}


def _configurations(value: object) -> dict[str, JsonObject]:
    result: dict[str, JsonObject] = {}
    for item in _rows(value, 4):
        row = _object(
            item,
            {
                "role",
                "generator_fingerprint",
                "generator_family",
                "verifier_fingerprint",
                "verifier_family",
                "budget",
            },
        )
        role = _text(row["role"])
        generator, family = _digest(row["generator_fingerprint"]), _text(row["generator_family"])
        budget = _resources(row["budget"])
        if role not in ROLES or role in result or not budget["tokens"] or not budget["time_ms"]:
            raise ValueError(_ERROR)
        if role == "single_model":
            if row["verifier_fingerprint"] is not None or row["verifier_family"] is not None:
                raise ValueError(_ERROR)
        else:
            verifier, verifier_family = (
                _digest(row["verifier_fingerprint"]),
                _text(row["verifier_family"]),
            )
            if (
                (
                    role == "same_model_critic"
                    and (verifier != generator or verifier_family != family)
                )
                or (
                    role == "diverse_verifier"
                    and (verifier == generator or verifier_family == family)
                )
                or (
                    role == "deterministic_nlp"
                    and (verifier_family != "deterministic-nlp" or verifier == generator)
                )
            ):
                raise ValueError(_ERROR)
        result[role] = row
    if set(result) != set(ROLES):
        raise ValueError(_ERROR)
    single = result["single_model"]
    if any(
        row[key] != single[key]
        for row in result.values()
        for key in ("generator_fingerprint", "generator_family", "budget")
    ):
        raise ValueError(_ERROR)
    return result


@dataclass(frozen=True)
class _Plan:
    comparison: JsonObject
    cases: dict[str, JsonObject]
    configurations: dict[str, JsonObject]
    critical: dict[str, set[str]]
    criteria: JsonObject
    frozen: str


def _prepare(manifest: object, expected: object) -> _Plan:
    row = _object(
        manifest,
        {
            "schema_version",
            "comparison",
            "configurations",
            "critical_targets",
            "criteria",
            "provenance",
        },
    )
    if (
        _text(row["schema_version"]) != "frontier-comparison-1.0"
        or _text(row["provenance"]) != "authored-synthetic-observations-no-model-execution"
    ):
        raise ValueError(_ERROR)
    configurations = _configurations(row["configurations"])
    criteria = _object(
        row["criteria"],
        {
            "min_precision",
            "min_recall",
            "min_coverage",
            "max_material_errors",
            "max_critical_omissions",
        },
    )
    for key, value in criteria.items():
        if key.startswith("min_"):
            if (
                type(value) not in (float, int)
                or not isinstance(value, (float, int))
                or not isfinite(value)
                or not 0 <= value <= 1
            ):
                raise ValueError(_ERROR)
        else:
            _integer(value)
    comparison = _object(row["comparison"])
    # The native seam owns source/span, split, query and JSON-budget checks.
    # Its digest is nested in the externally frozen complete design below.
    views = comparison_inputs(comparison, expected_fingerprint=comparison_fingerprint(comparison))
    if {_text(arm) for arm in _rows(comparison["arms"], 4)} != set(ROLES):
        raise ValueError(_ERROR)
    identities = {_text(view["case_id"]) for view in views}
    cases = {
        _text(case["case_id"]): case
        for item in _rows(comparison["cases"], 32)
        if (case := _object(item))["case_id"] in identities
    }
    critical: dict[str, set[str]] = {}
    for item in _rows(row["critical_targets"], 32):
        declaration = _object(item, {"case_id", "target_ids"})
        identity = _text(declaration["case_id"])
        targets = [_text(target) for target in _rows(declaration["target_ids"], 32)]
        if identity not in cases or identity in critical or len(set(targets)) != len(targets):
            raise ValueError(_ERROR)
        available = {
            _text(_object(target)["id"]) for target in _rows(cases[identity]["references"], 32)
        }
        if not set(targets) <= available:
            raise ValueError(_ERROR)
        critical[identity] = set(targets)
    frozen = _digest(expected)
    if set(critical) != set(cases) or fingerprint(manifest) != frozen:
        raise ValueError(_ERROR)
    return _Plan(comparison, cases, configurations, critical, criteria, frozen)


def frontier_inputs(manifest: object, *, expected_fingerprint: object) -> list[JsonObject]:
    """Project the existing reference-free Track 20 inputs from a frozen design."""
    try:
        plan = _prepare(manifest, expected_fingerprint)
        return comparison_inputs(plan.comparison, expected_fingerprint=fingerprint(plan.comparison))
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None


def _normalised_attempt(attempt: JsonObject) -> JsonObject:
    predictions = attempt["predictions"]
    return {
        **attempt,
        "predictions": sorted(predictions, key=canonical_bytes)
        if is_array(predictions)
        else predictions,
    }


def _observations(
    plan: _Plan, observations: object
) -> tuple[JsonObject, dict[tuple[str, str], JsonObject], str, list[JsonObject]]:
    supplied: list[JsonObject] = []
    attempts: list[JsonObject] = []
    for item in _rows(observations, 128):
        row = _object(item, {"attempt", "generator_output_fingerprint", "usage"})
        attempts.append(_object(row["attempt"], _ATTEMPT_FIELDS))
        _digest(row["generator_output_fingerprint"])
        _resources(row["usage"])
        supplied.append(row)
    native = compare_timeline_attempts(
        plan.comparison, attempts, expected_fingerprint=fingerprint(plan.comparison)
    )
    originals = {
        (_text(attempt["arm_id"]), _text(attempt["case_id"])): attempt for attempt in attempts
    }
    normalised: list[JsonObject] = []
    adjusted: dict[tuple[str, str], JsonObject] = {}
    failures: list[JsonObject] = []
    for row in supplied:
        attempt = _normalised_attempt(_object(row["attempt"]))
        arm, identity = _text(attempt["arm_id"]), _text(attempt["case_id"])
        candidate = _normalised_attempt(originals["single_model", identity])
        if row["generator_output_fingerprint"] != fingerprint(candidate["predictions"]):
            raise ValueError(_ERROR)
        usage, budget = _resources(row["usage"]), _resources(plan.configurations[arm]["budget"])
        normalised.append({**row, "attempt": attempt})
        if any(usage[key] > budget[key] for key in _RESOURCES):
            failures.append({"arm": arm, "case_id": identity})
            invalid: JsonObject = {**attempt, "status": "invalid", "predictions": []}
            attempt = invalid
        adjusted[arm, identity] = attempt
    if failures:
        native = compare_timeline_attempts(
            plan.comparison,
            list(adjusted.values()),
            expected_fingerprint=fingerprint(plan.comparison),
        )
    return (
        native,
        adjusted,
        fingerprint(sorted(normalised, key=canonical_bytes)),
        sorted(failures, key=canonical_bytes),
    )


@dataclass(frozen=True)
class _Slot:
    known: bool
    answered: bool
    correct: bool
    abstained: bool
    failed: bool
    critical: bool

    @property
    def error(self) -> bool:
        return self.answered and not self.correct


def _slots(
    plan: _Plan, native: JsonObject, attempts: dict[tuple[str, str], JsonObject]
) -> dict[tuple[str, str, str], _Slot]:
    result: dict[tuple[str, str, str], _Slot] = {}
    for item in _rows(native["case_scores"], 128):
        scored = _object(item)
        arm, identity, status = (_text(scored[key]) for key in ("arm_id", "case_id", "status"))
        predictions: dict[str, JsonObject] = {}
        if status == "completed":
            for raw in _rows(attempts[arm, identity]["predictions"], 32):
                prediction = _object(raw)
                predictions[_text(prediction["id"])] = prediction
        for raw in _rows(plan.cases[identity]["references"], 32):
            target = _object(raw)
            tid = _text(target["id"])
            prediction = predictions.get(tid)
            known = target["expected"] is not None
            answered = prediction is not None and prediction["value"] is not None
            correct = bool(
                known
                and answered
                and prediction is not None
                and prediction["value"] == target["expected"]
                and prediction["field"] == target["field"]
                and sorted(_text(anchor) for anchor in _rows(prediction["evidence_ids"], 8))
                == sorted(_text(anchor) for anchor in _rows(target["evidence_ids"], 8))
            )
            result[arm, identity, tid] = _Slot(
                known,
                answered,
                correct,
                status == "abstained" or (status == "completed" and not answered),
                status not in ("completed", "abstained"),
                tid in plan.critical[identity],
            )
    return result


def _scores(native: JsonObject, slots: dict[tuple[str, str, str], _Slot]) -> JsonObject:
    result: JsonObject = {}
    cases = _integer(native["test_cases"])
    for arm in ROLES:
        base = _object(_object(native["scores"])[arm])
        selected = {key: slot for key, slot in slots.items() if key[0] == arm}
        correct, known, answered, overclaims, unknown = (
            _integer(base[key])
            for key in (
                "correct_known",
                "eligible_known",
                "answered_known",
                "unknown_overclaims",
                "unknown_targets",
            )
        )
        useful = sum(not slot.known and slot.abstained for slot in selected.values())
        material_cases = len(
            {key[1] for key, slot in selected.items() if slot.critical and slot.error}
        )
        omitted_cases = len(
            {
                key[1]
                for key, slot in selected.items()
                if slot.critical and slot.known and not slot.answered
            }
        )
        result[arm] = {
            **base,
            "precision": correct / (answered + overclaims) if answered + overclaims else None,
            "recall": correct / known if known else None,
            "useful_coverage": correct / known if known else None,
            "useful_abstentions": useful,
            "useful_abstention_rate": useful / unknown if unknown else None,
            "harmful_abstentions": sum(slot.known and slot.abstained for slot in selected.values()),
            "unavailable_known": sum(slot.known and slot.failed for slot in selected.values()),
            "material_errors": sum(slot.critical and slot.error for slot in selected.values()),
            "critical_omissions": sum(
                slot.critical and slot.known and not slot.answered for slot in selected.values()
            ),
            "cases_with_material_error": material_cases,
            "cases_with_critical_omission": omitted_cases,
            "material_error_case_rate": material_cases / cases,
            "critical_omission_case_rate": omitted_cases / cases,
        }
    return result


def _contrasts(plan: _Plan, slots: dict[tuple[str, str, str], _Slot]) -> list[JsonObject]:
    """Retain every generator error, including unassessed failed checks.

    Conditional miss conservatively counts joint errors plus failed assessment;
    the observed joint-error rate counts only wrong outputs. Both use the full
    generator-error denominator.
    """
    result: list[JsonObject] = []
    for arm in ROLES[1:]:
        paired = [
            (key[1], base, slots[arm, key[1], key[2]])
            for key, base in slots.items()
            if key[0] == "single_model"
        ]
        errors = sum(base.error for _, base, _ in paired)
        joint = sum(base.error and checked.error for _, base, checked in paired)
        blocked = sum(base.error and checked.abstained for _, base, checked in paired)
        corrected = sum(base.error and checked.correct for _, base, checked in paired)
        unassessed = sum(base.error and checked.failed for _, base, checked in paired)
        if joint + blocked + corrected + unassessed != errors:
            raise ValueError(_ERROR)
        families: dict[str, list[tuple[_Slot, _Slot]]] = {}
        for identity, base, checked in paired:
            family = _text(plan.cases[identity]["root_family_id"])
            families.setdefault(family, []).append((base, checked))
        family_differences = {
            family: sum(checked.correct - base.correct for base, checked in pairs)
            / sum(base.known for base, _ in pairs)
            for family, pairs in sorted(families.items())
        }
        result.append(
            {
                "arm": arm,
                "generator_errors": errors,
                "joint_errors": joint,
                "observed_joint_error_rate": joint / errors if errors else None,
                "generator_errors_unassessed_by_failure": unassessed,
                "conditional_miss_rate": (joint + unassessed) / errors if errors else None,
                "conditional_miss_rate_basis": "observed_joint_errors_plus_unassessed_failures",
                "blocked_generator_errors": blocked,
                "corrected_generator_errors": corrected,
                "false_blocking": sum(
                    base.correct and checked.abstained for _, base, checked in paired
                ),
                "correct_answers_lost_to_failure": sum(
                    base.correct and checked.failed for _, base, checked in paired
                ),
                "new_errors": sum(not base.error and checked.error for _, base, checked in paired),
                "family_differences": family_differences,
                "difference": "checked_minus_single_full_denominator_recall",
                "mean_family_difference": sum(family_differences.values())
                / len(family_differences),
            }
        )
    return result


def _cards(plan: _Plan, scores: JsonObject, observations: str) -> list[JsonObject]:
    result: list[JsonObject] = []
    for arm in ROLES:
        score = _object(scores[arm])
        reasons: list[str] = []
        for key, threshold in plan.criteria.items():
            metric = score[key.removeprefix("min_").removeprefix("max_")]
            if not isinstance(threshold, (int, float)) or (
                metric is None
                or not isinstance(metric, (int, float))
                or (metric < threshold if key.startswith("min_") else metric > threshold)
            ):
                reasons.append(key)
        states = _object(score["states"])
        if any(_integer(states[state]) for state in ("failed", "timeout", "invalid")):
            reasons.append("incomplete_valid_execution")
        card: JsonObject = {
            "schema_version": "frontier-qualification-card-1.0",
            "arm": arm,
            "scope": "visible-synthetic-labelled-slot-contract",
            "outcome": "rejected" if reasons else "synthetic_thresholds_met",
            "reasons": sorted(reasons),
            "design_fingerprint": plan.frozen,
            "configuration_fingerprint": fingerprint(plan.configurations[arm]),
            "observations_fingerprint": observations,
            "criteria": dict(plan.criteria),
            "empirical_qualification": "unqualified",
            "clinical_qualification": "none",
            "model_execution_verified": False,
        }
        card["card_fingerprint"] = fingerprint(card)
        result.append(card)
    return result


def compare_frontier_attempts(
    manifest: object, observations: object, *, expected_fingerprint: object
) -> JsonObject:
    """Score all four matched supplied arms without treating agreement as truth."""
    try:
        plan = _prepare(manifest, expected_fingerprint)
        native, attempts, observed, failures = _observations(plan, observations)
        slots = _slots(plan, native, attempts)
        scores = _scores(native, slots)
        result: JsonObject = {
            "schema_version": "frontier-comparison-receipt-1.1",
            "scope": "visible-synthetic-labelled-slot-contract",
            "design_fingerprint": plan.frozen,
            "observations_fingerprint": observed,
            "native_comparison": native,
            "cases": native["test_cases"],
            "declared_families": native["declared_test_families"],
            "attempts": native["attempts"],
            "scores": scores,
            "contrasts": _contrasts(plan, slots),
            "budget_failures": failures,
            "cards": _cards(plan, scores, observed),
            "confidence_intervals": None,
            "model_execution_verified": False,
            "clinical_qualification": "none",
            "limitations": [
                "Supplied synthetic observations and resource declarations do not prove runtime execution or containment.",
                "The same source views are shared by all arms; different declared families do not establish model or source independence.",
                "Literal critical-slot labels are authored engineering targets, not adjudicated clinical materiality.",
                "Explicit useful abstention excludes failures, timeouts and invalid outputs; all remain in eligible denominators.",
                "Distinct case families, sealed external references, calibrated margins, observed resources and case-clustered uncertainty remain external qualification dependencies.",
            ],
        }
        result["receipt_fingerprint"] = fingerprint(result)
        return result
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
