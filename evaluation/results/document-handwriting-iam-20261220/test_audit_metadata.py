"""Synthetic metadata guards, never handwritten recognition attempts."""
import unittest

from audit_metadata import audit_splits, select_records


def record(form, text="alpha|beta", width=100):
    return {"form_id": form, "transcription": text, "reference_text": text.replace("|", " "),
            "width": width, "height": 40, "segmentation": "err"}


class AdmissionTests(unittest.TestCase):
    def test_different_lines_and_forms_do_not_hide_same_writer(self):
        lines = {"a": record("fa"), "b": record("fb")}
        value = audit_splits({"train": ["a"], "test": ["b"]}, lines, {"fa": "001", "fb": "001"})
        self.assertFalse(value["disjoint_line_form_writer"])
        self.assertEqual(value["pairs"][0]["writer_overlap_count"], 1)

    def test_duplicate_split_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit_splits({"test": ["a", "a"]}, {"a": record("fa")}, {"fa": "001"})

    def test_unknown_form_is_not_assigned_an_invented_writer(self):
        with self.assertRaisesRegex(ValueError, "form"):
            audit_splits({"test": ["a"]}, {"a": record("unknown")}, {})

    def test_exact_reference_overlap_is_reported_separately(self):
        lines = {"a": record("fa"), "b": record("fb")}
        value = audit_splits({"train": ["a"], "test": ["b"]}, lines, {"fa": "001", "fb": "002"})
        self.assertTrue(value["disjoint_line_form_writer"])
        self.assertEqual(value["pairs"][0]["reference_text_overlap_count"], 1)

    def test_selection_is_first_writer_and_first_bounded_line(self):
        lines = {"z": record("fc"), "b": record("fb"), "a1": record("fa", width=5000),
                 "a2": record("fa")}
        forms = {"fa": "001", "fb": "002", "fc": "003"}
        chosen = select_records(["z", "b", "a2", "a1"], lines, forms, 2)
        self.assertEqual([row["writer_id"] for row in chosen], ["001", "002"])
        self.assertEqual([row["line_id"] for row in chosen], ["a2", "b"])
        self.assertEqual(chosen[0]["segmentation"], "err")


if __name__ == "__main__":
    unittest.main()
