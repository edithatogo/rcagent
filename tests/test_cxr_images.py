"""Privacy, identity and bounded decoding of invented CXR fixtures."""

from __future__ import annotations

import hashlib
import io
import logging
import re
import struct
import warnings
import zlib
from dataclasses import replace
from typing import cast

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from PIL import Image
from pydicom.dataset import FileMetaDataset
from pydicom.filereader import read_dataset
from pydicom.misc import warn_and_log

from adapters.cxr_evidence import images as image_module
from adapters.cxr_evidence.images import (
    MAX_INPUT_BYTES,
    PNG_SIGNATURE,
    CxrImage,
    PixelReview,
    admit_image,
    raster_digest,
)
from tests.fixtures.synthetic_cxr import (
    phantom_dicom,
    phantom_pixels,
    phantom_png,
    synthetic_review,
    write_dicom_dataset,
)


def _admit(data: bytes) -> CxrImage:
    return admit_image(data, review=synthetic_review(data), projection="AP")


def _chunk(kind: bytes, payload: bytes) -> bytes:
    return (
        len(payload).to_bytes(4, "big")
        + kind
        + payload
        + zlib.crc32(kind + payload).to_bytes(4, "big")
    )


def _small_png(
    *,
    width: int = 1,
    height: int = 1,
    depth: int = 8,
    colour: int = 0,
    rows: bytes = b"\0\x7f",
    compressed: bytes | None = None,
) -> bytes:
    header = struct.pack(">IIBBBBB", width, height, depth, colour, 0, 0, 0)
    return (
        PNG_SIGNATURE
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(rows) if compressed is None else compressed)
        + _chunk(b"IEND", b"")
    )


def _change_dicom(
    data: bytes,
    *,
    tag: int,
    vr: str,
    value: object,
    remove: bool = False,
    metadata: bool = False,
) -> bytes:
    dataset = read_dataset(io.BytesIO(data[132:]), is_implicit_VR=False, is_little_endian=True)
    file_metadata = FileMetaDataset()
    for element in list(dataset):
        if element.tag.group == 2:
            file_metadata.add(element)
            del dataset[element.tag]
    target = file_metadata if metadata else dataset
    if remove:
        del target[tag]
    else:
        target.add_new(tag, vr, value)
    return write_dicom_dataset(dataset, file_metadata)


def test_png_and_dicom_are_deterministic_and_have_identical_admitted_pixels() -> None:
    png = phantom_png()
    dicom = phantom_dicom()
    assert png == phantom_png()
    assert dicom == phantom_dicom()
    png_image, dicom_image = _admit(png), _admit(dicom)
    assert png_image.source_sha256 == hashlib.sha256(png).hexdigest()
    assert png_image.source_sha256 != dicom_image.source_sha256
    assert png_image.pixels == dicom_image.pixels == phantom_pixels()
    assert png_image.raster_sha256 == dicom_image.raster_sha256
    assert png_image.source_format == "PNG"
    assert dicom_image.source_format == "DICOM"
    assert (png_image.width, png_image.height) == (192, 256)
    assert png_image.rotation == png_image.inspiration == "unknown"
    assert png_image.provenance()["metadata_check"] == "passed"
    assert b"Patient" not in png


@pytest.mark.parametrize("signed", [False, True])
def test_linear_windowed_16_bit_preserves_full_field_and_records_rendering(signed: bool) -> None:
    data = phantom_dicom(65, 67, bits=16, signed=signed)
    image = _admit(data)
    assert image.pixels == phantom_pixels(65, 67)
    assert (image.width, image.height) == (65, 67)
    assert image.transform.startswith("dicom-linear-gray8-v1;")
    assert f"signed={int(signed)}" in image.transform
    assert data == phantom_dicom(65, 67, bits=16, signed=signed)


def test_odd_pixel_count_accepts_only_zero_dicom_padding() -> None:
    data = phantom_dicom(65, 67)
    image = _admit(data)
    assert len(image.pixels) == 65 * 67
    changed = data[:-1] + b"x"
    with pytest.raises(ValueError, match="pixel length or padding"):
        _admit(changed)


def test_raster_digest_binds_shape_and_uses_documented_domain() -> None:
    pixels = b"\0\1\2\3"
    expected = hashlib.sha256(
        b"rcagent-cxr-raster-v1\0" + (2).to_bytes(4, "big") * 2 + pixels
    ).hexdigest()
    assert raster_digest(2, 2, pixels) == expected
    assert raster_digest(1, 4, pixels) != expected


@given(width=st.integers(64, 128), height=st.integers(64, 128), variant=st.integers(0, 7))
@settings(max_examples=12)
def test_phantom_variants_keep_identity_and_dimensions(
    width: int, height: int, variant: int
) -> None:
    data = phantom_png(width, height, variant)
    image = _admit(data)
    assert data == phantom_png(width, height, variant)
    assert image.pixels == phantom_pixels(width, height, variant)
    assert (image.width, image.height) == (width, height)
    image.validate()


