from __future__ import annotations

import copy

import pytest

from tools.document_run_summary import DISPOSITIONS, summarise_document_runs
from tools.evidence_core import fingerprint


def _sha(ch: str) -> str:
    return f"sha256:{ch * 64}"


def _attempt(
    attempt_id: str,
    disposition: str = "captured",
    execution_observed: bool | None = True,
    result_sha256: str | None = None,
) -> dict[str, object]:
    if result_sha256 is None and disposition in {
        "captured",
        "failed",
        "timed_out",
        "output_limited",
        "not_invoked",
    }:
        result_sha256 = _sha("a")
    return {
        "attempt_id": attempt_id,
        "disposition": disposition,
        "execution_observed": execution_observed,
        "result_sha256": result_sha256,
    }


def _inspection(
    run_id: str,
    attempts: list[dict[str, object]],
    *,
    plan_char: str = "1",
    all_results_retained: bool | None = None,
) -> dict[str, object]:
    retained = all(a["result_sha256"] is not None for a in attempts)
    return {
        "schema_version": "document-run-inspection-1.0",
        "run_id": run_id,
        "plan_fingerprint": _sha(plan_char),
        "expected_attempts": len(attempts),
        "attempts": attempts,
        "all_results_retained": retained if all_results_retained is None else all_results_retained,
        "model_identity_verified": False,
        "network_isolation_verified": False,
        "descendant_containment_verified": False,
        "hard_memory_limit_enforced": False,
        "clinical_qualification": "none",
    }


def test_summarise_mixed_batch_preserves_all_dispositions_and_flags() -> None:
    run_b = _inspection(
        "run-b",
        [
            _attempt("att-1", "captured", True, _sha("b")),
            _attempt("att-2", "timed_out", True, _sha("c")),
            _attempt("att-3", "output_limited", True, _sha("d")),
            _attempt("att-4", "failed", False, _sha("e")),
        ],
        plan_char="2",
    )
    run_a = _inspection(
        "run-a",
        [
            _attempt("att-5", "not_invoked", False, _sha("f")),
            _attempt("att-6", "outcome_unknown", None, None),
            _attempt("att-7", "not_attempted", False, None),
            _attempt("att-8", "invalid_record", None, None),
        ],
        plan_char="1",
    )
    raw = [run_b, run_a]
    snapshot = copy.deepcopy(raw)

    summary = summarise_document_runs(raw)

    assert raw == snapshot
    assert summary["schema_version"] == "document-run-summary-1.0"
    assert summary["run_count"] == 2
    assert summary["run_ids"] == ["run-a", "run-b"]
    assert summary["total_expected_attempts"] == 8
    assert summary["retained_result_count"] == 5
    assert summary["all_results_retained"] is False
    assert set(summary["disposition_counts"]) == set(DISPOSITIONS)
    assert all(summary["disposition_counts"][key] == 1 for key in DISPOSITIONS)
    assert summary["execution_observed_counts"] == {"true": 3, "false": 3, "unknown": 2}
    assert summary["model_identity_verified"] is False
    assert summary["network_isolation_verified"] is False
    assert summary["descendant_containment_verified"] is False
    assert summary["hard_memory_limit_enforced"] is False
    assert summary["clinical_qualification"] == "none"

    unsigned = {k: v for k, v in summary.items() if k != "summary_fingerprint"}
    assert summary["summary_fingerprint"] == fingerprint(unsigned)

    per_run = summary["per_run"]
    assert [row["run_id"] for row in per_run] == ["run-a", "run-b"]
    assert per_run[0]["all_results_retained"] is False
    assert per_run[0]["retained_result_count"] == 1
    assert per_run[1]["all_results_retained"] is True
    assert per_run[1]["retained_result_count"] == 4


def test_summarise_is_permutation_invariant_across_runs_and_attempts() -> None:
    att1 = _attempt("att-1", "captured", True, _sha("a"))
    att2 = _attempt("att-2", "failed", True, _sha("b"))
    run1 = _inspection("run-1", [att1, att2], plan_char="1")
    run2 = _inspection("run-2", [_attempt("att-3", "not_attempted", False, None)], plan_char="2")

    first = summarise_document_runs([run1, run2])
    second = summarise_document_runs([run2, _inspection("run-1", [att2, att1], plan_char="1")])

    assert first == second


def test_summarise_all_retained_run() -> None:
    run = _inspection("run-ok", [_attempt("att-1", "captured", True, _sha("9"))], plan_char="8")
    summary = summarise_document_runs([run])
    assert summary["all_results_retained"] is True
    assert summary["retained_result_count"] == 1
    assert summary["disposition_counts"]["captured"] == 1
    assert summary["disposition_counts"]["failed"] == 0


@pytest.mark.parametrize(
    "bad_input",
    [
        [],
        "not-a-list",
        [_inspection("run-1", [_attempt("att-1")]), _inspection("run-1", [_attempt("att-2")])],
    ],
)
def test_rejects_empty_nonlist_and_duplicate_run_id(bad_input: object) -> None:
    with pytest.raises(ValueError):
        summarise_document_runs(bad_input)


