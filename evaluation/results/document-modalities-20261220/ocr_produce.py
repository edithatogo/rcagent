"""Thin producer for the existing fixed image OCR seam; no references are read."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import runpy
import shutil
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            result.update(chunk)
    return result.hexdigest()


def write(path: Path, raw: bytes) -> dict:
    with path.open("xb") as stream:
        stream.write(raw)
    return {"filename": path.name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--input-sha256", required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--runtime-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    started = time.perf_counter()
    result = {
        "schema_version": "document-modalities-ocr-producer-1.0",
        "mode": "ocr",
        "status": "failed",
        "input_sha256": args.input_sha256,
        "pretrained_ocr_page_attempt": True,
        "pretrained_ocr_completion": False,
        "recognizer_execution_observed": None,
        "docling_vlm_calls": 0,
        "labels_read_by_producer": False,
        "clinical_qualification": False,
        "target_laptop_or_runner_qualification": False,
        "python": platform.python_version(),
    }
    failed = False
    try:
        if digest(args.input) != args.input_sha256 or digest(args.runtime) != args.runtime_sha256:
            raise ValueError("frozen producer input or runtime receipt changed")
        runtime = json.loads(args.runtime.read_bytes())
        for item in runtime["tesseract"]["artifacts"]:
            path = Path(item["path"])
            if path.stat().st_size != item["bytes"] or digest(path) != item["sha256"]:
                raise ValueError("frozen OCR artifact changed")
        executable = shutil.which("tesseract")
        if (
            executable is None
            or str(Path(executable).resolve()) != runtime["tesseract"]["executable"]
        ):
            raise ValueError("OCR executable resolution changed")
        if os.environ.get("TESSDATA_PREFIX") != runtime["tesseract"]["tessdata_directory"]:
            raise ValueError("OCR traineddata directory changed")
        old = runpy.run_path(
            str(ROOT / "evaluation/results/granite-docling-500m-20261202/experiment.py"),
            run_name="existing_network_boundary",
        )
        result["network"] = old["deny_new_network_sockets"]()
        from adapters.blood_gas_evidence.imaging import (
            extract_image,
            OCR_CONFIGURATION,
            PREPROCESSING_VERSION,
        )

        if (
            OCR_CONFIGURATION != "--oem 1 --psm 6 -l eng"
            or PREPROCESSING_VERSION != "thermal-local-mean-1.0"
        ):
            raise ValueError("fixed OCR profile changed")
        resource.setrlimit(resource.RLIMIT_FSIZE, (8 * 1024 * 1024, 8 * 1024 * 1024))
        extraction_started = time.perf_counter()
        try:
            extraction = extract_image(args.input, evidence_directory=args.output / "ocr-evidence")
        finally:
            result["existing_extract_image_call_seconds"] = time.perf_counter() - extraction_started
        transcript = "\n".join(line.text for line in extraction.lines).encode("utf-8")
        if hashlib.sha256(transcript).hexdigest() != extraction.transcript_sha256:
            raise ValueError("existing transcript identity changed")
        result.update(
            status="ocr_extraction_completed",
            pretrained_ocr_completion=True,
            recognizer_execution_observed=True,
            output=write(args.output / "ocr-text.txt", transcript),
            extraction=asdict(extraction),
            geometry={
                "word_and_line_frame": "processed image, top-left pixel coordinates",
                "source_size": [extraction.source_width, extraction.source_height],
                "processed_size": [extraction.width, extraction.height],
                "deskew_rotation_degrees": extraction.rotation_degrees,
                "preprocessing": extraction.preprocessing_version,
                "source_to_processed_mapping": "Recorded existing preprocessing and dimensions; no inverse PDF/glyph projection asserted.",
                "source_pixel_alignment_verified": False,
            },
        )
        write(
            args.output / "lines.json",
            (json.dumps(asdict(extraction), indent=2, ensure_ascii=False) + "\n").encode(),
        )
    except Exception as exc:
        failed = True
        result.update(error_type=type(exc).__name__, error=str(exc))
        if (args.output / "ocr-evidence/ocr.tsv").is_file():
            result["recognizer_execution_observed"] = True
        traceback.print_exc()
    own = resource.getrusage(resource.RUSAGE_SELF)
    children = resource.getrusage(resource.RUSAGE_CHILDREN)
    result.update(
        wall_seconds=time.perf_counter() - started,
        peak_self_rss_bytes=own.ru_maxrss * 1024,
        peak_child_rss_bytes=children.ru_maxrss * 1024,
        rss_scope="Separate process maxima including producer validation/imports; child maximum includes version probe and OCR child. Do not add self/child maxima.",
        wall_scope="Whole producer including runtime verification/imports; existing_extract_image_call_seconds isolates the existing OCR seam.",
        cpu_user_seconds=own.ru_utime,
        cpu_system_seconds=own.ru_stime,
        child_cpu_user_seconds=children.ru_utime,
        child_cpu_system_seconds=children.ru_stime,
    )
    write(
        args.output / "receipt.json",
        (json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode(),
    )
    print(json.dumps(result, ensure_ascii=False, allow_nan=False), flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
