"""Bounded FAW14 claim admission and correction/withdrawal propagation.

This module is strictly deterministic and model-free. It validates source-linked
claim admission (including opposing evidence and critical-source omissions) and
computes cycle-safe transitive impact propagation for immutable correction and
withdrawal events while preserving unaffected outputs and prior history.

It does not confer clinical authority, verify empirical source truth, or qualify
any model.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping, Sequence
from typing import Final

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array

SOURCE_STATUSES: Final[frozenset[str]] = frozenset({"active", "corrected", "withdrawn"})
DEPENDENT_KINDS: Final[frozenset[str]] = frozenset(
    {"claim", "view", "export", "action_justification"}
)
EVENT_TYPES: Final[frozenset[str]] = frozenset({"correction", "withdrawal"})


def _require_non_empty_str(value: object, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value.strip()


def _optional_str_list(value: object, *, label: str) -> list[str]:
    if value is None:
        return []
    if not is_array(value):
        raise ValueError(f"{label} must be a list of non-empty strings")
    result: list[str] = []
    for item in value:
        result.append(_require_non_empty_str(item, label=label))
    return result


def _validate_sources(sources: Sequence[Mapping[str, object]]) -> dict[str, JsonObject]:
    index: dict[str, JsonObject] = {}
    for row in sources:
        source_id = _require_non_empty_str(row.get("source_id"), label="source_id")
        if source_id in index:
            raise ValueError(f"duplicate source_id: {source_id}")
        status = _require_non_empty_str(row.get("status"), label="source status")
        if status not in SOURCE_STATUSES:
            raise ValueError(
                f"invalid source status for {source_id}: {status} "
                f"(expected one of {sorted(SOURCE_STATUSES)})"
            )
        entry: JsonObject = {"source_id": source_id, "status": status}
        superseded_by = row.get("superseded_by")
        if superseded_by is not None:
            entry["superseded_by"] = _require_non_empty_str(superseded_by, label="superseded_by")
        index[source_id] = entry
    return index


def _validate_claims(
    claims: Sequence[Mapping[str, object]],
    source_ids: frozenset[str],
) -> tuple[list[str], dict[str, list[str]], dict[str, list[str]], dict[str, list[str]]]:
    order: list[str] = []
    supporting: dict[str, list[str]] = {}
    opposing: dict[str, list[str]] = {}
    depends_on: dict[str, list[str]] = {}
    seen: set[str] = set()

    for row in claims:
        claim_id = _require_non_empty_str(row.get("claim_id"), label="claim_id")
        if claim_id in seen:
            raise ValueError(f"duplicate claim_id: {claim_id}")
        seen.add(claim_id)
        order.append(claim_id)

        supp_ids = _optional_str_list(
            row.get("supporting_source_ids"), label="supporting_source_ids"
        )
        for sid in supp_ids:
            if sid not in source_ids:
                raise ValueError(f"unknown source_id in claim {claim_id}: {sid}")

        opp_ids = _optional_str_list(row.get("opposing_source_ids"), label="opposing_source_ids")
        for sid in opp_ids:
            if sid not in source_ids:
                raise ValueError(f"unknown opposing source_id in claim {claim_id}: {sid}")

        dep_ids = _optional_str_list(row.get("depends_on_claim_ids"), label="depends_on_claim_ids")

        supporting[claim_id] = supp_ids
        opposing[claim_id] = opp_ids
        depends_on[claim_id] = dep_ids

    for claim_id in order:
        for dep_id in depends_on[claim_id]:
            if dep_id not in seen:
                raise ValueError(f"unknown depends_on_claim_id in claim {claim_id}: {dep_id}")

    return order, supporting, opposing, depends_on


def evaluate_claim_admission(
    claims: Sequence[Mapping[str, object]],
    sources: Sequence[Mapping[str, object]],
    *,
    required_critical_source_ids: Sequence[str] = (),
) -> JsonObject:
    """Evaluate bounded claim admission, opposing evidence, and critical omissions."""
    source_index = _validate_sources(sources)
    source_ids = frozenset(source_index)

    for required_id in required_critical_source_ids:
        if required_id not in source_ids:
            raise ValueError(f"unknown required critical source_id: {required_id}")

    claim_order, supporting, opposing, _depends_on = _validate_claims(claims, source_ids)

    referenced_sources: set[str] = set()
    evaluations: list[JsonObject] = []

    for claim_id in claim_order:
        supp_ids = supporting[claim_id]
        opp_ids = opposing[claim_id]
        referenced_sources.update(supp_ids)
        referenced_sources.update(opp_ids)

        active_supp = [sid for sid in supp_ids if source_index[sid]["status"] == "active"]
        corrected_supp = [sid for sid in supp_ids if source_index[sid]["status"] == "corrected"]
        withdrawn_supp = [sid for sid in supp_ids if source_index[sid]["status"] == "withdrawn"]
        active_opp = [sid for sid in opp_ids if source_index[sid]["status"] == "active"]

        if withdrawn_supp and not active_supp:
            admission_status = "withdrawn_support"
        elif withdrawn_supp or corrected_supp:
            admission_status = "needs_review"
        elif active_opp:
            admission_status = "contested"
        elif not active_supp:
            admission_status = "insufficient_evidence"
        else:
            admission_status = "admitted"

        evaluations.append(
            {
                "claim_id": claim_id,
                "admission_status": admission_status,
                "active_supporting_source_ids": active_supp,
                "corrected_supporting_source_ids": corrected_supp,
                "withdrawn_supporting_source_ids": withdrawn_supp,
                "active_opposing_source_ids": active_opp,
            }
        )

    critical_omissions = sorted(
        {sid for sid in required_critical_source_ids if sid not in referenced_sources}
    )

    payload: JsonObject = {
        "qualification_state": "unqualified_synthetic_software",
        "authorises_clinical_action": False,
        "claim_evaluations": evaluations,
        "critical_omissions": critical_omissions,
    }
    payload["audit_sha256"] = fingerprint(payload)
    return payload


def _apply_events_immutably(
    source_index: Mapping[str, JsonObject],
    events: Sequence[Mapping[str, object]],
) -> tuple[dict[str, JsonObject], list[JsonObject], list[str]]:
    updated: dict[str, JsonObject] = {sid: dict(row) for sid, row in source_index.items()}
    seen_event_ids: set[str] = set()
    event_log: list[JsonObject] = []
    affected_sources: set[str] = set()

    for row in events:
        event_id = _require_non_empty_str(row.get("event_id"), label="event_id")
        if event_id in seen_event_ids:
            raise ValueError(f"duplicate event_id: {event_id}")
        seen_event_ids.add(event_id)

        source_id = _require_non_empty_str(row.get("source_id"), label="event source_id")
        if source_id not in updated:
            raise ValueError(f"unknown event source_id: {source_id}")

        event_type = _require_non_empty_str(row.get("event_type"), label="event_type")
        if event_type not in EVENT_TYPES:
            raise ValueError(
                f"invalid event_type for {event_id}: {event_type} "
                f"(expected one of {sorted(EVENT_TYPES)})"
            )

        reason = _require_non_empty_str(row.get("reason"), label="event reason")
        record: JsonObject = {
            "event_id": event_id,
            "source_id": source_id,
            "event_type": event_type,
            "reason": reason,
        }
        next_source = dict(updated[source_id])
        if event_type == "withdrawal":
            next_source["status"] = "withdrawn"
        else:
            next_source["status"] = "corrected"
            replacement = row.get("replacement_source_id")
            if replacement is not None:
                repl_id = _require_non_empty_str(replacement, label="replacement_source_id")
                next_source["superseded_by"] = repl_id
                record["replacement_source_id"] = repl_id

        updated[source_id] = next_source
        affected_sources.add(source_id)
        event_log.append(record)

    return updated, event_log, sorted(affected_sources)


def propagate_source_events(
    sources: Sequence[Mapping[str, object]],
    claims: Sequence[Mapping[str, object]],
    dependents: Sequence[Mapping[str, object]],
    events: Sequence[Mapping[str, object]],
) -> JsonObject:
    """Propagate immutable correction/withdrawal events across claims and dependents."""
    source_index = _validate_sources(sources)
    source_ids = frozenset(source_index)
    claim_order, supporting, opposing, depends_on = _validate_claims(claims, source_ids)
    claim_id_set = frozenset(claim_order)

    # Validate dependents before applying events.
    validated_deps: list[tuple[str, str, list[str], list[str]]] = []
    seen_dep_ids: set[str] = set()
    for row in dependents:
        item_id = _require_non_empty_str(row.get("item_id"), label="item_id")
        if item_id in seen_dep_ids:
            raise ValueError(f"duplicate dependent item_id: {item_id}")
        seen_dep_ids.add(item_id)

        kind = _require_non_empty_str(row.get("kind"), label="dependent kind")
        if kind not in DEPENDENT_KINDS:
            raise ValueError(
                f"invalid dependent kind for {item_id}: {kind} "
                f"(expected one of {sorted(DEPENDENT_KINDS)})"
            )

        dep_claims = _optional_str_list(row.get("source_claim_ids"), label="source_claim_ids")
        for cid in dep_claims:
            if cid not in claim_id_set:
                raise ValueError(f"unknown source_claim_id in dependent {item_id}: {cid}")

        dep_sources = _optional_str_list(row.get("source_ids"), label="source_ids")
        for sid in dep_sources:
            if sid not in source_ids:
                raise ValueError(f"unknown dependent source_id in {item_id}: {sid}")

        validated_deps.append((item_id, kind, dep_claims, dep_sources))

    prior_snapshot_sha256 = fingerprint([source_index[sid] for sid in sorted(source_index)])
    updated_index, event_log, affected_source_ids = _apply_events_immutably(source_index, events)
    affected_source_set = frozenset(affected_source_ids)

    # Build reverse adjacency map: dependency -> claims that depend on it.
    reverse_deps: dict[str, list[str]] = {cid: [] for cid in claim_order}
    for cid in claim_order:
        for dep_cid in depends_on[cid]:
            reverse_deps[dep_cid].append(cid)

    # Seed BFS with claims directly referencing any affected source.
    affected_claims: set[str] = set()
    queue: deque[str] = deque()
    for cid in claim_order:
        if affected_source_set.intersection(supporting[cid]) or affected_source_set.intersection(
            opposing[cid]
        ):
            affected_claims.add(cid)
            queue.append(cid)

    while queue:
        current = queue.popleft()
        for downstream in reverse_deps[current]:
            if downstream not in affected_claims:
                affected_claims.add(downstream)
                queue.append(downstream)

    affected_dependents: list[JsonObject] = []
    unaffected_dependent_ids: list[str] = []
    for item_id, kind, dep_claims, dep_sources in validated_deps:
        hit_claims = sorted(affected_claims.intersection(dep_claims))
        hit_sources = sorted(affected_source_set.intersection(dep_sources))
        if hit_claims or hit_sources:
            affected_dependents.append(
                {
                    "item_id": item_id,
                    "kind": kind,
                    "affected_by_claim_ids": hit_claims,
                    "affected_by_source_ids": hit_sources,
                }
            )
        else:
            unaffected_dependent_ids.append(item_id)

    history_digest = fingerprint(
        {
            "prior_sources_sha256": prior_snapshot_sha256,
            "events": event_log,
        }
    )

    payload: JsonObject = {
        "prior_history_mutated": False,
        "unaffected_outputs_retained": True,
        "authorises_clinical_action": False,
        "prior_sources_sha256": prior_snapshot_sha256,
        "history_digest_sha256": history_digest,
        "updated_sources": [updated_index[sid] for sid in sorted(updated_index)],
        "event_log": event_log,
        "affected_source_ids": affected_source_ids,
        "affected_claim_ids": sorted(affected_claims),
        "unaffected_claim_ids": sorted(claim_id_set - affected_claims),
        "affected_dependents": affected_dependents,
        "unaffected_dependent_ids": sorted(unaffected_dependent_ids),
    }
    payload["result_sha256"] = fingerprint(payload)
    return payload
