"""Authored rows discriminate grouping, integrity and source/reference separation."""

from __future__ import annotations

import csv
import io
import json
import runpy
import sys
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools import temporal_dataset_admission as admission

TEMPLATE_FIELDS = [
    "Forward Past Template",
    "Backward Past Template",
    "Occurrence Past",
    "Forward Future Template",
    "Backward Future Template",
    "Occurrence Future",
    "Duration",
    "Spread I",
    "Spread II",
    "Duration Template",
]
ROW_FIELDS = ["", "Premise", "Hypothesis", "Label", "Time Diff", "Type", "Prem Fixed", "Temp Type"]


def _csv(fields: list[str], rows: list[list[str]]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(fields)
    writer.writerows(rows)
    return stream.getvalue().encode()


def _row(family: int, index: int = 0, label: str = "Entailment") -> list[str]:
    return [
        str(index),
        f"Event {family} occurred on Monday.",
        f"Event {family} occurred before Tuesday.",
        label,
        "0.1",
        "SINGLE_day",
        "True",
        "Forward Past",
    ]


def _payloads() -> dict[str, bytes]:
    templates = [
        [
            f"Event {i} occurred",
            f"event {i} occurred",
            "day",
            f"Event {i} will occur",
            f"event {i} will occur",
            "day",
            "point",
            "",
            "",
            "",
        ]
        for i in range(70)
    ]
    return {
        "templates.csv": _csv(TEMPLATE_FIELDS, templates),
        "cs1_train.csv": _csv(ROW_FIELDS, [_row(0), _row(1, 1)]),
        "cs1_test.csv": _csv(ROW_FIELDS, [_row(20)]),
    }


def _prepare(
    tmp_path: Path, payloads: dict[str, bytes], limit: int = 1
) -> admission.TemporalNliSlice:
    for name, payload in payloads.items():
        (tmp_path / name).write_bytes(payload)
    return admission.prepare_temporal_nli_ordering(
        tmp_path,
        expected_sha256={name: sha256(value).hexdigest() for name, value in payloads.items()},
        family_limit=limit,
    )


def test_complete_training_families_and_reference_separation(tmp_path: Path) -> None:
    data = _payloads()
    data["cs1_train.csv"] = _csv(ROW_FIELDS, [_row(0), _row(1, 1), _row(0, 2)])
    result = _prepare(tmp_path, data)
    assert result.receipt["source_row_counts"] == {"train": 3, "test": 1}
    assert result.receipt["selected_row_count"] == 2
    assert result.receipt["selected_family_count"] == 1
    assert result.receipt["duplicate_input_rows"] == {"train": 1, "test": 0}
    assert result.receipt["structural_development_slice_admitted"] is True
    assert len(result.producer_records) == len(result.scorer_records) == 2
    assert all(set(row) == {"record_id", "input"} for row in result.producer_records)
    assert {row["record_id"] for row in result.producer_records} == {
        row["record_id"] for row in result.scorer_records
    }
    assert len({row["family_id"] for row in result.scorer_records}) == 1
    rendered = json.dumps(result.producer_records)
    for hidden in ("Entailment", "family_id", "Time Diff", "Temp Type", "partition", "SINGLE_day"):
        assert hidden not in rendered
    assert result.receipt["clinical_qualification"] is False
    assert result.receipt["recipient_availability_labels"] is False


def test_reference_change_does_not_change_predictor_identity(tmp_path: Path) -> None:
    original = _prepare(tmp_path, _payloads())
    changed = _payloads()
    changed["cs1_train.csv"] = _csv(ROW_FIELDS, [_row(0, label="Contradiction"), _row(1, 1)])
    second = _prepare(tmp_path, changed)
    assert original.producer_records == second.producer_records
    assert original.scorer_records != second.scorer_records


def test_family_and_source_overlap_hold_every_row(tmp_path: Path) -> None:
    data = _payloads()
    data["cs1_test.csv"] = _csv(ROW_FIELDS, [_row(0)])
    result = _prepare(tmp_path, data)
    assert result.receipt["cross_partition_family_count"] == 1
    assert result.receipt["cross_partition_source_count"] == 1
    assert result.receipt["cross_partition_input_count"] == 1
    assert result.receipt["wrong_partition_row_count"] == 1
    assert result.receipt["structural_development_slice_admitted"] is False
    assert result.producer_records == result.scorer_records == []


def test_shared_premise_is_detected_with_different_hypothesis(tmp_path: Path) -> None:
    data = _payloads()
    test = _row(0)
    test[2] = "Event 0 occurred before Friday."
    data["cs1_test.csv"] = _csv(ROW_FIELDS, [test])
    result = _prepare(tmp_path, data)
    assert result.receipt["cross_partition_source_count"] == 1
    assert result.receipt["cross_partition_input_count"] == 0


@pytest.mark.parametrize("mode", ["missing", "ambiguous", "different_pair"])
def test_unresolved_template_mapping_is_retained_and_held(tmp_path: Path, mode: str) -> None:
    data = _payloads()
    row = _row(0)
    if mode == "missing":
        row[1] = "Unregistered event occurred."
    elif mode == "different_pair":
        row[2] = _row(1)[2]
    else:
        data["templates.csv"] = data["templates.csv"].replace(
            b"Event 1 occurred", b"Event 0 occurred"
        )
    data["cs1_train.csv"] = _csv(ROW_FIELDS, [row])
    result = _prepare(tmp_path, data)
    assert result.receipt["unresolved_template_rows"] == {"train": 1, "test": 0}
    assert result.receipt["structural_development_slice_admitted"] is False
    assert result.receipt["source_row_counts"] == {"train": 1, "test": 1}


def test_identical_inputs_with_conflicting_labels_hold_admission(tmp_path: Path) -> None:
    data = _payloads()
    data["cs1_train.csv"] = _csv(ROW_FIELDS, [_row(0), _row(0, 1, "Contradiction")])
    result = _prepare(tmp_path, data)
    assert result.receipt["conflicting_reference_input_count"] == 1
    assert result.receipt["structural_development_slice_admitted"] is False


def test_backward_and_future_templates_keep_same_family(tmp_path: Path) -> None:
    data = _payloads()
    backward = _row(0, 1)
    backward[1:3] = ["On Monday, event 0 occurred.", "Before Tuesday, event 0 occurred."]
    backward[7] = "Backward Past"
    future = _row(0, 2)
    future[1:3] = ["Event 0 will occur on Monday.", "Event 0 will occur before Tuesday."]
    future[7] = "Forward Future"
    data["cs1_train.csv"] = _csv(ROW_FIELDS, [_row(0), backward, future])
    result = _prepare(tmp_path, data)
    assert result.receipt["selected_row_count"] == 3
    assert result.receipt["selected_family_count"] == 1


@pytest.mark.parametrize(
    ("column", "value"), [(3, "unknown"), (4, "nan"), (4, "-0.5"), (6, "false"), (7, ""), (0, "-1")]
)
def test_malformed_row_rejects_complete_source(tmp_path: Path, column: int, value: str) -> None:
    data = _payloads()
    row = _row(0)
    row[column] = value
    data["cs1_train.csv"] = _csv(ROW_FIELDS, [row])
    with pytest.raises(ValueError, match="invalid temporal NLI row"):
        _prepare(tmp_path, data)


def test_source_digest_mismatch_rejects_before_admission(tmp_path: Path) -> None:
    data = _payloads()
    for name, payload in data.items():
        (tmp_path / name).write_bytes(payload)
    with pytest.raises(ValueError, match="source SHA-256 mismatch"):
        admission.prepare_temporal_nli_ordering(
            tmp_path, expected_sha256=dict.fromkeys(data, "0" * 64)
        )


@pytest.mark.parametrize("payload", [b"", b"\xff", b"unexpected,columns\n1,2\n", b'"unterminated'])
def test_bad_csv_never_creates_slice(tmp_path: Path, payload: bytes) -> None:
    data = _payloads()
    data["cs1_train.csv"] = payload
    with pytest.raises(ValueError, match="temporal NLI"):
        _prepare(tmp_path, data)


@given(suffix=st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1, max_size=30))
def test_unregistered_templates_cannot_be_silently_grouped(suffix: str) -> None:
    assert (
        admission.template_family(
            f"Unknown {suffix} occurred.",
            f"Unknown {suffix} occurred.",
            "Forward Past",
            [{"Forward Past Template": "Registered event"}],
        )
        is None
    )


