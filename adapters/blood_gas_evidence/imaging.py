"""Bounded, local thermal-image preparation and Tesseract word provenance.

Coordinates name the processed image, not the original scan. The transcript
joins verbatim TSV word cells with one space and OCR lines with one newline;
the independent TSV hash preserves the engine's complete original output.
"""

from __future__ import annotations

import contextlib
import csv
import io
import math
import re
import shutil
import subprocess
import time
from collections.abc import Iterator
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal, TypeGuard

from PIL import Image, ImageChops, ImageFilter, ImageOps

MAX_SOURCE_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 4_000_000
MAX_EDGE = 4096
MAX_TSV_BYTES = 2 * 1024 * 1024
MAX_LOG_BYTES = 65_536
MAX_LINES = 64
MAX_WORDS = 1024
PREPROCESSING_VERSION = "thermal-local-mean-1.0"
OCR_CONFIGURATION = "--oem 1 --psm 6 -l eng"
_DIGEST = re.compile(r"[0-9a-f]{64}")
_TSV_HEADER = (
    "level",
    "page_num",
    "block_num",
    "par_num",
    "line_num",
    "word_num",
    "left",
    "top",
    "width",
    "height",
    "conf",
    "text",
)


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return isinstance(value, tuple)


def _check_text(value: object, label: str, limit: int) -> None:
    if not isinstance(value, str) or not 0 < len(value) <= limit:
        raise ValueError(f"{label} is missing or oversized")


def _check_digest(value: object, label: str, *, optional: bool = False) -> None:
    if optional and value == "":
        return
    if not isinstance(value, str) or _DIGEST.fullmatch(value) is None:
        raise ValueError(f"{label} requires lowercase SHA-256")


def _check_rectangle(value: object) -> None:
    if not _is_tuple(value) or len(value) != 4:
        raise ValueError("OCR bounding box must be a positive integer rectangle")
    parts: list[int] = []
    for item in value:
        if type(item) is not int:
            raise ValueError("OCR bounding box must be a positive integer rectangle")
        parts.append(item)
    if parts[0] < 0 or parts[1] < 0 or parts[2] <= parts[0] or parts[3] <= parts[1]:
        raise ValueError("OCR bounding box must be a positive integer rectangle")


def _dimensions(width: int, height: int) -> None:
    if (
        type(width) is not int
        or type(height) is not int
        or not 0 < width <= MAX_EDGE
        or not 0 < height <= MAX_EDGE
        or width * height > MAX_PIXELS
    ):
        raise ValueError("image dimensions exceed the bounded single-slip profile")


@dataclass(frozen=True)
class OCRLine:
    text: str
    confidence: float
    bbox: tuple[int, int, int, int]

    def __post_init__(self) -> None:
        _check_text(self.text, "OCR line text", 2048)
        if "\n" in self.text or "\r" in self.text or "\x00" in self.text:
            raise ValueError("OCR line text contains a forbidden control character")
        if (
            type(self.confidence) not in (int, float)
            or not math.isfinite(self.confidence)
            or not 0 <= self.confidence <= 100
        ):
            raise ValueError("OCR confidence must be finite and between 0 and 100")
        _check_rectangle(self.bbox)


def _check_lines(value: object) -> None:
    if not _is_tuple(value) or not 0 < len(value) <= MAX_LINES:
        raise ValueError("image extraction requires bounded nonempty OCR lines")
    if any(not isinstance(line, OCRLine) for line in value):
        raise ValueError("image extraction lines must be OCRLine records")


