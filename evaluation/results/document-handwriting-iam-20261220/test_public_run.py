"""Synthetic full-denominator checks for the eight-line public experiment."""

import unittest
from unittest.mock import patch
from public_run import LINE_IDS, character_score, require_review, validate_slots


class PublicLineTests(unittest.TestCase):
    def test_capture_exception_after_entry_has_unknown_execution(self):
        from public_run import capture_slot

        slot = {
            "argv": ["/not-invoked"],
            "environment": {},
            "timeout_seconds": 30,
            "output_limit_bytes": 1024,
        }
        with (
            patch("public_run.verify"),
            patch("public_run.capture_child", side_effect=RuntimeError("injected after entry")),
        ):
            result = capture_slot(slot, [])
        self.assertEqual(result["disposition"], "outcome_unknown")
        self.assertIsNone(result["execution_observed"])

    def test_preverification_failure_does_not_enter_capture(self):
        from public_run import capture_slot

        with (
            patch("public_run.verify", side_effect=ValueError("changed")),
            patch("public_run.capture_child") as capture,
        ):
            result = capture_slot({}, [])
        capture.assert_not_called()
        self.assertEqual(result["disposition"], "not_invoked")
        self.assertFalse(result["execution_observed"])

    def test_started_without_result_is_unknown_not_unattempted(self):
        from public_run import incomplete_slot_disposition

        self.assertEqual(incomplete_slot_disposition(True, False), "outcome_unknown")
        self.assertEqual(incomplete_slot_disposition(False, True), "outcome_unknown")
        self.assertEqual(incomplete_slot_disposition(False, False), "not_attempted")

    def test_exact_eight_slots_cannot_drop_or_duplicate_a_line(self):
        rows = [{"line_id": line} for line in LINE_IDS]
        validate_slots(rows)
        for altered in (rows[:-1], rows[:-1] + [rows[0]], rows + [rows[0]]):
            with self.assertRaisesRegex(ValueError, "eight"):
                validate_slots(altered)

    def test_failed_correct_looking_text_gets_no_completed_recovery(self):
        result = character_score(b"synthetic words", b"synthetic words", False)
        self.assertEqual(result["reference_characters"], 15)
        self.assertEqual(result["all_slots_edits"], 15)
        self.assertIsNone(result["observed_character_edits"])
        self.assertFalse(result["raw_exact"])

    def test_completed_raw_changes_are_counted_without_repair(self):
        result = character_score(b"Ab c", b"AB c\n", True)
        self.assertEqual(result["observed_character_edits"], 2)
        self.assertEqual(result["reference_characters"], 4)

    def test_missing_or_different_plan_review_cannot_authorise_execution(self):
        for review in (
            {},
            {
                "decision": "accept_bounded_noncommercial_eight_line_run",
                "reviewed_plan_sha256": "wrong",
            },
        ):
            with self.assertRaisesRegex(ValueError, "review"):
                require_review(review, "expected")


if __name__ == "__main__":
    unittest.main()
