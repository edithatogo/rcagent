"""Tests for the replay-verified DocLayNet cross-partition split auditor (DE04/#226)."""

from __future__ import annotations

from copy import deepcopy

import pytest

from tools import doclaynet_admission as admission
from tools import doclaynet_split_audit as audit
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject


def _page(
    *,
    image_id: int,
    filename: str,
    page_no: int = 0,
    num_pages: int = 2,
    category: str = "manuals",
    page_hash_char: str = "a",
    image_bytes: bytes | None = None,
    pdf_bytes: bytes | None = None,
    bboxes: list[list[float]] | None = None,
    category_id: list[int] | None = None,
) -> admission.PageInspection:
    raw: JsonObject = {
        "metadata": {
            "coco_height": 1025,
            "coco_width": 1025,
            "collection": "invented",
            "doc_category": category,
            "image_id": image_id,
            "num_pages": num_pages,
            "original_filename": filename,
            "original_height": 792.0,
            "original_width": 612.0,
            "page_hash": page_hash_char * 64,
            "page_no": page_no,
        },
        "bboxes": [[10.0, 20.0, 30.0, 40.0]] if bboxes is None else bboxes,
        "category_id": [10] if category_id is None else category_id,
        "image_bytes": f"img-{image_id}".encode() if image_bytes is None else image_bytes,
        "pdf_bytes": f"pdf-{filename}".encode() if pdf_bytes is None else pdf_bytes,
    }
    return admission.inspect_doclaynet_page(raw)


def _tamper_and_resign(
    page: admission.PageInspection,
    updates: dict[str, object],
) -> dict[str, object]:
    raw: dict[str, object] = deepcopy(dict(page))
    raw.update(updates)
    raw["result_fingerprint"] = fingerprint(
        {k: v for k, v in raw.items() if k != "result_fingerprint"}
    )
    return raw


def test_clean_splits_allow_same_family_within_partition_and_preserve_denominators() -> None:
    train_p0 = _page(
        image_id=1,
        filename="train-doc.pdf",
        page_no=0,
        category="patents",
        page_hash_char="a",
        bboxes=[[0.0, 0.0, 10.0, 10.0], [-1.0, 0.0, 10.0, 10.0]],
        category_id=[10, 8],
    )
    train_p1 = _page(
        image_id=2,
        filename="train-doc.pdf",
        page_no=1,
        category="patents",
        page_hash_char="b",
        bboxes=[[5.0, 5.0, 0.0, 10.0]],
        category_id=[10],
    )
    val_p0 = _page(
        image_id=3,
        filename="val-doc.pdf",
        page_no=0,
        num_pages=1,
        category="manuals",
        page_hash_char="c",
        bboxes=[[5.0, 5.0, 1025.0, 10.0]],
        category_id=[3],
    )
    splits: dict[str, list[admission.PageInspection]] = {
        "train": [train_p0, train_p1],
        "val": [val_p0],
    }
    before = deepcopy(splits)

    result = audit.audit_doclaynet_splits(splits)

    assert splits == before
    assert result["schema_version"] == "doclaynet-split-audit-1.0"
    assert result["split_clean"] is True
    assert result["partition_count"] == 2
    assert result["total_page_count"] == 3
    assert result["total_distinct_family_count"] == 2
    assert result["total_annotation_count"] == 4
    assert result["total_eligible_annotation_count"] == 1
    assert result["total_excluded_annotation_count"] == 3
    assert result["overlapping_families"] == {}
    assert result["overlapping_image_ids"] == {}
    assert result["overlapping_publisher_page_hashes"] == {}
    assert result["overlapping_image_sha256s"] == {}
    assert result["overlapping_pdf_sha256s"] == {}
    assert result["partitions"]["train"] == {
        "page_count": 2,
        "distinct_family_count": 1,
        "annotation_count": 3,
        "eligible_annotation_count": 1,
        "excluded_annotation_count": 2,
        "excluded_reason_counts": {"negative_origin": 1, "nonpositive_extent": 1},
        "document_category_counts": {"patents": 2},
        "category_counts": {"10": 2, "8": 1},
    }
    assert result["partitions"]["val"] == {
        "page_count": 1,
        "distinct_family_count": 1,
        "annotation_count": 1,
        "eligible_annotation_count": 0,
        "excluded_annotation_count": 1,
        "excluded_reason_counts": {"outside_declared_image": 1},
        "document_category_counts": {"manuals": 1},
        "category_counts": {"3": 1},
    }
    assert result["row_origin_verified"] is False
    assert result["image_dimensions_verified"] is False
    assert result["pdf_text_is_human_reference"] is False
    assert result["temporal_labels_present"] is False
    assert result["pretrained_overlap_audited"] is False
    assert result["result_fingerprint"] == fingerprint(
        {k: v for k, v in result.items() if k != "result_fingerprint"}
    )


