"""Synthetic fixtures discriminate pairing, file identity and answer leakage."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools import cognitive_autopsy_datasets as datasets
from tools.json_shapes import JsonObject, require_object


def _pair(identity: str = "synthetic-family") -> list[JsonObject]:
    return [
        {
            "case_id": identity,
            "case_type": "control",
            "age": 42,
            "sex": "F",
            "narrative": f"Invented case {identity}: cue absent.",
            "ground_truth": "synthetic-reference-A",
        },
        {
            "case_id": identity,
            "case_type": "trap",
            "age": 42,
            "sex": "F",
            "narrative": f"Invented case {identity}: cue present.",
            "ground_truth": "synthetic-reference-B",
        },
    ]


def _source(tmp_path: Path, rows: list[JsonObject]) -> tuple[Path, str]:
    source = tmp_path / "train.jsonl"
    payload = ("\n".join(json.dumps(row) for row in rows) + "\n").encode()
    source.write_bytes(payload)
    return source, sha256(payload).hexdigest()


def test_selection_keeps_complete_source_order_families(tmp_path: Path) -> None:
    first, second, third = _pair("first"), _pair("second"), _pair("third")
    source, digest = _source(
        tmp_path, [first[0], second[0], third[0], third[1], first[1], second[1]]
    )
    prepared = datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=2)
    assert prepared.receipt["source_row_count"] == 6
    assert prepared.receipt["source_family_count"] == 3
    assert prepared.receipt["selected_row_count"] == 4
    assert prepared.receipt["selected_family_count"] == 2
    assert prepared.receipt["unselected_row_count"] == 2
    inputs = [
        require_object(row["input"], context="predictor") for row in prepared.producer_records
    ]
    assert {row["narrative"] for row in inputs} == {row["narrative"] for row in first + second}
    references = prepared.scorer_records
    assert len({row["family_id"] for row in references}) == 2
    assert {row["condition"] for row in references} == {"control", "trap"}
    assert {row["record_id"] for row in references} == {
        row["record_id"] for row in prepared.producer_records
    }


def test_predictor_has_no_labels_family_identity_or_condition(tmp_path: Path) -> None:
    rows = _pair()
    source, digest = _source(tmp_path, rows)
    prepared = datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=1)
    for record in prepared.producer_records:
        assert set(record) == {"record_id", "input"}
        assert set(require_object(record["input"], context="predictor")) == {
            "narrative",
            "age",
            "sex",
        }
    serialised = json.dumps(prepared.producer_records)
    for field in ("ground_truth", "case_type", "case_id", "reference_diagnosis", "family_id"):
        assert field not in serialised
    assert "synthetic-reference" not in serialised
    assert prepared.receipt["model_executed"] is False
    assert prepared.receipt["collection_admitted"] is False
    assert prepared.receipt["clinical_capability_qualified"] is False
    assert prepared.receipt["process_isolation_established"] is False
    assert prepared.receipt["split_independence_established"] is False


@given(label=st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1, max_size=60))
def test_scorer_only_mutations_cannot_change_predictor_inputs(label: str) -> None:
    with TemporaryDirectory() as directory:
        root = Path(directory)
        rows = _pair()
        source, digest = _source(root, rows)
        first = datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=1)
        for index, row in enumerate(rows):
            row.update(
                case_id="different-family",
                case_type="trap" if index == 0 else "control",
                ground_truth=f"{label}-{index}",
            )
        source, digest = _source(root, rows)
        second = datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=1)
        assert first.source_sha256 != second.source_sha256
        assert first.producer_records == second.producer_records


def test_all_source_rows_are_validated_even_outside_selected_slice(tmp_path: Path) -> None:
    source, digest = _source(tmp_path, [*_pair("first"), _pair("incomplete")[0]])
    with pytest.raises(ValueError, match=r"^incomplete MedEinst family$"):
        datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=1)


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("duplicate", "duplicate MedEinst family condition"),
        ("missing", "incomplete MedEinst family"),
        ("age", "inconsistent MedEinst family demographics"),
        ("sex", "inconsistent MedEinst family demographics"),
    ],
)
def test_invalid_family_does_not_create_output(tmp_path: Path, mutation: str, message: str) -> None:
    rows = _pair()
    if mutation == "duplicate":
        rows.append(deepcopy(rows[0]))
    elif mutation == "missing":
        rows.pop()
    elif mutation == "age":
        rows[1]["age"] = 43
    else:
        rows[1]["sex"] = "M"
    source, digest = _source(tmp_path, rows)
    destination = tmp_path / "export"
    with pytest.raises(ValueError, match=f"^{message}$"):
        datasets.export_medeinst_train(source, destination, expected_sha256=digest, family_limit=1)
    assert not destination.exists()


def test_pair_quality_anomalies_are_counted_without_filtering(tmp_path: Path) -> None:
    identical_input, same_reference = _pair("first"), _pair("second")
    identical_input[1]["narrative"] = identical_input[0]["narrative"]
    same_reference[1]["ground_truth"] = same_reference[0]["ground_truth"]
    source, digest = _source(tmp_path, identical_input + same_reference)
    prepared = datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=1)
    assert prepared.receipt["source_pair_quality"] == {
        "identical_narrative_families": 1,
        "same_diagnosis_families": 1,
        "identical_input_conflicting_reference_families": 1,
        "cross_family_duplicate_input_groups": 0,
        "families_with_shared_inputs": 0,
    }
    assert prepared.receipt["selected_pair_quality"] == {
        "identical_narrative_families": 1,
        "same_diagnosis_families": 0,
        "identical_input_conflicting_reference_families": 1,
        "cross_family_duplicate_input_groups": 0,
        "families_with_shared_inputs": 0,
    }
    assert prepared.receipt["source_matches_publisher_card_counts"] is False
    assert prepared.receipt["selected_row_count"] == 2
    assert {row["reference_diagnosis"] for row in prepared.scorer_records} == {
        "synthetic-reference-A",
        "synthetic-reference-B",
    }


def test_shared_inputs_across_families_do_not_prove_independence(tmp_path: Path) -> None:
    first, second = _pair("first"), _pair("second")
    second[0]["narrative"] = first[0]["narrative"]
    source, digest = _source(tmp_path, first + second)
    prepared = datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=2)
    quality = require_object(prepared.receipt["source_pair_quality"], context="pair quality")
    assert quality["cross_family_duplicate_input_groups"] == 1
    assert quality["families_with_shared_inputs"] == 2
    assert prepared.receipt["selected_pair_quality"] == quality
    assert prepared.receipt["selected_family_count"] == 2
    assert len({row["record_id"] for row in prepared.producer_records}) == 4
    assert prepared.receipt["split_independence_established"] is False


@pytest.mark.parametrize("separator", ["\u0085", "\u2028", "\u2029"])
def test_unicode_separators_inside_json_are_not_record_boundaries(
    tmp_path: Path, separator: str
) -> None:
    rows = _pair()
    rows[0]["narrative"] = f"Invented first clause{separator}and second clause."
    source, digest = _source(tmp_path, rows)
    escaped = datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=1)
    payload = "\r\n".join(json.dumps(row, ensure_ascii=False) for row in rows).encode()
    source.write_bytes(payload)
    literal = datasets.prepare_medeinst_train(
        source, expected_sha256=sha256(payload).hexdigest(), family_limit=1
    )
    assert escaped.producer_records == literal.producer_records
    assert escaped.scorer_records == literal.scorer_records
    assert literal.receipt["source_row_count"] == 2


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("age", True, "invalid MedEinst age"),
        ("age", -1, "invalid MedEinst age"),
        ("age", 126, "invalid MedEinst age"),
        ("age", 42.0, "invalid MedEinst age"),
        ("sex", "X", "invalid MedEinst condition or sex"),
        ("case_type", "other", "invalid MedEinst condition or sex"),
        ("case_id", "", "invalid MedEinst text field"),
        ("narrative", " ", "invalid MedEinst text field"),
        ("ground_truth", None, "invalid MedEinst text field"),
        ("extra", "answer-shaped field", "unexpected MedEinst row fields"),
    ],
)
def test_malformed_rows_fail_closed(
    tmp_path: Path, field: str, value: object, message: str
) -> None:
    rows = _pair()
    rows[0][field] = value
    source, digest = _source(tmp_path, rows)
    with pytest.raises(ValueError, match=f"^{message}$"):
        datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=1)


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        (b'{"case_id":"one","case_id":"two"}\n', "duplicate MedEinst JSON key"),
        (b'{"age":NaN}\n', "non-finite MedEinst JSON value"),
        (b'{"age":Infinity}\n', "non-finite MedEinst JSON value"),
        (b'{"case_id":', "invalid MedEinst JSON row"),
        (b"[]\n", "MedEinst row must be a string-keyed object"),
        (b"\xff\n", "MedEinst source must be UTF-8 JSONL"),
        (b"", "MedEinst source size outside bounds"),
    ],
)
def test_invalid_json_and_encoding_are_rejected(
    tmp_path: Path, payload: bytes, message: str
) -> None:
    source = tmp_path / "train.jsonl"
    source.write_bytes(payload)
    with pytest.raises(ValueError, match=f"^{message}$"):
        datasets.prepare_medeinst_train(
            source, expected_sha256=sha256(payload).hexdigest(), family_limit=1
        )


@pytest.mark.parametrize("limit", [True, 0, 257])
def test_invalid_selection_bound_is_rejected(tmp_path: Path, limit: int) -> None:
    source, digest = _source(tmp_path, _pair())
    with pytest.raises(ValueError, match=r"^invalid MedEinst family limit$"):
        datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=limit)


def test_short_source_cannot_silently_shrink_the_frozen_sample(tmp_path: Path) -> None:
    source, digest = _source(tmp_path, _pair())
    with pytest.raises(ValueError, match=r"^fewer MedEinst families than requested$"):
        datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=2)


def test_digest_mismatch_and_test_filename_cannot_be_labelled_train(tmp_path: Path) -> None:
    source, digest = _source(tmp_path, _pair())
    with pytest.raises(ValueError, match=r"^MedEinst source SHA-256 mismatch$"):
        datasets.prepare_medeinst_train(source, expected_sha256="a" * 64, family_limit=1)
    with pytest.raises(ValueError, match=r"^expected source SHA-256 must be"):
        datasets.prepare_medeinst_train(source, expected_sha256="not-a-digest", family_limit=1)
    renamed = source.rename(tmp_path / "test.jsonl")
    with pytest.raises(ValueError, match=r"^MedEinst input must be the pinned train\.jsonl file$"):
        datasets.prepare_medeinst_train(renamed, expected_sha256=digest, family_limit=1)


def test_repository_paths_are_rejected_before_reading_or_writing(tmp_path: Path) -> None:
    repository = Path(datasets.__file__).resolve().parents[1]
    with pytest.raises(ValueError, match=r"^dataset files must remain outside the repository$"):
        datasets.prepare_medeinst_train(
            repository / "train.jsonl", expected_sha256="a" * 64, family_limit=1
        )
    source, digest = _source(tmp_path, _pair())
    with pytest.raises(ValueError, match=r"^dataset files must remain outside the repository$"):
        datasets.export_medeinst_train(
            source, repository / "uncreated-dataset", expected_sha256=digest, family_limit=1
        )


def test_byte_and_row_caps_are_enforced(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source, digest = _source(tmp_path, _pair())
    monkeypatch.setattr(datasets, "MAX_SOURCE_BYTES", source.stat().st_size - 1)
    with pytest.raises(ValueError, match=r"^MedEinst source size outside bounds$"):
        datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=1)
    monkeypatch.setattr(datasets, "MAX_SOURCE_BYTES", source.stat().st_size)
    monkeypatch.setattr(datasets, "MAX_SOURCE_ROWS", 1)
    with pytest.raises(ValueError, match=r"^too many MedEinst source rows$"):
        datasets.prepare_medeinst_train(source, expected_sha256=digest, family_limit=1)


def test_export_separates_reference_files_and_refuses_overwrite(tmp_path: Path) -> None:
    source, digest = _source(tmp_path, _pair())
    original = source.read_bytes()
    destination = tmp_path / "export"
    receipt = datasets.export_medeinst_train(
        source, destination, expected_sha256=digest, family_limit=1
    )
    predictor = destination / "producer" / "records.jsonl"
    scorer = destination / "scorer" / "references.jsonl"
    assert sha256(predictor.read_bytes()).hexdigest() == receipt["producer_sha256"]
    assert sha256(scorer.read_bytes()).hexdigest() == receipt["scorer_sha256"]
    assert "synthetic-reference" not in predictor.read_text()
    assert "synthetic-reference" in scorer.read_text()
    assert json.loads((destination / "receipt.json").read_text()) == receipt
    assert source.read_bytes() == original
    with pytest.raises(FileExistsError):
        datasets.export_medeinst_train(source, destination, expected_sha256=digest, family_limit=1)
    assert sha256(predictor.read_bytes()).hexdigest() == receipt["producer_sha256"]


def test_cli_only_prints_the_aggregate_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    source, digest = _source(tmp_path, _pair())
    monkeypatch.setattr(
        "sys.argv",
        [
            "cognitive_autopsy_datasets",
            "--source",
            str(source),
            "--output",
            str(tmp_path / "cli-export"),
            "--sha256",
            digest,
            "--families",
            "1",
        ],
    )
    datasets.main()
    captured = capsys.readouterr().out
    assert "Invented case" not in captured
    assert "synthetic-reference" not in captured
    assert require_object(json.loads(captured), context="receipt")["selected_row_count"] == 2
