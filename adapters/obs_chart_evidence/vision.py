"""Bounded offline reader for the original synthetic template, never clinical scans.

OpenCV checks the fixed registration and individual plotted marks. Tesseract reads
the visible date, UTC offset, times, oxygen modes and written totals. No fixture
labels, PNG metadata or adjacent files are accepted as observations.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import re
import shutil
import stat
import struct
import subprocess
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import cv2
import numpy as np
from numpy.typing import NDArray

from .models import (
    OXYGEN_MODES,
    UNITS,
    EvidenceGap,
    ObservationColumn,
    SourceRegion,
    VitalObservationPoint,
)
from .template import (
    ANCHORS,
    COLUMN_COUNT,
    COLUMN_WIDTH,
    DATE_REGION,
    GRID_LEFT,
    GRID_RIGHT,
    HEIGHT,
    LEGEND_REGION,
    LEGEND_SHA256,
    OFFSET_REGION,
    PANELS,
    ROW_HEIGHT,
    TEMPLATE_ID,
    TEMPLATE_TEXT,
    TITLE_REGION,
    WIDTH,
    Bounds,
    Panel,
    mode_bounds,
    time_bounds,
    total_bounds,
)

Image = NDArray[np.uint8]
MAX_FILE_BYTES = 8_000_000
MAX_PIXELS = 5_000_000
PAGE_BUDGET_SECONDS = 20.0
PROCESS_BUDGET_SECONDS = 3.0
MAX_OCR_BYTES = 65_536
MIN_TEXT_CONFIDENCE = 70.0
EXTRACTOR_VERSION = "opencv-tesseract-synthetic-v1"
OCR_FLAGS = ("stdin", "stdout", "-l", "eng", "--psm", "7", "tsv")


class ChartExtractionError(ValueError):
    """Input or extraction budget did not satisfy the supported contract."""


class CapabilityUnavailableError(RuntimeError):
    """The explicitly local OCR capability could not execute."""


@dataclass(frozen=True, slots=True)
class ExtractionResult:
    image_sha256: str
    template_id: str
    width: int
    height: int
    columns: tuple[ObservationColumn, ...]
    gaps: tuple[EvidenceGap, ...]
    engine_versions: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class OcrText:
    raw: str
    confidence: float

    @property
    def readable(self) -> bool:
        return bool(self.raw) and self.confidence >= MIN_TEXT_CONFIDENCE


def remaining_budget(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise ChartExtractionError("whole-page extraction budget exceeded")
    return min(PROCESS_BUDGET_SECONDS, remaining)


def run_local_ocr(argv: list[str], payload: bytes | None, deadline: float) -> bytes:
    try:
        # Fixed local executable/flags; no shell or input-derived paths. The only
        # image supplied to the child is bounded synthetic PNG data on stdin.
        completed = subprocess.run(  # nosec B603
            argv,
            input=payload,
            capture_output=True,
            timeout=remaining_budget(deadline),
            check=False,
            env=os.environ | {"OMP_THREAD_LIMIT": "1"},
        )
    except subprocess.TimeoutExpired:
        raise ChartExtractionError("local OCR process budget exceeded") from None
    except OSError:
        raise CapabilityUnavailableError("local Tesseract executable could not run") from None
    if completed.returncode != 0:
        raise CapabilityUnavailableError(
            "local Tesseract or its English language data is unavailable"
        )
    if len(completed.stdout) > MAX_OCR_BYTES or len(completed.stderr) > MAX_OCR_BYTES:
        raise CapabilityUnavailableError("local Tesseract returned oversized output")
    remaining_budget(deadline)
    return completed.stdout


def parse_tesseract_tsv(payload: bytes) -> OcrText:
    try:
        rows = csv.DictReader(io.StringIO(payload.decode("utf-8")), delimiter="\t")
        if rows.fieldnames is None or not {"level", "conf", "text"}.issubset(rows.fieldnames):
            raise ValueError("missing TSV columns")
        words: list[str] = []
        confidence: list[float] = []
        for row in rows:
            if row.get("level") != "5":
                continue
            raw_word, raw_confidence = row.get("text"), row.get("conf")
            if raw_word is None or raw_confidence is None or None in row:
                raise ValueError("malformed TSV row")
            word = raw_word.strip()
            if not word:
                continue
            score = float(raw_confidence)
            if not math.isfinite(score) or not 0 <= score <= 100:
                raise ValueError("invalid OCR confidence")
            words.append(word)
            confidence.append(score)
        raw = " ".join(words)
        if len(raw) > 96:
            raise ValueError("oversized OCR field")
        return OcrText(raw, min(confidence) if confidence else 0.0)
    except (UnicodeDecodeError, ValueError, csv.Error):
        raise CapabilityUnavailableError("local Tesseract returned invalid TSV") from None


def _crop(image: Image, bounds: Bounds) -> Image:
    x0, y0, x1, y1 = bounds
    return image[y0:y1, x0:x1]


def read_text_crop(image: Image, bounds: Bounds, executable: str, deadline: float) -> OcrText:
    crop = _crop(image, bounds)
    success, encoded = cv2.imencode(".png", crop)
    if not success:
        raise ChartExtractionError("OCR crop encoding failed")
    argv = [executable, *OCR_FLAGS]
    return parse_tesseract_tsv(run_local_ocr(argv, encoded.tobytes(), deadline))


def load_bounded_png(path: Path) -> tuple[Image, str]:
    try:
        file_stat = path.stat()
        if not stat.S_ISREG(file_stat.st_mode) or file_stat.st_size > MAX_FILE_BYTES:
            raise ChartExtractionError("PNG input must be a bounded regular file")
        with path.open("rb") as handle:
            payload = handle.read(MAX_FILE_BYTES + 1)
    except OSError:
        raise ChartExtractionError("PNG input could not be read") from None
    if len(payload) > MAX_FILE_BYTES:
        raise ChartExtractionError("PNG byte budget exceeded")
    if (
        len(payload) < 33
        or payload[:8] != b"\x89PNG\r\n\x1a\n"
        or payload[8:16] != b"\x00\x00\x00\rIHDR"
    ):
        raise ChartExtractionError("input must have a valid PNG header")
    width, height, depth, colour, compression, filtering, interlace = struct.unpack(
        ">IIBBBBB", payload[16:29]
    )
    if width * height > MAX_PIXELS or (width, height) != (WIDTH, HEIGHT):
        raise ChartExtractionError("unsupported PNG dimensions or pixel budget")
    # Reject alpha rather than treating invisible RGB ink as visible evidence.
    if depth != 8 or colour != 2 or (compression, filtering, interlace) != (0, 0, 0):
        raise ChartExtractionError("unsupported PNG encoding")
    decoded = cv2.imdecode(np.asarray(bytearray(payload), dtype=np.uint8), cv2.IMREAD_COLOR)
    if decoded is None or decoded.shape != (HEIGHT, WIDTH, 3) or decoded.dtype != np.uint8:
        raise ChartExtractionError("PNG pixels could not be decoded")
    return np.asarray(decoded, dtype=np.uint8), hashlib.sha256(payload).hexdigest()


def _dark_pixel_fraction(line: Image) -> float:
    # Bounded uint8 BGR lines: channel sum < 630 is exactly mean < 210.
    # Byte integers also avoid NumPy scalar overflow and platform stub variance.
    pixels = line.tobytes()
    dark = sum(
        blue + green + red < 630
        for blue, green, red in zip(pixels[::3], pixels[1::3], pixels[2::3], strict=True)
    )
    return dark / len(line)


def validate_registration(image: Image) -> None:
    for anchor in ANCHORS:
        if float(np.mean(_crop(image, anchor) < 60)) < 0.98:
            raise ChartExtractionError("synthetic registration anchors are missing or displaced")
    if hashlib.sha256(_crop(image, LEGEND_REGION).tobytes()).hexdigest() != LEGEND_SHA256:
        raise ChartExtractionError("synthetic printed legend does not match the fixed template")
    for panel in PANELS:
        for y in range(panel.y0, panel.y1 + 1, ROW_HEIGHT):
            line = image[y, GRID_LEFT:GRID_RIGHT]
            if _dark_pixel_fraction(line) < 0.98:
                raise ChartExtractionError("synthetic grid registration failed")
        for x in range(GRID_LEFT, GRID_RIGHT + 1, COLUMN_WIDTH):
            line = image[panel.y0 : panel.y1, x]
            if _dark_pixel_fraction(line) < 0.98:
                raise ChartExtractionError("synthetic column registration failed")


def _region(digest: str, bounds: Bounds) -> SourceRegion:
    return SourceRegion(digest, *bounds)


def _plot(
    image: Image, panel: Panel, index: int, digest: str
) -> VitalObservationPoint | EvidenceGap:
    bounds = panel.bounds(index)
    region = _region(digest, bounds)
    column_id = f"c{index + 1}"
    crop = _crop(image, bounds).astype(np.int16)
    # The original synthetic template uses blue ink. Colour bands and grey
    # gridlines do not satisfy this mask; colours never determine clinical risk.
    mask = (
        (crop[:, :, 0] - crop[:, :, 2] > 25)
        & (crop[:, :, 0] - crop[:, :, 1] > 20)
        & (crop[:, :, 0] > 70)
    ).astype(np.uint8)
    count, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)

    def gap(code: str, message: str) -> EvidenceGap:
        return EvidenceGap(code, message, column_id, panel.vital, region)

    if count == 1:
        return gap("plot_missing", "No legible plotted mark; a missing value is not zero.")
    if count != 2:
        return gap("plot_ambiguous", "Multiple ink components; no plotted value selected.")
    core = (
        (crop[:, :, 0] - crop[:, :, 2] > 100)
        & (crop[:, :, 0] - crop[:, :, 1] > 80)
        & (crop[:, :, 2] < 60)
        & (crop[:, :, 1] < 100)
    )
    if int(core.sum()) < 20:
        return gap("plot_illegible", "Blurred or faint ink has no sufficiently sharp marker core.")
    x, y, width, height, area = (int(value) for value in stats[1])
    if not 6 <= width <= 14 or not 6 <= height <= 14 or not 25 <= area <= 130:
        return gap("plot_illegible", "Blurred or smudged mark fails the bounded shape check.")
    centre_x = bounds[0] + x + (width - 1) / 2
    centre_y = bounds[1] + y + (height - 1) / 2
    if abs(centre_x - (GRID_LEFT + (index + 0.5) * COLUMN_WIDTH)) > 12:
        return gap("plot_off_grid", "Mark is outside the supported column alignment.")
    row = int((centre_y - panel.y0) // ROW_HEIGHT)
    if not 0 <= row < len(panel.bands) or abs(centre_y - (panel.y0 + (row + 0.5) * ROW_HEIGHT)) > 3:
        return gap("plot_off_grid", "Mark lies between supported rows; no interpolation performed.")
    if panel.vital in ("sbp", "dbp"):
        top = int(mask[y, x : x + width].sum())
        bottom = int(mask[y + height - 1, x : x + width].sum())
        if (panel.vital == "sbp" and top >= bottom) or (panel.vital == "dbp" and top <= bottom):
            return gap("plot_ambiguous", "Blood-pressure symbol orientation is inconsistent.")
    band = panel.bands[row]
    return VitalObservationPoint(
        panel.vital,
        UNITS[panel.vital],
        region,
        lower=band.lower,
        upper=band.upper,
        category=band.category,
        raw_text=f"plotted row: {band.label}",
        method="plot",
        confidence=1.0,
    )


def parse_date_anchor(text: OcrText) -> date | None:
    if not text.readable or not re.fullmatch(r"(?:\d{8}|\d{4}-\d{2}-\d{2})", text.raw):
        return None
    try:
        return date.fromisoformat(text.raw)
    except ValueError:
        return None


def parse_offset_anchor(text: OcrText) -> timezone | None:
    if not text.readable or not re.fullmatch(r"[+-]\d{2}:\d{2}", text.raw):
        return None
    hours, minutes = int(text.raw[1:3]), int(text.raw[4:6])
    if minutes >= 60 or hours * 60 + minutes > 14 * 60:
        return None
    delta = timedelta(hours=hours, minutes=minutes)
    return timezone(delta if text.raw[0] == "+" else -delta)


def _column(
    image: Image,
    index: int,
    digest: str,
    executable: str,
    deadline: float,
    date_text: OcrText,
    offset_text: OcrText,
) -> ObservationColumn:
    column_id = f"c{index + 1}"
    gaps: list[EvidenceGap] = []
    points: list[VitalObservationPoint] = []
    for panel in PANELS:
        remaining_budget(deadline)
        result = _plot(image, panel, index, digest)
        if isinstance(result, EvidenceGap):
            gaps.append(result)
        else:
            points.append(result)
    time_region = _region(digest, time_bounds(index))
    total_region = _region(digest, total_bounds(index))
    mode_region = _region(digest, mode_bounds(index))
    time_text = read_text_crop(image, time_bounds(index), executable, deadline)
    total_text = read_text_crop(image, total_bounds(index), executable, deadline)
    mode_text = read_text_crop(image, mode_bounds(index), executable, deadline)
    day, zone = parse_date_anchor(date_text), parse_offset_anchor(offset_text)
    timestamp: datetime | None = None
    if not time_text.readable or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", time_text.raw):
        gaps.append(
            EvidenceGap(
                "timestamp_unreadable",
                "Column time is absent, invalid or uncertain.",
                column_id,
                region=time_region,
            )
        )
    elif day is None or zone is None:
        gaps.append(
            EvidenceGap(
                "timestamp_anchor_unavailable",
                "A date and explicit UTC offset are required; neither is inferred.",
                column_id,
                region=time_region,
            )
        )
    else:
        timestamp = datetime(
            day.year,
            day.month,
            day.day,
            int(time_text.raw[:2]),
            int(time_text.raw[3:]),
            tzinfo=zone,
        )
    total: int | None = None
    if total_text.readable and re.fullmatch(r"\d{1,2}", total_text.raw):
        total = int(total_text.raw)
    else:
        gaps.append(
            EvidenceGap(
                "written_total_unreadable",
                "Written total is absent or uncertain; no arithmetic comparison available.",
                column_id,
                region=total_region,
            )
        )
    oxygen_mode: str | None = None
    if mode_text.readable and mode_text.raw in OXYGEN_MODES:
        oxygen_mode = mode_text.raw
    else:
        gaps.append(
            EvidenceGap(
                "oxygen_mode_unreadable",
                "Oxygen device/mode is absent or uncertain.",
                column_id,
                region=mode_region,
            )
        )
    return ObservationColumn(
        column_id,
        tuple(points),
        timestamp=timestamp,
        raw_timestamp=f"{date_text.raw} {time_text.raw} {offset_text.raw}",
        timestamp_region=time_region,
        written_total=total,
        written_total_region=total_region,
        oxygen_mode=oxygen_mode,
        oxygen_mode_region=mode_region,
        gaps=tuple(gaps),
        raw_written_total=total_text.raw,
        raw_oxygen_mode=mode_text.raw,
        timestamp_anchor_regions=(_region(digest, DATE_REGION), _region(digest, OFFSET_REGION)),
    )


def extractor_fingerprints() -> tuple[tuple[str, str], ...]:
    config = json.dumps(
        {
            "ocr_flags": OCR_FLAGS,
            "omp_thread_limit": "1",
            "max_file_bytes": MAX_FILE_BYTES,
            "max_pixels": MAX_PIXELS,
            "page_budget_seconds": PAGE_BUDGET_SECONDS,
            "process_budget_seconds": PROCESS_BUDGET_SECONDS,
            "max_ocr_bytes": MAX_OCR_BYTES,
            "minimum_text_confidence": MIN_TEXT_CONFIDENCE,
            "registration_transform": "identity_only",
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    try:
        vision_source = Path(__file__).read_bytes()
        template_source = Path(__file__).with_name("template.py").read_bytes()
    except OSError:
        raise CapabilityUnavailableError("extractor source fingerprints are unavailable") from None
    return (
        ("vision-source-sha256", hashlib.sha256(vision_source).hexdigest()),
        ("template-source-sha256", hashlib.sha256(template_source).hexdigest()),
        ("ocr-config-sha256", hashlib.sha256(config).hexdigest()),
    )


def extract_chart(path: Path, *, synthetic: bool = False) -> ExtractionResult:
    """Extract only the declared original synthetic PNG, with no inferred anchors."""
    if synthetic is not True:
        raise ChartExtractionError("explicit generated-synthetic input declaration required")
    deadline = time.monotonic() + PAGE_BUDGET_SECONDS
    image, digest = load_bounded_png(path)
    remaining_budget(deadline)
    validate_registration(image)
    executable = shutil.which("tesseract")
    if executable is None:
        raise CapabilityUnavailableError("local Tesseract is not installed")
    version_lines = (
        run_local_ocr([executable, "--version"], None, deadline)
        .decode("utf-8", errors="replace")
        .splitlines()
    )
    if not version_lines or not re.fullmatch(r"tesseract [\w.+-]{1,50}", version_lines[0]):
        raise CapabilityUnavailableError("local Tesseract version could not be established")
    title = read_text_crop(image, TITLE_REGION, executable, deadline)
    if not title.readable or title.raw != TEMPLATE_TEXT:
        raise ChartExtractionError("unsupported chart identity; synthetic template label required")
    date_text = read_text_crop(image, DATE_REGION, executable, deadline)
    offset_text = read_text_crop(image, OFFSET_REGION, executable, deadline)
    gaps: list[EvidenceGap] = []
    if parse_date_anchor(date_text) is None:
        gaps.append(
            EvidenceGap(
                "date_anchor_unreadable",
                "Visible ISO date is missing, invalid or uncertain.",
                region=_region(digest, DATE_REGION),
            )
        )
    if parse_offset_anchor(offset_text) is None:
        gaps.append(
            EvidenceGap(
                "timezone_anchor_unreadable",
                "Visible UTC offset is missing, invalid or uncertain.",
                region=_region(digest, OFFSET_REGION),
            )
        )
    columns = tuple(
        _column(image, index, digest, executable, deadline, date_text, offset_text)
        for index in range(COLUMN_COUNT)
    )
    remaining_budget(deadline)
    return ExtractionResult(
        digest,
        TEMPLATE_ID,
        WIDTH,
        HEIGHT,
        columns,
        tuple(gaps),
        (
            ("opencv", cv2.__version__),
            ("numpy", np.__version__),
            ("tesseract", version_lines[0]),
            *extractor_fingerprints(),
        ),
    )
