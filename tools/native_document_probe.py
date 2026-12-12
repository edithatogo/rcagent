"""Optional native extraction and reference replay for one invented PDF.

The producer never accepts reference labels. The evaluator checks supplied
observations, not authenticated execution or rendering fidelity. This visible
development smoke experiment does not admit other PDFs or qualify OCR/models.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import json
import math
import platform
from hashlib import sha256
from io import BytesIO
from typing import NoReturn, Protocol, TypeGuard, runtime_checkable

from tools.document_grounding import MAX_PAGE_BYTES, inspect_document_grounding
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

SOURCE_SHA256 = "sha256:4d381ec0ae31384e59babbac570ed31c68e34f24964e863b7ce50efb2178d00e"
ERROR = "invalid native document experiment"
_RUNTIME_KEYS = {"python", "platform", "pypdfium2", "pdfium", "pillow"}
_PAGE_KEYS = {
    "id",
    "number",
    "canvas_size",
    "media_box",
    "crop_box",
    "rotation",
    "width_px",
    "height_px",
    "image_sha256",
    "raw_text",
    "regions",
}


def _bytes(value: object, limit: int = 65_536) -> bytes:
    if type(value) is not bytes or not value or len(value) > limit:
        raise ValueError(ERROR)
    return value


def _hash(raw: bytes) -> str:
    return "sha256:" + sha256(raw).hexdigest()


def _source(value: object) -> bytes:
    raw = _bytes(value)
    if _hash(raw) != SOURCE_SHA256:
        raise ValueError(ERROR)
    return raw


def _record(value: object, keys: set[str]) -> JsonObject:
    kind = type(value)
    if kind is not dict:
        raise ValueError(ERROR)
    row = require_object(value, context="native document record")
    if any(type(key) is not str for key in row) or set(row) != keys:
        raise ValueError(ERROR)
    return row


def _text(value: object, *, empty: bool = False) -> str:
    if type(value) is not str or (not empty and not value) or len(value.encode("utf-8")) > 16_384:
        raise ValueError(ERROR)
    return value


def _integer(value: object, low: int = 0, high: int = 512) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(ERROR)
    return value


def _number(value: object) -> float:
    kind = type(value)
    if kind not in (int, float) or not isinstance(value, (int, float)):
        raise ValueError(ERROR)
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(ERROR)
    return number


def _rows(value: object, maximum: int = 8) -> list[object]:
    kind = type(value)
    if kind is not list or not is_array(value) or len(value) > maximum:
        raise ValueError(ERROR)
    return value


def _numbers(value: object, length: int) -> list[float]:
    items = _rows(value)
    if len(items) != length:
        raise ValueError(ERROR)
    return [_number(item) for item in items]


def _unique_pairs(pairs: list[tuple[str, object]]) -> JsonObject:
    result: JsonObject = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(ERROR)
        result[key] = value
    return result


def _invalid_constant(_value: str) -> NoReturn:
    raise ValueError(ERROR)


def _load(raw: bytes) -> JsonObject:
    return require_object(
        json.loads(_bytes(raw), object_pairs_hook=_unique_pairs, parse_constant=_invalid_constant),
        context="JSON",
    )


def _normalise(text: str) -> str:
    return text.replace("\r\n", "\n")


def _pixel_box(value: object) -> list[int]:
    left, bottom, right, top = _numbers(value, 4)
    if not (0 <= left < right <= 256 and 0 <= bottom < top <= 192):
        raise ValueError(ERROR)
    return [
        math.floor(2 * left),
        math.floor(2 * (192 - top)),
        math.ceil(2 * right),
        math.ceil(2 * (192 - bottom)),
    ]


@runtime_checkable
class _Callable(Protocol):
    def __call__(self, *args: object, **kwargs: object) -> object: ...


def _member(owner: object, name: str) -> object:
    return getattr(owner, name)


def _call(owner: object, name: str, *args: object, **kwargs: object) -> object:
    method = _member(owner, name)
    if not isinstance(method, _Callable) or not callable(method):
        raise ValueError(ERROR)
    return method(*args, **kwargs)


def _tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


def _native_numbers(value: object, length: int) -> list[float]:
    if not _tuple(value):
        raise ValueError(ERROR)
    return _numbers(list(value), length)


def _extract_page(page: object, number: int) -> tuple[JsonObject, bytes]:
    size = _native_numbers(_call(page, "get_size"), 2)
    media = _native_numbers(_call(page, "get_mediabox", fallback_ok=False), 4)
    crop = _native_numbers(_call(page, "get_cropbox"), 4)
    rotation = _integer(_call(page, "get_rotation"))
    if size != [256, 192] or media != [0, 0, 256, 192] or crop != media or rotation != 0:
        raise ValueError(ERROR)
    textpage = _call(page, "get_textpage")
    try:
        raw_text = _text(_call(textpage, "get_text_bounded", errors="strict"), empty=True)
        regions: list[JsonObject] = []
        count = _integer(_call(textpage, "count_rects"), high=8)
        for index in range(count):
            box = _native_numbers(_call(textpage, "get_rect", index), 4)
            _pixel_box(box)
            text = _text(
                _call(
                    textpage,
                    "get_text_bounded",
                    left=box[0],
                    bottom=box[1],
                    right=box[2],
                    top=box[3],
                    errors="strict",
                ),
                empty=True,
            )
            regions.append(
                {"id": f"page-{number}-region-{index + 1}", "native_bbox": box, "raw_text": text}
            )
    finally:
        _call(textpage, "close")
    bitmap = _call(
        page,
        "render",
        scale=2,
        rotation=0,
        crop=(0, 0, 0, 0),
        may_draw_forms=False,
        draw_annots=False,
    )
    try:
        image = _call(bitmap, "to_pil")
        try:
            width = _integer(_member(image, "width"))
            height = _integer(_member(image, "height"))
            buffer = BytesIO()
            _call(image, "save", buffer, format="PNG")
            image_bytes = _bytes(buffer.getvalue(), MAX_PAGE_BYTES)
        finally:
            _call(image, "close")
    finally:
        _call(bitmap, "close")
    return {
        "id": f"page-{number}",
        "number": number,
        "canvas_size": size,
        "media_box": media,
        "crop_box": crop,
        "rotation": rotation,
        "width_px": width,
        "height_px": height,
        "image_sha256": _hash(image_bytes),
        "raw_text": raw_text,
        "regions": regions,
    }, image_bytes


def extract_native_document(document_bytes: bytes) -> tuple[bytes, dict[str, bytes]]:
    """Run installed PDFium on the exact invented source; never read reference labels.

    Optional pypdfium2/Pillow imports occur only here. No package installation,
    model, OCR, subprocess, external service or network operation is requested.
    The returned JSON preserves native regions and raw text, not reference answers.
    """
    raw = _source(document_bytes)
    pdfium: object = importlib.import_module("pypdfium2")
    document = _call(pdfium, "PdfDocument", raw)
    pages: list[JsonObject] = []
    witnesses: dict[str, bytes] = {}
    try:
        if _integer(_call(document, "__len__")) != 2:
            raise ValueError(ERROR)
        for index in range(2):
            page = _call(document, "__getitem__", index)
            try:
                observation, image_bytes = _extract_page(page, index + 1)
                pages.append(observation)
                witnesses[f"page-{index + 1}"] = image_bytes
            finally:
                _call(page, "close")
    finally:
        _call(document, "close")
    result = {
        "schema_version": "native-document-observation-1.0",
        "source_sha256": _hash(raw),
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "pypdfium2": importlib.metadata.version("pypdfium2"),
            "pdfium": str(_member(pdfium, "PDFIUM_INFO")),
            "pillow": importlib.metadata.version("pillow"),
        },
        "pages": pages,
    }
    return json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode(
        "utf-8"
    ), witnesses


def _evaluate(
    document_bytes: bytes,
    page_bytes: dict[str, bytes],
    observation_bytes: bytes,
    reference_bytes: bytes,
    expected_reference_sha256: str,
) -> JsonObject:
    original = _source(document_bytes)
    if _hash(_bytes(reference_bytes)) != _text(expected_reference_sha256):
        raise ValueError(ERROR)
    reference = _record(
        _load(reference_bytes),
        {
            "schema_version",
            "data_class",
            "reference_origin",
            "case_id",
            "source_sha256",
            "text_view",
            "layout_scope",
            "pages",
            "limitations",
        },
    )
    if (
        reference["schema_version"] != "native-document-reference-1.0"
        or reference["data_class"] != "invented-visible-development"
        or reference["reference_origin"] != "literal-authored-before-producer"
        or reference["source_sha256"] != SOURCE_SHA256
        or reference["case_id"] != "[Case ID]"
        or reference["text_view"] != "CRLF-to-LF-only"
    ):
        raise ValueError(ERROR)
    observed = _record(
        _load(observation_bytes), {"schema_version", "source_sha256", "runtime", "pages"}
    )
    if (
        observed["schema_version"] != "native-document-observation-1.0"
        or observed["source_sha256"] != SOURCE_SHA256
    ):
        raise ValueError(ERROR)
    runtime = _record(observed["runtime"], _RUNTIME_KEYS)
    for item in runtime.values():
        _text(item)
    witnesses = {
        key: _bytes(raw, MAX_PAGE_BYTES)
        for key, raw in _record(page_bytes, {"page-1", "page-2"}).items()
    }
    actual_pages, reference_pages = _rows(observed["pages"]), _rows(reference["pages"])
    if len(actual_pages) != 2 or len(reference_pages) != 2:
        raise ValueError(ERROR)
    page_results: list[JsonObject] = []
    grounding_pages: list[JsonObject] = []
    blocks: list[JsonObject] = []
    parts: list[str] = []
    region_ids: set[str] = set()
    cursor = 0
    for number, (item, expected) in enumerate(zip(actual_pages, reference_pages, strict=True), 1):
        page, gold = (
            _record(item, _PAGE_KEYS),
            _record(
                expected,
                {
                    "id",
                    "number",
                    "width_px",
                    "height_px",
                    "expected_text",
                    "regions",
                    "reading_order",
                },
            ),
        )
        identity = f"page-{number}"
        for row in (page, gold):
            if (
                row["id"] != identity
                or _integer(row["number"]) != number
                or _integer(row["width_px"]) != 512
                or _integer(row["height_px"]) != 384
            ):
                raise ValueError(ERROR)
        if (
            _numbers(page["canvas_size"], 2) != [256, 192]
            or _numbers(page["media_box"], 4) != [0, 0, 256, 192]
            or _numbers(page["crop_box"], 4) != [0, 0, 256, 192]
            or _integer(page["rotation"]) != 0
            or page["image_sha256"] != _hash(witnesses[identity])
        ):
            raise ValueError(ERROR)
        grounding_pages.append(
            {
                "id": identity,
                "number": number,
                "width_px": 512,
                "height_px": 384,
                "sha256": _hash(witnesses[identity]),
            }
        )
        labels: dict[str, tuple[str, list[float]]] = {}
        for raw_label in _rows(gold["regions"]):
            label = _record(raw_label, {"id", "text", "container_bbox"})
            label_id, label_text = _text(label["id"]), _text(label["text"])
            container = _numbers(label["container_bbox"], 4)
            if (
                label_id in labels
                or label_text in {value[0] for value in labels.values()}
                or not (
                    0 <= container[0] < container[2] <= 512
                    and 0 <= container[1] < container[3] <= 384
                )
            ):
                raise ValueError(ERROR)
            labels[label_id] = (label_text, container)
        order = [_text(value) for value in _rows(gold["reading_order"])]
        if not labels or len(order) != len(labels) or set(order) != set(labels):
            raise ValueError(ERROR)
        expected_texts = [labels[key][0] for key in order]
        if _text(gold["expected_text"]) != "\n".join(expected_texts):
            raise ValueError(ERROR)
        extracted: list[tuple[str, list[int]]] = []
        for raw_region in _rows(page["regions"]):
            region = _record(raw_region, {"id", "native_bbox", "raw_text"})
            region_id = _text(region["id"])
            if region_id in region_ids:
                raise ValueError(ERROR)
            region_ids.add(region_id)
            box, text = (
                _pixel_box(region["native_bbox"]),
                _normalise(_text(region["raw_text"], empty=True)),
            )
            extracted.append((text, box))
            if text:
                cursor += int(bool(parts))
                start = cursor
                parts.append(text)
                cursor += len(text.encode("utf-8"))
                blocks.append(
                    {
                        "id": region_id,
                        "page_id": identity,
                        "bbox": box,
                        "evidence": {
                            "id": region_id,
                            "case_id": "[Case ID]",
                            "source_id": "native-derived-text",
                            "source_version": 1,
                            "source_sha256": "pending",
                            "coordinate_system": "utf8-byte",
                            "start_byte": start,
                            "end_byte": cursor,
                            "text": text,
                        },
                    }
                )
        matched, contained = 0, 0
        for expected_text, container in labels.values():
            candidates = [box for text, box in extracted if text == expected_text]
            if len(candidates) == 1:
                matched += 1
                box = candidates[0]
                contained += int(
                    container[0] <= box[0] < box[2] <= container[2]
                    and container[1] <= box[1] < box[3] <= container[3]
                )
        page_results.append(
            {
                "page_id": identity,
                "expected_regions": len(labels),
                "observed_regions": len(extracted),
                "page_text_exact": _normalise(_text(page["raw_text"], empty=True))
                == gold["expected_text"],
                "regions_matched_once": matched,
                "regions_contained": contained,
                "reading_order_exact": [text for text, _ in extracted] == expected_texts,
            }
        )
    derived = "\n".join(parts)
    for block in blocks:
        require_object(block["evidence"], context="constructed evidence")["source_sha256"] = _hash(
            derived.encode("utf-8")
        )
    grounding = (
        inspect_document_grounding(
            original,
            witnesses,
            {
                "case_id": "[Case ID]",
                "permitted_view": "synthetic-document-grounding-only",
                "coordinate_system": "top-left-pixels-half-open",
                "transform": "identity",
                "document": {"id": "native-source-pdf", "version": 1, "sha256": SOURCE_SHA256},
                "derived_source": {
                    "id": "native-derived-text",
                    "version": 1,
                    "case_id": "[Case ID]",
                    "state": "present",
                    "content": derived,
                    "fingerprint": _hash(derived.encode("utf-8")),
                },
                "pages": grounding_pages,
                "blocks": blocks,
            },
        )
        if blocks
        else None
    )
    result: JsonObject = {
        "schema_version": "native-document-evaluation-1.0",
        "scope": "supplied-visible-development-observations",
        "source_sha256": SOURCE_SHA256,
        "observation_sha256": _hash(observation_bytes),
        "reference_sha256": expected_reference_sha256,
        "reported_runtime": runtime,
        "document_families": 1,
        "page_attempts": 2,
        "pages": page_results,
        "derived_text": derived,
        "derived_utf8_sha256": _hash(derived.encode("utf-8")),
        "grounding": grounding,
        "conversion": {
            "input": "bottom-left PDF canvas units",
            "output": "top-left half-open pixels",
            "scale": 2,
            "page_height": 192,
            "rounding": "floor lower edges, ceil upper edges",
            "transform": "[2*l, 2*(192-t), 2*r, 2*(192-b)]",
            "text_view": "CRLF-to-LF-only",
        },
        "extraction_executed": False,
        "execution_authenticated": False,
        "rendering_verified": False,
        "image_dimensions_verified": False,
        "model_executed": False,
        "clinical_qualification": "none",
        "limitations": [
            "A supplied observation and matching hashes do not authenticate native execution or rendering.",
            "Two authored pages form one visible development document family, not a sealed independent sample.",
            "Layout labels test coarse line containment; native extraction and rendering can share errors.",
            "No OCR, tables, general reading order, DocLang conversion, resource qualification or clinical inference is measured.",
        ],
    }
    result["receipt_fingerprint"] = fingerprint(result)
    return result


def evaluate_native_document(
    document_bytes: bytes,
    page_bytes: dict[str, bytes],
    observation_bytes: bytes,
    reference_bytes: bytes,
    *,
    expected_reference_sha256: str,
) -> JsonObject:
    """Evaluate supplied plain JSON; preserve all page/region denominators and failures."""
    try:
        return _evaluate(
            document_bytes,
            page_bytes,
            observation_bytes,
            reference_bytes,
            expected_reference_sha256,
        )
    except (KeyError, ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(ERROR) from None
