"""Replay-validate and aggregate `timeline-comparison-receipt-1.0` ledgers.

Kept separate from `tools/timeline_comparison.py` and `tools/timeline_execution.py`
so existing frozen comparison receipts and plan/result hashes remain untouched.
This helper validates and summarises caller-supplied comparison receipts only;
it never executes models, reads external data, or establishes clinical qualification.
"""

from __future__ import annotations

import re
from typing import Literal, TypedDict

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object
from tools.timeline_comparison import STATES

MAX_RECEIPTS = 128
_ERROR = "invalid timeline comparison receipt"
_DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
_RECEIPT_KEYS = {
    "schema_version",
    "scope",
    "manifest_fingerprint",
    "harness_fingerprint",
    "attempts_fingerprint",
    "test_cases",
    "declared_test_families",
    "attempts",
    "scores",
    "case_scores",
    "paired_differences",
    "model_executed",
    "clinical_qualification",
    "confidence_intervals",
    "limitations",
    "receipt_fingerprint",
}
_STATE_KEYS: set[str] = set(STATES)


class ArmLedgerSummary(TypedDict):
    arm_id: str
    receipt_count: int
    attempts: int
    states: dict[str, int]


class TimelineLedgerSummary(TypedDict):
    schema_version: Literal["timeline-ledger-summary-1.0"]
    receipt_count: int
    receipt_fingerprints: list[str]
    unique_manifests: list[str]
    unique_harnesses: list[str]
    total_test_cases: int
    total_attempts: int
    state_counts: dict[str, int]
    per_arm: list[ArmLedgerSummary]
    model_executed: Literal[False]
    clinical_qualification: Literal["none"]
    summary_fingerprint: str


def _exact_object(value: object, keys: set[str], context: str) -> JsonObject:
    row = require_object(value, context=context)
    if type(value) is not dict or any(type(key) is not str for key in row) or set(row) != keys:
        raise ValueError(_ERROR)
    return row


def _digest(value: object) -> str:
    if type(value) is not str or _DIGEST.fullmatch(value) is None:
        raise ValueError(_ERROR)
    return value


def _positive_int(value: object) -> int:
    if type(value) is not int or value < 1:
        raise ValueError(_ERROR)
    return value


def _validate_arm_states(raw_states: object, expected_attempts: int) -> dict[str, int]:
    states_row = _exact_object(raw_states, _STATE_KEYS, "arm states")
    counts: dict[str, int] = {}
    total = 0
    for state in STATES:
        value = states_row[state]
        if type(value) is not int or value < 0:
            raise ValueError(_ERROR)
        counts[state] = value
        total += value
    if total != expected_attempts:
        raise ValueError(_ERROR)
    return counts


def _validate_receipt(
    raw: object, seen_receipts: set[str]
) -> tuple[str, str, str, int, int, dict[str, dict[str, int]]]:
    row = _exact_object(raw, _RECEIPT_KEYS, "timeline comparison receipt")
    if (
        row["schema_version"] != "timeline-comparison-receipt-1.0"
        or row["scope"] != "supplied-synthetic-labelled-slot-answers"
        or row["model_executed"] is not False
        or row["clinical_qualification"] != "none"
        or row["confidence_intervals"] is not None
    ):
        raise ValueError(_ERROR)

    manifest_fp = _digest(row["manifest_fingerprint"])
    harness_fp = _digest(row["harness_fingerprint"])
    _ = _digest(row["attempts_fingerprint"])
    receipt_fp = _digest(row["receipt_fingerprint"])
    if receipt_fp in seen_receipts:
        raise ValueError(_ERROR)

    unsigned = {key: value for key, value in row.items() if key != "receipt_fingerprint"}
    if fingerprint(unsigned) != receipt_fp:
        raise ValueError(_ERROR)
    seen_receipts.add(receipt_fp)

    test_cases = _positive_int(row["test_cases"])
    _ = _positive_int(row["declared_test_families"])
    attempts = _positive_int(row["attempts"])

    limitations = row["limitations"]
    if (
        not is_array(limitations)
        or type(limitations) is not list
        or not limitations
        or any(type(item) is not str or not item for item in limitations)
    ):
        raise ValueError(_ERROR)

    case_scores = row["case_scores"]
    if not is_array(case_scores) or type(case_scores) is not list or len(case_scores) != attempts:
        raise ValueError(_ERROR)

    scores = require_object(row["scores"], context="receipt scores")
    if type(row["scores"]) is not dict or not scores:
        raise ValueError(_ERROR)

    arm_states: dict[str, dict[str, int]] = {}
    arm_attempt_total = 0
    for arm_id, raw_arm in scores.items():
        if type(arm_id) is not str or not arm_id or arm_id != arm_id.strip():
            raise ValueError(_ERROR)
        arm_row = require_object(raw_arm, context="arm score")
        if type(raw_arm) is not dict or "attempts" not in arm_row or "states" not in arm_row:
            raise ValueError(_ERROR)
        arm_attempts = _positive_int(arm_row["attempts"])
        if arm_attempts != test_cases:
            raise ValueError(_ERROR)
        arm_states[arm_id] = _validate_arm_states(arm_row["states"], arm_attempts)
        arm_attempt_total += arm_attempts

    if arm_attempt_total != attempts:
        raise ValueError(_ERROR)

    return receipt_fp, manifest_fp, harness_fp, test_cases, attempts, arm_states