def test_source_bound_review_is_checked_before_unsupported_decoder() -> None:
    reference = synthetic_review(phantom_png())
    with pytest.raises(ValueError, match="pixel review does not match"):
        admit_image(b"not an image", review=reference)
    with pytest.raises(ValueError, match="requires a pixel review"):
        admit_image(phantom_png(), review=cast("PixelReview", None))


@pytest.mark.parametrize("origin", ["real", "deidentified", "unknown", ""])
def test_nonsynthetic_inputs_are_rejected(origin: str) -> None:
    data = phantom_png()
    with pytest.raises(ValueError, match="only synthetic CXR"):
        admit_image(data, review=synthetic_review(data), data_origin=origin)


@pytest.mark.parametrize("count", [1, -1, True])
def test_nonzero_or_boolean_phi_assertion_is_rejected(count: int) -> None:
    with pytest.raises(ValueError, match="zero burned-in PHI"):
        PixelReview("a" * 64, "synthetic_construction", "fixture-v1", count)


@pytest.mark.parametrize("reference", ["", "../../private", "a\nb", "a" * 129])
def test_review_reference_cannot_contain_paths_or_unbounded_text(reference: str) -> None:
    with pytest.raises(ValueError, match="bounded evidence reference"):
        PixelReview("a" * 64, "synthetic_construction", reference)


def test_review_rejects_unknown_method_and_malformed_digest() -> None:
    with pytest.raises(ValueError, match="only synthetic construction"):
        replace(synthetic_review(phantom_png()), method="ocr")
    with pytest.raises(ValueError, match="lowercase SHA-256"):
        PixelReview("A" * 64, "synthetic_construction", "fixture-v1")


