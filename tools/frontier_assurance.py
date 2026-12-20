"""FAW14/D6 composition over the accepted synthetic D3 evidence boundary.

Quotes, opposition and critical facts remain attributed accounts and caller
annotations. This envelope is not semantic adjudication or clinical authority.
Every downstream read replays D3; no new verifier or orchestration is introduced.
"""

from __future__ import annotations

import re
from graphlib import TopologicalSorter

from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import (
    D3Packet,
    DecisionEvent,
    assemble_decision_packet,
    render_decision_packet,
    verify_decision_claim,
)
from tools.json_shapes import JsonObject, is_array, require_object

ERROR = "invalid frontier assurance input"
MAX_CLAIMS = 32
MAX_OUTPUTS = 64


def _fields(value: object, fields: set[str]) -> JsonObject:
    row = require_object(value, context="frontier record")
    if type(row) is not dict or any(type(key) is not str for key in row) or set(row) != fields:
        raise ValueError(ERROR)
    return row


def _text(value: object, *, identifier: bool = True) -> str:
    limit = 128 if identifier else 65_536
    if type(value) is not str or not value or len(value) > limit:
        raise ValueError(ERROR)
    value.encode("utf-8")
    if identifier and re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,127}", value) is None:
        raise ValueError(ERROR)
    return value


def _array(value: object, limit: int) -> list[object]:
    if not is_array(value) or type(value) is not list or len(value) > limit:
        raise ValueError(ERROR)
    return value


def _ids(value: object, limit: int = MAX_OUTPUTS) -> list[str]:
    identities = [_text(item) for item in _array(value, limit)]
    if len(set(identities)) != len(identities):
        raise ValueError(ERROR)
    return sorted(identities)


def _specification(value: object, packet: D3Packet, expected: str) -> JsonObject:
    spec = _fields(
        value,
        {
            "schema_version",
            "view_fingerprint",
            "critical_event_ids",
            "opposition",
            "outputs",
            "repair_limit",
        },
    )
    if (
        spec["schema_version"] != "frontier-assurance-1.0"
        or spec["view_fingerprint"] != packet["view_fingerprint"]
    ):
        raise ValueError(ERROR)
    limit = spec["repair_limit"]
    if type(limit) is not int or not 0 <= limit <= 2:
        raise ValueError(ERROR)
    visible = {event["event_id"] for event in packet["events"]}
    if not set(_ids(spec["critical_event_ids"], 16)) <= visible:
        raise ValueError(ERROR)
    seen: set[str] = set()
    for value in _array(spec["opposition"], 16):
        row = _fields(value, {"event_id", "opposing_event_ids"})
        identity = _text(row["event_id"])
        opposing = set(_ids(row["opposing_event_ids"], 16))
        if (
            identity in seen
            or identity not in visible
            or not opposing
            or identity in opposing
            or not opposing <= visible
        ):
            raise ValueError(ERROR)
        seen.add(identity)
    # Caller-held hash binds inventory and budget; independent authorship
    # evidence remains in the frozen study/fixture receipt.
    if type(expected) is not str or fingerprint(spec) != expected:
        raise ValueError(ERROR)
    return spec


def _claim(case: object, packet: D3Packet, value: object, repair_limit: int) -> JsonObject:
    row = _fields(value, {"claim_id", "attempts"})
    identity = _text(row["claim_id"])
    attempts = _array(row["attempts"], repair_limit + 1)
    if not attempts:
        raise ValueError(ERROR)
    visible = {event["event_id"]: event for event in packet["events"]}
    history: list[JsonObject] = []
    admitted: DecisionEvent | None = None
    for ordinal, value in enumerate(attempts):
        candidate = _fields(value, {"event_id", "statement"})
        event_id = _text(candidate["event_id"])
        statement = _text(candidate["statement"], identifier=False)
        event = visible.get(event_id)
        if event is None:
            status = "not_in_decision_view"
        elif verify_decision_claim(case, packet, event_id, statement):
            status = "admitted_quote"
            admitted = event
        else:
            status = "text_mismatch"
        history.append(
            {"ordinal": ordinal, "candidate_fingerprint": fingerprint(candidate), "status": status}
        )
        # Rejected/future text stays outside outputs. Evidence absence and
        # successful admission both terminate correction.
        if status != "text_mismatch" and ordinal + 1 != len(attempts):
            raise ValueError(ERROR)
    return {
        "claim_id": identity,
        "status": "admitted_quote" if admitted is not None else "withheld",
        "support_scope": "exact_attributed_quote_only",
        "attempts": history,
        "event": admitted,
        "content_fingerprint": fingerprint(admitted) if admitted is not None else None,
    }


