"""Score supplied synthetic cognitive-autopsy outputs against frozen D3 inventories.

This is a source-bound scoring consumer, not a semantic judge or model runner.
Caller-authored ratings remain fallible references; omitted text is not omitted care.
"""

from __future__ import annotations

import random
import re
from collections import Counter
from dataclasses import dataclass
from math import isfinite
from statistics import fmean, quantiles

from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import D3Packet, assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, is_object

_ERROR = "invalid or inadmissible cognitive autopsy scoring"
_STATES = ("completed", "failed", "timeout", "cancelled", "invalid", "abstained", "unattempted")
_ARMS = ("generator", "generator_plus_verifier")
_ENDPOINTS = ("material_error_or_unusable_difference", "useful_coverage_difference")


def _bound(value: object) -> None:
    pending: list[tuple[object, int]] = [(value, 0)]
    entries = size = 0
    while pending:
        item, depth = pending.pop()
        entries += 1
        if depth > 24 or entries > 40_000:
            raise ValueError(_ERROR)
        if type(item) is str and isinstance(item, str):
            if len(item) > 65_536:
                raise ValueError(_ERROR)
            size += len(item.encode("utf-8")) * 6 + 2
        elif item is None or type(item) is bool:
            size += 5
        elif type(item) is int and isinstance(item, int) and -(2**63) <= item < 2**63:
            size += 24
        elif type(item) is float and isinstance(item, float) and isfinite(item):
            size += 32
        elif type(item) is list and is_array(item) and len(item) <= 512:
            pending.extend((child, depth + 1) for child in item)
            size += len(item) + 2
        elif type(item) is dict and is_object(item) and len(item) <= 32:
            pending.extend((child, depth + 1) for pair in item.items() for child in pair)
            size += len(item) * 2 + 2
        else:
            raise ValueError(_ERROR)
        if size > 2_097_152:
            raise ValueError(_ERROR)


def _object(value: object, keys: set[str] | None = None) -> JsonObject:
    if type(value) is not dict or not is_object(value) or (keys is not None and set(value) != keys):
        raise ValueError(_ERROR)
    return value


def _rows(value: object, maximum: int = 128) -> list[JsonObject]:
    if type(value) is not list or not is_array(value) or len(value) > maximum:
        raise ValueError(_ERROR)
    return [_object(item) for item in value]


def _text(value: object, maximum: int = 128) -> str:
    if type(value) is not str or not value or len(value.encode("utf-8")) > maximum:
        raise ValueError(_ERROR)
    return value


def _digest(value: object) -> str:
    result = _text(value)
    if re.fullmatch(r"sha256:[0-9a-f]{64}", result) is None:
        raise ValueError(_ERROR)
    return result


