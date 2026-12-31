"""Bounded capability-matched re-ranking helpers for Track 17 DM06.3.

Evaluates single-Choice disambiguation and multi-label Choice independent-factor
re-ranking over pre-retrieved candidate sets without invoking any model.
Explicitly handles missing-gold, NIL, ambiguity/ties, inactive codes,
negation/uncertainty/experiencer assertion context, and option-order permutation
stability. Reports candidate-conditioned and full-pipeline error rates
separately. Emits advisory-only results with canonical SHA-256 digests and
claims no model, runtime, or clinical qualification.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from tools.decision_linking import NIL_ID
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject

SCHEMA_VERSION = "dm06.3-reranking-1"
_VALID_EXPERIENCERS: frozenset[str] = frozenset({"patient", "family", "other", "unknown"})


@dataclass(frozen=True, slots=True)
class RerankCandidate:
    """Candidate concept supplied to a capability-matched re-ranking step."""

    candidate_id: str
    description: str
    status: str = "current"


@dataclass(frozen=True, slots=True)
class AssertionContext:
    """Assertion attributes bound to the source mention being re-ranked."""

    negated: bool = False
    uncertain: bool = False
    experiencer: str = "patient"


@dataclass(frozen=True, slots=True)
class RerankCase:
    """One bounded single-Choice or multi-label Choice re-ranking evaluation."""

    case_id: str
    multiple: bool
    candidates: tuple[RerankCandidate, ...]
    probabilities: Mapping[str, float]
    gold_ids: tuple[str, ...]
    assertion: AssertionContext = AssertionContext()
    threshold: float = 0.5
    permuted_probabilities: Mapping[str, float] | None = None


def _validate_probabilities(
    probs: Mapping[str, float], expected_ids: frozenset[str], *, label: str
) -> dict[str, float]:
    if frozenset(probs.keys()) != expected_ids:
        raise ValueError(f"{label} keys must exactly match candidate IDs")
    validated: dict[str, float] = {}
    for cid, raw in probs.items():
        if isinstance(raw, bool):
            raise ValueError(f"{label} value for {cid!r} must be a real number")
        val = float(raw)
        if not math.isfinite(val) or not 0.0 <= val <= 1.0:
            raise ValueError(f"{label} probability for {cid!r} must be finite in [0.0, 1.0]")
        validated[cid] = val
    return validated


def _select(
    probs: Mapping[str, float],
    status_by_id: Mapping[str, str],
    *,
    multiple: bool,
    threshold: float,
) -> tuple[str, tuple[str, ...], tuple[str, ...], bool]:
    """Return (outcome, active_selected_ids, boundary_ties, inactive_selected)."""
    if not multiple:
        max_prob = max(probs.values())
        top = sorted(cid for cid, p in probs.items() if p == max_prob)
        if len(top) > 1 or max_prob < threshold:
            return "ambiguous", (), tuple(top) if len(top) > 1 else (), False
        winner = top[0]
        if winner == NIL_ID:
            return "nil", (NIL_ID,), (), False
        if status_by_id[winner] != "current":
            return "inactive_rejected", (), (), True
        return "selected", (winner,), (), False

    boundary_ties = tuple(sorted(cid for cid, p in probs.items() if p == threshold))
    above = sorted(cid for cid, p in probs.items() if p > threshold)
    inactive_selected = any(cid != NIL_ID and status_by_id[cid] != "current" for cid in above)
    active = tuple(cid for cid in above if cid != NIL_ID and status_by_id[cid] == "current")
    if active:
        return "selected", active, boundary_ties, inactive_selected
    if NIL_ID in above:
        return "nil", (NIL_ID,), boundary_ties, inactive_selected
    if inactive_selected:
        return "inactive_rejected", (), boundary_ties, True
    return "abstained", (), boundary_ties, False


def evaluate_rerank_case(case: RerankCase) -> JsonObject:
    """Evaluate one bounded single-Choice or multi-label Choice re-ranking case."""
    if not case.case_id or not case.case_id.strip():
        raise ValueError("case_id must be a non-empty string")
    if not case.candidates:
        raise ValueError("candidates must be non-empty")
    if (
        isinstance(case.threshold, bool)
        or not math.isfinite(case.threshold)
        or not 0.0 < case.threshold <= 1.0
    ):
        raise ValueError("threshold must be finite in (0.0, 1.0]")
    if case.assertion.experiencer not in _VALID_EXPERIENCERS:
        raise ValueError(
            f"experiencer must be one of {sorted(_VALID_EXPERIENCERS)}, "
            f"got {case.assertion.experiencer!r}"
        )

    status_by_id: dict[str, str] = {}
    for cand in case.candidates:
        if not cand.candidate_id or not cand.candidate_id.strip():
            raise ValueError("candidate_id must be non-empty")
        if cand.candidate_id in status_by_id:
            raise ValueError(f"duplicate candidate_id: {cand.candidate_id!r}")
        status_by_id[cand.candidate_id] = cand.status

    candidate_ids = frozenset(status_by_id.keys())
    if not case.multiple and len(case.gold_ids) > 1:
        raise ValueError("multiple=False allows at most one gold_id")
    if len(set(case.gold_ids)) != len(case.gold_ids):
        raise ValueError("duplicate gold_ids are not allowed")

    probs = _validate_probabilities(case.probabilities, candidate_ids, label="probabilities")
    outcome, active_selected, boundary_ties, inactive_selected = _select(
        probs, status_by_id, multiple=case.multiple, threshold=case.threshold
    )

    option_order_stable: bool | None = None
    if case.permuted_probabilities is not None:
        perm_probs = _validate_probabilities(
            case.permuted_probabilities, candidate_ids, label="permuted_probabilities"
        )
        _, perm_selected, _, _ = _select(
            perm_probs, status_by_id, multiple=case.multiple, threshold=case.threshold
        )
        option_order_stable = perm_selected == active_selected

    gold_is_nil = len(case.gold_ids) == 0
    if gold_is_nil:
        gold_in_candidates = NIL_ID in candidate_ids
        missing_gold_ids: tuple[str, ...] = ()
        exact_match = active_selected in ((), (NIL_ID,)) and outcome in {"nil", "abstained"}
    else:
        missing_gold_ids = tuple(gid for gid in case.gold_ids if gid not in candidate_ids)
        gold_in_candidates = len(missing_gold_ids) == 0
        exact_match = set(active_selected) == set(case.gold_ids)

    positive_assertion_eligible = (
        not case.assertion.negated
        and not case.assertion.uncertain
        and case.assertion.experiencer == "patient"
    )

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "case_id": case.case_id,
        "multiple": case.multiple,
        "outcome": outcome,
        "active_selected_ids": list(active_selected),
        "boundary_ties": list(boundary_ties),
        "inactive_code_selected": inactive_selected,
        "gold_is_nil": gold_is_nil,
        "gold_in_candidates": gold_in_candidates,
        "missing_gold_ids": list(missing_gold_ids),
        "exact_match_full_pipeline": exact_match,
        "exact_match_candidate_conditioned": exact_match if gold_in_candidates else None,
        "assertion_flags": {
            "negated": case.assertion.negated,
            "uncertain": case.assertion.uncertain,
            "experiencer": case.assertion.experiencer,
        },
        "positive_assertion_eligible": positive_assertion_eligible,
        "option_order_stable": option_order_stable,
        "authority_label": "advisory_candidate",
        "authorises_action": False,
        "clinical_qualification": "unqualified",
    }
    payload["digest"] = fingerprint(payload)
    return payload


def evaluate_rerank_batch(cases: Sequence[RerankCase]) -> JsonObject:
    """Evaluate a batch and report candidate-conditioned vs full-pipeline errors."""
    if not cases:
        raise ValueError("cases must not be empty")
    seen: set[str] = set()
    results: list[JsonObject] = []
    full_errors = 0
    cc_total = 0
    cc_errors = 0
    missing_gold_cases = 0
    nil_cases = 0
    ambiguous_cases = 0
    inactive_flagged = 0
    non_affirmative = 0
    order_unstable = 0

    for case in cases:
        if case.case_id in seen:
            raise ValueError(f"duplicate case_id: {case.case_id!r}")
        seen.add(case.case_id)
        item = evaluate_rerank_case(case)
        results.append(item)
        if item["exact_match_full_pipeline"] is False:
            full_errors += 1
        cc_match = item["exact_match_candidate_conditioned"]
        if isinstance(cc_match, bool):
            cc_total += 1
            if not cc_match:
                cc_errors += 1
        if item["gold_in_candidates"] is False:
            missing_gold_cases += 1
        if item["gold_is_nil"] is True:
            nil_cases += 1
        if item["outcome"] == "ambiguous":
            ambiguous_cases += 1
        if item["inactive_code_selected"] is True:
            inactive_flagged += 1
        if item["positive_assertion_eligible"] is False:
            non_affirmative += 1
        if item["option_order_stable"] is False:
            order_unstable += 1

    total = len(results)
    report: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "full_pipeline_total": total,
        "full_pipeline_errors": full_errors,
        "full_pipeline_error_rate": full_errors / total,
        "candidate_conditioned_total": cc_total,
        "candidate_conditioned_errors": cc_errors,
        "candidate_conditioned_error_rate": (cc_errors / cc_total) if cc_total else None,
        "missing_gold_cases": missing_gold_cases,
        "nil_cases": nil_cases,
        "ambiguous_cases": ambiguous_cases,
        "inactive_code_flagged_cases": inactive_flagged,
        "non_affirmative_assertion_cases": non_affirmative,
        "option_order_unstable_cases": order_unstable,
        "cases": results,
        "authority_label": "advisory_candidate",
        "authorises_action": False,
        "clinical_qualification": "unqualified",
    }
    report["digest"] = fingerprint(report)
    return report