def _outputs(value: object, claims: list[JsonObject]) -> list[JsonObject]:
    claim_map = {_text(row["claim_id"]): row for row in claims}
    outputs: dict[str, JsonObject] = {}
    dependencies: dict[str, set[str]] = {}
    for item in _array(value, MAX_OUTPUTS):
        row = _fields(item, {"id", "kind", "claim_ids", "depends_on"})
        identity = _text(row["id"])
        if (
            identity in outputs
            or identity in claim_map
            or row["kind"] not in ("view", "export", "action_justification")
        ):
            raise ValueError(ERROR)
        claim_ids = _ids(row["claim_ids"], MAX_CLAIMS)
        parent_ids = _ids(row["depends_on"])
        if not set(claim_ids) <= set(claim_map) or not (claim_ids or parent_ids):
            raise ValueError(ERROR)
        outputs[identity] = {
            "id": identity,
            "kind": row["kind"],
            "claim_ids": claim_ids,
            "depends_on": parent_ids,
        }
        dependencies[identity] = set(parent_ids)
    if any(not parents <= set(outputs) for parents in dependencies.values()):
        raise ValueError(ERROR)
    for identity in TopologicalSorter(dependencies).static_order():
        row = outputs[identity]
        linked_claims = [claim_map[cid] for cid in _ids(row["claim_ids"])]
        linked_outputs = [outputs[oid] for oid in _ids(row["depends_on"])]
        current = all(claim["status"] == "admitted_quote" for claim in linked_claims) and all(
            output["status"] == "current" for output in linked_outputs
        )
        row["status"] = "current" if current else "withheld"
        row["content_fingerprint"] = (
            fingerprint(
                {
                    "definition": {
                        key: row[key] for key in ("id", "kind", "claim_ids", "depends_on")
                    },
                    "claims": [claim["content_fingerprint"] for claim in linked_claims],
                    "parents": [output["content_fingerprint"] for output in linked_outputs],
                }
            )
            if current
            else None
        )
        row["authorises_action"] = False
    return [outputs[identity] for identity in sorted(outputs)]


