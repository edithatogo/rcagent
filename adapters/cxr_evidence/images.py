"""Bounded synthetic image admission; metadata checks are not PHI detection.

The pixel review is a source-hash-bound construction assertion. It cannot prove
that an arbitrary caller's image is anonymous. Real-image admission is disabled.
Only full-field, single-frame grayscale images are supported in this increment.
"""

from __future__ import annotations

import hashlib
import io
import logging
import math
import re
import struct
import threading
import warnings
import zlib
from dataclasses import dataclass, field
from typing import Literal, TypeAlias

from PIL import Image
from pydicom.dataelem import DataElement
from pydicom.dataset import Dataset
from pydicom.filereader import read_dataset

Projection: TypeAlias = Literal["AP", "PA", "lateral", "unknown"]
QualityFlag: TypeAlias = Literal["acceptable", "limited", "unknown"]
ImageFormat: TypeAlias = Literal["PNG", "DICOM"]
MAX_INPUT_BYTES = 32 * 1024 * 1024
MAX_DIMENSION = 4096
MAX_PIXELS = 4096 * 4096
RASTER_DOMAIN = b"rcagent-cxr-raster-v1\0"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_DIGEST = re.compile(r"[0-9a-f]{64}")
_REFERENCE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}")
_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?"
_TRANSFORM = re.compile(
    rf"dicom-linear-gray8-v1;center={_NUMBER};width={_NUMBER};"
    rf"slope={_NUMBER};intercept={_NUMBER};signed=[01]"
)
_EXPLICIT_LE = "1.2.840.10008.1.2.1"
_SOP_CLASSES = {
    "1.2.840.10008.5.1.4.1.1.1",  # Computed Radiography
    "1.2.840.10008.5.1.4.1.1.1.1",  # Digital X-Ray, presentation
    "1.2.840.10008.5.1.4.1.1.7",  # Secondary Capture, synthetic fixtures
}
_DICOM_VRS: dict[int, tuple[bytes, ...]] = {
    0x00020000: (b"UL",),
    0x00020001: (b"OB",),
    0x00020002: (b"UI",),
    0x00020003: (b"UI",),
    0x00020010: (b"UI",),
    0x00020012: (b"UI",),
    0x00020013: (b"SH",),
    0x00080016: (b"UI",),
    0x00080018: (b"UI",),
    0x00080060: (b"CS",),
    0x00120062: (b"CS",),
    0x00280002: (b"US",),
    0x00280004: (b"CS",),
    0x00280008: (b"IS",),
    0x00280010: (b"US",),
    0x00280011: (b"US",),
    0x00280100: (b"US",),
    0x00280101: (b"US",),
    0x00280102: (b"US",),
    0x00280103: (b"US",),
    0x00280301: (b"CS",),
    0x00281050: (b"DS",),
    0x00281051: (b"DS",),
    0x00281052: (b"DS",),
    0x00281053: (b"DS",),
    0x00281056: (b"CS",),
    0x7FE00010: (b"OB", b"OW"),
}


def _check_digest(value: object) -> str:
    if not isinstance(value, str) or _DIGEST.fullmatch(value) is None:
        raise ValueError("image digest must be lowercase SHA-256")
    return value


def _dimensions(width: object, height: object) -> tuple[int, int]:
    if type(width) is not int or type(height) is not int:
        raise ValueError("image dimensions must be integers")
    if not 1 <= width <= MAX_DIMENSION or not 1 <= height <= MAX_DIMENSION:
        raise ValueError("image dimensions exceed the admitted bounds")
    if width * height > MAX_PIXELS:
        raise ValueError("image pixel count exceeds the admitted bound")
    return width, height


def raster_digest(width: int, height: int, pixels: bytes) -> str:
    """Bind dimensions and raw gray8 pixels to a versioned domain separator."""
    width, height = _dimensions(width, height)
    if type(pixels) is not bytes or len(pixels) != width * height:
        raise ValueError("grayscale raster byte count is inconsistent")
    return hashlib.sha256(
        RASTER_DOMAIN + width.to_bytes(4, "big") + height.to_bytes(4, "big") + pixels
    ).hexdigest()


