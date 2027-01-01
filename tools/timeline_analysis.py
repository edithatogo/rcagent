"""Model-free paired analysis over the existing frozen timeline comparators.

The original comparators remain responsible for source, view and complete-ledger
admission. Family IDs are declarations, not proof of population independence.
Reanalysis neither executes a model nor changes the original experiment receipt.
"""

from __future__ import annotations

import random
from collections import Counter
from copy import deepcopy
from itertools import combinations
from math import floor, isfinite
from statistics import fmean

from tools.cognitive_autopsy_comparison import compare_cognitive_autopsy
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, is_object
from tools.timeline_comparison import STATES, compare_timeline_attempts

_ERROR = "invalid timeline analysis input"


def _object(value: object, keys: set[str] | None = None) -> JsonObject:
    if not is_object(value) or type(value) is not dict:
        raise ValueError(_ERROR)
    if any(type(key) is not str for key in value) or (keys is not None and set(value) != keys):
        raise ValueError(_ERROR)
    return value


def _rows(value: object) -> list[JsonObject]:
    if not is_array(value) or type(value) is not list or not 1 <= len(value) <= 512:
        raise ValueError(_ERROR)
    return [_object(row) for row in value]


def _text(value: object) -> str:
    if type(value) is not str or not value or len(value) > 128:
        raise ValueError(_ERROR)
    try:
        if len(value.encode("utf-8")) > 128:
            raise ValueError(_ERROR)
    except UnicodeError:
        raise ValueError(_ERROR) from None
    return value


def _integer(value: object, minimum: int = 0, maximum: int = 2**63 - 1) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(_ERROR)
    return value


def _number(value: object) -> float:
    if type(value) not in (int, float) or not isinstance(value, (int, float)):
        raise ValueError(_ERROR)
    if not -1 <= value <= 1:
        raise ValueError(_ERROR)
    return float(value)


def _quantile(values: list[float], probability: float) -> float:
    """Linear interpolation at (n - 1) p, including the one-value case."""
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    low = floor(position)
    high = min(low + 1, len(ordered) - 1)
    if low == high or position == low or ordered[low] == ordered[high]:
        return ordered[low]
    estimate = ordered[low] + (ordered[high] - ordered[low]) * (position - low)
    return max(ordered[low], min(ordered[high], estimate))


def paired_family_summary(
    differences: object, *, seed: int = 0, resamples: int = 2000
) -> JsonObject:
    """Equal-family percentile bootstrap of supplied right-minus-left differences.

    All cases remain counted. A null difference is undefined for that metric,
    such as an unknown-only case; it is not zero and is not a missing attempt.
    The caller owns correct grouping and pair construction. This low-level
    numerical function does not authenticate a model run or source population.
    """
    _integer(seed, maximum=2**32 - 1)
    _integer(resamples, minimum=100, maximum=10_000)
    seen: set[str] = set()
    groups: dict[str, list[tuple[str, float]]] = {}
    undefined: list[str] = []
    for item in _rows(differences):
        row = _object(item, {"case_id", "root_family_id", "difference"})
        case, family = _text(row["case_id"]), _text(row["root_family_id"])
        if case in seen:
            raise ValueError(_ERROR)
        seen.add(case)
        values = groups.setdefault(family, [])
        if row["difference"] is None:
            undefined.append(case)
        else:
            values.append((case, _number(row["difference"])))
    family_means = {
        family: fmean(value for _, value in sorted(values))
        for family, values in sorted(groups.items())
        if values
    }
    case_values = [value for family in sorted(groups) for _, value in sorted(groups[family])]
    means = list(family_means.values())
    if len(means) * resamples > 2_000_000:
        raise ValueError(_ERROR)
    interval: list[float] | None = None
    reason: str | None = None
    if not means:
        reason = "no_defined_case_differences"
    elif len(means) < 2:
        reason = "fewer_than_two_declared_families"
    else:
        rng = random.Random(seed)  # nosec B311 # seeded statistical resampling, never security or identifiers
        estimates = [fmean(rng.choices(means, k=len(means))) for _ in range(resamples)]
        interval = [_quantile(estimates, 0.025), _quantile(estimates, 0.975)]
    return {
        "case_count": len(seen),
        "cases_with_defined_difference": len(case_values),
        "undefined_case_ids": sorted(undefined),
        "declared_family_count": len(groups),
        "families_with_defined_difference": len(means),
        "family_differences": family_means,
        "mean_case_difference": fmean(case_values) if case_values else None,
        "mean_family_difference": fmean(means) if means else None,
        "resampling_unit": "root_family_id",
        "weighting": "equal_cases_within_family_then_equal_families",
        "seed": seed,
        "resamples": resamples if interval is not None else 0,
        "requested_resamples": resamples,
        "quantile_method": "linear_interpolation_at_n_minus_one_times_p",
        "interval_95": interval,
        "interval_unavailable_reason": reason,
        "interpretation": "Exploratory conditional-on-declared-groups interval; independence, population coverage and clinical validity are not established.",
    }


