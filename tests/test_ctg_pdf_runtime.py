"""Exercise PDF runtime admission and cleanup using invented installed-package doubles.

The native interfaces are doubles, not actual PDFium execution or qualification.
Actual native rendering receipts are retained separately under evaluation/results.
"""

from __future__ import annotations

import base64
import importlib
import importlib.util
import platform
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from importlib.machinery import ModuleSpec
from importlib.metadata import Distribution
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest

from adapters.ctg_evidence import pdf_raster
from adapters.ctg_evidence._raster import open_png

FIXTURES = Path(__file__).parent / "fixtures/ctg_pdf"
PDF = (FIXTURES / "vector.pdf").read_bytes()
PNG = (FIXTURES / "vector-6.png").read_bytes()


@dataclass(frozen=True)
class InstalledPackage:
    name: str
    version: str
    metadata: Path
    modules: tuple[str, ...]

    def identity(self) -> tuple[str, str, str, int]:
        record = (self.metadata / "RECORD").read_text(encoding="utf-8")
        return self.name, self.version, sha256(record.encode()).hexdigest(), len(self.modules)


def make_package(root: Path, name: str, version: str, modules: tuple[str, ...]) -> InstalledPackage:
    info = root / f"{name}-{version}.dist-info"
    info.mkdir()
    (info / "METADATA").write_text(f"Name: {name}\nVersion: {version}\n", encoding="utf-8")
    rows: list[str] = []
    for module in modules:
        source = root / module / "__init__.py"
        source.parent.mkdir()
        source.write_bytes(b"# invented package payload\n")
        raw = source.read_bytes()
        encoded = base64.urlsafe_b64encode(sha256(raw).digest()).rstrip(b"=").decode("ascii")
        rows.append(f"{module}/__init__.py,sha256={encoded},{len(raw)}\n")
    rows.append(f"{info.name}/RECORD,,\n")
    (info / "RECORD").write_text("".join(rows), encoding="utf-8")
    return InstalledPackage(name, version, info, modules)