@dataclass(frozen=True)
class PixelReview:
    """Synthetic construction assertion, bound to exact source bytes."""

    source_sha256: str
    method: Literal["synthetic_construction"]
    evidence_ref: str
    burned_in_phi_count: int = 0

    def validate(self) -> None:
        _check_digest(self.source_sha256)
        if self.method != "synthetic_construction":
            raise ValueError("only synthetic construction pixel review is admitted")
        if type(self.evidence_ref) is not str or not _REFERENCE.fullmatch(self.evidence_ref):
            raise ValueError("pixel review requires a bounded evidence reference")
        if type(self.burned_in_phi_count) is not int or self.burned_in_phi_count != 0:
            raise ValueError("pixel review must assert zero burned-in PHI")

    def __post_init__(self) -> None:
        self.validate()


@dataclass(frozen=True)
class CxrImage:
    """Admitted raster with private source bytes for rechecking provenance.

    Use ``provenance`` for exports. The private source is omitted from repr and
    provenance, and a backend receives only the separate metadata-free raster.
    """

    source_sha256: str
    raster_sha256: str
    width: int
    height: int
    pixels: bytes
    source_format: ImageFormat
    projection: Projection
    rotation: QualityFlag
    inspiration: QualityFlag
    pixel_review: PixelReview
    transform: str
    _source_bytes: bytes = field(repr=False)

    def validate(self) -> None:
        _check_digest(self.source_sha256)
        _check_digest(self.raster_sha256)
        if self.raster_sha256 != raster_digest(self.width, self.height, self.pixels):
            raise ValueError("raster digest does not match the image")
        if self.source_format not in ("PNG", "DICOM"):
            raise ValueError("unsupported image source format")
        if self.projection not in ("AP", "PA", "lateral", "unknown"):
            raise ValueError("unsupported CXR projection")
        if self.rotation not in ("acceptable", "limited", "unknown") or self.inspiration not in (
            "acceptable",
            "limited",
            "unknown",
        ):
            raise ValueError("unsupported image quality flag")
        _validate_review(self.pixel_review, self.source_sha256)
        if self.transform != "identity-gray8-v1" and (
            type(self.transform) is not str or _TRANSFORM.fullmatch(self.transform) is None
        ):
            raise ValueError("unsupported raster transform")
        if self.source_format == "PNG" and self.transform != "identity-gray8-v1":
            raise ValueError("PNG raster requires an identity transform")
        source = _input_bytes(self._source_bytes)
        if hashlib.sha256(source).hexdigest() != self.source_sha256:
            raise ValueError("source digest does not match the admitted source bytes")
        source_format, width, height, pixels, transform = _decode_source(source)
        if (source_format, width, height, pixels, transform) != (
            self.source_format,
            self.width,
            self.height,
            self.pixels,
            self.transform,
        ):
            raise ValueError("admitted source does not reproduce the raster and transform")

    def __post_init__(self) -> None:
        self.validate()

    def provenance(self) -> dict[str, object]:
        self.validate()
        return {
            "source_sha256": self.source_sha256,
            "raster_sha256": self.raster_sha256,
            "width": self.width,
            "height": self.height,
            "source_format": self.source_format,
            "projection": self.projection,
            "rotation": self.rotation,
            "inspiration": self.inspiration,
            "transform": self.transform,
            "metadata_check": "passed",
            "data_origin": "synthetic",
            "pixel_review": {
                "source_sha256": self.pixel_review.source_sha256,
                "method": self.pixel_review.method,
                "evidence_ref": self.pixel_review.evidence_ref,
                "burned_in_phi_count": self.pixel_review.burned_in_phi_count,
            },
        }


def _validate_review(review: object, source_sha256: str) -> None:
    if not isinstance(review, PixelReview):
        raise ValueError("image requires a pixel review")
    review.validate()
    if review.source_sha256 != source_sha256:
        raise ValueError("pixel review does not match the source image")