def _count(row: JsonObject, field: str) -> int:
    return _integer(row[field])


def _analyse(
    report: JsonObject,
    *,
    cognitive: bool,
    seed: int,
    resamples: int,
    temporal_metrics: JsonObject | None = None,
) -> JsonObject:
    score_rows = _rows(report["case_scores"])
    arm_key = "arm" if cognitive else "arm_id"
    by_key = {(_text(row[arm_key]), _text(row["case_id"])): row for row in score_rows}
    arms = sorted(_object(report["scores"]))
    cases = sorted({_text(row["case_id"]) for row in score_rows})
    statuses = (
        {
            (_text(row["arm"]), _text(row["case_id"])): _text(row["status"])
            for row in _rows(report["attempt_ledger"])
        }
        if cognitive
        else {key: _text(row["status"]) for key, row in by_key.items()}
    )
    enhanced: JsonObject = {}
    for arm in arms:
        summary = deepcopy(_object(_object(report["scores"])[arm]))
        selected = [by_key[arm, case] for case in cases]
        summary.update(
            {
                "incorrect_answered_known": _count(summary, "answered_known")
                - _count(summary, "correct_known"),
                "useful_coverage": summary["accuracy_full_denominator"],
                "cases_with_labelled_error": sum(
                    _count(row, "answered_known") > _count(row, "correct_known")
                    or _count(row, "unknown_overclaims") > 0
                    for row in selected
                ),
                "unknown_targets_by_attempt_state": {
                    state: sum(
                        _count(row, "unknown_targets")
                        for case, row in zip(cases, selected, strict=True)
                        if statuses[arm, case] == state
                    )
                    for state in STATES
                },
            }
        )
        enhanced[arm] = summary
    paired: list[JsonObject] = []
    for left, right in combinations(arms, 2):
        differences: list[JsonObject] = []
        for case in cases:
            first, second = by_key[left, case], by_key[right, case]
            known = _count(first, "eligible_known")
            differences.append(
                {
                    "case_id": case,
                    "root_family_id": first["root_family_id"],
                    "difference": (_count(second, "correct_known") - _count(first, "correct_known"))
                    / known
                    if known
                    else None,
                }
            )
        paired.append(
            {
                "left_arm": left,
                "right_arm": right,
                "direction": "right_minus_left",
                "metric": "accuracy_full_known_target_denominator",
                **paired_family_summary(differences, seed=seed, resamples=resamples),
            }
        )
    result: JsonObject = {
        "schema_version": "timeline-analysis-1.0",
        "analysis_scope": "oracle_input_d3_temporal_reasoning"
        if cognitive
        else "source_bound_labelled_slots",
        "analysis_kind": "post_hoc_frozen_observation_reanalysis",
        "comparison_fingerprint": report["receipt_fingerprint"],
        "manifest_fingerprint": report["manifest_fingerprint"],
        "observations_fingerprint": report["observations_fingerprint"]
        if cognitive
        else report["attempts_fingerprint"],
        "case_count": len(cases),
        "declared_families": len({_text(row["root_family_id"]) for row in score_rows}),
        "attempts": len(score_rows),
        "scores": enhanced,
        "paired_differences": paired,
        "new_model_calls": 0,
        "new_statistical_fits": 0,
        "original_execution_authenticated": False,
        "same_predictions_verified": cognitive,
        "temporal_metrics": temporal_metrics,
        "clinical_qualification": "none",
        "unmeasured": {
            "material_errors": "No independently adjudicated case-level material-error labels supplied.",
            "reviewer_correction_seconds": "No observed reviewer correction measurements supplied.",
            "calibration": "These slot/order ledgers do not supply admitted calibrated probabilities.",
            "source_retraction": "D2 supports source-version clock amendments, not an explicit retracted-source state.",
            "interval_equivalence": "Slot correctness and D2 partial order do not establish full Allen interval equivalence.",
            "clinical_risk_thresholds": "No held-out clinical calibration or acceptable-risk threshold is established.",
        },
        "limitations": [
            "Original comparators are replayed unchanged; the new report is not a new experiment or held-out evaluation.",
            "Useful coverage means correct supplied known slots divided by all eligible known slots; it does not measure discovered events.",
            "Unknown overclaims count admitted explicit answers to unknown references, not a calibrated confidence or semantic-truth measure.",
            "Failed, timed-out, invalid and abstained attempts retain their original denominators and state counts.",
            "Declared grouping and byte consistency do not prove independent families or absence of training contamination.",
            "Labelled errors are not automatically material clinical errors or findings about care.",
        ],
    }
    result["receipt_fingerprint"] = fingerprint(result)
    return result


