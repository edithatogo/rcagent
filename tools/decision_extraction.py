"""Bounded source-linked extraction and ordinal review helpers for DM05.2.

This module provides model-free, deterministic validation and projection for
text, number, and date extraction candidates bound to D1-D3 ``SourceAnchor``
byte spans, plus separate ordinal review rubrics (severity, harm,
reportability) gated on source-qualified semantics. Raw source bytes are never
emitted into wire outputs, no composite cross-domain score is fabricated, and
no model, runtime, or clinical qualification is claimed.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from hashlib import sha256
from typing import Literal

from tools.decision_model_contracts import PROBABILITY_TOLERANCE, SourceAnchor
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject

SCHEMA_VERSION = "dm05.2-source-extraction-1"

ExtractionKind = Literal["text", "number", "date"]
TemporalUncertainty = Literal["exact", "approximate", "bounded_interval", "unknown"]
RubricDomain = Literal["severity", "harm", "reportability"]
LabelDirection = Literal["ascending", "descending"]

_VALID_KINDS: frozenset[str] = frozenset({"text", "number", "date"})
_VALID_UNCERTAINTIES: frozenset[str] = frozenset(
    {"exact", "approximate", "bounded_interval", "unknown"}
)
_VALID_DOMAINS: frozenset[str] = frozenset({"severity", "harm", "reportability"})
_VALID_DIRECTIONS: frozenset[str] = frozenset({"ascending", "descending"})


@dataclass(frozen=True, slots=True)
class ExtractionCandidate:
    """Typed text, number, or date candidate bound to a ``SourceAnchor`` byte span."""

    candidate_id: str
    kind: ExtractionKind
    value: str | float | None
    found_probability: float | None
    anchor: SourceAnchor
    threshold: float = 0.5
    unit: str | None = None
    temporal_uncertainty: TemporalUncertainty = "unknown"
    occurred_at_utc: str | None = None
    available_at_utc: str | None = None


@dataclass(frozen=True, slots=True)
class OrdinalRubric:
    """Separate domain ordinal rubric gated on source-qualified semantics."""

    rubric_id: str
    domain: RubricDomain
    labels: tuple[str, ...]
    direction: LabelDirection
    probabilities: tuple[float, ...]
    source_qualified: bool
    tail_index: int | None = None
    tail_probability_threshold: float = 0.25


def _require_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _require_bool(value: object, name: str) -> bool:
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be a bool")
    return value


def _require_tail_index(value: object, name: str, count: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int")
    if not (0 <= value < count):
        raise ValueError(f"{name} must be in [0, {count - 1}]")
    return value


def _require_optional_text(value: str | None, name: str) -> str | None:
    if value is None:
        return None
    return _require_text(value, name)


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


def _validate_iso_date(value: str, name: str) -> str:
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an ISO-8601 date (YYYY-MM-DD)") from exc
    return parsed.isoformat()


def _validate_optional_iso_timestamp(value: str | None, name: str) -> str | None:
    if value is None:
        return None
    text = _require_text(value, name)
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"{name} must be an ISO-8601 timestamp") from exc
    return text


def _validate_candidate_value(
    kind: ExtractionKind, value: str | float | None, cid: str
) -> str | float | None:
    if value is None:
        return None
    if kind == "text":
        return _require_text(value, f"candidate.{cid}.text value")
    if kind == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"candidate.{cid}.number value must be a finite int or float")
        if not math.isfinite(float(value)):
            raise ValueError(f"candidate.{cid}.number value must be finite")
        return value
    if not isinstance(value, str):
        raise ValueError(f"candidate.{cid}.date value must be an ISO-8601 date string")
    return _validate_iso_date(value.strip(), f"candidate.{cid}.date value")


def _evaluate_candidates(
    case_id: str,
    view_id: str,
    candidates: Sequence[ExtractionCandidate],
) -> tuple[list[JsonObject], list[JsonObject]]:
    seen_ids: set[str] = set()
    extractions: list[JsonObject] = []
    blocked: list[JsonObject] = []

    for candidate in candidates:
        cid = _require_text(candidate.candidate_id, "candidate.candidate_id")
        if cid in seen_ids:
            raise ValueError(f"Duplicate candidate_id: {cid}")
        seen_ids.add(cid)

        if candidate.kind not in _VALID_KINDS:
            raise ValueError(f"Unsupported extraction kind: {candidate.kind}")
        if candidate.temporal_uncertainty not in _VALID_UNCERTAINTIES:
            raise ValueError(f"Unsupported temporal_uncertainty: {candidate.temporal_uncertainty}")

        anchor = candidate.anchor
        if anchor.case_id != case_id:
            raise ValueError(f"candidate.{cid}.anchor.case_id does not match {case_id}")
        if anchor.view_id != view_id:
            raise ValueError(f"candidate.{cid}.anchor.view_id does not match {view_id}")
        if not (0 <= anchor.start_byte <= anchor.end_byte <= len(anchor.raw_bytes)):
            raise ValueError(f"candidate.{cid} has invalid byte span")

        if not anchor.permitted:
            blocked.append(
                {
                    "candidate_id": cid,
                    "kind": candidate.kind,
                    "anchor_id": anchor.anchor_id,
                    "source_id": anchor.source_id,
                    "reason": "unpermitted_anchor",
                }
            )
            continue

        prob = _require_probability(
            candidate.found_probability,
            f"candidate.{cid}.found_probability",
            allow_none=True,
        )
        threshold = _require_threshold(candidate.threshold, f"candidate.{cid}.threshold")
        value = _validate_candidate_value(candidate.kind, candidate.value, cid)

        cand_unit = _require_optional_text(candidate.unit, f"candidate.{cid}.unit")
        anchor_unit = _require_optional_text(anchor.unit, f"candidate.{cid}.anchor.unit")
        if cand_unit is not None and anchor_unit is not None and cand_unit != anchor_unit:
            raise ValueError(
                f"Conflicting units for candidate {cid}: {cand_unit!r} vs {anchor_unit!r}"
            )
        resolved_unit = cand_unit if cand_unit is not None else anchor_unit

        occurred = _validate_optional_iso_timestamp(
            candidate.occurred_at_utc, f"candidate.{cid}.occurred_at_utc"
        )
        available = _validate_optional_iso_timestamp(
            candidate.available_at_utc, f"candidate.{cid}.available_at_utc"
        )

        if prob is None:
            status = "unknown"
        elif prob >= threshold:
            status = "accepted_candidate"
        else:
            status = "below_threshold"

        span_bytes = anchor.raw_bytes[anchor.start_byte : anchor.end_byte]
        extractions.append(
            {
                "candidate_id": cid,
                "kind": candidate.kind,
                "status": status,
                "value": value,
                "unit": resolved_unit,
                "found_probability": prob,
                "threshold": threshold,
                "anchor_id": anchor.anchor_id,
                "source_id": anchor.source_id,
                "source_hash": anchor.source_hash,
                "start_byte": anchor.start_byte,
                "end_byte": anchor.end_byte,
                "span_utf8_hash": sha256(span_bytes).hexdigest(),
                "temporal_uncertainty": candidate.temporal_uncertainty,
                "occurred_at_utc": occurred,
                "available_at_utc": available,
            }
        )

    extractions.sort(key=lambda row: str(row["candidate_id"]))
    blocked.sort(key=lambda row: str(row["candidate_id"]))
    return extractions, blocked


def _evaluate_rubrics(
    rubrics: Sequence[OrdinalRubric],
) -> tuple[list[JsonObject], list[JsonObject], bool]:
    seen_ids: set[str] = set()
    evaluated: list[JsonObject] = []
    withheld: list[JsonObject] = []
    any_tail_flagged = False

    for rubric in rubrics:
        rid = _require_text(rubric.rubric_id, "rubric.rubric_id")
        if rid in seen_ids:
            raise ValueError(f"Duplicate rubric_id: {rid}")
        seen_ids.add(rid)

        if rubric.domain not in _VALID_DOMAINS:
            raise ValueError(f"Unsupported rubric domain: {rubric.domain}")
        if rubric.direction not in _VALID_DIRECTIONS:
            raise ValueError(f"Unsupported rubric direction: {rubric.direction}")

        labels = [_require_text(label, f"rubric.{rid}.labels") for label in rubric.labels]
        if len(labels) < 2 or len(set(labels)) != len(labels):
            raise ValueError(f"rubric.{rid}.labels must contain at least 2 unique labels")

        source_qualified = _require_bool(rubric.source_qualified, f"rubric.{rid}.source_qualified")

        if not source_qualified:
            withheld.append(
                {
                    "rubric_id": rid,
                    "domain": rubric.domain,
                    "status": "withheld_unqualified",
                    "reason": "source_semantics_not_qualified",
                    "expected_risk_rank": None,
                    "tail_risk_probability": None,
                    "tail_risk_flagged": False,
                }
            )
            continue

        if len(rubric.probabilities) != len(labels):
            raise ValueError(f"rubric.{rid}.probabilities length must match labels length")

        probs: list[float] = []
        for idx, raw_prob in enumerate(rubric.probabilities):
            checked = _require_probability(
                raw_prob,
                f"rubric.{rid}.probabilities[{idx}]",
                allow_none=False,
            )
            assert checked is not None
            probs.append(checked)

        if not math.isclose(sum(probs), 1.0, abs_tol=PROBABILITY_TOLERANCE):
            raise ValueError(f"rubric.{rid}.probabilities must sum to 1.0")

        tail_threshold = _require_threshold(
            rubric.tail_probability_threshold,
            f"rubric.{rid}.tail_probability_threshold",
        )

        if rubric.direction == "descending":
            canonical_labels = list(reversed(labels))
            canonical_probs = list(reversed(probs))
        else:
            canonical_labels = list(labels)
            canonical_probs = list(probs)

        n = len(canonical_labels)
        tail_index = (
            n - 1
            if rubric.tail_index is None
            else _require_tail_index(rubric.tail_index, f"rubric.{rid}.tail_index", n)
        )

        expected_rank = sum(i * p for i, p in enumerate(canonical_probs)) / (n - 1)
        tail_prob = sum(canonical_probs[tail_index:])
        tail_flagged = tail_prob >= tail_threshold
        mode_idx = max(range(n), key=lambda i: (canonical_probs[i], i))

        if tail_flagged:
            any_tail_flagged = True

        evaluated.append(
            {
                "rubric_id": rid,
                "domain": rubric.domain,
                "status": "evaluated_source_qualified",
                "input_direction": rubric.direction,
                "canonical_labels": canonical_labels,
                "canonical_probabilities": canonical_probs,
                "mode_label": canonical_labels[mode_idx],
                "expected_risk_rank": expected_rank,
                "tail_index": tail_index,
                "tail_risk_probability": tail_prob,
                "tail_probability_threshold": tail_threshold,
                "tail_risk_flagged": tail_flagged,
            }
        )

    evaluated.sort(key=lambda row: str(row["rubric_id"]))
    withheld.sort(key=lambda row: str(row["rubric_id"]))
    return evaluated, withheld, any_tail_flagged


def evaluate_extraction_and_rubrics(
    case_id: str,
    view_id: str,
    candidates: Sequence[ExtractionCandidate],
    rubrics: Sequence[OrdinalRubric] = (),
) -> JsonObject:
    """Validate source-linked extractions and separate ordinal rubrics deterministically."""

    normalized_case = _require_text(case_id, "case_id")
    normalized_view = _require_text(view_id, "view_id")

    extractions, blocked = _evaluate_candidates(normalized_case, normalized_view, candidates)
    evaluated_rubrics, withheld_rubrics, any_tail_flagged = _evaluate_rubrics(rubrics)

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "case_id": normalized_case,
        "view_id": normalized_view,
        "advisory_only": True,
        "composite_score": None,
        "extractions": extractions,
        "blocked_unpermitted": blocked,
        "rubrics": evaluated_rubrics,
        "withheld_rubrics": withheld_rubrics,
        "any_tail_risk_flagged": any_tail_flagged,
    }
    payload["digest"] = fingerprint(payload)
    return payload
