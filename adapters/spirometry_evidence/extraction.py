"""Template-declared spirometry digitisation; no diagnosis or inferred effort quality.

Ticks, regions, units and trace identity are observations supplied by a template
reviewer. The extractor never accepts expected curve coordinates or tabular
values as substitutes for document pixels and text.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from dataclasses import asdict, dataclass, replace
from io import BytesIO
from itertools import combinations, pairwise
from pathlib import Path
from statistics import median
from typing import Literal, Protocol

from PIL import Image

from .document import MAX_SOURCE_BYTES, MAX_TEXT_CHARACTERS, read_page

Phase = Literal["pre", "post"]
CurveKind = Literal["flow_volume", "volume_time"]
Branch = Literal["expiration", "inspiration"]
Unit = Literal["L", "L/s", "s"]
Metric = Literal["FEV1", "FVC", "FEV1/FVC", "PEF"]
TextMethod = Literal["pdf_native_text", "local_ocr"]


def _finite(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")


def _identifier(value: object, name: str) -> None:
    if not isinstance(value, str) or re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", value) is None:
        raise ValueError(f"{name} must be a bounded synthetic identifier")


@dataclass(frozen=True)
class Rect:
    left: int
    top: int
    right: int
    bottom: int

    def __post_init__(self) -> None:
        if any(type(v) is not int or v < 0 for v in self.as_tuple()):
            raise ValueError("region coordinates must be non-negative integers")
        if self.right - self.left < 2 or self.bottom - self.top < 2:
            raise ValueError("region must have positive area")

    def as_tuple(self) -> tuple[int, int, int, int]:
        return self.left, self.top, self.right, self.bottom


@dataclass(frozen=True)
class AxisTick:
    pixel: float
    value: float

    def __post_init__(self) -> None:
        _finite(self.pixel, "axis tick pixel")
        _finite(self.value, "axis tick value")
        if not 0 <= self.pixel <= 100_000 or abs(self.value) > 1_000_000:
            raise ValueError("axis tick exceeds the supported numeric bounds")


@dataclass(frozen=True)
class AxisSpec:
    unit: str
    ticks: tuple[AxisTick, ...]
    max_residual_units: float = 0.02

    def __post_init__(self) -> None:
        if self.unit not in {"L", "mL", "L/s", "mL/s", "L/min", "s", "ms"}:
            raise ValueError("axis unit is unsupported or missing")
        if type(self.ticks) is not tuple or not 2 <= len(self.ticks) <= 32:
            raise ValueError("axis requires between two and 32 observed ticks")
        if any(type(tick) is not AxisTick for tick in self.ticks):
            raise ValueError("axis ticks must be typed observations")
        _finite(self.max_residual_units, "axis residual bound")
        if not 0 <= self.max_residual_units <= 0.1:
            raise ValueError("axis residual bound is outside the supported range")


@dataclass(frozen=True)
class AxisCalibration:
    unit: Unit
    units_per_pixel: float
    intercept: float
    residual_units: float
    uncertainty_units: float
    minimum_pixel: float
    maximum_pixel: float

    def convert(self, pixel: float) -> float:
        _finite(pixel, "curve pixel")
        return self.intercept + self.units_per_pixel * pixel


def calibrate_axis(axis: AxisSpec, expected_unit: Unit) -> AxisCalibration:
    """Fit a linear axis and reject duplicate, nonmonotone or inconsistent ticks."""
    conversions: dict[str, tuple[str, float]] = {
        "L": ("L", 1),
        "mL": ("L", 0.001),
        "L/s": ("L/s", 1),
        "mL/s": ("L/s", 0.001),
        "L/min": ("L/s", 1 / 60),
        "s": ("s", 1),
        "ms": ("s", 0.001),
    }
    target, factor = conversions[axis.unit]
    if target != expected_unit:
        raise ValueError("axis units do not match the declared curve kind")
    ticks = sorted(axis.ticks, key=lambda tick: tick.pixel)
    if len({tick.pixel for tick in ticks}) != len(ticks):
        raise ValueError("axis tick pixels are duplicated")
    differences = [b.value - a.value for a, b in pairwise(ticks)]
    if not (all(value > 0 for value in differences) or all(value < 0 for value in differences)):
        raise ValueError("axis tick values are not strictly monotone")
    mean_pixel = sum(tick.pixel for tick in ticks) / len(ticks)
    mean_value = sum(tick.value * factor for tick in ticks) / len(ticks)
    denominator = sum((tick.pixel - mean_pixel) ** 2 for tick in ticks)
    if denominator < 1:
        raise ValueError("axis tick separation is insufficient")
    slope = (
        sum((tick.pixel - mean_pixel) * (tick.value * factor - mean_value) for tick in ticks)
        / denominator
    )
    intercept = mean_value - slope * mean_pixel
    residual = max(abs(intercept + slope * tick.pixel - tick.value * factor) for tick in ticks)
    if not math.isfinite(slope) or slope == 0 or residual > axis.max_residual_units + 1e-12:
        raise ValueError("axis tick calibration is nonlinear or inconsistent")
    return AxisCalibration(
        expected_unit,
        slope,
        intercept,
        residual,
        abs(slope) / 2 + residual,
        ticks[0].pixel,
        ticks[-1].pixel,
    )


@dataclass(frozen=True)
class TraceSpec:
    phase: Phase
    manoeuvre_id: str
    kind: CurveKind
    branch: Branch
    region: Rect
    x_axis: AxisSpec
    y_axis: AxisSpec
    colour_rgb: tuple[int, int, int]
    colour_tolerance: int = 45
    max_gap_pixels: int = 2
    max_thickness_pixels: int = 16
    zero_flow_deadband_pixels: int = 2

    def __post_init__(self) -> None:
        if self.phase not in ("pre", "post") or self.kind not in ("flow_volume", "volume_time"):
            raise ValueError("trace phase or curve kind is unsupported")
        _identifier(self.manoeuvre_id, "manoeuvre identity")
        if self.branch not in ("expiration", "inspiration"):
            raise ValueError("trace branch is unsupported")
        if self.kind == "volume_time" and self.branch != "expiration":
            raise ValueError("volume-time extraction requires an expiratory branch")
        if (
            type(self.region) is not Rect
            or type(self.x_axis) is not AxisSpec
            or type(self.y_axis) is not AxisSpec
        ):
            raise ValueError("trace requires typed region and axis observations")
        if (
            type(self.colour_rgb) is not tuple
            or len(self.colour_rgb) != 3
            or any(type(v) is not int or not 0 <= v <= 255 for v in self.colour_rgb)
        ):
            raise ValueError("trace colour must contain three byte values")
        for value, limit, name in (
            (self.colour_tolerance, 80, "colour tolerance"),
            (self.max_gap_pixels, 5, "gap bound"),
            (self.max_thickness_pixels, 128, "thickness bound"),
            (self.zero_flow_deadband_pixels, 8, "zero-flow dead band"),
        ):
            if type(value) is not int or not 0 <= value <= limit:
                raise ValueError(f"trace {name} is outside the supported range")
        if self.max_thickness_pixels < 1:
            raise ValueError("trace thickness bound must be positive")


@dataclass(frozen=True)
class TableSpec:
    region: Rect
    phase: Phase
    manoeuvre_id: str
    association: Literal["manoeuvre", "session_summary"] = "manoeuvre"

    def __post_init__(self) -> None:
        if type(self.region) is not Rect or self.phase not in ("pre", "post"):
            raise ValueError("table region or phase is invalid")
        _identifier(self.manoeuvre_id, "table manoeuvre identity")
        if self.association not in ("manoeuvre", "session_summary"):
            raise ValueError("table association is unsupported")


@dataclass(frozen=True)
class ReportLayout:
    version: str
    traces: tuple[TraceSpec, ...]
    tables: tuple[TableSpec, ...] = ()
    page_index: int = 0
    render_scale: float = 1.0

    def __post_init__(self) -> None:
        _identifier(self.version, "layout version")
        if type(self.page_index) is not int or not 0 <= self.page_index < 100:
            raise ValueError("layout page index is outside the supported bounds")
        _finite(self.render_scale, "render scale")
        if not 0.25 <= self.render_scale <= 4:
            raise ValueError("render scale is outside the supported bounds")
        if (
            type(self.traces) is not tuple
            or not 1 <= len(self.traces) <= 32
            or any(type(item) is not TraceSpec for item in self.traces)
        ):
            raise ValueError("layout requires between one and 32 typed trace declarations")
        if (
            type(self.tables) is not tuple
            or len(self.tables) > 16
            or any(type(item) is not TableSpec for item in self.tables)
        ):
            raise ValueError("layout table declarations are invalid")
        keys = [(item.phase, item.manoeuvre_id, item.kind, item.branch) for item in self.traces]
        if len(set(keys)) != len(keys):
            raise ValueError("layout contains duplicate trace identities")
        physical_traces = [
            (
                item.kind,
                item.branch,
                item.region,
                item.colour_rgb,
            )
            for item in self.traces
        ]
        if len(set(physical_traces)) != len(physical_traces):
            raise ValueError("one physical trace cannot be relabelled as multiple manoeuvres")
        table_keys = [(item.phase, item.manoeuvre_id) for item in self.tables]
        if len(set(table_keys)) != len(table_keys):
            raise ValueError("layout contains duplicate table identities")
        trace_attempts = {(item.phase, item.manoeuvre_id) for item in self.traces}
        if any(
            item.association == "manoeuvre"
            and (item.phase, item.manoeuvre_id) not in trace_attempts
            for item in self.tables
        ):
            raise ValueError("manoeuvre-associated table has no corresponding declared trace")


@dataclass(frozen=True)
class CurvePoint:
    """Physical centre and observed row bounds, not statistical confidence intervals."""

    x: float
    y: float
    lower_y: float | None = None
    upper_y: float | None = None


@dataclass(frozen=True)
class ExtractedCurve:
    phase: Phase
    manoeuvre_id: str
    kind: CurveKind
    branch: Branch
    page_index: int
    region: Rect
    points: tuple[CurvePoint, ...]
    x_calibration: AxisCalibration
    y_calibration: AxisCalibration
    interpolated_columns: int
    warnings: tuple[str, ...]
    pixel_support: tuple[tuple[int, int, int], ...]
    pixel_support_sha256: str


@dataclass(frozen=True)
class PrintedValue:
    metric: Metric
    phase: Phase
    manoeuvre_id: str
    value: float
    unit: str
    raw_token: str
    method: TextMethod
    page_index: int
    region: Rect
    association: Literal["manoeuvre", "session_summary"] = "manoeuvre"

    @property
    def rounding_uncertainty(self) -> float:
        """Half the displayed increment, converted to the canonical value's unit."""
        match = _TABLE_LINE.fullmatch(self.raw_token)
        if match is None:
            raise ValueError("printed token does not match the supported table grammar")
        token, raw_unit = match.group(2), match.group(3)
        decimal_places = len(token.split(".")[1]) if "." in token else 0
        return 0.5 * 10.0**-decimal_places * _PRINTED_UNIT_FACTORS[raw_unit.lower()]