def _png_envelope(data: bytes) -> tuple[int, int]:
    """Admit only the minimal noninterlaced gray8 PNG envelope before decoding."""
    offset = 8
    width, height = 0, 0
    compressed = bytearray()
    seen_header = False
    seen_data = False
    while offset < len(data):
        if offset + 12 > len(data):
            raise ValueError("truncated PNG chunk")
        length = int.from_bytes(data[offset : offset + 4], "big")
        kind = data[offset + 4 : offset + 8]
        end = offset + 12 + length
        if end > len(data):
            raise ValueError("truncated PNG chunk")
        body = data[offset + 8 : end - 4]
        checksum = int.from_bytes(data[end - 4 : end], "big")
        if zlib.crc32(kind + body) != checksum:
            raise ValueError("PNG checksum mismatch")
        if kind == b"IHDR":
            if seen_header or offset != 8 or length != 13:
                raise ValueError("invalid PNG header ordering")
            width = int.from_bytes(body[:4], "big")
            height = int.from_bytes(body[4:8], "big")
            _dimensions(width, height)
            if body[8:] != b"\x08\x00\x00\x00\x00":
                raise ValueError("only noninterlaced grayscale 8-bit PNG is admitted")
            seen_header = True
        elif kind == b"IDAT":
            if not seen_header:
                raise ValueError("PNG data precedes its header")
            compressed.extend(body)
            seen_data = True
        elif kind == b"IEND":
            if not seen_header or not seen_data or length != 0 or end != len(data):
                raise ValueError("invalid PNG end or trailing payload")
            expected = height * (width + 1)
            decoder = zlib.decompressobj()
            try:
                rows = decoder.decompress(bytes(compressed), expected + 1)
            except zlib.error:
                raise ValueError("invalid PNG compressed raster") from None
            if (
                len(rows) != expected
                or not decoder.eof
                or decoder.unused_data
                or decoder.unconsumed_tail
            ):
                raise ValueError("PNG compressed raster exceeds or differs from dimensions")
            if any(rows[y * (width + 1)] > 4 for y in range(height)):
                raise ValueError("invalid PNG row filter")
            return width, height
        else:
            raise ValueError("PNG contains unapproved metadata or chunks")
        offset = end
    raise ValueError("PNG has no complete end marker")


def _read_png(data: bytes) -> tuple[int, int, bytes, str]:
    width, height = _png_envelope(data)
    try:
        with Image.open(io.BytesIO(data), formats=("PNG",)) as image:
            if image.mode != "L" or image.size != (width, height):
                raise ValueError("PNG decoder disagrees with the image envelope")
            image.load()
            pixels = image.tobytes()
    except (OSError, SyntaxError):
        raise ValueError("PNG raster could not be decoded") from None
    return width, height, pixels, "identity-gray8-v1"


def _dicom_text_envelope(vr: bytes, value: bytes) -> None:
    """Reject malformed textual VRs before pydicom can emit their contents."""
    try:
        text = value.rstrip(b" \0").decode("ascii")
    except UnicodeDecodeError:
        raise ValueError("DICOM scalar encoding is unsupported") from None
    uid_component = r"(?:0|[1-9][0-9]*)"
    if vr == b"UI" and (
        len(text) > 64 or not re.fullmatch(rf"{uid_component}(?:\.{uid_component})+", text)
    ):
        raise ValueError("DICOM UID is malformed")
    if vr == b"DS" and (len(text) > 16 or not re.fullmatch(_NUMBER, text)):
        raise ValueError("DICOM rendering scalar is malformed")
    if vr == b"IS" and (len(text) > 12 or not re.fullmatch(r"[+-]?[0-9]+", text)):
        raise ValueError("DICOM frame scalar is malformed")
    if vr == b"CS" and (len(text) > 16 or not re.fullmatch(r"[A-Z0-9_ ]+", text)):
        raise ValueError("DICOM coded scalar is malformed")
    if vr == b"SH" and not re.fullmatch(r"PYDICOM [0-9]+\.[0-9]+\.[0-9]+", text):
        raise ValueError("DICOM implementation text is not allowlisted")


def _dicom_envelope(data: bytes) -> None:
    """Check a narrow Part10 envelope; pydicom remains the dataset decoder.

    Explicit length, ordered unique allowlisted tags rule out private/nested
    metadata and duplicate-tag shadowing before pydicom builds its mapping.
    """
    if len(data) < 132 or data[128:132] != b"DICM" or any(data[:128]):
        raise ValueError("DICOM requires an empty Part10 preamble")
    offset = 132
    previous_tag = -1
    file_meta_end: int | None = None
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("truncated DICOM element")
        group, element = struct.unpack_from("<HH", data, offset)
        tag = group * 65536 + element
        vr = data[offset + 4 : offset + 6]
        if tag <= previous_tag or tag not in _DICOM_VRS or vr not in _DICOM_VRS[tag]:
            raise ValueError("DICOM contains unapproved, repeated or unordered metadata")
        previous_tag = tag
        if vr in (b"OB", b"OW"):
            if offset + 12 > len(data) or data[offset + 6 : offset + 8] != b"\0\0":
                raise ValueError("invalid DICOM explicit-length element")
            length = int.from_bytes(data[offset + 8 : offset + 12], "little")
            start = offset + 12
        else:
            length = int.from_bytes(data[offset + 6 : offset + 8], "little")
            start = offset + 8
        end = start + length
        if length % 2 or end > len(data):
            raise ValueError("DICOM element length is invalid")
        value = data[start:end]
        if vr in (b"UI", b"DS", b"IS", b"CS", b"SH"):
            _dicom_text_envelope(vr, value)
        if tag == 0x00020010 and value.rstrip(b"\0 ") != _EXPLICIT_LE.encode("ascii"):
            raise ValueError("only Explicit VR Little Endian DICOM is admitted")
        if (vr == b"US" and length != 2) or (vr == b"UL" and length != 4):
            raise ValueError("DICOM numeric element length is invalid")
        if tag == 0x00020000:
            file_meta_end = end + int.from_bytes(value, "little")
        elif group != 2 and (file_meta_end is None or file_meta_end > offset):
            raise ValueError("DICOM file metadata length is inconsistent")
        if group == 2 and file_meta_end is not None and end > file_meta_end:
            raise ValueError("DICOM file metadata length is inconsistent")
        offset = end
    if previous_tag != 0x7FE00010:
        raise ValueError("DICOM has no final pixel data element")


