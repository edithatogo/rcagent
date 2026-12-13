"""Independent document witnesses, hostile selections and physical lineage replay."""

from __future__ import annotations

import importlib
import importlib.metadata
import json
import math
import shutil
import struct
import warnings
import zlib
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import NoReturn

import pytest
from PIL import Image

from adapters.blood_gas_evidence import document
from adapters.blood_gas_evidence.adapter import build_receipt
from adapters.blood_gas_evidence.contracts import BloodGasEvidenceReceipt, Context
from adapters.blood_gas_evidence.document import (
    DocumentExtractionReceipt,
    extract_document_receipt,
    read_document_receipt,
    validate_document_receipt,
    verify_document_receipt,
)
from adapters.blood_gas_evidence.imaging import ImageExtraction, parse_tsv, preprocess_image
from tests.fixtures.synthetic_blood_gas import render_slip
from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, require_object

_HEADER = (
    "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\t"
    "left\ttop\twidth\theight\tconf\ttext\n"
)
_CROP = (10, 8, 90, 70)


def _context() -> Context:
    return Context("synthetic:document-boundary-fixture", None, None)


def _synthetic_extract_receipt(
    source_path: Path,
    context: Context,
    *,
    evidence_directory: Path | None = None,
) -> BloodGasEvidenceReceipt:
    """Supply controlled TSV, not claimed OCR recognition, with real pixel witnesses."""
    assert evidence_directory is not None
    original = source_path.read_bytes()
    with Image.open(BytesIO(original)) as image:
        source_width, source_height = image.size
        processed, rotation = preprocess_image(image)
    with processed:
        encoded = BytesIO()
        processed.save(encoded, format="PNG")
        processed_bytes = encoded.getvalue()
        tsv = (_HEADER + "5\t1\t1\t1\t1\t1\t2\t2\t20\t10\t99\tpH 7.18\n").encode()
        lines = parse_tsv(tsv.decode(), width=processed.width, height=processed.height)
        extraction = ImageExtraction(
            sha256(original).hexdigest(),
            sha256(processed_bytes).hexdigest(),
            sha256("\n".join(line.text for line in lines).encode()).hexdigest(),
            lines,
            processed.width,
            processed.height,
            rotation,
            "tesseract 5.synthetic-document-test",
            source_width,
            source_height,
            sha256(tsv).hexdigest(),
        )
    evidence_directory.mkdir()
    (evidence_directory / "processed.png").write_bytes(processed_bytes)
    (evidence_directory / "ocr.tsv").write_bytes(tsv)
    return build_receipt(extraction, context)


@pytest.fixture
def _synthetic_ocr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(document, "extract_receipt", _synthetic_extract_receipt)


def _page() -> Image.Image:
    image = Image.new("RGB", (100, 80))
    image.putdata([(2 * x, 3 * y, x + y) for y in range(80) for x in range(100)])
    return image


@dataclass(frozen=True)
class DocumentCase:
    source: Path
    directory: Path
    receipt: DocumentExtractionReceipt


@pytest.fixture
def png_case(tmp_path: Path, _synthetic_ocr: None) -> DocumentCase:
    source = tmp_path / "source.png"
    with _page() as page:
        page.save(source)
    directory = tmp_path / "evidence"
    receipt = extract_document_receipt(
        source,
        _context(),
        page_index=0,
        crop_bbox=_CROP,
        render_scale=1,
        evidence_directory=directory,
    )
    return DocumentCase(source, directory, receipt)


@pytest.fixture
def pdf_case(tmp_path: Path, _synthetic_ocr: None) -> DocumentCase:
    source = tmp_path / "source.pdf"
    with Image.new("RGB", (100, 80), "white") as first, _page() as second:
        first.save(source, format="PDF", save_all=True, append_images=[second], resolution=72)
    directory = tmp_path / "evidence"
    receipt = extract_document_receipt(
        source,
        _context(),
        page_index=1,
        crop_bbox=_CROP,
        render_scale=1,
        evidence_directory=directory,
    )
    return DocumentCase(source, directory, receipt)


def _json(receipt: DocumentExtractionReceipt) -> JsonObject:
    return require_object(deepcopy(receipt), context="test receipt")


