"""Synthetic source, schema and private-output checks for author FOLIO v0.0."""

from __future__ import annotations

import hashlib
import io
import json
import pathlib
import sys
from types import SimpleNamespace
from unittest.mock import patch

import audit_folio_author_v0 as audit
import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.json_shapes import JsonObject, require_object


def row(identifier: int = 1, story: int = 10, label: str = "True") -> JsonObject:
    return {
        "example_id": identifier,
        "story_id": story,
        "premises": ["PRIVATE_PREMISE_SENTINEL."],
        "premises-FOL": ["P(a)"],
        "conclusion": "PRIVATE_CONCLUSION_SENTINEL.",
        "label": label,
        "source": "hyb",
    }


def payload(*rows: object) -> bytes:
    return b"".join(json.dumps(item, sort_keys=True).encode("utf-8") + b"\n" for item in rows)


def obj(value: object) -> JsonObject:
    return require_object(value, context="synthetic audit result")


def test_complete_group_and_conflict_denominators() -> None:
    raw = payload(row(), row(2, label="False"), row(3, story=20))
    report, inventory = audit.audit_payload(raw)
    assert report["source_rows"] == 3
    assert report["label_counts"] == {"True": 2, "False": 1, "Unknown": 0}
    assert report["source_category_counts"] == {"hyb": 3, "wiki": 0}
    assert report["premise_slots"] == report["formal_premise_slots"] == 3
    assert report["missing_conclusion_fol_rows"] == 3
    stories = obj(report["declared_stories"])
    assert stories["groups"] == 2
    assert stories["size_histogram"] == {"1": 1, "2": 1}
    duplicates = obj(report["exact_predictor_duplicates"])
    assert duplicates == {
        "groups": 1,
        "rows": 3,
        "conflicting_label_groups": 1,
        "reference_variant_groups": 1,
        "cross_story_groups": 1,
    }
    assert report["exact_premises_shared_across_stories"] == {"groups": 1, "story_ids": 2}
    records = [obj(json.loads(line)) for line in inventory.splitlines()]
    assert [item["source_line"] for item in records] == [1, 2, 3]
    assert (
        records[0]["source_line_sha256"]
        == hashlib.sha256(raw.splitlines(keepends=True)[0]).hexdigest()
    )
    assert obj(report["inventory"])["sha256"] == hashlib.sha256(inventory).hexdigest()
    encoded = json.dumps(report).encode() + inventory
    assert b"PRIVATE_PREMISE_SENTINEL" not in encoded
    assert b"PRIVATE_CONCLUSION_SENTINEL" not in encoded
    assert not report["source_identity_verified"]
    assert not report["formalization_truth_verified"]
    assert not report["collection_admitted"]
    assert not report["evaluation_admitted"]


def test_duplicate_ids_full_rows_and_reference_variants_are_retained() -> None:
    report, inventory = audit.audit_payload(payload(row(), row(), row(label="False")))
    assert report["source_rows"] == len(inventory.splitlines()) == 3
    assert report["example_ids"] == {
        "distinct": 1,
        "duplicate_groups": 1,
        "duplicate_rows": 3,
        "conflicting_content_groups": 1,
    }
    assert report["exact_row_duplicates"] == {"groups": 1, "rows": 2}
    assert obj(report["exact_predictor_duplicates"])["conflicting_label_groups"] == 1


def test_cardinality_empty_fields_and_unknown_categories_are_not_repaired() -> None:
    first = row(label="Unknown")
    first["premises"] = ["P.", " "]
    first["conclusion"] = " "
    second = row(2)
    second["premises-FOL"] = [""]
    second["label"] = "UNQUALIFIED_PRIVATE_LABEL"
    second["source"] = "UNQUALIFIED_PRIVATE_SOURCE"
    raw = payload(first, second)
    report, inventory = audit.audit_payload(raw)
    assert report["source_rows"] == len(inventory.splitlines()) == 2
    assert report["premise_slots"] == 3
    assert report["formal_premise_slots"] == 2
    assert report["rows_matching_cardinality"] == 1
    assert report["rows_mismatching_cardinality"] == 1
    assert report["blank_premise_slots"] == 1
    assert report["blank_formal_premise_slots"] == 1
    assert report["blank_conclusion_rows"] == 1
    assert report["unknown_label_rows"] == report["unknown_source_category_rows"] == 1
    assert obj(report["declared_stories"])["premise_variant_groups"] == 1
    assert obj(report["declared_stories"])["formal_premise_variant_groups"] == 1
    assert obj(report["declared_stories"])["mixed_source_groups"] == 1
    assert b"UNQUALIFIED_PRIVATE" not in json.dumps(report).encode() + inventory


