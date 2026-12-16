"""Compare supplied temporal claims using the existing synthetic D3 constraints.

D3 owns source, recipient, cutoff and revision admission and D2 partial orders.
This adapter adds no reasoner or model runtime. Its references remain separate
from producer inputs; declared provenance never proves neural execution.
"""

from __future__ import annotations

import re
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
from itertools import combinations
from math import isfinite

from tools.evidence_core import fingerprint
from tools.faw09_d2_timeline import RULE_VERSION as TIMELINE_RULE_VERSION
from tools.faw10_d3_decision_view import D3Packet, assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, is_object

ORDERS = ("before", "after", "same_reported_time", "unknown", "inconsistent")
ARMS = ("rules", "candidate", "candidate_plus_symbolic")
STATES = ("completed", "failed", "timeout", "invalid", "abstained")
_ERROR = "invalid or inadmissible cognitive autopsy comparison"


def _bounded(value: object, depth: int = 0) -> int:
    if depth > 20:
        raise ValueError(_ERROR)
    kind = type(value)
    if value is None or kind is bool:
        return 5
    if kind is int and isinstance(value, int) and -(2**63) <= value < 2**63:
        return 24
    if kind is float and isinstance(value, float) and isfinite(value):
        return 32
    if kind is str and isinstance(value, str):
        size = len(value.encode("utf-8"))
        if size > 65_536:
            raise ValueError(_ERROR)
        return size + 2
    if kind is list and is_array(value) and len(value) <= 512:
        children = value
    elif kind is dict and is_object(value) and len(value) <= 32:
        if any(type(key) is not str or len(key.encode("utf-8")) > 128 for key in value):
            raise ValueError(_ERROR)
        children = [*value.keys(), *value.values()]
    else:
        raise ValueError(_ERROR)
    size = 2
    for child in children:
        size += _bounded(child, depth + 1) + 1
        if size > 2_097_152:
            raise ValueError(_ERROR)
    return size


def _object(value: object, keys: set[str] | None = None) -> JsonObject:
    if not is_object(value) or type(value) is not dict:
        raise ValueError(_ERROR)
    if keys is not None and set(value) != keys:
        raise ValueError(_ERROR)
    return value


def _rows(value: object, maximum: int = 32) -> list[JsonObject]:
    if not is_array(value) or type(value) is not list or len(value) > maximum:
        raise ValueError(_ERROR)
    return [_object(item) for item in value]


def _text(value: object) -> str:
    if type(value) is not str or not value or len(value.encode("utf-8")) > 128:
        raise ValueError(_ERROR)
    return value


def _digest(value: object) -> str:
    result = _text(value)
    if re.fullmatch(r"sha256:[0-9a-f]{64}", result) is None:
        raise ValueError(_ERROR)
    return result


def _order(value: object) -> str:
    result = _text(value)
    if result not in ORDERS:
        raise ValueError(_ERROR)
    return result


@dataclass(frozen=True)
class _Query:
    identity: str
    left: str
    right: str
    expected: str


@dataclass(frozen=True)
class _Case:
    identity: str
    family: str
    packet: D3Packet
    queries: tuple[_Query, ...]
    producer: JsonObject
    premises: dict[tuple[str, str], JsonObject]