@pytest.mark.parametrize("limit", [0, -1, 257, True])
def test_invalid_family_limit_rejected(tmp_path: Path, limit: int) -> None:
    with pytest.raises(ValueError, match="invalid family limit"):
        _prepare(tmp_path, _payloads(), limit)


@pytest.mark.parametrize("mode", ["missing", "extra", "invalid_digest"])
def test_source_inventory_must_be_exact(tmp_path: Path, mode: str) -> None:
    hashes = dict.fromkeys(_payloads(), "0" * 64)
    if mode == "missing":
        hashes.pop("cs1_test.csv")
    elif mode == "extra":
        hashes["unregistered.csv"] = "0" * 64
    else:
        hashes["templates.csv"] = "not-a-frozen-digest"
    with pytest.raises(ValueError, match="source digest"):
        admission.prepare_temporal_nli_ordering(tmp_path, expected_sha256=hashes)


def test_repo_symlink_cannot_smuggle_corpus_into_version_control(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    data = _payloads()
    for name, payload in data.items():
        target = repo / name
        target.write_bytes(payload)
        (tmp_path / name).symlink_to(target)
    monkeypatch.setattr(admission, "_ROOT", repo)
    with pytest.raises(ValueError, match="outside the repository"):
        admission.prepare_temporal_nli_ordering(
            tmp_path,
            expected_sha256={name: sha256(payload).hexdigest() for name, payload in data.items()},
        )


def test_source_byte_budget_rejects_before_parsing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(admission, "MAX_SOURCE_BYTES", 16)
    with pytest.raises(ValueError, match="source size outside bounds"):
        _prepare(tmp_path, _payloads())


@pytest.mark.parametrize("mode", ["empty", "shape", "rows", "field_length"])
def test_csv_budgets_and_empty_sources_are_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    data = _payloads()
    rows = [_row(0)]
    if mode == "empty":
        rows = []
    elif mode == "shape":
        rows[0].pop()
    elif mode == "rows":
        rows.append(_row(1, 1))
        monkeypatch.setattr(admission, "MAX_SOURCE_ROWS", 1)
    else:
        rows[0][1] = "x" * 4097
    data["cs1_train.csv"] = _csv(ROW_FIELDS, rows)
    with pytest.raises(ValueError, match="temporal NLI CSV"):
        _prepare(tmp_path, data)


def test_missing_publisher_template_inventory_rejects(tmp_path: Path) -> None:
    data = _payloads()
    data["templates.csv"] = _csv(TEMPLATE_FIELDS, [["event"] * len(TEMPLATE_FIELDS)])
    with pytest.raises(ValueError, match="omits published test families"):
        _prepare(tmp_path, data)


def test_duplicate_source_index_rejects(tmp_path: Path) -> None:
    data = _payloads()
    data["cs1_train.csv"] = _csv(ROW_FIELDS, [_row(0), _row(1)])
    with pytest.raises(ValueError, match="duplicate temporal NLI row identity"):
        _prepare(tmp_path, data)


def test_non_numeric_time_difference_rejects(tmp_path: Path) -> None:
    data = _payloads()
    row = _row(0)
    row[4] = "unrecorded"
    data["cs1_train.csv"] = _csv(ROW_FIELDS, [row])
    with pytest.raises(ValueError, match="invalid temporal NLI row"):
        _prepare(tmp_path, data)


def test_opaque_audit_retains_held_rows_and_cannot_mutate_receipt(tmp_path: Path) -> None:
    data = _payloads()
    row = _row(0)
    row[1] = "Unknown source"
    data["cs1_train.csv"] = _csv(ROW_FIELDS, [row])
    result = _prepare(tmp_path, data)
    assert len(result.audit_records) == 2
    assert result.audit_records[0]["family_id"] is None
    assert result.audit_records[0]["template_resolved"] is False
    assert "Unknown source" not in json.dumps(result.audit_records)
    summary = result.receipt
    summary["structural_development_slice_admitted"] = True
    audit = result.audit_records
    audit[0]["family_id"] = "forged"
    assert result.receipt["structural_development_slice_admitted"] is False
    assert result.audit_records[0]["family_id"] is None


def test_missing_role_text_does_not_match_every_row() -> None:
    assert admission.template_family("A.", "A.", "Forward Past", [{}]) is None


def test_audit_runner_rejects_declared_repository_directory_with_external_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Per-file checks must not permit later raw writes under the declared repo."""
    actual_repo = Path(__file__).resolve().parents[1]
    fake_repo = tmp_path / "repository"
    source = fake_repo / "declared-source"
    external = tmp_path / "external"
    source.mkdir(parents=True)
    external.mkdir()
    data = _payloads()
    for name, payload in data.items():
        target = external / name
        target.write_bytes(payload)
        (source / name).symlink_to(target)
    recipe = fake_repo / "evaluation/results/audit/audit-source.py"
    recipe.parent.mkdir(parents=True)
    recipe.write_bytes(
        (
            actual_repo / "evaluation/results/temporal-dataset-admission-20261220/audit-source.py"
        ).read_bytes()
    )
    acquisition = tmp_path / "synthetic-acquisition.json"
    acquisition.write_text(
        json.dumps(
            {
                "status": "verified",
                "repository": admission.REPOSITORY,
                "revision": admission.REVISION,
                "source_directory": str(source),
                "attempts": [
                    {
                        "local_filename": name,
                        "sha256": sha256(payload).hexdigest(),
                        "status": "verified",
                    }
                    for name, payload in data.items()
                ],
            }
        )
    )
    output = tmp_path / "audit-output"
    monkeypatch.chdir(actual_repo)
    monkeypatch.setattr(
        sys,
        "argv",
        [str(recipe), "--acquisition-receipt", str(acquisition), "--output-directory", str(output)],
    )
    with pytest.raises(SystemExit) as error:
        runpy.run_path(str(recipe), run_name="__main__")
    assert error.value.code == 2
    assert "source directory must remain outside the repository" in capsys.readouterr().err
    assert not output.exists()
    assert list(source.glob("derived-audit-*")) == []
