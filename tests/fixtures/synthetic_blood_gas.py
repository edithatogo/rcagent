"""Invented thermal slips; image pixels never encode expected OCR corrections.

The corruption scenario uses the same source image as the consistent scenario.
Its pH corruption is injected into an observed OCR transcript separately, so it
cannot be mistaken for a naturally observed recognition failure.
"""

from __future__ import annotations

import math
import re
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from adapters.blood_gas_evidence.imaging import ImageExtraction

SCENARIOS = ("consistent", "ocr_digit_corruption", "uncalibrated_clock")


def render_slip(
    path: Path,
    *,
    scenario: str = "consistent",
    fade: bool = True,
    skew_degrees: float = 2.0,
) -> Path:
    """Render reproducible, visibly labelled invented data with Pillow's bundled font."""
    if scenario not in SCENARIOS:
        raise ValueError("unsupported synthetic blood-gas scenario")
    if not math.isfinite(skew_degrees) or abs(skew_degrees) > 3:
        raise ValueError("synthetic skew must be finite and within three degrees")
    timestamp = (
        "2026-01-15T10:00:00+10:00"
        if scenario == "uncalibrated_clock"
        else "2026-01-15T09:00:00+10:00"
    )
    lines = (
        "SYNTHETIC - INVENTED TEST DATA",
        "i-STAT EC8+",
        "Specimen: Arterial",
        f"Analysis time: {timestamp}",
        "Temperature basis: 37 C",
        "pH 7.18",
        "pCO2 40 mmHg",
        "HCO3 actual 14.9 mmol/L",
        "Na+ 140 mmol/L",
        "K+ 6.8 mmol/L",
        "Cl- 104 mmol/L",
        "AG(K) 27.9 mmol/L",
        "SYNTHETIC - NOT A CLINICAL RECORD",
    )
    size = (1300, 900)
    if fade:
        gradient = ImageOps.fit(Image.linear_gradient("L"), size)
        image = ImageOps.colorize(gradient, (249, 249, 249), (250, 250, 250)).convert("L")
    else:
        image = Image.new("L", size, 255)
    drawing = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=34)
    for index, line in enumerate(lines):
        drawing.text((55, 40 + index * 60), line, fill=172 if fade else 0, font=font)
    rotated = image.rotate(
        skew_degrees,
        resample=Image.Resampling.BICUBIC,
        expand=True,
        fillcolor=250 if fade else 255,
    )
    rotated.save(path, format="PNG", dpi=(300, 300))
    return path


def corrupt_ph(extraction: ImageExtraction) -> ImageExtraction:
    """Inject one declared OCR digit error after OCR; never alter the source image."""
    lines = list(extraction.lines)
    changed = 0
    for index, line in enumerate(lines):
        text, count = re.subn(r"(?i)(\bpH\s+)7\.18\b", r"\g<1>7.48", line.text)
        if count:
            lines[index] = replace(line, text=text)
            changed += count
    if changed != 1:
        raise ValueError("corruption requires exactly one observed pH 7.18 row")
    transcript = "\n".join(line.text for line in lines).encode("utf-8")
    return replace(
        extraction,
        lines=tuple(lines),
        transcript_sha256=sha256(transcript).hexdigest(),
        simulation="ph_digit_corruption",
        parent_transcript_sha256=extraction.transcript_sha256,
    )
