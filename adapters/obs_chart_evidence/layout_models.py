"""Strict, standard-library-only facts for the single public SAGO reference.

This receipt describes a measured blank form, never patient observations, chart
applicability, clinical qualification or authenticated execution. Geometry is in
PDF points or the fixed scale-two raster, with top-left origins throughout.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Literal, TypeGuard, TypeVar

SOURCE_URL = "https://www.cec.health.nsw.gov.au/__data/assets/pdf_file/0012/258699/NSW-Health-Standard-Adult-General-Observation-Chart.PDF"
SOURCE_SHA256 = "c0d20ede85b89a18e1b1685cfce5022f72bb272b06174cf1754becbb901d1d8f"
SOURCE_BYTES = 476_329
PROFILE_ID = "sago-smr110010-nh606512-061125-reference-v1"
PAGE_SIZE_PT = (1133.8599853515625, 841.8900146484375)
RASTER_SIZE_PX = (2268, 1684)
RENDER_SCALE = 2
GEOMETRY_TOLERANCE_PX = 1.75
ANCHOR_TOLERANCE_PT = 1.0
DARK_THRESHOLD = 160
VERTICAL_DENSITY = 0.8
_RUNTIME_KEYS = ("python", "platform", "pypdfium2", "pdfium", "pillow", "opencv", "numpy")
Box = tuple[float, float, float, float]
PixelBox = tuple[int, int, int, int]


@dataclass(frozen=True, slots=True)
class PanelProfile:
    panel_id: str
    logical_page: int
    column_count: int
    sample_box_pt: Box
    horizontal_y_pt: tuple[float, ...]
    dashed_guide_index: int | None = None

    @property
    def sample_region_px(self) -> PixelBox:
        x0, y0, x1, y1 = self.sample_box_pt
        return (
            math.floor(x0 * RENDER_SCALE) - 2,
            math.ceil(y0 * RENDER_SCALE) + 2,
            math.ceil(x1 * RENDER_SCALE) + 3,
            math.floor(y1 * RENDER_SCALE) - 2,
        )


PANEL_PROFILES = (
    PanelProfile(
        "sago-p2-cardiorespiratory",
        2,
        21,
        (174.143, 395.558, 531.942, 608.771),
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
    ),
    PanelProfile(
        "sago-p3-neuro-temperature",
        3,
        24,
        (668.826, 316.283, 1085.519, 440.299),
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
        dashed_guide_index=8,
    ),
)


@dataclass(frozen=True, slots=True)
class AnchorProfile:
    anchor_id: str
    physical_page: int
    text: str
    expected_box_pt: Box


ANCHOR_PROFILES = (
    AnchorProfile("title-left", 1, "GENERAL OBSERVATION CHART", (67.388, 72.347, 285.012, 82.707)),
    AnchorProfile(
        "title-right", 1, "GENERAL OBSERVATION CHART", (605.798, 72.067, 823.422, 82.427)
    ),
    AnchorProfile("logical-page-2", 1, "Page 2 of 4", (515.885, 817.167, 565.785, 826.537)),
    AnchorProfile("logical-page-3", 1, "Page 3 of 4", (1078.505, 817.167, 1128.405, 826.537)),
    AnchorProfile("form-id", 1, "SMR110010", (45.781, 144.985, 52.432, 194.170)),
    AnchorProfile("literal-imprint", 1, "NH606512 061125", (53.912, 764.175, 58.292, 813.407)),
    AnchorProfile("logical-page-1", 2, "Page 1 of 4", (459.164, 818.584, 509.064, 827.954)),
    AnchorProfile("logical-page-4", 2, "Page 4 of 4", (1019.575, 818.552, 1069.475, 827.922)),
)

# The fingerprint binds all sampling and acceptance constants, including the
# deliberate dashed temperature guide. It contains no source artwork.
CONFIGURATION_SHA256 = sha256(
    json.dumps(
        {
            "profile_id": PROFILE_ID,
            "source_sha256": SOURCE_SHA256,
            "source_bytes": SOURCE_BYTES,
            "page_size_pt": PAGE_SIZE_PT,
            "raster_size_px": RASTER_SIZE_PX,
            "render_scale": RENDER_SCALE,
            "dark_threshold": DARK_THRESHOLD,
            "vertical_density": VERTICAL_DENSITY,
            "geometry_tolerance_px": GEOMETRY_TOLERANCE_PX,
            "anchor_tolerance_pt": ANCHOR_TOLERANCE_PT,
            "page_tolerance_pt": 0.02,
            "solid_density_min": 0.95,
            "dashed_density_range": (0.35, 0.65),
            "horizontal_search_radius_px": 2,
            "vertical_run_max_px": 4,
            "panels": [
                {
                    "id": p.panel_id,
                    "logical_page": p.logical_page,
                    "columns": p.column_count,
                    "sample_box_pt": p.sample_box_pt,
                    "horizontal_y_pt": p.horizontal_y_pt,
                    "dashed_guide_index": p.dashed_guide_index,
                }
                for p in PANEL_PROFILES
            ],
            "anchors": [
                {
                    "id": a.anchor_id,
                    "physical_page": a.physical_page,
                    "text": a.text,
                    "expected_box_pt": a.expected_box_pt,
                }
                for a in ANCHOR_PROFILES
            ],
        },
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
).hexdigest()


_Record = TypeVar("_Record")


def _exact(value: object, cls: type[_Record]) -> _Record:
    if not isinstance(value, cls) or type(value) is not cls:
        raise ValueError(f"layout record must be a concrete {cls.__name__}")
    return value


def _tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


def _number(value: object) -> float:
    if type(value) not in (int, float) or not isinstance(value, (int, float)):
        raise ValueError("layout coordinate must be a finite number")
    try:
        result = float(value)
    except OverflowError:
        raise ValueError("layout coordinate must be a finite number") from None
    if not math.isfinite(result):
        raise ValueError("layout coordinate must be a finite number")
    return result


def _integer(value: object, low: int, high: int) -> None:
    if type(value) is not int or not low <= value <= high:
        raise ValueError("layout integer is outside its bounds")


def _box(value: object) -> None:
    if not _tuple(value) or len(value) != 4:
        raise ValueError("layout box must contain four coordinates")
    left, top, right, bottom = (_number(v) for v in value)
    if not (0 <= left < right <= PAGE_SIZE_PT[0] and 0 <= top < bottom <= PAGE_SIZE_PT[1]):
        raise ValueError("layout box is outside its page")


def _near(observed: float, expected: float, tolerance: float) -> bool:
    return abs(_number(observed) - expected) <= tolerance


def panel_profile(panel_id: str) -> PanelProfile:
    if type(panel_id) is str:
        for profile in PANEL_PROFILES:
            if profile.panel_id == panel_id:
                return profile
    raise ValueError("unknown reference panel")


def validate_page_frame(width: float, height: float, media: Box, crop: Box, rotation: int) -> None:
    """Check the observed native frame before any raster allocation."""
    _integer(rotation, 0, 0)
    _box(media)
    _box(crop)
    expected_box = (0.0, 0.0, *PAGE_SIZE_PT)
    if (
        not _near(width, PAGE_SIZE_PT[0], 0.02)
        or not _near(height, PAGE_SIZE_PT[1], 0.02)
        or any(not _near(a, b, 0.02) for a, b in zip(media, expected_box, strict=True))
        or crop != media
    ):
        raise ValueError("reference page frame differs from the pinned profile")


@dataclass(frozen=True, slots=True)
class LayoutPageMeasurement:
    physical_page: int
    width_pt: float
    height_pt: float
    media_box_pt: Box
    crop_box_pt: Box
    rotation: int
    raster_size_px: tuple[int, int] | None

    def __post_init__(self) -> None:
        _exact(self, LayoutPageMeasurement)
        _integer(self.physical_page, 1, 2)
        validate_page_frame(
            self.width_pt, self.height_pt, self.media_box_pt, self.crop_box_pt, self.rotation
        )
        if self.physical_page == 1:
            if not _tuple(self.raster_size_px) or len(self.raster_size_px) != 2:
                raise ValueError("observation page requires a measured raster size")
            for value in self.raster_size_px:
                _integer(value, 1, 3000)
            if self.raster_size_px != RASTER_SIZE_PX:
                raise ValueError("reference raster dimensions differ from fixed scale two")
        elif self.raster_size_px is not None:
            raise ValueError("instruction page is not rendered by this profile")

    def to_dict(self) -> dict[str, object]:
        LayoutPageMeasurement.__post_init__(self)
        return {
            "physical_page": self.physical_page,
            "width_pt": self.width_pt,
            "height_pt": self.height_pt,
            "media_box_pt": list(self.media_box_pt),
            "crop_box_pt": list(self.crop_box_pt),
            "rotation": self.rotation,
            "raster_size_px": list(self.raster_size_px) if self.raster_size_px else None,
        }


@dataclass(frozen=True, slots=True)
class LayoutAnchorMeasurement:
    anchor_id: str
    physical_page: int
    observed_text: str
    bounds_pt: Box

    def __post_init__(self) -> None:
        _exact(self, LayoutAnchorMeasurement)
        _integer(self.physical_page, 1, 2)
        _box(self.bounds_pt)
        if type(self.anchor_id) is not str or type(self.observed_text) is not str:
            raise ValueError("reference anchor identifiers and text must be strings")
        profiles = [p for p in ANCHOR_PROFILES if p.anchor_id == self.anchor_id]
        if len(profiles) != 1:
            raise ValueError("unknown reference anchor")
        profile = profiles[0]
        if (
            self.physical_page != profile.physical_page
            or self.observed_text != profile.text
            or any(
                not _near(a, b, ANCHOR_TOLERANCE_PT)
                for a, b in zip(self.bounds_pt, profile.expected_box_pt, strict=True)
            )
        ):
            raise ValueError("reference printed anchor differs from its expected position or text")

    def to_dict(self) -> dict[str, object]:
        LayoutAnchorMeasurement.__post_init__(self)
        return {
            "anchor_id": self.anchor_id,
            "physical_page": self.physical_page,
            "observed_text": self.observed_text,
            "bounds_pt": list(self.bounds_pt),
        }


@dataclass(frozen=True, slots=True)
class LayoutGuideMeasurement:
    guide_index: int
    y_px: int
    dark_fraction: float

    def __post_init__(self) -> None:
        _exact(self, LayoutGuideMeasurement)
        _integer(self.guide_index, 0, 30)
        _integer(self.y_px, 0, RASTER_SIZE_PX[1] - 1)
        if not 0 <= _number(self.dark_fraction) <= 1:
            raise ValueError("guide dark fraction must be in [0, 1]")

    def to_dict(self) -> dict[str, object]:
        LayoutGuideMeasurement.__post_init__(self)
        return {
            "guide_index": self.guide_index,
            "y_px": self.y_px,
            "dark_fraction": self.dark_fraction,
        }


@dataclass(frozen=True, slots=True)
class LayoutPanelMeasurement:
    panel_id: str
    physical_page: int
    logical_page: int
    sample_region_px: PixelBox
    column_boundaries_px: tuple[float, ...]
    horizontal_guides: tuple[LayoutGuideMeasurement, ...]

    @property
    def column_count(self) -> int:
        return len(self.column_boundaries_px) - 1

    def __post_init__(self) -> None:
        _exact(self, LayoutPanelMeasurement)
        profile = panel_profile(self.panel_id)
        _integer(self.physical_page, 1, 1)
        _integer(self.logical_page, 2, 3)
        if not _tuple(self.sample_region_px) or len(self.sample_region_px) != 4:
            raise ValueError("panel sampling region requires four pixel coordinates")
        for value in self.sample_region_px:
            _integer(value, 0, 3000)
        if (
            self.sample_region_px != profile.sample_region_px
            or self.logical_page != profile.logical_page
        ):
            raise ValueError("panel identity or sampling region differs from profile")
        if (
            not _tuple(self.column_boundaries_px)
            or len(self.column_boundaries_px) != profile.column_count + 1
        ):
            raise ValueError("reference grid has an unexpected number of column boundaries")
        x0, _, x1, _ = profile.sample_box_pt
        for index, measured in enumerate(self.column_boundaries_px):
            expected = RENDER_SCALE * (x0 + (x1 - x0) * index / profile.column_count)
            if not _near(_number(measured), expected, GEOMETRY_TOLERANCE_PX):
                raise ValueError("reference grid boundary is displaced")
        if not _tuple(self.horizontal_guides) or len(self.horizontal_guides) != len(
            profile.horizontal_y_pt
        ):
            raise ValueError("reference grid has an incomplete horizontal guide ledger")
        for index, guide in enumerate(self.horizontal_guides):
            guide = _exact(guide, LayoutGuideMeasurement)
            guide.__post_init__()
            minimum, maximum = (0.35, 0.65) if index == profile.dashed_guide_index else (0.95, 1.0)
            if (
                guide.guide_index != index
                or not _near(guide.y_px, RENDER_SCALE * profile.horizontal_y_pt[index], 2.0)
                or not minimum <= guide.dark_fraction <= maximum
            ):
                raise ValueError("reference horizontal guide differs from the solid/dashed profile")

    def to_dict(self) -> dict[str, object]:
        LayoutPanelMeasurement.__post_init__(self)
        return {
            "panel_id": self.panel_id,
            "physical_page": self.physical_page,
            "logical_page": self.logical_page,
            "sample_region_px": list(self.sample_region_px),
            "column_count": self.column_count,
            "column_boundaries_px": list(self.column_boundaries_px),
            "horizontal_guides": [guide.to_dict() for guide in self.horizontal_guides],
        }


@dataclass(frozen=True, slots=True)
class ObsChartLayoutReceipt:
    runtime_versions: tuple[tuple[str, str], ...]
    implementation_sha256: tuple[tuple[str, str], ...]
    pages: tuple[LayoutPageMeasurement, ...]
    panels: tuple[LayoutPanelMeasurement, ...]
    anchors: tuple[LayoutAnchorMeasurement, ...]
    source_url: str = SOURCE_URL
    source_sha256: str = SOURCE_SHA256
    source_bytes: int = SOURCE_BYTES
    profile_id: str = PROFILE_ID
    configuration_sha256: str = CONFIGURATION_SHA256
    schema_version: Literal["obs-chart-layout-receipt-1.0"] = "obs-chart-layout-receipt-1.0"
    status: Literal["reference_structure_verified"] = field(
        default="reference_structure_verified", init=False
    )
    clinical_input_admitted: Literal[False] = field(default=False, init=False)
    observation_extraction_available: Literal[False] = field(default=False, init=False)
    panel_clocks: Literal["independent"] = field(default="independent", init=False)
    timezone: None = field(default=None, init=False)

    def __post_init__(self) -> None:
        _exact(self, ObsChartLayoutReceipt)
        fixed: tuple[tuple[object, object], ...] = (
            (self.source_url, SOURCE_URL),
            (self.source_sha256, SOURCE_SHA256),
            (self.source_bytes, SOURCE_BYTES),
            (self.profile_id, PROFILE_ID),
            (self.configuration_sha256, CONFIGURATION_SHA256),
            (self.schema_version, "obs-chart-layout-receipt-1.0"),
            (self.status, "reference_structure_verified"),
            (self.clinical_input_admitted, False),
            (self.observation_extraction_available, False),
            (self.panel_clocks, "independent"),
            (self.timezone, None),
        )
        if any(type(value) is not type(expected) or value != expected for value, expected in fixed):
            raise ValueError("reference receipt fixed identity or capability claims changed")
        if not _tuple(self.runtime_versions) or len(self.runtime_versions) != len(_RUNTIME_KEYS):
            raise ValueError("reference runtime versions are incomplete")
        for pair, expected in zip(self.runtime_versions, _RUNTIME_KEYS, strict=True):
            if not _tuple(pair) or len(pair) != 2:
                raise ValueError("reference runtime version must be a key/value tuple")
            key, value = pair
            if (
                type(key) is not str
                or key != expected
                or type(value) is not str
                or not 0 < len(value) <= 256
            ):
                raise ValueError("reference runtime identity is invalid")
        implementation_names = ("layout_models.py", "sago_reference.py")
        if not _tuple(self.implementation_sha256) or len(self.implementation_sha256) != 2:
            raise ValueError("reference implementation identities are incomplete")
        for pair, expected in zip(self.implementation_sha256, implementation_names, strict=True):
            if not _tuple(pair) or len(pair) != 2:
                raise ValueError("reference implementation identity must be a key/digest tuple")
            key, value = pair
            if (
                type(key) is not str
                or key != expected
                or type(value) is not str
                or re.fullmatch(r"[0-9a-f]{64}", value) is None
            ):
                raise ValueError("reference implementation identity is invalid")
        if not _tuple(self.pages) or len(self.pages) != 2:
            raise ValueError("reference receipt requires both physical pages")
        for index, page in enumerate(self.pages, 1):
            page = _exact(page, LayoutPageMeasurement)
            page.__post_init__()
            if page.physical_page != index:
                raise ValueError("reference page ledger must be ordered and unique")
        if not _tuple(self.panels) or len(self.panels) != 2:
            raise ValueError("reference receipt requires both independent panels")
        for panel, profile in zip(self.panels, PANEL_PROFILES, strict=True):
            panel = _exact(panel, LayoutPanelMeasurement)
            panel.__post_init__()
            if panel.panel_id != profile.panel_id:
                raise ValueError("reference panel ledger must be ordered and unique")
        if not _tuple(self.anchors) or len(self.anchors) != len(ANCHOR_PROFILES):
            raise ValueError("reference receipt requires every printed anchor")
        for anchor, profile in zip(self.anchors, ANCHOR_PROFILES, strict=True):
            anchor = _exact(anchor, LayoutAnchorMeasurement)
            anchor.__post_init__()
            if anchor.anchor_id != profile.anchor_id:
                raise ValueError("reference anchor ledger must be ordered and unique")

    def to_dict(self) -> dict[str, object]:
        """Revalidate nested records; a receipt is evidence, not an attestation."""
        ObsChartLayoutReceipt.__post_init__(self)
        return {
            "schema_version": self.schema_version,
            "status": self.status,
            "source_url": self.source_url,
            "source_sha256": self.source_sha256,
            "source_bytes": self.source_bytes,
            "profile_id": self.profile_id,
            "configuration_sha256": self.configuration_sha256,
            "runtime_versions": dict(self.runtime_versions),
            "implementation_sha256": dict(self.implementation_sha256),
            "clinical_input_admitted": self.clinical_input_admitted,
            "observation_extraction_available": self.observation_extraction_available,
            "panel_clocks": self.panel_clocks,
            "timezone": self.timezone,
            "pages": [page.to_dict() for page in self.pages],
            "panels": [panel.to_dict() for panel in self.panels],
            "anchors": [anchor.to_dict() for anchor in self.anchors],
        }

    def to_json(self) -> str:
        return (
            json.dumps(
                ObsChartLayoutReceipt.to_dict(self), sort_keys=True, indent=2, allow_nan=False
            )
            + "\n"
        )
