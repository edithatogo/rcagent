"""Independent acceptance regressions for observed source-review findings.

Source reviewed: 6a5535c3bb53164ccd0fa4280048b1facd6eafa0.
These checks were authored independently of implementation, but their execution
must be recorded separately. They are engineering checks, not empirical samples.
"""
from __future__ import annotations

import sys
import unittest
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from tools.document_information_loss import compare_document_text

FIRST = '[RN A] performed "first" at 2024-04-14T09:00+00:00.'
SECOND = '[RN A] performed "second" at 2024-04-14T10:00+00:00.'


def compare(reference: str, derived: str, chronology: bool = False):
    original = reference.encode("utf-8")
    output = derived.encode("utf-8")
    return compare_document_text(
        original,
        output,
        reference_sha256=sha256(original).hexdigest(),
        derived_sha256=sha256(output).hexdigest(),
        case_id="independent-acceptance",
        compare_chronology=chronology,
    )


class AcceptanceRegression(unittest.TestCase):
    def test_added_chronological_relation_is_counted_with_no_reference_pair(self):
        result = compare(FIRST, FIRST + "\n" + SECOND, chronology=True)
        chronology = result["chronology"]
        self.assertEqual(chronology["reference_pairs"], 0)
        self.assertEqual(chronology["introduced_pairs"], 1)
        self.assertEqual(chronology["retained_pairs"], 0)

    def test_value_corruption_does_not_claim_reordering(self):
        result = compare("[Patient A] received 5 mg.", "[Patient A] received 6 mg.")
        self.assertEqual(result["features"]["quantity_value"]["lost"], 1)
        self.assertIsNone(result.get("reading_order_preserved"))


if __name__ == "__main__":
    unittest.main()
