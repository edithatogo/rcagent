"""Reproduce the CS1 source/group audit without model calls or corpus publication.

Run from the repository root with PYTHONPATH=. and a verified acquisition receipt.
Both the result directory and raw derived-output directory are created freshly.
"""

from __future__ import annotations

import argparse
import gzip
import json
import platform
import sys
import tempfile
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, object_rows, require_object
from tools.temporal_dataset_admission import REPOSITORY, REVISION, prepare_temporal_nli_ordering


def _json(path: Path, value: JsonObject) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquisition-receipt", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args()
    acquisition_path = Path(args.acquisition_receipt)
    acquisition = require_object(
        json.loads(acquisition_path.read_bytes()), context="acquisition receipt"
    )
    if (
        acquisition.get("status") != "verified"
        or acquisition.get("repository") != REPOSITORY
        or acquisition.get("revision") != REVISION
    ):
        parser.error("a verified exact-upstream acquisition receipt is required")
    source_value = acquisition.get("source_directory")
    if not isinstance(source_value, str):
        parser.error("acquisition receipt needs source_directory")
    source = Path(source_value).resolve()
    repository_root = Path(__file__).resolve().parents[3]
    if source == repository_root or repository_root in source.parents:
        parser.error("source directory must remain outside the repository")
    hashes: dict[str, str] = {}
    for item in object_rows(acquisition.get("attempts")):
        name = item.get("local_filename")
        digest = item.get("sha256")
        if name in ("templates.csv", "cs1_train.csv", "cs1_test.csv"):
            if (
                not isinstance(name, str)
                or not isinstance(digest, str)
                or item.get("status") != "verified"
            ):
                parser.error("invalid source hash record")
            if name in hashes:
                parser.error("duplicate source hash record")
            hashes[name] = digest
    output = Path(args.output_directory)
    output.mkdir(parents=True, exist_ok=False)
    started = perf_counter()
    receipt: JsonObject = {
        "schema_version": "temporal-dataset-audit-execution-1.0",
        "status": "started",
        "started_utc": datetime.now(UTC).isoformat(),
        "command": list(sys.argv),
        "python_version": platform.python_version(),
        "acquisition_receipt_sha256": sha256(acquisition_path.read_bytes()).hexdigest(),
        "reader_sha256": sha256(
            Path("tools/temporal_dataset_admission.py").read_bytes()
        ).hexdigest(),
        "runner_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "uv_lock_sha256": sha256(Path("uv.lock").read_bytes()).hexdigest(),
        "family_limit": 4,
        "model_calls": 0,
        "clinical_qualification": False,
    }
    _json(output / "execution.json", receipt)
    try:
        prepared = prepare_temporal_nli_ordering(source, expected_sha256=hashes, family_limit=4)
        summary = prepared.receipt
        _json(output / "summary.json", summary)
        audit = b"".join(canonical_bytes(row) + b"\n" for row in prepared.audit_records)
        if sha256(audit).hexdigest() != summary["audit_sha256"]:
            raise ValueError("audit serialization disagrees with reader")
        compressed = gzip.compress(audit, mtime=0)
        (output / "row-audit.jsonl.gz").write_bytes(compressed)
        derived = Path(tempfile.mkdtemp(prefix="derived-audit-", dir=source))
        for name, rows in (
            ("producer.jsonl", prepared.producer_records),
            ("scorer.jsonl", prepared.scorer_records),
        ):
            payload = b"".join(canonical_bytes(row) + b"\n" for row in rows)
            (derived / name).write_bytes(payload)
            receipt[name + "_sha256"] = sha256(payload).hexdigest()
        receipt.update(
            status="completed" if summary["structural_development_slice_admitted"] else "held",
            opaque_audit_rows=len(prepared.audit_records),
            opaque_audit_gzip_sha256=sha256(compressed).hexdigest(),
            raw_derived_directory=str(derived),
            structural_development_slice_admitted=summary["structural_development_slice_admitted"],
        )
    except (OSError, ValueError, TypeError, KeyError) as error:
        receipt.update(status="failed", error_type=type(error).__name__, error=str(error))
    receipt["finished_utc"] = datetime.now(UTC).isoformat()
    receipt["duration_seconds"] = perf_counter() - started
    _json(output / "execution.json", receipt)
    print(json.dumps({"status": receipt["status"], "output_directory": str(output)}))
    return 0 if receipt["status"] in ("completed", "held") else 1


if __name__ == "__main__":
    raise SystemExit(main())
