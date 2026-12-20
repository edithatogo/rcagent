"""Reacquire exactly the historical public inventory without importing model code.

The metadata-only mode is for local tokenizer preparation. The full mode is
intended for the separately authorised free public CPU runner. No mode loads
model weights into a model or performs inference.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from email.message import Message
from pathlib import Path
from typing import IO, cast

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "evaluation/results/timeline-generator-20261213/setup/acquisition.json"
REPOSITORY = "Qwen/Qwen3.5-0.8B"
REVISION = "2fc06364715b967f1860aea9cf38778875588b17"
MANIFEST_SHA256 = "42058dab1645ababf1db07265549e75ddbd18ce8d68f13fac4f16b9d2b5f2432"
WEIGHT = "model.safetensors-00001-of-00001.safetensors"
TOTAL_BYTES = 1_769_978_895
HEADROOM_BYTES = 268_435_456
CHUNK_BYTES = 1_048_576
MAX_METADATA_BYTES = 4_194_304
API = f"https://huggingface.co/api/models/{REPOSITORY}/revision/{REVISION}?blobs=true"


def mapping(value: object) -> dict[str, object]:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise ValueError("expected string-keyed JSON object")
    return cast(dict[str, object], value)


def sequence(value: object) -> list[object]:
    if not isinstance(value, list):
        raise ValueError("expected JSON array")
    return cast(list[object], value)


def text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("expected JSON string")
    return value


def integer(value: object) -> int:
    if type(value) is not int:
        raise ValueError("expected JSON integer")
    return value


def write(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def event(path: Path, value: object) -> None:
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(value, ensure_ascii=False) + "\n")
        stream.flush()


class HTTPSOnlyRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: Message,
        newurl: str,
    ) -> urllib.request.Request | None:
        if urllib.parse.urlsplit(newurl).scheme != "https":
            raise ValueError("non-HTTPS redirect refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


@dataclass(frozen=True)
class Artifact:
    filename: str
    size: int
    sha256: str
    publisher_blob_id: str
    publisher_lfs_sha256: str | None


def read_manifest(path: Path) -> list[Artifact]:
    with path.open("rb") as stream:
        raw = stream.read(MAX_METADATA_BYTES + 1)
    if len(raw) > MAX_METADATA_BYTES or hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError("historical acquisition manifest identity differs")
    manifest = mapping(json.loads(raw))
    if (manifest["repo_id"], manifest["revision"], manifest["license"]) != (
        REPOSITORY, REVISION, "Apache-2.0"
    ):
        raise ValueError("historical publisher identity differs")
    artifacts: list[Artifact] = []
    for value in sequence(manifest["artifacts"]):
        row = mapping(value)
        lfs = row["publisher_lfs_sha256"]
        artifacts.append(Artifact(
            text(row["filename"]), integer(row["bytes"]), text(row["sha256"]),
            text(row["publisher_blob_id"]), None if lfs is None else text(lfs),
        ))
    if len(artifacts) != 12 or sum(row.size for row in artifacts) != TOTAL_BYTES:
        raise ValueError("historical inventory size differs")
    if len({row.filename for row in artifacts}) != 12:
        raise ValueError("historical inventory has duplicate names")
    if any(Path(row.filename).name != row.filename for row in artifacts):
        raise ValueError("historical inventory filename is not a basename")
    return artifacts


def request(url: str) -> urllib.request.Request:
    return urllib.request.Request(url, headers={
        "User-Agent": "rcagent-research-artifact-acquisition/1.0",
        "Accept-Encoding": "identity",
    })


def verify_publisher(metadata: dict[str, object], artifacts: list[Artifact]) -> None:
    if metadata["id"] != REPOSITORY or metadata["sha"] != REVISION:
        raise ValueError("current publisher identity differs")
    if metadata.get("private") is not False or metadata.get("gated") is not False:
        raise ValueError("model is no longer public and ungated")
    if metadata.get("disabled", False) is not False:
        raise ValueError("model is disabled")
    if mapping(metadata["cardData"]).get("license") != "apache-2.0":
        raise ValueError("current public licence differs")
    rows: dict[str, dict[str, object]] = {}
    for value in sequence(metadata["siblings"]):
        row = mapping(value)
        name = text(row["rfilename"])
        if name in rows:
            raise ValueError("current publisher inventory has duplicate names")
        rows[name] = row
    for artifact in artifacts:
        row = rows[artifact.filename]
        if row["size"] != artifact.size or row["blobId"] != artifact.publisher_blob_id:
            raise ValueError("publisher file identity differs: " + artifact.filename)
        lfs = row.get("lfs")
        if artifact.publisher_lfs_sha256 is None:
            if lfs is not None:
                raise ValueError("unexpected LFS metadata: " + artifact.filename)
        elif (mapping(lfs).get("sha256"), mapping(lfs).get("size")) != (
            artifact.publisher_lfs_sha256, artifact.size
        ):
            raise ValueError("publisher LFS identity differs: " + artifact.filename)


def acquire_artifact(
    artifact: Artifact,
    model: Path,
    opener: urllib.request.OpenerDirector,
    events: Path,
) -> dict[str, object]:
    target = model / artifact.filename
    partial = model / (artifact.filename + ".partial")
    if target.exists() or partial.exists():
        raise ValueError("refusing to overwrite an existing acquisition")
    if shutil.disk_usage(model).free < artifact.size + HEADROOM_BYTES:
        raise ValueError("insufficient disk headroom before acquisition")
    url = f"https://huggingface.co/{REPOSITORY}/resolve/{REVISION}/{artifact.filename}"
    began = time.monotonic()
    size = 0
    digest = hashlib.sha256()
    event(events, {"status": "started", "filename": artifact.filename,
                   "expected_bytes": artifact.size, "sha256": artifact.sha256})
    try:
        with opener.open(request(url), timeout=60) as source, partial.open("xb") as stream:
            while chunk := source.read(CHUNK_BYTES):
                if time.monotonic() - began > 900:
                    raise TimeoutError("artifact exceeded the 900-second acquisition budget")
                size += len(chunk)
                digest.update(chunk)
                if size > artifact.size:
                    raise ValueError("artifact exceeded the exact byte budget")
                stream.write(chunk)
        if time.monotonic() - began > 900:
            raise TimeoutError("artifact exceeded the 900-second acquisition budget")
        actual = digest.hexdigest()
        if size != artifact.size or actual != artifact.sha256:
            raise ValueError("artifact size or SHA256 differs")
        partial.rename(target)
    except Exception as exc:
        event(events, {"status": "failed", "filename": artifact.filename,
                       "error_type": type(exc).__name__,
                       "error_message": str(exc) if isinstance(exc, (ValueError, TimeoutError)) else None,
                       "observed_bytes": size,
                       "observed_sha256": digest.hexdigest(),
                       "partial_retained": partial.exists(),
                       "download_seconds": time.monotonic() - began})
        raise
    result: dict[str, object] = {
        "filename": artifact.filename, "url": url, "bytes": size,
        "sha256": actual, "publisher_blob_id": artifact.publisher_blob_id,
        "publisher_lfs_sha256": artifact.publisher_lfs_sha256,
        "download_seconds": time.monotonic() - began,
    }
    event(events, {"status": "verified", **result})
    print(json.dumps({"acquired": artifact.filename, "bytes": size, "sha256": actual}), flush=True)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metadata-only", action="store_true")
    args = parser.parse_args()
    work: Path = args.output.resolve()
    work.mkdir(parents=True, exist_ok=False)
    model = work / "model"
    model.mkdir()
    began = time.monotonic()
    observations: list[dict[str, object]] = []
    phase = "manifest-validation"
    write(work / "acquisition-start.json", {
        "started_at_utc": datetime.now(UTC).isoformat(), "repo_id": REPOSITORY,
        "revision": REVISION, "metadata_only": args.metadata_only,
        "historical_manifest_sha256": MANIFEST_SHA256,
        "headroom_bytes": HEADROOM_BYTES, "chunk_bytes": CHUNK_BYTES,
        "model_loaded": False, "inference_calls": 0,
    })
    try:
        artifacts = read_manifest(MANIFEST)
        selected = [row for row in artifacts if not args.metadata_only or row.filename != WEIGHT]
        if shutil.disk_usage(work).free < sum(row.size for row in selected) + HEADROOM_BYTES:
            raise ValueError("insufficient disk for the full selected artifact inventory")
        phase = "publisher-metadata"
        opener = urllib.request.build_opener(HTTPSOnlyRedirect())
        with opener.open(request(API), timeout=60) as response:
            raw = response.read(MAX_METADATA_BYTES + 1)
        if len(raw) > MAX_METADATA_BYTES:
            raise ValueError("publisher metadata exceeds byte bound")
        metadata = mapping(json.loads(raw))
        write(work / "publisher-api.json", metadata)
        verify_publisher(metadata, artifacts)
        phase = "artifact-acquisition"
        for artifact in selected:
            observations.append(acquire_artifact(artifact, model, opener, work / "artifact-events.jsonl"))
    except Exception as exc:
        write(work / "acquisition-failure.json", {
            "schema_version": "pinned-model-acquisition-failure-1.0", "phase": phase,
            "failed_at_utc": datetime.now(UTC).isoformat(), "error_type": type(exc).__name__,
            "http_status": exc.code if isinstance(exc, urllib.error.HTTPError) else None,
            "error_message": str(exc) if isinstance(exc, (ValueError, TimeoutError)) else None,
            "verified_artifacts_before_failure": observations,
            "total_seconds": time.monotonic() - began,
            "model_loaded": False, "inference_calls": 0,
        })
        raise
    receipt = {
        "schema_version": "cognitive-autopsy-metadata-acquisition-1.0" if args.metadata_only
        else "timeline-generator-acquisition-1.0",
        "repo_id": REPOSITORY, "revision": REVISION, "license": "Apache-2.0", "api_url": API,
        "retrieved_at_utc": datetime.now(UTC).isoformat(), "artifacts": observations,
        "total_bytes": sum(integer(row["bytes"]) for row in observations),
        "total_seconds": time.monotonic() - began, "model_execution": False,
        "distribution": "Public artifacts held outside Git; no weights committed.",
        "scope": "metadata-tokenizer-only" if args.metadata_only else "complete-pinned-inventory",
        "historical_manifest_sha256": MANIFEST_SHA256,
    }
    write(work / "acquisition.json", receipt)


if __name__ == "__main__":
    main()