def _value(dataset: Dataset, tag: int) -> object:
    if tag not in dataset:
        raise ValueError("DICOM required scalar is missing")
    try:
        element = dataset[tag]
    except (ValueError, TypeError, OSError, EOFError):
        raise ValueError("DICOM scalar could not be decoded") from None
    return _element_value(element)


def _element_value(element: object) -> object:
    if not isinstance(element, DataElement):
        raise ValueError("DICOM scalar did not decode to a data element")
    value: object = element.value
    return value


def _integer(dataset: Dataset, tag: int) -> int:
    value = _value(dataset, tag)
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError("DICOM image scalar must be an integer")
    return int(value)


def _number(dataset: Dataset, tag: int, default: float | None = None) -> float:
    if tag not in dataset and default is not None:
        return default
    value = _value(dataset, tag)
    if not isinstance(value, (float, int)) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError("DICOM rendering scalar must be finite")
    return float(value)


def _text(dataset: Dataset, tag: int) -> str:
    value = _value(dataset, tag)
    if not isinstance(value, str):
        raise ValueError("DICOM image scalar must be text")
    return value


class _DicomLogFilter(logging.Filter):
    """Keep upstream value-bearing logs out of this admission thread's output."""

    def __init__(self) -> None:
        super().__init__()
        self.thread_id = threading.get_ident()

    def filter(self, record: logging.LogRecord) -> bool:
        # pydicom logs values before emitting the corresponding warning. The
        # enclosing admission converts that warning to a sanitised hard error.
        return record.thread != self.thread_id


def _read_dicom(data: bytes) -> tuple[int, int, bytes, str]:
    _dicom_envelope(data)
    logger = logging.getLogger("pydicom")
    log_filter = _DicomLogFilter()
    logger.addFilter(log_filter)
    try:
        with warnings.catch_warnings():
            # Include lazy scalar conversion, not only the initial parse. The
            # package import's independent deprecation warnings remain visible.
            warnings.simplefilter("error")
            try:
                # Preflight fixes the Part10 prefix and Explicit VR Little
                # Endian encoding; this reader never accepts a source path.
                dataset = read_dataset(
                    io.BytesIO(data[132:]), is_implicit_VR=False, is_little_endian=True
                )
            except (OSError, ValueError, EOFError):
                raise ValueError("DICOM dataset could not be decoded") from None
            return _interpret_dicom(dataset)
    except Warning:
        raise ValueError("DICOM parser reported an unsupported input") from None
    finally:
        logger.removeFilter(log_filter)