def test_empty_lists_negative_ids_and_unicode_distinctions_remain_visible() -> None:
    first = row(-1, -2)
    first["premises"] = []
    first["premises-FOL"] = []
    variants: list[JsonObject] = []
    for number, text in enumerate(["é", "e\u0301", "é "], 2):
        item = row(number, number)
        item["premises"] = [text]
        variants.append(item)
    report, inventory = audit.audit_payload(payload(first, *variants))
    assert report["source_rows"] == len(inventory.splitlines()) == 4
    assert report["empty_premise_rows"] == report["empty_formal_premise_rows"] == 1
    assert report["negative_example_id_rows"] == report["negative_story_id_rows"] == 1
    assert obj(report["exact_predictor_duplicates"])["groups"] == 0
    assert report["exact_premises_shared_across_stories"] == {"groups": 0, "story_ids": 0}


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("premises", "P."),
        ("premises", [1]),
        ("premises-FOL", [True]),
        ("example_id", True),
        ("story_id", 1.0),
        ("source", None),
        ("label", False),
        ("conclusion-FOL", "P(a)"),
        ("conclusion", "\ud800"),
    ],
)
def test_invalid_native_schema_is_rejected_without_content(key: str, value: object) -> None:
    item = row()
    item[key] = value
    with pytest.raises(ValueError, match=r"^invalid pinned author FOLIO v0.0 training input$"):
        audit.audit_payload(payload(item))


@given(st.one_of(st.booleans(), st.floats(), st.none(), st.text(max_size=24)))
def test_identifier_coercion_is_never_accepted(value: object) -> None:
    item = row()
    item["example_id"] = value
    with pytest.raises(ValueError, match=r"^invalid pinned author FOLIO v0.0 training input$"):
        audit.audit_payload(payload(item))


@pytest.mark.parametrize("raw", [b"", b"\n", b"\xff\n", b"null\n", b'{"x":1,"x":2}\n'])
def test_malformed_json_is_generic(raw: bytes) -> None:
    with pytest.raises(ValueError, match=r"^invalid pinned author FOLIO v0.0 training input$"):
        audit.audit_payload(raw)


def test_blank_lines_oversized_fields_and_row_limits_are_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    invalid = [
        payload(row()) + b"\n",
        payload({**row(), "premises": ["P"] * 129}),
        payload({**row(), "conclusion": "x" * 100001}),
        payload({**row(), "story_id": 2**63}),
        b"[" * 1100 + b"]" * 1100,
    ]
    for raw in invalid:
        with pytest.raises(ValueError, match=r"^invalid pinned author FOLIO v0.0 training input$"):
            audit.audit_payload(raw)
    monkeypatch.setattr(audit, "EXPECTED_ROWS", 1)
    with pytest.raises(ValueError, match=r"^invalid pinned author FOLIO v0.0 training input$"):
        audit.audit_payload(payload(row(), row(2)))
    monkeypatch.setattr(audit, "EXPECTED_BYTES", 1)
    with pytest.raises(ValueError, match=r"^invalid pinned author FOLIO v0.0 training input$"):
        audit.audit_payload(b"xx")


