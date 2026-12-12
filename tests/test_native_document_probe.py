"""Replay actual native observations against independently frozen invented labels."""

from __future__ import annotations

import importlib.util
import json
from collections.abc import Callable
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Protocol, TypedDict, Unpack, runtime_checkable

import pytest
from hypothesis import given
from hypothesis import strategies as st
from PIL import Image, ImageChops, PngImagePlugin

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object
from tools.native_document_probe import (
    SOURCE_SHA256,
    evaluate_native_document,
    extract_native_document,
)

ROOT = Path(__file__).parent / "fixtures/native-document"
REFERENCE_SHA256 = "sha256:dcae7c9c0a8b19f22d90a7f238d925e07255cfabbfa73639e5a5d29c3ab6f3e9"
OBSERVED_SHA256 = "1887419b301079b328e1f8888ebbb3bea07a2be78716b9719f808e24bf3698f3"
ERROR = "^invalid native document experiment$"


class DirectBitmap(Protocol):
    def to_pil(self) -> Image.Image: ...
    def close(self) -> None: ...


class DirectRenderFlags(TypedDict):
    may_draw_forms: bool
    draw_annots: bool


class DirectPage(Protocol):
    def render(
        self,
        *,
        scale: int,
        rotation: int,
        crop: tuple[int, int, int, int],
        **_flags: Unpack[DirectRenderFlags],
    ) -> DirectBitmap: ...

    def close(self) -> None: ...


class DirectDocument(Protocol):
    def __len__(self) -> int: ...
    def __getitem__(self, index: int) -> DirectPage: ...
    def close(self) -> None: ...


@runtime_checkable
class DirectPdfium(Protocol):
    PdfDocument: Callable[[bytes], DirectDocument]


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(row) for row in value]


def observations() -> JsonObject:
    return obj(json.loads((ROOT / "observed.json").read_bytes()))


def page_images() -> dict[str, bytes]:
    return {f"page-{number}": (ROOT / f"input-page-{number}.png").read_bytes() for number in (1, 2)}


def direct_runtime_page_images() -> dict[str, bytes]:
    """Check adapter transfer/configuration, not independent PDFium rendering fidelity.

    The fixed source-recipe settings and source bytes are independent of emitted
    observations and production helpers. The native library is deliberately shared;
    historical frozen PNGs remain study inputs, not a cross-platform raster oracle.
    """
    source = (ROOT / "source.pdf").read_bytes()
    assert "sha256:" + sha256(source).hexdigest() == SOURCE_SHA256
    pdfium = importlib.import_module("pypdfium2")
    assert isinstance(pdfium, DirectPdfium)
    document = pdfium.PdfDocument(source)
    images: dict[str, bytes] = {}
    try:
        assert len(document) == 2
        for index in range(2):
            page = document[index]
            try:
                bitmap = page.render(
                    scale=2,
                    rotation=0,
                    crop=(0, 0, 0, 0),
                    may_draw_forms=False,
                    draw_annots=False,
                )
                try:
                    with bitmap.to_pil() as image, BytesIO() as buffer:
                        assert image.size == (512, 384)
                        image.save(buffer, format="PNG")
                        images[f"page-{index + 1}"] = buffer.getvalue()
                finally:
                    bitmap.close()
            finally:
                page.close()
    finally:
        document.close()
    return images


def decoded_png(raw: bytes, identity: str) -> Image.Image:
    __tracebackhide__ = True
    try:
        with Image.open(BytesIO(raw)) as image:
            if image.format != "PNG":
                raise AssertionError(f"{identity}: expected PNG, got {image.format}")
            image.verify()
        with Image.open(BytesIO(raw)) as image:
            return image.copy()
    except (OSError, SyntaxError) as error:
        raise AssertionError(f"{identity}: invalid PNG ({type(error).__name__})") from None


