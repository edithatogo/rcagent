"""Explicit synthetic document selection with replayable page/crop lineage.

This envelope preserves the unchanged blood-gas receipt and its processed-image
coordinates. It does not detect slips, authenticate execution or admit numbers.
"""

from __future__ import annotations

import hashlib
import importlib
import importlib.metadata
import stat
from io import BytesIO
from pathlib import Path
from typing import Literal, TypedDict, TypeGuard

import PIL
from PIL import Image

from adapters.blood_gas_evidence.adapter import extract_receipt, validate_receipt
from adapters.blood_gas_evidence.contracts import (
    BloodGasEvidenceReceipt,
    Context,
    number,
    strict_json_loads,
    validate_shape,
)
from adapters.blood_gas_evidence.evidence import verify_evidence_bundle
from adapters.blood_gas_evidence.imaging import MAX_EDGE, MAX_PIXELS, MAX_SOURCE_BYTES
from adapters.spirometry_evidence.document import (
    MAX_PAGE_PIXELS,
    RenderedPage,
    read_page,
)
from adapters.spirometry_evidence.document import (
    MAX_SOURCE_BYTES as MAX_DOCUMENT_BYTES,
)
from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, is_array, require_object

MAX_PAGE_BYTES = 40 * 1024 * 1024
RENDERER_VERSION: Literal["blood-gas-page-crop-1.0"] = "blood-gas-page-crop-1.0"


class DocumentSource(TypedDict):
    sha256: str
    byte_length: int
    format: Literal["png", "pdf"]


class DocumentSelection(TypedDict):
    page_index: int
    render_scale: float
    crop_bbox: list[int]
    coordinate_system: Literal["rendered_page_pixels_top_left_half_open"]
    authority: Literal["caller_declared"]


class RendererIdentity(TypedDict):
    wrapper: Literal["blood-gas-page-crop-1.0"]
    pillow: str
    pypdfium2: str | None
    pdfium: str | None


class RasterIdentity(TypedDict):
    sha256: str
    width: int
    height: int
    mode: Literal["RGB"]


class DocumentExtractionReceipt(TypedDict):
    schema_version: Literal["blood-gas-document-1.0"]
    data_class: Literal["generated_synthetic_only"]
    interpretation_allowed: Literal[False]
    document: DocumentSource
    selection: DocumentSelection
    renderer: RendererIdentity
    page: RasterIdentity
    crop: RasterIdentity
    blood_gas: BloodGasEvidenceReceipt
    review_required: Literal[True]
    receipt_sha256: str


def _digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _read_file(path: Path, limit: int) -> bytes:
    # Inspect before opening so named pipes/devices cannot become blocking input.
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("document evidence must be a regular file, not a link")
    with path.open("rb") as stream:
        payload = stream.read(limit + 1)
    if not payload or len(payload) > limit:
        raise ValueError("document evidence exceeds the supported byte bounds")
    return payload


def _page_dimensions(width: int, height: int) -> None:
    if not 2 <= width <= 8192 or not 2 <= height <= 8192 or width * height > MAX_PAGE_PIXELS:
        raise ValueError("document page exceeds the supported pixel bounds")


def _tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return isinstance(value, tuple)


def _selection(page_index: object, crop_bbox: object, render_scale: object) -> DocumentSelection:
    if type(page_index) is not int or not 0 <= page_index < 100:
        raise ValueError("page index must be an integer between zero and 99")
    scale = number(render_scale, "render scale")
    if not 0.25 <= scale <= 4:
        raise ValueError("render scale must be between 0.25 and 4")
    if (not _tuple(crop_bbox) and not is_array(crop_bbox)) or len(crop_bbox) != 4:
        raise ValueError("crop requires four integer coordinates")
    coordinates: list[int] = []
    # Do not narrow the caller's sequence to validated integers with a cast.
    for coordinate in crop_bbox:
        if type(coordinate) is not int:
            raise ValueError("crop requires four integer coordinates")
        coordinates.append(coordinate)
    left, top, right, bottom = coordinates
    width, height = right - left, bottom - top
    if (
        left < 0
        or top < 0
        or not 2 <= width <= MAX_EDGE
        or not 2 <= height <= MAX_EDGE
        or width * height > MAX_PIXELS
    ):
        raise ValueError("crop exceeds the supported pixel bounds")
    return {
        "page_index": page_index,
        "render_scale": scale,
        "crop_bbox": coordinates,
        "coordinate_system": "rendered_page_pixels_top_left_half_open",
        "authority": "caller_declared",
    }


