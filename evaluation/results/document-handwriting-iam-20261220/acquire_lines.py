"""Stream one pinned official archive, retaining only eight preselected PNGs."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import resource
import tarfile
import time
import urllib.request

HERE = Path(__file__).resolve().parent
URL = "https://zenodo.org/api/records/19003721/files/lines.tar/content"
SIZE = 683448320
MD5 = "c17111f4c5b685958a1d02e372b377b5"
ADMISSION_SHA = "e97cbb95c9a588adecf943497e4f61139d33a832c16bc238aea4383eef892089"


class DigestReader:
    def __init__(self, source, maximum: int, timeout: float):
        self.source, self.maximum, self.timeout = source, maximum, timeout
        self.bytes_read = 0
        self.sha = hashlib.sha256()
        self.md5 = hashlib.md5(usedforsecurity=False)
        self.started = self.last_progress = time.perf_counter()

    def read(self, size: int = -1) -> bytes:
        if time.perf_counter() - self.started > self.timeout:
            raise TimeoutError("archive wall-time limit exceeded")
        if size == 0:
            return b""
        chunk = self.source.read(min(size if size > 0 else 1024 * 1024, 1024 * 1024))
        self.bytes_read += len(chunk)
        self.sha.update(chunk)
        self.md5.update(chunk)
        if self.bytes_read > self.maximum:
            raise ValueError("archive byte limit exceeded")
        now = time.perf_counter()
        if now - self.last_progress >= 15:
            print(json.dumps({"event": "archive_progress", "bytes_read": self.bytes_read,
                              "wall_seconds": now - self.started}), flush=True)
            self.last_progress = now
        return chunk


def write(path: Path, raw: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(raw)


def main() -> None:
    admission_raw = (HERE / "metadata-admission.json").read_bytes()
    if hashlib.sha256(admission_raw).hexdigest() != ADMISSION_SHA:
        raise ValueError("preselected metadata changed")
    admission = json.loads(admission_raw)
    chosen = {row["expected_archive_member"]: row for row in admission["selected"]}
    if len(chosen) != 8:
        raise ValueError("eight distinct frozen line members required")
    destination = HERE / "selected-images"
    destination.mkdir(mode=0o700, exist_ok=False)
    result = {"schema_version": "iam-official-line-acquisition-1.0",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "url": URL, "record": 19003721, "record_revision": 4,
        "expected_bytes": SIZE, "expected_publisher_md5": MD5,
        "metadata_admission_sha256": ADMISSION_SHA, "selected_members": list(chosen),
        "maximum_wall_seconds": 900, "socket_timeout_seconds": 30,
        "retained_archive": False, "selected_pngs": [], "status": "failed",
        "new_recognizer_calls": 0, "privacy_mode": "public-licensed-nonclinical-research"}
    reader = None
    started = time.perf_counter()
    members = regular_files = 0
    seen = set()
    try:
        request = urllib.request.Request(URL, headers={"User-Agent": "rcagent-public-metadata-audit/1.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            result.update(http_status=response.status, final_url=response.url,
                headers={k: v for k, v in response.headers.items() if k.lower() in
                         ("date", "content-type", "content-length", "etag", "last-modified")})
            if response.status != 200:
                raise ValueError("unexpected official archive HTTP status")
            reader = DigestReader(response, SIZE, 900)
            with tarfile.open(fileobj=reader, mode="r|") as archive:
                for member in archive:
                    members += 1
                    if members > 30000:
                        raise ValueError("archive member limit exceeded")
                    path = PurePosixPath(member.name)
                    if path.is_absolute() or ".." in path.parts:
                        raise ValueError("unsafe archive member path")
                    if member.isfile():
                        regular_files += 1
                    name = member.name.removeprefix("./")
                    if name not in chosen:
                        continue
                    if name in seen or not member.isfile() or not 0 < member.size <= 8 * 1024 * 1024:
                        raise ValueError("selected member duplicate, unsupported type or size")
                    raw = archive.extractfile(member).read(8 * 1024 * 1024 + 1)
                    if len(raw) != member.size:
                        raise ValueError("selected member truncated")
                    row = chosen[name]
                    target = destination / (row["line_id"] + ".png")
                    write(target, raw)
                    result["selected_pngs"].append({"line_id": row["line_id"], "writer_id": row["writer_id"],
                        "form_id": row["form_id"], "archive_member": member.name,
                        "tar_header_offset": member.offset, "tar_data_offset": member.offset_data,
                        "path": str(target), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
                    seen.add(name)
            # tar iteration can stop before terminal padding; hash the entire response.
            while reader.read(1024 * 1024):
                pass
        if reader.bytes_read != SIZE or reader.md5.hexdigest() != MD5:
            raise ValueError("whole archive publisher identity mismatch")
        if seen != set(chosen):
            raise ValueError("frozen line member(s) missing")
        from PIL import Image
        for row in result["selected_pngs"]:
            with Image.open(row["path"]) as image:
                if image.format != "PNG" or getattr(image, "n_frames", 1) != 1:
                    raise ValueError("selected image is not single PNG")
                width, height = image.size
                if width > 4096 or height > 4096 or width * height > 4000000:
                    raise ValueError("selected source image exceeds existing OCR bounds")
                row.update(width=width, height=height, mode=image.mode)
                image.verify()
        result.update(status="verified_selected_original_pngs",
            publisher_whole_archive_md5_verified=True,
            source_image_bytes_unmodified=True, no_nonselected_image_decode=True,
            line_pngs_admitted_for_noncommercial_research=True)
    except Exception as exc:
        result.update(error_type=type(exc).__name__, error=str(exc),
            line_pngs_admitted_for_noncommercial_research=False)
    result.update(finished_at_utc=datetime.now(timezone.utc).isoformat(),
        wall_seconds=time.perf_counter() - started,
        archive_members=members, archive_regular_files=regular_files,
        bytes_read=None if reader is None else reader.bytes_read,
        whole_or_partial_stream_sha256=None if reader is None else reader.sha.hexdigest(),
        whole_or_partial_stream_md5=None if reader is None else reader.md5.hexdigest(),
        sha256_scope="whole official response" if result["status"] == "verified_selected_original_pngs" else "partial/unverified response",
        acquisition_peak_self_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024)
    write(HERE / "line-acquisition.json", (json.dumps(result, indent=2, allow_nan=False) + "\n").encode())
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