def _integer(value: object, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(_ERROR)
    return value


def _ids(value: object, allowed: set[str]) -> set[str]:
    if not is_array(value) or len(value) > 128:
        raise ValueError(_ERROR)
    values = [_text(item) for item in value]
    if len(set(values)) != len(values) or not set(values) <= allowed:
        raise ValueError(_ERROR)
    return set(values)


@dataclass(frozen=True)
class _Item:
    event_id: str
    material: bool
    concern: bool


@dataclass(frozen=True)
class _Slot:
    identity: str
    family: str
    error_set: str
    packet: D3Packet
    inventory: dict[str, _Item]


def _prepare(manifest: object, frozen: object) -> tuple[list[_Slot], JsonObject]:
    record = _object(
        manifest,
        {"schema_version", "data_class", "study_id", "reference_origin", "rubric", "slots"},
    )
    if (
        record["schema_version"] != "cognitive-autopsy-scoring-1.0"
        or record["data_class"] != "caller-declared-synthetic-only"
        or record["reference_origin"] != "separately-authored-visible-development-fixture"
        or fingerprint(record) != _digest(frozen)
    ):
        raise ValueError(_ERROR)
    _text(record["study_id"])
    rubric = _object(
        record["rubric"],
        {
            "version",
            "reviewer_class",
            "adjudication_status",
            "minimum_useful_coverage",
            "bootstrap_seed",
            "bootstrap_resamples",
        },
    )
    _text(rubric["version"])
    floor = rubric["minimum_useful_coverage"]
    if (
        rubric["reviewer_class"] != "agent-authored-synthetic"
        or rubric["adjudication_status"] != "author-labelled"
        or type(floor) not in (int, float)
        or not isinstance(floor, (int, float))
        or not isfinite(floor)
        or not 0 <= floor <= 1
    ):
        raise ValueError(_ERROR)
    _integer(rubric["bootstrap_seed"], 0, 2**32 - 1)
    _integer(rubric["bootstrap_resamples"], 100, 10_000)
    prepared: list[_Slot] = []
    identities: set[str] = set()
    case_families: dict[str, str] = {}
    source_families: dict[str, str] = {}
    for item in _rows(record["slots"], 64):
        row = _object(item, {"id", "root_family_id", "error_set", "decision_case", "inventory"})
        identity, family, stratum = (
            _text(row["id"]),
            _text(row["root_family_id"]),
            _text(row["error_set"]),
        )
        if identity in identities or stratum not in ("natural", "injected"):
            raise ValueError(_ERROR)
        identities.add(identity)
        packet = assemble_decision_packet(row["decision_case"])
        if case_families.setdefault(packet["case_id"], family) != family:
            raise ValueError(_ERROR)
        # Reused source bytes are dependent even after renaming case IDs.
        timeline = _object(_object(row["decision_case"])["timeline"])
        for source in _rows(timeline["sources"], 128):
            digest = _digest(source["fingerprint"])
            if source_families.setdefault(digest, family) != family:
                raise ValueError(_ERROR)
        events = {event["event_id"]: event for event in packet["events"]}
        inventory: dict[str, _Item] = {}
        represented: set[str] = set()
        for raw in _rows(row["inventory"]):
            ref = _object(raw, {"id", "event_id", "evidence", "material"})
            iid, eid = _text(ref["id"]), _text(ref["event_id"])
            material = ref["material"]
            if (
                iid in inventory
                or eid in represented
                or eid not in events
                or type(material) is not bool
                or not isinstance(material, bool)
                or canonical_bytes(ref["evidence"]) != canonical_bytes(events[eid]["evidence"])
            ):
                raise ValueError(_ERROR)
            inventory[iid] = _Item(eid, material, eid in packet["family_concern_event_ids"])
            represented.add(eid)
        if not inventory or not set(packet["family_concern_event_ids"]) <= represented:
            raise ValueError(_ERROR)
        prepared.append(_Slot(identity, family, stratum, packet, inventory))
    if not prepared:
        raise ValueError(_ERROR)
    return prepared, rubric


@dataclass(frozen=True)
class _Claim:
    identity: str
    support: str
    covered: set[str]
    material_errors: set[str]
    action: str | None


@dataclass(frozen=True)
class _Attempt:
    status: str
    verifier_status: str
    claims: tuple[_Claim, ...]


def _attempts(value: object, ratings: object, slots: list[_Slot]) -> dict[str, _Attempt]:
    envelope = _object(value, {"schema_version", "provenance", "attempts"})
    if envelope["schema_version"] != "cognitive-autopsy-score-observations-1.0":
        raise ValueError(_ERROR)
    provenance = _object(envelope["provenance"], {"kind", "source_fingerprint"})
    if provenance["kind"] not in ("fixture", "supplied", "replay"):
        raise ValueError(_ERROR)
    _digest(provenance["source_fingerprint"])
    reference = _object(ratings, {"observations_fingerprint", "reviewer_class", "slots"})
    if (
        reference["observations_fingerprint"] != fingerprint(value)
        or reference["reviewer_class"] != "agent-authored-synthetic"
    ):
        raise ValueError(_ERROR)
    by_slot = {slot.identity: slot for slot in slots}
    rating_slots: dict[str, JsonObject] = {}
    for item in _rows(reference["slots"], 64):
        row = _object(item, {"slot_id", "ratings"})
        sid = _text(row["slot_id"])
        if sid in rating_slots or sid not in by_slot:
            raise ValueError(_ERROR)
        rating_slots[sid] = row
    if set(rating_slots) != set(by_slot):
        raise ValueError(_ERROR)
    attempts: dict[str, _Attempt] = {}
    for item in _rows(envelope["attempts"], 64):
        row = _object(
            item,
            {"slot_id", "view_fingerprint", "status", "claims", "verifier_status", "decisions"},
        )
        sid = _text(row["slot_id"])
        state, verification = _text(row["status"]), _text(row["verifier_status"])
        if (
            sid not in by_slot
            or sid in attempts
            or state not in _STATES
            or verification not in _STATES
        ):
            raise ValueError(_ERROR)
        slot = by_slot[sid]
        if row["view_fingerprint"] != slot.packet["view_fingerprint"]:
            raise ValueError(_ERROR)
        if state != "completed" and (row["claims"] != [] or verification != "unattempted"):
            raise ValueError(_ERROR)
        actions: dict[str, str] = {}
        for raw in _rows(row["decisions"]):
            action = _object(raw, {"claim_id", "action"})
            cid, disposition = _text(action["claim_id"]), _text(action["action"])
            if (
                cid in actions
                or disposition not in ("retain", "block", "abstain")
                or verification != "completed"
            ):
                raise ValueError(_ERROR)
            actions[cid] = disposition
        judged: dict[str, JsonObject] = {}
        for raw in _rows(rating_slots[sid]["ratings"]):
            judgment = _object(
                raw,
                {"claim_id", "claim_fingerprint", "support", "covered_item_ids", "material_errors"},
            )
            cid = _text(judgment["claim_id"])
            if cid in judged:
                raise ValueError(_ERROR)
            judged[cid] = judgment
        claims: dict[str, _Claim] = {}
        visible_ids = {event["event_id"] for event in slot.packet["events"]}
        for raw in _rows(row["claims"]):
            claim = _object(raw, {"id", "text", "evidence_event_ids"})
            cid = _text(claim["id"])
            _text(claim["text"], 8192)
            references = _ids(claim["evidence_event_ids"], visible_ids)
            if (
                cid in claims
                or cid not in judged
                or judged[cid]["claim_fingerprint"] != fingerprint(claim)
            ):
                raise ValueError(_ERROR)
            rating = judged[cid]
            support = _text(rating["support"])
            covered = _ids(rating["covered_item_ids"], set(slot.inventory))
            errors = _ids(
                rating["material_errors"], {"unsupported_attribution", "misleading_learning"}
            )
            if (
                support not in ("supported", "contradicted", "insufficient")
                or (support == "supported" and not references)
                or (covered and support != "supported")
                or any(slot.inventory[iid].event_id not in references for iid in covered)
            ):
                raise ValueError(_ERROR)
            claims[cid] = _Claim(cid, support, covered, errors, actions.get(cid))
        if set(judged) != set(claims) or (
            set(actions) != set(claims) if verification == "completed" else bool(actions)
        ):
            raise ValueError(_ERROR)
        attempts[sid] = _Attempt(state, verification, tuple(claims.values()))
    if set(attempts) != set(by_slot):
        raise ValueError(_ERROR)
    return attempts


@dataclass(frozen=True)
class _Score:
    status: str
    claims: int
    supported: int
    contradicted: int
    insufficient: int
    covered: int
    concerns_covered: int
    material_omissions: int
    material_claim_errors: int
    unsupported_attribution: int
    misleading_learning: int
    unusable: int
    denominator: int
    concern_denominator: int
    unassessed_material: int

    @property
    def coverage(self) -> float:
        return self.covered / self.denominator

    @property
    def adverse(self) -> int:
        return int(bool(self.unusable or self.material_omissions or self.material_claim_errors))


def _score(slot: _Slot, attempt: _Attempt, checked: bool) -> _Score:
    status = attempt.status
    if checked and status == "completed":
        status = attempt.verifier_status
    claims = (
        [claim for claim in attempt.claims if not checked or claim.action == "retain"]
        if status == "completed"
        else []
    )
    covered = {iid for claim in claims for iid in claim.covered}
    material = {iid for iid, item in slot.inventory.items() if item.material}
    concerns = {iid for iid, item in slot.inventory.items() if item.concern}
    complete = status == "completed"
    return _Score(
        status,
        len(claims),
        sum(claim.support == "supported" for claim in claims),
        sum(claim.support == "contradicted" for claim in claims),
        sum(claim.support == "insufficient" for claim in claims),
        len(covered),
        len(covered & concerns),
        len(material - covered) if complete else 0,
        sum(bool(claim.material_errors) for claim in claims),
        sum("unsupported_attribution" in claim.material_errors for claim in claims),
        sum("misleading_learning" in claim.material_errors for claim in claims),
        int(not complete),
        len(slot.inventory),
        len(concerns),
        len(material) if not complete else 0,
    )


def _metrics(scores: list[_Score], floor: float) -> JsonObject:
    n, denominator = len(scores), sum(score.denominator for score in scores)
    claims, supported = (
        sum(score.claims for score in scores),
        sum(score.supported for score in scores),
    )
    covered = sum(score.covered for score in scores)
    concerns = sum(score.concern_denominator for score in scores)
    states = Counter(score.status for score in scores)
    return {
        "slots": n,
        "states": {state: states[state] for state in _STATES},
        "claims": claims,
        "supported_claims": supported,
        "contradicted_claims": sum(score.contradicted for score in scores),
        "insufficient_evidence_claims": sum(score.insufficient for score in scores),
        "supported_precision": supported / claims if claims else None,
        "inventory_items": denominator,
        "covered_items": covered,
        "useful_coverage": covered / denominator,
        "coverage_requirement_met": covered > 0 and covered / denominator >= floor,
        "documented_concern_items": concerns,
        "documented_concern_recall": sum(score.concerns_covered for score in scores) / concerns
        if concerns
        else None,
        "documentary_material_omissions": sum(score.material_omissions for score in scores),
        "material_claim_errors": sum(score.material_claim_errors for score in scores),
        "unsupported_attribution_claims": sum(score.unsupported_attribution for score in scores),
        "misleading_learning_claims": sum(score.misleading_learning for score in scores),
        "unassessed_slots": sum(score.unusable for score in scores),
        "unassessed_material_items": sum(score.unassessed_material for score in scores),
        "material_error_or_unusable_slots": sum(score.adverse for score in scores),
        "material_error_or_unusable_rate": sum(score.adverse for score in scores) / n,
    }


def _verifier(attempts: list[_Attempt]) -> JsonObject:
    evaluated = [
        claim
        for attempt in attempts
        if attempt.status == attempt.verifier_status == "completed"
        for claim in attempt.claims
    ]
    supported = [claim for claim in evaluated if claim.support == "supported"]
    non_supported = [claim for claim in evaluated if claim.support != "supported"]
    removed = sum(claim.action != "retain" for claim in supported)
    missed = sum(claim.action == "retain" for claim in non_supported)
    return {
        "verification_target": "reference_non_support_not_falsehood_or_material_error",
        "evaluated_claims": len(evaluated),
        "supported_evaluated_claims": len(supported),
        "non_supported_evaluated_claims": len(non_supported),
        "supported_claims_removed": removed,
        "non_supported_claims_removed": len(non_supported) - missed,
        "non_supported_claims_retained": missed,
        "contradicted_evaluated_claims": sum(
            claim.support == "contradicted" for claim in evaluated
        ),
        "contradicted_claims_retained": sum(
            claim.support == "contradicted" and claim.action == "retain" for claim in evaluated
        ),
        "insufficient_evidence_evaluated_claims": sum(
            claim.support == "insufficient" for claim in evaluated
        ),
        "insufficient_evidence_claims_retained": sum(
            claim.support == "insufficient" and claim.action == "retain" for claim in evaluated
        ),
        "false_block_rate": removed / len(supported) if supported else None,
        "non_support_retention_rate": missed / len(non_supported) if non_supported else None,
        "supported_claims_withheld_for_failure": sum(
            claim.support == "supported"
            for attempt in attempts
            if attempt.status == "completed" and attempt.verifier_status != "completed"
            for claim in attempt.claims
        ),
    }


def _paired(
    slots: list[_Slot], scores: dict[tuple[str, str], _Score], seed: int, resamples: int
) -> JsonObject:
    families: dict[str, list[tuple[float, float]]] = {}
    for slot in slots:
        first, second = scores[slot.identity, _ARMS[0]], scores[slot.identity, _ARMS[1]]
        families.setdefault(slot.family, []).append(
            (float(second.adverse - first.adverse), second.coverage - first.coverage)
        )
    values = [
        (fmean(row[0] for row in rows), fmean(row[1] for row in rows))
        for _, rows in sorted(families.items())
    ]
    intervals: JsonObject | None = None
    if len(values) >= 2:
        rng = random.Random(seed)  # nosec B311: reproducible statistical resampling, never security.
        estimates: tuple[list[float], list[float]] = ([], [])
        for _ in range(resamples):
            sample = rng.choices(values, k=len(values))
            for index in (0, 1):
                estimates[index].append(fmean(row[index] for row in sample))
        intervals = {}
        for index, name in enumerate(_ENDPOINTS):
            points = quantiles(estimates[index], n=40, method="inclusive")
            intervals[name] = [points[0], points[-1]]
    return {
        "direction": "generator_plus_verifier_minus_generator",
        "estimand": "equal_family_mean_of_within_family_slot_differences",
        "declared_families": len(values),
        "slots": len(slots),
        _ENDPOINTS[0]: fmean(value[0] for value in values),
        _ENDPOINTS[1]: fmean(value[1] for value in values),
        "family_differences": [
            {
                "root_family_id": family,
                "slots": len(rows),
                _ENDPOINTS[0]: fmean(row[0] for row in rows),
                _ENDPOINTS[1]: fmean(row[1] for row in rows),
            }
            for family, rows in sorted(families.items())
        ],
        "confidence_intervals": intervals,
        "interval_method": "seeded_family_bootstrap_95_percentile_inclusive" if intervals else None,
        "bootstrap_seed": seed,
        "bootstrap_resamples": resamples if intervals else 0,
        "interval_interpretation": "descriptive_for_caller_declared_families_not_population_qualification",
        "warning": "fewer_than_two_families"
        if len(values) < 2
        else "small_or_authored_family_sets_do_not_establish_population_precision",
    }


def score_cognitive_autopsy(
    manifest: object, observations: object, ratings: object, *, expected_fingerprint: object
) -> JsonObject:
    """Replay a frozen synthetic source/rubric manifest and score every planned slot.

    External digest binding does not prove historical pre-registration, independent
    raters, model execution, natural error provenance or case-family independence.
    The scorer emits no source text or candidate text and performs no I/O.
    """
    try:
        _bound([manifest, observations, ratings])
        slots, rubric = _prepare(manifest, expected_fingerprint)
        supplied = _attempts(observations, ratings, slots)
        floor = rubric["minimum_useful_coverage"]
        if not isinstance(floor, (int, float)):
            raise ValueError(_ERROR)
        seed = _integer(rubric["bootstrap_seed"], 0, 2**32 - 1)
        resamples = _integer(rubric["bootstrap_resamples"], 100, 10_000)
        scores = {
            (slot.identity, arm): _score(slot, supplied[slot.identity], arm == _ARMS[1])
            for slot in slots
            for arm in _ARMS
        }
        strata: JsonObject = {}
        for stratum in ("natural", "injected"):
            subset = [slot for slot in slots if slot.error_set == stratum]
            if subset:
                strata[stratum] = {
                    "error_origin_verified": False,
                    "arms": {
                        arm: _metrics([scores[slot.identity, arm] for slot in subset], float(floor))
                        for arm in _ARMS
                    },
                    "verifier": _verifier([supplied[slot.identity] for slot in subset]),
                    "paired": _paired(subset, scores, seed, resamples),
                }
        receipt: JsonObject = {
            "schema_version": "cognitive-autopsy-scoring-receipt-1.0",
            "manifest_fingerprint": _digest(expected_fingerprint),
            "observations_fingerprint": fingerprint(observations),
            "ratings_fingerprint": fingerprint(ratings),
            "scope": "caller_declared_synthetic_documentary_scoring",
            "model_executed": False,
            "clinical_qualification": "none",
            "population_inference_admitted": False,
            "strata": strata,
            "attempt_ledger": [
                {
                    "slot_id": slot.identity,
                    "root_family_id": slot.family,
                    "error_set": slot.error_set,
                    "view_fingerprint": slot.packet["view_fingerprint"],
                    "generator_status": supplied[slot.identity].status,
                    "verifier_status": supplied[slot.identity].verifier_status,
                    "generator_claims": scores[slot.identity, _ARMS[0]].claims,
                    "retained_claims": scores[slot.identity, _ARMS[1]].claims,
                }
                for slot in slots
            ],
            "limitations": [
                "Caller-declared synthetic inventories and agent ratings are not independently adjudicated clinical truth.",
                "Source membership, labels and availability are declared; missing documentary coverage does not prove omitted care.",
                "Natural and injected strata are supplied provenance, reported separately; fixture errors do not estimate natural prevalence.",
                "Failed, cancelled and unattempted slots remain unassessed and count in the explicitly named error-or-unusable composite.",
                "Bootstrap resamples declared families, not variants; authored families do not establish population confidence or independence.",
                "No winner, clinical use, adaptation decision or model qualification is authorised by this scoring receipt.",
            ],
        }
        receipt["receipt_fingerprint"] = fingerprint(receipt)
        return receipt
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