def _prepare(manifest: object, expected: object) -> list[_Case]:
    _bounded(manifest)
    frozen = _digest(expected)
    record = _object(manifest, {"schema_version", "data_class", "reference_origin", "cases"})
    if (
        record["schema_version"] != "cognitive-autopsy-comparison-1.0"
        or record["data_class"] != "caller-declared-synthetic-only"
        or record["reference_origin"] != "separately-authored-visible-development-fixture"
        or fingerprint(manifest) != frozen
    ):
        raise ValueError(_ERROR)
    prepared: list[_Case] = []
    identities: set[str] = set()
    families: dict[str, str] = {}
    source_families: dict[str, str] = {}
    for item in _rows(record["cases"]):
        row = _object(item, {"id", "root_family_id", "decision_case", "queries"})
        identity, family = _text(row["id"]), _text(row["root_family_id"])
        if identity in identities:
            raise ValueError(_ERROR)
        identities.add(identity)
        packet = assemble_decision_packet(row["decision_case"])
        if families.setdefault(packet["case_id"], family) != family:
            raise ValueError(_ERROR)
        events = {event["event_id"]: event for event in packet["events"]}
        queries: dict[str, _Query] = {}
        for item_query in _rows(row["queries"]):
            query = _object(item_query, {"id", "left_event_id", "right_event_id", "expected"})
            qid = _text(query["id"])
            left, right = _text(query["left_event_id"]), _text(query["right_event_id"])
            if qid in queries or left == right or left not in events or right not in events:
                raise ValueError(_ERROR)
            queries[qid] = _Query(qid, left, right, _order(query["expected"]))
        if not queries:
            raise ValueError(_ERROR)
        timeline = _object(_object(row["decision_case"])["timeline"])
        premises = {
            (category, _text(premise["id"])): premise
            for category in ("clocks", "relations")
            for premise in _rows(timeline[category])
        }
        asserted_ids = {
            support
            for edge in packet["partial_order"]["edges"]
            if edge["kind"] == "asserted"
            for support in edge["support_ids"]
        }
        visible_clock_ids = {
            identity
            for event in events.values()
            for clock in (event["event_time"], event["recording_time"], event["availability"])
            for identity in clock["assertion_ids"]
        }
        visible_source_hashes = {event["evidence"]["source_sha256"] for event in events.values()}
        visible_source_hashes.update(
            _digest(_object(premises[category, identity]["evidence"])["source_sha256"])
            for category, ids in (("clocks", visible_clock_ids), ("relations", asserted_ids))
            for identity in ids
        )
        for digest in visible_source_hashes:
            if source_families.setdefault(digest, family) != family:
                raise ValueError(_ERROR)
        ordered = tuple(queries[qid] for qid in sorted(queries))
        producer: JsonObject = {
            "schema_version": "cognitive-autopsy-input-1.0",
            "case_id": identity,
            "source_view_fingerprint": packet["view_fingerprint"],
            "recipient_id": packet["recipient_id"],
            "cutoff_utc": packet["cutoff_utc"],
            "events": deepcopy(packet["events"]),
            "asserted_relations": [
                deepcopy(premises["relations", rid]) for rid in sorted(asserted_ids)
            ],
            "queries": [
                {"id": query.identity, "left_event_id": query.left, "right_event_id": query.right}
                for query in ordered
            ],
        }
        producer["view_fingerprint"] = fingerprint(producer)
        prepared.append(_Case(identity, family, packet, ordered, producer, premises))
    if not prepared:
        raise ValueError(_ERROR)
    return sorted(prepared, key=lambda case: case.identity)


def cognitive_autopsy_inputs(manifest: object, *, expected_fingerprint: object) -> list[JsonObject]:
    """Return visible premises and questions, without references or hidden hashes.

    The caller must freeze the external manifest digest before predictions.
    Returned view digests cover only permitted projections. Whole-manifest
    digests and family/reference labels do not reach producers. Both queried
    events must be visible; unknown event clocks remain legitimate.
    """
    try:
        return [case.producer for case in _prepare(manifest, expected_fingerprint)]
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None


def _orders(packet: D3Packet) -> dict[tuple[str, str], str]:
    result: dict[tuple[str, str], str] = {}
    for pair in packet["partial_order"]["pairs"]:
        left, right, order = pair["left_event_id"], pair["right_event_id"], pair["order"]
        result[left, right] = order
        result[right, left] = {"before": "after", "after": "before"}.get(order, order)
    return result


