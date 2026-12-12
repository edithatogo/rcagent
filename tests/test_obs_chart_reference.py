"""Original-grid measurements and explicitly mocked native-runtime contracts.

These tests do not execute the official PDF or qualify native rendering. Actual
unmodified-reference execution is recorded separately; no official art is a
fixture. Runtime mocks deliberately bypass source admission, which has its own
negative tests before any optional library can be loaded.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass, field, replace
from io import BytesIO
from pathlib import Path

import pytest

from adapters.obs_chart_evidence import sago_reference as reference
from adapters.obs_chart_evidence.layout_models import (
    ANCHOR_PROFILES,
    PAGE_SIZE_PT,
    PANEL_PROFILES,
    RASTER_SIZE_PX,
    SOURCE_BYTES,
    SOURCE_SHA256,
    Box,
    LayoutGuideMeasurement,
    ObsChartLayoutReceipt,
)
from adapters.obs_chart_evidence.sago_reference import (
    GrayRaster,
    ReferenceCapabilityError,
    ReferenceSourceError,
    ReferenceStructureError,
    inspect_sago_reference,
    measure_panel,
)
from tests.fixtures.synthetic_obs_reference import original_grid

VERSIONS = tuple(
    (key, "mock-contract")
    for key in ("python", "platform", "pypdfium2", "pdfium", "pillow", "opencv", "numpy")
)


def _raster() -> GrayRaster:
    grid = original_grid()
    return GrayRaster(grid.width, grid.height, grid.pixels)


def test_original_grids_measure_two_independent_column_counts() -> None:
    panels = [measure_panel(_raster(), profile) for profile in PANEL_PROFILES]
    assert [panel.column_count for panel in panels] == [21, 24]
    assert panels[0].column_boundaries_px[:3] == (348.0, 382.0, 416.0)
    assert panels[1].column_boundaries_px[:3] == (1338.0, 1372.0, 1407.0)
    assert len(panels[0].horizontal_guides) == 19
    assert len(panels[1].horizontal_guides) == 15
    assert 0.49 < panels[1].horizontal_guides[8].dark_fraction < 0.53
    assert panels[1].horizontal_guides[8].y_px == 774
    assert panels[0].to_dict()["column_count"] == 21


@pytest.mark.parametrize("target", [0, 1])
@pytest.mark.parametrize(
    ("variant", "message"),
    [
        ("missing", "unexpected number of column boundaries"),
        ("extra", "unexpected number of column boundaries"),
        ("displaced", "boundary is displaced"),
        ("thick", "smeared or unexpectedly thick"),
        ("missing-guide", "horizontal guide differs"),
    ],
)
def test_original_grid_changes_reject(target: int, variant: str, message: str) -> None:
    grid = original_grid(variant=variant, target=target)
    raster = GrayRaster(grid.width, grid.height, grid.pixels)
    with pytest.raises(ReferenceStructureError, match=message):
        measure_panel(raster, PANEL_PROFILES[target])


def test_intentional_dashed_guide_must_not_be_replaced_by_a_solid_line() -> None:
    grid = original_grid(variant="solid-dash", target=1)
    with pytest.raises(ReferenceStructureError, match="horizontal guide differs"):
        measure_panel(GrayRaster(grid.width, grid.height, grid.pixels), PANEL_PROFILES[1])


@pytest.mark.parametrize("shift", [-5, 5])
def test_shifted_grid_is_not_registered_by_count_alone(shift: int) -> None:
    grid = original_grid(shift_px=shift)
    with pytest.raises(ReferenceStructureError, match=r"column boundaries|boundary is displaced"):
        measure_panel(GrayRaster(grid.width, grid.height, grid.pixels), PANEL_PROFILES[0])


def test_threshold_boundary_is_explicit() -> None:
    light = original_grid(line_level=160)
    dark = original_grid(line_level=159)
    assert (
        measure_panel(
            GrayRaster(dark.width, dark.height, dark.pixels), PANEL_PROFILES[0]
        ).column_count
        == 21
    )
    with pytest.raises(ReferenceStructureError, match="unexpected number of column boundaries"):
        measure_panel(GrayRaster(light.width, light.height, light.pixels), PANEL_PROFILES[0])


@pytest.mark.parametrize("width", [0, 2267, 2269, 20_000])
def test_wrong_or_unbounded_raster_dimensions_reject(width: int) -> None:
    with pytest.raises(ReferenceStructureError, match="bounded grayscale"):
        GrayRaster(width, 1684, b"\xff")


def test_nonconcrete_raster_and_copied_profile_cannot_bypass_validation() -> None:
    class PretendRaster(GrayRaster):
        def __post_init__(self) -> None:
            pass

    with pytest.raises(ReferenceStructureError, match="concrete GrayRaster"):
        measure_panel(PretendRaster(1, 1, b"x"), PANEL_PROFILES[0])
    with pytest.raises(ReferenceStructureError, match="unsupported reference panel profile"):
        measure_panel(_raster(), replace(PANEL_PROFILES[0]))


@dataclass
class _State:
    raster: GrayRaster = field(default_factory=_raster)
    closed: list[str] = field(default_factory=list)
    fault: str = ""
    page_count: object = 2
    page_size: object = PAGE_SIZE_PT
    media_box: object = (0.0, 0.0, *PAGE_SIZE_PT)
    crop_box: object = (0.0, 0.0, *PAGE_SIZE_PT)
    rotation: object = 0
    raster_size: tuple[object, object] = RASTER_SIZE_PX
    pixel_result: object | None = None
    missing_anchor: str = ""
    anchor_shift: float = 0
    duplicate_anchor: bool = False
    search_span: object | None = None
    wrong_text: bool = False
    render_count: int = 0

    def fail(self, stage: str) -> None:
        if self.fault == stage:
            raise RuntimeError(f"mock {stage} fault")
        if self.fault == "render-signature" and stage == "render":
            raise TypeError("mock renderer rejects keyword arguments")


class _Search:
    def __init__(self, state: _State, indices: list[int]) -> None:
        self.state = state
        self.indices = indices
        self.cursor = 0

    def get_next(self) -> object:
        if self.state.search_span is not None:
            return self.state.search_span
        if self.cursor == len(self.indices):
            return None
        index = self.indices[self.cursor]
        self.cursor += 1
        return index * 128, len(ANCHOR_PROFILES[index].text)

    def close(self) -> None:
        self.state.closed.append("search")


class _TextPage:
    def __init__(self, state: _State, number: int) -> None:
        self.state = state
        self.number = number

    def search(self, text: str, *, match_case: bool) -> _Search:
        assert match_case is True
        self.state.fail("search")
        indices = [
            index
            for index, anchor in enumerate(ANCHOR_PROFILES)
            if anchor.physical_page == self.number
            and anchor.text == text
            and anchor.anchor_id != self.state.missing_anchor
        ]
        if self.state.duplicate_anchor:
            indices *= 2
        return _Search(self.state, indices)

    def get_charbox(self, index: int) -> Box:
        self.state.fail("charbox")
        left, top, right, bottom = ANCHOR_PROFILES[index // 128].expected_box_pt
        return (
            left + self.state.anchor_shift,
            PAGE_SIZE_PT[1] - bottom,
            right + self.state.anchor_shift,
            PAGE_SIZE_PT[1] - top,
        )

    def get_text_range(self, index: int, count: int, *, errors: str) -> str:
        assert errors == "strict"
        expected = ANCHOR_PROFILES[index // 128].text
        assert count == len(expected)
        return "changed" if self.state.wrong_text else expected

    def close(self) -> None:
        self.state.closed.append("textpage")


class _Image:
    def __init__(self, state: _State, *, gray: bool = False) -> None:
        self.state = state
        self.gray = gray
        self.width: object = state.raster_size[0]
        self.height: object = state.raster_size[1]

    def convert(self, mode: str) -> _Image:
        assert mode == "L"
        self.state.fail("convert")
        return _Image(self.state, gray=True)

    def tobytes(self) -> object:
        self.state.fail("pixels")
        return (
            self.state.raster.pixels if self.state.pixel_result is None else self.state.pixel_result
        )

    def close(self) -> None:
        self.state.closed.append("gray" if self.gray else "image")


class _Bitmap:
    def __init__(self, state: _State) -> None:
        self.state = state

    def to_pil(self) -> _Image:
        self.state.fail("to-pil")
        return _Image(self.state)

    def close(self) -> None:
        self.state.closed.append("bitmap")


class _Page:
    def __init__(self, state: _State, number: int) -> None:
        self.state = state
        self.number = number

    def get_size(self) -> object:
        return self.state.page_size

    def get_mediabox(self, *, fallback_ok: bool) -> object:
        assert fallback_ok is False
        return self.state.media_box

    def get_cropbox(self, *, fallback_ok: bool) -> object:
        assert fallback_ok is False
        return self.state.crop_box

    def get_rotation(self) -> object:
        return self.state.rotation

    def get_textpage(self) -> _TextPage:
        self.state.fail("textpage")
        return _TextPage(self.state, self.number)

    def render(
        self,
        *,
        scale: int,
        rotation: int,
        crop: tuple[int, int, int, int],
        may_draw_forms: bool,
        draw_annots: bool,
    ) -> _Bitmap:
        assert (scale, rotation, crop, may_draw_forms, draw_annots) == (
            2,
            0,
            (0, 0, 0, 0),
            False,
            False,
        )
        self.state.render_count += 1
        self.state.fail("render")
        return _Bitmap(self.state)

    def close(self) -> None:
        self.state.closed.append(f"page-{self.number}")


class _Document:
    def __init__(self, state: _State) -> None:
        self.state = state

    def __len__(self) -> object:
        return self.state.page_count

    def __getitem__(self, index: int) -> _Page:
        return _Page(self.state, index + 1)

    def close(self) -> None:
        self.state.closed.append("document")


class _Runtime:
    def __init__(self, state: _State) -> None:
        self.state = state

    def __getattr__(self, name: str) -> object:
        if name == "PdfDocument":
            return self.pdf_document
        raise AttributeError(name)

    def pdf_document(self, raw: bytes) -> _Document:
        assert raw == b"explicit-mock-contract-not-a-pdf"
        self.state.fail("document")
        return _Document(self.state)


def _mock_runtime(monkeypatch: pytest.MonkeyPatch, state: _State) -> None:
    def read_contract(_path: object, _selected: bool) -> bytes:
        return b"explicit-mock-contract-not-a-pdf"

    def runtime_contract() -> tuple[object, tuple[tuple[str, str], ...]]:
        return _Runtime(state), VERSIONS

    monkeypatch.setattr(reference, "_read_reference", read_contract)
    monkeypatch.setattr(reference, "_load_runtime", runtime_contract)


def test_mock_runtime_contract_measures_grids_and_closes_every_handle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state = _State()
    _mock_runtime(monkeypatch, state)
    receipt = inspect_sago_reference(Path("mock-only"), public_reference=True)
    assert receipt.source_sha256 == SOURCE_SHA256
    assert [panel.column_count for panel in receipt.panels] == [21, 24]
    assert receipt.pages[0].raster_size_px == (2268, 1684)
    assert receipt.pages[1].raster_size_px is None
    assert receipt.panel_clocks == "independent"
    assert receipt.timezone is None
    assert receipt.clinical_input_admitted is receipt.observation_extraction_available is False
    assert state.render_count == 1
    assert state.closed.count("search") == 8
    assert state.closed.count("textpage") == 2
    assert state.closed[-3:] == ["textpage", "page-2", "document"]
    for resource in ("gray", "image", "bitmap", "page-1", "page-2", "document"):
        assert state.closed.count(resource) == 1
    assert json.loads(receipt.to_json()) == receipt.to_dict()
    assert "pixels" not in receipt.to_json()
    assert "mock-only" not in receipt.to_json()


@pytest.mark.parametrize(
    ("fault", "expected"),
    [
        ("document", []),
        ("textpage", ["page-1", "document"]),
        ("search", ["textpage", "page-1", "document"]),
        ("charbox", ["search", "textpage", "page-1", "document"]),
        ("render", ["page-1", "document"]),
        ("render-signature", ["page-1", "document"]),
        ("to-pil", ["bitmap", "page-1", "document"]),
        ("convert", ["image", "bitmap", "page-1", "document"]),
        ("pixels", ["gray", "image", "bitmap", "page-1", "document"]),
    ],
)
def test_mock_runtime_faults_close_acquired_resources(
    monkeypatch: pytest.MonkeyPatch, fault: str, expected: list[str]
) -> None:
    state = _State(fault=fault)
    _mock_runtime(monkeypatch, state)
    with pytest.raises(ReferenceCapabilityError, match="runtime is unavailable or failed"):
        inspect_sago_reference(Path("mock-only"), public_reference=True)
    assert state.closed[-len(expected) :] == expected if expected else not state.closed


@pytest.mark.parametrize(
    ("field_name", "value", "message"),
    [
        ("page_count", 1, "two physical pages"),
        ("page_count", True, "native reference integer"),
        ("page_count", 1000, "native reference integer"),
        ("page_size", (100, 100), "page frame differs"),
        ("page_size", (1133.86,), "requires width and height"),
        ("page_size", (float("inf"), 841.89), "coordinate must be finite"),
        ("page_size", (10**400, 841.89), "coordinate must be finite"),
        ("rotation", 90, "layout integer"),
        ("crop_box", (1, 0, *PAGE_SIZE_PT), "page frame differs"),
        ("media_box", (0, 0, 100, 100), "page frame differs"),
        ("media_box", (0, 0, 100), "four coordinates"),
        ("raster_size", (50000, 1684), "native reference integer"),
        ("raster_size", (2267, 1684), "dimensions differ"),
        ("pixel_result", b"x", "bounded grayscale"),
        ("pixel_result", "not bytes", "pixels must be bytes"),
        ("search_span", (True, 2), "native reference integer"),
        ("search_span", (0,), "invalid span"),
    ],
)
def test_mock_malformed_runtime_outputs_fail_closed(
    monkeypatch: pytest.MonkeyPatch, field_name: str, value: object, message: str
) -> None:
    state = _State()
    setattr(state, field_name, value)
    _mock_runtime(monkeypatch, state)
    with pytest.raises(ReferenceStructureError, match=message):
        inspect_sago_reference(Path("mock-only"), public_reference=True)
    assert state.closed[-1] == "document"
    if field_name in {"page_size", "rotation", "crop_box", "media_box"}:
        assert state.render_count == 0


@pytest.mark.parametrize(
    "change", ["missing", "displaced", "duplicate", "wrong-text", "search-budget"]
)
def test_mock_anchor_errors_reject_and_close_search(
    monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    state = _State()
    if change == "missing":
        state.missing_anchor = "title-left"
    elif change == "displaced":
        state.anchor_shift = 4
    elif change == "duplicate":
        state.duplicate_anchor = True
    elif change == "wrong-text":
        state.wrong_text = True
    else:
        state.search_span = (0, len(ANCHOR_PROFILES[0].text))
    _mock_runtime(monkeypatch, state)
    with pytest.raises(ReferenceStructureError, match="anchor"):
        inspect_sago_reference(Path("mock-only"), public_reference=True)
    assert state.closed[-4:] == ["search", "textpage", "page-1", "document"]
    assert state.render_count == 0


@pytest.mark.parametrize("kind", ["unknown-hash", "oversized", "empty", "missing", "directory"])
def test_source_rejection_precedes_optional_import(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, kind: str
) -> None:
    path = tmp_path / "source.pdf"
    if kind == "unknown-hash":
        path.write_bytes(b"x" * SOURCE_BYTES)
    elif kind == "oversized":
        path.write_bytes(b"x" * (SOURCE_BYTES + 1))
    elif kind == "empty":
        path.touch()
    elif kind == "directory":
        path.mkdir()

    def forbidden_runtime() -> object:
        pytest.fail("source rejection must happen before optional imports or parser construction")

    monkeypatch.setattr(reference, "_load_runtime", forbidden_runtime)
    with pytest.raises(ReferenceSourceError, match="public reference"):
        inspect_sago_reference(path, public_reference=True)


def test_explicit_selection_is_required_before_access(tmp_path: Path) -> None:
    with pytest.raises(ReferenceSourceError, match="explicit public-reference"):
        inspect_sago_reference(tmp_path / "missing.pdf")


def test_symlink_is_not_admitted(tmp_path: Path) -> None:
    path = tmp_path / "reference.pdf"
    target = tmp_path / "target"
    target.write_bytes(b"x" * SOURCE_BYTES)
    try:
        path.symlink_to(target)
    except OSError:
        pytest.skip("symlink creation is unavailable on this platform")
    with pytest.raises(ReferenceSourceError, match="not a symlink"):
        inspect_sago_reference(path, public_reference=True)


@pytest.mark.skipif(os.name == "nt", reason="FIFO admission is Unix-specific")
def test_fifo_is_rejected_without_waiting_for_writer(tmp_path: Path) -> None:
    # The decorator controls execution; the explicit branch also narrows the
    # platform API for static checkers that do not interpret pytest markers.
    if sys.platform == "win32":
        pytest.skip("FIFO admission is Unix-specific")
    path = tmp_path / "fifo"
    os.mkfifo(path)
    with pytest.raises(ReferenceSourceError, match="size or file type"):
        inspect_sago_reference(path, public_reference=True)


@pytest.fixture
def mocked_receipt(monkeypatch: pytest.MonkeyPatch) -> ObsChartLayoutReceipt:
    state = _State()
    _mock_runtime(monkeypatch, state)
    return inspect_sago_reference(Path("mock-only"), public_reference=True)


@pytest.mark.parametrize(
    ("field_name", "value"),
    [
        ("status", "clinical_ready"),
        ("clinical_input_admitted", True),
        ("observation_extraction_available", True),
        ("timezone", "Australia/Sydney"),
        ("panel_clocks", "joined"),
        ("source_sha256", "0" * 64),
        ("configuration_sha256", "0" * 64),
        ("source_bytes", True),
        ("runtime_versions", (("python", "mock"),)),
        ("implementation_sha256", (("wrong.py", "0" * 64),)),
        ("pages", ()),
        ("panels", ()),
        ("anchors", ()),
    ],
)
def test_export_revalidates_fixed_receipt_claims(
    mocked_receipt: ObsChartLayoutReceipt, field_name: str, value: object
) -> None:
    object.__setattr__(mocked_receipt, field_name, value)
    with pytest.raises(ValueError, match="reference"):
        mocked_receipt.to_dict()
    with pytest.raises(ValueError, match="reference"):
        mocked_receipt.to_json()


@pytest.mark.parametrize(
    "mutation", ["grid", "guide", "anchor", "page", "panel-order", "anchor-order", "page-order"]
)
def test_export_revalidates_nested_measurements(
    mocked_receipt: ObsChartLayoutReceipt, mutation: str
) -> None:
    if mutation == "grid":
        object.__setattr__(
            mocked_receipt.panels[0],
            "column_boundaries_px",
            tuple(x + 5 for x in mocked_receipt.panels[0].column_boundaries_px),
        )
    elif mutation == "guide":
        object.__setattr__(mocked_receipt.panels[1].horizontal_guides[8], "dark_fraction", 1.0)
    elif mutation == "anchor":
        object.__setattr__(mocked_receipt.anchors[0], "bounds_pt", (1, 2, 3, 4))
    elif mutation == "page":
        object.__setattr__(mocked_receipt.pages[0], "raster_size_px", None)
    elif mutation == "panel-order":
        object.__setattr__(mocked_receipt, "panels", tuple(reversed(mocked_receipt.panels)))
    elif mutation == "anchor-order":
        object.__setattr__(mocked_receipt, "anchors", tuple(reversed(mocked_receipt.anchors)))
    else:
        object.__setattr__(mocked_receipt, "pages", tuple(reversed(mocked_receipt.pages)))
    with pytest.raises(ValueError, match=r"reference|observation page"):
        mocked_receipt.to_json()


def test_pure_models_and_source_gate_import_without_optional_libraries() -> None:
    code = (
        "import sys; import adapters.obs_chart_evidence.layout_models; "
        "import adapters.obs_chart_evidence.sago_reference; "
        "assert not {'cv2', 'numpy', 'pypdfium2', 'PIL'} & sys.modules.keys()"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False, timeout=10
    )
    assert completed.returncode == 0, completed.stderr


class _DigestSubclass(str):
    __slots__ = ()


@pytest.mark.parametrize(
    "identities",
    [
        (("layout_models.py", "a" * 64), ("layout_models.py", "b" * 64)),
        (("other.py", "a" * 64), ("sago_reference.py", "b" * 64)),
        (("layout_models.py", "A" * 64), ("sago_reference.py", "b" * 64)),
        (("layout_models.py", "a" * 63), ("sago_reference.py", "b" * 64)),
        (("layout_models.py", _DigestSubclass("a" * 64)), ("sago_reference.py", "b" * 64)),
        ((_DigestSubclass("layout_models.py"), "a" * 64), ("sago_reference.py", "b" * 64)),
        (("layout_models.py", True), ("sago_reference.py", "b" * 64)),
        (["layout_models.py", "a" * 64], ("sago_reference.py", "b" * 64)),
        (("layout_models.py",), ("sago_reference.py", "b" * 64)),
    ],
)
def test_implementation_identity_names_and_digests_are_strict(
    mocked_receipt: ObsChartLayoutReceipt, identities: object
) -> None:
    object.__setattr__(mocked_receipt, "implementation_sha256", identities)
    with pytest.raises(ValueError, match="reference implementation identity"):
        mocked_receipt.to_json()


def test_export_calls_concrete_validator_even_on_subclasses(
    mocked_receipt: ObsChartLayoutReceipt,
) -> None:
    class ReceiptSubclass(ObsChartLayoutReceipt):
        def __post_init__(self) -> None:
            pass

    class GuideSubclass(LayoutGuideMeasurement):
        def __post_init__(self) -> None:
            pass

    subclass = ReceiptSubclass(
        mocked_receipt.runtime_versions,
        mocked_receipt.implementation_sha256,
        mocked_receipt.pages,
        mocked_receipt.panels,
        mocked_receipt.anchors,
    )
    object.__setattr__(subclass, "clinical_input_admitted", True)
    with pytest.raises(ValueError, match="concrete ObsChartLayoutReceipt"):
        subclass.to_dict()
    with pytest.raises(ValueError, match="concrete ObsChartLayoutReceipt"):
        subclass.to_json()
    with pytest.raises(ValueError, match="concrete LayoutGuideMeasurement"):
        GuideSubclass(1, 10, 0.5).to_dict()


def test_bounded_read_rejects_growth_after_stat_and_closes_descriptor(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / "source.pdf"
    path.write_bytes(b"x" * SOURCE_BYTES)
    limits: list[int | None] = []
    descriptors: list[int] = []

    class GrowingStream(BytesIO):
        def read(self, size: int | None = -1, /) -> bytes:
            limits.append(size)
            return super().read(size)

    def replaced_fdopen(descriptor: int, mode: str, *, closefd: bool) -> GrowingStream:
        assert mode == "rb"
        assert closefd is False
        descriptors.append(descriptor)
        return GrowingStream(b"x" * (SOURCE_BYTES + 2))

    monkeypatch.setattr(reference.os, "fdopen", replaced_fdopen)
    with pytest.raises(ReferenceSourceError, match="SHA-256 differs"):
        inspect_sago_reference(path, public_reference=True)
    assert limits == [SOURCE_BYTES + 1]
    assert len(descriptors) == 1
    with pytest.raises(OSError):
        os.fstat(descriptors[0])


@pytest.mark.parametrize("failure", ["missing-import", "noncallable"])
def test_mock_missing_or_incompatible_runtime_is_controlled(
    monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    state = _State()
    _mock_runtime(monkeypatch, state)

    class NotCallable:
        def __getattr__(self, _name: str) -> object:
            return "not a native constructor"

    def broken_runtime() -> tuple[object, tuple[tuple[str, str], ...]]:
        if failure == "missing-import":
            raise ModuleNotFoundError("mock missing pypdfium2")
        return NotCallable(), VERSIONS

    monkeypatch.setattr(reference, "_load_runtime", broken_runtime)
    with pytest.raises(ReferenceCapabilityError, match="runtime is unavailable or failed"):
        inspect_sago_reference(Path("mock-only"), public_reference=True)
    assert not state.closed


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), 10**400])
def test_guide_fraction_numeric_failures_are_controlled(value: float) -> None:
    with pytest.raises(ValueError, match="layout coordinate must be a finite number"):
        LayoutGuideMeasurement(0, 10, value)
