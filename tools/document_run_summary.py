"""Aggregate replay-validated `document-run-inspection-1.0` receipts.

Kept separate from `tools/document_run.py` so existing frozen execution records
and plan/result hashes remain untouched. This helper summarises caller-supplied
inspection receipts; it never opens directories, launches processes, verifies
model identity, enforces isolation, or establishes clinical qualification.
"""

from __future__ import annotations

import re
from typing import Literal, TypedDict

from tools.document_run import MAX_ATTEMPTS
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

MAX_RUNS = 128
DISPOSITIONS: tuple[str, ...] = (
    "captured",
    "failed",
    "timed_out",
    "output_limited",
    "not_invoked",
    "outcome_unknown",
    "not_attempted",
    "invalid_record",
)
_INSPECTION_KEYS = {
    "schema_version",
    "run_id",
    "plan_fingerprint",
    "expected_attempts",
    "attempts",
    "all_results_retained",
    "model_identity_verified",
    "network_isolation_verified",
    "descendant_containment_verified",
    "hard_memory_limit_enforced",
    "clinical_qualification",
}
_ATTEMPT_KEYS = {"attempt_id", "disposition", "execution_observed", "result_sha256"}
_FALSE_FLAGS = (
    "model_identity_verified",
    "network_isolation_verified",
    "descendant_containment_verified",
    "hard_memory_limit_enforced",
)
_ID = re.compile(r"[a-z][a-z0-9-]{0,63}")
_DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
_ERROR = "invalid document run inspection receipt"


class RunSummaryRow(TypedDict):
    run_id: str
    plan_fingerprint: str
    expected_attempts: int
    retained_result_count: int
    all_results_retained: bool
    disposition_counts: dict[str, int]


class DocumentRunSummary(TypedDict):
    schema_version: Literal["document-run-summary-1.0"]
    run_count: int
    run_ids: list[str]
    total_expected_attempts: int
    retained_result_count: int
    all_results_retained: bool
    disposition_counts: dict[str, int]
    execution_observed_counts: dict[str, int]
    per_run: list[RunSummaryRow]
    model_identity_verified: Literal[False]
    network_isolation_verified: Literal[False]
    descendant_containment_verified: Literal[False]
    hard_memory_limit_enforced: Literal[False]
    clinical_qualification: Literal["none"]
    summary_fingerprint: str


def _exact_object(value: object, keys: set[str], context: str) -> JsonObject:
    row = require_object(value, context=context)
    if type(value) is not dict or any(type(key) is not str for key in row) or set(row) != keys:
        raise ValueError(_ERROR)
    return row


def _match(value: object, pattern: re.Pattern[str]) -> str:
    if type(value) is not str or pattern.fullmatch(value) is None:
        raise ValueError(_ERROR)
    return value


def _validate_attempt(raw: object, seen_ids: set[str]) -> tuple[str, bool | None, str | None]:
    row = _exact_object(raw, _ATTEMPT_KEYS, "attempt disposition")
    attempt_id = _match(row["attempt_id"], _ID)
    if attempt_id in seen_ids:
        raise ValueError(_ERROR)
    seen_ids.add(attempt_id)

    disposition = row["disposition"]
    if type(disposition) is not str or disposition not in DISPOSITIONS:
        raise ValueError(_ERROR)

    executed = row["execution_observed"]
    if disposition == "captured" and executed is not True:
        raise ValueError(_ERROR)
    if disposition in {"not_invoked", "not_attempted"} and executed is not False:
        raise ValueError(_ERROR)
    if disposition in {"outcome_unknown", "invalid_record"} and executed is not None:
        raise ValueError(_ERROR)
    if disposition in {"failed", "timed_out", "output_limited"} and type(executed) is not bool:
        raise ValueError(_ERROR)
    typed_executed: bool | None = executed if type(executed) is bool else None

    result_sha = row["result_sha256"]
    if result_sha is not None:
        result_sha_str: str | None = _match(result_sha, _DIGEST)
    else:
        result_sha_str = None
    if disposition == "captured" and result_sha_str is None:
        raise ValueError(_ERROR)
    if disposition == "not_attempted" and result_sha_str is not None:
        raise ValueError(_ERROR)

    return disposition, typed_executed, result_sha_str