def _reasoning(case: _Case, query: _Query) -> JsonObject:
    """Select witnesses using D2's existing closure; never compute another closure."""
    orders = _orders(case.packet)
    order = orders[query.left, query.right]
    graph = case.packet["partial_order"]
    selected = []
    if order in ("before", "after"):
        before, after = (
            (query.left, query.right) if order == "before" else (query.right, query.left)
        )
        selected = [
            edge
            for edge in graph["edges"]
            if (
                edge["before_event_id"] == before
                or orders.get((before, edge["before_event_id"])) == "before"
            )
            and (
                edge["after_event_id"] == after
                or orders.get((edge["after_event_id"], after)) == "before"
            )
        ]
        if not selected:
            raise ValueError(_ERROR)
    elif order == "inconsistent":
        selected = list(graph["edges"])
    keys = {
        ("relations" if edge["kind"] == "asserted" else "clocks", support)
        for edge in selected
        for support in edge["support_ids"]
    }
    endpoints = [
        event for event in case.packet["events"] if event["event_id"] in (query.left, query.right)
    ]
    if order in ("unknown", "same_reported_time", "inconsistent"):
        explained = case.packet["events"] if order == "inconsistent" else endpoints
        keys.update(
            ("clocks", cid)
            for event in explained
            for cid in event["event_time"]["active_assertion_ids"]
        )
    report: JsonObject = {
        "schema_version": "cognitive-autopsy-reasoning-1.0",
        "case_id": case.identity,
        "query_id": query.identity,
        "view_fingerprint": case.producer["view_fingerprint"],
        "source_view_fingerprint": case.packet["view_fingerprint"],
        "recipient_id": case.packet["recipient_id"],
        "cutoff_utc": case.packet["cutoff_utc"],
        "rule_version": TIMELINE_RULE_VERSION,
        "decision_rule_version": case.packet["rule_version"],
        "order": order,
        "proof_scope": "existing_d3_visible_constraints_only",
        "edges": deepcopy(selected),
        "premises": [
            {
                "category": category,
                "id": identity,
                "evidence": deepcopy(case.premises[category, identity]["evidence"]),
            }
            for category, identity in sorted(keys)
        ],
        "endpoints": deepcopy(endpoints),
        "consistency": deepcopy(graph["consistency"]),
        "source_entitlement_basis": case.packet["source_entitlement_basis"],
        "authorises_action": False,
        "semantic_or_clinical_truth_verified": False,
    }
    report["receipt_fingerprint"] = fingerprint(report)
    return report


@dataclass(frozen=True)
class _Observation:
    state: str
    answers: dict[str, str]


def _observations(value: object, cases: list[_Case]) -> tuple[JsonObject, dict[str, _Observation]]:
    _bounded(value)
    envelope = _object(value, {"schema_version", "provenance", "attempts"})
    if envelope["schema_version"] != "cognitive-autopsy-observations-1.0":
        raise ValueError(_ERROR)
    provenance = _object(envelope["provenance"], {"kind", "source_fingerprint"})
    if _text(provenance["kind"]) not in ("supplied", "fixture", "replay"):
        raise ValueError(_ERROR)
    _digest(provenance["source_fingerprint"])
    by_case = {case.identity: case for case in cases}
    result: dict[str, _Observation] = {}
    for item in _rows(envelope["attempts"]):
        row = _object(item, {"case_id", "view_fingerprint", "status", "answers"})
        identity, state = _text(row["case_id"]), _text(row["status"])
        if identity not in by_case or identity in result or state not in STATES:
            raise ValueError(_ERROR)
        case = by_case[identity]
        if _digest(row["view_fingerprint"]) != case.producer["view_fingerprint"]:
            raise ValueError(_ERROR)
        answers: dict[str, str] = {}
        try:
            if state == "completed":
                for item_answer in _rows(row["answers"]):
                    answer = _object(item_answer, {"query_id", "order"})
                    qid = _text(answer["query_id"])
                    if qid in answers:
                        raise ValueError(_ERROR)
                    answers[qid] = _order(answer["order"])
                if set(answers) != {query.identity for query in case.queries}:
                    raise ValueError(_ERROR)
            elif row["answers"] != []:
                raise ValueError(_ERROR)
        except (ValueError, TypeError, KeyError):
            state, answers = "invalid", {}
        result[identity] = _Observation(state, answers)
    if set(result) != set(by_case):
        raise ValueError(_ERROR)
    return deepcopy(provenance), result


