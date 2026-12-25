"""Verify the already installed pinned post runtime; no model or parser runs."""
from __future__ import annotations

import base64
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
ENV = Path("/tmp/rcagent-doclang-native-20261220-attempt2/venv")


def main() -> None:
    started = time.perf_counter()
    lock = REPO / "evaluation/results/granite-docling-500m-20261202/requirements-post.lock"
    expected = dict(re.findall(r"^([a-z0-9-]+)==([^\s]+)", lock.read_text(), re.MULTILINE))
    site = ENV / "lib/python3.12/site-packages"
    distributions = sorted(importlib.metadata.distributions(path=[str(site)]),
                           key=lambda item: item.metadata["Name"].lower())
    rows = []
    mismatches = []
    for dist in distributions:
        name = re.sub(r"[-_.]+", "-", dist.metadata["Name"].lower())
        checked = 0
        unbound = 0
        record = None
        for item in dist.files or []:
            path = Path(dist.locate_file(item)).resolve()
            if not path.is_relative_to(ENV):
                raise RuntimeError("distribution file leaves optional environment")
            if str(item).endswith(".dist-info/RECORD"):
                record = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                          "bytes": path.stat().st_size}
            if item.hash is None:
                unbound += 1
                continue
            raw = path.read_bytes()
            measured = base64.urlsafe_b64encode(hashlib.new(item.hash.mode, raw).digest()).rstrip(b"=").decode()
            if measured != item.hash.value or (item.size is not None and len(raw) != item.size):
                mismatches.append({"distribution": name, "path": str(item)})
            checked += 1
        rows.append({"name": name, "version": dist.version, "record": record,
                     "record_hashed_files_checked": checked, "unhashed_record_entries": unbound})
    observed = {row["name"]: row["version"] for row in rows}
    if observed != expected or mismatches:
        raise RuntimeError("installed distribution identities do not match locked runtime")
    files = {}
    for relative in ["docling_core/transforms/deserializer/doclang.py",
                     "docling_core/types/doc/document.py",
                     "docling_core/types/doc/items/table/table_data.py"]:
        path = site / relative
        raw = path.read_bytes()
        files[relative] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                           "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
    result = {
        "schema_version": "doclang-native-runtime-inventory-1.0",
        "run_id": "doclang-native-20261220-attempt2",
        "python": sys.version, "platform": platform.platform(),
        "python_executable": str(Path(sys.executable).resolve()),
        "python_executable_sha256": hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest(),
        "lock_sha256": hashlib.sha256(lock.read_bytes()).hexdigest(),
        "distribution_count": len(rows), "distributions": rows,
        "record_hashed_files_checked": sum(row["record_hashed_files_checked"] for row in rows),
        "record_hash_mismatches": mismatches, "source_files": files,
        "elapsed_seconds": time.perf_counter() - started,
        "models_loaded": 0, "native_deserializer_calls": 0,
        "scope": "Installed-file integrity and package identity before native execution; not external execution attestation."
    }
    with (HERE / "runtime-inventory.json").open("x") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in
                      ["distribution_count", "record_hashed_files_checked", "record_hash_mismatches",
                       "source_files", "elapsed_seconds"]}), flush=True)


if __name__ == "__main__":
    main()
