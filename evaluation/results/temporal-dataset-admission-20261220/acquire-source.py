"""Acquire only the six frozen public CC0 source objects for the TC03 audit.

Usage from the repository root:
  .venv/bin/python evaluation/results/temporal-dataset-admission-20261220/acquire-source.py \
      --raw-root /absolute/path/outside/repository --receipt /new/acquisition.json

The receipt is created exclusively before network work. A failed attempt remains
recorded; reruns require a new receipt path. No upstream program is executed.
"""

from __future__ import annotations

import argparse
import http.client
import json
import platform
import sys
import tempfile
from datetime import UTC, datetime
from hashlib import sha1, sha256
from pathlib import Path
from time import perf_counter

REPOSITORY = "kunalkukreja21/temporal-expressions-evaluation-lm"
REVISION = "384ebf53ed5b4c53cc035c5f48d4d4693c06c509"
SOURCES = (
    ("LICENSE", "0e259d42c996742e9e3cba14c677129b2c1b6311", 7048),
    ("README.md", "e2bb53585c24cea1ba6343c789ed23651a19ea42", 872),
    ("code/cs1.py", "9757831f787648f132bf92758883a40d42bdde36", 17092),
    ("data/templates.csv", "d28128754dbac7ecd19412289bc68c9dc1c9601b", 14451),
    ("data/cs1_train.csv", "4b218770e85203e841239bc057fa8971fa003037", 2691713),
    ("data/cs1_test.csv", "ca4b87fee60df97f5cbe0f16cc13932a7ce8630a", 996289),
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-root", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    raw_root = Path(args.raw_root).resolve()
    repo_root = Path(__file__).resolve().parents[3]
    if raw_root == repo_root or repo_root in raw_root.parents:
        parser.error("raw-root must remain outside the repository")
    raw_root.mkdir(parents=True, exist_ok=True)
    started = perf_counter()
    source_directory = Path(tempfile.mkdtemp(prefix="cs1-frozen-", dir=raw_root))
    attempts: list[dict[str, object]] = []
    receipt: dict[str, object] = {
        "schema_version": "temporal-source-acquisition-1.0",
        "repository": REPOSITORY,
        "revision": REVISION,
        "license": "CC0-1.0",
        "python_version": platform.python_version(),
        "started_utc": datetime.now(UTC).isoformat(),
        "source_directory": str(source_directory),
        "command": sys.argv,
        "acquisition_script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "status": "started",
        "attempts": attempts,
        "model_calls": 0,
        "clinical_rows_fetched": 0,
    }
    with Path(args.receipt).open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2)
        stream.write("\n")
    for source, expected_blob, expected_bytes in SOURCES:
        url_path = f"/{REPOSITORY}/{REVISION}/{source}"
        attempt: dict[str, object] = {
            "source_path": source,
            "url": f"https://raw.githubusercontent.com{url_path}",
            "expected_git_blob": expected_blob,
            "expected_bytes": expected_bytes,
            "status": "started",
        }
        attempts.append(attempt)
        connection = http.client.HTTPSConnection("raw.githubusercontent.com", timeout=30)
        try:
            connection.request("GET", url_path)
            response = connection.getresponse()
            attempt["http_status"] = response.status
            if response.status != 200:
                raise ValueError("non-success HTTP response")
            payload = response.read(expected_bytes + 1)
            target = source_directory / Path(source).name
            with target.open("xb") as stream:
                stream.write(payload)
            # Git SHA-1 is used only as the publisher's existing object identifier.
            blob = sha1(
                f"blob {len(payload)}\0".encode() + payload, usedforsecurity=False
            ).hexdigest()
            attempt.update(
                observed_bytes=len(payload),
                observed_git_blob=blob,
                sha256=sha256(payload).hexdigest(),
                local_filename=target.name,
            )
            if len(payload) != expected_bytes or blob != expected_blob:
                raise ValueError("publisher file identity mismatch")
            attempt["status"] = "verified"
        except (OSError, http.client.HTTPException, ValueError) as error:
            attempt.update(status="failed", error_type=type(error).__name__, error=str(error))
            receipt["status"] = "failed"
            break
        finally:
            connection.close()
    else:
        receipt["status"] = "verified"
    receipt["finished_utc"] = datetime.now(UTC).isoformat()
    receipt["duration_seconds"] = perf_counter() - started
    receipt["unattempted_source_paths"] = [row[0] for row in SOURCES[len(attempts) :]]
    Path(args.receipt).write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "source_directory": str(source_directory)}))
    return 0 if receipt["status"] == "verified" else 1


if __name__ == "__main__":
    raise SystemExit(main())
