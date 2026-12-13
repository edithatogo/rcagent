"""Acquire the public author-linked archive with a strict byte budget.

The output directory must be outside the repository. Existing files are never
overwritten. The immutable archive digest identifies the observed payload; the
publisher download itself is not a version-addressed URL.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit


def write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    plan_bytes = (root / "inspection-plan.json").read_bytes()
    plan = json.loads(plan_bytes)
    output = args.output.resolve()
    repository = root.parents[2]
    if output == repository or repository in output.parents:
        raise ValueError("Raw archive must remain outside the repository")
    output.mkdir(parents=True, exist_ok=False)
    started = datetime.now(UTC).isoformat()
    plan_sha = hashlib.sha256(plan_bytes).hexdigest()
    script_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    write_json(
        output / "start.json",
        {"started_at_utc": started, "plan_sha256": plan_sha, "script_sha256": script_sha},
    )
    url = plan["source_download"]
    maximum = plan["maximum_archive_bytes"]
    request = urllib.request.Request(
        url, headers={"User-Agent": "rcagent-public-dataset-research/1.0"}
    )
    before = time.monotonic()
    digest = hashlib.sha256()
    size = 0
    archive = output / "MAVEN_ERE.zip"
    with urllib.request.urlopen(request, timeout=60) as response:
        advertised = response.headers.get("Content-Length")
        if advertised is not None and int(advertised) > maximum:
            raise ValueError("Advertised archive exceeds budget")
        content_type = response.headers.get("Content-Type")
        final_host = urlsplit(response.url).hostname
        with archive.open("xb") as stream:
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                if size > maximum:
                    raise ValueError("Archive exceeds byte budget")
                digest.update(chunk)
                stream.write(chunk)
    with archive.open("rb") as stream:
        if stream.read(4) != b"PK\x03\x04":
            raise ValueError("Response is not a ZIP archive")
    if advertised is not None and size != int(advertised):
        raise ValueError("Response length differs from Content-Length")
    receipt = {
        "schema_version": "maven-ere-acquisition-1.0",
        "started_at_utc": started,
        "ended_at_utc": datetime.now(UTC).isoformat(),
        "plan_sha256": plan_sha,
        "script_sha256": script_sha,
        "source_repository_revision": plan["source_revision"],
        "source_download": url,
        "final_host": final_host,
        "content_type": content_type,
        "content_length_header": advertised,
        "archive_bytes": size,
        "archive_sha256": digest.hexdigest(),
        "elapsed_seconds": time.monotonic() - before,
        "version_addressed_download": False,
        "raw_data_in_repository": False,
    }
    write_json(output / "acquisition.json", receipt)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
