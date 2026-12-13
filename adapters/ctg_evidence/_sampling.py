"""Internal pure raster sampling for calibrated synthetic CTG strips."""

from __future__ import annotations

import math
from typing import Literal

from .contracts import Calibration, ChannelEvidence, SampleStatus


def paper_to_scan(c: Calibration, x: float, y: float) -> tuple[float, float]:
    a, b, shift_x, d, e, shift_y = c.affine
    return a * x + b * y + shift_x, d * x + e * y + shift_y


def sample_channel(
    pixels: bytes,
    width: int,
    c: Calibration,
    xs: list[float],
    top: float,
    bottom: float,
    low: float,
    high: float,
    units: Literal["bpm", "relative"],
) -> ChannelEvidence:
    values: list[float | None] = []
    states: list[SampleStatus] = []
    height = len(pixels) // (3 * width)
    for x in xs:
        runs: list[list[int]] = []
        outside = False
        for y in range(math.ceil(top), math.floor(bottom) + 1):
            scan_x, scan_y = paper_to_scan(c, x, y)
            col, row = round(scan_x), round(scan_y)
            if not (0 <= col < width and 0 <= row < height):
                outside = True
                break
            at = 3 * (row * width + col)
            red, green, blue = pixels[at : at + 3]
            if max(red, green, blue) < 110 and max(red, green, blue) - min(red, green, blue) < 40:
                if not runs or y != runs[-1][-1] + 1:
                    runs.append([])
                runs[-1].append(y)
        if outside:
            values.append(None)
            states.append("ambiguous")
        elif not runs:
            values.append(None)
            states.append("missing")
        elif len(runs) != 1 or len(runs[0]) > 12 or runs[0][0] <= top or runs[0][-1] >= bottom:
            values.append(None)
            states.append("ambiguous")
        else:
            centre = sum(runs[0]) / len(runs[0])
            values.append(round(high - (centre - top) * (high - low) / (bottom - top), 6))
            states.append("observed")
    missing, ambiguous = states.count("missing"), states.count("ambiguous")
    return {
        "units": units,
        "values": values,
        "sample_status": states,
        "sample_count": len(xs),
        "missing_samples": missing,
        "ambiguous_samples": ambiguous,
        "signal_loss_percent": round(100 * (missing + ambiguous) / len(xs), 6),
        "ambiguous_percent": round(100 * ambiguous / len(xs), 6),
    }
