"""Synthetic guard and accounting checks for the corrected-release audit."""

from __future__ import annotations

import hashlib
import io
import json
import pathlib
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import audit_fixed_ms_train as audit
import pytest

from tools.json_shapes import require_object


def row(identifier: str = "ms-train-0", error: bool = False) -> dict[str, object]:
    return {
        "text_id": identifier,
        "text": "A. Wrong." if error else "A. B.",
        "sentences": "0 | A.\n1 | Wrong." if error else "0 | A.\n1 | B.",
        "error_flag": error,
        "error_type": "diagnosis" if error else "NA",
        "error_sentence_id": 1 if error else -1,
        "error_sentence": "Wrong." if error else "NA",
        "corrected_sentence": "B." if error else "NA",
        "corrected_text": "A. B." if error else "NA",
    }


class AuditTests(unittest.TestCase):
    def test_missing_or_wrong_sized_source_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "train.parquet"
            with pytest.raises(
                ValueError, match=r"^invalid pinned corrected MEDEC-MS training source$"
            ):
                audit.read_pinned(path)
            path.write_bytes(b"x")
            with pytest.raises(
                ValueError, match=r"^invalid pinned corrected MEDEC-MS training source$"
            ):
                audit.read_pinned(path)

    def test_correct_size_wrong_hash_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "train.parquet"
            path.write_bytes(b"abd")
            with (
                patch.object(audit, "EXPECTED_BYTES", 3),
                patch.object(audit, "EXPECTED_SHA256", hashlib.sha256(b"abc").hexdigest()),
                pytest.raises(
                    ValueError, match=r"^invalid pinned corrected MEDEC-MS training source$"
                ),
            ):
                audit.read_pinned(path)

    def test_read_is_bounded_and_rejects_growth_after_stat(self) -> None:
        reads: list[int | None] = []

        class Reader(io.BytesIO):
            def read(self, size: int | None = -1, /) -> bytes:
                reads.append(size)
                return super().read(size)

        with (
            patch.object(audit, "EXPECTED_BYTES", 3),
            patch.object(audit, "EXPECTED_SHA256", hashlib.sha256(b"abc").hexdigest()),
            patch.object(pathlib.Path, "stat", return_value=SimpleNamespace(st_size=3)),
            patch.object(pathlib.Path, "open", return_value=Reader(b"abcd")),
            pytest.raises(ValueError, match=r"^invalid pinned corrected MEDEC-MS training source$"),
        ):
            audit.read_pinned(pathlib.Path("unused"))
        assert reads == [4]

    def test_paired_rows_keep_complete_inventory_and_candidate_limits(self) -> None:
        result, inventory = audit.audit_rows([row(), row("ms-train-1", True)])
        assert result["source_rows"] == 2
        assert result["unique_identifiers"] == 2
        assert result["error_flag_counts"] == {"0": 1, "1": 1}
        assert (
            require_object(result["checks"], context="checks")[
                "exact_one_replacement_reconstructs_corrected_text"
            ]
            == 1
        )
        assert (
            require_object(result["checks"], context="checks")[
                "error_reference_matches_numbered_body_after_outer_whitespace_strip"
            ]
            == 1
        )
        assert (
            require_object(
                result["reference_masked_context_candidate_audit"],
                context="reference_masked_context_candidate_audit",
            )["components"]
            == 1
        )
        assert (
            require_object(
                result["reference_masked_context_candidate_audit"],
                context="reference_masked_context_candidate_audit",
            )["rows_in_multirow_components"]
            == 2
        )
        assert len(inventory) == 2
        assert not result["authoritative_parent_families"]
        assert not result["evaluation_admitted"]
        encoded = json.dumps([result, inventory])
        assert "A. Wrong." not in encoded
        assert "ms-train-0" not in encoded

    def test_bad_numbering_and_reference_remain_counted(self) -> None:
        item = row(error=True)
        item["sentences"] = "0 | A.\n3 | Wrong.\ncontinuation"
        result, inventory = audit.audit_rows([item])
        assert result["source_rows"] == 1
        assert len(inventory) == 1
        assert (
            require_object(result["checks"], context="checks")[
                "rows_numbering_contiguous_from_zero"
            ]
            == 0
        )
        assert (
            require_object(result["checks"], context="checks")[
                "error_id_present_in_numbered_sentences"
            ]
            == 0
        )
        assert (
            require_object(result["checks"], context="checks")[
                "rows_with_non_numbered_nonempty_lines"
            ]
            == 1
        )
        assert (
            require_object(result["checks"], context="checks")[
                "error_reference_matches_numbered_body_after_outer_whitespace_strip"
            ]
            == 0
        )

    def test_reconstruction_mismatch_is_reported_without_repair(self) -> None:
        item = row(error=True)
        item["corrected_text"] = "A.  B."
        before = json.dumps(item, sort_keys=True)
        result, _ = audit.audit_rows([item])
        assert (
            require_object(result["checks"], context="checks")[
                "exact_one_replacement_reconstructs_corrected_text"
            ]
            == 0
        )
        assert (
            require_object(result["checks"], context="checks")[
                "single_replacement_exact_mismatches"
            ]
            == 1
        )
        assert (
            require_object(result["checks"], context="checks")[
                "mismatches_explained_by_whitespace_collapse"
            ]
            == 1
        )
        assert json.dumps(item, sort_keys=True) == before

    def test_duplicate_input_and_reference_conflict_are_not_dropped(self) -> None:
        first = row(error=True)
        second = row("ms-train-1", True)
        second["corrected_sentence"] = "C."
        second["corrected_text"] = "A. C."
        result, inventory = audit.audit_rows([first, second])
        assert result["source_rows"] == 2
        assert len(inventory) == 2
        assert result["exact_predictor_duplicate_groups"] == 1
        assert result["identical_predictor_conflicting_reference_groups"] == 1

    def test_clean_reference_conventions_are_counted_without_repair(self) -> None:
        item = row()
        item["error_sentence"] = "NA."
        item["corrected_sentence"] = "NA."
        item["corrected_text"] = "unrecognised synthetic marker"
        before = json.dumps(item, sort_keys=True)
        result, inventory = audit.audit_rows([item])
        assert (
            require_object(result["checks"], context="checks")["clean_reference_sentinel_rows"] == 0
        )
        assert require_object(
            result["clean_reference_field_patterns"], context="clean_reference_field_patterns"
        )["error_type"] == {
            "NA": 1,
            "NA.": 0,
            "other": 0,
        }
        assert require_object(
            result["clean_reference_field_patterns"], context="clean_reference_field_patterns"
        )["error_sentence"] == {
            "NA": 0,
            "NA.": 1,
            "other": 0,
        }
        assert require_object(
            result["clean_reference_field_patterns"], context="clean_reference_field_patterns"
        )["corrected_text"] == {
            "NA": 0,
            "NA.": 0,
            "other": 1,
        }
        assert len(inventory) == 1
        assert json.dumps(item, sort_keys=True) == before
        assert "unrecognised synthetic marker" not in json.dumps([result, inventory])

    def test_inventory_destination_inside_repository_is_rejected(self) -> None:
        destination = audit.REPOSITORY_ROOT / "forbidden-inventory"
        with pytest.raises(ValueError, match="outside the repository"):
            audit.write_inventory(destination, b"synthetic inventory\n")
        assert not destination.exists()

    def test_existing_inventory_is_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = pathlib.Path(directory) / "new-inventory"
            destination.mkdir()
            existing = destination / "inventory.jsonl"
            existing.write_bytes(b"preserved prior inventory\n")
            with pytest.raises(FileExistsError):
                audit.write_inventory(destination, b"different inventory\n")
            assert existing.read_bytes() == b"preserved prior inventory\n"

    def test_new_inventory_has_private_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = pathlib.Path(directory) / "new-inventory"
            audit.write_inventory(destination, b"synthetic inventory\n")
            path = destination / "inventory.jsonl"
            assert path.read_bytes() == b"synthetic inventory\n"
            assert destination.stat().st_mode & 0o777 == 0o700
            assert path.stat().st_mode & 0o777 == 0o600

    def test_native_schema_rejects_coercion_and_extra_fields(self) -> None:
        for key, value in [
            ("error_flag", 1),
            ("error_sentence_id", True),
            ("text", None),
            ("extra", "x"),
        ]:
            with self.subTest(key=key):
                item = row()
                item[key] = value
                with pytest.raises(
                    ValueError, match=r"^invalid pinned corrected MEDEC-MS training source$"
                ):
                    audit.audit_rows([item])
        with pytest.raises(
            ValueError, match=r"^invalid pinned corrected MEDEC-MS training source$"
        ):
            audit.audit_rows([])


if __name__ == "__main__":
    unittest.main()