def _object_at(value: JsonObject, path: tuple[str, ...]) -> JsonObject:
    for part in path:
        value = require_object(value[part], context="test nested receipt")
    return value


def _rehash(value: JsonObject) -> None:
    value["receipt_sha256"] = sha256(
        canonical_bytes({key: item for key, item in value.items() if key != "receipt_sha256"})
    ).hexdigest()


def _bind_raster_bytes(value: JsonObject, name: str, path: Path) -> None:
    digest = sha256(path.read_bytes()).hexdigest()
    _object_at(value, (name,))["sha256"] = digest
    if name == "crop":
        _object_at(value, ("blood_gas", "source"))["source_sha256"] = digest
        _rehash(_object_at(value, ("blood_gas",)))
    _rehash(value)


def _verify(case: DocumentCase, value: object | None = None) -> DocumentExtractionReceipt:
    return verify_document_receipt(
        case.receipt if value is None else value,
        source_path=case.source,
        evidence_directory=case.directory,
    )


def _unexpected(*_args: object, **_kwargs: object) -> NoReturn:
    raise AssertionError("rejected input reached a later rendering or OCR stage")


def test_explicit_crop_keeps_independent_document_and_ocr_identities(
    png_case: DocumentCase,
) -> None:
    receipt = _verify(png_case)
    assert receipt == png_case.receipt
    assert receipt["document"]["sha256"] == sha256(png_case.source.read_bytes()).hexdigest()
    assert receipt["document"]["sha256"] != receipt["crop"]["sha256"]
    assert receipt["blood_gas"]["source"]["source_sha256"] == receipt["crop"]["sha256"]
    assert receipt["blood_gas"]["source"]["coordinate_system"] == "processed_image_pixels"
    assert receipt["blood_gas"]["timeline"]["admitted_values"] == {}
    assert receipt["blood_gas"]["interpretation_allowed"] is False
    assert receipt["blood_gas"]["review_required"] is True
    with Image.open(png_case.directory / "crop.png") as crop:
        assert crop.size == (80, 62)
        # Authored gradient anchors discriminate left/top offsets and half-open edges.
        assert crop.getpixel((0, 0)) == (20, 24, 18)
        assert crop.getpixel((79, 61)) == (178, 207, 158)
    assert sorted(path.name for path in png_case.directory.iterdir()) == [
        "crop.png",
        "ocr",
        "page.png",
    ]


def test_pdf_selection_records_both_loaded_runtime_identities(pdf_case: DocumentCase) -> None:
    backend = importlib.import_module("pypdfium2")
    native_version: object = getattr(backend, "PDFIUM_INFO", None)
    assert native_version is not None
    receipt = _verify(pdf_case)
    assert receipt["document"]["format"] == "pdf"
    assert receipt["selection"]["page_index"] == 1
    assert receipt["renderer"]["pypdfium2"] == importlib.metadata.version("pypdfium2")
    assert receipt["renderer"]["pdfium"] == str(native_version)
    with Image.open(pdf_case.directory / "page.png") as page:
        assert page.size == (100, 80)
        assert page.getpixel((50, 40)) != (255, 255, 255)


@pytest.mark.parametrize("name", ["page", "crop"])
def test_recompressed_pixels_pass_when_new_bytes_are_bound(
    png_case: DocumentCase, name: str
) -> None:
    path = png_case.directory / f"{name}.png"
    previous = path.read_bytes()
    with Image.open(BytesIO(previous)) as image:
        image.save(path, format="PNG", compress_level=0)
    assert path.read_bytes() != previous
    with pytest.raises(ValueError, match="raster digest"):
        _verify(png_case)
    updated = _json(png_case.receipt)
    _bind_raster_bytes(updated, name, path)
    verified = _verify(png_case, updated)
    raster = verified["page"] if name == "page" else verified["crop"]
    assert raster["sha256"] == sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("name", ["page", "crop"])
