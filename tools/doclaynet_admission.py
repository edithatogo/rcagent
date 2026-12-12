"""Inspect a bounded DocLayNet layout view without decoding PDF/image content.

The selected Parquet reader supplies metadata, raw boxes/categories and byte
witnesses. Publisher origin/licence/split and actual image dimensions belong to
the separate acquisition receipt. PDF cells are not human transcription gold.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction
from hashlib import sha256
from typing import Literal, TypedDict

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

ERROR = "invalid DocLayNet development page"
MAX_PAYLOAD_BYTES = 16 * 1024**2
MAX_ANNOTATIONS = 4096
_HASH = re.compile(r"[0-9a-f]{64}")


class ExcludedAnnotation(TypedDict):
    annotation_index: int
    reason: str


class PageInspection(TypedDict):
    schema_version: Literal["doclaynet-page-inspection-1.0"]
    image_id: int
    publisher_page_no: int
    publisher_num_pages: int
    publisher_page_hash: str
    family_fingerprint: str
    document_category: str
    image_sha256: str
    image_bytes: int
    pdf_sha256: str
    pdf_bytes: int
    declared_image_width: int
    declared_image_height: int
    annotation_fingerprint: str
    annotation_count: int
    eligible_annotation_indices: list[int]
    excluded_annotations: list[ExcludedAnnotation]
    category_counts: dict[str, int]
    row_origin_verified: Literal[False]
    image_dimensions_verified: Literal[False]
    pdf_text_is_human_reference: Literal[False]
    temporal_labels_present: Literal[False]
    result_fingerprint: str


def _fields(value: object, keys: set[str]) -> JsonObject:
    kind = type(value)
    if kind is not dict:
        raise ValueError(ERROR)
    row = require_object(value, context="DocLayNet object")
    if any(type(key) is not str for key in row) or set(row) != keys:
        raise ValueError(ERROR)
    return row


def _text(value: object) -> str:
    if type(value) is not str or not value or len(value.encode("utf-8")) > 4096:
        raise ValueError(ERROR)
    return value


def _integer(value: object, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(ERROR)
    return value


def _number(value: object) -> float:
    kind = type(value)
    if (
        (kind is not int and kind is not float)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or abs(value) > 1_000_000
    ):
        raise ValueError(ERROR)
    return float(value)


def _rows(value: object, limit: int) -> list[object]:
    kind = type(value)
    if kind is not list or not is_array(value) or len(value) > limit:
        raise ValueError(ERROR)
    return value


def _bytes(value: object) -> bytes:
    if type(value) is not bytes or not 0 < len(value) <= MAX_PAYLOAD_BYTES:
        raise ValueError(ERROR)
    return value


def _geometry(value: object, width: int, height: int) -> str | None:
    box = _rows(value, 4)
    if len(box) != 4:
        raise ValueError(ERROR)
    x, y, extent_x, extent_y = [_number(item) for item in box]
    if extent_x <= 0 or extent_y <= 0:
        return "nonpositive_extent"
    if x < 0 or y < 0:
        return "negative_origin"
    if Fraction(x) + Fraction(extent_x) > width or Fraction(y) + Fraction(extent_y) > height:
        return "outside_declared_image"
    return None


def _inspect(value: object) -> PageInspection:
    row = _fields(value, {"metadata", "bboxes", "category_id", "image_bytes", "pdf_bytes"})
    metadata = _fields(
        row["metadata"],
        {
            "coco_height",
            "coco_width",
            "collection",
            "doc_category",
            "image_id",
            "num_pages",
            "original_filename",
            "original_height",
            "original_width",
            "page_hash",
            "page_no",
        },
    )
    width = _integer(metadata["coco_width"], 1, 1_000_000)
    height = _integer(metadata["coco_height"], 1, 1_000_000)
    if width != 1025 or height != 1025:
        raise ValueError(ERROR)
    for dimension in ("original_width", "original_height"):
        if _number(metadata[dimension]) <= 0:
            raise ValueError(ERROR)
    _text(metadata["collection"])
    family = _text(metadata["original_filename"])
    category = _text(metadata["doc_category"])
    if category not in {
        "financial_reports",
        "scientific_articles",
        "laws_and_regulations",
        "government_tenders",
        "manuals",
        "patents",
    }:
        raise ValueError(ERROR)
    publisher_hash = _text(metadata["page_hash"])
    if _HASH.fullmatch(publisher_hash) is None:
        raise ValueError(ERROR)
    page_count = _integer(metadata["num_pages"], 1, 1_000_000)
    page_number = _integer(metadata["page_no"], 0, page_count - 1)
    image_id = _integer(metadata["image_id"], 0, 10_000_000)
    image, pdf = _bytes(row["image_bytes"]), _bytes(row["pdf_bytes"])
    boxes, categories = (
        _rows(row["bboxes"], MAX_ANNOTATIONS),
        _rows(row["category_id"], MAX_ANNOTATIONS),
    )
    if len(boxes) != len(categories):
        raise ValueError(ERROR)
    eligible: list[int] = []
    excluded: list[ExcludedAnnotation] = []
    counts: dict[str, int] = {}
    for index, (box, raw_category) in enumerate(zip(boxes, categories, strict=True)):
        category_id = _integer(raw_category, 1, 11)
        key = str(category_id)
        counts[key] = counts.get(key, 0) + 1
        reason = _geometry(box, width, height)
        if reason is None:
            eligible.append(index)
        else:
            excluded.append({"annotation_index": index, "reason": reason})
    result: PageInspection = {
        "schema_version": "doclaynet-page-inspection-1.0",
        "image_id": image_id,
        "publisher_page_no": page_number,
        "publisher_num_pages": page_count,
        "publisher_page_hash": publisher_hash,
        "family_fingerprint": "sha256:" + sha256(family.encode("utf-8")).hexdigest(),
        "document_category": category,
        "image_sha256": sha256(image).hexdigest(),
        "image_bytes": len(image),
        "pdf_sha256": sha256(pdf).hexdigest(),
        "pdf_bytes": len(pdf),
        "declared_image_width": width,
        "declared_image_height": height,
        "annotation_fingerprint": fingerprint({"bboxes": boxes, "category_id": categories}),
        "annotation_count": len(boxes),
        "eligible_annotation_indices": eligible,
        "excluded_annotations": excluded,
        "category_counts": dict(sorted(counts.items())),
        "row_origin_verified": False,
        "image_dimensions_verified": False,
        "pdf_text_is_human_reference": False,
        "temporal_labels_present": False,
        "result_fingerprint": "",
    }
    result["result_fingerprint"] = fingerprint(
        {key: item for key, item in result.items() if key != "result_fingerprint"}
    )
    return result


def inspect_doclaynet_page(value: object) -> PageInspection:
    """Retain all layout denominators and raw-coordinate exclusions, without clipping.

    Publisher page IDs and actual payload digests remain separate. Original
    filenames define conservative grouping; repeated pages share that family.
    Human layout categories do not imply temporal, reading-order or text labels.
    """
    try:
        return _inspect(value)
    except (KeyError, ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(ERROR) from None
