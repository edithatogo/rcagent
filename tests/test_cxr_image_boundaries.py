"""Public CXR admission rejects malformed envelopes and inconsistent provenance.

All sources start as invented phantoms. Byte mutations represent corrupt file
headers, unsupported metadata and invalid rendering inputs, without bypassing
the admission checks or substituting the maintained image decoders.
"""

from __future__ import annotations

import io
import struct
import warnings
import zlib
from dataclasses import replace

import pytest
from pydicom.dataset import FileMetaDataset
from pydicom.filereader import read_dataset

from adapters.cxr_evidence.images import CxrImage, admit_image, raster_digest
from tests.fixtures.synthetic_cxr import (
    phantom_dicom,
    phantom_png,
    synthetic_review,
    write_dicom_dataset,
)


def _admit(source: bytes) -> CxrImage:
    return admit_image(source, review=synthetic_review(source), projection="AP")


def _element_span(source: bytes, target: int) -> tuple[int, int, int]:
    """Locate a field in a valid fixture before a deliberate byte mutation."""
    offset = 132
    while offset < len(source):
        group, element = struct.unpack_from("<HH", source, offset)
        vr = source[offset + 4 : offset + 6]
        if vr in (b"OB", b"OW"):
            body = offset + 12
            length = int.from_bytes(source[offset + 8 : body], "little")
        else:
            body = offset + 8
            length = int.from_bytes(source[offset + 6 : body], "little")
        end = body + length
        if group * 65536 + element == target:
            return offset, body, end
        offset = end
    raise AssertionError("synthetic fixture does not contain the requested field")


def _replace_element(source: bytes, tag: int, replacement: bytes) -> bytes:
    start, _, end = _element_span(source, tag)
    return source[:start] + replacement + source[end:]


def _short_element(tag: int, vr: bytes, payload: bytes) -> bytes:
    return struct.pack("<HH2sH", tag >> 16, tag & 0xFFFF, vr, len(payload)) + payload


def _with_fields(source: bytes, fields: tuple[tuple[int, str, object], ...]) -> bytes:
    dataset = read_dataset(io.BytesIO(source[132:]), is_implicit_VR=False, is_little_endian=True)
    metadata = FileMetaDataset()
    for element in list(dataset):
        if element.tag.group == 2:
            metadata.add(element)
            del dataset[element.tag]
    for tag, vr, value in fields:
        dataset.add_new(tag, vr, value)
    return write_dicom_dataset(dataset, metadata)


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    return (
        len(payload).to_bytes(4, "big")
        + kind
        + payload
        + zlib.crc32(kind + payload).to_bytes(4, "big")
    )


@pytest.mark.parametrize(
    ("field", "invalid", "message"),
    [
        ("source_format", "JPEG", "unsupported image source format"),
        ("projection", True, "unsupported CXR projection"),
        ("rotation", "normal", "unsupported image quality flag"),
        ("inspiration", None, "unsupported image quality flag"),
        ("transform", 1, "unsupported raster transform"),
    ],
)
def test_declared_image_fields_cannot_replace_checked_provenance(
    field: str, invalid: object, message: str
) -> None:
    image = _admit(phantom_png())
    with pytest.raises(ValueError, match=message):
        replace(image, **{field: invalid})


def test_png_cannot_claim_an_otherwise_valid_dicom_intensity_transform() -> None:
    image = _admit(phantom_png())
    transform = "dicom-linear-gray8-v1;center=128;width=256;slope=1;intercept=0;signed=0"
    with pytest.raises(ValueError, match="PNG raster requires an identity transform"):
        replace(image, transform=transform)


def test_actual_source_format_is_checked_after_valid_format_declaration() -> None:
    image = _admit(phantom_png())
    with pytest.raises(ValueError, match="source does not reproduce the raster and transform"):
        replace(image, source_format="DICOM")


def test_shape_relabel_with_recomputed_digest_still_requires_original_source_geometry() -> None:
    image = _admit(phantom_png())
    width, height = image.height, image.width
    digest = raster_digest(width, height, image.pixels)
    with pytest.raises(ValueError, match="source does not reproduce the raster and transform"):
        replace(image, width=width, height=height, raster_sha256=digest)


def test_dicom_transform_relabel_is_checked_against_original_rendering() -> None:
    image = _admit(phantom_dicom(bits=16))
    transform = image.transform.replace("center=32768", "center=32769")
    assert transform != image.transform
    with pytest.raises(ValueError, match="source does not reproduce the raster and transform"):
        replace(image, transform=transform)


