"""Invented CTG strips and separate numerical truth; never patient-derived.

The generator draws latent functions onto a grid through an affine transform.
Its truth arrays are retained only for tests, never supplied to the digitiser.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from typing import Literal

from adapters.ctg_evidence._raster import Colour, Point, draw_module, image_module
from adapters.ctg_evidence.contracts import Affine, Calibration

Pattern = Literal["normal", "decelerative"]
GridColour = Literal["pink", "green"]
Interval = tuple[float, float]


@dataclass(frozen=True)
class SyntheticCtg:
    png: bytes
    calibration: Calibration
    seconds: tuple[float, ...]
    fhr_bpm: tuple[float, ...]
    toco_relative: tuple[float, ...]
    size: tuple[int, int]


def _latent(t: float, pattern: Pattern) -> tuple[float, float]:
    # Invented analytic functions, not a clinical "normal" or acidosis oracle.
    fhr = 140 + 3 * math.sin(2 * math.pi * t / 9) + 1.1 * math.sin(2 * math.pi * t / 2.7)
    if pattern == "decelerative":
        fhr -= 48 * math.exp(-((t - 75) ** 2) / (2 * 12**2))
    toco = 8 + 55 * math.exp(-((t - 55) ** 2) / (2 * 12**2))
    return fhr, toco


def generate_ctg(
    *,
    pattern: Pattern = "normal",
    grid_colour: GridColour = "pink",
    seed: int = 7,
    skew: float = 0.0,
    noise: int = 0,
    duration_seconds: int = 120,
    pixels_per_cm: float = 240.0,
    paper_speed_cm_min: float = 1.0,
    fhr_range: tuple[float, float] = (30.0, 240.0),
    fhr_dropout: tuple[Interval, ...] = (),
    toco_dropout: tuple[Interval, ...] = (),
    competing_fhr: bool = False,
) -> SyntheticCtg:
    """Render an explicit-scale synthetic PNG; Pillow is needed only on call.

    Noise is seeded pale scanner speckle. The bounded generator deliberately
    does not represent nonlinear paper curl, monochrome grids or real scans.
    """
    if pattern not in ("normal", "decelerative") or grid_colour not in ("pink", "green"):
        raise ValueError("unsupported synthetic pattern or grid colour")
    if not 0 <= noise <= 40 or not math.isfinite(skew) or abs(skew) > 0.08:
        raise ValueError("synthetic noise or skew exceeds fixture envelope")
    if not 1 <= duration_seconds <= 300 or not 60 <= pixels_per_cm <= 300:
        raise ValueError("synthetic duration or pixel scale exceeds fixture envelope")
    if paper_speed_cm_min not in (1.0, 2.0, 3.0) or not fhr_range[0] < fhr_range[1]:
        raise ValueError("invalid synthetic paper calibration")

    x_start = 60.0
    x_end = x_start + duration_seconds * pixels_per_cm * paper_speed_cm_min / 60
    fhr_top, fhr_bottom = 50.0, 470.0
    toco_top, toco_bottom = 520.0, 720.0
    paper_width, paper_height = x_end + 60, 800.0
    affine: Affine = (1.0, skew, 64.0, -skew / 2, 1.0, 64.0)

    def position(x: float, y: float) -> Point:
        # Explicit forward geometry is independent of the extraction mapping.
        return x + skew * y + 64, -skew * x / 2 + y + 64

    size = (
        math.ceil(paper_width + abs(skew) * paper_height + 128),
        math.ceil(paper_height + abs(skew) * paper_width / 2 + 128),
    )
    image = image_module().new("RGB", size, (255, 255, 255))
    draw = draw_module().Draw(image)
    grid: Colour = (245, 180, 200) if grid_colour == "pink" else (170, 225, 190)
    major: Colour = (220, 140, 170) if grid_colour == "pink" else (140, 195, 160)
    ink: Colour = (20, 20, 20)

    # A 1 mm horizontal division is px/cm / 10: six seconds at 1 cm/min.
    for step in range(math.floor((x_end - x_start) / (pixels_per_cm / 10)) + 1):
        x = x_start + step * pixels_per_cm / 10
        draw.line(
            [position(x, fhr_top), position(x, toco_bottom)],
            major if step % 10 == 0 else grid,
        )
    for top, bottom in ((fhr_top, fhr_bottom), (toco_top, toco_bottom)):
        for y in range(int(top), int(bottom) + 1, 10):
            draw.line([position(x_start, y), position(x_end, y)], grid)

    rng = random.Random(seed)
    for _ in range(noise * 120):
        x, y = rng.randrange(size[0]), rng.randrange(size[1])
        grey = rng.randint(245 - noise, 255)
        draw.point((x, y), (grey, grey, grey))

    draw.text(position(20, 8), "GENERATED SYNTHETIC CTG - NO PATIENT DATA", ink)
    draw.text(position(20, 28), f"FHR bpm {fhr_range[0]:g}-{fhr_range[1]:g}", ink)
    draw.text(position(20, 490), "TOCO: relative units", ink)
    draw.text(position(20, 750), f"Paper speed {paper_speed_cm_min:g} cm/min", ink)

    seconds = tuple(i / 4 for i in range(duration_seconds * 4 + 1))
    values = tuple(_latent(t, pattern) for t in seconds)
    fhr_bpm = tuple(pair[0] for pair in values)
    toco_relative = tuple(pair[1] for pair in values)

    for channel, truth, gaps in (
        ("fhr", fhr_bpm, fhr_dropout),
        ("toco", toco_relative, toco_dropout),
    ):
        previous: Point | None = None
        for t, value in zip(seconds, truth, strict=True):
            if any(start <= t < end for start, end in gaps):
                previous = None
                continue
            x = x_start + t * pixels_per_cm * paper_speed_cm_min / 60
            if channel == "fhr":
                y = fhr_bottom - (value - fhr_range[0]) * (fhr_bottom - fhr_top) / (
                    fhr_range[1] - fhr_range[0]
                )
            else:
                y = toco_bottom - value * (toco_bottom - toco_top) / 100
            point = position(x, y)
            if previous is not None:
                draw.line([previous, point], ink, 2)
            else:
                draw.point(point, ink)
            previous = point

    if competing_fhr:
        y = fhr_bottom - (180 - fhr_range[0]) * (fhr_bottom - fhr_top) / (
            fhr_range[1] - fhr_range[0]
        )
        draw.line([position(x_start, y), position(x_end, y)], ink, 2)

    output = BytesIO()
    image.save(output, "PNG")
    image.close()
    png = output.getvalue()
    calibration = Calibration(
        source_sha256=f"sha256:{sha256(png).hexdigest()}",
        paper_speed_cm_min=paper_speed_cm_min,
        pixels_per_cm=pixels_per_cm,
        fhr_min_bpm=fhr_range[0],
        fhr_max_bpm=fhr_range[1],
        x_start=x_start,
        x_end=x_end,
        fhr_top=fhr_top,
        fhr_bottom=fhr_bottom,
        toco_top=toco_top,
        toco_bottom=toco_bottom,
        confidence=1.0,
        axes_visible=True,
        evidence_ref="generated-synthetic-ctg-v1",
        affine=affine,
    )
    return SyntheticCtg(png, calibration, seconds, fhr_bpm, toco_relative, size)