def assert_same_png_pixels(actual: dict[str, bytes], expected: dict[str, bytes]) -> None:
    __tracebackhide__ = True
    assert actual.keys() == expected.keys(), "PNG page identities differ"
    for identity in expected:
        with (
            decoded_png(actual[identity], f"{identity} actual") as actual_image,
            decoded_png(expected[identity], f"{identity} expected") as expected_image,
        ):
            assert (actual_image.mode, actual_image.size) == (
                expected_image.mode,
                expected_image.size,
            ), f"{identity}: PNG mode or dimensions differ"
            actual_pixels, expected_pixels = actual_image.tobytes(), expected_image.tobytes()
            if actual_pixels != expected_pixels:
                with ImageChops.difference(actual_image, expected_image) as difference:
                    bbox = difference.getbbox(alpha_only=False)
                raise AssertionError(
                    f"{identity}: decoded PNG pixels differ; "
                    f"actual_sha256={sha256(actual_pixels).hexdigest()}; "
                    f"expected_sha256={sha256(expected_pixels).hexdigest()}; diff_bbox={bbox}"
                )


def reencoded_page_images() -> dict[str, bytes]:
    images: dict[str, bytes] = {}
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("test-encoding", "lossless alternate container")
    for identity, raw in page_images().items():
        with decoded_png(raw, identity) as image, BytesIO() as buffer:
            image.save(buffer, format="PNG", compress_level=9, pnginfo=metadata)
            images[identity] = buffer.getvalue()
    return images


def assert_grounding_image_hashes(result: JsonObject, images: dict[str, bytes]) -> None:
    pages = rows(obj(result["grounding"])["pages"])
    assert len(pages) == len(images)
    identities: set[str] = set()
    for page in pages:
        identity = page["id"]
        assert isinstance(identity, str)
        identities.add(identity)
        assert page["sha256"] == "sha256:" + sha256(images[identity]).hexdigest()
    assert identities == images.keys()


def evaluate(
    value: object | None = None, reference: bytes | None = None, digest: str = REFERENCE_SHA256
) -> JsonObject:
    observation = (
        (ROOT / "observed.json").read_bytes()
        if value is None
        else json.dumps(value, ensure_ascii=False).encode("utf-8")
    )
    return evaluate_native_document(
        (ROOT / "source.pdf").read_bytes(),
        page_images(),
        observation,
        (ROOT / "reference.json").read_bytes() if reference is None else reference,
        expected_reference_sha256=digest,
    )


def test_frozen_reference_and_actual_observation_replay() -> None:
    assert (
        "sha256:" + sha256((ROOT / "reference.json").read_bytes()).hexdigest() == REFERENCE_SHA256
    )
    assert "sha256:" + sha256((ROOT / "source.pdf").read_bytes()).hexdigest() == SOURCE_SHA256
    assert sha256((ROOT / "observed.json").read_bytes()).hexdigest() == OBSERVED_SHA256
    before = page_images()
    result = evaluate()
    assert result["document_families"] == 1
    assert result["page_attempts"] == 2
    for page in rows(result["pages"]):
        assert page["expected_regions"] == page["observed_regions"] == 2
        assert page["regions_matched_once"] == page["regions_contained"] == 2
        assert page["page_text_exact"] is True
        assert page["reading_order_exact"] is True
    assert page_images() == before
    assert result["receipt_fingerprint"] == fingerprint(
        {key: value for key, value in result.items() if key != "receipt_fingerprint"}
    )


def test_evaluator_does_not_authenticate_execution_or_rendering() -> None:
    result = evaluate()
    for flag in (
        "extraction_executed",
        "execution_authenticated",
        "rendering_verified",
        "image_dimensions_verified",
        "model_executed",
    ):
        assert result[flag] is False
    assert result["clinical_qualification"] == "none"
    grounding = obj(result["grounding"])
    assert grounding["status"] == "synthetic_bindings_checked"
    assert grounding["transcription_verified"] is False
    assert grounding["semantic_alignment_verified"] is False
    assert grounding["extraction_executed"] is False