def test_rehashed_pixel_tamper_fails_lineage(png_case: DocumentCase, name: str) -> None:
    path = png_case.directory / f"{name}.png"
    with Image.open(path) as original:
        changed = original.copy()
    with changed:
        changed.putpixel((1, 1), (255, 255, 255))
        changed.save(path)
    forged = _json(png_case.receipt)
    _bind_raster_bytes(forged, name, path)
    validate_document_receipt(forged)
    with pytest.raises(ValueError, match="pixels do not match replay"):
        _verify(png_case, forged)


@pytest.mark.parametrize("name", ["page", "crop"])
@pytest.mark.parametrize("metadata", ["transparency", "orientation"])
def test_rehashed_display_metadata_cannot_hide_or_rotate_pixels(
    png_case: DocumentCase, name: str, metadata: str
) -> None:
    path = png_case.directory / f"{name}.png"
    with Image.open(path) as original:
        changed = original.copy()
    with changed:
        if metadata == "transparency":
            changed.save(path, transparency=(20, 24, 18) if name == "crop" else (0, 0, 0))
        else:
            exif = Image.Exif()
            exif[274] = 6
            changed.save(path, exif=exif)
    forged = _json(png_case.receipt)
    _bind_raster_bytes(forged, name, path)
    with pytest.raises(ValueError, match=r"fully opaque|display orientation"):
        _verify(png_case, forged)


def test_rehashed_wrong_page_fails_against_selected_original(pdf_case: DocumentCase) -> None:
    forged = _json(pdf_case.receipt)
    _object_at(forged, ("selection",))["page_index"] = 0
    _rehash(forged)
    validate_document_receipt(forged)
    with pytest.raises(ValueError, match="pixels do not match replay"):
        _verify(pdf_case, forged)


def test_rehashed_shifted_crop_fails_even_with_identical_dimensions(png_case: DocumentCase) -> None:
    forged = _json(png_case.receipt)
    _object_at(forged, ("selection",))["crop_bbox"] = [11, 8, 91, 70]
    _rehash(forged)
    validate_document_receipt(forged)
    with pytest.raises(ValueError, match="pixels do not match replay"):
        _verify(png_case, forged)


@pytest.mark.parametrize("field", ["pillow", "pypdfium2", "pdfium"])
def test_pdf_runtime_drift_fails_before_rendering(
    pdf_case: DocumentCase, monkeypatch: pytest.MonkeyPatch, field: str
) -> None:
    forged = _json(pdf_case.receipt)
    _object_at(forged, ("renderer",))[field] = "different-supported-version"
    _rehash(forged)
    validate_document_receipt(forged)
    monkeypatch.setattr(document, "read_page", _unexpected)
    with pytest.raises(ValueError, match="runtime differs"):
        _verify(pdf_case, forged)