@dataclass(frozen=True)
class OCRIdentity:
    engine: str
    version: str
    artifact_sha256: str
    configuration: str
    traineddata_sha256: str | None = None

    def __post_init__(self) -> None:
        _identifier(self.engine, "OCR engine")
        _identifier(self.version, "OCR version")
        if not re.fullmatch(r"[0-9a-f]{64}", self.artifact_sha256):
            raise ValueError("OCR identity requires an exact artifact digest")
        if self.traineddata_sha256 is not None and not re.fullmatch(
            r"[0-9a-f]{64}", self.traineddata_sha256
        ):
            raise ValueError("OCR identity has an invalid trained-data digest")
        if not self.configuration or len(self.configuration) > 256:
            raise ValueError("OCR identity requires a bounded configuration")


@dataclass(frozen=True)
class ExtractionResult:
    source_sha256: str
    render_sha256: str
    configuration_sha256: str
    source_format: str
    page_index: int
    width_pixels: int
    height_pixels: int
    curves: tuple[ExtractedCurve, ...]
    printed_values: tuple[PrintedValue, ...]
    warnings: tuple[str, ...]
    ocr_identity: OCRIdentity | None = None
    data_class: Literal["generated_synthetic"] = "generated_synthetic"


class OCRPort(Protocol):
    """An explicitly supplied local OCR implementation; no implicit download."""

    def read_text(self, png_bytes: bytes) -> str: ...

    @property
    def identity(self) -> OCRIdentity: ...