def test_unicode_spans_use_fresh_utf8_bytes_not_native_character_indices() -> None:
    result = evaluate()
    text = result["derived_text"]
    assert text == "[Case ID]\n[RN B] gave 12 mg.\nCafé review\n[Clinician A] planned review."
    assert isinstance(text, str)
    blocks = rows(obj(result["grounding"])["blocks"])
    spans = [obj(block["evidence"]) for block in blocks]
    assert [(span["start_byte"], span["end_byte"]) for span in spans] == [
        (0, 9),
        (10, 28),
        (29, 41),
        (42, 71),
    ]
    assert spans[2]["text"] == "Café review"
    assert text.encode("utf-8")[29:41].decode("utf-8") == spans[2]["text"]
    assert obj(obj(result["grounding"])["derived_source"])["bytes"] == 71


@given(st.integers(min_value=0, max_value=1877))
def test_source_byte_tampering_rejects_before_optional_runtime(index: int) -> None:
    original = (ROOT / "source.pdf").read_bytes()
    altered = original[:index] + bytes([original[index] ^ 1]) + original[index + 1 :]
    with pytest.raises(ValueError, match=ERROR):
        extract_native_document(altered)


def test_page_byte_and_external_freeze_tampering_rejected() -> None:
    images = page_images()
    images["page-1"] += b"changed"
    with pytest.raises(ValueError, match=ERROR):
        evaluate_native_document(
            (ROOT / "source.pdf").read_bytes(),
            images,
            (ROOT / "observed.json").read_bytes(),
            (ROOT / "reference.json").read_bytes(),
            expected_reference_sha256=REFERENCE_SHA256,
        )
    reference = (ROOT / "reference.json").read_bytes().replace(b"12 mg", b"21 mg")
    with pytest.raises(ValueError, match=ERROR):
        evaluate(reference=reference)
    with pytest.raises(ValueError, match=ERROR):
        evaluate(digest="sha256:" + "0" * 64)


@pytest.mark.parametrize(
    "mutation",
    [
        "source",
        "image_hash",
        "page_id",
        "missing_page",
        "extra_field",
        "duplicate_region",
        "cross_page_region",
    ],
)
def test_identity_and_complete_page_ledger_rejected(mutation: str) -> None:
    observed = observations()
    pages = rows(observed["pages"])
    regions = rows(pages[0]["regions"])
    if mutation == "source":
        observed["source_sha256"] = "sha256:" + "0" * 64
    elif mutation == "image_hash":
        pages[0]["image_sha256"] = "sha256:" + "0" * 64
    elif mutation == "page_id":
        pages[0]["id"] = "page-2"
    elif mutation == "missing_page":
        observed["pages"] = pages[:1]
    elif mutation == "extra_field":
        observed["execution_authenticated"] = True
    elif mutation == "duplicate_region":
        regions[1]["id"] = regions[0]["id"]
    else:
        rows(pages[1]["regions"])[0]["id"] = regions[0]["id"]
    with pytest.raises(ValueError, match=ERROR):
        evaluate(observed)


@pytest.mark.parametrize("value", [True, "20", None, float("nan"), float("inf"), -1, 256, [1], {}])
def test_invalid_native_coordinate_types_and_bounds_rejected(value: object) -> None:
    observed = observations()
    first = rows(rows(observed["pages"])[0]["regions"])[0]
    bbox = first["native_bbox"]
    assert is_array(bbox)
    bbox[0] = value
    with pytest.raises(ValueError, match=ERROR):
        evaluate(observed)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("width_px", True),
        ("height_px", 384.0),
        ("rotation", 90),
        ("canvas_size", [128, 192]),
        ("media_box", [1, 0, 257, 192]),
        ("crop_box", [0, 0, 255, 192]),
        ("canvas_size", [256]),
        ("regions", [None]),
        ("regions", {}),
    ],
)
def test_unsupported_page_frames_and_shapes_rejected(key: str, value: object) -> None:
    observed = observations()
    rows(observed["pages"])[0][key] = value
    with pytest.raises(ValueError, match=ERROR):
        evaluate(observed)


