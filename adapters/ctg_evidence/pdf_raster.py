"""Exact-source synthetic PDF rasterisation; not general PDF or clinical support."""

from __future__ import annotations

import base64
import importlib
import importlib.util
import json
import platform
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import distribution
from io import BytesIO
from pathlib import Path
from typing import Literal, Protocol, TypedDict, runtime_checkable

from .pdf_geometry import (
    GeometryPlan,
    GeometryResult,
    bind_geometry_page,
    plan_geometry_page,
    reject_geometry_page,
)

_MAX_PDF_BYTES = 1_000_000
_MAX_PNG_BYTES = 1_000_000
_PROFILE = "ctg-frozen-pdf-raster-0.1-draft"
# These are observed installed payload identities, not a qualified wheel lock.
_RUNTIME = (
    ("pypdfium2", "5.8.0", "52cc8bb9f63112805b8107aac50fd14f2b9d8d7b47e31847f54950771a10fcb0", 71),
    ("Pillow", "12.3.0", "56c05f211bd853e95f0556dc42ec9d5c28934dc4dafa344cbbcc9c1f3c04ba9d", 142),
)
_PDFIUM = "149.0.7825.0"


@dataclass(frozen=True)
class _FrozenPage:
    width: int
    height: int
    pixels: str
    png_1: str
    png_6: str


# The first PDF is the retained lossless scan experiment; the second is an
# independently authored vector page. No caller-defined allowlist is accepted.
_PAGES = {
    "5467c591e64a50d689614d89664056327cf8a77f32bd80b67ab9a1f536d1fe51": _FrozenPage(
        760,
        940,
        "c56dbc0a8dd85de847b0af761dac9cd4d6c5117853fc905e6897bb37ae7abe07",
        "64bab2b260e502905b86e41fa250cd959a82b66d7359bb3c008819d55905598d",
        "35c7cb684b9e1967faee72b3bba4d3f4747ed649a96a6c78e9d0bdfaa7965c6c",
    ),
    "8525ca83e68dd84d2a2ffb1e70ae5f3feb39d67ed3b4bd283491a2d2da8689f2": _FrozenPage(
        120,
        100,
        "7499c3254a1cc0cdb92cd641fa8971c10d60be33db86bb2a9e084296d5299fe8",
        "fb3f172adbefd4d06a538b99a5ced2d88223ef38e690a570f41e52227d6a1b02",
        "c1cfc3537c9c0729c3054502ff9203683b7dc7f59d67f261ff1010c4989e456e",
    ),
}


class PageEvidence(TypedDict):
    page_index: Literal[0]
    page_count: Literal[1]
    page_size_px: tuple[int, int]
    media_box_pt: tuple[int, int, int, int]
    crop_box_pt: tuple[int, int, int, int]
    pdf_to_top_left_pixel_edges_affine: tuple[int, int, int, int, int, int]
    scale: Literal[1]
    rotation: Literal[0]
    draw_annots: Literal[False]
    may_draw_forms: Literal[False]
    compression: int
    page_png_sha256: str
    page_png_bytes: int
    rgb_sha256: str
    runtime_profile: Literal["linux-x64-py3135-pdfium149-pillow123-observed"]


class PdfRasterReceipt(TypedDict):
    schema_version: str
    status: Literal["rendered_synthetic", "negative_evidence"]
    reason: str | None
    source_sha256: str
    source_bytes: int
    page: PageEvidence | None
    clinical_interpretation: Literal["disabled"]
    timeline_admission: Literal["blocked"]
    execution_authenticated: Literal[False]
    native_runtime_qualified: Literal[False]
    new_ctg_receipt_produced: Literal[False]
    receipt_sha256: str


@dataclass(frozen=True)
class PdfRasterResult:
    receipt: PdfRasterReceipt
    png: bytes | None


class _RejectedError(ValueError):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _digest(data: bytes) -> str:
    return "sha256:" + sha256(data).hexdigest()


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def _admit(pdf: bytes, page_index: object, compression: object) -> tuple[_FrozenPage, int]:
    if len(pdf) > _MAX_PDF_BYTES:
        raise _RejectedError("pdf_size_limit")
    if not pdf.startswith(b"%PDF-"):
        raise _RejectedError("invalid_pdf")
    profile = _PAGES.get(sha256(pdf).hexdigest())
    if profile is None:
        raise _RejectedError("unadmitted_pdf")
    if type(page_index) is not int or page_index != 0:
        raise _RejectedError("unsupported_page_index")
    if type(compression) is not int or compression not in (1, 6):
        raise _RejectedError("unsupported_compression")
    return profile, compression


