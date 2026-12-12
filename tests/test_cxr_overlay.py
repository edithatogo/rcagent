"""Verify exported geometry against the original synthetic raster and receipt."""

from __future__ import annotations

import base64
import io
from dataclasses import replace
from xml.etree import ElementTree as ET

import pytest
from PIL import Image

from adapters.cxr_evidence import CxrEvidenceReceipt, build_receipt, export_overlay_svg
from adapters.cxr_evidence.images import CxrImage, admit_image
from tests.cxr_helpers import (
    SyntheticBackend,
    accepted_image,
    evidence_context,
    first_row,
    mapping,
    result_document,
)
from tests.fixtures.synthetic_cxr import synthetic_review

SVG = "{http://www.w3.org/2000/svg}"


@pytest.fixture(scope="module")
def image() -> CxrImage:
    return accepted_image()


def test_overlay_is_deterministic_and_contains_the_exact_metadata_free_raster(
    image: CxrImage,
) -> None:
    receipt = build_receipt(image, context=evidence_context(image), backend=SyntheticBackend())
    first = export_overlay_svg(image, receipt)
    assert first == export_overlay_svg(image, receipt)
    root = ET.fromstring(first)
    assert root.tag == f"{SVG}svg"
    assert root.attrib["viewBox"] == "0 0 192 304"
    embedded = root.findall(f"{SVG}image")
    assert len(embedded) == 1
    assert embedded[0].attrib["x"] == "0"
    assert embedded[0].attrib["y"] == "48"
    assert embedded[0].attrib["width"] == "192"
    assert embedded[0].attrib["height"] == "256"
    url = embedded[0].attrib["href"]
    assert url.startswith("data:image/png;base64,")
    image_bytes = base64.b64decode(url.removeprefix("data:image/png;base64,"), validate=True)
    with Image.open(io.BytesIO(image_bytes)) as raster:
        assert raster.mode == "L"
        assert raster.size == (image.width, image.height)
        assert raster.tobytes() == image.pixels
        assert raster.info == {}
    text = " ".join(root.itertext())
    assert receipt.sha256 in text
    assert "SYNTHETIC" in text
    assert "RESEARCH ONLY" in text
    assert "HUMAN REVIEW REQUIRED" in text
    assert "not lesion boundaries" in text
    assert all(
        element.tag not in {f"{SVG}script", f"{SVG}foreignObject"} for element in root.iter()
    )
    for element in root.iter():
        for name, value in element.attrib.items():
            assert not name.lower().startswith("on")
            if name.endswith("href"):
                assert value.startswith("data:image/png;base64,")


def test_boxes_and_heatmaps_use_original_raster_geometry(image: CxrImage) -> None:
    receipt = build_receipt(image, context=evidence_context(image), backend=SyntheticBackend())
    root = ET.fromstring(export_overlay_svg(image, receipt))
    group = root.find(f"{SVG}g")
    assert group is not None
    assert group.attrib["transform"] == "translate(0 48)"
    boxes = {
        element.attrib["class"]: element
        for element in group.findall(f"{SVG}rect")
        if element.attrib.get("class") in {"tip-box", "abnormality-box"}
    }
    assert set(boxes) == {"tip-box", "abnormality-box"}
    tip = boxes["tip-box"]
    assert [float(tip.attrib[key]) for key in ("x", "y", "width", "height")] == pytest.approx(
        [86.4, 166.4, 19.2, 25.6]
    )
    abnormality = boxes["abnormality-box"]
    assert [
        float(abnormality.attrib[key]) for key in ("x", "y", "width", "height")
    ] == pytest.approx([19.2, 38.4, 28.8, 76.8])
    assert "NGT" in " ".join(tip.itertext())
    assert "pneumothorax" in " ".join(abnormality.itertext())
    cells = [
        element
        for element in group.findall(f"{SVG}rect")
        if element.attrib.get("class") == "heatmap-cell"
    ]
    assert len(cells) == 3
    observed = [
        tuple(float(cell.attrib[key]) for key in ("x", "y", "width", "height", "fill-opacity"))
        for cell in cells
    ]
    assert observed == [
        (96.0, 0.0, 96.0, 128.0, 0.2),
        (0.0, 128.0, 96.0, 128.0, 0.4),
        (96.0, 128.0, 96.0, 128.0, 0.1),
    ]


