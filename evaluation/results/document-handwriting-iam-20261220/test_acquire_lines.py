"""In-memory tests for archive acquisition bounds; no network or OCR."""
import hashlib
import io
import unittest

from acquire_lines import DigestReader


class ArchiveBoundTests(unittest.TestCase):
    def test_complete_stream_identity_and_tail_are_preserved(self):
        raw = b"header" + b"payload" + b"tail"
        reader = DigestReader(io.BytesIO(raw), len(raw), 30)
        self.assertEqual(reader.read(6), b"header")
        while reader.read(3):
            pass
        self.assertEqual(reader.bytes_read, len(raw))
        self.assertEqual(reader.sha.hexdigest(), hashlib.sha256(raw).hexdigest())

    def test_oversized_stream_is_rejected(self):
        reader = DigestReader(io.BytesIO(b"12345"), 4, 30)
        with self.assertRaisesRegex(ValueError, "byte limit"):
            reader.read(5)


if __name__ == "__main__":
    unittest.main()
