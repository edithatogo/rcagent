"""Project a declared, full-page DocLang grid into synthetic page coordinates.

This is a quantised-coordinate conversion, not recovery of glyph boundaries or
proof of rendering, extraction, preprocessing, reading order or transcription.
Only flat, single-page text exports from the pinned Docling document schema are
supported. The caller holds the profile fingerprint outside the supplied export.
"""

from __future__ import annotations

import json
import math
from fractions import Fraction
from hashlib import sha256
from typing import Literal, NoReturn, TypedDict, TypeGuard

from tools import document_grounding as grounding
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

ERROR = "invalid synthetic DocLang projection"
MAX_EXPORT_BYTES = 65_536
TRANSFORM = "full-page-resize-no-crop-padding-rotation"


class ProjectedItem(TypedDict):
    source_ref: str
    doclang_bbox: list[float]
    source_bbox: list[int]
    start_byte: int
    end_byte: int


class ProjectionReceipt(TypedDict):
    schema_version: Literal["doclang-projection-1.0"]
    status: Literal["synthetic_quantised_projection_checked"]
    profile_fingerprint: str
    export_sha256: str
    derived_text: str
    items_in_body_order: list[ProjectedItem]
    grounding: grounding.DocumentGroundingReceipt
    source_dimensions_verified: Literal[False]
    processor_transform_executed: Literal[False]
    prequantised_geometry_recovered: Literal[False]
    model_execution_observed: Literal[False]
    clinical_qualification: Literal["none"]
    result_fingerprint: str


def _concrete_dict(value: object) -> TypeGuard[dict[object, object]]:
    return type(value) is dict


def _fields(value: object, keys: set[str]) -> JsonObject:
    if not _concrete_dict(value):
        raise ValueError(ERROR)
    row = require_object(value, context="DocLang object")
    if any(type(key) is not str for key in row) or set(row) != keys:
        raise ValueError(ERROR)
    return row


def _text(value: object, limit: int = 128) -> str:
    if type(value) is not str or not value or len(value.encode("utf-8")) > limit:
        raise ValueError(ERROR)
    return value


def _integer(value: object, low: int = 1, high: int = 1_000_000) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(ERROR)
    return value


def _number(value: object) -> float:
    kind = type(value)
    if (kind is not int and kind is not float) or not isinstance(value, (int, float)):
        raise ValueError(ERROR)
    if not math.isfinite(value) or not 0 <= value <= 512:
        raise ValueError(ERROR)
    return float(value)


def _rows(value: object, limit: int = grounding.MAX_BLOCKS) -> list[object]:
    kind = type(value)
    if kind is not list or not is_array(value) or len(value) > limit:
        raise ValueError(ERROR)
    return value


def _unique(pairs: list[tuple[str, object]]) -> JsonObject:
    result: JsonObject = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(ERROR)
        result[key] = value
    return result


def _nonfinite(_value: str) -> NoReturn:
    raise ValueError(ERROR)


def _bytes(value: object, limit: int) -> bytes:
    if type(value) is not bytes or not 0 < len(value) <= limit:
        raise ValueError(ERROR)
    return value


def _digest(expected: object, raw: bytes) -> str:
    actual = sha256(raw).hexdigest()
    if type(expected) is not str or expected != actual:
        raise ValueError(ERROR)
    return actual


def _root_group(value: object, name: str) -> list[object]:
    row = _fields(value, {"self_ref", "children", "content_layer", "name", "label"})
    if (
        row["self_ref"] != f"#/{name}"
        or row["content_layer"] != name
        or row["name"] != "_root_"
        or row["label"] != "unspecified"
    ):
        raise ValueError(ERROR)
    return _rows(row["children"])


def _box(value: object, width: int, height: int) -> tuple[list[float], list[int]]:
    row = _fields(value, {"l", "t", "r", "b", "coord_origin"})
    if row["coord_origin"] != "TOPLEFT":
        raise ValueError(ERROR)
    box = [_number(row[key]) for key in ("l", "t", "r", "b")]
    left, top, right, bottom = box
    if not left < right or not top < bottom:
        raise ValueError(ERROR)
    # Exact rational arithmetic over supplied numbers prevents a floating-point
    # multiply from rounding an outward edge back across an integer boundary.
    scaled = [
        Fraction(left) * width / 512,
        Fraction(top) * height / 512,
        Fraction(right) * width / 512,
        Fraction(bottom) * height / 512,
    ]
    return box, [
        math.floor(scaled[0]),
        math.floor(scaled[1]),
        math.ceil(scaled[2]),
        math.ceil(scaled[3]),
    ]


