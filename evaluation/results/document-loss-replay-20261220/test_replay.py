"""Synthetic checks for replay accounting; these are not document samples."""

import tempfile
import unittest
from pathlib import Path

from replay import ARMS, CASES, check_inventory, identity, reference_bytes, validate_pairs


class ReplayBoundaryTests(unittest.TestCase):
    def test_all_twelve_distinct_case_method_pairs_are_required(self):
        pairs = [{"case_id": case, "arm": arm} for case in CASES for arm in ARMS]
        validate_pairs(pairs)
        with self.assertRaisesRegex(ValueError, "complete twelve-pair inventory"):
            validate_pairs(pairs[:-1])
        with self.assertRaisesRegex(ValueError, "complete twelve-pair inventory"):
            validate_pairs(pairs[:-1] + [pairs[0]])

    def test_modified_frozen_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "witness.txt").write_bytes(b"one\r\ntwo")
            inventory = [dict(path="witness.txt", **identity(root / "witness.txt"))]
            check_inventory(root, inventory)
            (root / "witness.txt").write_bytes(b"one two")
            with self.assertRaisesRegex(ValueError, "frozen input changed"):
                check_inventory(root, inventory)

    def test_reference_field_encoding_preserves_unicode_and_whitespace(self):
        value = {"reference_text": "Café\t5 mg\r\nnot given"}
        self.assertEqual(reference_bytes(value), b"Caf\xc3\xa9\t5 mg\r\nnot given")

    def test_missing_or_nontext_reference_rejects(self):
        for value in ({}, {"reference_text": None}, {"reference_text": b"text"}):
            with self.assertRaisesRegex(ValueError, "literal reference text"):
                reference_bytes(value)


if __name__ == "__main__":
    unittest.main()