@dataclass(frozen=True)
class _Counts:
    known: int
    answered: int
    correct: int
    unknown: int
    overclaims: int


def _counts(case: _Case, answers: dict[str, str]) -> _Counts:
    known = answered = correct = unknown = overclaims = 0
    for query in case.queries:
        answer = answers.get(query.identity, "unknown")
        if query.expected == "unknown":
            unknown += 1
            overclaims += answer != "unknown"
        else:
            known += 1
            answered += answer != "unknown"
            correct += answer == query.expected
    return _Counts(known, answered, correct, unknown, overclaims)


def _metrics(counts: list[_Counts]) -> JsonObject:
    known = sum(count.known for count in counts)
    answered = sum(count.answered for count in counts)
    correct = sum(count.correct for count in counts)
    return {
        "eligible_known": known,
        "answered_known": answered,
        "correct_known": correct,
        "incorrect_answered_known": answered - correct,
        "unanswered_known": known - answered,
        "unknown_targets": sum(count.unknown for count in counts),
        "unknown_overclaims": sum(count.overclaims for count in counts),
        "coverage": answered / known if known else None,
        "accuracy_full_denominator": correct / known if known else None,
        "accuracy_answered_only": correct / answered if answered else None,
    }


def _checked_candidate(candidate: str, symbolic: str) -> tuple[str, str]:
    if candidate == "unknown":
        return "unknown", "candidate_abstained"
    if candidate == symbolic:
        return candidate, "supported_by_declared_constraints"
    if symbolic == "inconsistent":
        return "unknown", "inconsistent_constraints"
    if symbolic == "unknown":
        return "unknown", "unsupported_by_declared_constraints"
    return "unknown", "contradicted_by_declared_constraints"


def _paired(cases: list[_Case], counts: dict[tuple[str, str], _Counts]) -> list[JsonObject]:
    comparisons: list[JsonObject] = []
    for left, right in combinations(ARMS, 2):
        deltas: dict[str, list[float]] = {}
        case_deltas: list[JsonObject] = []
        overclaims = 0
        for case in cases:
            first, second = counts[left, case.identity], counts[right, case.identity]
            overclaims += second.overclaims - first.overclaims
            delta = (second.correct - first.correct) / first.known if first.known else None
            case_deltas.append(
                {
                    "case_id": case.identity,
                    "root_family_id": case.family,
                    "accuracy_difference": delta,
                }
            )
            if delta is not None:
                deltas.setdefault(case.family, []).append(delta)
        family_deltas: list[JsonObject] = [
            {
                "root_family_id": family,
                "case_count": len(values),
                "mean_accuracy_difference": sum(values) / len(values),
            }
            for family, values in sorted(deltas.items())
        ]
        comparisons.append(
            {
                "left_arm": left,
                "right_arm": right,
                "direction": "right_minus_left",
                "paired_cases_with_known_targets": sum(len(values) for values in deltas.values()),
                "unknown_only_cases": sum(counts[left, case.identity].known == 0 for case in cases),
                "declared_families_with_known_targets": len(deltas),
                "case_differences": case_deltas,
                "family_differences": family_deltas,
                "family_mean_accuracy_difference": (
                    sum(sum(values) / len(values) for values in deltas.values()) / len(deltas)
                    if deltas
                    else None
                ),
                "unknown_overclaim_difference": overclaims,
            }
        )
    return comparisons


