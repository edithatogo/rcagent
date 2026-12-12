"""Original synthetic colour grids, never a reproduction of a clinical form.

Expected observations live in tests. The generated PNG has only pixels: neither
an embedded oracle nor a sidecar is used by the reader. All dates and values are
invented. This generator deliberately does not call the clinical scoring rules.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from numpy.typing import NDArray

from adapters.obs_chart_evidence.models import Vital
from adapters.obs_chart_evidence.template import (
    ANCHORS,
    COLUMN_COUNT,
    COLUMN_WIDTH,
    DATE_REGION,
    GRID_LEFT,
    GRID_RIGHT,
    HEIGHT,
    OFFSET_REGION,
    PANELS,
    ROW_HEIGHT,
    TEMPLATE_TEXT,
    TITLE_REGION,
    WIDTH,
    Bounds,
    mode_bounds,
    time_bounds,
    total_bounds,
)

Image = NDArray[np.uint8]
_INK = (180, 40, 20)
_ZONES: tuple[tuple[int, int, int], ...] = (
    (255, 255, 255),
    (220, 250, 255),
    (218, 235, 252),
    (222, 221, 250),
    (216, 215, 250),
    (244, 225, 239),
)
_NORMAL: dict[Vital, float | str] = {
    "rr": 16,
    "spo2": 96,
    "oxygen_flow": 0,
    "sbp": 120,
    "dbp": 70,
    "hr": 80,
    "temperature": 37,
    "consciousness": "A",
    "sedation": 0,
}
_TRAJECTORY: tuple[dict[Vital, float | str], ...] = (
    _NORMAL,
    {
        "rr": 24,
        "spo2": 92,
        "oxygen_flow": 2,
        "sbp": 120,
        "dbp": 70,
        "hr": 105,
        "temperature": 37,
        "consciousness": "A",
        "sedation": 0,
    },
    {
        "rr": 36,
        "spo2": 88,
        "oxygen_flow": 6,
        "sbp": 90,
        "dbp": 50,
        "hr": 115,
        "temperature": 38.2,
        "consciousness": "P",
        "sedation": 3,
    },
    {
        "rr": 28,
        "spo2": 88,
        "oxygen_flow": 6,
        "sbp": 90,
        "dbp": 50,
        "hr": 115,
        "temperature": 38.2,
        "consciousness": "V",
        "sedation": 2,
    },
)
_VARIANTS = frozenset(
    {
        "deterioration",
        "clean",
        "normal",
        "blurred",
        "missing_time",
        "missing_date",
        "missing_timezone",
        "ambiguous",
        "off_grid",
        "missing",
        "bad_registration",
        "unknown_template",
        "missing_mode",
        "missing_total",
        "midnight",
        "bp_symbol_conflict",
    }
)


def _text(image: Image, bounds: Bounds, text: str, scale: float = 1.1) -> None:
    x0, y0, _, _ = bounds
    cv2.putText(
        image,
        text,
        (x0 + 12, y0 + 38),
        cv2.FONT_HERSHEY_DUPLEX,
        scale,
        (20, 20, 20),
        2,
        cv2.LINE_AA,
    )


def _marker(image: Image, x: int, y: int, vital: Vital, *, blurred: bool = False) -> None:
    if blurred:
        layer = np.zeros((45, 45), dtype=np.uint8)
        cv2.circle(layer, (22, 22), 5, 255, -1)
        alpha = np.asarray(cv2.GaussianBlur(layer, (0, 0), 4.5), dtype=np.float32)
        alpha = alpha[:, :, None] / 255.0
        crop = image[y - 22 : y + 23, x - 22 : x + 23]
        image[y - 22 : y + 23, x - 22 : x + 23] = (
            crop.astype(np.float32) * (1 - alpha) + np.asarray(_INK, dtype=np.float32) * alpha
        ).astype(np.uint8)
    elif vital in ("sbp", "dbp"):
        direction = 1 if vital == "sbp" else -1
        vertices = np.asarray(
            [(x, y - 6 * direction), (x - 6, y + 5 * direction), (x + 6, y + 5 * direction)],
            dtype=np.int32,
        )
        cv2.fillConvexPoly(image, vertices, _INK)
    else:
        cv2.circle(image, (x, y), 5, _INK, -1)


def generate_chart(path: Path, *, variant: str = "deterioration") -> Path:
    """Write a repeatable invented PNG; variants alter pixels, never metadata."""
    if variant not in _VARIANTS:
        raise ValueError("unknown synthetic chart variant")
    image = np.full((HEIGHT, WIDTH, 3), 255, dtype=np.uint8)
    for x0, y0, x1, y1 in ANCHORS:
        image[y0:y1, x0:x1] = 0
    _text(
        image,
        TITLE_REGION,
        "HOSPITAL OBS V1" if variant == "unknown_template" else TEMPLATE_TEXT,
        1.25,
    )
    _text(image, (1050, 40, 1680, 95), "NONCLINICAL TEST IMAGE", 0.85)
    _text(image, (70, 110, 330, 165), "Date YYYYMMDD:", 0.65)
    _text(image, (730, 110, 980, 165), "UTC offset:", 0.75)
    if variant != "missing_date":
        _text(image, DATE_REGION, "20000101")
    if variant != "missing_timezone":
        _text(image, OFFSET_REGION, "+10:00")
    _text(image, (65, 180, 320, 235), "Time (same date)", 0.65)
    _text(image, (65, 240, 320, 295), "Oxygen mode", 0.65)
    times = (
        ("23:30", "23:45", "00:15", "00:30")
        if variant == "midnight"
        else ("08:00", "08:15", "08:30", "08:45")
    )
    modes = ("RA", "RA", "RA", "RA") if variant == "normal" else ("RA", "NP", "FM", "FM")
    totals = ("0", "0", "0", "0") if variant == "normal" else ("0", "2", "8", "3")
    for column in range(COLUMN_COUNT):
        if not (variant == "missing_time" and column == 1):
            _text(image, time_bounds(column), times[column])
        if not (variant == "missing_mode" and column == 1):
            _text(image, mode_bounds(column), modes[column])
        if not (variant == "missing_total" and column == 1):
            _text(image, total_bounds(column), totals[column])
    _text(image, (65, 2130, 320, 2190), "Written total", 0.65)
    for panel in PANELS:
        cv2.putText(
            image,
            panel.label,
            (60, panel.y0 - 8),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (20, 20, 20),
            1,
            cv2.LINE_AA,
        )
        for row, band in enumerate(panel.bands):
            y0 = panel.y0 + row * ROW_HEIGHT
            image[y0 : y0 + ROW_HEIGHT, GRID_LEFT:GRID_RIGHT] = _ZONES[band.zone]
            cv2.putText(
                image,
                band.label,
                (160, y0 + 16),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (20, 20, 20),
                1,
                cv2.LINE_AA,
            )
        for y in range(panel.y0, panel.y1 + 1, ROW_HEIGHT):
            cv2.line(image, (GRID_LEFT, y), (GRID_RIGHT, y), (175, 175, 175), 1)
        for x in range(GRID_LEFT, GRID_RIGHT + 1, COLUMN_WIDTH):
            cv2.line(image, (x, panel.y0), (x, panel.y1), (175, 175, 175), 1)
        for column in range(COLUMN_COUNT):
            if variant == "missing" and column == 1 and panel.vital == "rr":
                continue
            value = (_NORMAL if variant == "normal" else _TRAJECTORY[column])[panel.vital]
            matching = [
                row
                for row, band in enumerate(panel.bands)
                if (isinstance(value, str) and band.category == value)
                or (
                    isinstance(value, (int, float))
                    and band.lower is not None
                    and band.upper is not None
                    and band.lower <= value <= band.upper
                )
            ]
            if len(matching) != 1:
                raise ValueError("invented value must have exactly one synthetic row")
            x = GRID_LEFT + column * COLUMN_WIDTH + COLUMN_WIDTH // 2
            y = panel.y0 + matching[0] * ROW_HEIGHT + ROW_HEIGHT // 2
            if variant == "off_grid" and column == 1 and panel.vital == "rr":
                y -= ROW_HEIGHT // 2
            symbol = (
                "dbp"
                if variant == "bp_symbol_conflict" and column == 1 and panel.vital == "sbp"
                else panel.vital
            )
            _marker(
                image,
                x,
                y,
                symbol,
                blurred=(column == 3 and variant in ("deterioration", "blurred")),
            )
            if variant == "ambiguous" and column == 1 and panel.vital == "rr":
                _marker(image, x, y + 2 * ROW_HEIGHT, panel.vital)
    if variant == "bad_registration":
        x0, y0, x1, y1 = ANCHORS[0]
        image[y0:y1, x0:x1] = 255
    success, encoded = cv2.imencode(".png", image)
    if not success:
        raise RuntimeError("synthetic PNG encoding failed")
    path.write_bytes(encoded.tobytes())
    return path