def _item(value: object, width: int, height: int) -> tuple[str, str, list[float], list[int]]:
    row = _fields(
        value,
        {"self_ref", "parent", "children", "content_layer", "label", "prov", "orig", "text"},
    )
    identity = _text(row["self_ref"])
    text = _text(row["text"], grounding.MAX_SOURCE_BYTES)
    if (
        row["orig"] != text
        or _fields(row["parent"], {"$ref"})["$ref"] != "#/body"
        or _rows(row["children"])
        or row["content_layer"] != "body"
        or row["label"] != "text"
    ):
        raise ValueError(ERROR)
    provenance = _rows(row["prov"], 1)
    if len(provenance) != 1:
        raise ValueError(ERROR)
    prov = _fields(provenance[0], {"page_no", "bbox", "charspan"})
    if _integer(prov["page_no"]) != 1:
        raise ValueError(ERROR)
    span = _rows(prov["charspan"], 2)
    if len(span) != 2 or _integer(span[0], 0) != 0 or _integer(span[1], 0) != len(text):
        raise ValueError(ERROR)
    raw_box, pixel_box = _box(prov["bbox"], width, height)
    return identity, text, raw_box, pixel_box


def _project(
    document_bytes: bytes,
    page_bytes: bytes,
    export_bytes: bytes,
    profile: object,
    expected_profile_fingerprint: object,
) -> ProjectionReceipt:
    original = _bytes(document_bytes, grounding.MAX_DOCUMENT_BYTES)
    page = _bytes(page_bytes, grounding.MAX_PAGE_BYTES)
    export = _bytes(export_bytes, MAX_EXPORT_BYTES)
    settings = _fields(
        profile,
        {
            "schema_version",
            "case_id",
            "privacy_mode",
            "transform",
            "source_width_px",
            "source_height_px",
            "doclang_resolution",
            "document_sha256",
            "page_sha256",
            "export_sha256",
        },
    )
    # Validate exact primitives before fingerprints/equality can invoke subclasses.
    for key in (
        "schema_version",
        "case_id",
        "privacy_mode",
        "transform",
        "document_sha256",
        "page_sha256",
        "export_sha256",
    ):
        _text(settings[key])
    width, height = (_integer(settings[key]) for key in ("source_width_px", "source_height_px"))
    if (
        settings["schema_version"] != "doclang-projection-profile-1.0"
        or settings["privacy_mode"] != "generated-synthetic-only"
        or settings["transform"] != TRANSFORM
        or _integer(settings["doclang_resolution"]) != 512
        or type(expected_profile_fingerprint) is not str
        or fingerprint(settings) != expected_profile_fingerprint
    ):
        raise ValueError(ERROR)
    document_hash = _digest(settings["document_sha256"], original)
    page_hash = _digest(settings["page_sha256"], page)
    export_hash = _digest(settings["export_sha256"], export)
    value: object = json.loads(export, object_pairs_hook=_unique, parse_constant=_nonfinite)
    parsed = _fields(
        value,
        {
            "schema_name",
            "version",
            "name",
            "furniture",
            "body",
            "groups",
            "texts",
            "pictures",
            "tables",
            "key_value_items",
            "form_items",
            "pages",
        },
    )
    if parsed["schema_name"] != "DoclingDocument" or parsed["version"] != "1.12.0":
        raise ValueError(ERROR)
    _text(parsed["name"])
    if _root_group(parsed["furniture"], "furniture"):
        raise ValueError(ERROR)
    for key in ("groups", "pictures", "tables", "key_value_items", "form_items"):
        if _rows(parsed[key]):
            raise ValueError(ERROR)
    page_row = _fields(_fields(parsed["pages"], {"1"})["1"], {"size", "page_no"})
    size = _fields(page_row["size"], {"width", "height"})
    if (
        _integer(page_row["page_no"]) != 1
        or _number(size["width"]) != 512
        or _number(size["height"]) != 512
    ):
        raise ValueError(ERROR)
    items: dict[str, tuple[str, list[float], list[int]]] = {}
    for index, raw_item in enumerate(_rows(parsed["texts"])):
        identity, text, raw_box, pixel_box = _item(raw_item, width, height)
        # Upstream RefItem.resolve uses JSON-pointer array positions. A stale
        # self_ref after a raw array permutation must not change that meaning.
        if identity != f"#/texts/{index}" or identity in items:
            raise ValueError(ERROR)
        items[identity] = text, raw_box, pixel_box
    order = [_text(_fields(row, {"$ref"})["$ref"]) for row in _root_group(parsed["body"], "body")]
    if (
        not order
        or len(order) != len(items)
        or len(set(order)) != len(order)
        or set(order) != set(items)
    ):
        raise ValueError(ERROR)
    text = "\n".join(items[identity][0] for identity in order)
    _text(text, grounding.MAX_SOURCE_BYTES)
    derived_hash = "sha256:" + sha256(text.encode("utf-8")).hexdigest()
    case_id = _text(settings["case_id"])
    blocks: list[JsonObject] = []
    observations: list[ProjectedItem] = []
    offset = 0
    for index, identity in enumerate(order):
        item_text, raw_box, pixel_box = items[identity]
        end = offset + len(item_text.encode("utf-8"))
        blocks.append(
            {
                "id": f"doclang-block-{index + 1}",
                "page_id": "page-1",
                "bbox": pixel_box,
                "evidence": {
                    "id": f"doclang-span-{index + 1}",
                    "case_id": case_id,
                    "source_id": "doclang-derived-text",
                    "source_version": 1,
                    "source_sha256": derived_hash,
                    "coordinate_system": "utf8-byte",
                    "start_byte": offset,
                    "end_byte": end,
                    "text": item_text,
                },
            }
        )
        observations.append(
            {
                "source_ref": identity,
                "doclang_bbox": raw_box,
                "source_bbox": pixel_box,
                "start_byte": offset,
                "end_byte": end,
            }
        )
        offset = end + 1
    case: JsonObject = {
        "case_id": case_id,
        "permitted_view": grounding.VIEW,
        "coordinate_system": grounding.COORDINATES,
        "transform": "identity",
        "document": {"id": "original-document", "version": 1, "sha256": "sha256:" + document_hash},
        "derived_source": {
            "id": "doclang-derived-text",
            "version": 1,
            "case_id": case_id,
            "state": "present",
            "content": text,
            "fingerprint": derived_hash,
        },
        "pages": [
            {
                "id": "page-1",
                "number": 1,
                "width_px": width,
                "height_px": height,
                "sha256": "sha256:" + page_hash,
            }
        ],
        "blocks": blocks,
    }
    receipt: ProjectionReceipt = {
        "schema_version": "doclang-projection-1.0",
        "status": "synthetic_quantised_projection_checked",
        "profile_fingerprint": expected_profile_fingerprint,
        "export_sha256": export_hash,
        "derived_text": text,
        "items_in_body_order": observations,
        "grounding": grounding.inspect_document_grounding(original, {"page-1": page}, case),
        "source_dimensions_verified": False,
        "processor_transform_executed": False,
        "prequantised_geometry_recovered": False,
        "model_execution_observed": False,
        "clinical_qualification": "none",
        "result_fingerprint": "",
    }
    receipt["result_fingerprint"] = fingerprint(
        {key: value for key, value in receipt.items() if key != "result_fingerprint"}
    )
    return receipt


def project_doclang_page(
    document_bytes: bytes,
    page_bytes: bytes,
    export_bytes: bytes,
    *,
    profile: object,
    expected_profile_fingerprint: object,
) -> ProjectionReceipt:
    """Check a supplied flat export and declared grid; no model/parser execution.

    Page dimensions and full-page preprocessing are caller declarations bound to
    the profile. Raw exports and source byte witnesses keep separate identities.
    Text identities must agree with array positions; body pointers define order.
    """
    try:
        return _project(
            document_bytes, page_bytes, export_bytes, profile, expected_profile_fingerprint
        )
    except (KeyError, ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(ERROR) from None