def _validate_inspection(raw: object, seen_runs: set[str]) -> tuple[RunSummaryRow, dict[str, int]]:
    row = _exact_object(raw, _INSPECTION_KEYS, "document run inspection")
    if (
        row["schema_version"] != "document-run-inspection-1.0"
        or row["clinical_qualification"] != "none"
        or any(row[flag] is not False for flag in _FALSE_FLAGS)
    ):
        raise ValueError(_ERROR)

    run_id = _match(row["run_id"], _ID)
    if run_id in seen_runs:
        raise ValueError(_ERROR)
    seen_runs.add(run_id)

    plan_fingerprint = _match(row["plan_fingerprint"], _DIGEST)
    expected_attempts = row["expected_attempts"]
    if type(expected_attempts) is not int or not 1 <= expected_attempts <= MAX_ATTEMPTS:
        raise ValueError(_ERROR)

    raw_attempts = row["attempts"]
    if not is_array(raw_attempts) or type(raw_attempts) is not list:
        raise ValueError(_ERROR)
    if len(raw_attempts) != expected_attempts:
        raise ValueError(_ERROR)

    disposition_counts = dict.fromkeys(DISPOSITIONS, 0)
    exec_counts = {"true": 0, "false": 0, "unknown": 0}
    seen_attempts: set[str] = set()
    retained_count = 0
    for raw_attempt in raw_attempts:
        disposition, executed, result_sha = _validate_attempt(raw_attempt, seen_attempts)
        disposition_counts[disposition] += 1
        if executed is True:
            exec_counts["true"] += 1
        elif executed is False:
            exec_counts["false"] += 1
        else:
            exec_counts["unknown"] += 1
        if result_sha is not None:
            retained_count += 1

    all_retained = retained_count == expected_attempts
    if row["all_results_retained"] is not all_retained:
        raise ValueError(_ERROR)

    summary_row: RunSummaryRow = {
        "run_id": run_id,
        "plan_fingerprint": plan_fingerprint,
        "expected_attempts": expected_attempts,
        "retained_result_count": retained_count,
        "all_results_retained": all_retained,
        "disposition_counts": disposition_counts,
    }
    return summary_row, exec_counts


def summarise_document_runs(inspections: object) -> DocumentRunSummary:
    """Validate and aggregate `document-run-inspection-1.0` receipts without mutation.

    Output is permutation-invariant across run order and attempt order within a run,
    preserves all eight disposition denominators, and never promotes unverified
    isolation, model-identity, memory-limit, or clinical qualification flags.
    """
    try:
        if (
            not is_array(inspections)
            or type(inspections) is not list
            or not 1 <= len(inspections) <= MAX_RUNS
        ):
            raise ValueError(_ERROR)

        seen_runs: set[str] = set()
        per_run: list[RunSummaryRow] = []
        total_dispositions = dict.fromkeys(DISPOSITIONS, 0)
        total_exec = {"true": 0, "false": 0, "unknown": 0}
        total_expected = 0
        total_retained = 0

        for raw in inspections:
            row, exec_counts = _validate_inspection(raw, seen_runs)
            per_run.append(row)
            total_expected += row["expected_attempts"]
            total_retained += row["retained_result_count"]
            for key in DISPOSITIONS:
                total_dispositions[key] += row["disposition_counts"][key]
            for key in ("true", "false", "unknown"):
                total_exec[key] += exec_counts[key]

        per_run.sort(key=lambda item: item["run_id"])
        unsigned: dict[str, object] = {
            "schema_version": "document-run-summary-1.0",
            "run_count": len(per_run),
            "run_ids": [item["run_id"] for item in per_run],
            "total_expected_attempts": total_expected,
            "retained_result_count": total_retained,
            "all_results_retained": all(item["all_results_retained"] for item in per_run),
            "disposition_counts": total_dispositions,
            "execution_observed_counts": total_exec,
            "per_run": per_run,
            "model_identity_verified": False,
            "network_isolation_verified": False,
            "descendant_containment_verified": False,
            "hard_memory_limit_enforced": False,
            "clinical_qualification": "none",
        }
        digest = fingerprint(unsigned)
        return {
            "schema_version": "document-run-summary-1.0",
            "run_count": len(per_run),
            "run_ids": [item["run_id"] for item in per_run],
            "total_expected_attempts": total_expected,
            "retained_result_count": total_retained,
            "all_results_retained": all(item["all_results_retained"] for item in per_run),
            "disposition_counts": total_dispositions,
            "execution_observed_counts": total_exec,
            "per_run": per_run,
            "model_identity_verified": False,
            "network_isolation_verified": False,
            "descendant_containment_verified": False,
            "hard_memory_limit_enforced": False,
            "clinical_qualification": "none",
            "summary_fingerprint": digest,
        }
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
