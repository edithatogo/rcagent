"""Offline boundary checks for the public artifact acquisition helper."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import unittest
import urllib.request
from email.message import Message
from pathlib import Path
from unittest.mock import patch

WORK: Path
SOURCE = Path(__file__).resolve().parents[1] / "acquire.py"
spec = importlib.util.spec_from_file_location("acquisition_under_test", SOURCE)
assert spec is not None and spec.loader is not None
helper = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = helper
spec.loader.exec_module(helper)
PUBLISHER = json.loads(Path(__file__).with_name("publisher-api.json").read_text())
ARTIFACTS = helper.read_manifest(helper.MANIFEST)


class FakeOpener:
    def __init__(self, payload: bytes) -> None:
        self.payload = payload
        self.calls = 0

    def open(self, request: urllib.request.Request, timeout: int) -> io.BytesIO:
        self.calls += 1
        if timeout != 60 or not request.full_url.startswith("https://"):
            raise AssertionError("unexpected download transport parameters")
        return io.BytesIO(self.payload)


class BoundaryChecks(unittest.TestCase):
    def setUp(self) -> None:
        self.work = Path(tempfile.mkdtemp(prefix="check-", dir=WORK))
        self.model = self.work / "model"
        self.model.mkdir()
        self.events = self.work / "events.jsonl"
        self.payload = b"an exact public artifact\n"
        self.artifact = helper.Artifact("small.txt", len(self.payload),
            hashlib.sha256(self.payload).hexdigest(), "publisher-oid", None)

    def acquire(self, payload: bytes) -> None:
        helper.acquire_artifact(self.artifact, self.model, FakeOpener(payload), self.events)

    def failure_observation(self) -> dict[str, object]:
        rows = [json.loads(line) for line in self.events.read_text().splitlines()]
        self.assertEqual([row["status"] for row in rows], ["started", "failed"])
        self.assertFalse((self.model / "small.txt").exists())
        self.assertTrue((self.model / "small.txt.partial").exists())
        return rows[-1]

    def test_exact_stream_commits_only_after_hash_and_size_pass(self) -> None:
        self.acquire(self.payload)
        self.assertEqual((self.model / "small.txt").read_bytes(), self.payload)
        self.assertFalse((self.model / "small.txt.partial").exists())

    def test_oversized_stream_preserves_failure_and_partial(self) -> None:
        with self.assertRaisesRegex(ValueError, "exact byte budget"):
            self.acquire(self.payload + b"too much")
        observation = self.failure_observation()
        self.assertGreater(observation["observed_bytes"], len(self.payload))

    def test_short_stream_preserves_failure_and_partial(self) -> None:
        with self.assertRaisesRegex(ValueError, "size or SHA256 differs"):
            self.acquire(self.payload[:-1])
        self.failure_observation()

    def test_wrong_digest_preserves_failure_and_partial(self) -> None:
        with self.assertRaisesRegex(ValueError, "size or SHA256 differs"):
            self.acquire(b"x" * len(self.payload))
        self.failure_observation()

    def test_eof_past_deadline_is_rejected_before_promotion(self) -> None:
        with patch.object(helper.time, "monotonic", side_effect=[0.0, 1.0, 901.0, 901.0]):
            with self.assertRaisesRegex(TimeoutError, "900-second acquisition budget"):
                self.acquire(self.payload)
        observation = self.failure_observation()
        self.assertEqual(observation["download_seconds"], 901.0)

    def test_existing_artifact_is_never_overwritten(self) -> None:
        target = self.model / "small.txt"
        target.write_bytes(b"existing")
        opener = FakeOpener(self.payload)
        with self.assertRaisesRegex(ValueError, "refusing to overwrite"):
            helper.acquire_artifact(self.artifact, self.model, opener, self.events)
        self.assertEqual(target.read_bytes(), b"existing")
        self.assertEqual(opener.calls, 0)

    def test_low_disk_fails_before_opening_network(self) -> None:
        disk_type = type(shutil.disk_usage(self.work))
        opener = FakeOpener(self.payload)
        with patch.object(helper.shutil, "disk_usage", return_value=disk_type(100, 100, 0)):
            with self.assertRaisesRegex(ValueError, "insufficient disk headroom"):
                helper.acquire_artifact(self.artifact, self.model, opener, self.events)
        self.assertEqual(opener.calls, 0)

    def test_non_https_redirect_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "non-HTTPS redirect refused"):
            helper.HTTPSOnlyRedirect().redirect_request(
                urllib.request.Request("https://huggingface.co"), io.BytesIO(),
                302, "Found", Message(), "http://example.invalid/untrusted")

    def test_manifest_change_is_rejected(self) -> None:
        bad = self.work / "manifest.json"
        bad.write_text("{}\n")
        with self.assertRaisesRegex(ValueError, "historical acquisition manifest identity differs"):
            helper.read_manifest(bad)

    def test_publisher_identity_rights_and_lfs_changes_are_rejected(self) -> None:
        helper.verify_publisher(PUBLISHER, ARTIFACTS)
        edits = [
            ("sha", "different"), ("id", "someone/else"),
            ("private", True), ("gated", True), ("disabled", True),
            ("cardData", {"license": "other"}),
        ]
        for key, value in edits:
            with self.subTest(key=key):
                metadata = copy.deepcopy(PUBLISHER)
                metadata[key] = value
                with self.assertRaises(ValueError):
                    helper.verify_publisher(metadata, ARTIFACTS)
        metadata = copy.deepcopy(PUBLISHER)
        next(row for row in metadata["siblings"] if row["rfilename"] == helper.WEIGHT)["lfs"]["sha256"] = "wrong"
        with self.assertRaisesRegex(ValueError, "publisher LFS identity differs"):
            helper.verify_publisher(metadata, ARTIFACTS)

    def run_cli_shape(self, metadata_only: bool) -> dict[str, object]:
        output = self.work / "output"
        seen: list[str] = []
        def acquired(artifact, model, opener, events):
            seen.append(artifact.filename)
            return {"filename": artifact.filename, "bytes": artifact.size,
                    "sha256": artifact.sha256, "publisher_blob_id": artifact.publisher_blob_id,
                    "publisher_lfs_sha256": artifact.publisher_lfs_sha256}
        argv = [str(SOURCE), "--output", str(output)]
        if metadata_only:
            argv.append("--metadata-only")
        with patch.object(sys, "argv", argv), \
             patch.object(helper.urllib.request, "build_opener", return_value=FakeOpener(json.dumps(PUBLISHER).encode())), \
             patch.object(helper, "acquire_artifact", side_effect=acquired), \
             patch.object(helper.shutil, "disk_usage", return_value=type(shutil.disk_usage(self.work))(10_000_000_000, 0, 10_000_000_000)):
            helper.main()
        receipt = json.loads((output / "acquisition.json").read_text())
        self.assertEqual(len(seen), 11 if metadata_only else 12)
        self.assertEqual(helper.WEIGHT in seen, not metadata_only)
        self.assertFalse(receipt["model_execution"])
        self.assertEqual(receipt["scope"], "metadata-tokenizer-only" if metadata_only else "complete-pinned-inventory")
        return receipt

    def test_metadata_cli_selects_only_the_eleven_admitted_small_files(self) -> None:
        self.run_cli_shape(True)

    def test_full_cli_receipt_preserves_historical_worker_identity(self) -> None:
        receipt = self.run_cli_shape(False)
        old = json.loads(helper.MANIFEST.read_text())
        self.assertEqual(receipt["schema_version"], "timeline-generator-acquisition-1.0")
        for key in ("repo_id", "revision", "license"):
            self.assertEqual(receipt[key], old[key])
        identity = lambda rows: [{key: row[key] for key in ("filename", "bytes", "sha256")} for row in rows]
        self.assertEqual(identity(receipt["artifacts"]), identity(old["artifacts"]))

    def test_cli_failure_retains_partial_and_receipt_without_retry(self) -> None:
        class MetadataThenShortArtifact:
            calls = 0
            def open(self, request, timeout):
                self.calls += 1
                return io.BytesIO(json.dumps(PUBLISHER).encode() if self.calls == 1 else b"short")
        opener = MetadataThenShortArtifact()
        output = self.work / "failed-output"
        with patch.object(sys, "argv", [str(SOURCE), "--output", str(output), "--metadata-only"]), \
             patch.object(helper.urllib.request, "build_opener", return_value=opener):
            with self.assertRaisesRegex(ValueError, "artifact size or SHA256 differs"):
                helper.main()
        failure = json.loads((output / "acquisition-failure.json").read_text())
        self.assertEqual(opener.calls, 2)
        self.assertEqual(failure["phase"], "artifact-acquisition")
        self.assertEqual(failure["verified_artifacts_before_failure"], [])
        self.assertTrue((output / "model/LICENSE.partial").exists())
        self.assertFalse((output / "acquisition.json").exists())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    WORK = args.work.resolve()
    WORK.mkdir(parents=True, exist_ok=False)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BoundaryChecks)
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    print(stream.getvalue())
    receipt = {
        "schema_version": "pinned-acquisition-helper-checks-1.0",
        "tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
        "status": "passed" if result.wasSuccessful() else "failed",
        "checks": unittest.defaultTestLoader.getTestCaseNames(BoundaryChecks),
        "helper_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "test_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "validation_scope": "Offline standard-library transport stubs and synthetic bytes; no network, weights, model load or inference.",
        "full_network_weight_acquisition_exercised": False,
    }
    with args.output.open("x", encoding="utf-8") as output:
        output.write(json.dumps(receipt, indent=2) + "\n")
    raise SystemExit(0 if result.wasSuccessful() else 1)
