"""Invented thoracic phantoms for software tests; no clinical interpretation.

Images contain geometric lung/rib shapes and three deliberately artificial line
markers. They contain no text, patient image, patient-derived noise or metadata.
"""

from __future__ import annotations

import hashlib
import io

from PIL import Image, ImageDraw
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.filebase import DicomBytesIO
from pydicom.filewriter import write_dataset, write_file_meta_info

from adapters.cxr_evidence.images import PixelReview

GENERATOR_VERSION = "synthetic-cxr-phantom-v1"


def phantom_pixels(width: int = 192, height: int = 256, variant: int = 0) -> bytes:
    if (
        type(width) is not int
        or type(height) is not int
        or not 64 <= width <= 1024
        or not 64 <= height <= 1024
    ):
        raise ValueError("phantom dimensions must be integers in 64..1024")
    if type(variant) is not int or not 0 <= variant <= 7:
        raise ValueError("phantom variant must be an integer in 0..7")
    image = Image.new("L", (width, height), 12)
    draw = ImageDraw.Draw(image)
    draw.ellipse((width // 12, height // 20, width * 11 // 12, height * 19 // 20), fill=142)
    draw.ellipse((width // 6, height // 7, width * 47 // 100, height * 82 // 100), fill=47)
    draw.ellipse((width * 53 // 100, height // 7, width * 5 // 6, height * 82 // 100), fill=53)
    draw.rectangle((width * 48 // 100, height // 15, width * 52 // 100, height * 9 // 10), fill=117)
    draw.ellipse(
        (width * 40 // 100, height * 47 // 100, width * 69 // 100, height * 85 // 100), fill=132
    )
    for rib in range(7):
        top = height * (20 + rib * 8) // 100
        draw.arc(
            (width // 8, top, width * 7 // 8, top + height // 4),
            195,
            345,
            fill=179,
            width=max(1, width // 100),
        )
    shift = variant - 3
    # NGT-like marker: full artificial course with an inferior end.
    draw.line(
        [
            (width // 2 + shift, 0),
            (width // 2 + shift, height * 58 // 100),
            (width * 59 // 100 + shift, height * 88 // 100),
        ],
        fill=245,
        width=2,
    )
    # ETT-like marker and CVC-like marker have distinct ends and brightness.
    draw.line(
        [(width * 46 // 100, 0), (width * 46 // 100, height * 38 // 100 + shift)], fill=226, width=2
    )
    draw.line(
        [
            (width * 83 // 100, height // 12),
            (width * 65 // 100, height * 26 // 100),
            (width * 54 // 100, height * 49 // 100 + shift),
        ],
        fill=205,
        width=2,
    )
    if variant % 2:
        draw.ellipse((width // 5, height * 3 // 5, width // 3, height * 7 // 10), fill=99)
    return image.tobytes()


def phantom_png(width: int = 192, height: int = 256, variant: int = 0) -> bytes:
    image = Image.frombytes("L", (width, height), phantom_pixels(width, height, variant))
    stream = io.BytesIO()
    image.save(stream, format="PNG", compress_level=9, optimize=False)
    return stream.getvalue()


def phantom_dicom(
    width: int = 192,
    height: int = 256,
    variant: int = 0,
    *,
    bits: int = 8,
    signed: bool = False,
) -> bytes:
    pixels = phantom_pixels(width, height, variant)
    if bits not in (8, 16) or (bits == 8 and signed):
        raise ValueError("phantom DICOM supports unsigned8 or signed/unsigned16")
    instance = "2.25." + str(int.from_bytes(hashlib.sha256(pixels).digest()[:16], "big"))
    sop_class = "1.2.840.10008.5.1.4.1.1.1.1"
    metadata = FileMetaDataset()
    metadata.add_new(0x00020002, "UI", sop_class)
    metadata.add_new(0x00020003, "UI", instance)
    metadata.add_new(0x00020010, "UI", "1.2.840.10008.1.2.1")
    dataset = Dataset()
    dataset.add_new(0x00080016, "UI", sop_class)
    dataset.add_new(0x00080018, "UI", instance)
    dataset.add_new(0x00080060, "CS", "DX")
    dataset.add_new(0x00120062, "CS", "YES")
    dataset.add_new(0x00280002, "US", 1)
    dataset.add_new(0x00280004, "CS", "MONOCHROME2")
    dataset.add_new(0x00280010, "US", height)
    dataset.add_new(0x00280011, "US", width)
    dataset.add_new(0x00280100, "US", bits)
    dataset.add_new(0x00280101, "US", bits)
    dataset.add_new(0x00280102, "US", bits - 1)
    dataset.add_new(0x00280103, "US", int(signed))
    dataset.add_new(0x00280301, "CS", "NO")
    if bits == 16:
        dataset.add_new(0x00281050, "DS", "0" if signed else "32768")
        dataset.add_new(0x00281051, "DS", "65536")
        dataset.add_new(0x00281056, "CS", "LINEAR")
        raw = b"".join(
            (pixel * 257 - (32768 if signed else 0)).to_bytes(2, "little", signed=signed)
            for pixel in pixels
        )
    else:
        raw = pixels
    dataset.add_new(0x7FE00010, "OB" if bits == 8 else "OW", raw)
    return write_dicom_dataset(dataset, metadata)


def write_dicom_dataset(dataset: Dataset, metadata: FileMetaDataset) -> bytes:
    """Encode bounded synthetic test inputs with upstream DICOM writers."""
    stream = DicomBytesIO()
    stream.is_implicit_VR = False
    stream.is_little_endian = True
    stream.write(bytes(128) + b"DICM")
    write_file_meta_info(stream, metadata, enforce_standard=True)
    write_dataset(stream, dataset)
    return stream.getvalue()


def synthetic_review(data: bytes) -> PixelReview:
    return PixelReview(
        source_sha256=hashlib.sha256(data).hexdigest(),
        method="synthetic_construction",
        evidence_ref=GENERATOR_VERSION,
    )