@pytest.mark.parametrize("header_size", [12, 14])
def test_png_ihdr_requires_exact_size_even_with_a_valid_crc(header_size: int) -> None:
    source = phantom_png()
    header = source[16:29]
    payload = header[:header_size] if header_size < 13 else header + b"\0"
    invalid = source[:8] + _png_chunk(b"IHDR", payload) + source[33:]
    with pytest.raises(ValueError, match="invalid PNG header ordering"):
        _admit(invalid)


@pytest.mark.parametrize(
    ("tag", "vr", "payload", "message"),
    [
        (0x00280008, b"IS", b"BADFRAME", "DICOM frame scalar is malformed"),
        (0x00280008, b"IS", b"1234567890123 ", "DICOM frame scalar is malformed"),
        (0x00080060, b"CS", b"dx", "DICOM coded scalar is malformed"),
        (0x00080060, b"CS", b"SYNTHETICCODETOOLONG", "DICOM coded scalar is malformed"),
    ],
)
def test_dicom_frame_and_code_grammar_rejected_before_upstream_conversion(
    tag: int, vr: bytes, payload: bytes, message: str, caplog: pytest.LogCaptureFixture
) -> None:
    source = _with_fields(phantom_dicom(), ((0x00280008, "IS", "1"),))
    invalid = _replace_element(source, tag, _short_element(tag, vr, payload))
    with warnings.catch_warnings(record=True) as observed:
        warnings.simplefilter("always")
        with pytest.raises(ValueError, match=message) as caught:
            _admit(invalid)
    assert not observed
    assert payload.decode("ascii").strip() not in str(caught.value)
    assert payload.decode("ascii").strip() not in caplog.text


def test_dicom_long_vr_reserved_header_bytes_must_be_zero() -> None:
    source = phantom_dicom()
    start, _, _ = _element_span(source, 0x7FE00010)
    invalid = source[: start + 6] + b"\1\0" + source[start + 8 :]
    with pytest.raises(ValueError, match="invalid DICOM explicit-length element"):
        _admit(invalid)


def test_dicom_truncated_long_vr_header_is_rejected_before_pixel_decode() -> None:
    source = phantom_dicom()
    start, _, _ = _element_span(source, 0x7FE00010)
    with pytest.raises(ValueError, match="invalid DICOM explicit-length element"):
        _admit(source[: start + 10])


@pytest.mark.parametrize("declared_length", [1, 0xFFFFFFFF])
def test_dicom_odd_or_undefined_pixel_length_is_not_an_admitted_encoding(
    declared_length: int,
) -> None:
    source = phantom_dicom()
    start, body, _ = _element_span(source, 0x7FE00010)
    invalid = source[: start + 8] + declared_length.to_bytes(4, "little") + source[body:]
    with pytest.raises(ValueError, match="DICOM element length is invalid"):
        _admit(invalid)


def test_dicom_truncated_pixel_payload_cannot_pass_a_complete_header() -> None:
    source = phantom_dicom()
    with pytest.raises(ValueError, match="DICOM element length is invalid"):
        _admit(source[:-2])


@pytest.mark.parametrize(
    ("tag", "vr", "payload"),
    [
        (0x00280010, b"US", b"\0\1\0\1"),
        (0x00020000, b"UL", b"\0\0"),
    ],
)
def test_dicom_numeric_vr_width_is_checked_before_numeric_conversion(
    tag: int, vr: bytes, payload: bytes
) -> None:
    invalid = _replace_element(phantom_dicom(), tag, _short_element(tag, vr, payload))
    with pytest.raises(ValueError, match="DICOM numeric element length is invalid"):
        _admit(invalid)


@pytest.mark.parametrize("overstate", [False, True])
def test_dicom_file_metadata_group_length_must_match_the_actual_boundary(
    overstate: bool,
) -> None:
    source = phantom_dicom()
    _, body, end = _element_span(source, 0x00020000)
    actual = int.from_bytes(source[body:end], "little")
    declared = actual + 1024 if overstate else 0
    invalid = source[:body] + declared.to_bytes(4, "little") + source[end:]
    with pytest.raises(ValueError, match="DICOM file metadata length is inconsistent"):
        _admit(invalid)


@pytest.mark.parametrize("signed", [False, True])
def test_finite_dicom_scalars_cannot_overflow_actual_stored_pixel_values(signed: bool) -> None:
    source = _with_fields(phantom_dicom(bits=16, signed=signed), ((0x00281053, "DS", "1e308"),))
    with pytest.raises(ValueError, match="DICOM rescaling produced a non-finite value"):
        _admit(source)