def _crop_box(
    selection: DocumentSelection, page_size: tuple[int, int]
) -> tuple[int, int, int, int]:
    left, top, right, bottom = selection["crop_bbox"]
    if right > page_size[0] or bottom > page_size[1]:
        raise ValueError("crop lies outside the selected page")
    return left, top, right, bottom


def _runtime(source_format: str) -> RendererIdentity:
    result: RendererIdentity = {
        "wrapper": RENDERER_VERSION,
        "pillow": PIL.__version__,
        "pypdfium2": None,
        "pdfium": None,
    }
    if source_format == "pdf":
        try:
            backend = importlib.import_module("pypdfium2")
            package_version = importlib.metadata.version("pypdfium2")
        except (ImportError, importlib.metadata.PackageNotFoundError) as error:
            raise ValueError(
                "PDF input requires the optional blood-gas-pdf dependencies"
            ) from error
        native_version: object = getattr(backend, "PDFIUM_INFO", None)
        if native_version is None:
            raise ValueError("PDF backend has no supported native runtime identity")
        result["pypdfium2"] = package_version
        result["pdfium"] = str(native_version)
    return result


def _display_identity(image: Image.Image) -> None:
    if image.getexif().get(274, 1) != 1:
        raise ValueError("document PNG has an unsupported display orientation")
    if "A" in image.getbands() or "transparency" in image.info:
        with image.convert("RGBA") as rgba, rgba.getchannel("A") as alpha:
            if alpha.getextrema() != (255, 255):
                raise ValueError("document PNG must have fully opaque pixels")


