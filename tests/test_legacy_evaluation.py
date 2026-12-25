from __future__ import annotations

import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools import legacy_evaluation as legacy
from tools.json_shapes import object_rows, require_object


def csv_bytes(rows: list[dict[str, str]]) -> bytes:
    target = io.StringIO(newline="")
    writer = csv.writer(target)
    writer.writerow(legacy.FIELDS)
    writer.writerows([row[field] for field in legacy.FIELDS] for row in rows)
    return target.getvalue().encode()


def row() -> dict[str, str]:
    return {
        "condition": "H1",
        "relative_path": "nz-01\\run-1\\raw-transcript.md",
        "bytes": "17",
        "status": "error",
        "error_marker": "True",
        "missing_fields": "case_id;model_id",
        "admission_decision": "not-admitted",
    }


def test_complete_denominator_preserves_missing_sources_and_human_identity() -> None:
    slots = legacy.expected_slots()
    assert len(slots) == len(set(slots)) == 225
    assert Counter(key.split("/")[0] for key in slots) == {
        **{f"H{i}": 27 for i in range(8)},
        "H8": 9,
    }
    assert sum("/au-" in key for key in slots) == 50
    assert all(key.endswith("run-1") for key in slots if key.startswith("H8/"))
    assert not any("H8P" in key or "case-01" in key for key in slots)


def test_current_inventory_retains_missingness_and_template_nonadmission() -> None:
    inventory = legacy.reconcile()
    assert inventory == legacy.reconcile()
    records = object_rows(inventory["historical_records"])
    assert len(records) == 55
    assert sum(item["canonical_slot"] is not None for item in records) == 54
    assert inventory["unmatched_record_numbers"] == [8]
    assert inventory["admitted_observations"] == 0
    assert inventory["study_unlocked"] is False
    assert all(item["admitted"] is False for item in records)
    assert all(item["execution"] == "unverified" for item in object_rows(inventory["slots"]))
    present = [
        item
        for item in records
        if require_object(item["current_raw"], context="raw")["availability"] == "present"
    ]
    assert len(present) == 1
    assert present[0]["canonical_slot"] is None
    assert present[0]["reported_size_matches_current"] is True
    files = object_rows(inventory["current_result_files"])
    assert len(files) == 28
    assert sum(item["bytes"] == 0 for item in files) == 24
    assert sum(item["bytes"] != 0 for item in files) == 4


def test_csv_is_lossless_and_keeps_reported_failure() -> None:
    rows = legacy.read_legacy_rows((legacy.ROOT / legacy.CSV_PATH).read_bytes())
    assert legacy.read_legacy_rows(csv_bytes(rows)) == rows
    assert sum(item["status"] == "error" for item in rows) == 1
    assert rows[28]["error_marker"] == "True"
    assert rows[6]["relative_path"].startswith("case-01\\")


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("condition", "H8P", "identity"),
        ("relative_path", "../private/raw-transcript.md", "identity"),
        ("relative_path", "C:\\private\\run-1\\raw-transcript.md", "identity"),
        ("relative_path", "nz-01\\run-0\\raw-transcript.md", "identity"),
        ("bytes", "-1", "bytes"),
        ("bytes", "1.0", "bytes"),
        ("bytes", "1" * 11, "bytes"),
        ("status", "completed", "claims"),
        ("error_marker", "False", "claims"),
        ("missing_fields", "", "claims"),
        ("missing_fields", "case_id;case_id", "claims"),
        ("missing_fields", "unknown", "claims"),
        ("admission_decision", "admitted", "claims"),
    ],
)
def test_csv_rejects_unsafe_or_promoted_records(field: str, value: str, error: str) -> None:
    record = row()
    record[field] = value
    with pytest.raises(ValueError, match=f"legacy_csv_{error}"):
        legacy.read_legacy_rows(csv_bytes([record]))