def test_png_replay_never_imports_optional_pdf_backend(
    png_case: DocumentCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(document.importlib, "import_module", _unexpected)
    assert _verify(png_case)["renderer"]["pdfium"] is None


@pytest.mark.parametrize(
    ("path", "value", "reason"),
    [
        (("selection", "page_index"), True, "schema violation"),
        (("selection", "page_index"), 0.0, "page index"),
        (("selection", "page_index"), -1, "schema violation"),
        (("selection", "page_index"), 100, "schema violation"),
        (("selection", "crop_bbox"), [10.0, 8, 90, 70], "integer coordinates"),
        (("selection", "crop_bbox"), [True, 8, 90, 70], "schema violation"),
        (("selection", "crop_bbox"), [10, 8, 90], "schema violation"),
        (("selection", "crop_bbox"), [10, 8, 90, 70, 1], "schema violation"),
        (("selection", "crop_bbox"), [90, 8, 10, 70], "pixel bounds"),
        (("selection", "crop_bbox"), [10, 8, 10, 70], "pixel bounds"),
        (("selection", "crop_bbox"), [10, 8, 101, 70], "outside the selected page"),
        (("selection", "crop_bbox"), [0, 0, 4097, 70], "pixel bounds"),
        (("selection", "crop_bbox"), [0, 0, 2001, 2000], "pixel bounds"),
        (("selection", "render_scale"), True, "schema violation"),
        (("selection", "render_scale"), math.nan, "finite JSON"),
        (("selection", "render_scale"), math.inf, "finite JSON"),
        (("selection", "render_scale"), 0.2, "schema violation"),
        (("selection", "render_scale"), 4.1, "schema violation"),
        (("selection", "render_scale"), 2, "PNG input requires"),
        (("page", "width"), 100.0, "require integers"),
        (("crop", "height"), 61, "crop dimensions"),
        (("document", "byte_length"), 1.0, "require integers"),
        (("document", "sha256"), "a" * 64 + "\n", "schema violation"),
        (("page", "sha256"), "a" * 64 + "\n", "schema violation"),
        (("renderer", "pdfium"), "153.0.7999.0", "cannot claim a PDF runtime"),
        (("renderer", "wrapper"), "unknown", "schema violation"),
        (("interpretation_allowed",), True, "schema violation"),
        (("data_class",), "clinical", "schema violation"),
        (("review_required",), False, "schema violation"),
    ],
)
def test_forged_metadata_is_rejected_before_document_access(
    png_case: DocumentCase,
    monkeypatch: pytest.MonkeyPatch,
    path: tuple[str, ...],
    value: object,
    reason: str,
) -> None:
    forged = _json(png_case.receipt)
    _object_at(forged, path[:-1])[path[-1]] = value
    if not isinstance(value, float) or math.isfinite(value):
        _rehash(forged)
    monkeypatch.setattr(document, "_read_file", _unexpected)
    with pytest.raises(ValueError, match=reason):
        _verify(png_case, forged)


@pytest.mark.parametrize(
    "path", [(), ("document",), ("selection",), ("renderer",), ("page",), ("crop",)]
)
def test_unknown_fields_are_rejected_at_each_envelope_level(
    png_case: DocumentCase, path: tuple[str, ...]
) -> None:
    forged = _json(png_case.receipt)
    _object_at(forged, path)["unapproved"] = "extra"
    _rehash(forged)
    with pytest.raises(ValueError, match="schema violation"):
        validate_document_receipt(forged)


@pytest.mark.parametrize(
    "field", ["document", "selection", "renderer", "page", "crop", "blood_gas"]
)
def test_envelope_cannot_omit_a_provenance_stage(png_case: DocumentCase, field: str) -> None:
    forged = _json(png_case.receipt)
    del forged[field]
    _rehash(forged)
    with pytest.raises(ValueError, match="schema violation"):
        validate_document_receipt(forged)


@pytest.mark.parametrize("field", ["source_sha256", "source_width"])
def test_nested_receipt_cannot_bind_another_crop(png_case: DocumentCase, field: str) -> None:
    forged = _json(png_case.receipt)
    nested = _object_at(forged, ("blood_gas",))
    _object_at(nested, ("source",))[field] = (
        png_case.receipt["document"]["sha256"] if field == "source_sha256" else 81
    )
    _rehash(nested)
    _rehash(forged)
    with pytest.raises(ValueError, match=r"retained image digest|source dimensions"):
        validate_document_receipt(forged)


@pytest.mark.parametrize("name", ["page.png", "crop.png", "ocr/processed.png", "ocr/ocr.tsv"])
def test_missing_retained_files_do_not_fall_back_to_metadata(
    png_case: DocumentCase, name: str
) -> None:
    (png_case.directory / name).unlink()
    with pytest.raises((ValueError, OSError), match=r"regular file|No such file|cannot find"):
        _verify(png_case)


def test_changed_original_is_rejected_before_rendering(
    png_case: DocumentCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    png_case.source.write_bytes(png_case.source.read_bytes() + b"different-source")
    monkeypatch.setattr(document, "read_page", _unexpected)
    with pytest.raises(ValueError, match="original document bytes"):
        _verify(png_case)


def test_independent_original_digest_and_duplicate_json_keys_are_enforced(
    png_case: DocumentCase, tmp_path: Path
) -> None:
    with pytest.raises(ValueError, match="independently retained source digest"):
        validate_document_receipt(png_case.receipt, expected_document_sha256="0" * 64)
    path = tmp_path / "receipt.json"
    path.write_bytes(canonical_bytes(png_case.receipt))
    assert (
        read_document_receipt(
            path, source_path=png_case.source, evidence_directory=png_case.directory
        )
        == png_case.receipt
    )
    path.write_text(
        '{"review_required": true,' + json.dumps(png_case.receipt)[1:], encoding="utf-8"
    )
    with pytest.raises(ValueError, match="duplicate JSON object key"):
        read_document_receipt(
            path, source_path=png_case.source, evidence_directory=png_case.directory
        )


@pytest.mark.parametrize("default_image", [False, True])
def test_animated_png_is_rejected_before_shared_rendering(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, default_image: bool
) -> None:
    source = tmp_path / "animated.png"
    with Image.new("RGB", (100, 80), "white") as first, _page() as second:
        first.save(source, save_all=True, append_images=[second], default_image=default_image)
    monkeypatch.setattr(document, "read_page", _unexpected)
    with pytest.raises(ValueError, match="exactly one frame"):
        extract_document_receipt(
            source,
            _context(),
            page_index=0,
            crop_bbox=_CROP,
            render_scale=1,
            evidence_directory=tmp_path / "evidence",
        )


@pytest.mark.parametrize("mode", ["RGBA", "LA", "RGB", "P"])
def test_nonopaque_png_does_not_expose_hidden_pixels_to_ocr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    source = tmp_path / "hidden.png"
    with Image.new(mode, (100, 80)) as image:
        if mode in ("RGB", "P"):
            image.save(source, transparency=(0, 0, 0) if mode == "RGB" else 0)
        else:
            image.save(source)
    monkeypatch.setattr(document, "read_page", _unexpected)
    with pytest.raises(ValueError, match="fully opaque"):
        extract_document_receipt(
            source,
            _context(),
            page_index=0,
            crop_bbox=_CROP,
            render_scale=1,
            evidence_directory=tmp_path / "evidence",
        )


@pytest.mark.usefixtures("_synthetic_ocr")
def test_opaque_alpha_is_accepted_but_display_rotation_is_not(tmp_path: Path) -> None:
    source = tmp_path / "opaque.png"
    with Image.new("RGBA", (100, 80), (255, 255, 255, 255)) as image:
        image.save(source)
    directory = tmp_path / "opaque-evidence"
    receipt = extract_document_receipt(
        source,
        _context(),
        page_index=0,
        crop_bbox=_CROP,
        render_scale=1,
        evidence_directory=directory,
    )
    assert (
        verify_document_receipt(receipt, source_path=source, evidence_directory=directory)
        == receipt
    )
    with Image.new("RGB", (100, 80), "white") as image:
        exif = Image.Exif()
        exif[274] = 6
        image.save(source, exif=exif)
    with pytest.raises(ValueError, match="display orientation"):
        extract_document_receipt(
            source,
            _context(),
            page_index=0,
            crop_bbox=_CROP,
            render_scale=1,
            evidence_directory=tmp_path / "rotated-evidence",
        )


def _png_header(width: int, height: int) -> bytes:
    def chunk(kind: bytes, value: bytes) -> bytes:
        return (
            struct.pack(">I", len(value))
            + kind
            + value
            + struct.pack(">I", zlib.crc32(kind + value))
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", b"")
        + chunk(b"IEND", b"")
    )


@pytest.mark.parametrize("edge", [10_000, 20_000])
def test_oversized_png_header_is_rejected_before_decode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, edge: int
) -> None:
    source = tmp_path / "oversized.png"
    source.write_bytes(_png_header(edge, edge))
    monkeypatch.setattr(document, "read_page", _unexpected)
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with pytest.raises(ValueError, match="pixel bounds"):
            extract_document_receipt(
                source,
                _context(),
                page_index=0,
                crop_bbox=_CROP,
                render_scale=1,
                evidence_directory=tmp_path / "evidence",
            )


def test_output_collision_preserves_existing_evidence_before_file_access(
    png_case: DocumentCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = (png_case.directory / "page.png").read_bytes()
    monkeypatch.setattr(document, "_read_file", _unexpected)
    with pytest.raises(ValueError, match="already exists"):
        extract_document_receipt(
            png_case.source,
            _context(),
            page_index=0,
            crop_bbox=_CROP,
            render_scale=1,
            evidence_directory=png_case.directory,
        )
    assert (png_case.directory / "page.png").read_bytes() == original


def test_ocr_failure_retains_partial_attempt_and_emits_no_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_ocr(*_args: object, **_kwargs: object) -> NoReturn:
        raise ValueError("controlled OCR failure")

    source = tmp_path / "source.png"
    with _page() as page:
        page.save(source)
    directory = tmp_path / "failed-attempt"
    monkeypatch.setattr(document, "extract_receipt", fail_ocr)
    with pytest.raises(ValueError, match="controlled OCR failure"):
        extract_document_receipt(
            source,
            _context(),
            page_index=0,
            crop_bbox=_CROP,
            render_scale=1,
            evidence_directory=directory,
        )
    assert sorted(path.name for path in directory.iterdir()) == ["crop.png", "page.png"]


def test_source_byte_limit_and_nonregular_source_fail_before_decode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "source.png"
    source.write_bytes(b"x" * 65)
    monkeypatch.setattr(document, "MAX_DOCUMENT_BYTES", 64)
    monkeypatch.setattr(document, "read_page", _unexpected)
    with pytest.raises(ValueError, match="byte bounds"):
        extract_document_receipt(
            source,
            _context(),
            page_index=0,
            crop_bbox=_CROP,
            render_scale=1,
            evidence_directory=tmp_path / "evidence",
        )
    with pytest.raises(ValueError, match="regular file"):
        extract_document_receipt(
            tmp_path,
            _context(),
            page_index=0,
            crop_bbox=_CROP,
            render_scale=1,
            evidence_directory=tmp_path / "evidence",
        )


@pytest.mark.parametrize("limit", ["MAX_PAGE_BYTES", "MAX_SOURCE_BYTES"])
def test_encoded_raster_limits_fail_before_ocr_or_output_creation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, limit: str
) -> None:
    source = tmp_path / "source.png"
    with _page() as page:
        page.save(source)
    directory = tmp_path / "evidence"
    monkeypatch.setattr(document, limit, 64)
    monkeypatch.setattr(document, "extract_receipt", _unexpected)
    with pytest.raises(ValueError, match="encoded document raster"):
        extract_document_receipt(
            source,
            _context(),
            page_index=0,
            crop_bbox=_CROP,
            render_scale=1,
            evidence_directory=directory,
        )
    assert not directory.exists()


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="local Tesseract is unavailable")
def test_real_selected_pdf_crop_roundtrips_ocr_and_expanded_deskew(tmp_path: Path) -> None:
    slip_path = render_slip(tmp_path / "slip.png", fade=False, skew_degrees=2)
    source = tmp_path / "invented-two-page-packet.pdf"
    with Image.open(slip_path) as slip:
        width, height = slip.size
        with (
            Image.new("RGB", (width + 160, height + 120), "white") as first,
            Image.new("RGB", (width + 160, height + 120), "white") as second,
        ):
            second.paste(slip, (80, 60))
            first.save(source, format="PDF", save_all=True, append_images=[second], resolution=72)
    directory = tmp_path / "real-evidence"
    receipt = extract_document_receipt(
        source,
        _context(),
        page_index=1,
        crop_bbox=(80, 60, 80 + width, 60 + height),
        render_scale=1,
        evidence_directory=directory,
    )
    assert (
        verify_document_receipt(receipt, source_path=source, evidence_directory=directory)
        == receipt
    )
    nested = receipt["blood_gas"]
    engine_version = nested["source"]["engine_version"]
    assert isinstance(engine_version, str)
    assert engine_version.startswith("tesseract 5.")
    assert any(
        row["analyte"] == "ph" and row["candidate_value"] == 7.18 for row in nested["observations"]
    )
    rotation = nested["source"]["rotation_degrees"]
    assert isinstance(rotation, (int, float))
    assert abs(rotation) >= 1
    assert (nested["source"]["width"], nested["source"]["height"]) != (width, height)
    assert nested["timeline"]["admitted_values"] == {}
    assert nested["source"]["coordinate_system"] == "processed_image_pixels"