@dataclass(frozen=True)
class ImageExtraction:
    source_sha256: str
    processed_sha256: str
    transcript_sha256: str
    lines: tuple[OCRLine, ...]
    width: int
    height: int
    rotation_degrees: float
    engine_version: str
    source_width: int = 0
    source_height: int = 0
    tsv_sha256: str = ""
    preprocessing_version: str = PREPROCESSING_VERSION
    ocr_configuration: str = OCR_CONFIGURATION
    simulation: Literal["none", "ph_digit_corruption"] = "none"
    parent_transcript_sha256: str | None = None

    def __post_init__(self) -> None:
        for digest in (self.source_sha256, self.processed_sha256, self.transcript_sha256):
            _check_digest(digest, "image extraction")
        _check_digest(self.tsv_sha256, "TSV digest", optional=True)
        if self.simulation not in {"none", "ph_digit_corruption"}:
            raise ValueError("image extraction simulation is unsupported")
        if self.simulation == "none":
            if self.parent_transcript_sha256 is not None:
                raise ValueError("unmodified OCR must not declare a parent transcript")
        elif (
            not isinstance(self.parent_transcript_sha256, str)
            or _DIGEST.fullmatch(self.parent_transcript_sha256) is None
            or self.parent_transcript_sha256 == self.transcript_sha256
        ):
            raise ValueError("simulated corruption requires a distinct original transcript digest")
        _dimensions(self.width, self.height)
        if self.source_width or self.source_height:
            _dimensions(self.source_width, self.source_height)
        _check_lines(self.lines)
        if any(line.bbox[2] > self.width or line.bbox[3] > self.height for line in self.lines):
            raise ValueError("OCR bounding box exceeds processed image")
        transcript = "\n".join(line.text for line in self.lines).encode("utf-8")
        if len(transcript) > 65_536 or sha256(transcript).hexdigest() != self.transcript_sha256:
            raise ValueError("OCR transcript is oversized or its digest does not match")
        if (
            type(self.rotation_degrees) not in (int, float)
            or not math.isfinite(self.rotation_degrees)
            or abs(self.rotation_degrees) > 4
        ):
            raise ValueError("deskew rotation must be finite and within four degrees")
        _check_text(self.engine_version, "OCR engine version", 256)


def read_source_image(path: Path) -> tuple[bytes, Image.Image]:
    """Read a bounded source; the caller owns the detached greyscale image."""
    with path.open("rb") as stream:
        raw = stream.read(MAX_SOURCE_BYTES + 1)
    if not raw or len(raw) > MAX_SOURCE_BYTES:
        raise ValueError("source image is empty or exceeds 8 MiB")
    try:
        opened = Image.open(io.BytesIO(raw))
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ValueError("image dimensions exceed the bounded single-slip profile") from exc
    with opened:
        if opened.format not in {"PNG", "JPEG", "TIFF"}:
            raise ValueError("source must be PNG, JPEG or single-frame TIFF")
        _dimensions(opened.width, opened.height)
        if getattr(opened, "n_frames", 1) != 1:
            raise ValueError("multiple image frames are unsupported")
        opened.load()
        rgba = opened.convert("RGBA")
        white = Image.new("RGBA", rgba.size, "white")
        white.alpha_composite(rgba)
        return raw, white.convert("L")


def _deskew_angle(image: Image.Image) -> float:
    sample = image.copy()
    sample.thumbnail((800, 800))
    mask = Image.eval(sample, lambda value: 0 if value < 180 else 255).convert("1")
    best_score = -1
    best_angle = 0.0
    # Zero wins an exact tie; smaller corrections precede larger corrections.
    for half_steps in (0, *[step for size in range(1, 9) for step in (-size, size)]):
        angle = half_steps / 2
        rotated = mask.rotate(angle, expand=True, fillcolor=1)
        score = sum(
            rotated.crop((0, row, rotated.width, row + 1)).histogram()[0] ** 2
            for row in range(rotated.height)
        )
        if score > best_score:
            best_score, best_angle = score, angle
    return best_angle