def test_wrong_text_keeps_denominators_and_can_still_have_byte_identity() -> None:
    observed = observations()
    page = rows(observed["pages"])[0]
    page["raw_text"] = "[Case ID]\r\n[RN B] gave 21 mg."
    rows(page["regions"])[1]["raw_text"] = "[RN B] gave 21 mg."
    result = evaluate(observed)
    scored = rows(result["pages"])[0]
    assert scored["expected_regions"] == scored["observed_regions"] == 2
    assert scored["regions_matched_once"] == 1
    assert scored["page_text_exact"] is False
    assert scored["reading_order_exact"] is False
    assert result["page_attempts"] == 2
    assert obj(result["grounding"])["derived_span_identity_verified"] is True
    assert obj(result["grounding"])["transcription_verified"] is False


def test_duplicate_text_matching_collision_cannot_earn_double_credit() -> None:
    observed = observations()
    page = rows(observed["pages"])[0]
    regions = rows(page["regions"])
    duplicate = deepcopy(regions[1])
    duplicate["id"] = "separate-region-same-answer"
    page["regions"] = [*regions, duplicate]
    scored = rows(evaluate(observed)["pages"])[0]
    assert scored["expected_regions"] == 2
    assert scored["observed_regions"] == 3
    assert scored["regions_matched_once"] == scored["regions_contained"] == 1
    assert scored["reading_order_exact"] is False


def test_valid_but_misplaced_box_fails_layout_without_rewriting_text() -> None:
    observed = observations()
    rows(rows(observed["pages"])[0]["regions"])[0]["native_bbox"] = [20, 20, 80, 30]
    scored = rows(evaluate(observed)["pages"])[0]
    assert scored["page_text_exact"] is True
    assert scored["regions_matched_once"] == 2
    assert scored["regions_contained"] == 1


def test_reading_order_is_observed_and_not_repaired_from_reference() -> None:
    observed = observations()
    page = rows(observed["pages"])[0]
    page["regions"] = list(reversed(rows(page["regions"])))
    scored = rows(evaluate(observed)["pages"])[0]
    assert scored["page_text_exact"] is True
    assert scored["regions_contained"] == 2
    assert scored["reading_order_exact"] is False


def test_no_native_text_is_retained_as_zero_agreement_without_grounding() -> None:
    observed = observations()
    for page in rows(observed["pages"]):
        page["raw_text"], page["regions"] = "", []
    result = evaluate(observed)
    assert result["page_attempts"] == 2
    assert result["grounding"] is None
    assert result["derived_text"] == ""
    for page in rows(result["pages"]):
        assert page["expected_regions"] == 2
        assert (
            page["observed_regions"]
            == page["regions_matched_once"]
            == page["regions_contained"]
            == 0
        )
        assert page["page_text_exact"] is page["reading_order_exact"] is False


@pytest.mark.parametrize(
    "observed", [b"[]", b"null", b"{}", b"x" * 65537, b'{"schema_version": 1, "schema_version": 2}']
)
def test_json_boundary_rejects_ambiguous_or_unbounded_observations(observed: bytes) -> None:
    with pytest.raises(ValueError, match=ERROR):
        evaluate_native_document(
            (ROOT / "source.pdf").read_bytes(),
            page_images(),
            observed,
            (ROOT / "reference.json").read_bytes(),
            expected_reference_sha256=REFERENCE_SHA256,
        )


