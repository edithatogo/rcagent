"""Use invented pages to discriminate source identities and raw layout bounds."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools import doclaynet_admission as admission
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, require_object


def _page() -> JsonObject:
    return {
        "metadata": {
            "coco_height": 1025,
            "coco_width": 1025,
            "collection": "invented",
            "doc_category": "manuals",
            "image_id": 1,
            "num_pages": 2,
            "original_filename": "invented-manual.pdf",
            "original_height": 792.0,
            "original_width": 612.0,
            "page_hash": "a" * 64,
            "page_no": 0,
        },
        "bboxes": [[100.25, 200.5, 50.25, 20.0], [0, 0, 1025, 1025]],
        "category_id": [10, 8],
        "image_bytes": b"invented page bytes",
        "pdf_bytes": b"invented PDF bytes",
    }


def test_all_human_layout_denominators_and_byte_identities_are_preserved() -> None:
    page = _page()
    before = deepcopy(page)
    result = admission.inspect_doclaynet_page(page)
    assert result["annotation_count"] == 2
    assert result["eligible_annotation_indices"] == [0, 1]
    assert result["excluded_annotations"] == []
    assert result["category_counts"] == {"10": 1, "8": 1}
    assert result["image_sha256"] == sha256(b"invented page bytes").hexdigest()
    assert result["publisher_page_hash"] == "a" * 64
    assert result["publisher_page_hash"] != result["image_sha256"]
    assert result["pdf_text_is_human_reference"] is False
    assert result["temporal_labels_present"] is False
    assert result["image_dimensions_verified"] is False
    assert result["result_fingerprint"] == fingerprint(
        {k: v for k, v in result.items() if k != "result_fingerprint"}
    )
    assert page == before


@pytest.mark.parametrize(
    ("box", "reason"),
    [
        ([0, -0.4906348977078778, 5, 5], "negative_origin"),
        ([-1, 0, 5, 5], "negative_origin"),
        ([1000, 0, 30, 5], "outside_declared_image"),
        ([0, 1000, 5, 30], "outside_declared_image"),
        ([0, 0, 0, 5], "nonpositive_extent"),
        ([0, 0, 5, -1], "nonpositive_extent"),
    ],
)
def test_raw_coco_boxes_are_excluded_without_clipping(box: list[float], reason: str) -> None:
    page = _page()
    page["bboxes"] = [box, [0, 0, 5, 5]]
    before = deepcopy(page)
    result = admission.inspect_doclaynet_page(page)
    assert result["annotation_count"] == 2
    assert result["eligible_annotation_indices"] == [1]
    assert result["excluded_annotations"] == [{"annotation_index": 0, "reason": reason}]
    assert result["annotation_fingerprint"] == fingerprint(
        {"bboxes": page["bboxes"], "category_id": page["category_id"]}
    )
    assert page == before


def test_coco_extents_are_not_bottom_right_coordinates() -> None:
    page = _page()
    page["bboxes"] = [[900, 900, 100, 100]]
    page["category_id"] = [10]
    assert admission.inspect_doclaynet_page(page)["eligible_annotation_indices"] == [0]


@given(page_number=st.integers(0, 999), image_id=st.integers(0, 10_000_000))
def test_pages_and_renders_keep_the_parent_family(page_number: int, image_id: int) -> None:
    original = _page()
    result = admission.inspect_doclaynet_page(original)
    changed = deepcopy(original)
    metadata = require_object(changed["metadata"], context="test metadata")
    metadata.update(num_pages=1000, page_no=page_number, image_id=image_id)
    changed["image_bytes"] = b"another rendition"
    observed = admission.inspect_doclaynet_page(changed)
    assert observed["family_fingerprint"] == result["family_fingerprint"]
    assert observed["image_sha256"] != result["image_sha256"]


def test_empty_layout_is_counted_without_invented_labels() -> None:
    page = _page()
    page.update(bboxes=[], category_id=[])
    result = admission.inspect_doclaynet_page(page)
    assert result["annotation_count"] == 0
    assert result["eligible_annotation_indices"] == []


METADATA_MUTATIONS: list[tuple[str, object]] = [
    ("coco_height", 1024),
    ("coco_width", True),
    ("original_width", 0),
    ("original_height", float("nan")),
    ("num_pages", 0),
    ("page_no", -1),
    ("page_no", 2),
    ("image_id", True),
    ("doc_category", "clinical-record"),
    ("collection", ""),
    ("original_filename", ""),
    ("page_hash", "x" * 64),
]


@pytest.mark.parametrize(("key", "replacement"), METADATA_MUTATIONS)
def test_invalid_metadata_rejects(key: str, replacement: object) -> None:
    page = _page()
    require_object(page["metadata"], context="metadata")[key] = replacement
    with pytest.raises(ValueError, match=f"^{admission.ERROR}$"):
        admission.inspect_doclaynet_page(page)


ROW_MUTATIONS: list[tuple[str, object]] = [
    ("image_bytes", b""),
    ("pdf_bytes", "not bytes"),
    ("category_id", [0, 10]),
    ("category_id", [True, 10]),
    ("category_id", [10]),
    ("bboxes", [[0, 0, 1]]),
    ("bboxes", [[0, 0, 1, float("inf")], [0, 0, 1, 1]]),
    ("bboxes", [[0, 0, True, 1], [0, 0, 1, 1]]),
    ("bboxes", [[0, 0, "1", 1], [0, 0, 1, 1]]),
    ("bboxes", {}),
    ("extra", "unrepresented"),
]


@pytest.mark.parametrize(("key", "replacement"), ROW_MUTATIONS)
def test_invalid_row_shapes_reject(key: str, replacement: object) -> None:
    page = _page()
    page[key] = replacement
    with pytest.raises(ValueError, match=f"^{admission.ERROR}$"):
        admission.inspect_doclaynet_page(page)


def test_custom_numeric_type_cannot_replace_raw_geometry() -> None:
    calls: list[str] = []

    class AlteredType(type):
        def __eq__(cls, other: object) -> bool:
            calls.append("type-equality")
            return other is int

    class AlteredNumber(int, metaclass=AlteredType):
        __slots__ = ()

        def __float__(self) -> float:
            calls.append("float")
            return 0.0

        def __abs__(self) -> int:
            calls.append("abs")
            return 0

    page = _page()
    page["bboxes"] = [[AlteredNumber(-9999), 0, 5, 5], [0, 0, 5, 5]]
    with pytest.raises(ValueError, match=f"^{admission.ERROR}$"):
        admission.inspect_doclaynet_page(page)
    assert calls == []
