"""Download one explicit pinned model allowlist and verify publisher identities."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
REPO = "ibm-granite/granite-docling-v2-500m"
REVISION = "54ee27705cf09546fe711a6641a30fc65db52bf9"
ALLOWLIST = ("config.json", "processor_config.json", "generation_config.json", "chat_template.jinja",
             "tokenizer_config.json", "tokenizer.json", "model.safetensors")
MAX_TOTAL = 1_200_000_000
MIN_FREE = 4 * 1024**3


def get_metadata() -> dict:
    url = "https://huggingface.co/api/models/" + REPO + "/revision/" + REVISION + "?blobs=true"
    with urllib.request.urlopen(url, timeout=30) as response:
        raw = response.read(1_000_001)
    if len(raw) > 1_000_000:
        raise RuntimeError("metadata bound exceeded")
    obj = json.loads(raw)
    if obj["id"] != REPO or obj["sha"] != REVISION or obj["gated"] is not False:
        raise RuntimeError("publisher identity or accessibility changed")
    (ROOT / "source-review/model-api.json").write_bytes(raw)
    return obj


def main() -> None:
    receipts = []
    started = time.time()
    failure = None
    try:
        metadata = get_metadata()
        index = {row["rfilename"]: row for row in metadata["siblings"]}
        expected_total = sum(index[name]["size"] for name in ALLOWLIST)
        if expected_total > MAX_TOTAL or shutil.disk_usage(ROOT).free - expected_total < MIN_FREE:
            raise RuntimeError("model acquisition exceeds fixed size/reserve budget")
        for name in ALLOWLIST:
            row = index[name]
            expected_size = row["size"]
            expected_lfs = row.get("lfs", {}).get("sha256")
            expected_blob = row.get("blobId")
            target = ROOT / "model" / name
            if target.exists():
                raise RuntimeError("refusing to overwrite existing model artifact: " + name)
            partial = target.with_suffix(target.suffix + ".part")
            url = "https://huggingface.co/" + REPO + "/resolve/" + REVISION + "/" + name
            sha256 = hashlib.sha256()
            blob = hashlib.sha1(b"blob " + str(expected_size).encode() + b"\0")
            written = 0
            print(json.dumps({"artifact": name, "status": "started", "expected_bytes": expected_size}), flush=True)
            with urllib.request.urlopen(url, timeout=45) as response, partial.open("xb") as stream:
                while chunk := response.read(1024 * 1024):
                    written += len(chunk)
                    if written > expected_size or time.time() - started > 360:
                        raise RuntimeError("artifact size or total download time bound exceeded")
                    if shutil.disk_usage(ROOT).free < MIN_FREE:
                        raise RuntimeError("disk reserve below 4 GiB")
                    stream.write(chunk)
                    sha256.update(chunk)
                    blob.update(chunk)
            observed = sha256.hexdigest()
            if written != expected_size:
                raise RuntimeError("artifact size mismatch: " + name)
            if expected_lfs:
                if observed != expected_lfs:
                    raise RuntimeError("LFS SHA256 mismatch: " + name)
                verification = "publisher_lfs_sha256_matched_locally"
            else:
                if not expected_blob or blob.hexdigest() != expected_blob:
                    raise RuntimeError("Git blob SHA1 mismatch: " + name)
                verification = "publisher_git_blob_sha1_matched_locally_sha256_recorded"
            partial.rename(target)
            entry = {"filename": name, "url": url, "bytes": written, "sha256": observed,
                     "publisher_lfs_sha256": expected_lfs, "publisher_git_blob_sha1": expected_blob,
                     "verification": verification}
            receipts.append(entry)
            print(json.dumps({"artifact": name, "status": "verified", "bytes": written}), flush=True)
        config = json.loads((ROOT / "model/config.json").read_text())
        if config.get("model_type") != "granite_docling" or "auto_map" in config:
            raise RuntimeError("unexpected model architecture or remote-code mapping")
    except Exception as exc:
        failure = type(exc).__name__ + ": " + str(exc)
        print(json.dumps({"failure": failure}), flush=True)
    receipt = {"schema": "scratch-granite-artifacts-1.0", "repo_id": REPO,
               "revision": REVISION, "files": receipts, "failure": failure,
               "wall_seconds": time.time() - started, "model_executed": False,
               "allowlist": list(ALLOWLIST), "max_total_bytes": MAX_TOTAL,
               "disk_reserve_bytes": MIN_FREE}
    (ROOT / "receipts/artifacts.json").write_text(json.dumps(receipt, indent=2) + "\n")
    if failure:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