def _render(payload: bytes, selection: DocumentSelection) -> RenderedPage:
    if payload.startswith(b"\x89PNG\r\n\x1a\n"):
        try:
            with Image.open(BytesIO(payload)) as source:
                _page_dimensions(source.width, source.height)
                frames: object = getattr(source, "n_frames", 1)
                if type(frames) is not int or frames != 1:
                    raise ValueError("document PNG must contain exactly one frame")
                # The shared reader discards alpha on RGB conversion. Reject
                # hidden pixels rather than changing how its renderer behaves.
                _display_identity(source)
        except (Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
            raise ValueError("document PNG exceeds the supported pixel bounds") from error
    # read_page owns the non-reentrant PDFIUM_LOCK, including native closes.
    try:
        return read_page(
            payload,
            page_index=selection["page_index"],
            scale=selection["render_scale"],
            text_regions=(),
        )
    except ImportError as error:
        raise ValueError("PDF input requires the optional blood-gas-pdf dependencies") from error


def _encode(image: Image.Image, limit: int) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    payload = buffer.getvalue()
    if len(payload) > limit:
        raise ValueError("encoded document raster exceeds the supported byte bounds")
    return payload


def _raster(image: Image.Image, payload: bytes) -> RasterIdentity:
    return {"sha256": _digest(payload), "width": image.width, "height": image.height, "mode": "RGB"}


def _receipt_hash(receipt: DocumentExtractionReceipt) -> str:
    return _digest(
        canonical_bytes({key: value for key, value in receipt.items() if key != "receipt_sha256"})
    )


def extract_document_receipt(
    path: Path,
    context: Context,
    *,
    page_index: int,
    crop_bbox: tuple[int, int, int, int],
    render_scale: float,
    evidence_directory: Path,
) -> DocumentExtractionReceipt:
    """Extract one caller-selected synthetic slip and retain its full lineage."""
    context.validate()
    selection = _selection(page_index, crop_bbox, render_scale)
    if evidence_directory.exists() or evidence_directory.is_symlink():
        raise ValueError("document evidence directory already exists; choose a new directory")
    payload = _read_file(path, MAX_DOCUMENT_BYTES)
    rendered = _render(payload, selection)
    with rendered.image as page:
        source_format = rendered.source_format
        if source_format not in ("png", "pdf"):
            raise ValueError("unsupported document source format")
        runtime = _runtime(source_format)
        _page_dimensions(page.width, page.height)
        with page.crop(_crop_box(selection, page.size)) as crop:
            page_bytes = _encode(page, MAX_PAGE_BYTES)
            crop_bytes = _encode(crop, MAX_SOURCE_BYTES)
            page_identity = _raster(page, page_bytes)
            crop_identity = _raster(crop, crop_bytes)
    evidence_directory.mkdir(mode=0o700)
    for name, data in (("page.png", page_bytes), ("crop.png", crop_bytes)):
        with (evidence_directory / name).open("xb") as stream:
            stream.write(data)
    # Partial attempts remain inspectable if OCR fails; no successful envelope
    # is returned until the nested receipt has been completed and validated.
    nested = extract_receipt(
        evidence_directory / "crop.png", context, evidence_directory=evidence_directory / "ocr"
    )
    receipt: DocumentExtractionReceipt = {
        "schema_version": "blood-gas-document-1.0",
        "data_class": "generated_synthetic_only",
        "interpretation_allowed": False,
        "document": {
            "sha256": _digest(payload),
            "byte_length": len(payload),
            "format": source_format,
        },
        "selection": selection,
        "renderer": runtime,
        "page": page_identity,
        "crop": crop_identity,
        "blood_gas": nested,
        "review_required": True,
        "receipt_sha256": "0" * 64,
    }
    receipt["receipt_sha256"] = _receipt_hash(receipt)
    return validate_document_receipt(receipt)


def _text(row: JsonObject, key: str) -> str:
    value = row[key]
    if not isinstance(value, str):
        raise ValueError("document identity requires text")
    return value


def _integer(row: JsonObject, key: str) -> int:
    value = row[key]
    if type(value) is not int:
        raise ValueError("document dimensions and byte lengths require integers")
    return value


def _raster_identity(value: object) -> RasterIdentity:
    row = require_object(value, context="document raster")
    width, height = _integer(row, "width"), _integer(row, "height")
    _page_dimensions(width, height)
    return {"sha256": _text(row, "sha256"), "width": width, "height": height, "mode": "RGB"}


def _renderer_identity(value: object, source_format: str) -> RendererIdentity:
    row = require_object(value, context="document renderer")
    package, native = row["pypdfium2"], row["pdfium"]
    if source_format == "pdf":
        if not isinstance(package, str) or not isinstance(native, str):
            raise ValueError("PDF receipts require both runtime identities")
    elif package is not None or native is not None:
        raise ValueError("PNG receipts cannot claim a PDF runtime")
    return {
        "wrapper": RENDERER_VERSION,
        "pillow": _text(row, "pillow"),
        "pypdfium2": package if isinstance(package, str) else None,
        "pdfium": native if isinstance(native, str) else None,
    }


def validate_document_receipt(
    value: object, *, expected_document_sha256: str | None = None
) -> DocumentExtractionReceipt:
    """Replay strict metadata/semantics only; use verify_document_receipt for files."""
    validate_shape(value, "DocumentExtractionReceipt")
    row = require_object(value, context="document receipt")
    document = require_object(row["document"], context="document source")
    source_format = _text(document, "format")
    if source_format not in ("png", "pdf"):
        raise ValueError("unsupported document source format")
    source_sha256 = _text(document, "sha256")
    if expected_document_sha256 is not None and source_sha256 != expected_document_sha256:
        raise ValueError("document does not match the independently retained source digest")
    raw_selection = require_object(row["selection"], context="document selection")
    coordinates = raw_selection["crop_bbox"]
    if not is_array(coordinates):
        raise ValueError("crop requires an array of coordinates")
    selection = _selection(raw_selection["page_index"], coordinates, raw_selection["render_scale"])
    if source_format == "png" and (selection["page_index"] != 0 or selection["render_scale"] != 1):
        raise ValueError("PNG input requires page zero and render scale one")
    page = _raster_identity(row["page"])
    crop = _raster_identity(row["crop"])
    left, top, right, bottom = _crop_box(selection, (page["width"], page["height"]))
    if (crop["width"], crop["height"]) != (right - left, bottom - top):
        raise ValueError("crop dimensions do not match the selected rectangle")
    nested = validate_receipt(row["blood_gas"], expected_source_sha256=crop["sha256"])
    if (nested["source"]["source_width"], nested["source"]["source_height"]) != (
        crop["width"],
        crop["height"],
    ):
        raise ValueError("nested blood-gas source dimensions do not match the crop")
    receipt: DocumentExtractionReceipt = {
        "schema_version": "blood-gas-document-1.0",
        "data_class": "generated_synthetic_only",
        "interpretation_allowed": False,
        "document": {
            "sha256": source_sha256,
            "byte_length": _integer(document, "byte_length"),
            "format": source_format,
        },
        "selection": selection,
        "renderer": _renderer_identity(row["renderer"], source_format),
        "page": page,
        "crop": crop,
        "blood_gas": nested,
        "review_required": True,
        "receipt_sha256": _text(row, "receipt_sha256"),
    }
    if receipt["receipt_sha256"] != _receipt_hash(receipt) or canonical_bytes(
        receipt
    ) != canonical_bytes(row):
        raise ValueError("document receipt digest or canonical metadata does not match replay")
    return receipt


def _verify_raster(path: Path, identity: RasterIdentity, expected: Image.Image, limit: int) -> None:
    payload = _read_file(path, limit)
    if _digest(payload) != identity["sha256"]:
        raise ValueError("retained document raster digest does not match the receipt")
    try:
        with Image.open(BytesIO(payload)) as image:
            frames: object = getattr(image, "n_frames", 1)
            if (
                image.format != "PNG"
                or image.mode != "RGB"
                or type(frames) is not int
                or frames != 1
                or image.size != (identity["width"], identity["height"])
                or image.size != expected.size
            ):
                raise ValueError("retained document raster format or geometry does not match")
            _display_identity(image)
            if image.tobytes() != expected.tobytes():
                raise ValueError("retained document raster pixels do not match replay")
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise ValueError("retained document raster exceeds the supported pixel bounds") from error


def verify_document_receipt(
    value: object,
    *,
    source_path: Path,
    evidence_directory: Path,
    expected_document_sha256: str | None = None,
) -> DocumentExtractionReceipt:
    """Verify original/page/crop/OCR files without changing the admission state."""
    receipt = validate_document_receipt(value, expected_document_sha256=expected_document_sha256)
    if evidence_directory.is_symlink() or not evidence_directory.is_dir():
        raise ValueError("document evidence directory must be an existing regular directory")
    original = _read_file(source_path, MAX_DOCUMENT_BYTES)
    if (
        _digest(original) != receipt["document"]["sha256"]
        or len(original) != receipt["document"]["byte_length"]
    ):
        raise ValueError("original document bytes do not match the receipt")
    if _runtime(receipt["document"]["format"]) != receipt["renderer"]:
        raise ValueError("document rendering runtime differs from the recorded runtime")
    rendered = _render(original, receipt["selection"])
    with rendered.image as page:
        if rendered.source_format != receipt["document"]["format"]:
            raise ValueError("original document format does not match the receipt")
        _page_dimensions(page.width, page.height)
        _verify_raster(evidence_directory / "page.png", receipt["page"], page, MAX_PAGE_BYTES)
        with page.crop(_crop_box(receipt["selection"], page.size)) as crop:
            _verify_raster(evidence_directory / "crop.png", receipt["crop"], crop, MAX_SOURCE_BYTES)
    verify_evidence_bundle(
        receipt["blood_gas"],
        source_path=evidence_directory / "crop.png",
        evidence_directory=evidence_directory / "ocr",
        expected_source_sha256=receipt["crop"]["sha256"],
    )
    return receipt


def read_document_receipt(
    path: Path,
    *,
    source_path: Path,
    evidence_directory: Path,
    expected_document_sha256: str | None = None,
) -> DocumentExtractionReceipt:
    return verify_document_receipt(
        strict_json_loads(_read_file(path, 1_048_576)),
        source_path=source_path,
        evidence_directory=evidence_directory,
        expected_document_sha256=expected_document_sha256,
    )
