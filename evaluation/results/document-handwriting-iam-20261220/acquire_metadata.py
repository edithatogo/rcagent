"""Acquire bounded official IAM metadata; no images or recognition."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.request

HERE = Path(__file__).resolve().parent
RECORD = "https://zenodo.org/api/records/19003721"
FILES = {
    "largeWriterIndependentTextLineRecognitionTask.zip": (23417, "4803883ed7f52be3c9fa759f538baa94"),
    "ascii.tar": (7802880, "67eb823a5204e5924481e15089adbbdd"),
}
HEADER_FIELDS = {"date", "content-type", "content-length", "etag", "last-modified", "digest"}


def fetch(url: str, destination: Path, maximum: int) -> dict:
    started = time.perf_counter()
    md5 = hashlib.md5(usedforsecurity=False)
    sha = hashlib.sha256()
    size = 0
    record = {"url": url, "output": str(destination), "maximum_bytes": maximum, "status": "failed"}
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "rcagent-public-metadata-audit/1.0"})
        with urllib.request.urlopen(request, timeout=30) as response, destination.open("xb") as stream:
            record.update(http_status=response.status, final_url=response.url,
                headers={k: v for k, v in response.headers.items() if k.lower() in HEADER_FIELDS})
            if response.status != 200:
                raise ValueError("unexpected HTTP status")
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                if size > maximum:
                    raise ValueError("bounded metadata acquisition exceeded byte limit")
                stream.write(chunk)
                md5.update(chunk)
                sha.update(chunk)
                if time.perf_counter() - started > 120:
                    raise ValueError("bounded metadata acquisition exceeded wall limit")
        record["status"] = "acquired"
    except Exception as exc:
        record.update(error_type=type(exc).__name__, error=str(exc))
    record.update(bytes=size, md5=md5.hexdigest(), sha256=sha.hexdigest(),
        wall_seconds=time.perf_counter() - started)
    return record


def main() -> None:
    output = HERE / "sources"
    output.mkdir(exist_ok=False)
    scratch = Path("/tmp/rcagent-iam-source-20261220")
    scratch.mkdir(mode=0o700, exist_ok=False)
    receipts = []
    result = {"schema_version": "iam-official-metadata-acquisition-1.0",
        "record_url": RECORD, "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "prior_connectivity_probe": "One earlier API GET succeeded, HTTP 200, ETag4; its body was displayed by the tool, not retained as a source file. This is the separately retained acquisition.",
        "new_recognizer_calls": 0, "records": receipts}
    try:
        row = fetch(RECORD, output / "zenodo-record-19003721.json", 262144)
        receipts.append(row)
        if row["status"] != "acquired":
            raise ValueError("official record acquisition failed")
        record = json.loads((output / "zenodo-record-19003721.json").read_bytes())
        if record["id"] != 19003721 or record["revision"] != 4 or record["metadata"]["license"]["id"] != "cc-by-nc-4.0":
            raise ValueError("pinned public release identity or licence changed")
        declared = {item["key"]: item for item in record["files"]}
        for name, (size, checksum) in FILES.items():
            item = declared[name]
            if item["size"] != size or item["checksum"] != "md5:" + checksum:
                raise ValueError("publisher file identity changed")
            target = scratch / name if name == "ascii.tar" else output / name
            row = fetch(item["links"]["self"], target, size)
            receipts.append(row)
            if row["status"] != "acquired" or row["bytes"] != size or row["md5"] != checksum:
                raise ValueError("publisher file acquisition mismatch")
            row["publisher_md5_verified"] = True
        for name, url, cap in (
            ("CC-BY-NC-4.0-legalcode.txt", "https://creativecommons.org/licenses/by-nc/4.0/legalcode.txt", 131072),
            ("excluded-hf-Teklia-IAM-line-README.md", "https://huggingface.co/datasets/Teklia/IAM-line/raw/fbdad97500ce54635c0d1ba306bf535cb40656cf/README.md", 131072),
        ):
            row = fetch(url, output / name, cap)
            receipts.append(row)
            if row["status"] != "acquired":
                raise ValueError("rights source acquisition incomplete")
        result["status"] = "metadata_acquired"
    except Exception as exc:
        result.update(status="failed", error_type=type(exc).__name__, error=str(exc))
    result["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    with (HERE / "metadata-acquisition.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