def test_unavailable_model_exports_only_the_underlying_image(image: CxrImage) -> None:
    receipt = build_receipt(image, context=evidence_context(image))
    root = ET.fromstring(export_overlay_svg(image, receipt))
    assert len(root.findall(f"{SVG}image")) == 1
    assert not [
        element
        for element in root.iter()
        if element.attrib.get("class") in {"tip-box", "abnormality-box", "heatmap-cell"}
    ]


def test_abnormality_heatmap_does_not_require_an_invented_bounding_box(image: CxrImage) -> None:
    output = result_document(image.raster_sha256)
    first_row(output, "abnormality_signals")["region"] = None
    receipt = build_receipt(
        image, context=evidence_context(image), backend=SyntheticBackend(output=output)
    )
    root = ET.fromstring(export_overlay_svg(image, receipt))
    assert not [
        element for element in root.iter() if element.attrib.get("class") == "abnormality-box"
    ]
    assert (
        len([element for element in root.iter() if element.attrib.get("class") == "heatmap-cell"])
        == 3
    )


def test_a_different_raster_cannot_reuse_an_existing_receipt(image: CxrImage) -> None:
    receipt = build_receipt(image, context=evidence_context(image), backend=SyntheticBackend())
    other = accepted_image(variant=1)
    assert other.raster_sha256 != image.raster_sha256
    with pytest.raises(ValueError, match="overlay image hash, dimensions or provenance mismatch"):
        export_overlay_svg(other, receipt)


def test_identical_pixels_from_different_source_bytes_do_not_bypass_provenance(
    image: CxrImage,
) -> None:
    receipt = build_receipt(image, context=evidence_context(image), backend=SyntheticBackend())
    buffer = io.BytesIO()
    Image.frombytes("L", (image.width, image.height), image.pixels).save(
        buffer, format="PNG", compress_level=0
    )
    data = buffer.getvalue()
    other = admit_image(
        data,
        review=synthetic_review(data),
        projection="AP",
        rotation="acceptable",
        inspiration="acceptable",
    )
    assert other.raster_sha256 == image.raster_sha256
    assert other.source_sha256 != image.source_sha256
    with pytest.raises(ValueError, match="overlay image hash, dimensions or provenance mismatch"):
        export_overlay_svg(other, receipt)


def test_dimensions_cannot_be_changed_even_when_hash_fields_are_unchanged(image: CxrImage) -> None:
    document = build_receipt(
        image, context=evidence_context(image), backend=SyntheticBackend()
    ).to_dict()
    mapping(document["image"])["width"] = 193
    receipt = CxrEvidenceReceipt.from_document(document)
    with pytest.raises(ValueError, match="overlay image hash, dimensions or provenance mismatch"):
        export_overlay_svg(image, receipt)


def test_projection_metadata_cannot_change_between_receipt_and_export(image: CxrImage) -> None:
    receipt = build_receipt(image, context=evidence_context(image), backend=SyntheticBackend())
    other = replace(image, projection="PA")
    with pytest.raises(ValueError, match="overlay image hash, dimensions or provenance mismatch"):
        export_overlay_svg(other, receipt)


def test_export_revalidates_image_if_a_caller_bypasses_frozen_fields(image: CxrImage) -> None:
    receipt = build_receipt(image, context=evidence_context(image), backend=SyntheticBackend())
    other = replace(image)
    object.__setattr__(other, "pixels", b"\0" * (other.width * other.height))
    with pytest.raises(ValueError, match="raster digest does not match the image"):
        export_overlay_svg(other, receipt)


def test_export_revalidates_receipt_if_a_caller_bypasses_frozen_fields(image: CxrImage) -> None:
    receipt = build_receipt(image, context=evidence_context(image), backend=SyntheticBackend())
    object.__setattr__(receipt, "_canonical", b"{}")
    with pytest.raises(ValueError, match="invalid CXR receipt schema"):
        export_overlay_svg(image, receipt)
