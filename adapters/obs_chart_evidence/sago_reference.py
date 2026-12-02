"""Offline structural probe for exact, unmodified public SAGO reference bytes.

The source gate runs before optional imports. Native text is used only for eight
printed anchors; OpenCV thresholding measures two blank grids. Neither this
module nor its receipt reads patient entries or activates clinical extraction.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import math
import os
import platform
import stat
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from threading import Lock
from typing import Protocol, TypeGuard, runtime_checkable

from .layout_models import (
    ANCHOR_PROFILES,
    ANCHOR_TOLERANCE_PT,
    DARK_THRESHOLD,
    PANEL_PROFILES,
    RASTER_SIZE_PX,
    RENDER_SCALE,
    SOURCE_BYTES,
    SOURCE_SHA256,
    VERTICAL_DENSITY,
    AnchorProfile,
    Box,
    LayoutAnchorMeasurement,
    LayoutGuideMeasurement,
    LayoutPageMeasurement,
    LayoutPanelMeasurement,
    ObsChartLayoutReceipt,
    PanelProfile,
    validate_page_frame,
)

_NATIVE_LOCK = Lock()


class ReferenceSourceError(ValueError):
    """The selected input was not the explicitly admitted public reference."""


class ReferenceCapabilityError(RuntimeError):
    """An installed optional local runtime was unavailable or failed."""


class ReferenceStructureError(ValueError):
    """Actual native output did not satisfy the bounded reference structure."""


@dataclass(frozen=True, slots=True)
class GrayRaster:
    """Owned grayscale bytes; no native handles survive conversion."""

    width: int
    height: int
    pixels: bytes

    def __post_init__(self) -> None:
        if (
            type(self) is not GrayRaster
            or type(self.width) is not int
            or type(self.height) is not int
            or (self.width, self.height) != RASTER_SIZE_PX
            or type(self.pixels) is not bytes
            or len(self.pixels) != self.width * self.height
        ):
            raise ReferenceStructureError(
                "reference raster must be bounded grayscale at fixed scale two"
            )


@runtime_checkable
class _Callable(Protocol):
    def __call__(self, *args: object, **kwargs: object) -> object: ...


def _member(owner: object, name: str) -> object:
    return getattr(owner, name)


def _call(owner: object, name: str, *args: object, **kwargs: object) -> object:
    method = _member(owner, name)
    if not isinstance(method, _Callable) or not callable(method):
        raise ReferenceCapabilityError("installed reference runtime has an incompatible interface")
    return method(*args, **kwargs)


def _tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


def _integer(value: object, low: int = 0, high: int = 100_000) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ReferenceStructureError("native reference integer is outside its bounds")
    return value


def _number(value: object) -> float:
    if type(value) not in (int, float) or not isinstance(value, (int, float)):
        raise ReferenceStructureError("native reference coordinate must be finite")
    try:
        result = float(value)
    except OverflowError:
        raise ReferenceStructureError("native reference coordinate must be finite") from None
    if not math.isfinite(result):
        raise ReferenceStructureError("native reference coordinate must be finite")
    return result


def _box(value: object) -> Box:
    if not _tuple(value) or len(value) != 4:
        raise ReferenceStructureError("native reference box must contain four coordinates")
    return (_number(value[0]), _number(value[1]), _number(value[2]), _number(value[3]))


def _text(value: object, limit: int = 256) -> str:
    if type(value) is not str or not 0 < len(value) <= limit:
        raise ReferenceStructureError("native reference text exceeds its bounded anchor contract")
    return value


def _read_reference(path: object, public_reference: bool) -> bytes:
    if public_reference is not True:
        raise ReferenceSourceError("explicit public-reference selection is required")
    if not isinstance(path, Path):
        raise ReferenceSourceError("public reference must be a local Path")
    try:
        # O_NOFOLLOW closes a symlink race where supported; O_NONBLOCK avoids
        # waiting on a FIFO before fstat can reject non-regular inputs.
        if path.is_symlink():
            raise ReferenceSourceError("public reference must be a regular file, not a symlink")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        descriptor = os.open(path, flags)
        try:
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_size != SOURCE_BYTES:
                raise ReferenceSourceError(
                    "public reference size or file type differs from the pinned source"
                )
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                raw = stream.read(SOURCE_BYTES + 1)
        finally:
            os.close(descriptor)
    except OSError:
        raise ReferenceSourceError(
            "public reference could not be read as a bounded regular file"
        ) from None
    if len(raw) != SOURCE_BYTES or sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ReferenceSourceError(
            "public reference SHA-256 differs from the pinned unmodified source"
        )
    return raw


def _load_runtime() -> tuple[object, tuple[tuple[str, str], ...]]:
    pdfium: object = importlib.import_module("pypdfium2")
    cv: object = importlib.import_module("cv2")
    numpy: object = importlib.import_module("numpy")
    versions = (
        ("python", platform.python_version()),
        ("platform", platform.platform()),
        ("pypdfium2", importlib.metadata.version("pypdfium2")),
        ("pdfium", str(_member(pdfium, "PDFIUM_INFO"))),
        ("pillow", importlib.metadata.version("pillow")),
        ("opencv", _text(_member(cv, "__version__"))),
        ("numpy", _text(_member(numpy, "__version__"))),
    )
    return pdfium, versions


@dataclass(frozen=True, slots=True)
class _PageFrame:
    width_pt: float
    height_pt: float
    media_box_pt: Box
    crop_box_pt: Box
    rotation: int


def _page_frame(page: object) -> _PageFrame:
    size = _call(page, "get_size")
    if not _tuple(size) or len(size) != 2:
        raise ReferenceStructureError("native reference page size requires width and height")
    frame = _PageFrame(
        _number(size[0]),
        _number(size[1]),
        _box(_call(page, "get_mediabox", fallback_ok=False)),
        _box(_call(page, "get_cropbox", fallback_ok=False)),
        _integer(_call(page, "get_rotation"), high=360),
    )
    validate_page_frame(
        frame.width_pt, frame.height_pt, frame.media_box_pt, frame.crop_box_pt, frame.rotation
    )
    return frame


def _render(page: object) -> GrayRaster:
    bitmap = _call(
        page,
        "render",
        scale=RENDER_SCALE,
        rotation=0,
        crop=(0, 0, 0, 0),
        may_draw_forms=False,
        draw_annots=False,
    )
    try:
        image = _call(bitmap, "to_pil")
        try:
            width = _integer(_member(image, "width"), 1, 3000)
            height = _integer(_member(image, "height"), 1, 3000)
            if (width, height) != RASTER_SIZE_PX:
                raise ReferenceStructureError(
                    "rendered reference dimensions differ from fixed scale two"
                )
            gray = _call(image, "convert", "L")
            try:
                if (
                    _integer(_member(gray, "width"), 1, 3000) != width
                    or _integer(_member(gray, "height"), 1, 3000) != height
                ):
                    raise ReferenceStructureError(
                        "grayscale conversion changed reference dimensions"
                    )
                pixels = _call(gray, "tobytes")
                if type(pixels) is not bytes:
                    raise ReferenceStructureError("rendered grayscale pixels must be bytes")
                return GrayRaster(width, height, pixels)
            finally:
                _call(gray, "close")
        finally:
            _call(image, "close")
    finally:
        _call(bitmap, "close")


def _anchor(textpage: object, profile: AnchorProfile, height: float) -> LayoutAnchorMeasurement:
    search = _call(textpage, "search", profile.text, match_case=True)
    matches: list[LayoutAnchorMeasurement] = []
    try:
        for _ in range(5):
            hit = _call(search, "get_next")
            if hit is None:
                break
            if not _tuple(hit) or len(hit) != 2:
                raise ReferenceStructureError("native anchor search returned an invalid span")
            start = _integer(hit[0])
            count = _integer(hit[1], 1, 128)
            boxes = [
                _box(_call(textpage, "get_charbox", index)) for index in range(start, start + count)
            ]
            bounds = (
                min(box[0] for box in boxes),
                height - max(box[3] for box in boxes),
                max(box[2] for box in boxes),
                height - min(box[1] for box in boxes),
            )
            # Identical titles occur in both panels; count only this anchor's
            # measured position. A missing, duplicate or displaced match fails.
            if all(
                abs(a - b) <= ANCHOR_TOLERANCE_PT
                for a, b in zip(bounds, profile.expected_box_pt, strict=True)
            ):
                matches.append(
                    LayoutAnchorMeasurement(
                        profile.anchor_id,
                        profile.physical_page,
                        _text(_call(textpage, "get_text_range", start, count, errors="strict")),
                        bounds,
                    )
                )
        else:
            raise ReferenceStructureError("native anchor search exceeded its match budget")
    finally:
        _call(search, "close")
    if len(matches) != 1:
        raise ReferenceStructureError(
            f"printed reference anchor missing or ambiguous: {profile.anchor_id}"
        )
    return matches[0]


def measure_panel(raster: GrayRaster, profile: PanelProfile) -> LayoutPanelMeasurement:
    """Measure original-grid tests or admitted reference pixels, never an image file.

    Samples cover the entire expected grid width, so unexpected extra boundaries
    are counted and rejected. Sampling bounds describe configured windows, not
    a falsely reported measurement of a whole panel or observation value.
    """
    if type(raster) is not GrayRaster:
        raise ReferenceStructureError("reference raster must be a concrete GrayRaster")
    raster.__post_init__()
    if type(profile) is not PanelProfile or not any(profile is known for known in PANEL_PROFILES):
        raise ReferenceStructureError("unsupported reference panel profile")
    # Optional imports stay behind source admission in the public file API.
    import cv2
    import numpy as np

    image = np.asarray(bytearray(raster.pixels), dtype=np.uint8).reshape(
        raster.height, raster.width
    )
    _, dark = cv2.threshold(image, DARK_THRESHOLD - 1, 255, cv2.THRESH_BINARY_INV)
    x0, y0, x1, y1 = profile.sample_region_px
    crop = dark[y0:y1, x0:x1].tobytes()
    width, height = x1 - x0, y1 - y0
    hits = [x for x in range(width) if crop[x::width].count(255) / height >= VERTICAL_DENSITY]
    runs: list[list[int]] = []
    for x in hits:
        if not runs or x != runs[-1][-1] + 1:
            runs.append([x])
        else:
            runs[-1].append(x)
    if any(len(run) > 4 for run in runs):
        raise ReferenceStructureError("reference grid boundary is smeared or unexpectedly thick")
    boundaries = tuple(x0 + sum(run) / len(run) for run in runs)
    left = math.ceil(profile.sample_box_pt[0] * RENDER_SCALE) + 3
    right = math.floor(profile.sample_box_pt[2] * RENDER_SCALE) - 3
    guides: list[LayoutGuideMeasurement] = []
    for index, expected in enumerate(profile.horizontal_y_pt):
        center = round(expected * RENDER_SCALE)
        candidates = [
            (dark[y, left:right].tobytes().count(255) / (right - left), y)
            for y in range(center - 2, center + 3)
        ]
        fraction, observed_y = max(candidates, key=lambda item: (item[0], -abs(item[1] - center)))
        guides.append(LayoutGuideMeasurement(index, observed_y, fraction))
    try:
        return LayoutPanelMeasurement(
            profile.panel_id,
            1,
            profile.logical_page,
            profile.sample_region_px,
            boundaries,
            tuple(guides),
        )
    except ValueError as error:
        raise ReferenceStructureError(str(error)) from error


def inspect_sago_reference(path: Path, *, public_reference: bool = False) -> ObsChartLayoutReceipt:
    """Inspect the known PDF without fetching, editing or exporting source art.

    Calls through this entry point are serialized because PDFium is not thread
    safe. The lock does not coordinate unrelated PDFium users in this process;
    the separate CLI is the supported isolation boundary for such callers.
    """
    raw = _read_reference(path, public_reference)
    with _NATIVE_LOCK:
        return _inspect_admitted_reference(raw)


def _inspect_admitted_reference(raw: bytes) -> ObsChartLayoutReceipt:
    try:
        pdfium, versions = _load_runtime()
        document = _call(pdfium, "PdfDocument", raw)
        pages: list[LayoutPageMeasurement] = []
        panels: list[LayoutPanelMeasurement] = []
        anchors: list[LayoutAnchorMeasurement] = []
        try:
            if _integer(_call(document, "__len__"), high=10) != 2:
                raise ReferenceStructureError("public reference must have two physical pages")
            for index in range(2):
                page = _call(document, "__getitem__", index)
                try:
                    frame = _page_frame(page)
                    textpage = _call(page, "get_textpage")
                    try:
                        anchors.extend(
                            _anchor(textpage, profile, frame.height_pt)
                            for profile in ANCHOR_PROFILES
                            if profile.physical_page == index + 1
                        )
                    finally:
                        _call(textpage, "close")
                    raster_size = None
                    if index == 0:
                        raster = _render(page)
                        raster_size = (raster.width, raster.height)
                        panels.extend(measure_panel(raster, profile) for profile in PANEL_PROFILES)
                    pages.append(
                        LayoutPageMeasurement(
                            index + 1,
                            frame.width_pt,
                            frame.height_pt,
                            frame.media_box_pt,
                            frame.crop_box_pt,
                            frame.rotation,
                            raster_size,
                        )
                    )
                finally:
                    _call(page, "close")
        finally:
            _call(document, "close")
        implementation = tuple(
            (name, sha256(Path(__file__).with_name(name).read_bytes()).hexdigest())
            for name in ("layout_models.py", "sago_reference.py")
        )
        return ObsChartLayoutReceipt(
            versions, implementation, tuple(pages), tuple(panels), tuple(anchors)
        )
    except ReferenceStructureError:
        raise
    except ValueError as error:
        raise ReferenceStructureError(str(error)) from error
    except (ImportError, AttributeError, OSError, RuntimeError, TypeError) as error:
        raise ReferenceCapabilityError(
            "installed optional SAGO reference runtime is unavailable or failed"
        ) from error