def test_optional_native_producer_when_runtime_is_present() -> None:
    if importlib.util.find_spec("pypdfium2") is None:
        pytest.skip("Optional native document runtime is not installed in this environment")
    raw, images = extract_native_document((ROOT / "source.pdf").read_bytes())
    result = evaluate_native_document(
        (ROOT / "source.pdf").read_bytes(),
        images,
        raw,
        (ROOT / "reference.json").read_bytes(),
        expected_reference_sha256=REFERENCE_SHA256,
    )
    assert all(page["page_text_exact"] is True for page in rows(result["pages"]))
    for page in rows(obj(json.loads(raw))["pages"]):
        identity = page["id"]
        assert isinstance(identity, str)
        assert page["image_sha256"] == "sha256:" + sha256(images[identity]).hexdigest()
    assert_grounding_image_hashes(result, images)
    expected_images = direct_runtime_page_images()
    assert_same_png_pixels(images, expected_images)

    # Internally consistent byte bindings must not hide a producer pixel-transfer fault.
    altered_images = images.copy()
    with decoded_png(images["page-1"], "page-1") as image, BytesIO() as buffer:
        image.putpixel((0, 0), (0, 0, 0))
        image.save(buffer, format="PNG")
        altered_images["page-1"] = buffer.getvalue()
    altered_observation = obj(json.loads(raw))
    for page in rows(altered_observation["pages"]):
        if page["id"] == "page-1":
            page["image_sha256"] = "sha256:" + sha256(altered_images["page-1"]).hexdigest()
    altered_result = evaluate_native_document(
        (ROOT / "source.pdf").read_bytes(),
        altered_images,
        json.dumps(altered_observation, ensure_ascii=False).encode("utf-8"),
        (ROOT / "reference.json").read_bytes(),
        expected_reference_sha256=REFERENCE_SHA256,
    )
    assert all(page["page_text_exact"] is True for page in rows(altered_result["pages"]))
    assert_grounding_image_hashes(altered_result, altered_images)
    with pytest.raises(AssertionError, match="decoded PNG pixels differ") as failure:
        assert_same_png_pixels(altered_images, expected_images)
    assert "diff_bbox=(0, 0, 1, 1)" in str(failure.value)


def test_lossless_png_encoding_preserves_pixels_and_current_byte_bindings() -> None:
    frozen = page_images()
    images = reencoded_page_images()
    assert all(images[identity] != frozen[identity] for identity in images)
    assert_same_png_pixels(images, frozen)
    observed = observations()
    for page in rows(observed["pages"]):
        identity = page["id"]
        assert isinstance(identity, str)
        page["image_sha256"] = "sha256:" + sha256(images[identity]).hexdigest()
    result = evaluate_native_document(
        (ROOT / "source.pdf").read_bytes(),
        images,
        json.dumps(observed, ensure_ascii=False).encode("utf-8"),
        (ROOT / "reference.json").read_bytes(),
        expected_reference_sha256=REFERENCE_SHA256,
    )
    assert all(page["page_text_exact"] is True for page in rows(result["pages"]))
    assert_grounding_image_hashes(result, images)


def test_lossless_png_encoding_rejects_stale_original_byte_hashes() -> None:
    images = reencoded_page_images()
    assert_same_png_pixels(images, page_images())
    with pytest.raises(ValueError, match=ERROR):
        evaluate_native_document(
            (ROOT / "source.pdf").read_bytes(),
            images,
            (ROOT / "observed.json").read_bytes(),
            (ROOT / "reference.json").read_bytes(),
            expected_reference_sha256=REFERENCE_SHA256,
        )


def test_one_changed_png_pixel_is_rejected_with_compact_diagnostics() -> None:
    images = page_images()
    with decoded_png(images["page-1"], "page-1") as image, BytesIO() as buffer:
        image.putpixel((0, 0), (0, 0, 0))
        image.save(buffer, format="PNG")
        images["page-1"] = buffer.getvalue()
    with pytest.raises(AssertionError, match="decoded PNG pixels differ") as failure:
        assert_same_png_pixels(images, page_images())
    message = str(failure.value)
    assert "actual_sha256=" in message
    assert "expected_sha256=" in message
    assert "diff_bbox=(0, 0, 1, 1)" in message
    assert len(message) < 300