def test_pinned_reader_rejects_missing_size_hash_and_git_identity(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "train.jsonl"
    for content in [None, b"x", b"abd", b"abc"]:
        if content is not None:
            source.write_bytes(content)
        monkeypatch.setattr(audit, "EXPECTED_BYTES", 3)
        monkeypatch.setattr(audit, "EXPECTED_SHA256", hashlib.sha256(b"abc").hexdigest())
        monkeypatch.setattr(audit, "EXPECTED_GIT_BLOB", "0" * 40)
        with pytest.raises(ValueError, match=r"^invalid pinned author FOLIO v0.0 training input$"):
            audit.read_pinned(source)


def test_pinned_reader_limits_growth_after_stat(monkeypatch: pytest.MonkeyPatch) -> None:
    reads: list[int | None] = []

    class Reader(io.BytesIO):
        def read(self, size: int | None = -1, /) -> bytes:
            reads.append(size)
            return super().read(size)

    monkeypatch.setattr(audit, "EXPECTED_BYTES", 3)
    with (
        patch.object(pathlib.Path, "stat", return_value=SimpleNamespace(st_size=3)),
        patch.object(pathlib.Path, "open", return_value=Reader(b"abcd")),
        pytest.raises(ValueError, match=r"^invalid pinned author FOLIO v0.0 training input$"),
    ):
        audit.read_pinned(pathlib.Path("unused"))
    assert reads == [4]


def test_outputs_are_new_private_and_preserve_prior_bytes(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    monkeypatch.setattr(audit, "REPOSITORY_ROOT", repo)
    with pytest.raises(ValueError, match=r"^audit output must stay outside the repository$"):
        audit.write_outputs(repo / "forbidden", b"i", b"r")
    assert not repo.exists()
    destination = tmp_path / "new"
    audit.write_outputs(destination, b"inventory", b"report")
    assert destination.stat().st_mode & 0o777 == 0o700
    for name, data in [("inventory.jsonl", b"inventory"), ("audit.json", b"report")]:
        path = destination / name
        assert path.read_bytes() == data
        assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError):
        audit.write_outputs(destination, b"replacement", b"replacement")
    assert (destination / "inventory.jsonl").read_bytes() == b"inventory"
    assert (destination / "audit.json").read_bytes() == b"report"


def test_main_requires_explicit_paths_and_rejects_repository_source(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "argv", ["audit"])
    with pytest.raises(ValueError, match=r"^invalid pinned author FOLIO v0.0 training input$"):
        audit.main()
    monkeypatch.setattr(audit, "REPOSITORY_ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["audit", str(tmp_path / "inside"), str(tmp_path / "out")])
    with pytest.raises(ValueError, match=r"^invalid pinned author FOLIO v0.0 training input$"):
        audit.main()
    assert not (tmp_path / "out").exists()


def test_main_complete_synthetic_pin_and_row_mismatch(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    raw = payload(row())
    source = tmp_path / "train.jsonl"
    source.write_bytes(raw)
    monkeypatch.setattr(audit, "EXPECTED_BYTES", len(raw))
    monkeypatch.setattr(audit, "EXPECTED_SHA256", hashlib.sha256(raw).hexdigest())
    monkeypatch.setattr(
        audit,
        "EXPECTED_GIT_BLOB",
        hashlib.sha1(
            b"blob " + str(len(raw)).encode() + b"\0" + raw, usedforsecurity=False
        ).hexdigest(),
    )
    monkeypatch.setattr(audit, "EXPECTED_ROWS", 2)
    destination = tmp_path / "outputs"
    monkeypatch.setattr(sys, "argv", ["audit", str(source), str(destination)])
    with pytest.raises(ValueError, match=r"^invalid pinned author FOLIO v0.0 training input$"):
        audit.main()
    assert not destination.exists()
    monkeypatch.setattr(audit, "EXPECTED_ROWS", 1)
    audit.main()
    report = obj(json.loads(capsys.readouterr().out))
    assert report["source_rows"] == 1
    assert report["source_identity_verified"]
    assert report["source_bytes_unchanged_after_audit"]
    assert source.read_bytes() == raw
    assert obj(json.loads((destination / "audit.json").read_text())) == report
    assert (
        obj(report["inventory"])["sha256"]
        == hashlib.sha256((destination / "inventory.jsonl").read_bytes()).hexdigest()
    )