def preprocess_image(image: Image.Image) -> tuple[Image.Image, float]:
    """Enhance contrast, estimate bounded deskew and apply local mean thresholding."""
    _dimensions(image.width, image.height)
    grey = ImageOps.autocontrast(image.convert("L"), cutoff=1)
    angle = _deskew_angle(grey)
    deskewed = grey.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=255)
    _dimensions(deskewed.width, deskewed.height)
    local_mean = deskewed.filter(ImageFilter.BoxBlur(15))
    difference = ImageChops.subtract(deskewed, local_mean, offset=128)
    restored = Image.eval(difference, lambda value: 0 if value < 122 else 255).convert("1")
    return restored, angle


def _tsv_rows(text: str) -> Iterator[list[str]]:
    rows = csv.reader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE)
    try:
        yield from rows
    except csv.Error as exc:
        raise ValueError("OCR TSV fields exceed parser limits or are malformed") from exc


def parse_tsv(text: str, *, width: int, height: int) -> tuple[OCRLine, ...]:
    """Require Tesseract's word table and retain verbatim word cells and boxes."""
    _dimensions(width, height)
    if len(text.encode("utf-8")) > MAX_TSV_BYTES:
        raise ValueError("OCR TSV exceeds 2 MiB")
    rows = _tsv_rows(text)
    if tuple(next(rows, ())) != _TSV_HEADER:
        raise ValueError("OCR TSV header is unsupported")
    grouped: dict[tuple[int, int, int, int], list[OCRLine]] = {}
    word_count = 0
    for index, row in enumerate(rows):
        if index >= 4096 or len(row) != len(_TSV_HEADER):
            raise ValueError("OCR TSV rows are malformed or exceed the limit")
        try:
            level = int(row[0])
            if level not in range(1, 6):
                raise ValueError("OCR TSV level is invalid")
            if level != 5 or not row[11]:
                continue
            identity = tuple(int(value) for value in row[1:5])
            if identity[0] != 1 or any(value < 1 for value in identity):
                raise ValueError("OCR TSV word has invalid page or line identity")
            left, top, word_width, word_height = (int(value) for value in row[6:10])
            word = OCRLine(
                row[11],
                float(row[10]),
                (left, top, left + word_width, top + word_height),
            )
        except (ValueError, OverflowError) as exc:
            raise ValueError("OCR TSV contains invalid word data") from exc
        if word.bbox[2] > width or word.bbox[3] > height:
            raise ValueError("OCR TSV bounding box exceeds processed image")
        key = (identity[0], identity[1], identity[2], identity[3])
        grouped.setdefault(key, []).append(word)
        word_count += 1
        if len(grouped) > MAX_LINES or word_count > MAX_WORDS:
            raise ValueError("OCR TSV words or lines exceed the limit")
    if not grouped:
        raise ValueError("OCR produced no usable text")
    return tuple(
        OCRLine(
            " ".join(word.text for word in words),
            min(word.confidence for word in words),
            (
                min(word.bbox[0] for word in words),
                min(word.bbox[1] for word in words),
                max(word.bbox[2] for word in words),
                max(word.bbox[3] for word in words),
            ),
        )
        for words in grouped.values()
    )


def run_ocr_process(
    command: list[str],
    *,
    stdout: Path,
    stderr: Path,
    output: Path | None = None,
    timeout_seconds: float = 30,
) -> None:
    """Bound fixed local subprocess time and continuously monitor output size."""
    limits = [(stdout, MAX_LOG_BYTES), (stderr, MAX_LOG_BYTES)]
    if output is not None:
        limits.append((output, MAX_TSV_BYTES))
    # Only extract_image supplies the installed executable and fixed argument
    # structure; input paths are private fixed-name temporary files, no shell.
    with (
        stdout.open("wb") as out_stream,
        stderr.open("wb") as err_stream,
        subprocess.Popen(  # nosec B603 # local Tesseract argv only; timeout, byte limits and no shell
            command,
            stdin=subprocess.DEVNULL,
            stdout=out_stream,
            stderr=err_stream,
        ) as process,
    ):
        deadline = time.monotonic() + timeout_seconds
        try:
            while True:
                if any(path.exists() and path.stat().st_size > limit for path, limit in limits):
                    raise ValueError("OCR process output exceeds the configured byte limit")
                status = process.poll()
                if status is not None:
                    if status:
                        raise ValueError("local OCR process failed")
                    break
                if time.monotonic() >= deadline:
                    raise ValueError("local OCR process timed out")
                time.sleep(0.01)
            if any(path.exists() and path.stat().st_size > limit for path, limit in limits):
                raise ValueError("OCR process output exceeds the configured byte limit")
        finally:
            if process.poll() is None:
                with contextlib.suppress(OSError):
                    process.kill()  # Process already exited; suppress kill() race error
            process.wait()


