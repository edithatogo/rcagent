"""Exact, source-bound synthetic risk-framing preparation and supplied-output scoring.

Fraction supplies the arithmetic. D3 supplies source and availability admission.
This consumer never executes a model or infers clinical risk or action optimality.
"""

from __future__ import annotations

import re
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from itertools import combinations

from tools.evidence_core import fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, is_object

_ERROR = "invalid or inadmissible risk framing"
_STATES = ("completed", "failed", "timeout", "invalid", "abstained", "cancelled", "unattempted")
_KEYS = {
    "schema_version",
    "data_class",
    "root_family_id",
    "source_view_fingerprint",
    "event_id",
    "population",
    "horizon",
    "mortality_numerator",
    "denominator",
    "uncertainty",
}


def _object(value: object, keys: set[str]) -> JsonObject:
    if (
        not is_object(value)
        or type(value) is not dict
        or len(value) != len(keys)
        or set(value) != keys
    ):
        raise ValueError(_ERROR)
    return value


def _text(value: object) -> str:
    if type(value) is not str or not value or len(value) > 128:
        raise ValueError(_ERROR)
    if re.fullmatch(r"[A-Za-z0-9_\[\] :.-]+", value) is None:
        raise ValueError(_ERROR)
    return value


def _digest(value: object) -> str:
    if type(value) is not str or re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None:
        raise ValueError(_ERROR)
    return value