def test_rejects_tampered_flags_schema_and_inconsistencies() -> None:
    base = _inspection("run-1", [_attempt("att-1", "captured", True, _sha("a"))])

    bad_schema = copy.deepcopy(base)
    bad_schema["schema_version"] = "document-run-inspection-0.9"
    with pytest.raises(ValueError):
        summarise_document_runs([bad_schema])

    bad_flag = copy.deepcopy(base)
    bad_flag["model_identity_verified"] = True
    with pytest.raises(ValueError):
        summarise_document_runs([bad_flag])

    bad_clinical = copy.deepcopy(base)
    bad_clinical["clinical_qualification"] = "pilot"
    with pytest.raises(ValueError):
        summarise_document_runs([bad_clinical])

    bad_retained = copy.deepcopy(base)
    bad_retained["all_results_retained"] = False
    with pytest.raises(ValueError):
        summarise_document_runs([bad_retained])

    bad_count = copy.deepcopy(base)
    bad_count["expected_attempts"] = 2
    with pytest.raises(ValueError):
        summarise_document_runs([bad_count])

    extra_key = copy.deepcopy(base)
    extra_key["extra"] = 1
    with pytest.raises(ValueError):
        summarise_document_runs([extra_key])

    bad_run_id = copy.deepcopy(base)
    bad_run_id["run_id"] = "Run_Bad"
    with pytest.raises(ValueError):
        summarise_document_runs([bad_run_id])

    bad_pin = copy.deepcopy(base)
    bad_pin["plan_fingerprint"] = "md5:1234"
    with pytest.raises(ValueError):
        summarise_document_runs([bad_pin])


def test_rejects_invalid_attempt_entries() -> None:
    # duplicate attempt_id within a run
    dup = _inspection("run-1", [_attempt("att-1"), _attempt("att-1")])
    with pytest.raises(ValueError):
        summarise_document_runs([dup])

    # captured with execution_observed False
    bad_cap_exec = _inspection("run-1", [_attempt("att-1", "captured", False, _sha("a"))])
    with pytest.raises(ValueError):
        summarise_document_runs([bad_cap_exec])

    # captured without result_sha256
    bad_cap_sha = _inspection(
        "run-1",
        [
            {
                "attempt_id": "att-1",
                "disposition": "captured",
                "execution_observed": True,
                "result_sha256": None,
            }
        ],
    )
    with pytest.raises(ValueError):
        summarise_document_runs([bad_cap_sha])

    # not_attempted with result_sha256
    bad_not_att = _inspection("run-1", [_attempt("att-1", "not_attempted", False, _sha("a"))])
    with pytest.raises(ValueError):
        summarise_document_runs([bad_not_att])

    # outcome_unknown with bool execution_observed
    bad_unknown = _inspection("run-1", [_attempt("att-1", "outcome_unknown", False, None)])
    with pytest.raises(ValueError):
        summarise_document_runs([bad_unknown])

    # unknown disposition
    bad_disp = _inspection("run-1", [_attempt("att-1", "skipped", False, None)])
    with pytest.raises(ValueError):
        summarise_document_runs([bad_disp])

    # invalid attempt_id
    bad_att_id = _inspection("run-1", [_attempt("BAD", "captured", True, _sha("a"))])
    with pytest.raises(ValueError):
        summarise_document_runs([bad_att_id])

    # invalid result_sha256 format
    bad_sha = _inspection("run-1", [_attempt("att-1", "captured", True, "sha256:short")])
    with pytest.raises(ValueError):
        summarise_document_runs([bad_sha])

    # empty attempts
    empty_atts = _inspection("run-1", [])
    with pytest.raises(ValueError):
        summarise_document_runs([empty_atts])

    # non-dict attempt
    non_dict_att = _inspection("run-1", [_attempt("att-1")])
    non_dict_att["attempts"] = ["bad"]
    with pytest.raises(ValueError):
        summarise_document_runs([non_dict_att])

    # non-list attempts
    non_list_att = _inspection("run-1", [_attempt("att-1")])
    non_list_att["attempts"] = "bad"
    with pytest.raises(ValueError):
        summarise_document_runs([non_list_att])

    # not_invoked with execution_observed True
    bad_not_invoked = _inspection("run-1", [_attempt("att-1", "not_invoked", True, _sha("a"))])
    with pytest.raises(ValueError):
        summarise_document_runs([bad_not_invoked])

    # failed with execution_observed None
    bad_failed_exec = _inspection("run-1", [_attempt("att-1", "failed", None, _sha("a"))])
    with pytest.raises(ValueError):
        summarise_document_runs([bad_failed_exec])

    # attempt extra key
    att = _attempt("att-1")
    att["extra"] = "nope"
    with pytest.raises(ValueError):
        summarise_document_runs([_inspection("run-1", [att])])
