"""Synthetic guard regressions for the one-file public BioScope ingestion audit."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import audit_abstracts as audit_module
import pytest
from audit_abstracts import audit_rows, main, read_verified

from tools.json_shapes import JsonObject, require_object


def row(
    field: str = "negation_cues",
    *,
    group: str = "abstracts:synthetic-doc:0",
    text: str = "not",
    start: int = 2,
) -> JsonObject:
    metadata: JsonObject = {
        "field": field,
        "group": group,
        "type": "list",
        "id": group + ":" + field,
    }
    if "_scope_" in field:
        metadata["cue_spans"] = [[2, 5]]
    return {
        "context": "\u03b1 not x.",
        "question": "Synthetic extraction question.",
        "answers": {"text": [text], "answer_start": [start]},
        "metadata": json.dumps(metadata),
    }


class AuditTests(unittest.TestCase):
    def test_exact_source_read(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source"
            _ = path.write_bytes(b"example")
            assert read_verified(path, 7, sha256(b"example").hexdigest()) == b"example"

    def test_source_guard_normal_and_optimized(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source"
            _ = path.write_bytes(b"example")
            for size, digest in ((6, sha256(b"example").hexdigest()), (7, "0" * 64)):
                with pytest.raises(ValueError, match=r"^invalid BioScope audit input$"):
                    _ = read_verified(path, size, digest)
                command = (
                    f"import sys; sys.path.insert(0, {str(Path(__file__).resolve().parents[3])!r}); "
                    "from audit_abstracts import read_verified; from pathlib import Path; "
                    f"read_verified(Path({str(path)!r}), {size}, {digest!r})"
                )
                result = subprocess.run(
                    [sys.executable, "-O", "-c", command],
                    cwd=Path(__file__).parent,
                    capture_output=True,
                    check=False,
                )
                assert result.returncode != 0
                assert b"ValueError" in result.stderr

    def test_unicode_character_offsets_are_preserved(self) -> None:
        report = audit_rows([row(), row("negation_scope_0")])
        assert report["rows"] == 2
        assert report["answer_spans"] == 2
        assert report["invalid_answer_spans"] == 0
        assert report["unmatched_scope_cue_spans"] == 0
        assert report["unicode_context_rows"] == 2
        assert not report["original_document_linkage_verified"]

    def test_utf8_byte_offset_is_not_a_character_offset(self) -> None:
        report = audit_rows([row(start=3)])
        assert report["invalid_answer_spans"] == 1
        assert report["rows"] == 1

    def test_duplicate_ids_are_counted_without_dropping_rows(self) -> None:
        source = row()
        report = audit_rows([source, deepcopy(source)])
        assert report["duplicate_id_rows"] == 1
        assert report["rows"] == 2

    def test_group_context_disagreement_is_retained(self) -> None:
        other = row("speculation_cues")
        other["context"] = "\u03b2 not y."
        report = audit_rows([row(), other])
        assert report["groups_with_conflicting_contexts"] == 1
        assert report["sentence_groups"] == 1

    def test_empty_answers_do_not_claim_absent_facts(self) -> None:
        source = row()
        source["answers"] = {"text": [], "answer_start": []}
        report = audit_rows([source])
        assert report["empty_answer_rows"] == 1
        assert report["answer_spans"] == 0
        assert report["invalid_answer_spans"] == 0
        assert not report["clinical_facts_verified"]

    def test_scope_without_matching_cue_is_not_repaired(self) -> None:
        report = audit_rows([row("negation_scope_0")])
        assert report["unmatched_scope_cue_spans"] == 1

    def test_document_tokens_are_declarations(self) -> None:
        report = audit_rows(
            [row(group="abstracts:synthetic-a:0"), row(group="abstracts:synthetic-b:0")]
        )
        assert report["declared_document_tokens"] == 2
        assert report["contexts_shared_between_document_tokens"] == 1
        assert not report["split_independence_established"]

    def test_unexpected_schema_rejects(self) -> None:
        source = row()
        source["hidden_answer"] = "unexpected"
        with pytest.raises(ValueError, match=r"^invalid BioScope audit input$"):
            _ = audit_rows([source])

    def test_malformed_rows_and_scope_annotations_reject(self) -> None:
        mutations: list[JsonObject] = [
            {"context": ""},
            {"question": 1},
            {"answers": {"text": [], "offsets": []}},
            {"answers": {"text": ["not"], "answer_start": []}},
            {"answers": {"text": ["not"], "answer_start": [True]}},
        ]
        for mutation in mutations:
            source = row()
            source.update(mutation)
            with pytest.raises(ValueError, match=r"^invalid BioScope audit input$"):
                _ = audit_rows([source])
        metadata_mutations: list[JsonObject] = [
            {"field": "unknown"},
            {"group": "clinical:synthetic:0"},
            {"id": "unbound"},
            {"type": "scalar"},
            {"unexpected": "field"},
        ]
        for mutation in metadata_mutations:
            source = row()
            encoded = source["metadata"]
            assert isinstance(encoded, str)
            raw: object = json.loads(encoded)
            metadata = require_object(raw, context="synthetic metadata")
            metadata.update(mutation)
            source["metadata"] = json.dumps(metadata)
            with pytest.raises(ValueError, match=r"^invalid BioScope audit input$"):
                _ = audit_rows([source])
        cue_cases: tuple[list[object], ...] = ([], [[1]], [["bad", 5]])
        for pairs in cue_cases:
            source = row("negation_scope_0")
            encoded = source["metadata"]
            assert isinstance(encoded, str)
            scope_raw: object = json.loads(encoded)
            metadata = require_object(scope_raw, context="synthetic metadata")
            metadata["cue_spans"] = pairs
            source["metadata"] = json.dumps(metadata)
            with pytest.raises(ValueError, match=r"^invalid BioScope audit input$"):
                _ = audit_rows([source])

    def test_empty_oversized_and_bad_source_contracts_reject(self) -> None:
        with pytest.raises(ValueError, match=r"^invalid BioScope audit input$"):
            _ = audit_rows([])
        with pytest.raises(ValueError, match=r"^invalid BioScope audit input$"):
            _ = audit_rows([row()] * 30_001)
        for size, digest in ((0, "0" * 64), (64 * 1024**2 + 1, "0" * 64), (1, "bad")):
            with pytest.raises(ValueError, match=r"^invalid BioScope audit input$"):
                _ = read_verified(Path("/nonexistent-synthetic-source"), size, digest)

    def test_cli_usage_and_in_repository_raw_paths_reject(self) -> None:
        with patch.object(sys, "argv", ["audit_abstracts.py"]), pytest.raises(SystemExit):
            main()
        forbidden = str(Path(__file__).parent / "not-created.parquet")
        with (
            patch.object(sys, "argv", ["audit_abstracts.py", forbidden, forbidden]),
            pytest.raises(ValueError, match="outside the repository"),
        ):
            main()


def test_complete_entry_preserves_source_and_rejects_wrong_row_denominator(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "synthetic-source.parquet"
    projection = tmp_path / "synthetic-projection.jsonl"
    original = b"synthetic source bytes only"
    encoded = (json.dumps(row()) + "\n").encode()
    _ = source.write_bytes(original)
    _ = projection.write_bytes(encoded)
    monkeypatch.setattr(audit_module, "SOURCE_BYTES", len(original))
    monkeypatch.setattr(audit_module, "SOURCE_SHA256", sha256(original).hexdigest())
    monkeypatch.setattr(audit_module, "JSONL_BYTES", len(encoded))
    monkeypatch.setattr(audit_module, "JSONL_SHA256", sha256(encoded).hexdigest())
    monkeypatch.setattr(audit_module, "EXPECTED_ROWS", 1)
    monkeypatch.setattr(sys, "argv", ["audit_abstracts.py", str(source), str(projection)])
    main()
    raw: object = json.loads(capsys.readouterr().out)
    report = require_object(raw, context="synthetic receipt")
    assert report["rows"] == 1
    assert report["source_sha256"] == sha256(original).hexdigest()
    assert report["collection_admitted"] is report["evaluation_ready"] is False
    assert source.read_bytes() == original
    assert projection.read_bytes() == encoded
    monkeypatch.setattr(audit_module, "EXPECTED_ROWS", 2)
    with pytest.raises(ValueError, match=r"^invalid BioScope audit input$"):
        main()


if __name__ == "__main__":
    unittest.main()