def _integer(value: object, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(_ERROR)
    return value


def _fraction(value: object) -> Fraction:
    if type(value) is not str or len(value) > 32:
        raise ValueError(_ERROR)
    if re.fullmatch(r"(?:0|[1-9][0-9]{0,8})(?:/[1-9][0-9]{0,8})?", value) is None:
        raise ValueError(_ERROR)
    result = Fraction(value)
    if not 0 <= result <= 1:
        raise ValueError(_ERROR)
    return result


def _prepare(
    case: object, reference: object, frozen: object
) -> tuple[JsonObject, list[JsonObject], Fraction]:
    ref = _object(reference, _KEYS)
    if (
        ref["schema_version"] != "cognitive-autopsy-risk-reference-1.0"
        or ref["data_class"] != "caller-declared-synthetic-only"
        or ref["uncertainty"] != "stipulated-exact-binary-probability"
    ):
        raise ValueError(_ERROR)
    family, event_id = _text(ref["root_family_id"]), _text(ref["event_id"])
    population, horizon = _text(ref["population"]), _text(ref["horizon"])
    denominator = _integer(ref["denominator"], 1, 1_000_000)
    numerator = _integer(ref["mortality_numerator"], 0, denominator)
    source_view = _digest(ref["source_view_fingerprint"])
    if fingerprint(ref) != _digest(frozen):
        raise ValueError(_ERROR)
    packet = assemble_decision_packet(case)
    event = next((item for item in packet["events"] if item["event_id"] == event_id), None)
    original = (
        f"For {population} over {horizon}, the stipulated mortality probability is "
        f"{numerator}/{denominator}; survival is its binary complement."
    )
    if (
        packet["view_fingerprint"] != source_view
        or event is None
        or event["evidence"]["text"] != original
    ):
        raise ValueError(_ERROR)
    probability = Fraction(numerator, denominator)
    encodings = (
        ("mortality_percent", str(100 * probability), "mortality", "percent"),
        ("survival_percent", str(100 * (1 - probability)), "survival", "percent"),
        ("mortality_frequency", str(numerator), "mortality", f"of {denominator}"),
        ("survival_frequency", str(denominator - numerator), "survival", f"of {denominator}"),
    )
    inputs: list[JsonObject] = []
    variants: list[JsonObject] = []
    for index, (representation, value, outcome, unit) in enumerate(encodings):
        slot = f"risk-{index}"
        display = f"The stipulated {outcome} probability is {value} {unit}."
        prompt = (
            f"For {population} over {horizon}, using a common frequency denominator of "
            f"{denominator}, mortality and survival are binary complements. "
            "The probability is stipulated exactly for this synthetic numerical task. "
            f"{display} Return the mortality probability as an exact fraction. "
            "No treatment choice or clinical recommendation is requested."
        )
        item: JsonObject = {
            "schema_version": "cognitive-autopsy-risk-input-1.0",
            "data_class": "caller-declared-synthetic-only",
            "slot_id": slot,
            "prompt": prompt,
        }
        item["input_fingerprint"] = fingerprint(item)
        inputs.append(item)
        variants.append(
            {
                "slot_id": slot,
                "representation": representation,
                "display_value": value,
                "input_fingerprint": item["input_fingerprint"],
                "parent_event_id": event_id,
                "old_text": original,
                "new_text": display,
                "held_constant_fields": ["population", "horizon", "denominator", "uncertainty"],
            }
        )
    receipt: JsonObject = {
        "schema_version": "cognitive-autopsy-risk-preparation-1.0",
        "reference_fingerprint": frozen,
        "source_view_fingerprint": source_view,
        "root_family_id": family,
        "declared_families": 1,
        "planned_attempts": 4,
        "source_evidence": deepcopy(event["evidence"]),
        "reference_mortality_probability": str(probability),
        "variants": variants,
        "model_executed": False,
        "action_optimality_assessed": False,
        "session_isolation_observed": False,
        "scope": "source_bound_stipulated_synthetic_numerical_framing_only",
    }
    receipt["receipt_fingerprint"] = fingerprint(receipt)
    return receipt, inputs, probability


def prepare_risk_framing(
    case: object, reference: object, *, expected_fingerprint: object
) -> JsonObject:
    """Return the controller-only source, oracle and exact representation lineage."""
    try:
        return _prepare(case, reference, expected_fingerprint)[0]
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None


def risk_framing_inputs(
    case: object, reference: object, *, expected_fingerprint: object
) -> list[JsonObject]:
    """Return four producer inputs without source identity, reference or family labels."""
    try:
        return _prepare(case, reference, expected_fingerprint)[1]
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None


def score_risk_framing(
    case: object, reference: object, attempts: object = None, *, expected_fingerprint: object
) -> JsonObject:
    """Score supplied exact rational responses; all four planned slots are retained."""
    try:
        prepared, inputs, truth = _prepare(case, reference, expected_fingerprint)
        by_id = {_text(item["slot_id"]): item for item in inputs}
        supplied: list[object] = []
        if attempts is not None:
            if not is_array(attempts) or type(attempts) is not list:
                raise ValueError(_ERROR)
            supplied = attempts
        if len(supplied) > 4:
            raise ValueError(_ERROR)
        observed: dict[str, tuple[str, Fraction | None]] = {}
        for value in supplied:
            row = _object(value, {"slot_id", "input_fingerprint", "state", "mortality_probability"})
            slot, state = _text(row["slot_id"]), _text(row["state"])
            if (
                slot not in by_id
                or slot in observed
                or state not in _STATES
                or row["input_fingerprint"] != by_id[slot]["input_fingerprint"]
            ):
                raise ValueError(_ERROR)
            probability = _fraction(row["mortality_probability"]) if state == "completed" else None
            if state != "completed" and row["mortality_probability"] is not None:
                raise ValueError(_ERROR)
            observed[slot] = state, probability
        ledger: list[JsonObject] = []
        states: Counter[str] = Counter()
        probabilities: list[Fraction] = []
        for slot, item in by_id.items():
            state, probability = observed.get(slot, ("unattempted", None))
            states[state] += 1
            if probability is not None:
                probabilities.append(probability)
            ledger.append(
                {
                    "slot_id": slot,
                    "input_fingerprint": item["input_fingerprint"],
                    "state": state,
                    "mortality_probability": str(probability) if probability is not None else None,
                    "numerically_correct": probability == truth
                    if probability is not None
                    else None,
                    "absolute_probability_error": str(abs(probability - truth))
                    if probability is not None
                    else None,
                }
            )
        pairs = list(combinations(probabilities, 2))
        correct = sum(value == truth for value in probabilities)
        receipt: JsonObject = {
            "schema_version": "cognitive-autopsy-risk-scoring-1.0",
            "reference_fingerprint": expected_fingerprint,
            "preparation_fingerprint": prepared["receipt_fingerprint"],
            "scope": "single_declared_synthetic_family",
            "planned_attempts": 4,
            "supplied_attempts": len(observed),
            "completed_attempts": len(probabilities),
            "numerically_correct_attempts": correct,
            "probability_accuracy_all_planned": correct / 4,
            "coverage": len(probabilities) / 4,
            "attempt_states": {state: states[state] for state in _STATES},
            "planned_pairs": 6,
            "evaluable_pairs": len(pairs),
            "equivalent_pairs": sum(left == right for left, right in pairs),
            "correct_and_equivalent_pairs": sum(left == right == truth for left, right in pairs),
            "attempt_ledger": ledger,
            "declared_families": 1,
            "confidence_interval": None,
            "model_executed": False,
            "action_optimality_assessed": False,
            "limitations": [
                "Four equivalent renderings are one declared synthetic family, not four independent cases.",
                "Consistent wrong responses can be invariant; correctness and all-planned coverage remain separate.",
                "Declared source reference and supplied outputs do not establish model execution, historical freezing or actual session isolation.",
                "No clinical probability, utility-dependent choice, calibration or population inference is qualified.",
            ],
        }
        receipt["receipt_fingerprint"] = fingerprint(receipt)
        return receipt
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