def summarise_timeline_receipts(receipts: object) -> TimelineLedgerSummary:
    """Validate and aggregate `timeline-comparison-receipt-1.0` receipts without mutation.

    Replay-verifies each receipt fingerprint, rejects duplicate receipts and
    inconsistent arm/state denominators, keeps output permutation-invariant
    across receipt and arm ordering, and preserves `model_executed: False` and
    `clinical_qualification: "none"`.
    """
    try:
        if (
            not is_array(receipts)
            or type(receipts) is not list
            or not 1 <= len(receipts) <= MAX_RECEIPTS
        ):
            raise ValueError(_ERROR)

        seen_receipts: set[str] = set()
        manifests: set[str] = set()
        harnesses: set[str] = set()
        total_cases = 0
        total_attempts = 0
        total_states: dict[str, int] = dict.fromkeys(STATES, 0)
        arm_receipt_counts: dict[str, int] = {}
        arm_attempts: dict[str, int] = {}
        arm_state_totals: dict[str, dict[str, int]] = {}

        for raw in receipts:
            _receipt_fp, manifest_fp, harness_fp, test_cases, attempts, arm_states = (
                _validate_receipt(raw, seen_receipts)
            )
            manifests.add(manifest_fp)
            harnesses.add(harness_fp)
            total_cases += test_cases
            total_attempts += attempts
            for arm_id, counts in arm_states.items():
                arm_receipt_counts[arm_id] = arm_receipt_counts.get(arm_id, 0) + 1
                arm_attempts[arm_id] = arm_attempts.get(arm_id, 0) + test_cases
                bucket: dict[str, int] = arm_state_totals.setdefault(
                    arm_id, dict.fromkeys(STATES, 0)
                )
                for state in STATES:
                    total_states[state] += counts[state]
                    bucket[state] += counts[state]

        sorted_receipts = sorted(seen_receipts)
        sorted_manifests = sorted(manifests)
        sorted_harnesses = sorted(harnesses)
        per_arm: list[ArmLedgerSummary] = [
            {
                "arm_id": arm_id,
                "receipt_count": arm_receipt_counts[arm_id],
                "attempts": arm_attempts[arm_id],
                "states": arm_state_totals[arm_id],
            }
            for arm_id in sorted(arm_receipt_counts)
        ]

        unsigned: dict[str, object] = {
            "schema_version": "timeline-ledger-summary-1.0",
            "receipt_count": len(sorted_receipts),
            "receipt_fingerprints": sorted_receipts,
            "unique_manifests": sorted_manifests,
            "unique_harnesses": sorted_harnesses,
            "total_test_cases": total_cases,
            "total_attempts": total_attempts,
            "state_counts": total_states,
            "per_arm": per_arm,
            "model_executed": False,
            "clinical_qualification": "none",
        }
        digest = fingerprint(unsigned)
        return {
            "schema_version": "timeline-ledger-summary-1.0",
            "receipt_count": len(sorted_receipts),
            "receipt_fingerprints": sorted_receipts,
            "unique_manifests": sorted_manifests,
            "unique_harnesses": sorted_harnesses,
            "total_test_cases": total_cases,
            "total_attempts": total_attempts,
            "state_counts": total_states,
            "per_arm": per_arm,
            "model_executed": False,
            "clinical_qualification": "none",
            "summary_fingerprint": digest,
        }
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
