"""Bounded offline PNG/PDF reading, with explicit PDFium object lifetimes.

The upstream PDFium API is not thread safe. Keep every call, including close,
inside one module lock. Other users of PDFium in the same process must share
this lock or use process isolation. See the pypdfium2 Python API documentation.
"""

from __future__ import annotations

import importlib
import math
from dataclasses import dataclass
from io import BytesIO
from threading import Lock
from typing import Protocol, runtime_checkable

from PIL import Image, UnidentifiedImageError

MAX_SOURCE_BYTES = 16 * 1024 * 1024
MAX_PAGE_PIXELS = 12_000_000
MAX_TEXT_CHARACTERS = 8192
PDFIUM_LOCK = Lock()


@runtime_checkable
class _Callable(Protocol):
    def __call__(self, *args: object, **kwargs: object) -> object: ...


def _call(owner: object, name: str, *args: object, **kwargs: object) -> object:
    member: object = getattr(owner, name, None)
    if not isinstance(member, _Callable) or not callable(member):
        raise ValueError("PDF backend has an incompatible interface")
    return member(*args, **kwargs)


def _positive_number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("PDF backend returned an invalid page dimension")
    result = float(value)
    if not math.isfinite(result) or result <= 0:
        raise ValueError("PDF backend returned an invalid page dimension")
    return result


def _check_size(width: int, height: int) -> None:
    if not 2 <= width <= 8192 or not 2 <= height <= 8192 or width * height > MAX_PAGE_PIXELS:
        raise ValueError("document page exceeds the supported pixel bounds")


@dataclass(frozen=True)
class RenderedPage:
    image: Image.Image
    native_text: tuple[str | None, ...]
    source_format: str


def _pdf_page(
    payload: bytes,
    *,
    page_index: int,
    scale: float,
    text_regions: tuple[tuple[int, int, int, int], ...],
) -> RenderedPage:
    # API contract: https://pypdfium2.readthedocs.io/en/stable/python_api.html
    with PDFIUM_LOCK:
        backend: object = importlib.import_module("pypdfium2")
        document = _call(backend, "PdfDocument", payload)
        try:
            count = _call(document, "__len__")
            if type(count) is not int or page_index >= count or count > 100:
                raise ValueError("PDF page selection is outside the supported bounds")
            page = _call(document, "get_page", page_index)
            try:
                width = _positive_number(_call(page, "get_width"))
                height = _positive_number(_call(page, "get_height"))
                _check_size(math.ceil(width * scale), math.ceil(height * scale))
                text_page = _call(page, "get_textpage")
                try:
                    texts: list[str | None] = []
                    for left, top, right, bottom in text_regions:
                        raw = _call(
                            text_page,
                            "get_text_bounded",
                            left=left / scale,
                            bottom=height - bottom / scale,
                            right=right / scale,
                            top=height - top / scale,
                        )
                        if not isinstance(raw, str) or len(raw) > MAX_TEXT_CHARACTERS:
                            raise ValueError("PDF text region exceeds the supported bounds")
                        texts.append(raw if raw.strip() else None)
                finally:
                    _call(text_page, "close")
                bitmap = _call(page, "render", scale=scale)
                try:
                    image = _call(bitmap, "to_pil")
                    if not isinstance(image, Image.Image):
                        raise ValueError("PDF backend returned an invalid raster")
                    # Detach pixels before the bitmap, page and document close.
                    with image:
                        detached = image.convert("RGB")
                    detached.info.clear()
                finally:
                    _call(bitmap, "close")
            finally:
                _call(page, "close")
        finally:
            _call(document, "close")
    return RenderedPage(detached, tuple(texts), "pdf")


def read_page(
    payload: bytes,
    *,
    page_index: int,
    scale: float,
    text_regions: tuple[tuple[int, int, int, int], ...],
) -> RenderedPage:
    """Render an explicitly selected page without fetching or retaining metadata."""
    if not payload or len(payload) > MAX_SOURCE_BYTES:
        raise ValueError("document source exceeds the supported byte bounds")
    if type(page_index) is not int or page_index < 0:
        raise ValueError("page index must be a non-negative integer")
    scale = _positive_number(scale)
    if not 0.25 <= scale <= 4:
        raise ValueError("render scale must be finite and between 0.25 and 4")
    if payload.startswith(b"%PDF-"):
        try:
            return _pdf_page(payload, page_index=page_index, scale=scale, text_regions=text_regions)
        except (OSError, RuntimeError, OverflowError) as error:
            raise ValueError("PDF report could not be decoded") from error
    if not payload.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("only PNG and PDF report sources are supported")
    if page_index != 0 or scale != 1:
        raise ValueError("PNG input requires page zero and render scale one")
    try:
        with Image.open(BytesIO(payload)) as source:
            _check_size(source.width, source.height)
            image = source.convert("RGB")
            image.info.clear()
    except (OSError, UnidentifiedImageError) as error:
        raise ValueError("PNG report could not be decoded") from error
    return RenderedPage(image, tuple(None for _ in text_regions), "png")
