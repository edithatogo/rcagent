"""Geometry of an original synthetic chart; no clinical form artwork is reproduced."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Vital

Bounds = tuple[int, int, int, int]
TEMPLATE_ID = "synthetic-obs-v1"
TEMPLATE_TEXT = "SYNTHETIC OBS V1"
WIDTH = 1800
HEIGHT = 2280
COLUMN_COUNT = 4
GRID_LEFT = 340
COLUMN_WIDTH = 340
GRID_RIGHT = GRID_LEFT + COLUMN_COUNT * COLUMN_WIDTH
ROW_HEIGHT = 22
TITLE_REGION: Bounds = (75, 40, 850, 95)
DATE_REGION: Bounds = (340, 110, 690, 165)
OFFSET_REGION: Bounds = (1000, 110, 1250, 165)
ANCHORS: tuple[Bounds, ...] = (
    (25, 25, 41, 41),
    (1759, 25, 1775, 41),
    (25, 2239, 41, 2255),
    (1759, 2239, 1775, 2255),
)


@dataclass(frozen=True, slots=True)
class Band:
    label: str
    lower: float | None = None
    upper: float | None = None
    category: str | None = None
    zone: int = 0


@dataclass(frozen=True, slots=True)
class Panel:
    vital: Vital
    label: str
    y0: int
    bands: tuple[Band, ...]

    @property
    def y1(self) -> int:
        return self.y0 + len(self.bands) * ROW_HEIGHT

    def bounds(self, column: int) -> Bounds:
        x0 = GRID_LEFT + column * COLUMN_WIDTH
        return x0 + 4, self.y0 + 1, x0 + COLUMN_WIDTH - 4, self.y1


_DEFINITIONS: tuple[tuple[Vital, str, tuple[Band, ...]], ...] = (
    (
        "rr",
        "RR (breaths/min)",
        (
            Band("35-50", 35, 50, zone=5),
            Band("30-34", 30, 34, zone=3),
            Band("25-29", 25, 29, zone=2),
            Band("21-24", 21, 24, zone=1),
            Band("17-20", 17, 20),
            Band("13-16", 13, 16),
            Band("9-12", 9, 12, zone=1),
            Band("0-8", 0, 8, zone=5),
        ),
    ),
    (
        "spo2",
        "SpO2 (%)",
        (
            Band("98-100", 98, 100),
            Band("95-97", 95, 97),
            Band("90-94", 90, 94, zone=1),
            Band("85-89", 85, 89, zone=2),
            Band("70-84", 70, 84, zone=3),
        ),
    ),
    (
        "oxygen_flow",
        "Oxygen (L/min)",
        (
            Band("12-14", 12, 14, zone=3),
            Band("6-11", 6, 11, zone=2),
            Band("2-5", 2, 5, zone=1),
            Band("0", 0, 0),
        ),
    ),
    (
        "sbp",
        "Systolic BP (mmHg)",
        (
            Band("200-220", 200, 220, zone=5),
            *tuple(
                Band(
                    f"{v}-{v + 9}",
                    v,
                    v + 9,
                    zone=5 if v < 90 else 2 if v >= 170 or v == 90 else 1 if v in (100, 160) else 0,
                )
                for v in range(190, 59, -10)
            ),
        ),
    ),
    (
        "dbp",
        "Diastolic BP (mmHg)",
        tuple(Band(f"{v}-{v + 9}", v, v + 9) for v in range(110, 39, -10)),
    ),
    (
        "hr",
        "Heart rate (beats/min)",
        (
            Band("140-159", 140, 159, zone=5),
            *tuple(
                Band(
                    f"{v}-{v + 9}",
                    v,
                    v + 9,
                    zone=5
                    if v < 40
                    else 3
                    if v == 130
                    else 2
                    if v in (40, 110, 120)
                    else 1
                    if v == 100
                    else 0,
                )
                for v in range(130, 29, -10)
            ),
        ),
    ),
    (
        "temperature",
        "Temperature (degC)",
        (
            Band("39.5-40.5", 39.5, 40.5, zone=2),
            Band("38.5-39.4", 38.5, 39.4, zone=2),
            Band("38.0-38.4", 38, 38.4, zone=1),
            Band("37.5-37.9", 37.5, 37.9),
            Band("37.0-37.4", 37, 37.4),
            Band("36.1-36.9", 36.1, 36.9),
            Band("35.1-36.0", 35.1, 36, zone=1),
            Band("34.1-35.0", 34.1, 35, zone=2),
            Band("33.0-34.0", 33, 34, zone=3),
        ),
    ),
    (
        "consciousness",
        "Consciousness (ACVPU)",
        (
            Band("Alert", category="A"),
            Band("New confusion", category="C", zone=4),
            Band("Voice", category="V", zone=1),
            Band("Pain", category="P", zone=5),
            Band("Unresponsive", category="U", zone=5),
        ),
    ),
    (
        "sedation",
        "Sedation (separate score)",
        (
            Band("0", 0, 0),
            Band("1", 1, 1, zone=1),
            Band("2", 2, 2, zone=2),
            Band("3", 3, 3, zone=5),
        ),
    ),
)


def _panels() -> tuple[Panel, ...]:
    panels: list[Panel] = []
    y0 = 330
    for vital, label, bands in _DEFINITIONS:
        panel = Panel(vital, label, y0, bands)
        panels.append(panel)
        y0 = panel.y1 + 26
    return tuple(panels)


PANELS = _panels()

# Original synthetic-v1 printed parameter names and row legends only. Dynamic
# observation, timestamp, oxygen-mode and written-total pixels are outside this
# region. The fixed-layout reader requires this exact curated OpenCV 4.13
# rendering; changing any label requires a reviewed template revision.
LEGEND_REGION: Bounds = (50, 300, GRID_LEFT - 4, PANELS[-1].y1 + 1)
LEGEND_SHA256 = "0bff261064feb2cb06e673cf56e0fe2c509847561bfc9e9ca66bc7a2343a4294"


def time_bounds(column: int) -> Bounds:
    left = GRID_LEFT + column * COLUMN_WIDTH
    return left + 25, 180, left + COLUMN_WIDTH - 25, 235


def mode_bounds(column: int) -> Bounds:
    left = GRID_LEFT + column * COLUMN_WIDTH
    return left + 25, 240, left + COLUMN_WIDTH - 25, 295


def total_bounds(column: int) -> Bounds:
    left = GRID_LEFT + column * COLUMN_WIDTH
    return left + 25, 2130, left + COLUMN_WIDTH - 25, 2190
