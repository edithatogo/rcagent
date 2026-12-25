"""Regression for the fixed-file research audit boundary, using synthetic bytes only."""
from __future__ import annotations

import csv
import pathlib
import subprocess
import sys
import tempfile
import unittest

AUDIT = pathlib.Path(__file__).with_name("audit_original_ms_train_v2.py")
MARKER = "AUTHORIZED_SYNTHETIC_FIXTURE"
EXPECTED_BYTES = 4682637

class PinnedSourceGuard(unittest.TestCase):
    def check_rejection(self, *, optimized: bool, oversized: bool) -> None:
        self.assertTrue(AUDIT.is_file(), "audit script must exist before its guard is tested")
        with tempfile.TemporaryDirectory(prefix="medec-audit-guard-") as directory:
            source = pathlib.Path(directory) / "wrong.csv"
            with source.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["Text ID","Text","Sentences","Error Flag","Error Type","Error Sentence ID","Error Sentence","Corrected Sentence","Corrected Text"])
                writer.writerow(["synthetic-case",MARKER,"0 "+MARKER,"0","NA","-1","NA","NA","NA"])
            data = source.read_bytes()
            source.write_bytes(data + b"\n" * (EXPECTED_BYTES + int(oversized) - len(data)))
            command = [sys.executable] + (["-O"] if optimized else []) + [str(AUDIT),str(source)]
            result = subprocess.run(command, capture_output=True, text=True, timeout=20, check=False)
            self.assertNotEqual(result.returncode,0,"wrong pinned source was accepted")
            self.assertEqual(result.stdout,"")
            self.assertNotIn(MARKER,result.stderr)

    def test_changed_source_rejected_normal_python(self) -> None:
        self.check_rejection(optimized=False,oversized=False)

    def test_changed_source_rejected_optimized_python(self) -> None:
        self.check_rejection(optimized=True,oversized=False)

    def test_oversized_source_rejected_normal_python(self) -> None:
        self.check_rejection(optimized=False,oversized=True)

    def test_oversized_source_rejected_optimized_python(self) -> None:
        self.check_rejection(optimized=True,oversized=True)

if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        AUDIT = pathlib.Path(sys.argv.pop(1)).resolve()
    unittest.main()