def _is_path(value: object) -> bool:
    return isinstance(value, Path)


@dataclass(frozen=True)
class TesseractOCR:
    """Explicit local executable pinned by its observed digest; never installed here."""

    executable: Path
    expected_sha256: str
    traineddata_directory: Path
    traineddata_sha256: str
    engine_version: str = "not_recorded"
    timeout_seconds: float = 10.0

    def __post_init__(self) -> None:
        if not _is_path(self.executable) or not self.executable.is_absolute():
            raise ValueError("local OCR requires an absolute executable path")
        if re.fullmatch(r"[0-9a-f]{64}", self.expected_sha256) is None:
            raise ValueError("local OCR requires an exact executable digest")
        if not _is_path(self.traineddata_directory) or not self.traineddata_directory.is_absolute():
            raise ValueError("local OCR requires an absolute trained-data directory")
        _ = self.identity
        _finite(self.timeout_seconds, "OCR timeout")
        if not 0 < self.timeout_seconds <= 30:
            raise ValueError("OCR timeout is outside the supported bounds")

    def read_text(self, png_bytes: bytes) -> str:
        if hashlib.sha256(self.executable.read_bytes()).hexdigest() != self.expected_sha256:
            raise ValueError("local OCR executable differs from its admitted digest")
        if (
            hashlib.sha256(
                (self.traineddata_directory / "eng.traineddata").read_bytes()
            ).hexdigest()
            != self.traineddata_sha256
        ):
            raise ValueError("local OCR trained data differs from its admitted digest")
        if not png_bytes.startswith(b"\x89PNG\r\n\x1a\n") or len(png_bytes) > MAX_SOURCE_BYTES:
            raise ValueError("local OCR requires a bounded PNG crop")
        try:
            result = subprocess.run(  # nosec B603 # caller-selected local executable, exact digest checked; fixed argv, no shell
                [
                    str(self.executable),
                    "stdin",
                    "stdout",
                    "--psm",
                    "6",
                    "-l",
                    "eng",
                    "--tessdata-dir",
                    str(self.traineddata_directory),
                ],
                input=png_bytes,
                capture_output=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ValueError("local OCR execution was unavailable or timed out") from error
        if result.returncode != 0 or len(result.stdout) > MAX_TEXT_CHARACTERS:
            raise ValueError("local OCR did not return a bounded successful result")
        try:
            return result.stdout.decode("utf-8")
        except UnicodeDecodeError as error:
            raise ValueError("local OCR did not return UTF-8 text") from error

    @property
    def identity(self) -> OCRIdentity:
        return OCRIdentity(
            "tesseract",
            self.engine_version,
            self.expected_sha256,
            "psm=6;language=eng",
            self.traineddata_sha256,
        )


def _region_inside(region: Rect, image: Image.Image) -> None:
    if region.right > image.width or region.bottom > image.height:
        raise ValueError("declared report region is outside the rendered page")


def _column_runs(rows: list[int]) -> list[list[int]]:
    runs: list[list[int]] = []
    for row in rows:
        if not runs or row > runs[-1][-1] + 1:
            runs.append([row])
        else:
            runs[-1].append(row)
    return runs


def extract_curve(image: Image.Image, trace: TraceSpec, *, page_index: int = 0) -> ExtractedCurve:
    """Read one explicitly identified branch from pixels; reject ambiguous columns."""
    _region_inside(trace.region, image)
    x_cal = calibrate_axis(trace.x_axis, "L" if trace.kind == "flow_volume" else "s")
    y_cal = calibrate_axis(trace.y_axis, "L/s" if trace.kind == "flow_volume" else "L")
    with image.crop(trace.region.as_tuple()).convert("RGB") as crop:
        pixels, width, height = crop.tobytes(), crop.width, crop.height
    columns: list[tuple[int, float, float, float]] = []
    support: list[tuple[int, int, int]] = []
    outside = False
    maximum_half_width = 0.0
    for x in range(width):
        rows: list[int] = []
        for y in range(height):
            offset = 3 * (y * width + x)
            if (
                abs(pixels[offset] - trace.colour_rgb[0]) > trace.colour_tolerance
                or abs(pixels[offset + 1] - trace.colour_rgb[1]) > trace.colour_tolerance
                or abs(pixels[offset + 2] - trace.colour_rgb[2]) > trace.colour_tolerance
            ):
                continue
            physical_y = y_cal.convert(y + trace.region.top)
            # Exclude the thick zero crossing when separating opposite branches.
            dead_band = (
                trace.zero_flow_deadband_pixels * abs(y_cal.units_per_pixel)
                + y_cal.uncertainty_units
            )
            if trace.kind == "flow_volume" and (
                (trace.branch == "expiration" and physical_y <= dead_band)
                or (trace.branch == "inspiration" and physical_y >= -dead_band)
            ):
                continue
            rows.append(y)
        if not rows:
            continue
        runs = _column_runs(rows)
        if len(runs) != 1 or len(rows) > trace.max_thickness_pixels:
            raise ValueError("trace is ambiguous or has an unresolved vertical discontinuity")
        if x in (0, width - 1) or rows[0] == 0 or rows[-1] == height - 1:
            raise ValueError("trace touches the crop boundary and may be truncated")
        maximum_half_width = max(maximum_half_width, (rows[-1] - rows[0]) / 2)
        y_pixel = float(median(rows)) + trace.region.top
        x_pixel = x + trace.region.left
        if (
            not x_cal.minimum_pixel - 1 <= x_pixel <= x_cal.maximum_pixel + 1
            or not y_cal.minimum_pixel - 1 <= y_pixel <= y_cal.maximum_pixel + 1
        ):
            outside = True
        first_value = y_cal.convert(rows[0] + trace.region.top)
        last_value = y_cal.convert(rows[-1] + trace.region.top)
        support.append((x_pixel, rows[0] + trace.region.top, rows[-1] + trace.region.top))
        columns.append(
            (
                x_pixel,
                y_pixel,
                min(first_value, last_value) - y_cal.uncertainty_units,
                max(first_value, last_value) + y_cal.uncertainty_units,
            )
        )
    if len(columns) < 8:
        raise ValueError("trace has insufficient visible pixel support")
    filled: list[tuple[float, float, float, float]] = []
    interpolated = 0
    for index, (x_pixel, y_pixel, lower_y, upper_y) in enumerate(columns):
        if index:
            previous_x, previous_y, previous_lower, previous_upper = columns[index - 1]
            gap = x_pixel - previous_x - 1
            if gap > trace.max_gap_pixels:
                raise ValueError("trace contains an unsupported disconnected gap")
            for offset in range(1, gap + 1):
                fraction = offset / (gap + 1)
                filled.append(
                    (
                        previous_x + offset,
                        previous_y + fraction * (y_pixel - previous_y),
                        min(previous_lower, lower_y),
                        max(previous_upper, upper_y),
                    )
                )
                interpolated += 1
        filled.append((x_pixel, y_pixel, lower_y, upper_y))
    points = tuple(
        CurvePoint(x_cal.convert(x), y_cal.convert(y), lower, upper)
        for x, y, lower, upper in filled
    )
    # Time order follows the calibrated time axis, not image x orientation.
    if x_cal.units_per_pixel < 0:
        points = tuple(reversed(points))
    if trace.kind == "flow_volume" and trace.branch == "inspiration":
        points = tuple(reversed(points))
    local_resolution = y_cal.uncertainty_units
    # Include the selected stroke/near-vertical extent, not merely tick-fit error.
    y_cal = replace(
        y_cal,
        uncertainty_units=y_cal.uncertainty_units + maximum_half_width * abs(y_cal.units_per_pixel),
    )
    warnings = ["scan_geometry_is_not_native_device_sampling"]
    if trace.kind == "flow_volume":
        warnings.append("zero_flow_dead_band_endpoints_not_reconstructed")
        if trace.branch == "expiration":
            warnings.extend(
                _expiratory_geometry_warnings(
                    points,
                    local_resolution,
                    trace.zero_flow_deadband_pixels * abs(y_cal.units_per_pixel) + local_resolution,
                )
            )
    if outside:
        warnings.append("trace_extends_beyond_calibrated_tick_support")
    if interpolated:
        warnings.append("bounded_pixel_gaps_interpolated")
    if trace.kind == "volume_time":
        greatest_volume = points[0].y
        for point in points:
            greatest_volume = max(greatest_volume, point.y)
            if point.y + 2 * y_cal.uncertainty_units < greatest_volume:
                warnings.append("nonmonotone_volume_time_candidate_artifact")
                break
    return ExtractedCurve(
        trace.phase,
        trace.manoeuvre_id,
        trace.kind,
        trace.branch,
        page_index,
        trace.region,
        points,
        x_cal,
        y_cal,
        interpolated,
        tuple(warnings),
        tuple(support),
        hashlib.sha256(json.dumps(support, separators=(",", ":")).encode()).hexdigest(),
    )


def _expiratory_geometry_warnings(
    points: tuple[CurvePoint, ...], resolution: float, dead_band: float
) -> list[str]:
    """Name visible shape candidates without inferring cough or clinical validity.

    Local row intervals prevent a broad initial upstroke from suppressing later
    visible reversals. The endpoint threshold is a pixel-derived resolution
    floor, not an ATS/ERS physiological cutoff.
    """
    warnings: list[str] = []
    peak = max(range(len(points)), key=lambda index: points[index].y)
    minimum_upper = points[peak].upper_y
    if minimum_upper is not None:
        for point in points[peak + 1 :]:
            if point.lower_y is None or point.upper_y is None:
                continue
            if point.lower_y > minimum_upper + 2 * resolution:
                warnings.append("post_peak_expiratory_flow_reversal_candidate")
                break
            minimum_upper = min(minimum_upper, point.upper_y)
    terminal_lower = points[-1].lower_y
    if terminal_lower is not None and terminal_lower > 2 * dead_band:
        warnings.append("terminal_expiratory_flow_above_zero_candidate")
    return warnings


def _reject_reused_pixel_support(curves: tuple[ExtractedCurve, ...]) -> None:
    """One source mask cannot establish two attempts by changed crop or tolerance.

    A 95% overlap of the smaller selected mask is treated as unresolved reuse,
    not evidence of another attempt. Coordinates are global page pixels; equal
    physical measurements in two separate panels remain distinguishable.
    """
    for left, right in combinations(curves, 2):
        if (left.phase, left.manoeuvre_id) == (right.phase, right.manoeuvre_id) or (
            left.page_index,
            left.kind,
            left.branch,
        ) != (right.page_index, right.kind, right.branch):
            continue
        left_rows = {x: (minimum, maximum) for x, minimum, maximum in left.pixel_support}
        shared = 0
        for x, minimum, maximum in right.pixel_support:
            if x in left_rows:
                other_minimum, other_maximum = left_rows[x]
                shared += max(0, min(maximum, other_maximum) - max(minimum, other_minimum) + 1)
        left_count = sum(maximum - minimum + 1 for _, minimum, maximum in left.pixel_support)
        right_count = sum(maximum - minimum + 1 for _, minimum, maximum in right.pixel_support)
        if shared * 100 >= 95 * min(left_count, right_count):
            raise ValueError("different manoeuvres reuse overlapping source trace pixels")


_TABLE_LINE = re.compile(
    r"^(FEV1/FVC|FEV1|FVC|PEF)\s*[:=]?\s*([0-9]+(?:\.[0-9]+)?)\s*(L/min|mL/s|L/s|mL|L|%|fraction)\s*$",
    re.IGNORECASE,
)

_PRINTED_UNIT_FACTORS: dict[str, float] = {
    "l": 1.0,
    "ml": 0.001,
    "l/s": 1.0,
    "ml/s": 0.001,
    "l/min": 1 / 60,
    "%": 0.01,
    "fraction": 1.0,
}


def _printed_interval(value: PrintedValue, maximum: float) -> tuple[float, float]:
    """Retain closed rounding bounds, with directed floating-point arithmetic."""
    uncertainty = value.rounding_uncertainty
    return (
        max(
            math.nextafter(0.0, math.inf),
            math.nextafter(value.value - uncertainty, -math.inf),
        ),
        min(maximum, math.nextafter(value.value + uncertainty, math.inf)),
    )


def parse_printed_table(
    text: object, table: TableSpec, *, method: TextMethod, page_index: int = 0
) -> tuple[PrintedValue, ...]:
    """Parse a single explicitly associated column with required printed units."""
    if not isinstance(text, str) or len(text) > MAX_TEXT_CHARACTERS:
        raise ValueError("printed table text exceeds the supported bounds")
    if method not in ("pdf_native_text", "local_ocr"):
        raise ValueError("printed table extraction method is unsupported")
    found: dict[Metric, PrintedValue] = {}
    for line in text.replace("₁", "1").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = _TABLE_LINE.fullmatch(stripped)
        if match is None:
            if re.search(r"FEV|FVC|PEF", stripped, re.IGNORECASE):
                raise ValueError("printed table has ambiguous columns, tokens or units")
            continue
        metric_text, token, raw_unit = match.groups()
        metric: Metric
        if metric_text.upper() == "FEV1":
            metric = "FEV1"
        elif metric_text.upper() == "FVC":
            metric = "FVC"
        elif metric_text.upper() == "PEF":
            metric = "PEF"
        else:
            metric = "FEV1/FVC"
        if metric in found:
            raise ValueError("printed table contains duplicate or conflicting measurements")
        unit = raw_unit.lower()
        value = float(token) * _PRINTED_UNIT_FACTORS[unit]
        canonical = "L"
        if metric in ("FEV1", "FVC"):
            if unit not in ("l", "ml"):
                raise ValueError("printed volume has incompatible units")
            maximum = 15.0
        elif metric == "PEF":
            if unit not in ("l/s", "l/min", "ml/s"):
                raise ValueError("printed peak flow has incompatible units")
            canonical, maximum = "L/s", 30.0
        else:
            if unit not in ("%", "fraction"):
                raise ValueError("printed ratio has incompatible units")
            canonical, maximum = "fraction", 1.0
        if not math.isfinite(value) or not 0 < value <= maximum:
            raise ValueError("printed measurement is outside the supported physical range")
        found[metric] = PrintedValue(
            metric,
            table.phase,
            table.manoeuvre_id,
            value,
            canonical,
            stripped,
            method,
            page_index,
            table.region,
            table.association,
        )
    if set(found) != {"FEV1", "FVC", "FEV1/FVC", "PEF"}:
        raise ValueError("printed table is incomplete")
    fev1_low, fev1_high = _printed_interval(found["FEV1"], 15.0)
    fvc_low, fvc_high = _printed_interval(found["FVC"], 15.0)
    ratio_low, ratio_high = _printed_interval(found["FEV1/FVC"], 1.0)
    if fev1_low > fvc_high:
        raise ValueError("printed FEV1 exceeds FVC")
    # Positive-volume division is monotonic. Intersect its attainable range
    # with the ratio's physical ceiling; one-ULP expansion covers arithmetic
    # rounding at touching endpoints, rather than adding a fixed tolerance.
    attainable_low = math.nextafter(fev1_low / fvc_high, -math.inf)
    attainable_high = min(1.0, math.nextafter(fev1_high / fvc_low, math.inf))
    if ratio_high < attainable_low or ratio_low > attainable_high:
        raise ValueError("printed ratio conflicts with the printed volumes")
    return tuple(found[metric] for metric in ("FEV1", "FVC", "FEV1/FVC", "PEF"))


def extract_report(
    path: Path,
    layout: ReportLayout,
    *,
    data_class: Literal["generated_synthetic"],
    ocr: OCRPort | None = None,
) -> ExtractionResult:
    """Extract an invented source using explicit layout and optional local OCR."""
    if data_class != "generated_synthetic":
        raise ValueError("this adapter accepts generated-synthetic sources only")
    if type(layout) is not ReportLayout:
        raise ValueError("report extraction requires a typed layout")
    ocr_identity = None if ocr is None else ocr.identity
    if ocr_identity is not None and type(ocr_identity) is not OCRIdentity:
        raise ValueError("local OCR must supply a typed reproducibility identity")
    try:
        with path.open("rb") as handle:
            payload = handle.read(MAX_SOURCE_BYTES + 1)
    except OSError as error:
        raise ValueError("synthetic report source is unavailable") from error
    page = read_page(
        payload,
        page_index=layout.page_index,
        scale=layout.render_scale,
        text_regions=tuple(table.region.as_tuple() for table in layout.tables),
    )
    try:
        for table in layout.tables:
            _region_inside(table.region, page.image)
        curves = tuple(
            extract_curve(page.image, trace, page_index=layout.page_index)
            for trace in layout.traces
        )
        _reject_reused_pixel_support(curves)
        printed: list[PrintedValue] = []
        warnings: list[str] = []
        for table, native_text in zip(layout.tables, page.native_text, strict=True):
            text, method = native_text, "pdf_native_text"
            if text is None and ocr is not None:
                with page.image.crop(table.region.as_tuple()) as crop:
                    buffer = BytesIO()
                    crop.save(buffer, format="PNG")
                text = ocr.read_text(buffer.getvalue())
                method = "local_ocr"
            if text is None:
                warnings.append(
                    f"{table.phase}.{table.manoeuvre_id}:printed_table_unavailable_without_local_ocr"
                )
                continue
            typed_method: TextMethod = "local_ocr" if method == "local_ocr" else "pdf_native_text"
            printed.extend(
                parse_printed_table(text, table, method=typed_method, page_index=layout.page_index)
            )
        render_bytes = (
            f"RGB:{page.image.width}:{page.image.height}:".encode() + page.image.tobytes()
        )
        configuration = json.dumps(
            {
                "layout": asdict(layout),
                "ocr": None if ocr_identity is None else asdict(ocr_identity),
            },
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode()
        return ExtractionResult(
            hashlib.sha256(payload).hexdigest(),
            hashlib.sha256(render_bytes).hexdigest(),
            hashlib.sha256(configuration).hexdigest(),
            page.source_format,
            layout.page_index,
            page.image.width,
            page.image.height,
            curves,
            tuple(printed),
            tuple(warnings),
            ocr_identity,
        )
    finally:
        page.image.close()