def _compose(case: object, specification: object, candidates: object, expected: str) -> JsonObject:
    packet = assemble_decision_packet(case)
    spec = _specification(specification, packet, expected)
    repair_limit = spec["repair_limit"]
    if type(repair_limit) is not int:
        raise ValueError(ERROR)
    claims = [_claim(case, packet, row, repair_limit) for row in _array(candidates, MAX_CLAIMS)]
    claim_ids = [_text(row["claim_id"]) for row in claims]
    if len(set(claim_ids)) != len(claim_ids):
        raise ValueError(ERROR)
    claims.sort(key=lambda row: _text(row["claim_id"]))
    visible = {event["event_id"]: event for event in packet["events"]}
    represented = {
        _text(require_object(claim["event"], context="event")["event_id"])
        for claim in claims
        if claim["event"] is not None
    }
    opposing_ids: set[str] = set()
    for value in _array(spec["opposition"], 16):
        row = require_object(value, context="opposition")
        if row["event_id"] in represented:
            opposing_ids.update(_ids(row["opposing_event_ids"], 16))
    required = set(_ids(spec["critical_event_ids"], 16)) | set(packet["family_concern_event_ids"])
    omitted = sorted(required - represented - opposing_ids)
    admitted_count = sum(claim["status"] == "admitted_quote" for claim in claims)
    receipt: JsonObject = {
        "schema_version": "frontier-packet-1.0",
        "status": "awaiting_authorised_review" if admitted_count and not omitted else "incomplete",
        "case_id": packet["case_id"],
        "recipient_id": packet["recipient_id"],
        "cutoff_utc": packet["cutoff_utc"],
        "data_class": "generated_synthetic",
        "view_fingerprint": packet["view_fingerprint"],
        "specification_fingerprint": expected,
        "claims": claims,
        "opposing_evidence": [visible[identity] for identity in sorted(opposing_ids)],
        "opposition_basis": "caller-declared-not-semantic-adjudication",
        "critical_inventory_basis": "caller-frozen-plus-all-visible-family-concerns",
        "omitted_critical_event_ids": omitted,
        "useful_coverage": (len(required) - len(omitted)) / len(required) if required else None,
        "admitted_claim_count": admitted_count,
        "outputs": _outputs(spec["outputs"], claims),
        "partial_order": packet["partial_order"],
        "review_questions": dict.fromkeys(
            (
                "care_quality",
                "causal_contribution",
                "preventability",
                "policy_applicability",
                "cultural_consultation",
            ),
            "requires_authorised_review",
        ),
        "clinical_qualification": "none",
        "semantic_verification": "not_performed",
        "calibration": "not_established",
        "external_action": False,
    }
    receipt["receipt_fingerprint"] = fingerprint(receipt)
    return receipt


def compose_packet(
    case: object,
    specification: object,
    candidates: object,
    *,
    expected_specification_fingerprint: str,
) -> JsonObject:
    """Compose exact attributed accounts and independently declared omissions."""
    try:
        return _compose(case, specification, candidates, expected_specification_fingerprint)
    except (ValueError, TypeError, KeyError, RecursionError, OverflowError):
        raise ValueError(ERROR) from None


def render_packet(
    case: object,
    specification: object,
    candidates: object,
    result: object,
    *,
    expected_specification_fingerprint: str,
) -> str:
    """Reverify final JSON; there is no free-form unverified prose rewrite."""
    expected = compose_packet(
        case,
        specification,
        candidates,
        expected_specification_fingerprint=expected_specification_fingerprint,
    )
    try:
        if canonical_bytes(result) != canonical_bytes(expected):
            raise ValueError("stale packet")
    except (ValueError, TypeError, RecursionError):
        raise ValueError("invalid or stale frontier packet") from None
    return canonical_bytes(expected).decode("utf-8")


def public_summary(
    case: object,
    specification: object,
    candidates: object,
    result: object,
    *,
    expected_specification_fingerprint: str,
) -> JsonObject:
    """Allowlisted public metadata without case identity or source fragments."""
    render_packet(
        case,
        specification,
        candidates,
        result,
        expected_specification_fingerprint=expected_specification_fingerprint,
    )
    row = require_object(result, context="frontier receipt")
    return {
        key: row[key]
        for key in (
            "schema_version",
            "status",
            "receipt_fingerprint",
            "admitted_claim_count",
            "useful_coverage",
            "clinical_qualification",
            "external_action",
        )
    }