def test_cross_partition_overlaps_are_all_detected_without_dropping_pages() -> None:
    p_train = _page(
        image_id=10,
        filename="shared.pdf",
        page_hash_char="f",
        image_bytes=b"same-img",
        pdf_bytes=b"same-pdf",
    )
    p_val_family = _page(
        image_id=11,
        filename="shared.pdf",
        page_hash_char="1",
        image_bytes=b"other-img-1",
        pdf_bytes=b"other-pdf-1",
    )
    p_test_dupes = _page(
        image_id=10,
        filename="other.pdf",
        page_hash_char="f",
        image_bytes=b"same-img",
        pdf_bytes=b"same-pdf",
    )

    result = audit.audit_doclaynet_splits(
        {
            "train": [p_train],
            "val": [p_val_family],
            "test": [p_test_dupes],
        }
    )

    assert result["split_clean"] is False
    assert result["total_page_count"] == 3
    assert result["total_distinct_family_count"] == 2
    assert result["overlapping_families"] == {
        p_train["family_fingerprint"]: ["train", "val"],
    }
    assert result["overlapping_image_ids"] == {"10": ["test", "train"]}
    assert result["overlapping_publisher_page_hashes"] == {"f" * 64: ["test", "train"]}
    assert result["overlapping_image_sha256s"] == {p_train["image_sha256"]: ["test", "train"]}
    assert result["overlapping_pdf_sha256s"] == {p_train["pdf_sha256"]: ["test", "train"]}


def test_audit_fingerprint_is_permutation_invariant() -> None:
    a = _page(image_id=1, filename="a.pdf", page_hash_char="1")
    b = _page(image_id=2, filename="b.pdf", page_hash_char="2")
    c = _page(image_id=3, filename="c.pdf", page_hash_char="3")

    first = audit.audit_doclaynet_splits({"train": [a, b], "val": [c]})
    second = audit.audit_doclaynet_splits({"val": [c], "train": [b, a]})

    assert first == second


def test_rejects_duplicate_image_id_within_same_partition() -> None:
    p1 = _page(image_id=7, filename="a.pdf", page_hash_char="1")
    p2 = _page(image_id=7, filename="b.pdf", page_hash_char="2")

    with pytest.raises(ValueError, match="invalid DocLayNet split audit input"):
        audit.audit_doclaynet_splits({"train": [p1, p2]})


@pytest.mark.parametrize(
    "bad_input",
    [
        {},
        [],
        {"": [_page(image_id=1, filename="a.pdf")]},
        {" train": [_page(image_id=1, filename="a.pdf")]},
        {"train": []},
        {"train": "not-a-list"},
        {1: [_page(image_id=1, filename="a.pdf")]},
    ],
)
def test_rejects_malformed_partition_containers(bad_input: object) -> None:
    with pytest.raises(ValueError, match="invalid DocLayNet split audit input"):
        audit.audit_doclaynet_splits(bad_input)


def test_rejects_tampered_fingerprint() -> None:
    tampered = dict(_page(image_id=1, filename="a.pdf"))
    tampered["image_id"] = 999

    with pytest.raises(ValueError, match="invalid DocLayNet split audit input"):
        audit.audit_doclaynet_splits({"train": [tampered]})


@pytest.mark.parametrize(
    "updates",
    [
        {"schema_version": "doclaynet-page-inspection-2.0"},
        {"row_origin_verified": True},
        {"image_dimensions_verified": True},
        {"pdf_text_is_human_reference": True},
        {"temporal_labels_present": True},
        {"document_category": "unknown_category"},
        {"publisher_page_hash": "not-a-hash"},
        {"family_fingerprint": "md5:" + "a" * 32},
        {"declared_image_width": 512},
        {"publisher_page_no": 2},
        {"eligible_annotation_indices": [0, 0]},
        {"category_counts": {"10": 2}},
        {"category_counts": {"99": 1}},
        {"excluded_annotations": [{"annotation_index": 0, "reason": "bad_reason"}]},
    ],
)
def test_rejects_invalid_resigned_receipts(updates: dict[str, object]) -> None:
    bad = _tamper_and_resign(_page(image_id=1, filename="a.pdf"), updates)

    with pytest.raises(ValueError, match="invalid DocLayNet split audit input"):
        audit.audit_doclaynet_splits({"train": [bad]})