def extract_image(path: Path, *, evidence_directory: Path | None = None) -> ImageExtraction:
    """Extract locally; optionally retain exact image/TSV bytes in a fresh directory.

    The default is ephemeral. Retention never overwrites a pre-existing path.
    Once bounded TSV output exists, retain both sidecars before parsing; failed
    parsing leaves an inspectable partial attempt, never a successful extraction.
    """
    if evidence_directory is not None and (
        evidence_directory.exists() or evidence_directory.is_symlink()
    ):
        raise ValueError("OCR evidence directory must be a fresh path")
    raw, source = read_source_image(path)
    processed, angle = preprocess_image(source)
    executable = shutil.which("tesseract")
    if executable is None:
        raise ValueError("local Tesseract is not installed")
    with TemporaryDirectory(prefix="rcagent-blood-gas-") as directory:
        root = Path(directory)
        input_path, output_base = root / "input.png", root / "ocr"
        processed.save(input_path, format="PNG", dpi=(300, 300))
        processed_bytes = input_path.read_bytes()
        processed_hash = sha256(processed_bytes).hexdigest()
        stdout, stderr = root / "stdout.log", root / "stderr.log"
        run_ocr_process([executable, "--version"], stdout=stdout, stderr=stderr, timeout_seconds=5)
        version_lines = stdout.read_text(encoding="utf-8").splitlines()
        if not version_lines or not version_lines[0].startswith("tesseract 5."):
            raise ValueError("the adapter requires a local Tesseract 5 engine")
        tsv_path = root / "ocr.tsv"
        run_ocr_process(
            [
                executable,
                str(input_path),
                str(output_base),
                "--oem",
                "1",
                "--psm",
                "6",
                "-l",
                "eng",
                "tsv",
            ],
            stdout=stdout,
            stderr=stderr,
            output=tsv_path,
        )
        if not tsv_path.is_file():
            raise ValueError("local OCR process did not produce TSV")
        with tsv_path.open("rb") as stream:
            tsv_bytes = stream.read(MAX_TSV_BYTES + 1)
        if len(tsv_bytes) > MAX_TSV_BYTES:
            raise ValueError("OCR TSV exceeds 2 MiB")
        if evidence_directory is not None:
            try:
                evidence_directory.mkdir(mode=0o700, exist_ok=False)
            except FileExistsError as exc:
                raise ValueError("OCR evidence directory must be a fresh path") from exc
            for name, content in (("processed.png", processed_bytes), ("ocr.tsv", tsv_bytes)):
                with (evidence_directory / name).open("xb") as destination:
                    if destination.write(content) != len(content):
                        raise OSError("incomplete OCR evidence write")
        lines = parse_tsv(tsv_bytes.decode("utf-8"), width=processed.width, height=processed.height)
    transcript = "\n".join(line.text for line in lines).encode("utf-8")
    return ImageExtraction(
        sha256(raw).hexdigest(),
        processed_hash,
        sha256(transcript).hexdigest(),
        lines,
        processed.width,
        processed.height,
        angle,
        version_lines[0],
        source.width,
        source.height,
        sha256(tsv_bytes).hexdigest(),
    )