@pytest.mark.parametrize("kind", [b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME", b"iCCP", b"acTL"])
def test_png_metadata_and_animation_are_rejected(kind: bytes) -> None:
    source = _small_png()
    payload = source[:-12] + _chunk(kind, b"SYNTHETIC ONLY") + source[-12:]
    with pytest.raises(ValueError, match="unapproved metadata"):
        _admit(payload)


def test_png_trailing_payload_duplicate_header_and_checksum_are_rejected() -> None:
    source = _small_png()
    with pytest.raises(ValueError, match="end or trailing"):
        _admit(source + b"synthetic trailing bytes")
    with pytest.raises(ValueError, match="header ordering"):
        _admit(source[:33] + source[8:33] + source[33:])
    with pytest.raises(ValueError, match="checksum mismatch"):
        _admit(source[:-1] + bytes([source[-1] ^ 1]))


@pytest.mark.parametrize(
    ("data", "error"),
    [
        (PNG_SIGNATURE + b"123", "truncated PNG chunk"),
        (PNG_SIGNATURE + _chunk(b"IDAT", b""), "data precedes its header"),
        (_small_png()[:-12], "no complete end"),
        (_small_png()[:-2], "truncated PNG chunk"),
        (_small_png(width=4097), "dimensions exceed"),
        (_small_png(depth=16), "grayscale 8-bit"),
        (_small_png(colour=2), "grayscale 8-bit"),
        (_small_png(rows=b"\5\x7f"), "row filter"),
        (_small_png(rows=b"\0\x7f\0"), "differs from dimensions"),
        (_small_png(compressed=zlib.compress(b"\0\x7f") + b"hidden"), "differs from dimensions"),
        (_small_png(compressed=b"invalid"), "invalid PNG compressed"),
    ],
)
def test_png_malformed_and_unsupported_envelopes(data: bytes, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        _admit(data)


def test_pixel_payload_bomb_is_bounded_before_pillow() -> None:
    oversized = _small_png(compressed=zlib.compress(bytes(500_000)))
    with pytest.raises(ValueError, match="differs from dimensions"):
        _admit(oversized)


@pytest.mark.parametrize(
    ("tag", "vr", "value", "error"),
    [
        (0x00100010, "PN", "SYNTHETIC^A", "unapproved"),
        (0x00111010, "LO", "synthetic-private", "unapproved"),
        (0x60003000, "OB", b"\0\0", "unapproved"),
        (0x00280004, "CS", "MONOCHROME1", "MONOCHROME2"),
        (0x00280002, "US", 3, "MONOCHROME2"),
        (0x00280008, "IS", "2", "multiframe"),
        (0x00280010, "US", 4097, "dimensions exceed"),
        (0x00280101, "US", 7, "representation is unsupported"),
        (0x00280102, "US", 6, "representation is unsupported"),
        (0x00280103, "US", 1, "representation is unsupported"),
        (0x00120062, "CS", "NO", "privacy declarations"),
        (0x00280301, "CS", "YES", "privacy declarations"),
        (0x00080060, "CS", "CT", "modality is unsupported"),
        (0x00281056, "CS", "SIGMOID", "VOI function"),
        (0x00281053, "DS", "0", "slope must be positive"),
        (0x00281053, "DS", "1e309", "must be finite"),
    ],
)
def test_dicom_rejects_metadata_and_unsupported_rendering(
    tag: int, vr: str, value: object, error: str
) -> None:
    data = _change_dicom(phantom_dicom(), tag=tag, vr=vr, value=value)
    with pytest.raises(ValueError, match=error):
        _admit(data)


def test_dicom_requires_source_privacy_assertion_even_when_header_says_no_phi() -> None:
    data = phantom_dicom()
    with pytest.raises(ValueError, match="pixel review does not match"):
        admit_image(data, review=synthetic_review(phantom_png()))


def test_dicom_preamble_duplicate_tags_and_trailing_bytes_are_rejected() -> None:
    data = phantom_dicom()
    with pytest.raises(ValueError, match="empty Part10 preamble"):
        _admit(b"x" + data[1:])
    with pytest.raises(ValueError, match="unapproved, repeated or unordered"):
        _admit(data + struct.pack("<HH2sH", 0x0028, 0x0010, b"US", 2) + b"\1\0")
    with pytest.raises(ValueError, match="truncated DICOM element"):
        _admit(data + b"x")


def test_dicom_transfer_syntax_rejected_before_mismatched_byte_order_decoding() -> None:
    data = phantom_dicom().replace(b"1.2.840.10008.1.2.1\0", b"1.2.840.10008.1.2.2\0")
    with pytest.raises(ValueError, match="only Explicit VR Little Endian"):
        _admit(data)


@pytest.mark.parametrize(
    ("tag", "vr", "value", "metadata", "error"),
    [
        (0x00020001, "OB", b"\0\2", True, "metadata version"),
        (0x00020013, "SH", "SYNTHETICNAME", True, "implementation text"),
        (0x00080016, "UI", "1.2.3", False, "SOP class"),
        (0x00080018, "UI", "1.2.3", False, "synthetic instance"),
        (0x00281050, "DS", ["1", "2"], False, "rendering scalar is malformed"),
    ],
)
def test_dicom_identifier_and_scalar_envelopes(
    tag: int, vr: str, value: object, metadata: bool, error: str
) -> None:
    data = _change_dicom(phantom_dicom(), tag=tag, vr=vr, value=value, metadata=metadata)
    with pytest.raises(ValueError, match=error) as caught:
        _admit(data)
    assert "SYNTHETICNAME" not in str(caught.value)


def test_dicom_malformed_ui_and_nonascii_fail_without_echoing_values() -> None:
    data = phantom_dicom()
    for replacement, error in [(b"x.25.", "UID is malformed"), (b"\xff.25.", "scalar encoding")]:
        with pytest.raises(ValueError, match=error):
            _admit(data.replace(b"2.25.", replacement))


def test_extreme_finite_dicom_window_does_not_overflow_its_endpoints() -> None:
    data = _change_dicom(phantom_dicom(bits=16), tag=0x00281050, vr="DS", value="1.7e308")
    data = _change_dicom(data, tag=0x00281051, vr="DS", value="1.7e308")
    with pytest.raises(ValueError, match="window endpoints must be finite"):
        _admit(data)


def test_dicom_missing_pixel_field_and_wrong_byte_length_are_rejected() -> None:
    data = phantom_dicom()
    missing = _change_dicom(data, tag=0x7FE00010, vr="OB", value=b"", remove=True)
    with pytest.raises(ValueError, match="no final pixel data"):
        _admit(missing)
    short = _change_dicom(data, tag=0x7FE00010, vr="OB", value=b"\0\0")
    with pytest.raises(ValueError, match="pixel length or padding"):
        _admit(short)


def test_16_bit_requires_explicit_window_and_rejects_invalid_width() -> None:
    data = phantom_dicom(bits=16)
    missing = _change_dicom(data, tag=0x00281050, vr="DS", value="", remove=True)
    with pytest.raises(ValueError, match="required scalar is missing"):
        _admit(missing)
    wrong = _change_dicom(data, tag=0x00281051, vr="DS", value="0.5")
    with pytest.raises(ValueError, match="window width must be at least one"):
        _admit(wrong)


def test_linear_width_one_is_a_threshold_without_division_by_zero() -> None:
    data = _change_dicom(phantom_dicom(bits=16), tag=0x00281051, vr="DS", value="1")
    pixels = _admit(data).pixels
    assert set(pixels) == {0, 255}


def test_admitted_image_rejects_forged_pixels_shape_quality_or_review() -> None:
    image = _admit(phantom_png())
    with pytest.raises(ValueError, match="raster digest does not match"):
        replace(image, pixels=bytes(len(image.pixels)))
    with pytest.raises(ValueError, match="byte count is inconsistent"):
        replace(image, width=image.width + 1)
    with pytest.raises(ValueError, match="unsupported CXR projection"):
        replace(image, projection="invented")
    with pytest.raises(ValueError, match="unsupported image quality flag"):
        replace(image, inspiration="normal")
    with pytest.raises(ValueError, match="pixel review does not match"):
        replace(image, pixel_review=synthetic_review(phantom_png(variant=1)))
    with pytest.raises(ValueError, match="unsupported raster transform"):
        replace(image, transform="crop-unknown")


def test_forged_source_hash_and_matching_review_cannot_admit_nonexistent_source() -> None:
    image = _admit(phantom_png())
    forged_review = PixelReview("0" * 64, "synthetic_construction", "synthetic:unverified")
    with pytest.raises(ValueError, match="source digest does not match the admitted source bytes"):
        replace(image, source_sha256="0" * 64, pixel_review=forged_review)


def test_self_consistent_forged_raster_must_still_match_redecoded_source() -> None:
    image = _admit(phantom_png())
    pixels = bytes(len(image.pixels))
    with pytest.raises(ValueError, match="source does not reproduce the raster and transform"):
        replace(
            image, pixels=pixels, raster_sha256=raster_digest(image.width, image.height, pixels)
        )


def test_private_source_cannot_bypass_metadata_check_and_is_not_exported() -> None:
    source = phantom_png()
    image = _admit(source)
    metadata_source = source[:-12] + _chunk(b"tEXt", b"synthetic metadata") + source[-12:]
    with pytest.raises(ValueError, match="PNG contains unapproved metadata"):
        replace(
            image,
            _source_bytes=metadata_source,
            source_sha256=hashlib.sha256(metadata_source).hexdigest(),
            pixel_review=synthetic_review(metadata_source),
        )
    with pytest.raises(ValueError, match="bounded nonempty bytes"):
        replace(image, _source_bytes=b"")
    assert "_source_bytes" not in repr(image)
    assert "_source_bytes" not in image.provenance()
    assert all(not isinstance(value, bytes) for value in image.provenance().values())


def test_uid_with_leading_zero_is_rejected_before_value_bearing_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    raw = phantom_dicom()
    match = list(re.finditer(rb"2\.25\.[0-9]+", raw))[-1]
    start = match.start() + 5
    invalid = raw[:start] + b"0" + raw[start + 1 :]
    with warnings.catch_warnings(record=True) as observed:
        warnings.simplefilter("always")
        with pytest.raises(ValueError, match="DICOM UID is malformed"):
            _admit(invalid)
    assert not observed
    assert "2.25." not in caplog.text


def test_lazy_scalar_warning_becomes_sanitised_error_without_raw_log(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    source = phantom_dicom()
    logger = logging.getLogger("pydicom")
    previous_filters = tuple(logger.filters)

    def warned_scalar(element: object) -> object:
        warn_and_log("SYNTHETIC_WARNING_VALUE")
        return element

    monkeypatch.setattr(image_module, "_element_value", warned_scalar)
    with warnings.catch_warnings(record=True) as observed:
        warnings.simplefilter("always")
        with pytest.raises(
            ValueError, match="DICOM parser reported an unsupported input"
        ) as caught:
            _admit(source)
    assert not observed
    assert "SYNTHETIC_WARNING_VALUE" not in str(caught.value)
    assert "SYNTHETIC_WARNING_VALUE" not in caplog.text
    assert tuple(logger.filters) == previous_filters


def test_input_bounds_and_unknown_format_fail_closed() -> None:
    for data in (b"", bytes(MAX_INPUT_BYTES + 1)):
        with pytest.raises(ValueError, match="bounded nonempty bytes"):
            _admit(data)
    with pytest.raises(ValueError, match="unsupported image format"):
        _admit(b"invented bytes")
    stream = io.BytesIO()
    Image.new("L", (8, 8)).save(stream, format="JPEG")
    with pytest.raises(ValueError, match="unsupported image format"):
        _admit(stream.getvalue())


def test_scalar_dimensions_and_fixture_arguments_reject_bools_and_bounds() -> None:
    with pytest.raises(ValueError, match="dimensions must be integers"):
        raster_digest(True, 2, b"\0\0")
    with pytest.raises(ValueError, match="phantom dimensions"):
        phantom_png(width=1)
    with pytest.raises(ValueError, match="phantom variant"):
        phantom_png(variant=True)
    with pytest.raises(ValueError, match="phantom DICOM supports"):
        phantom_dicom(bits=8, signed=True)
