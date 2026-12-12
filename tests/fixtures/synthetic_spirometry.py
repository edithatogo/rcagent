"""Original spirometry plots rendered as PNG and visible native/scanned PDF.

The generator's oracle is deliberately separate from the template supplied to
the extractor. No production module imports this fixture or its signals.
"""

from __future__ import annotations

import math
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from PIL import Image, ImageDraw, ImageFont

from adapters.spirometry_evidence.extraction import (
    AxisSpec,
    AxisTick,
    Phase,
    Rect,
    ReportLayout,
    TableSpec,
    TraceSpec,
)

FixtureKind = Literal["normal", "obstructive", "poor_effort", "cough_artifact"]
PRE_COLOUR = (20, 80, 200)
POST_COLOUR = (205, 45, 35)
WIDTH, HEIGHT = 1160, 1180


@dataclass(frozen=True)
class SignalOracle:
    phase: Phase
    time_volume: tuple[tuple[float, float], ...]
    flow_volume: tuple[tuple[float, float], ...]
    fev1_l: float
    fvc_l: float
    pef_l_s: float


@dataclass(frozen=True)
class SyntheticReport:
    png_path: Path
    pdf_path: Path
    scanned_pdf_path: Path
    layout: ReportLayout
    oracle: tuple[SignalOracle, ...]


def synthetic_signal(kind: FixtureKind, phase: Phase) -> SignalOracle:
    """Generate simple analytic traces; these are illustrations, not physiology models."""
    if kind not in ("normal", "obstructive", "poor_effort", "cough_artifact"):
        raise ValueError("unknown synthetic spirometry fixture")
    fvc = 4.2 if phase == "pre" else 4.4
    decay = 0.55 if phase == "pre" else 0.5
    if kind == "obstructive":
        decay = 1.4 if phase == "pre" else 1.15
    if kind == "poor_effort":
        fvc, decay = 2.5, 0.75
    duration = 1.25 if kind == "poor_effort" else 7.8
    points: list[tuple[float, float]] = []
    flows: list[tuple[float, float]] = []
    # A finite initial acceleration avoids an artificial vertical first pixel.
    rise = 0.12
    peak = fvc / (decay + rise / 2)
    if kind == "obstructive":
        peak = fvc / (rise / 2 + 0.4 * decay * 0.25 + 0.6 * decay * 1.7)
    for index in range(round((duration + 0.15) / 0.005) + 1):
        time = round(-0.15 + index * 0.005, 6)
        if time < 0:
            volume, flow = 0.0, 0.0
        elif time <= rise:
            flow = peak * time / rise
            volume = peak * time * time / (2 * rise)
        else:
            elapsed = time - rise
            if kind == "obstructive":
                # Two time constants give a deliberately scooped descending limb.
                slow, fast, weight = decay * 1.7, decay * 0.25, 0.4
                normaliser = rise / 2 + weight * fast + (1 - weight) * slow
                amplitude = fvc / normaliser
                volume = amplitude * (
                    rise / 2
                    + weight * fast * (1 - math.exp(-elapsed / fast))
                    + (1 - weight) * slow * (1 - math.exp(-elapsed / slow))
                )
                flow = amplitude * (
                    weight * math.exp(-elapsed / fast) + (1 - weight) * math.exp(-elapsed / slow)
                )
            else:
                volume = peak * (rise / 2 + decay * (1 - math.exp(-elapsed / decay)))
                flow = peak * math.exp(-elapsed / decay)
        if kind == "cough_artifact" and 0.43 <= time <= 0.52:
            bump = math.sin((time - 0.43) / 0.09 * math.pi)
            flow += 2.5 * bump
            volume += 0.06 * bump
        # Analytic peak tangent intersects volume zero at rise/2. FEV1 is
        # volume at one second after that ATS/ERS time zero, including BEV.
        points.append((round(time - rise / 2, 6), volume))
        if time >= 0:
            flows.append((volume, flow))
    fev1 = next(volume for time, volume in points if abs(time - 1) < 1e-6)
    return SignalOracle(
        phase, tuple(points), tuple(flows), fev1, points[-1][1], max(flow for _, flow in flows)
    )


