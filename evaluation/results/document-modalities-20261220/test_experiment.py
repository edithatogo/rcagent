"""Synthetic ledger/scoring regressions, separate from the sixteen page attempts."""

import unittest

from experiment import ARMS, CASES, REPEATS, score_case, summarize, validate_grid


class ModalityExperimentTests(unittest.TestCase):
    def test_exact_complete_sixteen_attempt_grid_is_required(self):
        rows = [
            {"case_id": case, "arm": arm, "repeat": repeat}
            for repeat in REPEATS
            for case in CASES
            for arm in ARMS
        ]
        validate_grid(rows)
        for altered in (rows[:-1], rows[:-1] + [rows[0]], rows + [rows[0]]):
            with self.assertRaisesRegex(ValueError, "complete sixteen-attempt grid"):
                validate_grid(altered)

    def test_zero_byte_receipts_are_retained_but_not_execution_artifacts(self):
        from experiment import execution_artifacts

        inventory = [
            {"path": "/source", "bytes": 9, "sha256": "a" * 64},
            {"path": "/empty-stderr", "bytes": 0, "sha256": "b" * 64},
        ]
        result = execution_artifacts(inventory)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["path"], "/source")
        self.assertEqual(len(inventory), 2)

    def test_failed_or_incomplete_output_never_counts_as_recovered(self):
        raw = b"[Patient A] received 5 mg on 2026-12-20."
        for disposition in ("timed_out", "output_limited", "failed", "outcome_unknown"):
            result = score_case(raw, raw, disposition, True, "fixture")
            self.assertEqual(result["features"]["quantity_value"]["reference"], 1)
            self.assertEqual(result["features"]["quantity_value"]["lost"], 1)
            self.assertEqual(result["features"]["date"]["retained"], 0)

    def test_not_attempted_is_retained_with_missing_output(self):
        result = score_case(b"[Patient A] received 5 mg.", None, "not_attempted", False, "fixture")
        self.assertEqual(result["extraction_status"], "missing")
        self.assertEqual(result["features"]["quantity_value"]["lost"], 1)

    def test_empty_native_completion_has_full_reference_loss(self):
        result = score_case(b"[Patient A] received 5 mg.", b"", "captured", True, "fixture")
        self.assertEqual(result["extraction_status"], "completed")
        self.assertEqual(result["downstream_status"], "empty_text")
        self.assertEqual(result["features"]["quantity_value"]["lost"], 1)

    def test_scoring_failure_keeps_frozen_reference_denominator(self):
        rows = []
        for repeat in REPEATS:
            for case in CASES:
                for arm in ARMS:
                    rows.append(
                        {
                            "case_id": case,
                            "arm": arm,
                            "repeat": repeat,
                            "comparison": None,
                            "producer_completed": False,
                            "disposition": "not_attempted",
                            "measurement": {},
                            "fidelity": {"reference_characters": 1, "raw_character_edits": 1},
                            "reference_contract": {
                                "feature_denominators": {
                                    name: 1
                                    for name in (
                                        "date",
                                        "clock",
                                        "quantity_value",
                                        "unit",
                                        "polarity",
                                        "attribution",
                                        "observations",
                                        "contexts",
                                    )
                                },
                                "chronology_reference_pairs": 1,
                            },
                        }
                    )
        summary = summarize(rows)
        self.assertEqual(summary["native-pdfium"]["features"]["quantity_value"]["reference"], 8)
        self.assertEqual(
            summary["native-pdfium"]["features"]["quantity_value"]["unscorable_reference"], 8
        )
        self.assertIsNone(
            summary["native-pdfium"]["features"]["quantity_value"]["retention_fraction"]
        )


if __name__ == "__main__":
    unittest.main()
