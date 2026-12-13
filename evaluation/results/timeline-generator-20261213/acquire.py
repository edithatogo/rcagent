"""Acquire the official pinned public Qwen model without repository code."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

REPOSITORY = "Qwen/Qwen3.5-0.8B"
REVISION = "2fc06364715b967f1860aea9cf38778875588b17"
WEIGHT = "model.safetensors-00001-of-00001.safetensors"
WEIGHT_BYTES = 1_746_942_600
WEIGHT_SHA256 = "04b1c301231dd422b8860db31311ab2721511346a32cb1e079c4c4e5f1fe4696"
FILES = (
    "LICENSE",
    "README.md",
    "chat_template.jinja",
    "config.json",
    "merges.txt",
    WEIGHT,
    "model.safetensors.index.json",
    "preprocessor_config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "video_preprocessor_config.json",
    "vocab.json",
)


def write(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(exist_ok=False, parents=True)
    model = work / "model"
    model.mkdir()
    api = f"https://huggingface.co/api/models/{REPOSITORY}/revision/{REVISION}?blobs=true"
    with urllib.request.urlopen(api, timeout=60) as response:
        metadata = json.load(response)
    if (
        metadata["id"] != REPOSITORY
        or metadata["sha"] != REVISION
        or metadata["gated"] is not False
        or metadata["cardData"]["license"] != "apache-2.0"
    ):
        raise ValueError("publisher identity or public licence differs")
    rows = {row["rfilename"]: row for row in metadata["siblings"]}
    if rows[WEIGHT]["lfs"] != {
        "sha256": WEIGHT_SHA256,
        "size": WEIGHT_BYTES,
        "pointerSize": 135,
    }:
        raise ValueError("publisher weight identity differs")
    total = sum(rows[name]["size"] for name in FILES)
    if total > 1_800_000_000 or shutil.disk_usage(work).free < total + 1_000_000_000:
        raise ValueError("acquisition exceeds fixed disk or payload budget")
    write(work / "publisher-api.json", metadata)
    write(
        work / "acquisition-start.json",
        {
            "started_utc": datetime.now(UTC).isoformat(),
            "api_url": api,
            "revision": REVISION,
            "files": list(FILES),
            "expected_total_bytes": total,
            "weights_budget_bytes": 1_800_000_000,
            "model_execution": False,
        },
    )
    observations = []
    began = time.perf_counter()
    for name in FILES:
        row = rows[name]
        url = f"https://huggingface.co/{REPOSITORY}/resolve/{REVISION}/{name}"
        digest = hashlib.sha256()
        git_digest = hashlib.sha1(b"blob " + str(row["size"]).encode() + b"\0")
        size = 0
        started = time.perf_counter()
        with urllib.request.urlopen(url, timeout=60) as source, (model / name).open("xb") as target:
            while chunk := source.read(4 * 1024 * 1024):
                size += len(chunk)
                if size > row["size"]:
                    raise ValueError("artifact exceeded publisher size")
                target.write(chunk)
                digest.update(chunk)
                git_digest.update(chunk)
        actual = digest.hexdigest()
        if size != row["size"]:
            raise ValueError("artifact size mismatch")
        if "lfs" in row:
            if actual != row["lfs"]["sha256"]:
                raise ValueError("artifact LFS SHA256 mismatch")
        elif git_digest.hexdigest() != row["blobId"]:
            raise ValueError("artifact Git blob identity mismatch")
        observation = {
            "filename": name,
            "url": url,
            "bytes": size,
            "sha256": actual,
            "publisher_blob_id": row["blobId"],
            "publisher_lfs_sha256": row.get("lfs", {}).get("sha256"),
            "download_seconds": time.perf_counter() - started,
        }
        observations.append(observation)
        print(json.dumps({"downloaded": name, "bytes": size, "sha256": actual}), flush=True)
    write(
        work / "acquisition.json",
        {
            "schema_version": "timeline-generator-acquisition-1.0",
            "repo_id": REPOSITORY,
            "revision": REVISION,
            "license": "Apache-2.0",
            "api_url": api,
            "retrieved_at_utc": datetime.now(UTC).isoformat(),
            "artifacts": observations,
            "total_bytes": sum(row["bytes"] for row in observations),
            "total_seconds": time.perf_counter() - began,
            "model_execution": False,
            "distribution": "Public model and licence held outside Git; no weights committed.",
        },
    )


if __name__ == "__main__":
    main()