def report_layout(*, scale: float = 1.0) -> ReportLayout:
    """Coordinates/ticks/colour identity only; no expected curve values."""

    def rect(left: int, top: int, right: int, bottom: int) -> Rect:
        return Rect(*(round(value * scale) for value in (left, top, right, bottom)))

    def axis(unit: str, points: tuple[tuple[float, float], ...]) -> AxisSpec:
        return AxisSpec(unit, tuple(AxisTick(pixel * scale, value) for pixel, value in points))

    flow_x = axis("L", ((80, 0), (285, 3), (490, 6)))
    time_x = axis("s", ((633.125, -0.3), (650, 0), (1100, 8)))
    traces: list[TraceSpec] = []
    tables: list[TableSpec] = []
    for phase, colour, table_region in (
        ("pre", PRE_COLOUR, rect(60, 900, 530, 1070)),
        ("post", POST_COLOUR, rect(610, 900, 1110, 1070)),
    ):
        typed_phase: Phase = "pre" if phase == "pre" else "post"
        offset = 0 if phase == "pre" else 420
        phase_flow_y = axis("L/s", ((80 + offset, 10), (300 + offset, 0), (410 + offset, -5)))
        phase_time_y = axis("L", ((390 + offset, 0), (245 + offset, 3), (100 + offset, 6)))
        for branch in ("expiration", "inspiration"):
            typed_branch: Literal["expiration", "inspiration"] = (
                "expiration" if branch == "expiration" else "inspiration"
            )
            traces.append(
                TraceSpec(
                    typed_phase,
                    f"{phase}_1",
                    "flow_volume",
                    typed_branch,
                    rect(60, 55 + offset, 520, 425 + offset),
                    flow_x,
                    phase_flow_y,
                    colour,
                    max_thickness_pixels=round(64 * scale),
                    zero_flow_deadband_pixels=round(2 * scale),
                )
            )
        traces.append(
            TraceSpec(
                typed_phase,
                f"{phase}_1",
                "volume_time",
                "expiration",
                rect(620, 55 + offset, 1130, 425 + offset),
                time_x,
                phase_time_y,
                colour,
                max_thickness_pixels=round(64 * scale),
            )
        )
        tables.append(TableSpec(table_region, typed_phase, f"{phase}_1"))
    return ReportLayout("synthetic-spirometry-v1", tuple(traces), tuple(tables))


def _table_lines(signal: SignalOracle) -> tuple[str, ...]:
    fev1, fvc = round(signal.fev1_l, 2), round(signal.fvc_l, 2)
    return (
        f"FEV1 {fev1:.2f} L",
        f"FVC {fvc:.2f} L",
        f"FEV1/FVC {100 * fev1 / fvc:.1f} %",
        f"PEF {signal.pef_l_s:.2f} L/s",
    )