@pytest.fixture
def installed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[InstalledPackage, ...]:
    packages = (
        make_package(tmp_path, "pypdfium2", "5.8.0", ("pypdfium2", "pypdfium2_raw")),
        make_package(tmp_path, "Pillow", "12.3.0", ("PIL",)),
    )
    lookup = {pkg.name: pkg.metadata for pkg in packages}

    def fake_distribution(name: str) -> Distribution:
        return Distribution.at(lookup[name])

    def fake_spec(name: str) -> ModuleSpec:
        return ModuleSpec(name, None, origin=str(tmp_path / name / "__init__.py"))

    monkeypatch.setattr(platform, "system", lambda: "Linux")
    monkeypatch.setattr(platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(platform, "python_version", lambda: "3.13.5")
    monkeypatch.setattr(pdf_raster, "distribution", fake_distribution)
    monkeypatch.setattr(importlib.util, "find_spec", fake_spec)
    # Bind test-only invented RECORDs; the production profile constants are unchanged.
    monkeypatch.setattr(pdf_raster, "_RUNTIME", tuple(pkg.identity() for pkg in packages))
    return packages


@pytest.mark.parametrize(
    "fault",
    [
        "metadata_version",
        "missing_record",
        "changed_record",
        "payload_size",
        "payload_hash",
        "missing_payload",
        "hash_mode",
        "inventory_count",
        "missing_spec",
        "missing_origin",
        "wrong_origin",
    ],
)
def test_runtime_integrity_rejections_do_not_reach_native_renderer(
    installed: tuple[InstalledPackage, ...], fault: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    package = installed[0]
    root = package.metadata.parent
    record = package.metadata / "RECORD"
    payload = root / package.modules[0] / "__init__.py"
    if fault == "metadata_version":
        (package.metadata / "METADATA").write_text(
            "Name: pypdfium2\nVersion: 0.0.0\n", encoding="utf-8"
        )
    elif fault == "missing_record":
        record.unlink()
    elif fault == "changed_record":
        record.write_bytes(record.read_bytes() + b"\n")
    elif fault == "payload_size":
        payload.write_bytes(payload.read_bytes() + b"changed")
    elif fault == "payload_hash":
        payload.write_bytes(b"x" * len(payload.read_bytes()))
    elif fault == "missing_payload":
        payload.unlink()
    elif fault == "hash_mode":
        record.write_text(
            record.read_text(encoding="utf-8").replace("sha256=", "sha512="), encoding="utf-8"
        )
        monkeypatch.setattr(pdf_raster, "_RUNTIME", tuple(pkg.identity() for pkg in installed))
    elif fault == "inventory_count":
        name, version, identity, count = package.identity()
        monkeypatch.setattr(
            pdf_raster, "_RUNTIME", ((name, version, identity, count + 1), installed[1].identity())
        )
    elif fault == "missing_spec":
        monkeypatch.setattr(importlib.util, "find_spec", lambda _name: None)
    elif fault == "missing_origin":
        monkeypatch.setattr(importlib.util, "find_spec", lambda name: ModuleSpec(name, None))
    else:
        monkeypatch.setattr(
            importlib.util, "find_spec", lambda name: ModuleSpec(name, None, origin=str(root))
        )

    def forbidden(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("native rendering reached despite runtime mismatch")

    monkeypatch.setattr(pdf_raster, "_render", forbidden)
    result = pdf_raster.render_frozen_page(PDF)
    assert result.png is None
    assert result.receipt["status"] == "negative_evidence"
    assert result.receipt["reason"] == "runtime_unavailable_or_mismatch"


def test_runtime_metadata_type_error_is_negative_evidence(
    installed: tuple[InstalledPackage, ...], monkeypatch: pytest.MonkeyPatch
) -> None:
    assert installed

    def malformed(_name: str) -> Distribution:
        raise TypeError("invented malformed metadata inventory")

    monkeypatch.setattr(pdf_raster, "distribution", malformed)
    result = pdf_raster.render_frozen_page(PDF)
    assert result.png is None
    assert result.receipt["reason"] == "runtime_unavailable_or_mismatch"


@dataclass(frozen=True)
class NativeDouble:
    module: Mock
    document: Mock
    page: Mock
    bitmap: Mock
    image: Mock
    pixels: bytes
    closed: list[str]


@pytest.fixture
def native_double(
    installed: tuple[InstalledPackage, ...], monkeypatch: pytest.MonkeyPatch
) -> NativeDouble:
    assert len(installed) == 2
    decoded = open_png(PNG)
    try:
        pixels = decoded.tobytes()
    finally:
        decoded.close()

    def save(buffer: BytesIO, image_format: str, *, compress_level: int) -> None:
        assert image_format == "PNG"
        assert compress_level == 6
        buffer.write(PNG)

    image = Mock(mode="RGB", size=(120, 100), tobytes=Mock(return_value=pixels))
    image.save = Mock(side_effect=save)
    bitmap = Mock(to_pil=Mock(return_value=image))
    page = Mock(
        get_size=Mock(return_value=(120, 100)),
        get_mediabox=Mock(return_value=(0, 0, 120, 100)),
        get_cropbox=Mock(return_value=(0, 0, 120, 100)),
        get_rotation=Mock(return_value=0),
        render=Mock(return_value=bitmap),
    )
    document = Mock()
    document.__len__ = Mock(return_value=1)
    document.__getitem__ = Mock(return_value=page)
    module = Mock(PdfDocument=Mock(return_value=document), PDFIUM_INFO="149.0.7825.0")
    closed: list[str] = []
    for label, resource in (
        ("document", document),
        ("page", page),
        ("bitmap", bitmap),
        ("image", image),
    ):
        resource.close = Mock(side_effect=partial(closed.append, label))

    def fake_import(name: str) -> object:
        assert name == "pypdfium2"
        return module

    monkeypatch.setattr(importlib, "import_module", fake_import)
    return NativeDouble(module, document, page, bitmap, image, pixels, closed)


def test_valid_native_double_preserves_page_bytes_and_closes_resources(
    native_double: NativeDouble,
) -> None:
    result = pdf_raster.render_frozen_page(PDF)
    assert result.png == PNG
    assert result.receipt["status"] == "rendered_synthetic"
    assert result.receipt["execution_authenticated"] is False
    assert result.receipt["native_runtime_qualified"] is False
    pdf_raster.verify_page_binding(PDF, PNG, result.receipt)
    assert native_double.closed == ["image", "bitmap", "page", "document"]
    native_double.page.render.assert_called_once_with(
        scale=1, rotation=0, crop=(0, 0, 0, 0), may_draw_forms=False, draw_annots=False
    )


@pytest.mark.parametrize(
    ("fault", "closed"),
    [
        ("native_version", ()),
        ("document_interface", ()),
        ("page_count", ("document",)),
        ("page_geometry", ("page", "document")),
        ("media_box", ("page", "document")),
        ("crop_box", ("page", "document")),
        ("rotation", ("page", "document")),
        ("render_error", ("page", "document")),
        ("bitmap_error", ("bitmap", "page", "document")),
        ("image_mode", ("image", "bitmap", "page", "document")),
        ("image_size", ("image", "bitmap", "page", "document")),
        ("pixel_type", ("image", "bitmap", "page", "document")),
        ("pixel_count", ("image", "bitmap", "page", "document")),
        ("pixel_hash", ("image", "bitmap", "page", "document")),
        ("save_error", ("image", "bitmap", "page", "document")),
        ("encoded_hash", ("image", "bitmap", "page", "document")),
    ],
)
def test_native_double_failures_preserve_negative_receipt_and_cleanup(
    native_double: NativeDouble, fault: str, closed: tuple[str, ...]
) -> None:
    native = native_double

    def wrong_png(buffer: BytesIO, _format: str, *, compress_level: int) -> None:
        assert compress_level == 6
        buffer.write(PNG + b"changed")

    if fault == "native_version":
        native.module.PDFIUM_INFO = "unexpected"
    elif fault == "document_interface":
        native.module.PdfDocument = 7
    elif fault == "page_count":
        native.document.__len__ = Mock(return_value=2)
    elif fault == "page_geometry":
        native.page.get_size.return_value = (119, 100)
    elif fault == "media_box":
        native.page.get_mediabox.return_value = (1, 0, 120, 100)
    elif fault == "crop_box":
        native.page.get_cropbox.return_value = (0, 0, 119, 100)
    elif fault == "rotation":
        native.page.get_rotation.return_value = 90
    elif fault == "render_error":
        native.page.render.side_effect = ValueError("invented render failure")
    elif fault == "bitmap_error":
        native.bitmap.to_pil.side_effect = ValueError("invented bitmap failure")
    elif fault == "image_mode":
        native.image.mode = "RGBA"
    elif fault == "image_size":
        native.image.size = (120, 99)
    elif fault == "pixel_type":
        native.image.tobytes.return_value = bytearray(native.pixels)
    elif fault == "pixel_count":
        native.image.tobytes.return_value = native.pixels[:-1]
    elif fault == "pixel_hash":
        native.image.tobytes.return_value = bytes([native.pixels[0] ^ 1]) + native.pixels[1:]
    elif fault == "save_error":
        native.image.save.side_effect = OSError("invented encoder failure")
    else:
        native.image.save.side_effect = wrong_png
    result = pdf_raster.render_frozen_page(PDF)
    assert result.png is None
    assert result.receipt["page"] is None
    assert result.receipt["status"] == "negative_evidence"
    assert result.receipt["reason"] == "render_failed_or_identity_mismatch"
    assert tuple(native.closed) == closed
