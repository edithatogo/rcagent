"""Check synthetic document/page/text bindings without decoding or inference.

Byte witnesses and exact D0 spans establish identity, not faithful rendering,
transcription, image dimensions, semantic alignment, reading order or coverage.
The caller declares page numbers and boxes in an identity, top-left pixel frame.
Original document and derived text retain distinct identities. No clock, clinical
finding, model support or permission to process real records is inferred.
"""

from __future__ import annotations

from collections.abc import Mapping
from hashlib import sha256
from typing import Literal, TypedDict, TypeGuard

from tools.evidence_core import fingerprint
from tools.faw07_d0_demo import MAX_SOURCE_BYTES, SourceObservation, SpanObservation, inspect_case
from tools.json_shapes import JsonObject, is_array, require_object

VIEW = "synthetic-document-grounding-only"
COORDINATES = "top-left-pixels-half-open"
MAX_DOCUMENT_BYTES = 1_048_576
MAX_PAGE_BYTES = 262_144
MAX_PAGES = 8
MAX_BLOCKS = 64
MAX_DIMENSION = 1_000_000
ERROR = "invalid synthetic document grounding"


class DocumentObservation(TypedDict):
    id: str
    version: int
    sha256: str
    bytes: int


class PageObservation(TypedDict):
    id: str
    number: int
    width_px: int
    height_px: int
    sha256: str
    bytes: int


class BlockObservation(TypedDict):
    id: str
    page_id: str
    bbox: list[int]
    evidence: SpanObservation


class DocumentGroundingReceipt(TypedDict):
    schema_version: Literal["document-grounding-1.0"]
    status: Literal["synthetic_bindings_checked"]
    case_id: str
    permitted_view: str
    mapping_origin: Literal["caller-declared-synthetic-annotations"]
    coordinate_system: str
    transform: Literal["identity"]
    document: DocumentObservation
    derived_source: SourceObservation
    pages: list[PageObservation]
    blocks: list[BlockObservation]
    original_byte_identity_verified: Literal[True]
    page_byte_identity_verified: Literal[True]
    derived_span_identity_verified: Literal[True]
    rendering_verified: Literal[False]
    image_dimensions_verified: Literal[False]
    transcription_verified: Literal[False]
    semantic_alignment_verified: Literal[False]
    reading_order_verified: Literal[False]
    document_coverage_verified: Literal[False]
    extraction_executed: Literal[False]
    model_executed: Literal[False]
    clinical_qualification: Literal["none"]
    result_fingerprint: str


_CASE_KEYS = {
    "case_id",
    "permitted_view",
    "coordinate_system",
    "transform",
    "document",
    "derived_source",
    "pages",
    "blocks",
}
_SOURCE_KEYS = {"id", "version", "case_id", "state", "content", "fingerprint"}
_EVIDENCE_KEYS = {
    "id",
    "case_id",
    "source_id",
    "source_version",
    "source_sha256",
    "coordinate_system",
    "start_byte",
    "end_byte",
    "text",
}


def _concrete_dict(value: object) -> TypeGuard[dict[object, object]]:
    return type(value) is dict


def _fields(value: object, keys: set[str]) -> JsonObject:
    if not _concrete_dict(value):
        raise ValueError(ERROR)
    row = require_object(value, context="grounding object")
    if any(type(key) is not str for key in row) or set(row) != keys:
        raise ValueError(ERROR)
    return row


def _text(value: object, limit: int = 128) -> str:
    if type(value) is not str or not value or len(value) > limit:
        raise ValueError(ERROR)
    value.encode("utf-8")
    return value


def _integer(value: object, low: int = 1, high: int = MAX_DIMENSION) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(ERROR)
    return value


def _bytes(value: object, limit: int) -> bytes:
    if type(value) is not bytes or not value or len(value) > limit:
        raise ValueError(ERROR)
    return value


def _digest(value: object, raw: bytes) -> str:
    digest = "sha256:" + sha256(raw).hexdigest()
    if type(value) is not str or value != digest:
        raise ValueError(ERROR)
    return digest


def _rows(value: object, limit: int) -> list[JsonObject]:
    kind = type(value)
    if kind is not list or not is_array(value) or not 1 <= len(value) <= limit:
        raise ValueError(ERROR)
    return [require_object(row, context="grounding row") for row in value]


def _mapping(value: object) -> TypeGuard[Mapping[object, object]]:
    return isinstance(value, Mapping)


def _witnesses(value: object) -> dict[str, bytes]:
    if not _mapping(value):
        raise ValueError(ERROR)
    witnesses: dict[str, bytes] = {}
    for key, raw in value.items():
        if len(witnesses) == MAX_PAGES:
            raise ValueError(ERROR)
        identity = _text(key)
        if identity in witnesses:
            raise ValueError(ERROR)
        witnesses[identity] = _bytes(raw, MAX_PAGE_BYTES)
    if not witnesses:
        raise ValueError(ERROR)
    return witnesses


def _pages(value: object, witnesses: dict[str, bytes]) -> list[PageObservation]:
    pages: list[PageObservation] = []
    ids: set[str] = set()
    numbers: set[int] = set()
    for row in _rows(value, MAX_PAGES):
        _fields(row, {"id", "number", "width_px", "height_px", "sha256"})
        identity = _text(row["id"])
        number = _integer(row["number"])
        if identity in ids or number in numbers or identity not in witnesses:
            raise ValueError(ERROR)
        ids.add(identity)
        numbers.add(number)
        raw = witnesses[identity]
        pages.append(
            {
                "id": identity,
                "number": number,
                "width_px": _integer(row["width_px"]),
                "height_px": _integer(row["height_px"]),
                "sha256": _digest(row["sha256"], raw),
                "bytes": len(raw),
            }
        )
    if ids != set(witnesses):
        raise ValueError(ERROR)
    return sorted(pages, key=lambda page: (page["number"], page["id"]))


