"""Freeze the separate postprocessor identity before parsing model output."""
from __future__ import annotations

import base64
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import time

from experiment import digest_file
from postprocess import OPTIONS, RAW_SHA256

ROOT = Path(__file__).resolve().parent


def main() -> None:
    target = ROOT / "receipts/post-preregistered-manifest.json"
    if target.exists():
        raise RuntimeError("postprocessing preregistration already exists")
    distributions = []
    for dist in sorted(importlib.metadata.distributions(), key=lambda value: value.metadata["Name"].lower()):
        files = size = 0
        record_sha256 = None
        for item in dist.files or []:
            path = Path(dist.locate_file(item))
            if str(item).endswith(".dist-info/RECORD"):
                record_sha256 = digest_file(path)
            if item.hash is not None:
                if item.hash.mode != "sha256":
                    raise RuntimeError("unhandled package file hash algorithm")
                actual = base64.urlsafe_b64encode(bytes.fromhex(digest_file(path))).decode().rstrip("=")
                if actual != item.hash.value:
                    raise RuntimeError("installed RECORD file mismatch")
                files += 1
                size += path.stat().st_size
        distributions.append({"name": dist.metadata["Name"], "version": dist.version,
                              "record_sha256": record_sha256, "verified_files": files, "verified_bytes": size})
    versions = {row["name"]: row["version"] for row in distributions}
    if versions["docling-core"] != "2.109.0" or versions["doclang"] != "0.10.1":
        raise RuntimeError("postprocessor identity mismatch")
    if {name.lower() for name in versions} & {"torch", "transformers", "torchvision"}:
        raise RuntimeError("postprocessing environment unexpectedly contains model runtime")
    inventory = ROOT / "receipts/post-installed-distributions.json"
    inventory.write_text(json.dumps(distributions, indent=2) + "\n")
    manifest = {
        "schema": "scratch-granite-post-preregistered-1.0",
        "frozen_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "purpose": "inspect already-generated DocLang with maintained upstream code; no inference changes",
        "python_version": platform.python_version(), "versions": versions,
        "requirements_lock_sha256": digest_file(ROOT / "requirements-post.lock"),
        "installed_distributions_receipt_sha256": digest_file(inventory),
        "upstream_deserializer_source_sha256": digest_file(ROOT / ".post-venv/lib/python3.12/site-packages/docling_core/transforms/deserializer/doclang.py"),
        "raw_input_sha256": RAW_SHA256, "parser_options": OPTIONS,
        "only_input_transformation": "remove exactly one terminal <|end_of_text|> token",
        "budget": {"wall_seconds": 60, "rss_bytes": 1_610_612_736,
                   "available_memory_reserve_bytes": 1_073_741_824,
                   "disk_free_reserve_bytes": 4_294_967_296, "output_file_bytes": 65_536},
        "script_sha256": {name: digest_file(ROOT / name) for name in
                          ("postprocess.py", "freeze_post.py", "supervise_post.py", "setup_post.py")},
        "network": "same kernel seccomp socket/socketpair/connect denial and minimal allowlisted environment",
        "inference_preregistration_sha256": digest_file(ROOT / "receipts/preregistered-manifest.json"),
        "inference_rerun": False, "pixel_alignment_admitted": False,
        "evaluation": "read frozen reference only after producer exit; literal text/item-order check, one shared page"}
    payload = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode()
    target.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    (ROOT / "receipts/post-preregistered-manifest.sha256").write_text(digest + "\n")
    for path in (target, ROOT / "receipts/post-preregistered-manifest.sha256", *(ROOT / name for name in manifest["script_sha256"])):
        path.chmod(0o444)
    print(json.dumps({"status": "postprocessing_frozen", "manifest_sha256": digest,
                      "packages": len(distributions), "verified_files": sum(x["verified_files"] for x in distributions)}))


if __name__ == "__main__":
    main()
