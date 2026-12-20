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

from audit_abstracts import audit_rows, read_verified

from tools.json_shapes import JsonObject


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
        "context": "α not x.",
        "question": "Synthetic extraction question.",
        "answers": {"text": [text], "answer_start": [start]},
        "metadata": json.dumps(metadata),
    }


class AuditTests(unittest.TestCase):
    def test_exact_source_read(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source"
            _ = path.write_bytes(b"example")
            self.assertEqual(read_verified(path, 7, sha256(b"example").hexdigest()), b"example")

    def test_source_guard_normal_and_optimized(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source"
            _ = path.write_bytes(b"example")
            for size, digest in ((6, sha256(b"example").hexdigest()), (7, "0" * 64)):
                with self.assertRaises(ValueError):
                    _ = read_verified(path, size, digest)
                command = (
                    "from audit_abstracts import read_verified; from pathlib import Path; "
                    f"read_verified(Path({str(path)!r}), {size}, {digest!r})"
                )
                result = subprocess.run(
                    [sys.executable, "-O", "-c", command],
                    cwd=Path(__file__).parent,
                    capture_output=True,
                    check=False,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"ValueError", result.stderr)

    def test_unicode_character_offsets_are_preserved(self) -> None:
        report = audit_rows([row(), row("negation_scope_0")])
        self.assertEqual(report["rows"], 2)
        self.assertEqual(report["answer_spans"], 2)
        self.assertEqual(report["invalid_answer_spans"], 0)
        self.assertEqual(report["unmatched_scope_cue_spans"], 0)
        self.assertEqual(report["unicode_context_rows"], 2)
        self.assertFalse(report["original_document_linkage_verified"])

    def test_utf8_byte_offset_is_not_a_character_offset(self) -> None:
        report = audit_rows([row(start=3)])
        self.assertEqual(report["invalid_answer_spans"], 1)
        self.assertEqual(report["rows"], 1)

    def test_duplicate_ids_are_counted_without_dropping_rows(self) -> None:
        source = row()
        report = audit_rows([source, deepcopy(source)])
        self.assertEqual(report["duplicate_id_rows"], 1)
        self.assertEqual(report["rows"], 2)

    def test_group_context_disagreement_is_retained(self) -> None:
        other = row("speculation_cues")
        other["context"] = "β not y."
        report = audit_rows([row(), other])
        self.assertEqual(report["groups_with_conflicting_contexts"], 1)
        self.assertEqual(report["sentence_groups"], 1)

    def test_empty_answers_do_not_claim_absent_facts(self) -> None:
        source = row()
        source["answers"] = {"text": [], "answer_start": []}
        report = audit_rows([source])
        self.assertEqual(report["empty_answer_rows"], 1)
        self.assertEqual(report["answer_spans"], 0)
        self.assertEqual(report["invalid_answer_spans"], 0)
        self.assertFalse(report["clinical_facts_verified"])

    def test_scope_without_matching_cue_is_not_repaired(self) -> None:
        report = audit_rows([row("negation_scope_0")])
        self.assertEqual(report["unmatched_scope_cue_spans"], 1)

    def test_document_tokens_are_declarations(self) -> None:
        report = audit_rows(
            [row(group="abstracts:synthetic-a:0"), row(group="abstracts:synthetic-b:0")]
        )
        self.assertEqual(report["declared_document_tokens"], 2)
        self.assertEqual(report["contexts_shared_between_document_tokens"], 1)
        self.assertFalse(report["split_independence_established"])

    def test_unexpected_schema_rejects(self) -> None:
        source = row()
        source["hidden_answer"] = "unexpected"
        with self.assertRaises(ValueError):
            _ = audit_rows([source])


if __name__ == "__main__":
    unittest.main()
