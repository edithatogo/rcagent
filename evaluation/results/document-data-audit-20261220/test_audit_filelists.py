"""Discriminating synthetic checks for the bounded metadata audit."""
import unittest

from audit_filelists import overlap, summarize_rows


class FilelistAuditTests(unittest.TestCase):
    def test_parent_grouping_and_duplicates_preserve_rows(self) -> None:
        summary, instances, parents = summarize_rows(
            b"train/PMC12_0.xml\ntrain/PMC12_1.xml\ntrain/PMC12_1.xml\n", "detection", "train"
        )
        self.assertEqual(summary["rows"], 3)
        self.assertEqual(summary["duplicate_rows"], 1)
        self.assertEqual(instances, {"PMC12_0", "PMC12_1"})
        self.assertEqual(parents, {"PMC12"})

    def test_bad_paths_and_wrong_split_remain_in_denominator(self) -> None:
        summary, instances, _ = summarize_rows(
            b"../PMC12_0.xml\nval/PMC12_0.xml\ntrain/PMC12_0.xml\n\n", "detection", "train"
        )
        self.assertEqual(summary["rows"], 4)
        self.assertEqual(summary["invalid_rows"], 3)
        self.assertEqual(instances, {"PMC12_0"})

    def test_table_and_image_identity_use_same_parent(self) -> None:
        _, tables, parents = summarize_rows(b"test/PMC12_table_7.xml\n", "structure", "test")
        _, images, image_parents = summarize_rows(b"images/PMC12_table_7.jpg\n", "structure", "images")
        self.assertEqual(tables, images)
        self.assertEqual(parents, image_parents)

    def test_overlap_counts_parents_not_pages(self) -> None:
        observed = overlap({"PMC12", "PMC13"}, {"PMC12", "PMC14"})
        self.assertEqual(observed["count"], 1)
        self.assertEqual(observed["first_ten_ids"], ["PMC12"])
        self.assertEqual(overlap(set(), {"PMC12"})["count"], 0)

    def test_schema_and_encoding_errors_fail_explicitly(self) -> None:
        with self.assertRaisesRegex(ValueError, "unsupported task or split"):
            summarize_rows(b"", "unknown", "test")
        with self.assertRaises(UnicodeDecodeError):
            summarize_rows(b"\xff", "detection", "test")


if __name__ == "__main__":
    unittest.main()
