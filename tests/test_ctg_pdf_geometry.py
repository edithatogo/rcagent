"""Bounded multipage geometry admission, provenance and native-interface faults."""

from __future__ import annotations

import itertools
import json
import math
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest

from adapters.ctg_evidence import pdf_raster
from adapters.ctg_evidence.pdf_geometry import (
    bind_geometry_page,
    plan_geometry_page,
    verify_geometry_binding,
)

FIXTURES = Path(__file__).parent / "fixtures/ctg_pdf_geometry"
PDF = (FIXTURES / "geometry.pdf").read_bytes()
PNG = (FIXTURES / "page-2.png").read_bytes()


@pytest.mark.parametrize(
    ("index", "rotation", "scale", "crop", "reason"),
    [
        (True, 0, 1, "none", "unsupported_page_index"),
        (-1, 0, 1, "none", "unsupported_page_index"),
        (4, 0, 1, "none", "unsupported_page_index"),
        (0.0, 0, 1, "none", "unsupported_page_index"),
        (0, False, 1, "none", "unsupported_rotation"),
        (0, 360, 1, "none", "unsupported_rotation"),
        (0, 45, 1, "none", "unsupported_rotation"),
        (0, 0, True, "none", "unsupported_scale"),
        (0, 0, 1.5, "none", "unsupported_scale"),
        (0, 0, math.inf, "none", "unsupported_scale"),
        (0, 0, 1, "other", "unsupported_crop"),
        (0, 0, 1, [], "unsupported_crop"),
    ],
)
def test_invalid_settings_never_reach_native_runtime(
    index: object,
    rotation: object,
    scale: object,
    crop: object,
    reason: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    guard = Mock(side_effect=AssertionError("native runtime reached"))
    monkeypatch.setattr(pdf_raster, "_verify_runtime", guard)
    result = pdf_raster.render_frozen_geometry_page(
        PDF, page_index=index, rotation=rotation, scale=scale, crop_profile=crop
    )
    assert result.png is None
    assert result.receipt["reason"] == reason
    assert result.receipt["source_sha256"] == "sha256:" + sha256(PDF).hexdigest()
    assert result.receipt["page"] is None
    guard.assert_not_called()


@pytest.mark.parametrize(
    ("pdf", "reason"),
    [
        (b"", "unadmitted_geometry_pdf"),
        (PDF + b"changed", "unadmitted_geometry_pdf"),
        (b"x" * 16_385, "geometry_pdf_size_limit"),
    ],
)
def test_source_rejected_before_native_runtime(
    pdf: bytes, reason: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    guard = Mock(side_effect=AssertionError("native runtime reached"))
    monkeypatch.setattr(pdf_raster, "_verify_runtime", guard)
    result = pdf_raster.render_frozen_geometry_page(pdf)
    assert result.receipt["reason"] == reason
    assert result.png is None
    guard.assert_not_called()


def test_nonbytes_cannot_claim_pdf_identity() -> None:
    with pytest.raises(ValueError, match=r"^PDF must be bytes$"):
        pdf_raster.render_frozen_geometry_page("not bytes")
    with pytest.raises(ValueError, match=r"^PDF must be bytes$"):
        plan_geometry_page(bytearray(PDF))


def test_all_plans_cover_each_settings_combination() -> None:
    expected_sizes = [(121, 101), (103, 141), (129, 109), (107, 133)]
    expected_intrinsic = [0, 90, 180, 270]
    for index, rotation, scale, crop in itertools.product(
        range(4), (0, 90, 180, 270), (1, 1.25, 2), ("none", "asymmetric")
    ):
        p = plan_geometry_page(
            PDF, page_index=index, rotation=rotation, scale=scale, crop_profile=crop
        )
        width, height = expected_sizes[index]
        if rotation in (90, 270):
            width, height = height, width
        edges = (0, 0, 0, 0) if crop == "none" else (7.3, 11.2, 13.1, 5.7)
        rounded = tuple(math.ceil(v * scale) for v in edges)
        assert p.size == (
            math.ceil(width * scale) - rounded[0] - rounded[2],
            math.ceil(height * scale) - rounded[1] - rounded[3],
        )
        assert p.total_rotation == (expected_intrinsic[index] + rotation) % 360
        assert p.rounded_crop == rounded
        assert len(p.expected_png_sha256) == 71


@pytest.mark.parametrize(
    ("index", "expected"),
    [
        (0, (1, 0, 0, 0, -1, 101)),
        (1, (0, 1, 0, 1, 0, -10)),
        (2, (-1, 0, 69, 0, 1, 30)),
        (3, (0, -1, 137, -1, 0, 153)),
    ],
)
def test_page_origin_rotation_and_representative_exact_bytes(
    index: int, expected: tuple[int, ...]
) -> None:
    png = (FIXTURES / f"page-{index + 1}.png").read_bytes()
    p = plan_geometry_page(PDF, page_index=index)
    assert p.transform == expected
    result = bind_geometry_page(PDF, png, page_index=index)
    assert result.receipt["status"] == "rendered_synthetic_geometry"
    assert result.receipt["timeline_admission"] == "blocked"
    assert result.receipt["native_runtime_qualified"] is False
    assert result.receipt["execution_authenticated"] is False
    assert result.receipt["ctg_calibration_inferred"] is False
    assert result.png == png
    parsed: object = json.loads(json.dumps(result.receipt))
    verify_geometry_binding(PDF, png, parsed, page_index=index)


def test_wrong_page_bytes_and_tampered_receipt_rejected() -> None:
    result = bind_geometry_page(PDF, PNG, page_index=1)
    with pytest.raises(ValueError, match=r"^geometry_page_identity_mismatch$"):
        bind_geometry_page(PDF, PNG, page_index=0)
    with pytest.raises(ValueError, match=r"^geometry_page_identity_mismatch$"):
        bind_geometry_page(PDF, PNG + b"changed", page_index=1)
    with pytest.raises(ValueError, match=r"^geometry_page_identity_mismatch$"):
        bind_geometry_page(PDF, b"x" * 1_000_001, page_index=1)
    with pytest.raises(ValueError, match=r"^geometry_page_identity_mismatch$"):
        bind_geometry_page(PDF, bytearray(PNG), page_index=1)
    with pytest.raises(ValueError, match=r"^geometry_page_identity_mismatch$"):
        bind_geometry_page(PDF, PNG, page_index=1, rotation=90)
    changed: dict[str, object] = {**result.receipt, "timeline_admission": "allowed"}
    with pytest.raises(ValueError, match=r"^geometry_receipt_binding_mismatch$"):
        verify_geometry_binding(PDF, PNG, changed, page_index=1)


def test_native_runtime_mismatch_is_negative(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pdf_raster, "_verify_runtime", Mock(side_effect=ValueError("unavailable")))
    result = pdf_raster.render_frozen_geometry_page(PDF, page_index=1)
    assert result.receipt["reason"] == "runtime_unavailable_or_mismatch"
    assert result.png is None


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "version",
        "count",
        "media",
        "crop",
        "bbox",
        "rotation",
        "size",
        "mode",
        "render",
        "save",
        "png",
    ],
)
def test_native_resource_and_geometry_checks(fault: str, monkeypatch: pytest.MonkeyPatch) -> None:
    def save(buffer: BytesIO, image_format: str, *, compress_level: int) -> None:
        assert image_format == "PNG"
        assert compress_level == 6
        buffer.write(PNG if fault != "png" else PNG + b"changed")

    image = Mock(mode="RGB", size=(103, 141), save=Mock(side_effect=save))
    bitmap = Mock(to_pil=Mock(return_value=image))
    page = Mock(
        get_mediabox=Mock(return_value=(-10, -20, 170, 130)),
        get_cropbox=Mock(return_value=(10, 0, 151, 103)),
        get_bbox=Mock(return_value=(10, 0, 151, 103)),
        get_rotation=Mock(return_value=90),
        render=Mock(return_value=bitmap),
    )
    document = Mock()
    document.__len__ = Mock(return_value=4)
    document.__getitem__ = Mock(return_value=page)
    module = Mock(PDFIUM_INFO="149.0.7825.0", PdfDocument=Mock(return_value=document))
    if fault == "version":
        module.PDFIUM_INFO = "unexpected"
    elif fault == "count":
        document.__len__ = Mock(return_value=3)
    elif fault == "media":
        page.get_mediabox.return_value = (0, 0, 170, 130)
    elif fault == "crop":
        page.get_cropbox.return_value = (0, 0, 151, 103)
    elif fault == "bbox":
        page.get_bbox.return_value = (0, 0, 151, 103)
    elif fault == "rotation":
        page.get_rotation.return_value = 0
    elif fault == "size":
        image.size = (141, 103)
    elif fault == "mode":
        image.mode = "RGBA"
    elif fault == "render":
        page.render.side_effect = ValueError("invented render fault")
    elif fault == "save":
        image.save.side_effect = OSError("invented encoder fault")
    monkeypatch.setattr(pdf_raster, "_verify_runtime", Mock())
    monkeypatch.setattr(pdf_raster.importlib, "import_module", Mock(return_value=module))
    result = pdf_raster.render_frozen_geometry_page(PDF, page_index=1)
    if fault == "none":
        assert result.png == PNG
        verify_geometry_binding(PDF, PNG, result.receipt, page_index=1)
        document.__getitem__.assert_called_once_with(1)
        page.render.assert_called_once_with(
            scale=1, rotation=0, crop=(0, 0, 0, 0), may_draw_forms=False, draw_annots=False
        )
    else:
        assert result.png is None
        assert result.receipt["reason"] == "geometry_render_failed_or_identity_mismatch"
    assert document.close.call_count == int(fault != "version")
    assert page.close.call_count == int(fault not in ("version", "count"))
    acquired_bitmap = fault in ("none", "mode", "size", "save", "png")
    assert bitmap.close.call_count == int(acquired_bitmap)
    assert image.close.call_count == int(acquired_bitmap)


def test_original_single_page_profile_still_rejects_geometry_pdf(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    guard = Mock(side_effect=AssertionError("native runtime reached"))
    monkeypatch.setattr(pdf_raster, "_verify_runtime", guard)
    result = pdf_raster.render_frozen_page(PDF)
    assert result.png is None
    assert result.receipt["reason"] == "unadmitted_pdf"
    guard.assert_not_called()
