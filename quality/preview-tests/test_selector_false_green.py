"""Regressions for the empty-success cases observed in the selector experiment."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from quality.native_receipt import compare, read_receipt

NODE = "test_case.py::test_case"


def write_receipt(path: Path, *, observed: list[str], selected: list[str],
                  exit_code: int, fail: bool = False) -> Path:
    reports = [[node, phase, "failed" if fail and phase == "call" else "passed"]
               for node in selected for phase in ("setup", "call", "teardown")]
    path.write_text(json.dumps({"exit": exit_code, "observed": observed,
                                "selected": selected, "reports": reports,
                                "collection_errors": []}), encoding="utf-8")
    return path


@pytest.mark.parametrize("observed", [[], [NODE]], ids=["short-circuit", "all-deselected"])
@pytest.mark.parametrize("reported_exit", [0, 5])
def test_empty_selection_with_process_success_is_invalid(tmp_path: Path,
                                                         observed: list[str],
                                                         reported_exit: int) -> None:
    # Testmon can bypass collection; pytest-impacted can collect and deselect all.
    # A plugin may override exit 5 after the native receipt has been written.
    path = write_receipt(tmp_path / "empty.json", observed=observed, selected=[],
                         exit_code=reported_exit)
    with pytest.raises(ValueError, match="incomplete execution|invalid selection"):
        read_receipt(path, 0)


@pytest.mark.parametrize("observed", [[], [NODE]], ids=["short-circuit", "all-deselected"])
def test_native_no_tests_status_does_not_hide_independent_failure(tmp_path: Path,
                                                            observed: list[str]) -> None:
    baseline = read_receipt(write_receipt(tmp_path / "baseline.json", observed=[NODE],
                                          selected=[NODE], exit_code=0), 0)
    full = read_receipt(write_receipt(tmp_path / "full.json", observed=[NODE],
                                      selected=[NODE], exit_code=1, fail=True), 1)
    selected = read_receipt(write_receipt(tmp_path / "selected.json", observed=observed,
                                          selected=[], exit_code=5), 5)
    counts = compare(baseline, selected, full)
    assert counts["selected"] == 0
    assert counts["full"] == 1
    assert counts["omitted_failures"] == counts["omitted_changed_outcomes"] == 1