def _draw_report(kind: FixtureKind) -> tuple[Image.Image, tuple[SignalOracle, ...]]:
    image = Image.new("RGB", (WIDTH, HEIGHT), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=24)
    small = ImageFont.load_default(size=16)
    draw.text(
        (60, 15), "GENERATED SYNTHETIC SPIROMETRY - NOT A PATIENT RECORD", fill="black", font=small
    )
    for offset in (0, 420):
        phase_label = "PRE" if offset == 0 else "POST"
        draw.text(
            (60, 38 + offset), f"{phase_label}: FLOW (L/s) / VOLUME (L)", fill="black", font=small
        )
        draw.text(
            (620, 38 + offset), f"{phase_label}: VOLUME (L) / TIME (s)", fill="black", font=small
        )
        draw.line(((633.125, 80 + offset), (633.125, 400 + offset)), fill=(220, 220, 220), width=1)
        draw.text((620, 405 + offset), "-0.3", fill="black", font=small)
        for volume in range(7):
            x = 80 + volume * 410 / 6
            draw.line(((x, 75 + offset), (x, 410 + offset)), fill=(220, 220, 220), width=1)
            draw.text((x - 5, 425 + offset), str(volume), fill="black", font=small)
        for flow in (-5, 0, 5, 10):
            y = 300 + offset - flow * 22
            draw.line(((70, y), (500, y)), fill=(210, 210, 210), width=1)
            draw.text((25, y - 7), str(flow), fill="black", font=small)
        for time in range(0, 9, 2):
            x = 650 + time * 450 / 8
            draw.line(((x, 80 + offset), (x, 400 + offset)), fill=(220, 220, 220), width=1)
            draw.text((x - 5, 425 + offset), str(time), fill="black", font=small)
        for volume in range(7):
            y = 390 + offset - volume * 290 / 6
            draw.line(((635, y), (1110, y)), fill=(220, 220, 220), width=1)
            draw.text((610, y - 7), str(volume), fill="black", font=small)
    draw.text((60, 872), "PRE measurements", fill="black", font=font)
    draw.text((610, 872), "POST measurements", fill="black", font=font)
    oracles = (synthetic_signal(kind, "pre"), synthetic_signal(kind, "post"))
    for signal, colour, table_left, offset in (
        (oracles[0], PRE_COLOUR, 65, 0),
        (oracles[1], POST_COLOUR, 615, 420),
    ):
        fv_points = [
            (80 + volume * 410 / 6, 300 + offset - flow * 22) for volume, flow in signal.flow_volume
        ]
        draw.line(fv_points, fill=colour, width=2)
        inspiration = [
            (signal.fvc_l * (1 - index / 300), -3.5 * math.sin(index / 300 * math.pi))
            for index in range(301)
        ]
        draw.line(
            [(80 + volume * 410 / 6, 300 + offset - flow * 22) for volume, flow in inspiration],
            fill=colour,
            width=2,
        )
        draw.line(
            [
                (650 + time * 450 / 8, 390 + offset - volume * 290 / 6)
                for time, volume in signal.time_volume
            ],
            fill=colour,
            width=2,
        )
        for index, line in enumerate(_table_lines(signal)):
            draw.text((table_left, 905 + index * 37), line, fill="black", font=font)
    return image, oracles


def _native_pdf(image: Image.Image, signals: tuple[SignalOracle, ...]) -> bytes:
    """Write a tiny original PDF: raster curves plus visible native table text."""
    raster = image.copy()
    draw = ImageDraw.Draw(raster)
    for region in (Rect(60, 900, 530, 1070), Rect(610, 900, 1110, 1070)):
        draw.rectangle(region.as_tuple(), fill="white")
    image_stream = zlib.compress(raster.tobytes())
    raster.close()
    commands = [f"q {WIDTH} 0 0 {HEIGHT} 0 0 cm /Im0 Do Q"]
    for signal, left in zip(signals, (65, 615), strict=True):
        for index, line in enumerate(_table_lines(signal)):
            commands.append(f"BT /F1 24 Tf {left} {HEIGHT - 928 - index * 37} Td ({line}) Tj ET")
    content = "\n".join(commands).encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {WIDTH} {HEIGHT}] /Resources << /XObject << /Im0 4 0 R >> /Font << /F1 6 0 R >> >> /Contents 5 0 R >>".encode(),
        f"<< /Type /XObject /Subtype /Image /Width {WIDTH} /Height {HEIGHT} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode /Length {len(image_stream)} >>\nstream\n".encode()
        + image_stream
        + b"\nendstream",
        f"<< /Length {len(content)} >>\nstream\n".encode() + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    result = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for number, payload in enumerate(objects, 1):
        offsets.append(len(result))
        result.extend(f"{number} 0 obj\n".encode() + payload + b"\nendobj\n")
    xref = len(result)
    result.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        result.extend(f"{offset:010d} 00000 n \n".encode())
    result.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    )
    return bytes(result)


def generate_report(directory: Path, kind: FixtureKind = "normal") -> SyntheticReport:
    directory.mkdir(parents=True, exist_ok=True)
    png, pdf, scanned = (
        directory / f"{kind}{suffix}" for suffix in (".png", ".pdf", "-scanned.pdf")
    )
    image, signals = _draw_report(kind)
    try:
        image.save(png, format="PNG")
        image.save(scanned, format="PDF", resolution=72, quality=100, subsampling=0)
        pdf.write_bytes(_native_pdf(image, signals))
    finally:
        image.close()
    return SyntheticReport(png, pdf, scanned, report_layout(), signals)
