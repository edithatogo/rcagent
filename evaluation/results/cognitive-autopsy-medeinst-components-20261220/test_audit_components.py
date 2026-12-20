"""Synthetic tests for a text-free MedEinst exact-input family inventory."""

from __future__ import annotations

import importlib.util
import json
from hashlib import sha256
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("audit_medeinst_components.py")
SPEC = importlib.util.spec_from_file_location("audit_medeinst_components", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


def test_transitive_shared_input_families_and_singletons() -> None:
    links = [
        ("family-a", "input-1", "label-a"),
        ("family-b", "input-1", "label-a"),
        ("family-b", "input-2", "label-b"),
        ("family-c", "input-2", "label-b"),
        ("family-d", "input-3", "label-c"),
    ]
    rows, summary = AUDIT.family_components(links)
    assert summary["declared_families"] == 4
    assert summary["exact_input_components"] == 2
    assert summary["cross_family_input_groups"] == 2
    assert summary["families_in_shared_input_components"] == 3
    by_family = {row["family_id"]: row for row in rows}
    assert by_family["family-a"]["component_id"] == by_family["family-c"]["component_id"]
    assert by_family["family-d"]["component_id"] != by_family["family-a"]["component_id"]
    assert AUDIT.family_components(list(reversed(links))) == (rows, summary)


def test_conflicts_stay_in_inventory_without_becoming_truth_or_exclusions() -> None:
    rows, summary = AUDIT.family_components([
        ("family-a", "shared", "label-a"),
        ("family-a", "shared", "label-b"),
        ("family-b", "shared", "label-c"),
        ("family-c", "distinct", "label-d"),
    ])
    assert summary["input_groups_with_conflicting_reference_digests"] == 1
    assert summary["cross_family_conflicting_input_groups"] == 1
    assert summary["within_family_conflicting_input_groups"] == 1
    assert summary["records_retained"] == 4
    assert summary["automatic_exclusions"] == 0
    assert sum(row["has_conflicting_input_reference"] for row in rows) == 2


def test_shared_node_budget_rejects_before_recursive_query() -> None:
    with pytest.raises(ValueError, match="shared family budget"):
        AUDIT.family_components([(f"family-{i}", "same", "label") for i in range(513)])


def source_fixture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    rows = [
        {"case_id": family, "case_type": kind, "age": 42, "sex": "F",
         "narrative": narrative, "ground_truth": label}
        for family, kind, narrative, label in [
            ("one", "control", "shared synthetic input", "label-a"),
            ("one", "trap", "different synthetic input", "label-b"),
            ("two", "control", "shared synthetic input", "label-c"),
            ("two", "trap", "another synthetic input", "label-d"),
        ]
    ]
    payload = b"".join((json.dumps(row) + "\n").encode() for row in rows)
    source = tmp_path / "train.jsonl"
    source.write_bytes(payload)
    monkeypatch.setattr(AUDIT, "EXPECTED_BYTES", len(payload))
    monkeypatch.setattr(AUDIT, "EXPECTED_SHA256", sha256(payload).hexdigest())
    return source


def test_complete_audit_uses_existing_validation_and_emits_no_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = source_fixture(tmp_path, monkeypatch)
    before = source.read_bytes()
    output = tmp_path / "inventory"
    result = AUDIT.audit(source, output)
    inventory = (output / "families.jsonl").read_bytes()
    assert result["source_rows"] == result["records_retained"] == 4
    assert result["declared_families"] == 2
    assert result["exact_input_components"] == 1
    assert result["inventory_rows"] == 2
    assert result["inventory_sha256"] == sha256(inventory).hexdigest()
    assert result["model_executed"] is result["collection_admitted"] is False
    assert result["split_independence_established"] is False
    assert source.read_bytes() == before
    for forbidden in (b"shared synthetic input", b"label-a", b'"one"', b'"two"'):
        assert forbidden not in inventory
    with pytest.raises(FileExistsError):
        AUDIT.audit(source, output)


def test_changed_source_rejects_without_writing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = source_fixture(tmp_path, monkeypatch)
    source.write_bytes(source.read_bytes().replace(b"label-a", b"label-z"))
    with pytest.raises(ValueError, match="pinned source"):
        AUDIT.audit(source, tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_output_cannot_be_published_inside_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = source_fixture(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="outside the repository"):
        AUDIT.audit(source, AUDIT.REPOSITORY_ROOT / "forbidden-inventory")


def test_direct_entry_writes_same_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    source = source_fixture(tmp_path, monkeypatch)
    output = tmp_path / "cli"
    AUDIT.main([str(source), str(output)])
    printed = json.loads(capsys.readouterr().out)
    assert printed == json.loads((output / "receipt.json").read_text())
