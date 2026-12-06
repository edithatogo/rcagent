"""Observe installed CTG native dependencies and bounded synthetic execution.

Research evidence only; not a wheel installer, general PDF worker or sandbox.
"""
from __future__ import annotations

import argparse
import base64
import itertools
import json
import os
import platform
import resource
import subprocess
import sys
import tempfile
import time
from hashlib import sha256
from importlib.metadata import distribution
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXPECTED = "ac2d2cc78baa0590df62d5ad453a98bcee28b7df474bf51e1e664ae453b6a300"
PROFILES = (
    ("pypdfium2", "5.8.0", "52cc8bb9f63112805b8107aac50fd14f2b9d8d7b47e31847f54950771a10fcb0", 71),
    ("Pillow", "12.3.0", "56c05f211bd853e95f0556dc42ec9d5c28934dc4dafa344cbbcc9c1f3c04ba9d", 142),
)
LIMITS = {"cpu_seconds": 30, "address_space_bytes": 512 * 1024 * 1024,
          "output_file_bytes": 1024 * 1024, "core_bytes": 0, "wall_seconds": 60}


def digest(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def inventory() -> list[dict]:
    observations = []
    for name, version, record_sha, count in PROFILES:
        dist = distribution(name)
        record = dist.read_text("RECORD")
        if dist.version != version or record is None or digest(record.encode()) != record_sha:
            raise ValueError("installed RECORD identity mismatch")
        files = dist.files
        if files is None:
            raise ValueError("missing file inventory")
        native, notices, unhashed = [], [], []
        verified = 0
        for entry in files:
            path = Path(dist.locate_file(entry))
            if entry.hash is None:
                unhashed.append(str(entry))
                continue
            if entry.size is None or not 0 <= entry.size <= 32_000_000:
                raise ValueError("invalid entry size")
            raw = path.read_bytes()
            actual = base64.urlsafe_b64encode(sha256(raw).digest()).rstrip(b"=").decode()
            if len(raw) != entry.size or entry.hash.mode != "sha256" or actual != entry.hash.value:
                raise ValueError("installed payload mismatch")
            verified += 1
            item = {"file": str(entry), "bytes": len(raw), "sha256": digest(raw)}
            if ".so" in path.name:
                dynamic = subprocess.run(["/usr/bin/readelf", "-d", str(path)], check=True,
                                         capture_output=True, text=True, timeout=5)
                item["elf_needed"] = [line.split("[", 1)[1].split("]", 1)[0]
                                      for line in dynamic.stdout.splitlines() if "(NEEDED)" in line]
                native.append(item)
            if "/licenses/" in str(entry):
                notices.append(item)
        if verified != count:
            raise ValueError("installed payload inventory count mismatch")
        direct = dist.read_text("direct_url.json")
        direct_hash = json.loads(direct).get("archive_info", {}).get("hashes", {}).get("sha256") if direct else None
        observations.append({"name": name, "version": version, "record_sha256": record_sha,
                             "verified_payload_entries": verified, "unhashed_entries": len(unhashed),
                             "unhashed_non_record_non_cache_entries": [x for x in unhashed if not x.endswith("/RECORD") and "__pycache__/" not in x],
                             "native_libraries": native, "licence_notices": notices,
                             "license_metadata": dist.metadata.get("License-Expression") or dist.metadata.get("License"),
                             "wheel_tags": [line[5:] for line in (dist.read_text("WHEEL") or "").splitlines() if line.startswith("Tag: ")],
                             "recorded_archive_sha256": direct_hash})
    return observations


def child() -> None:
    for kind, key in ((resource.RLIMIT_CPU, "cpu_seconds"), (resource.RLIMIT_AS, "address_space_bytes"),
                      (resource.RLIMIT_FSIZE, "output_file_bytes"), (resource.RLIMIT_CORE, "core_bytes")):
        value = LIMITS[key]
        resource.setrlimit(kind, (value, value))
        if resource.getrlimit(kind) != (value, value):
            raise ValueError("resource limit did not take effect")
    sys.path.insert(0, str(ROOT))
    from adapters.ctg_evidence.pdf_geometry import verify_geometry_binding
    from adapters.ctg_evidence.pdf_raster import render_frozen_geometry_page

    pdf = (ROOT / "tests/fixtures/ctg_pdf_geometry/geometry.pdf").read_bytes()
    start = time.monotonic()
    receipts = []
    for index, rotation, scale, crop in itertools.product(range(4), (0, 90, 180, 270), (1, 1.25, 2), ("none", "asymmetric")):
        kwargs = dict(page_index=index, rotation=rotation, scale=scale, crop_profile=crop)
        result = render_frozen_geometry_page(pdf, **kwargs)
        if result.png is None:
            raise ValueError(f"render failed: {result.receipt['reason']}")
        verify_geometry_binding(pdf, result.png, result.receipt, **kwargs)
        receipts.append(result.receipt)
    encoded = (json.dumps(receipts, sort_keys=True, indent=2) + "\n").encode()
    if len(receipts) != 96 or digest(encoded) != EXPECTED:
        raise ValueError("frozen receipt mismatch")
    usage = resource.getrusage(resource.RUSAGE_SELF)
    print(json.dumps({"render_count": len(receipts), "receipts_sha256": digest(encoded),
                      "limits_applied": True, "wall_seconds": round(time.monotonic() - start, 6),
                      "cpu_seconds": round(usage.ru_utime + usage.ru_stime, 6),
                      "peak_rss_kib": usage.ru_maxrss}, sort_keys=True))


def main(output: Path) -> None:
    if platform.system() != "Linux" or platform.machine() != "x86_64" or platform.python_version() != "3.13.5":
        raise ValueError("unsupported observed profile")
    observations = inventory()
    attempts = []
    for index in range(3):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            log = root / "stdout.json"
            with log.open("wb") as stream:
                start = time.monotonic()
                result = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), "--child"],
                                        env={"PATH": "/usr/bin:/bin", "HOME": folder, "TMPDIR": folder, "LC_ALL": "C"},
                                        cwd=folder, stdout=stream, stderr=subprocess.PIPE,
                                        check=False, timeout=LIMITS["wall_seconds"])
            if result.returncode or log.stat().st_size > LIMITS["output_file_bytes"]:
                raise ValueError(f"bounded child failed: {result.returncode}")
            receipt = json.loads(log.read_bytes())
            if receipt["receipts_sha256"] != EXPECTED or receipt["render_count"] != 96 or receipt["limits_applied"] is not True:
                raise ValueError("invalid child receipt")
            receipt["attempt"] = index + 1
            receipt["supervisor_wall_seconds"] = round(time.monotonic() - start, 6)
            attempts.append(receipt)
    result = {"schema_version": "ctg-native-runtime-observation-0.1-draft", "python": platform.python_version(),
              "platform": platform.platform(), "installed_packages": observations,
              "resource_limits": LIMITS, "attempts": attempts, "wheel_archives_verified": False,
              "native_runtime_qualified": False, "network_isolation_verified": False,
              "general_pdf_admission": False, "clinical_interpretation": "disabled", "timeline_admission": "blocked"}
    output.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.child:
        child()
    elif args.output is None:
        parser.error("--output is required")
    else:
        main(args.output)