def _interpret_dicom(dataset: Dataset) -> tuple[int, int, bytes, str]:
    metadata = dataset
    if _value(metadata, 0x00020001) != b"\x00\x01":
        raise ValueError("DICOM file metadata version is unsupported")
    sop = _text(dataset, 0x00080016)
    if sop not in _SOP_CLASSES or _text(metadata, 0x00020002) != sop:
        raise ValueError("DICOM SOP class is unsupported or inconsistent")
    instance = _text(dataset, 0x00080018)
    if not instance.startswith("2.25.") or _text(metadata, 0x00020003) != instance:
        raise ValueError("DICOM requires consistent synthetic instance identifiers")
    if _text(dataset, 0x00080060) not in ("DX", "CR", "OT"):
        raise ValueError("DICOM modality is unsupported")
    if _text(dataset, 0x00120062) != "YES" or _text(dataset, 0x00280301) != "NO":
        raise ValueError("DICOM privacy declarations are missing or inconsistent")
    if _integer(dataset, 0x00280002) != 1 or _text(dataset, 0x00280004) != "MONOCHROME2":
        raise ValueError("only single-channel MONOCHROME2 DICOM is admitted")
    if 0x00280008 in dataset and _integer(dataset, 0x00280008) != 1:
        raise ValueError("multiframe DICOM is not admitted")
    height = _integer(dataset, 0x00280010)
    width = _integer(dataset, 0x00280011)
    _dimensions(width, height)
    bits = _integer(dataset, 0x00280100)
    signed = _integer(dataset, 0x00280103)
    if (
        bits not in (8, 16)
        or _integer(dataset, 0x00280101) != bits
        or _integer(dataset, 0x00280102) != bits - 1
        or signed not in (0, 1)
        or (bits == 8 and signed != 0)
    ):
        raise ValueError("DICOM stored pixel representation is unsupported")
    raw = _value(dataset, 0x7FE00010)
    if not isinstance(raw, bytes):
        raise ValueError("DICOM pixel data must be bytes")
    expected = width * height * (bits // 8)
    if len(raw) != expected + expected % 2 or (expected % 2 and raw[-1:] != b"\0"):
        raise ValueError("DICOM pixel length or padding differs from dimensions")
    raw = raw[:expected]
    if 0x00281056 in dataset and _text(dataset, 0x00281056) != "LINEAR":
        raise ValueError("DICOM VOI function is unsupported")
    slope = _number(dataset, 0x00281053, 1.0)
    intercept = _number(dataset, 0x00281052, 0.0)
    if slope <= 0:
        raise ValueError("DICOM rescale slope must be positive")
    if (
        bits == 8
        and slope == 1
        and intercept == 0
        and 0x00281050 not in dataset
        and 0x00281051 not in dataset
    ):
        return width, height, raw, "identity-gray8-v1"
    centre = _number(dataset, 0x00281050)
    window = _number(dataset, 0x00281051)
    if window < 1:
        raise ValueError("DICOM LINEAR window width must be at least one")
    pixels = bytearray(width * height)
    stride = bits // 8
    lower, upper = centre - 0.5 - (window - 1) / 2, centre - 0.5 + (window - 1) / 2
    if not math.isfinite(lower) or not math.isfinite(upper):
        raise ValueError("DICOM window endpoints must be finite")
    for index in range(width * height):
        stored = int.from_bytes(
            raw[index * stride : (index + 1) * stride], "little", signed=bool(signed)
        )
        value = stored * slope + intercept
        if not math.isfinite(value):
            raise ValueError("DICOM rescaling produced a non-finite value")
        if value <= lower:
            displayed = 0
        elif value > upper:
            displayed = 255
        else:
            displayed = int(((value - (centre - 0.5)) / (window - 1) + 0.5) * 255 + 0.5)
        pixels[index] = min(255, max(0, displayed))
    transform = (
        f"dicom-linear-gray8-v1;center={centre:.17g};width={window:.17g};"
        f"slope={slope:.17g};intercept={intercept:.17g};signed={signed}"
    )
    return width, height, bytes(pixels), transform


def admit_image(
    data: bytes,
    *,
    review: PixelReview,
    projection: Projection = "unknown",
    rotation: QualityFlag = "unknown",
    inspiration: QualityFlag = "unknown",
    data_origin: str = "synthetic",
) -> CxrImage:
    """Reject inadmissible inputs before any model can receive their pixels."""
    if data_origin != "synthetic":
        raise ValueError("only synthetic CXR inputs are admitted")
    data = _input_bytes(data)
    source_sha256 = hashlib.sha256(data).hexdigest()
    _validate_review(review, source_sha256)
    source_format, width, height, pixels, transform = _decode_source(data)
    return CxrImage(
        source_sha256=source_sha256,
        raster_sha256=raster_digest(width, height, pixels),
        width=width,
        height=height,
        pixels=pixels,
        source_format=source_format,
        projection=projection,
        rotation=rotation,
        inspiration=inspiration,
        pixel_review=review,
        transform=transform,
        _source_bytes=data,
    )


def _input_bytes(data: object) -> bytes:
    if type(data) is not bytes or not 0 < len(data) <= MAX_INPUT_BYTES:
        raise ValueError("image input must be bounded nonempty bytes")
    return data


def _decode_source(data: bytes) -> tuple[ImageFormat, int, int, bytes, str]:
    if data.startswith(PNG_SIGNATURE):
        return "PNG", *_read_png(data)
    if len(data) >= 132 and data[128:132] == b"DICM":
        return "DICOM", *_read_dicom(data)
    raise ValueError("unsupported image format")