def analyse_timeline_attempts(
    manifest: object,
    attempts: object,
    *,
    expected_fingerprint: object,
    seed: int = 0,
    resamples: int = 2000,
) -> JsonObject:
    """Replay clock/slot admission, then analyse every declared arm and case."""
    comparison = compare_timeline_attempts(
        manifest, attempts, expected_fingerprint=expected_fingerprint
    )
    return _analyse(comparison, cognitive=False, seed=seed, resamples=resamples)


def analyse_cognitive_autopsy(
    manifest: object,
    observations: object,
    *,
    expected_fingerprint: object,
    seed: int = 0,
    resamples: int = 2000,
) -> JsonObject:
    """Reuse existing D2/D3 same-prediction verification and retain all failures."""
    comparison = compare_cognitive_autopsy(
        manifest, observations, expected_fingerprint=expected_fingerprint
    )
    return _analyse(
        comparison,
        cognitive=True,
        seed=seed,
        resamples=resamples,
        temporal_metrics=_order_metrics(manifest, comparison),
    )


def _order_metrics(manifest: object, comparison: JsonObject) -> JsonObject:
    """Count admitted labelled outcomes, without deriving any temporal relation."""
    references = {
        (_text(case["id"]), _text(query["id"])): _text(query["expected"])
        for case in _rows(_object(manifest)["cases"])
        for query in _rows(case["queries"])
    }
    counts: dict[str, Counter[str]] = {arm: Counter() for arm in _object(comparison["scores"])}
    positive_orders = {"before", "after", "same_reported_time"}
    for attempt in _rows(comparison["attempt_ledger"]):
        tally = counts[_text(attempt["arm"])]
        case = _text(attempt["case_id"])
        for answer in _rows(attempt["answers"]):
            expected = references[case, _text(answer["query_id"])]
            predicted = _text(answer["order"])
            tally["query_targets"] += 1
            tally["inconsistency_targets"] += expected == "inconsistent"
            tally["correct_inconsistency_classifications"] += (
                expected == predicted == "inconsistent"
            )
            tally["incorrect_inconsistency_classifications"] += (
                predicted == "inconsistent" and expected != "inconsistent"
            )
            tally["false_order_claims"] += predicted in positive_orders and predicted != expected
            tally["order_claims_on_unknown_reference"] += (
                predicted in positive_orders and expected == "unknown"
            )
            tally["order_claims_on_inconsistent_reference"] += (
                predicted in positive_orders and expected == "inconsistent"
            )
    return {
        arm: {
            **dict(tally),
            "inconsistency_detection_recall": tally["correct_inconsistency_classifications"]
            / tally["inconsistency_targets"]
            if tally["inconsistency_targets"]
            else None,
            "scope": "Admitted source-bound order labels only; invalid output is retained by the comparator and is not interpreted as a temporal claim.",
        }
        for arm, tally in sorted(counts.items())
    }