def _bbox(value: object, page: PageObservation) -> list[int]:
    kind = type(value)
    if kind is not list or not is_array(value) or len(value) != 4:
        raise ValueError(ERROR)
    box = [_integer(item, 0) for item in value]
    left, top, right, bottom = box
    if not (left < right <= page["width_px"] and top < bottom <= page["height_px"]):
        raise ValueError(ERROR)
    return box


def _blocks(
    value: object, pages: list[PageObservation], source: JsonObject, case_id: str
) -> tuple[list[BlockObservation], SourceObservation]:
    page_index = {page["id"]: page for page in pages}
    inputs = _rows(value, MAX_BLOCKS)
    identities: set[str] = set()
    bindings: list[tuple[str, str, list[int]]] = []
    evidence: list[JsonObject] = []
    for row in inputs:
        _fields(row, {"id", "page_id", "bbox", "evidence"})
        identity, page_id = _text(row["id"]), _text(row["page_id"])
        if identity in identities or page_id not in page_index:
            raise ValueError(ERROR)
        identities.add(identity)
        span = _fields(row["evidence"], _EVIDENCE_KEYS)
        for key in ("id", "case_id", "source_id", "source_sha256", "coordinate_system"):
            _text(span[key])
        _text(span["text"], MAX_SOURCE_BYTES)
        evidence.append(span)
        bindings.append((identity, page_id, _bbox(row["bbox"], page_index[page_id])))
    admitted = inspect_case({"case_id": case_id, "sources": [source], "evidence": evidence})
    if admitted["status"] != "accepted":
        raise ValueError(ERROR)
    blocks: list[BlockObservation] = sorted(
        [
            {"id": identity, "page_id": page_id, "bbox": box, "evidence": span}
            for (identity, page_id, box), span in zip(bindings, admitted["spans"], strict=True)
        ],
        key=lambda block: block["id"],
    )
    return blocks, admitted["sources"][0]


def _inspect(
    document_bytes: bytes, page_bytes: Mapping[str, bytes], case: object
) -> DocumentGroundingReceipt:
    # Bound all byte witnesses before any digest, span or metadata processing.
    original = _bytes(document_bytes, MAX_DOCUMENT_BYTES)
    witnesses = _witnesses(page_bytes)
    record = _fields(case, _CASE_KEYS)
    if tuple(
        _text(record[field]) for field in ("permitted_view", "coordinate_system", "transform")
    ) != (
        VIEW,
        COORDINATES,
        "identity",
    ):
        raise ValueError(ERROR)
    case_id = _text(record["case_id"])
    document = _fields(record["document"], {"id", "version", "sha256"})
    document_observation: DocumentObservation = {
        "id": _text(document["id"]),
        "version": _integer(document["version"]),
        "sha256": _digest(document["sha256"], original),
        "bytes": len(original),
    }
    source = _fields(record["derived_source"], _SOURCE_KEYS)
    # D0 accepts general text containers; this adapter requires exact primitives
    # before admission so user-defined equality/getters cannot change identity.
    for key in ("id", "case_id", "state", "fingerprint"):
        _text(source[key])
    _text(source["content"], MAX_SOURCE_BYTES)
    _integer(source["version"])
    if source["id"] == document_observation["id"] or source["state"] != "present":
        raise ValueError(ERROR)
    pages = _pages(record["pages"], witnesses)
    blocks, derived = _blocks(record["blocks"], pages, source, case_id)
    # Reuse the same D0 observation that admitted the quoted spans.
    result: DocumentGroundingReceipt = {
        "schema_version": "document-grounding-1.0",
        "status": "synthetic_bindings_checked",
        "case_id": case_id,
        "permitted_view": VIEW,
        "mapping_origin": "caller-declared-synthetic-annotations",
        "coordinate_system": COORDINATES,
        "transform": "identity",
        "document": document_observation,
        "derived_source": derived,
        "pages": pages,
        "blocks": blocks,
        "original_byte_identity_verified": True,
        "page_byte_identity_verified": True,
        "derived_span_identity_verified": True,
        "rendering_verified": False,
        "image_dimensions_verified": False,
        "transcription_verified": False,
        "semantic_alignment_verified": False,
        "reading_order_verified": False,
        "document_coverage_verified": False,
        "extraction_executed": False,
        "model_executed": False,
        "clinical_qualification": "none",
        "result_fingerprint": "",
    }
    result["result_fingerprint"] = fingerprint(
        {key: value for key, value in result.items() if key != "result_fingerprint"}
    )
    return result


def inspect_document_grounding(
    document_bytes: bytes, page_bytes: Mapping[str, bytes], case: object
) -> DocumentGroundingReceipt:
    """Validate supplied synthetic bindings; never read files or decode pages.

    One to eight witnessed pages and one to 64 blocks are permitted. Page numbers
    are unique positive caller declarations, not proof of complete page coverage.
    Boxes are integer half-open pixels in the supplied page's declared frame.
    Crop, rotation, scale and alternative coordinate conventions are unsupported.
    Failure returns no partial receipt or source content in the public error.
    """
    try:
        return _inspect(document_bytes, page_bytes, case)
    except (KeyError, ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise ValueError(ERROR) from None