def _verify_runtime() -> None:
    if (platform.system(), platform.machine(), platform.python_version()) != (
        "Linux",
        "x86_64",
        "3.13.5",
    ):
        raise ValueError("runtime platform mismatch")
    for name, version, record_sha, count in _RUNTIME:
        dist = distribution(name)
        record = dist.read_text("RECORD")
        if (
            dist.version != version
            or record is None
            or sha256(record.encode("utf-8")).hexdigest() != record_sha
        ):
            raise ValueError("runtime distribution mismatch")
        # Do not parse the file inventory until its RECORD identity matches.
        files = dist.files
        if files is None:
            raise ValueError("runtime distribution mismatch")
        verified = 0
        for entry in files:
            expected = entry.hash
            if expected is None:
                continue
            path = Path(str(dist.locate_file(entry)))
            if (
                entry.size is None
                or not 0 <= entry.size <= 32_000_000
                or path.stat().st_size != entry.size
            ):
                raise ValueError("runtime payload size mismatch")
            raw = path.read_bytes()
            actual = base64.urlsafe_b64encode(sha256(raw).digest()).rstrip(b"=").decode("ascii")
            if expected.mode != "sha256" or expected.value != actual or entry.size != len(raw):
                raise ValueError("runtime payload mismatch")
            verified += 1
        if verified != count:
            raise ValueError("runtime payload inventory mismatch")
        modules = ("pypdfium2", "pypdfium2_raw") if name == "pypdfium2" else ("PIL",)
        for module in modules:
            spec = importlib.util.find_spec(module)
            origin = Path(str(dist.locate_file(module + "/__init__.py"))).resolve()
            if spec is None or spec.origin is None or Path(spec.origin).resolve() != origin:
                raise ValueError("runtime module origin mismatch")


@runtime_checkable
class _Callable(Protocol):
    def __call__(self, *args: object, **kwargs: object) -> object: ...


def _member(owner: object, name: str) -> object:
    return getattr(owner, name)


def _call(owner: object, name: str, *args: object, **kwargs: object) -> object:
    method = _member(owner, name)
    if not isinstance(method, _Callable) or not callable(method):
        raise ValueError("invalid native interface")
    return method(*args, **kwargs)


def _render(pdf: bytes, profile: _FrozenPage, compression: int) -> bytes:
    pdfium: object = importlib.import_module("pypdfium2")
    if str(_member(pdfium, "PDFIUM_INFO")) != _PDFIUM:
        raise ValueError("native version mismatch")
    document = _call(pdfium, "PdfDocument", pdf)
    try:
        count = _call(document, "__len__")
        if type(count) is not int or count != 1:
            raise ValueError("unsupported page count")
        page = _call(document, "__getitem__", 0)
        try:
            size = (profile.width, profile.height)
            box = (0, 0, *size)
            if (
                _call(page, "get_size") != size
                or _call(page, "get_mediabox", fallback_ok=False) != box
                or _call(page, "get_cropbox") != box
                or _call(page, "get_rotation") != 0
            ):
                raise ValueError("unsupported page geometry")
            bitmap = _call(
                page,
                "render",
                scale=1,
                rotation=0,
                crop=(0, 0, 0, 0),
                may_draw_forms=False,
                draw_annots=False,
            )
            try:
                image = _call(bitmap, "to_pil")
                try:
                    if _member(image, "mode") != "RGB" or _member(image, "size") != size:
                        raise ValueError("unsupported raster")
                    pixels = _call(image, "tobytes")
                    if (
                        type(pixels) is not bytes
                        or len(pixels) != 3 * profile.width * profile.height
                        or sha256(pixels).hexdigest() != profile.pixels
                    ):
                        raise ValueError("pixel identity mismatch")
                    output = BytesIO()
                    _call(image, "save", output, "PNG", compress_level=compression)
                    return output.getvalue()
                finally:
                    _call(image, "close")
            finally:
                _call(bitmap, "close")
        finally:
            _call(page, "close")
    finally:
        _call(document, "close")


def _page(profile: _FrozenPage, png: bytes, compression: int) -> PageEvidence:
    expected = profile.png_1 if compression == 1 else profile.png_6
    if len(png) > _MAX_PNG_BYTES or sha256(png).hexdigest() != expected:
        raise ValueError("page identity mismatch")
    size = (profile.width, profile.height)
    box = (0, 0, *size)
    return {
        "page_index": 0,
        "page_count": 1,
        "page_size_px": size,
        "media_box_pt": box,
        "crop_box_pt": box,
        "pdf_to_top_left_pixel_edges_affine": (1, 0, 0, 0, -1, profile.height),
        "scale": 1,
        "rotation": 0,
        "draw_annots": False,
        "may_draw_forms": False,
        "compression": compression,
        "page_png_sha256": _digest(png),
        "page_png_bytes": len(png),
        "rgb_sha256": "sha256:" + profile.pixels,
        "runtime_profile": "linux-x64-py3135-pdfium149-pillow123-observed",
    }


