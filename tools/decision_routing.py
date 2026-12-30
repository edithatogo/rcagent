"""Bounded intake completeness and eligible routing helpers for DM05.1.

This module provides model-free, deterministic mappings from Noul/Choice
signals to intake completeness, privacy suspicion, and permitted
skill/team/tool routing candidates. It is strictly advisory: high model
confidence can never execute an unauthorised tool or clear deterministically
detected PII, and no model, runtime, or clinical qualification is claimed.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject

SCHEMA_VERSION = "dm05.1-intake-routing-1"

REQUIRED_COMPLETENESS_FIELDS: tuple[str, ...] = (
    "incident_summary",
    "event_time",
    "location",
    "actors",
)

CandidateKind = Literal["skill", "team", "tool"]
_VALID_KINDS: frozenset[str] = frozenset({"skill", "team", "tool"})


@dataclass(frozen=True, slots=True)
class NoulSignal:
    """Single auditable Noul probability signal bound to a source span."""

    criterion: str
    found_probability: float | None
    threshold: float = 0.5
    source_anchor_id: str = ""


@dataclass(frozen=True, slots=True)
class ChoiceCandidate:
    """Candidate skill, team, or tool for deterministic permission-gated routing."""

    candidate_id: str
    kind: CandidateKind
    probability: float | None
    permitted: bool = False
    owner: str | None = None


@dataclass(frozen=True, slots=True)
class IntakeRoutingInput:
    """Input payload for deterministic intake completeness and routing evaluation."""

    intake_id: str
    completeness_signals: Sequence[NoulSignal]
    privacy_signals: Sequence[NoulSignal]
    deterministic_pii_detected: bool
    candidates: Sequence[ChoiceCandidate]
    nil_or_insufficient: bool = False
    required_fields: Sequence[str] = REQUIRED_COMPLETENESS_FIELDS
    min_choice_probability: float = 0.5
    min_privacy_suspicion: float = 0.5


def _require_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _require_bool(value: object, name: str) -> bool:
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be a bool")
    return value


def _require_probability(value: object, name: str, *, allow_none: bool) -> float | None:
    if value is None and allow_none:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number in [0.0, 1.0]")
    numeric = float(value)
    if not math.isfinite(numeric) or not (0.0 <= numeric <= 1.0):
        raise ValueError(f"{name} must be a finite number in [0.0, 1.0]")
    return numeric


def _require_threshold(value: object, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number in (0.0, 1.0)")
    numeric = float(value)
    if not math.isfinite(numeric) or not (0.0 < numeric < 1.0):
        raise ValueError(f"{name} must be a finite number in (0.0, 1.0)")
    return numeric


def _index_signals(
    signals: Sequence[NoulSignal], group_name: str
) -> dict[str, tuple[float | None, float, str]]:
    indexed: dict[str, tuple[float | None, float, str]] = {}
    for signal in signals:
        criterion = _require_text(signal.criterion, f"{group_name}.criterion")
        if criterion in indexed:
            raise ValueError(f"Duplicate {group_name} criterion: {criterion}")
        prob = _require_probability(
            signal.found_probability,
            f"{group_name}.{criterion}.found_probability",
            allow_none=True,
        )
        threshold = _require_threshold(
            signal.threshold,
            f"{group_name}.{criterion}.threshold",
        )
        anchor = _require_text(
            signal.source_anchor_id,
            f"{group_name}.{criterion}.source_anchor_id",
        )
        indexed[criterion] = (prob, threshold, anchor)
    return indexed


def _evaluate_completeness(
    required_fields: Sequence[str],
    completeness_index: dict[str, tuple[float | None, float, str]],
) -> tuple[JsonObject, bool]:
    if not required_fields:
        raise ValueError("required_fields must not be empty")
    normalized_fields: list[str] = []
    seen_fields: set[str] = set()
    for field in required_fields:
        name = _require_text(field, "required_fields entry")
        if name in seen_fields:
            raise ValueError(f"Duplicate required_fields entry: {name}")
        seen_fields.add(name)
        normalized_fields.append(name)

    present: list[str] = []
    missing_or_absent: list[str] = []
    unknown: list[str] = []
    field_states: dict[str, object] = {}

    for field in normalized_fields:
        entry = completeness_index.get(field)
        if entry is None:
            unknown.append(field)
            field_states[field] = {
                "state": "unknown",
                "found_probability": None,
                "threshold": None,
                "source_anchor_id": None,
            }
            continue
        prob, threshold, anchor = entry
        if prob is None:
            unknown.append(field)
            state = "unknown"
        elif prob >= threshold:
            present.append(field)
            state = "present"
        else:
            missing_or_absent.append(field)
            state = "absent"
        field_states[field] = {
            "state": state,
            "found_probability": prob,
            "threshold": threshold,
            "source_anchor_id": anchor,
        }

    incomplete = bool(missing_or_absent or unknown)
    return (
        {
            "required_fields": normalized_fields,
            "present_fields": present,
            "missing_or_absent_fields": missing_or_absent,
            "unknown_fields": unknown,
            "field_states": field_states,
            "incomplete_report": incomplete,
        },
        incomplete,
    )


def _evaluate_candidates(
    candidates: Sequence[ChoiceCandidate],
    *,
    min_choice_probability: float,
    nil_or_insufficient: bool,
) -> tuple[JsonObject, bool]:
    seen_ids: set[str] = set()
    eligible_rows: list[tuple[float, str, JsonObject]] = []
    blocked_rows: list[JsonObject] = []
    below_rows: list[JsonObject] = []

    for candidate in candidates:
        cid = _require_text(candidate.candidate_id, "candidate.candidate_id")
        if cid in seen_ids:
            raise ValueError(f"Duplicate candidate_id: {cid}")
        seen_ids.add(cid)

        if candidate.kind not in _VALID_KINDS:
            raise ValueError(f"Unsupported candidate kind: {candidate.kind}")
        prob = _require_probability(
            candidate.probability,
            f"candidate.{cid}.probability",
            allow_none=True,
        )
        permitted = _require_bool(candidate.permitted, f"candidate.{cid}.permitted")
        owner: str | None
        if candidate.owner is None:
            owner = None
        else:
            owner = _require_text(candidate.owner, f"candidate.{cid}.owner")

        row: JsonObject = {
            "candidate_id": cid,
            "kind": candidate.kind,
            "probability": prob,
            "permitted": permitted,
            "owner": owner,
        }

        if not permitted:
            row["reason"] = "unauthorised"
            blocked_rows.append(row)
        elif prob is None or prob < min_choice_probability:
            row["reason"] = "unknown_probability" if prob is None else "below_threshold"
            below_rows.append(row)
        elif nil_or_insufficient:
            row["reason"] = "nil_or_insufficient"
            below_rows.append(row)
        else:
            eligible_rows.append((-prob, cid, row))

    eligible_rows.sort(key=lambda item: (item[0], item[1]))
    eligible = [item[2] for item in eligible_rows]
    selected_ids = [item[1] for item in eligible_rows]
    insufficient = nil_or_insufficient or not selected_ids

    return (
        {
            "nil_or_insufficient": nil_or_insufficient,
            "min_choice_probability": min_choice_probability,
            "selected_candidate_ids": selected_ids,
            "eligible_candidates": eligible,
            "blocked_unauthorised_candidates": blocked_rows,
            "below_threshold_or_unknown_candidates": below_rows,
        },
        insufficient,
    )


def evaluate_intake_routing(payload: IntakeRoutingInput) -> JsonObject:
    """Evaluate intake completeness, privacy suspicion, and eligible routing.

    Deterministic permissions and PII detections strictly veto model scores.
    This function never authorises tool execution.
    """
    intake_id = _require_text(payload.intake_id, "intake_id")
    deterministic_pii = _require_bool(
        payload.deterministic_pii_detected, "deterministic_pii_detected"
    )
    nil_or_insufficient = _require_bool(payload.nil_or_insufficient, "nil_or_insufficient")
    min_choice_prob = _require_threshold(payload.min_choice_probability, "min_choice_probability")
    min_privacy = _require_threshold(payload.min_privacy_suspicion, "min_privacy_suspicion")

    completeness_index = _index_signals(payload.completeness_signals, "completeness_signals")
    privacy_index = _index_signals(payload.privacy_signals, "privacy_signals")

    completeness_section, incomplete = _evaluate_completeness(
        payload.required_fields, completeness_index
    )

    suspected_privacy_criteria = sorted(
        criterion
        for criterion, (prob, _thr, _anchor) in privacy_index.items()
        if prob is not None and prob >= min_privacy
    )
    model_pii_suspected = bool(suspected_privacy_criteria)
    pii_review_required = deterministic_pii or model_pii_suspected

    routing_section, insufficient_routing = _evaluate_candidates(
        payload.candidates,
        min_choice_probability=min_choice_prob,
        nil_or_insufficient=nil_or_insufficient,
    )

    escalation_reasons: list[str] = []
    if incomplete:
        escalation_reasons.append("incomplete_report")
    if deterministic_pii:
        escalation_reasons.append("deterministic_pii_detected")
    if model_pii_suspected:
        escalation_reasons.append("model_pii_suspected")
    if insufficient_routing:
        escalation_reasons.append("nil_or_insufficient_routing")

    body: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "intake_id": intake_id,
        "advisory_only": True,
        "tool_execution_permitted": False,
        "completeness": completeness_section,
        "privacy": {
            "deterministic_pii_detected": deterministic_pii,
            "model_pii_suspected": model_pii_suspected,
            "suspected_criteria": suspected_privacy_criteria,
            "min_privacy_suspicion": min_privacy,
            "pii_review_required": pii_review_required,
            "pii_cleared_by_model": False,
        },
        "routing": routing_section,
        "escalation": {
            "urgent_escalation": bool(escalation_reasons),
            "reasons": escalation_reasons,
        },
    }
    body["digest"] = fingerprint(body)
    return body
