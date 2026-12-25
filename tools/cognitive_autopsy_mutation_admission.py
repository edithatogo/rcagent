"""Retain every planned CE01/CE02 mutation candidate at the admission boundary.

This controller-only consumer reuses the protected public condition preparer.
It neither authors mutations nor executes renderers, models or experiments.
"""

from __future__ import annotations

import re

from tools.cognitive_autopsy_conditions import prepare_cognitive_autopsy_conditions
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, is_object, object_rows

_ERROR = "invalid mutation admission envelope"
_PLAN_KEYS = {
    "schema_version",
    "data_class",
    "study_id",
    "root_family_id",
    "parent_case_fingerprint",
    "candidates",
}
_SUBMISSION_KEYS = {"candidate_id", "status", "conditions", "rejection_reason"}
_REJECTION_REASONS = {
    "coherence_check_failed",
    "chronology_check_failed",
    "numerical_check_failed",
    "source_fidelity_check_failed",
    "observation_scope_check_failed",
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
    if type(value) is not str or not value.strip() or len(value) > 128:
        raise ValueError(_ERROR)
    return value


def _digest(value: object) -> str:
    if type(value) is not str or re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None:
        raise ValueError(_ERROR)
    return value


def _identity(value: object) -> str:
    if type(value) is not str or re.fullmatch(r"m[0-9]{4}", value) is None:
        raise ValueError(_ERROR)
    return value


def _roster(plan: object, expected: object) -> tuple[JsonObject, dict[str, str]]:
    record = _object(plan, _PLAN_KEYS)
    if (
        record["schema_version"] != "cognitive-autopsy-mutation-plan-1.0"
        or record["data_class"] != "caller-declared-synthetic-only"
    ):
        raise ValueError(_ERROR)
    _text(record["study_id"])
    _text(record["root_family_id"])
    _digest(record["parent_case_fingerprint"])
    candidates = record["candidates"]
    if not is_array(candidates) or type(candidates) is not list or not 1 <= len(candidates) <= 8:
        raise ValueError(_ERROR)
    roster: dict[str, str] = {}
    for candidate in candidates:
        row = _object(candidate, {"candidate_id", "input_fingerprint"})
        identity = _identity(row["candidate_id"])
        if identity in roster:
            raise ValueError(_ERROR)
        roster[identity] = _digest(row["input_fingerprint"])
    # Only the small, fully validated roster is hashed here. Candidate payload
    # admission, including its existing pre-hash byte budget, stays with CAW12.
    if fingerprint(record) != _digest(expected):
        raise ValueError(_ERROR)
    return record, roster


def _submissions(value: object, roster: dict[str, str]) -> dict[str, JsonObject]:
    if value is None:
        return {}
    if not is_array(value) or type(value) is not list or len(value) > 8:
        raise ValueError(_ERROR)
    supplied: dict[str, JsonObject] = {}
    for item in value:
        if not is_object(item) or type(item) is not dict:
            raise ValueError(_ERROR)
        identity = _identity(item.get("candidate_id"))
        if identity not in roster or identity in supplied:
            raise ValueError(_ERROR)
        supplied[identity] = item
    return supplied


def _lineage(receipt: JsonObject, plan: JsonObject) -> list[JsonObject] | None:
    slots = object_rows(receipt["slots"])
    if receipt["declared_family_count"] != 1 or len(slots) != 6:
        return None
    if any(
        slot["root_family_id"] != plan["root_family_id"]
        or slot["parent_case_fingerprint"] != plan["parent_case_fingerprint"]
        for slot in slots
    ):
        return None
    return [
        {
            "slot_id": slot["slot_id"],
            "parent_slot_id": slot["parent_slot_id"],
            "parent_case_fingerprint": slot["parent_case_fingerprint"],
            "decision_case_fingerprint": slot["decision_case_fingerprint"],
            "source_bindings": slot["source_bindings"],
            "changed_field_count": len(object_rows(slot["mutations"])),
        }
        for slot in slots
    ]


def _candidate(
    identity: str, digest: str, supplied: JsonObject | None, plan: JsonObject
) -> JsonObject:
    row: JsonObject = {
        "candidate_id": identity,
        "input_fingerprint": digest,
        "status": "unattempted",
        "reason_code": "not_submitted",
        "rejection_basis": None,
        "preparation_attempted": False,
        "preparation_receipt_fingerprint": None,
        "lineage_verified": False,
        "lineage": [],
    }
    if supplied is None:
        return row
    row.update(status="invalid", reason_code="invalid_submission")
    if len(supplied) != len(_SUBMISSION_KEYS) or set(supplied) != _SUBMISSION_KEYS:
        return row
    status, payload, reason = (
        supplied["status"],
        supplied["conditions"],
        supplied["rejection_reason"],
    )
    if type(status) is not str:
        return row
    if status == "unattempted" and payload is None and reason is None:
        row.update(status="unattempted", reason_code="not_submitted")
    elif (
        status == "rejected"
        and payload is None
        and type(reason) is str
        and len(reason) <= 64
        and reason in _REJECTION_REASONS
    ):
        row.update(
            status="rejected",
            reason_code=reason,
            rejection_basis="caller-declared-not-independent-verification",
        )
    elif status == "submitted" and reason is None:
        row["preparation_attempted"] = True
        try:
            prepared = prepare_cognitive_autopsy_conditions(payload, expected_fingerprint=digest)
        except ValueError:
            row["reason_code"] = "conditions_not_admitted"
            return row
        lineage = _lineage(prepared, plan)
        if lineage is None:
            row["reason_code"] = "lineage_mismatch"
            return row
        row.update(
            status="admitted",
            reason_code=None,
            lineage_verified=True,
            preparation_receipt_fingerprint=prepared["receipt_fingerprint"],
            lineage=lineage,
        )
    return row


def _reject_rebound_sources(ledger: list[JsonObject]) -> None:
    owners: dict[str, dict[str, set[int]]] = {}
    for index, row in enumerate(ledger):
        if row["status"] != "admitted":
            continue
        for slot in object_rows(row["lineage"]):
            for binding in object_rows(slot["source_bindings"]):
                identity = fingerprint(
                    [binding["case_id"], binding["source_id"], binding["source_version"]]
                )
                digest = _digest(binding["sha256"])
                owners.setdefault(identity, {}).setdefault(digest, set()).add(index)
    # Every conflicting owner is invalidated; submission order never chooses a winner.
    for variants in owners.values():
        if len(variants) > 1:
            for indices in variants.values():
                for index in indices:
                    ledger[index].update(
                        status="invalid",
                        reason_code="source_identity_rebound",
                        lineage_verified=False,
                    )


def audit_mutation_candidates(
    plan: object, submissions: object = None, *, expected_fingerprint: object
) -> JsonObject:
    """Audit frozen candidate admissions, retaining rejected and missing candidates."""
    try:
        record, roster = _roster(plan, expected_fingerprint)
        supplied = _submissions(submissions, roster)
        ledger = [
            _candidate(identity, digest, supplied.get(identity), record)
            for identity, digest in roster.items()
        ]
        _reject_rebound_sources(ledger)
        counts = {
            state: sum(row["status"] == state for row in ledger)
            for state in ("admitted", "invalid", "rejected", "unattempted")
        }
        report: JsonObject = {
            "schema_version": "cognitive-autopsy-mutation-admission-receipt-1.0",
            "plan_fingerprint": expected_fingerprint,
            "study_id": record["study_id"],
            "data_class": record["data_class"],
            "root_family_id": record["root_family_id"],
            "parent_case_fingerprint": record["parent_case_fingerprint"],
            "declared_family_count": 1,
            "scope": "CE01_CE02_candidate_admission_only",
            "candidate_counts": {"planned": len(roster), **counts},
            "supplied_candidate_record_count": len(supplied),
            "attempted_candidate_count": len(roster) - counts["unattempted"],
            "preparation_call_count": sum(row["preparation_attempted"] is True for row in ledger),
            "candidate_ledger": ledger,
            "expected_judgment_responses_admitted": False,
            "mutation_execution_count": 0,
            "rendering_calls": 0,
            "model_calls": 0,
            "model_qualified": False,
            "clinical_qualification": "none",
            "limitations": [
                "The frozen roster and family are caller declarations, not independent source-rights or family validation.",
                "Admitted means existing synthetic six-condition preparation and declared parent/source lineage passed, not semantic coherence or scientific acceptance.",
                "Rejected reasons are caller-declared review outcomes; no clinical judgment rubric is inferred.",
                "Hash-only lineage summaries do not replace the original protected manifests and full old/new mutation ledgers.",
                "An observation mask does not establish non-occurrence; prospective judgments and omission references remain separately unadmitted.",
                "Malformed plan or unassociable submissions fail atomically; no partial or expanded roster is presented as complete.",
                "No mutator, renderer, experiment, model, cache/session isolation or clinical process is executed.",
            ],
        }
        report["receipt_fingerprint"] = fingerprint(report)
        return report
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
