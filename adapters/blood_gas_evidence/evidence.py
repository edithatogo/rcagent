"""Verify retained synthetic image/TSV representations without promoting OCR truth."""

from __future__ import annotations

import io
import re
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from PIL import Image

from adapters.blood_gas_evidence.adapter import extraction_from_source, validate_receipt
from adapters.blood_gas_evidence.contracts import BloodGasEvidenceReceipt
from adapters.blood_gas_evidence.imaging import (
    MAX_SOURCE_BYTES,
    MAX_TSV_BYTES,
    OCR_CONFIGURATION,
    PREPROCESSING_VERSION,
    ImageExtraction,
    OCRLine,
    parse_tsv,
    preprocess_image,
    read_source_image,
)

_PH_INJECTION = re.compile(r"(\bpH\s+)7\.18\b", re.IGNORECASE)


def _require_file(path: Path, label: str) -> None:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{label} must be an existing regular file")


def _read_bounded(path: Path, limit: int, label: str) -> bytes:
    _require_file(path, label)
    with path.open("rb") as stream:
        encoded = stream.read(limit + 1)
    if not encoded or len(encoded) > limit:
        raise ValueError(f"{label} is empty or exceeds its byte limit")
    return encoded


def _require_digest(encoded: bytes, expected: str, label: str) -> None:
    if sha256(encoded).hexdigest() != expected:
        raise ValueError(f"{label} bytes differ from the recorded digest")


def _processed_pixels(encoded: bytes, expected: Image.Image) -> None:
    try:
        with Image.open(io.BytesIO(encoded)) as observed:
            if observed.format != "PNG" or getattr(observed, "n_frames", 1) != 1:
                raise ValueError("processed evidence must be a single-frame PNG")
            if observed.mode != expected.mode or observed.size != expected.size:
                raise ValueError(
                    "processed PNG mode or dimensions differ from preprocessing replay"
                )
            if observed.getexif().get(274, 1) != 1:
                raise ValueError("processed PNG has an unsupported display orientation")
            observed.load()
            # Include alpha: an added PNG transparency table must not conceal
            # changed displayed pixels behind otherwise identical bilevel data.
            with observed.convert("RGBA") as actual_rgba, expected.convert("RGBA") as expected_rgba:
                if actual_rgba.tobytes() != expected_rgba.tobytes():
                    raise ValueError("processed PNG pixels differ from preprocessing replay")
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ValueError("processed PNG dimensions exceed the bounded single-slip profile") from exc


def _replay_simulation(
    lines: tuple[OCRLine, ...], extraction: ImageExtraction
) -> tuple[OCRLine, ...]:
    if extraction.simulation == "none":
        return lines
    parent = "\n".join(line.text for line in lines).encode("utf-8")
    if sha256(parent).hexdigest() != extraction.parent_transcript_sha256:
        raise ValueError("simulated OCR parent transcript differs from retained TSV")
    changed = 0
    replayed: list[OCRLine] = []
    for line in lines:
        text, count = _PH_INJECTION.subn(r"\g<1>7.48", line.text)
        changed += count
        replayed.append(replace(line, text=text))
    if changed != 1:
        raise ValueError("declared pH simulation requires exactly one parent pH 7.18 occurrence")
    return tuple(replayed)


def verify_evidence_bundle(
    value: object,
    *,
    source_path: Path,
    evidence_directory: Path,
    expected_source_sha256: str | None = None,
) -> BloodGasEvidenceReceipt:
    """Bind a replayed receipt to actual source, processed pixels and retained TSV.

    This checks agreement and derivation among retained representations. It
    does not authenticate engine execution, prove recognition against pixels,
    or change any clinical permission, confidence or admission state.
    """
    receipt = validate_receipt(value, expected_source_sha256=expected_source_sha256)
    extraction = extraction_from_source(receipt["source"])
    if extraction.preprocessing_version != PREPROCESSING_VERSION:
        raise ValueError("unsupported preprocessing version for physical evidence replay")
    if extraction.ocr_configuration != OCR_CONFIGURATION:
        raise ValueError("unsupported OCR configuration for physical evidence replay")
    if not extraction.tsv_sha256:
        raise ValueError("physical evidence verification requires a retained TSV digest")
    _require_file(source_path, "source image")
    if evidence_directory.is_symlink() or not evidence_directory.is_dir():
        raise ValueError("evidence directory must be an existing directory")
    source_bytes, source = read_source_image(source_path)
    with source:
        _require_digest(source_bytes, extraction.source_sha256, "source image")
        if source.size != (extraction.source_width, extraction.source_height):
            raise ValueError("source image dimensions differ from the receipt")
        processed_bytes = _read_bounded(
            evidence_directory / "processed.png", MAX_SOURCE_BYTES, "processed PNG"
        )
        _require_digest(processed_bytes, extraction.processed_sha256, "processed PNG")
        expected_image, expected_angle = preprocess_image(source)
        with expected_image:
            if expected_image.size != (extraction.width, extraction.height):
                raise ValueError("processed dimensions differ from preprocessing replay")
            if expected_angle != extraction.rotation_degrees:
                raise ValueError("deskew angle differs from preprocessing replay")
            _processed_pixels(processed_bytes, expected_image)
    tsv_bytes = _read_bounded(evidence_directory / "ocr.tsv", MAX_TSV_BYTES, "OCR TSV")
    _require_digest(tsv_bytes, extraction.tsv_sha256, "OCR TSV")
    lines = parse_tsv(tsv_bytes.decode("utf-8"), width=extraction.width, height=extraction.height)
    if _replay_simulation(lines, extraction) != extraction.lines:
        raise ValueError("retained TSV text, order, confidence or boxes differ from the receipt")
    return receipt