@pytest.mark.parametrize(
    ("data", "error"),
    [
        (b"", "legacy_csv_size"),
        (b"x" * (legacy.MAX_BYTES + 1), "legacy_csv_size"),
        (b"\xff", "invalid_legacy_csv"),
        (b"\n", "legacy_csv_header"),
        (b"wrong,header\n", "legacy_csv_header"),
    ],
)
def test_invalid_csv_bytes(data: bytes, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        legacy.read_legacy_rows(data)


def test_csv_rejects_duplicate_and_partial_rows() -> None:
    with pytest.raises(ValueError, match="duplicate_legacy_record"):
        legacy.read_legacy_rows(csv_bytes([row(), row()]))
    header = ",".join(legacy.FIELDS).encode() + b"\n"
    with pytest.raises(ValueError, match="legacy_csv_shape_or_limit"):
        legacy.read_legacy_rows(header + b"H0,only-two\n")
    with pytest.raises(ValueError, match="invalid_legacy_csv"):
        legacy.read_legacy_rows(header + b'"unclosed')


@given(st.permutations(legacy.CASES))
def test_csv_row_order_cannot_change_identities(cases: list[str]) -> None:
    rows = [{**row(), "relative_path": f"{case}\\run-1\\raw-transcript.md"} for case in cases]
    assert legacy.read_legacy_rows(csv_bytes(rows)) == rows


def test_file_inventory_records_missing_empty_and_actual_bytes(tmp_path: Path) -> None:
    assert legacy.describe_file(tmp_path, "missing.md") == {
        "path": "missing.md",
        "availability": "missing",
    }
    path = tmp_path / "fixture.md"
    for data in (b"", b"synthetic fixture"):
        path.write_bytes(data)
        description = legacy.describe_file(tmp_path, path.name)
        assert description["bytes"] == len(data)
        assert description["sha256"] == hashlib.sha256(data).hexdigest()
        assert "content" not in description
    with pytest.raises(ValueError, match="non_regular_inventory_path"):
        legacy.describe_file(tmp_path.parent, tmp_path.name)


@pytest.mark.parametrize("path", ["../x", "a/../x", "/tmp/x", "a\\x", "a//x", ".", "a/./x"])
def test_inventory_rejects_noncanonical_paths(tmp_path: Path, path: str) -> None:
    with pytest.raises(ValueError, match="invalid_inventory_path"):
        legacy.describe_file(tmp_path, path)


def test_design_drift_and_missing_scope_do_not_pass(tmp_path: Path) -> None:
    manifest = tmp_path / legacy.MANIFEST
    manifest.parent.mkdir(parents=True)
    manifest.write_text("changed design")
    with pytest.raises(ValueError, match="legacy_design_pin_mismatch"):
        legacy.reconcile(tmp_path)
    with pytest.raises(ValueError, match="invalid_inventory_directory"):
        legacy.source_inventory(tmp_path)


def test_cli_reports_success_and_failure_without_writes(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def result(root: Path) -> dict[str, object]:
        assert root == tmp_path
        return {"study_unlocked": False}

    monkeypatch.setattr(legacy, "reconcile", result)
    assert legacy.main(["--root", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out) == {"study_unlocked": False}

    def blocked(root: Path) -> dict[str, object]:
        raise ValueError("synthetic_failure")

    monkeypatch.setattr(legacy, "reconcile", blocked)
    assert legacy.main(["--root", str(tmp_path)]) == 1
    assert json.loads(capsys.readouterr().out)["study_unlocked"] is False
    assert not list(tmp_path.iterdir())


def make_scope(root: Path) -> None:
    for relative in legacy.SOURCE_ROOTS:
        (root / relative).mkdir(parents=True, exist_ok=True)


def test_missing_whole_condition_is_explicit(tmp_path: Path) -> None:
    make_scope(tmp_path)
    (tmp_path / "evaluation/results/H2-claude-code-opus").rmdir()
    with pytest.raises(ValueError, match="invalid_inventory_directory"):
        legacy.source_inventory(tmp_path)


@pytest.mark.parametrize(
    "limit",
    [
        len(legacy.SOURCE_ROOTS) + 3,
        len(legacy.SOURCE_ROOTS) + len(legacy.LEGACY_TRACKS) + len(legacy.CONDITION_TREES) + 3,
    ],
)
def test_empty_directories_and_root_discovery_share_the_limit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    limit: int,
) -> None:
    make_scope(tmp_path)
    for i in range(8):
        (tmp_path / "evaluation/analysis" / f"empty-{i}").mkdir()
    monkeypatch.setattr(legacy, "MAX_ENTRIES", limit)
    with pytest.raises(ValueError, match="inventory_entry_limit"):
        legacy.source_inventory(tmp_path)


def test_alternate_harness_remains_separate(tmp_path: Path) -> None:
    make_scope(tmp_path)
    alternate = tmp_path / "evaluation/results/H8P-panel-1"
    alternate.mkdir()
    (alternate / "template.md").write_text("synthetic template")
    inventory = legacy.source_inventory(tmp_path)
    item = next(
        entry
        for entry in inventory
        if entry["path"] == "evaluation/results/H8P-panel-1/template.md"
    )
    assert item["availability"] == "present"
    assert not any("H8P" in key for key in legacy.expected_slots())


def test_filesystem_error_is_redacted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
) -> None:
    def blocked(root: Path) -> dict[str, object]:
        raise PermissionError(13, "synthetic error", str(root / "private-file"))

    monkeypatch.setattr(legacy, "reconcile", blocked)
    assert legacy.main(["--root", str(tmp_path)]) == 1
    output = capsys.readouterr().out
    assert json.loads(output) == {
        "status": "blocked",
        "reason": "filesystem_error",
        "study_unlocked": False,
    }
    assert str(tmp_path) not in output
    assert "private-file" not in output


def test_mandatory_roots_and_unexpected_root_file_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_scope(tmp_path)
    monkeypatch.setattr(legacy, "MAX_ENTRIES", 0)
    with pytest.raises(ValueError, match="inventory_entry_limit"):
        legacy.source_inventory(tmp_path)
    monkeypatch.setattr(legacy, "MAX_ENTRIES", 2000)
    (tmp_path / "evaluation/results/H9").write_text("synthetic file, not a directory")
    with pytest.raises(ValueError, match="invalid_inventory_directory"):
        legacy.source_inventory(tmp_path)


def test_symlink_guards_precede_file_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def is_link(path: Path) -> bool:
        return path == tmp_path

    monkeypatch.setattr(Path, "is_symlink", is_link)
    with pytest.raises(ValueError, match="symlink_inventory_path"):
        legacy.describe_file(tmp_path, "unread.md")
    make_scope(tmp_path)
    with pytest.raises(ValueError, match="symlink_inventory_path"):
        legacy.source_inventory(tmp_path)


def test_csv_record_limit_retains_no_partial_success() -> None:
    records = [
        {**row(), "relative_path": f"synthetic-{i}\\run-1\\raw-transcript.md"}
        for i in range(501)
    ]
    with pytest.raises(ValueError, match="legacy_csv_shape_or_limit"):
        legacy.read_legacy_rows(csv_bytes(records))
