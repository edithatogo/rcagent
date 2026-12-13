"""Observe a bounded synthetic coloured grid; never infer physical CTG calibration."""

from __future__ import annotations

import json
import struct
from hashlib import sha256
from itertools import pairwise
from statistics import median
from typing import Literal, TypedDict

from ._raster import Colour, open_png

_PNG = b"\x89PNG\r\n\x1a\n"
_PINK: frozenset[Colour] = frozenset(((245, 180, 200), (220, 140, 170)))
_GREEN: frozenset[Colour] = frozenset(((170, 225, 190), (140, 195, 160)))


class GridEvidence(TypedDict):
    colour_family: Literal["pink", "green"]
    vertical_line_x_px: list[int]
    horizontal_line_y_px: list[int]
    x_repeat_px: float
    y_repeat_px: float
    y_gaps_px: list[int]


class GridReceipt(TypedDict):
    schema_version: Literal["ctg-grid-observation-0.1-draft"]
    source_sha256: str
    source_bytes: int
    data_class: Literal["generated_synthetic"]
    status: Literal["detected_synthetic_grid", "negative_evidence"]
    reason: str | None
    raster_size_px: tuple[int, int] | None
    grid: GridEvidence | None
    physical_calibration: None
    calibration_admission: Literal["blocked"]
    clinical_interpretation: Literal["disabled"]
    timeline_admission: Literal["blocked"]
    receipt_sha256: str


def _digest(raw: bytes) -> str:
    return "sha256:" + sha256(raw).hexdigest()


def _result(
    scan: bytes,
    reason: str | None,
    size: tuple[int, int] | None = None,
    evidence: GridEvidence | None = None,
) -> GridReceipt:
    result: GridReceipt = {
        "schema_version": "ctg-grid-observation-0.1-draft",
        "source_sha256": _digest(scan),
        "source_bytes": len(scan),
        "data_class": "generated_synthetic",
        "status": "detected_synthetic_grid" if evidence is not None else "negative_evidence",
        "reason": reason,
        "raster_size_px": size,
        "grid": evidence,
        "physical_calibration": None,
        "calibration_admission": "blocked",
        "clinical_interpretation": "disabled",
        "timeline_admission": "blocked",
        "receipt_sha256": "",
    }
    body = {key: value for key, value in result.items() if key != "receipt_sha256"}
    result["receipt_sha256"] = _digest(
        json.dumps(
            body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode("utf-8")
    )
    return result


def _detect(pixels: bytes, width: int, height: int) -> tuple[GridEvidence | None, str | None]:
    # Deliberately only exact, thin synthetic palette lines, not general scans.
    columns, rows = [0] * width, [0] * height
    family: Literal["pink", "green"] | None = None
    raw = iter(pixels)
    for index, colour in enumerate(zip(raw, raw, raw, strict=True)):
        current: Literal["pink", "green"]
        if colour in _PINK:
            current = "pink"
        elif colour in _GREEN:
            current = "green"
        else:
            continue
        if family is not None and family != current:
            return None, "mixed_grid_palettes"
        family = current
        row, column = divmod(index, width)
        columns[column] += 1
        rows[row] += 1
    if family is None:
        return None, "grid_palette_not_found"
    occupied_x = [index for index, count in enumerate(columns) if count]
    occupied_y = [index for index, count in enumerate(rows) if count]
    span_x = occupied_x[-1] - occupied_x[0] + 1
    span_y = occupied_y[-1] - occupied_y[0] + 1
    # A straight line needs coloured ink along at least 80% of the other axis.
    xs = [index for index, count in enumerate(columns) if 5 * count >= 4 * span_y]
    ys = [index for index, count in enumerate(rows) if 5 * count >= 4 * span_x]
    if len(xs) < 5 or len(ys) < 5:
        return None, "insufficient_straight_grid_lines"
    pitch_x = (xs[-1] - xs[0]) / (len(xs) - 1)
    y_gaps = [second - first for first, second in pairwise(ys)]
    pitch_y = float(median(y_gaps))
    if (
        not 4 <= pitch_x <= 64
        or not 4 <= pitch_y <= 64
        or any(abs(x - (xs[0] + index * pitch_x)) > 1 for index, x in enumerate(xs))
        or sum(abs(gap - pitch_y) <= 1 for gap in y_gaps) * 5 < len(y_gaps) * 4
        or any(gap < pitch_y - 1 for gap in y_gaps)
    ):
        return None, "irregular_grid_spacing"
    return {
        "colour_family": family,
        "vertical_line_x_px": xs,
        "horizontal_line_y_px": ys,
        "x_repeat_px": round(pitch_x, 6),
        "y_repeat_px": pitch_y,
        "y_gaps_px": y_gaps,
    }, None


def inspect_grid(scan: object, *, data_class: str) -> GridReceipt:
    """Measure visible pixel-space grid spacing, not millimetres, time or bpm."""
    if data_class != "generated_synthetic":
        raise ValueError("grid inspection accepts generated synthetic inputs only")
    if type(scan) is not bytes:
        raise ValueError("scan must be bytes")
    if not scan.startswith(_PNG):
        return _result(scan, "unsupported_media")
    if not 24 <= len(scan) <= 16_000_000 or scan[8:16] != b"\x00\x00\x00\rIHDR":
        return _result(scan, "invalid_or_oversized_png")
    width, height = struct.unpack(">II", scan[16:24])
    if min(width, height) < 1 or max(width, height) > 4096 or width * height > 4_000_000:
        return _result(scan, "unsupported_raster_dimensions")
    try:
        image = open_png(scan)
    except ImportError:
        return _result(scan, "optional_dependency_unavailable")
    except RuntimeError:
        return _result(scan, "decoder_interface_mismatch")
    except (OSError, ValueError):
        return _result(scan, "invalid_png")
    try:
        frames: object = getattr(image, "n_frames", 1)
        if (
            image.mode != "RGB"
            or image.size != (width, height)
            or type(frames) is not int
            or frames != 1
        ):
            return _result(scan, "unsupported_raster_format")
        try:
            pixels = image.tobytes()
        except (OSError, ValueError):
            return _result(scan, "invalid_png")
        if len(pixels) != width * height * 3:
            return _result(scan, "invalid_png")
        evidence, reason = _detect(pixels, width, height)
        return _result(scan, reason, (width, height), evidence)
    finally:
        image.close()
