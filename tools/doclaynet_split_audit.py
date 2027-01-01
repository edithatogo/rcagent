"""Replay-verified cross-partition split and overlap auditor for DocLayNet (DE04/#226).

Kept separate from ``tools/doclaynet_admission.py`` so frozen 2026-12-13
development-shard receipts keep their exact verified input hash intact.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Literal, TypedDict

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, is_object

_ERROR = "invalid DocLayNet split audit input"
_MAX_PAYLOAD_BYTES = 16 * 1024**2
_MAX_ANNOTATIONS = 4096
_HEX64 = re.compile(r"[0-9a-f]{64}")
_SHA256_FP = re.compile(r"sha256:[0-9a-f]{64}")
_DOC_CATEGORIES = frozenset(
    {
        "financial_reports",
        "scientific_articles",
        "laws_and_regulations",
        "government_tenders",
        "manuals",
        "patents",
    }
)
_CATEGORY_IDS = frozenset(str(i) for i in range(1, 12))
_EXCLUSION_REASONS = frozenset({"nonpositive_extent", "negative_origin", "outside_declared_image"})
_FALSE_FLAGS = (
    "row_origin_verified",
    "image_dimensions_verified",
    "pdf_text_is_human_reference",
    "temporal_labels_present",
)
_RECEIPT_KEYS = frozenset(
    {
        "schema_version",
        "image_id",
        "publisher_page_no",
        "publisher_num_pages",
        "publisher_page_hash",
        "family_fingerprint",
        "document_category",
        "image_sha256",
        "image_bytes",
        "pdf_sha256",
        "pdf_bytes",
        "declared_image_width",
        "declared_image_height",
        "annotation_fingerprint",
        "annotation_count",
        "eligible_annotation_indices",
        "excluded_annotations",
        "category_counts",
        *_FALSE_FLAGS,
        "result_fingerprint",
    }
)


class PartitionSummary(TypedDict):
    page_count: int
    distinct_family_count: int
    annotation_count: int
    eligible_annotation_count: int
    excluded_annotation_count: int
    excluded_reason_counts: dict[str, int]
    document_category_counts: dict[str, int]
    category_counts: dict[str, int]


class SplitAudit(TypedDict):
    schema_version: Literal["doclaynet-split-audit-1.0"]
    partition_count: int
    total_page_count: int
    total_distinct_family_count: int
    total_annotation_count: int
    total_eligible_annotation_count: int
    total_excluded_annotation_count: int
    split_clean: bool
    overlapping_families: dict[str, list[str]]
    overlapping_image_ids: dict[str, list[str]]
    overlapping_publisher_page_hashes: dict[str, list[str]]
    overlapping_image_sha256s: dict[str, list[str]]
    overlapping_pdf_sha256s: dict[str, list[str]]
    partitions: dict[str, PartitionSummary]
    row_origin_verified: Literal[False]
    image_dimensions_verified: Literal[False]
    pdf_text_is_human_reference: Literal[False]
    temporal_labels_present: Literal[False]
    pretrained_overlap_audited: Literal[False]
    result_fingerprint: str


def _fields(value: object, keys: frozenset[str]) -> JsonObject:
    if not is_object(value) or type(value) is not dict:
        raise ValueError(_ERROR)
    if any(type(key) is not str for key in value) or frozenset(value) != keys:
        raise ValueError(_ERROR)
    return value


def _nonempty_str(value: object) -> str:
    if type(value) is not str or not value or value != value.strip():
        raise ValueError(_ERROR)
    return value


def _int_range(value: object, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(_ERROR)
    return value


def _match(value: object, pattern: re.Pattern[str]) -> str:
    if type(value) is not str or pattern.fullmatch(value) is None:
        raise ValueError(_ERROR)
    return value


def _verify_receipt(value: object) -> tuple[JsonObject, list[str]]:
    row = _fields(value, _RECEIPT_KEYS)
    if row["schema_version"] != "doclaynet-page-inspection-1.0":
        raise ValueError(_ERROR)
    for flag in _FALSE_FLAGS:
        if row[flag] is not False:
            raise ValueError(_ERROR)
    _int_range(row["image_id"], 0, 10_000_000)
    num_pages = _int_range(row["publisher_num_pages"], 1, 1_000_000)
    _int_range(row["publisher_page_no"], 0, num_pages - 1)
    _match(row["publisher_page_hash"], _HEX64)
    _match(row["family_fingerprint"], _SHA256_FP)
    category = row["document_category"]
    if type(category) is not str or category not in _DOC_CATEGORIES:
        raise ValueError(_ERROR)
    _match(row["image_sha256"], _HEX64)
    _int_range(row["image_bytes"], 1, _MAX_PAYLOAD_BYTES)
    _match(row["pdf_sha256"], _HEX64)
    _int_range(row["pdf_bytes"], 1, _MAX_PAYLOAD_BYTES)
    if _int_range(row["declared_image_width"], 1, 1_000_000) != 1025:
        raise ValueError(_ERROR)
    if _int_range(row["declared_image_height"], 1, 1_000_000) != 1025:
        raise ValueError(_ERROR)
    _match(row["annotation_fingerprint"], _SHA256_FP)
    annotation_count = _int_range(row["annotation_count"], 0, _MAX_ANNOTATIONS)
    raw_eligible = row["eligible_annotation_indices"]
    if not is_array(raw_eligible) or type(raw_eligible) is not list:
        raise ValueError(_ERROR)
    eligible: list[int] = [_int_range(i, 0, annotation_count - 1) for i in raw_eligible]
    if len(set(eligible)) != len(eligible) or eligible != sorted(eligible):
        raise ValueError(_ERROR)
    raw_excluded = row["excluded_annotations"]
    if not is_array(raw_excluded) or type(raw_excluded) is not list:
        raise ValueError(_ERROR)
    excluded_indices: list[int] = []
    excluded_reasons: list[str] = []
    for entry in raw_excluded:
        item = _fields(entry, frozenset({"annotation_index", "reason"}))
        excluded_indices.append(_int_range(item["annotation_index"], 0, annotation_count - 1))
        reason = item["reason"]
        if type(reason) is not str or reason not in _EXCLUSION_REASONS:
            raise ValueError(_ERROR)
        excluded_reasons.append(reason)
    if len(set(excluded_indices)) != len(excluded_indices):
        raise ValueError(_ERROR)
    if set(eligible) | set(excluded_indices) != set(range(annotation_count)):
        raise ValueError(_ERROR)
    if set(eligible) & set(excluded_indices):
        raise ValueError(_ERROR)
    raw_counts = row["category_counts"]
    if not is_object(raw_counts) or type(raw_counts) is not dict:
        raise ValueError(_ERROR)
    total_cat = 0
    for key, count in raw_counts.items():
        if type(key) is not str or key not in _CATEGORY_IDS:
            raise ValueError(_ERROR)
        total_cat += _int_range(count, 1, _MAX_ANNOTATIONS)
    if total_cat != annotation_count:
        raise ValueError(_ERROR)
    expected = fingerprint({k: v for k, v in row.items() if k != "result_fingerprint"})
    if row["result_fingerprint"] != expected:
        raise ValueError(_ERROR)
    return row, excluded_reasons


def _overlaps(index: dict[str, set[str]]) -> dict[str, list[str]]:
    return {key: sorted(parts) for key, parts in sorted(index.items()) if len(parts) > 1}


def _audit(partition_pages: object) -> SplitAudit:
    if not is_object(partition_pages) or type(partition_pages) is not dict or not partition_pages:
        raise ValueError(_ERROR)
    raw_partitions = partition_pages

    family_parts: dict[str, set[str]] = {}
    image_id_parts: dict[str, set[str]] = {}
    page_hash_parts: dict[str, set[str]] = {}
    image_sha_parts: dict[str, set[str]] = {}
    pdf_sha_parts: dict[str, set[str]] = {}

    summaries: dict[str, PartitionSummary] = {}
    all_families: set[str] = set()
    total_pages = 0
    total_annotations = 0
    total_eligible = 0
    total_excluded = 0

    for raw_name in sorted(raw_partitions):
        part_name = _nonempty_str(raw_name)
        raw_list = raw_partitions[raw_name]
        if not is_array(raw_list) or type(raw_list) is not list or not raw_list:
            raise ValueError(_ERROR)

        seen_image_ids: set[int] = set()
        part_families: set[str] = set()
        reason_counts: Counter[str] = Counter()
        doc_cat_counts: Counter[str] = Counter()
        cat_counts: Counter[str] = Counter()
        part_annotations = 0
        part_eligible = 0
        part_excluded = 0

        for item in raw_list:
            receipt, excluded_reasons = _verify_receipt(item)
            image_id = receipt["image_id"]
            if type(image_id) is not int or image_id in seen_image_ids:
                raise ValueError(_ERROR)
            seen_image_ids.add(image_id)

            family_fp = str(receipt["family_fingerprint"])
            page_hash = str(receipt["publisher_page_hash"])
            image_sha = str(receipt["image_sha256"])
            pdf_sha = str(receipt["pdf_sha256"])
            doc_cat = str(receipt["document_category"])
            ann_count = receipt["annotation_count"]
            elig_list = receipt["eligible_annotation_indices"]
            cat_map = receipt["category_counts"]
            if type(ann_count) is not int or not is_array(elig_list) or not is_object(cat_map):
                raise ValueError(_ERROR)
            if type(cat_map) is not dict:
                raise ValueError(_ERROR)

            family_parts.setdefault(family_fp, set()).add(part_name)
            image_id_parts.setdefault(str(image_id), set()).add(part_name)
            page_hash_parts.setdefault(page_hash, set()).add(part_name)
            image_sha_parts.setdefault(image_sha, set()).add(part_name)
            pdf_sha_parts.setdefault(pdf_sha, set()).add(part_name)

            part_families.add(family_fp)
            all_families.add(family_fp)
            part_annotations += ann_count
            part_eligible += len(elig_list)
            part_excluded += len(excluded_reasons)
            reason_counts.update(excluded_reasons)
            doc_cat_counts[doc_cat] += 1
            for cat_key, cat_val in cat_map.items():
                if type(cat_val) is not int:
                    raise ValueError(_ERROR)
                cat_counts[cat_key] += cat_val

        summaries[part_name] = {
            "page_count": len(raw_list),
            "distinct_family_count": len(part_families),
            "annotation_count": part_annotations,
            "eligible_annotation_count": part_eligible,
            "excluded_annotation_count": part_excluded,
            "excluded_reason_counts": dict(sorted(reason_counts.items())),
            "document_category_counts": dict(sorted(doc_cat_counts.items())),
            "category_counts": dict(sorted(cat_counts.items())),
        }
        total_pages += len(raw_list)
        total_annotations += part_annotations
        total_eligible += part_eligible
        total_excluded += part_excluded

    overlapping_families = _overlaps(family_parts)
    overlapping_image_ids = _overlaps(image_id_parts)
    overlapping_page_hashes = _overlaps(page_hash_parts)
    overlapping_image_shas = _overlaps(image_sha_parts)
    overlapping_pdf_shas = _overlaps(pdf_sha_parts)
    split_clean = not any(
        (
            overlapping_families,
            overlapping_image_ids,
            overlapping_page_hashes,
            overlapping_image_shas,
            overlapping_pdf_shas,
        )
    )

    result: SplitAudit = {
        "schema_version": "doclaynet-split-audit-1.0",
        "partition_count": len(summaries),
        "total_page_count": total_pages,
        "total_distinct_family_count": len(all_families),
        "total_annotation_count": total_annotations,
        "total_eligible_annotation_count": total_eligible,
        "total_excluded_annotation_count": total_excluded,
        "split_clean": split_clean,
        "overlapping_families": overlapping_families,
        "overlapping_image_ids": overlapping_image_ids,
        "overlapping_publisher_page_hashes": overlapping_page_hashes,
        "overlapping_image_sha256s": overlapping_image_shas,
        "overlapping_pdf_sha256s": overlapping_pdf_shas,
        "partitions": summaries,
        "row_origin_verified": False,
        "image_dimensions_verified": False,
        "pdf_text_is_human_reference": False,
        "temporal_labels_present": False,
        "pretrained_overlap_audited": False,
        "result_fingerprint": "",
    }
    result["result_fingerprint"] = fingerprint(
        {key: item for key, item in result.items() if key != "result_fingerprint"}
    )
    return result


def audit_doclaynet_splits(partition_pages: object) -> SplitAudit:
    """Replay-verify page receipts and report cross-partition family and asset overlaps.

    Repeated pages sharing a ``family_fingerprint`` or ``pdf_sha256`` within the
    same partition are permitted; duplicate ``image_id`` values inside a single
    partition are rejected. No pages or annotations are dropped or mutated.
    """
    try:
        return _audit(partition_pages)
    except (KeyError, ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(_ERROR) from None
