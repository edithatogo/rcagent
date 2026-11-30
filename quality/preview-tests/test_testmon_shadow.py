"""Synthetic receipt comparison tests; do not require the optional plugin."""

from pathlib import Path

import pytest

from quality.testmon_shadow import read_report, compare_reports


def report(path: Path, cases: str) -> Path:
    path.write_text(f'<testsuites><testsuite>{cases}</testsuite></testsuites>', encoding="utf-8")
    return path


def test_omitted_failure_is_visible(tmp_path: Path) -> None:
    a = '<testcase file="test_a.py" classname="test_a" name="test_a"/>'
    b = '<testcase file="test_a.py" classname="test_a" name="test_b"><failure/></testcase>'
    selected = read_report(report(tmp_path / "selected.xml", a))
    full = read_report(report(tmp_path / "full.xml", a + b))
    result = compare_reports(selected, full)
    assert result == {"selected": 1, "full": 2, "omitted_failures": 1, "outcome_mismatches": 0, "unexpected_selected": 0}


def test_mismatch_and_unexpected_selected_are_visible(tmp_path: Path) -> None:
    selected = read_report(report(tmp_path / "s.xml", '<testcase file="a.py" classname="a" name="a"/><testcase file="a.py" classname="a" name="b"/>'))
    full = read_report(report(tmp_path / "f.xml", '<testcase file="a.py" classname="a" name="a"><skipped/></testcase>'))
    result = compare_reports(selected, full)
    assert result["outcome_mismatches"] == result["unexpected_selected"] == 1


def test_duplicate_or_incomplete_identities_are_not_evidence(tmp_path: Path) -> None:
    for cases in ('<testcase classname="a" name="a"/>', '<testcase file="a.py" classname="a" name="a"/>' * 2):
        with pytest.raises(ValueError, match="identity"):
            read_report(report(tmp_path / "bad.xml", cases))