def _measurement(value: object, *, integer: bool) -> float | None:
    if type(value) not in ((int,) if integer else (int, float)) or not isinstance(
        value, (int, float)
    ):
        return None
    if not 0 <= value <= 2**63 - 1 or not isfinite(value):
        return None
    return value


def summarise_resources(measurements: object) -> JsonObject:
    """Describe supplied measurements without dropping any attempt or summing RSS.

    This does not authenticate measurement provenance. Process and case samples
    cannot be mixed. Invalid metric values become explicit unavailable counts;
    the attempt status and measurement denominator remain unchanged.
    """
    rows = _rows(measurements)
    seen: set[str] = set()
    states: Counter[str] = Counter()
    scopes: set[str] = set()
    fields = ("wall_seconds", "peak_rss_bytes", "generated_tokens")
    values: dict[str, list[float]] = {field: [] for field in fields}
    missing: Counter[str] = Counter()
    invalid: Counter[str] = Counter()
    for item in rows:
        row = _object(item, {"measurement_id", "scope", "status", *fields})
        identity, scope, status = (_text(row[key]) for key in ("measurement_id", "scope", "status"))
        if identity in seen or scope not in ("case", "process") or status not in STATES:
            raise ValueError(_ERROR)
        seen.add(identity)
        scopes.add(scope)
        states[status] += 1
        for field in fields:
            value = row[field]
            measured = _measurement(value, integer=field != "wall_seconds")
            if value is None:
                missing[field] += 1
            elif measured is None:
                invalid[field] += 1
            else:
                values[field].append(measured)
    if len(scopes) != 1:
        raise ValueError(_ERROR)
    result: JsonObject = {
        "scope": next(iter(scopes)),
        "measurements": len(rows),
        "states": {state: states[state] for state in STATES},
        "interpretation": "Descriptive observations, not independent repeated trials, device qualification or an end-to-end latency budget. Peak RSS is never summed.",
    }
    for field in fields:
        observed = values[field]
        result[field] = {
            "observed": len(observed),
            "missing": missing[field],
            "invalid": invalid[field],
            "minimum": min(observed) if observed else None,
            "maximum": max(observed) if observed else None,
            "p50": _quantile(observed, 0.5) if observed else None,
            "p95": _quantile(observed, 0.95) if observed else None,
        }
    return result


def summarise_resources_by_arm(measurements: object) -> JsonObject:
    """Group supplied resource observations by arm_id without mixing scopes or summing RSS.

    Reuses summarise_resources() per arm while enforcing global measurement_id
    uniqueness and a single measurement scope across the entire batch.
    """
    rows = _rows(measurements)
    fields = ("wall_seconds", "peak_rss_bytes", "generated_tokens")
    seen: set[str] = set()
    scopes: set[str] = set()
    global_states: Counter[str] = Counter()
    grouped: dict[str, list[JsonObject]] = {}
    for item in rows:
        row = _object(item, {"measurement_id", "arm_id", "scope", "status", *fields})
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
                **{field: row[field] for field in fields},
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