def _result(
    pdf: bytes, reason: str | None, page: PageEvidence | None = None, png: bytes | None = None
) -> PdfRasterResult:
    receipt: PdfRasterReceipt = {
        "schema_version": _PROFILE,
        "status": "rendered_synthetic" if page is not None else "negative_evidence",
        "reason": reason,
        "source_sha256": _digest(pdf),
        "source_bytes": len(pdf),
        "page": page,
        "clinical_interpretation": "disabled",
        "timeline_admission": "blocked",
        "execution_authenticated": False,
        "native_runtime_qualified": False,
        "new_ctg_receipt_produced": False,
        "receipt_sha256": "",
    }
    receipt["receipt_sha256"] = _digest(
        _canonical({key: value for key, value in receipt.items() if key != "receipt_sha256"})
    )
    return PdfRasterResult(receipt, png)


def render_frozen_page(
    pdf: object, *, page_index: object = 0, compression: object = 6
) -> PdfRasterResult:
    """Render only pinned invented sources; preserve deterministic negative receipts."""
    if type(pdf) is not bytes:
        raise ValueError("PDF must be bytes")
    try:
        profile, level = _admit(pdf, page_index, compression)
    except _RejectedError as exc:
        return _result(pdf, exc.reason)
    try:
        _verify_runtime()
    except (ImportError, OSError, ValueError, RuntimeError, TypeError):
        return _result(pdf, "runtime_unavailable_or_mismatch")
    try:
        png = _render(pdf, profile, level)
        return _result(pdf, None, _page(profile, png, level), png)
    except (ImportError, OSError, ValueError, RuntimeError, TypeError, AttributeError):
        return _result(pdf, "render_failed_or_identity_mismatch")


def verify_page_binding(
    pdf: bytes, png: bytes, receipt: object, *, compression: object = 6
) -> None:
    """Replay fixed byte/receipt bindings without executing or authenticating a renderer."""
    profile, level = _admit(pdf, 0, compression)
    expected = _result(pdf, None, _page(profile, png, level), png).receipt
    if _canonical(receipt) != _canonical(expected):
        raise ValueError("receipt binding mismatch")


def _render_geometry(pdf: bytes, plan: GeometryPlan) -> bytes:
    pdfium: object = importlib.import_module("pypdfium2")
    if str(_member(pdfium, "PDFIUM_INFO")) != _PDFIUM:
        raise ValueError("native version mismatch")
    document = _call(pdfium, "PdfDocument", pdf)
    try:
        count = _call(document, "__len__")
        if type(count) is not int or count != 4:
            raise ValueError("unsupported geometry page count")
        page = _call(document, "__getitem__", plan.page_index)
        try:
            if (
                _call(page, "get_mediabox", fallback_ok=False) != plan.media
                or _call(page, "get_cropbox") != plan.crop_box
                or _call(page, "get_bbox") != plan.crop_box
                or _call(page, "get_rotation") != plan.intrinsic_rotation
            ):
                raise ValueError("geometry readback mismatch")
            bitmap = _call(
                page,
                "render",
                scale=plan.scale,
                rotation=plan.additional_rotation,
                crop=plan.crop,
                may_draw_forms=False,
                draw_annots=False,
            )
            try:
                image = _call(bitmap, "to_pil")
                try:
                    if _member(image, "mode") != "RGB" or _member(image, "size") != plan.size:
                        raise ValueError("geometry raster mismatch")
                    output = BytesIO()
                    _call(image, "save", output, "PNG", compress_level=6)
                    return output.getvalue()
                finally:
                    _call(image, "close")
            finally:
                _call(bitmap, "close")
        finally:
            _call(page, "close")
    finally:
        _call(document, "close")


def render_frozen_geometry_page(
    pdf: object,
    *,
    page_index: object = 0,
    rotation: object = 0,
    scale: object = 1,
    crop_profile: object = "none",
) -> GeometryResult:
    """Render a single selected page of the frozen four-page geometry experiment."""
    if type(pdf) is not bytes:
        raise ValueError("PDF must be bytes")
    try:
        plan = plan_geometry_page(
            pdf, page_index=page_index, rotation=rotation, scale=scale, crop_profile=crop_profile
        )
    except ValueError as exc:
        return reject_geometry_page(pdf, str(exc))
    try:
        _verify_runtime()
    except (ImportError, OSError, ValueError, RuntimeError, TypeError):
        return reject_geometry_page(pdf, "runtime_unavailable_or_mismatch")
    try:
        png = _render_geometry(pdf, plan)
        return bind_geometry_page(
            pdf,
            png,
            page_index=page_index,
            rotation=rotation,
            scale=scale,
            crop_profile=crop_profile,
        )
    except (ImportError, OSError, ValueError, RuntimeError, TypeError, AttributeError):
        return reject_geometry_page(pdf, "geometry_render_failed_or_identity_mismatch")