def _compare(manifest: object, observations: object, frozen: object) -> JsonObject:
    cases = _prepare(manifest, frozen)
    provenance, supplied = _observations(observations, cases)
    counts: dict[tuple[str, str], _Counts] = {}
    states: dict[str, Counter[str]] = {arm: Counter() for arm in ARMS}
    ledger: list[JsonObject] = []
    case_scores: list[JsonObject] = []
    proofs: list[JsonObject] = []
    for case in cases:
        reasoning = {query.identity: _reasoning(case, query) for query in case.queries}
        proofs.extend(reasoning.values())
        symbolic = {qid: _order(receipt["order"]) for qid, receipt in reasoning.items()}
        attempt = supplied[case.identity]
        checked = {
            query.identity: _checked_candidate(
                attempt.answers.get(query.identity, "unknown"), symbolic[query.identity]
            )
            for query in case.queries
        }
        for arm in ARMS:
            if arm == "rules":
                answers, state = symbolic, "completed"
            elif arm == "candidate":
                answers, state = attempt.answers, attempt.state
            else:
                answers = {qid: value[0] for qid, value in checked.items()}
                state = attempt.state
                if state == "completed" and all(answer == "unknown" for answer in answers.values()):
                    state = "abstained"
            count = _counts(case, answers)
            counts[arm, case.identity] = count
            states[arm][state] += 1
            case_scores.append(
                {
                    "case_id": case.identity,
                    "root_family_id": case.family,
                    "arm": arm,
                    **_metrics([count]),
                }
            )
            ledger.append(
                {
                    "case_id": case.identity,
                    "arm": arm,
                    "view_fingerprint": case.producer["view_fingerprint"],
                    "status": state,
                    "answers": [
                        {
                            "query_id": query.identity,
                            "order": answers.get(query.identity, "unknown"),
                            "verification": (
                                "existing_d3_constraints"
                                if arm == "rules"
                                else "not_checked"
                                if arm == "candidate"
                                else checked[query.identity][1]
                            ),
                            "reasoning_fingerprint": (
                                None
                                if arm == "candidate"
                                else reasoning[query.identity]["receipt_fingerprint"]
                            ),
                        }
                        for query in case.queries
                    ],
                }
            )
    report: JsonObject = {
        "schema_version": "cognitive-autopsy-comparison-receipt-1.0",
        "scope": "visible_synthetic_temporal_claim_comparison",
        "manifest_fingerprint": _digest(frozen),
        "observations_fingerprint": fingerprint(observations),
        "observation_provenance": provenance,
        "model_executed": False,
        "provenance_verified": False,
        "deterministic_rules_executed": True,
        "clinical_qualification": "none",
        "authorises_action": False,
        "cases": len(cases),
        "declared_families": len({case.family for case in cases}),
        "scores": {
            arm: {
                "attempts": len(cases),
                "states": {state: states[arm][state] for state in STATES},
                **_metrics([counts[arm, case.identity] for case in cases]),
            }
            for arm in ARMS
        },
        "case_scores": case_scores,
        "paired_differences": _paired(cases, counts),
        "attempt_ledger": ledger,
        "reasoning_receipts": proofs,
        "confidence_intervals": None,
        "limitations": [
            "Synthetic, separately authored visible development references; no held-out or clinical claim.",
            "Candidate outputs are supplied, fixture or replay claims; this adapter executes no neural model.",
            "Declared constraints and source entitlements do not prove semantic truth, delivery or comprehension.",
            "Family IDs are caller declarations with shared case/source checks, not demonstrated independence.",
            "Unknown targets receive no accuracy reward; unknown-only cases remain in the attempt ledger.",
            "The symbolic arm checks supplied candidates and abstains; it does not repair or rescue failed attempts.",
        ],
    }
    report["receipt_fingerprint"] = fingerprint(report)
    return report


def compare_cognitive_autopsy(
    manifest: object, observations: object, *, expected_fingerprint: object
) -> JsonObject:
    """Compare three matched arms, preserving failures and known-target denominators.

    The external manifest digest must precede candidate authoring or execution.
    Replaying this function verifies that binding, not its historical timing.
    Source-bound receipts explain only the existing D3-visible D2 constraints.
    """
    try:
        return _compare(manifest, observations, expected_fingerprint)
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
