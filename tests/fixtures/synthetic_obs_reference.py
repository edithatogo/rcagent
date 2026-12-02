"""Original monochrome coordinate grids, not reproductions of a clinical form.

Only factual line coordinates are shared with the reference profile. No form
artwork, logos, risk colours, copied page layout or clinical entries are used.
The literal coordinates below are independently frozen test inputs; this file
must not import the implementation's profile or measured output.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True, slots=True)
class OriginalGrid:
    width: int
    height: int
    pixels: bytes


def original_grid(
    *,
    variant: str = "clean",
    target: int = 0,
    line_level: int = 0,
    shift_px: int = 0,
) -> OriginalGrid:
    """Draw authored test lines in empty space; no PDF or image is read."""
    if variant not in {
        "clean",
        "missing",
        "extra",
        "displaced",
        "thick",
        "solid-dash",
        "missing-guide",
    }:
        raise ValueError("unknown original-grid fixture variant")
    image = np.full((1684, 2268), 255, dtype=np.uint8)
    boxes = ((174.143, 395.558, 531.942, 608.771, 21), (668.826, 316.283, 1085.519, 440.299, 24))
    rows = (
        (
            395.558,
            407.403,
            419.248,
            431.093,
            442.938,
            454.784,
            466.629,
            478.474,
            490.319,
            502.164,
            514.010,
            525.855,
            537.700,
            549.545,
            561.390,
            573.236,
            585.081,
            596.926,
            608.771,
        ),
        (
            316.283,
            325.142,
            334.000,
            342.858,
            351.716,
            360.575,
            369.433,
            378.292,
            387.150,
            396.008,
            404.866,
            413.725,
            422.583,
            431.441,
            440.299,
        ),
    )
    for panel, (left, top, right, bottom, count) in enumerate(boxes):
        for index in range(count + 1):
            if panel == target and variant == "missing" and index == 4:
                continue
            x = round(2 * (left + (right - left) * index / count)) + shift_px
            thickness = 1
            if panel == target and index == 4:
                if variant == "displaced":
                    x += 5
                elif variant == "thick":
                    thickness = 7
            cv2.line(image, (x, round(top * 2)), (x, round(bottom * 2)), line_level, thickness)
        if panel == target and variant == "extra":
            x = round(2 * (left + (right - left) * 4.5 / count)) + shift_px
            cv2.line(image, (x, round(top * 2)), (x, round(bottom * 2)), line_level, 1)
        x0, x1 = round(left * 2) + shift_px, round(right * 2) + shift_px
        for index, y in enumerate(rows[panel]):
            if panel == target and variant == "missing-guide" and index == 4:
                continue
            iy = round(y * 2)
            if panel == 1 and index == 8 and variant != "solid-dash":
                for x in range(x0, x1, 8):
                    cv2.line(image, (x, iy), (min(x + 3, x1), iy), line_level, 1)
            else:
                cv2.line(image, (x0, iy), (x1, iy), line_level, 1)
    # A visibly different label away from the two measured regions makes saved
    # debugging views unambiguous; it is never used as an extraction oracle.
    cv2.putText(image, "ORIGINAL GRID TEST", (70, 1500), cv2.FONT_HERSHEY_SIMPLEX, 2, 0, 3)
    return OriginalGrid(2268, 1684, image.tobytes())
