"""Public producer contracts against a fake optional runtime, never real PDFium.

The doubles return invented text and deliberately non-PNG bytes. These tests
check observation preservation, bounded admission and resource ownership only;
they provide no extraction, rendering, model or runtime-qualification evidence.
The separately frozen native experiment and its reference are not modified.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest

from tools import native_document_probe as native
from tools.json_shapes import is_array, require_object

SOURCE = Path(__file__).parent / "fixtures/native-document/source.pdf"
ERROR = "^invalid native document experiment$"
BOXES = ((5.25, 40.0, 130.25, 50.0), (5.25, 100.0, 130.25, 110.0))


@dataclass(frozen=True)
class _FakePage:
    page: Mock
    text: Mock
    bitmap: Mock
    image: Mock
    payload: bytes
    raw_text: str
    region_texts: tuple[str, str]


@dataclass(frozen=True)
class _FakeRuntime:
    module: Mock
    document: Mock
    pages: tuple[_FakePage, _FakePage]
    importer: Mock
    version: Mock
    close_order: list[str]

    def resources(self) -> dict[str, Mock]:
        result = {"document": self.document}
        for number, page in enumerate(self.pages, 1):
            result.update(
                {
                    f"page-{number}": page.page,
                    f"text-{number}": page.text,
                    f"bitmap-{number}": page.bitmap,
                    f"image-{number}": page.image,
                }
            )
        return result


def _fake_page(number: int) -> _FakePage:
    payload = f"NOT PNG: fake image {number}".encode()
    raw_text = f"FAKE page {number}: café\r\nfull-page text differs from region text"
    region_texts = (f"FAKE lower region {number}", f"FAKE upper région {number}")
    region_lookup = dict(zip(BOXES, region_texts, strict=True))

    def read_text(*, errors: str, **coordinates: float) -> str:
        assert errors == "strict"
        if not coordinates:
            return raw_text
        assert set(coordinates) == {"left", "bottom", "right", "top"}
        box = (coordinates["left"], coordinates["bottom"], coordinates["right"], coordinates["top"])
        return region_lookup[box]

    def save(buffer: BytesIO, **options: str) -> None:
        assert options == {"format": "PNG"}
        buffer.write(payload)

    image = Mock(width=512, height=384, save=Mock(side_effect=save))
    bitmap = Mock(to_pil=Mock(return_value=image))
    text = Mock(
        get_text_bounded=Mock(side_effect=read_text),
        count_rects=Mock(return_value=2),
        get_rect=Mock(side_effect=BOXES.__getitem__),
    )
    page = Mock(
        get_size=Mock(return_value=(256, 192)),
        get_mediabox=Mock(return_value=(0, 0, 256, 192)),
        get_cropbox=Mock(return_value=(0, 0, 256, 192)),
        get_rotation=Mock(return_value=0),
        get_textpage=Mock(return_value=text),
        render=Mock(return_value=bitmap),
    )
    return _FakePage(page, text, bitmap, image, payload, raw_text, region_texts)


@pytest.fixture
def runtime(monkeypatch: pytest.MonkeyPatch) -> _FakeRuntime:
    pages = (_fake_page(1), _fake_page(2))

    def get_page(index: int) -> Mock:
        return pages[index].page

    def package_version(name: str) -> str:
        return {"pypdfium2": "fake-pdfium", "pillow": "fake-pillow"}[name]

    document = Mock()
    document.__len__ = Mock(return_value=2)
    document.__getitem__ = Mock(side_effect=get_page)
    module = Mock(PdfDocument=Mock(return_value=document), PDFIUM_INFO="fake PDFium identity")
    importer = Mock(return_value=module)
    version = Mock(side_effect=package_version)
    result = _FakeRuntime(module, document, pages, importer, version, [])
    for name, resource in result.resources().items():
        resource.close = Mock(side_effect=lambda key=name: result.close_order.append(key))
    monkeypatch.setattr(native.importlib, "import_module", importer)
    monkeypatch.setattr(native.importlib.metadata, "version", version)
    monkeypatch.setattr(native.platform, "python_version", Mock(return_value="fake-Python"))
    monkeypatch.setattr(native.platform, "platform", Mock(return_value="fake-platform"))
    return result


def _closed(runtime: _FakeRuntime, names: list[str]) -> None:
    assert runtime.close_order == names
    for name, resource in runtime.resources().items():
        assert resource.close.call_count == (1 if name in names else 0)


def test_fake_runtime_observations_preserve_upstream_text_order_and_byte_identity(
    runtime: _FakeRuntime, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = SOURCE.read_bytes()
    # Once the caller supplies source bytes, no file/reference lookup is needed.
    file_read = Mock(side_effect=AssertionError("producer attempted to read a reference/file"))
    monkeypatch.setattr(Path, "read_bytes", file_read)

    raw, images = native.extract_native_document(source)

    file_read.assert_not_called()
    runtime.importer.assert_called_once_with("pypdfium2")
    runtime.module.PdfDocument.assert_called_once_with(source)
    observed = require_object(json.loads(raw), context="fake runtime observation")
    assert observed["source_sha256"] == "sha256:" + sha256(source).hexdigest()
    assert observed["schema_version"] == "native-document-observation-1.0"
    assert observed["runtime"] == {
        "python": "fake-Python",
        "platform": "fake-platform",
        "pypdfium2": "fake-pdfium",
        "pdfium": "fake PDFium identity",
        "pillow": "fake-pillow",
    }
    pages = observed["pages"]
    assert is_array(pages)
    assert len(pages) == 2
    assert set(images) == {"page-1", "page-2"}
    region_ids: list[object] = []
    for number, (item, fake) in enumerate(zip(pages, runtime.pages, strict=True), 1):
        page = require_object(item, context="fake page observation")
        assert page["id"] == f"page-{number}"
        assert page["number"] == number
        assert page["raw_text"] == fake.raw_text
        assert page["width_px"] == 512
        assert page["height_px"] == 384
        assert images[f"page-{number}"] == fake.payload
        assert page["image_sha256"] == "sha256:" + sha256(fake.payload).hexdigest()
        regions = page["regions"]
        assert is_array(regions)
        assert len(regions) == 2
        parsed = [require_object(region, context="fake region") for region in regions]
        assert [region["raw_text"] for region in parsed] == list(fake.region_texts)
        assert [region["native_bbox"] for region in parsed] == [list(box) for box in BOXES]
        region_ids.extend(region["id"] for region in parsed)
        fake.page.get_mediabox.assert_called_once_with(fallback_ok=False)
        fake.page.render.assert_called_once_with(
            scale=2, rotation=0, crop=(0, 0, 0, 0), may_draw_forms=False, draw_annots=False
        )
    assert len(set(region_ids)) == 4
    _closed(
        runtime,
        [
            "text-1",
            "image-1",
            "bitmap-1",
            "page-1",
            "text-2",
            "image-2",
            "bitmap-2",
            "page-2",
            "document",
        ],
    )


@pytest.mark.parametrize("source", [b"", b"not the admitted PDF", b"x" * 65_537])
def test_invalid_source_never_imports_optional_runtime(
    runtime: _FakeRuntime, source: bytes
) -> None:
    with pytest.raises(ValueError, match=ERROR):
        native.extract_native_document(source)
    runtime.importer.assert_not_called()
    _closed(runtime, [])


@pytest.mark.parametrize("count", [0, 1, 3, -1, 513, True, 2.0])
def test_wrong_page_count_closes_document_before_any_page_is_opened(
    runtime: _FakeRuntime, count: object
) -> None:
    runtime.document.__len__.return_value = count
    with pytest.raises(ValueError, match=ERROR):
        native.extract_native_document(SOURCE.read_bytes())
    runtime.document.__getitem__.assert_not_called()
    _closed(runtime, ["document"])


@pytest.mark.parametrize(
    ("method", "value"),
    [
        ("get_size", [256, 192]),
        ("get_size", (256,)),
        ("get_size", (True, 192)),
        ("get_size", (float("nan"), 192)),
        ("get_size", (float("inf"), 192)),
        ("get_size", (255, 192)),
        ("get_mediabox", (1, 0, 257, 192)),
        ("get_cropbox", (0, 0, 255, 192)),
        ("get_rotation", 90),
        ("get_rotation", True),
        ("get_rotation", 0.0),
    ],
)
def test_native_frame_rejects_before_text_or_rendering(
    runtime: _FakeRuntime, method: str, value: object
) -> None:
    page = runtime.pages[0]
    response: object = getattr(page.page, method)
    assert isinstance(response, Mock)
    response.return_value = value
    with pytest.raises(ValueError, match=ERROR):
        native.extract_native_document(SOURCE.read_bytes())
    page.page.get_textpage.assert_not_called()
    page.page.render.assert_not_called()
    _closed(runtime, ["page-1", "document"])


def test_noncallable_native_method_rejects_and_releases_acquired_handles(
    runtime: _FakeRuntime,
) -> None:
    runtime.pages[0].page.get_size = None
    with pytest.raises(ValueError, match=ERROR):
        native.extract_native_document(SOURCE.read_bytes())
    runtime.pages[0].page.render.assert_not_called()
    _closed(runtime, ["page-1", "document"])


@pytest.mark.parametrize("count", [-1, 9, True, 1.0])
def test_region_count_rejects_before_rectangle_queries_and_rendering(
    runtime: _FakeRuntime, count: object
) -> None:
    page = runtime.pages[0]
    page.text.count_rects.return_value = count
    with pytest.raises(ValueError, match=ERROR):
        native.extract_native_document(SOURCE.read_bytes())
    page.text.get_rect.assert_not_called()
    page.page.render.assert_not_called()
    _closed(runtime, ["text-1", "page-1", "document"])


@pytest.mark.parametrize(
    "box",
    [
        [5, 40, 130, 50],
        (5, 40, 130),
        (True, 40, 130, 50),
        ("5", 40, 130, 50),
        (-1, 40, 130, 50),
        (5, 40, 257, 50),
        (5, 40, 130, 193),
        (5, 40, 5, 50),
        (5, 50, 130, 40),
    ],
)
def test_invalid_native_region_rejects_before_bounded_text_or_rendering(
    runtime: _FakeRuntime, box: object
) -> None:
    page = runtime.pages[0]
    page.text.get_rect.side_effect = None
    page.text.get_rect.return_value = box
    with pytest.raises(ValueError, match=ERROR):
        native.extract_native_document(SOURCE.read_bytes())
    page.text.get_text_bounded.assert_called_once_with(errors="strict")
    page.page.render.assert_not_called()
    _closed(runtime, ["text-1", "page-1", "document"])


@pytest.mark.parametrize("region", [False, True])
@pytest.mark.parametrize("text", [None, 12, "é" * 8193])
def test_invalid_or_oversized_raw_text_releases_text_page_without_rendering(
    runtime: _FakeRuntime, region: bool, text: object
) -> None:
    page = runtime.pages[0]
    page.text.get_text_bounded.side_effect = [page.raw_text, text] if region else [text]
    with pytest.raises(ValueError, match=ERROR):
        native.extract_native_document(SOURCE.read_bytes())
    page.page.render.assert_not_called()
    _closed(runtime, ["text-1", "page-1", "document"])


def test_empty_native_page_is_returned_without_inventing_text_or_regions(
    runtime: _FakeRuntime,
) -> None:
    for page in runtime.pages:
        page.text.get_text_bounded.side_effect = None
        page.text.get_text_bounded.return_value = ""
        page.text.count_rects.return_value = 0
    raw, images = native.extract_native_document(SOURCE.read_bytes())
    observed = require_object(json.loads(raw), context="fake empty observation")
    pages = observed["pages"]
    assert is_array(pages)
    assert len(pages) == len(images) == 2
    for value, fake in zip(pages, runtime.pages, strict=True):
        page = require_object(value, context="fake empty page")
        assert page["raw_text"] == ""
        assert page["regions"] == []
        fake.text.get_rect.assert_not_called()


@pytest.mark.parametrize(
    ("dimension", "value"), [("width", True), ("height", 384.0), ("width", 513)]
)
def test_invalid_image_dimensions_reject_before_saving_and_close_all_acquired_resources(
    runtime: _FakeRuntime, dimension: str, value: object
) -> None:
    page = runtime.pages[0]
    setattr(page.image, dimension, value)
    with pytest.raises(ValueError, match=ERROR):
        native.extract_native_document(SOURCE.read_bytes())
    page.image.save.assert_not_called()
    _closed(runtime, ["text-1", "image-1", "bitmap-1", "page-1", "document"])


@pytest.mark.parametrize("size", [0, 262_145])
def test_empty_or_oversized_image_witness_rejects_and_closes_all_acquired_resources(
    runtime: _FakeRuntime, size: int
) -> None:
    def save(buffer: BytesIO, **options: str) -> None:
        assert options == {"format": "PNG"}
        buffer.write(b"x" * size)

    runtime.pages[0].image.save.side_effect = save
    with pytest.raises(ValueError, match=ERROR):
        native.extract_native_document(SOURCE.read_bytes())
    _closed(runtime, ["text-1", "image-1", "bitmap-1", "page-1", "document"])


@pytest.mark.parametrize(
    ("stage", "closed"),
    [
        ("import", []),
        ("document", []),
        ("page", ["document"]),
        ("text", ["page-1", "document"]),
        ("read", ["text-1", "page-1", "document"]),
        ("render", ["text-1", "page-1", "document"]),
        ("convert", ["text-1", "bitmap-1", "page-1", "document"]),
        ("save", ["text-1", "image-1", "bitmap-1", "page-1", "document"]),
        ("second-page", ["text-1", "image-1", "bitmap-1", "page-1", "document"]),
        (
            "metadata",
            [
                "text-1",
                "image-1",
                "bitmap-1",
                "page-1",
                "text-2",
                "image-2",
                "bitmap-2",
                "page-2",
                "document",
            ],
        ),
    ],
)
def test_runtime_failure_propagates_and_closes_only_acquired_resources(
    runtime: _FakeRuntime, stage: str, closed: list[str]
) -> None:
    page = runtime.pages[0]
    operations: dict[str, Mock] = {
        "import": runtime.importer,
        "document": runtime.module.PdfDocument,
        "page": runtime.document.__getitem__,
        "text": page.page.get_textpage,
        "read": page.text.get_text_bounded,
        "render": page.page.render,
        "convert": page.bitmap.to_pil,
        "save": page.image.save,
        "metadata": runtime.version,
    }
    failure = RuntimeError(f"fake failure at {stage}")
    if stage == "second-page":
        runtime.document.__getitem__.side_effect = [page.page, failure]
    else:
        operations[stage].side_effect = failure
    with pytest.raises(RuntimeError, match=f"^fake failure at {stage}$") as caught:
        native.extract_native_document(SOURCE.read_bytes())
    assert caught.value is failure
    _closed(runtime, closed)