def reconcile_packet_change(
    previous_case: object,
    previous_specification: object,
    previous_candidates: object,
    current_case: object,
    current_specification: object,
    current_candidates: object,
    *,
    expected_previous_fingerprint: str,
    expected_current_fingerprint: str,
) -> JsonObject:
    """Rebuild source-ledger versions and invalidate transitive derived outputs.

    The caller submits a valid new D3 ledger, with dependent references removed
    after withdrawal. Original sources, candidates and receipts stay unchanged.
    """
    previous = compose_packet(
        previous_case,
        previous_specification,
        previous_candidates,
        expected_specification_fingerprint=expected_previous_fingerprint,
    )
    current = compose_packet(
        current_case,
        current_specification,
        current_candidates,
        expected_specification_fingerprint=expected_current_fingerprint,
    )
    if any(previous[key] != current[key] for key in ("case_id", "recipient_id", "cutoff_utc")):
        raise ValueError("packet changes require the same case recipient and cutoff")

    def changes(category: str, key: str) -> tuple[list[str], list[str]]:
        old = {
            _text(row[key]): row["content_fingerprint"]
            for value in _array(previous[category], MAX_OUTPUTS)
            if (row := require_object(value, context="previous output"))["content_fingerprint"]
            is not None
        }
        new = {
            _text(row[key]): row["content_fingerprint"]
            for value in _array(current[category], MAX_OUTPUTS)
            if (row := require_object(value, context="current output"))["content_fingerprint"]
            is not None
        }
        return (
            sorted(identity for identity, digest in old.items() if new.get(identity) != digest),
            sorted(identity for identity, digest in old.items() if new.get(identity) == digest),
        )

    invalid_claims, unchanged_claims = changes("claims", "claim_id")
    invalid_outputs, unchanged_outputs = changes("outputs", "id")
    receipt: JsonObject = {
        "schema_version": "frontier-change-1.0",
        "previous_receipt": previous["receipt_fingerprint"],
        "current_receipt": current["receipt_fingerprint"],
        "source_change_kind": "source_or_entitlement_change"
        if previous["view_fingerprint"] != current["view_fingerprint"]
        else "same_view_review_change",
        "invalidated_claim_ids": invalid_claims,
        "invalidated_output_ids": invalid_outputs,
        "unchanged_claim_ids": unchanged_claims,
        "unchanged_output_ids": unchanged_outputs,
        "history_preserved": True,
        "requires_authorised_review": True,
        "external_action": False,
    }
    receipt["receipt_fingerprint"] = fingerprint(receipt)
    return receipt


def research_handoff(
    case: object,
    specification: object,
    candidates: object,
    *,
    evidence_budget: int,
    expected_specification_fingerprint: str,
) -> JsonObject:
    """Prepare uncertain process and fixed-budget evidence-question interfaces.

    Queue order is a deterministic missingness baseline, not formal value of
    information. Track 12 owns studies, Track 17 owns decision-policy execution.
    """
    if type(evidence_budget) is not int or not 0 <= evidence_budget <= 16:
        raise ValueError("evidence budget must be an integer between zero and sixteen")
    receipt = compose_packet(
        case,
        specification,
        candidates,
        expected_specification_fingerprint=expected_specification_fingerprint,
    )
    packet = assemble_decision_packet(case)
    rendered = render_decision_packet(case, packet)
    questions: list[JsonObject] = [
        {"event_id": identity, "reason": "critical_account_not_represented"}
        for identity in _ids(receipt["omitted_critical_event_ids"], 16)
    ]
    for event in packet["events"]:
        if event["event_time"]["status"] != "known":
            questions.append({"event_id": event["event_id"], "reason": "event_time_uncertain"})
    result: JsonObject = {
        "schema_version": "frontier-research-handoff-1.0",
        "packet_fingerprint": receipt["receipt_fingerprint"],
        "decision_view_fingerprint": fingerprint(rendered),
        "process": packet["partial_order"],
        "events": packet["events"],
        "evidence_budget": evidence_budget,
        "question_order": "critical_omissions_then_uncertain_times_not_voi",
        "proposed_questions": questions[:evidence_budget],
        "deferred_question_count": max(0, len(questions) - evidence_budget),
        "evidence_acquired": 0,
        "process_conformance_qualified": False,
        "effectiveness_inferred": False,
        "replication_qualification_transferred": False,
        "external_action": False,
    }
    result["receipt_fingerprint"] = fingerprint(result)
    return result
