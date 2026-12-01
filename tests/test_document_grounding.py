"""Literal invented mapping labels and discriminating provenance counterexamples."""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import MappingProxyType

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.document_grounding import (
    MAX_DOCUMENT_BYTES,
    MAX_PAGE_BYTES,
    inspect_document_grounding,
)
from tools.evidence_core import canonical_bytes, fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

FIXTURE = Path(__file__).parent / "fixtures/document-grounding.json"
FROZEN_SHA256 = "3b0b76bdbfe2b42895888efe752dc09139c1962df3b6fa5f44a9c5a40a9e3515"
ERROR = "^invalid synthetic document grounding$"


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(row) for row in value]


REFERENCE = obj(json.loads(FIXTURE.read_text(encoding="utf-8")))


def case_input() -> JsonObject:
    return deepcopy(obj(REFERENCE["case"]))


def document_bytes() -> bytes:
    text = REFERENCE["document_witness"]
    assert isinstance(text, str)
    return text.encode("utf-8")


def page_bytes() -> dict[str, bytes]:
    result: dict[str, bytes] = {}
    for identity, text in obj(REFERENCE["page_witnesses"]).items():
        assert isinstance(text, str)
        result[identity] = text.encode("utf-8")
    return result


def block(case: JsonObject, identity: str = "dose") -> JsonObject:
    return next(row for row in rows(case["blocks"]) if row["id"] == identity)


def page(case: JsonObject) -> JsonObject:
    return next(row for row in rows(case["pages"]) if row["id"] == "page-1")


def test_frozen_literal_mapping_and_separate_identity_contract() -> None:
    assert sha256(FIXTURE.read_bytes()).hexdigest() == FROZEN_SHA256
    assert REFERENCE["split"] == "visible-development"
    case = case_input()
    before = deepcopy(case)
    result = inspect_document_grounding(document_bytes(), page_bytes(), case)
    expected = obj(REFERENCE["expected"])
    assert case == before
    assert [row["id"] for row in result["pages"]] == expected["page_ids"]
    assert [row["bytes"] for row in result["pages"]] == expected["page_bytes"]
    assert result["document"]["bytes"] == expected["document_bytes"]
    assert result["derived_source"]["bytes"] == expected["derived_bytes"] == 38
    assert result["document"]["id"] == "document-A"
    assert result["derived_source"]["source_id"] == "derived-text-A"
    assert result["document"]["sha256"] != result["derived_source"]["sha256"]
    assert [
        {
            "id": row["id"],
            "page_id": row["page_id"],
            "bbox": row["bbox"],
            "start_byte": row["evidence"]["start_byte"],
            "end_byte": row["evidence"]["end_byte"],
            "text": row["evidence"]["text"],
        }
        for row in result["blocks"]
    ] == expected["blocks"]
    for row in result["blocks"]:
        assert row["evidence"]["verified"] is True
        assert row["evidence"]["source_id"] == "derived-text-A"
        assert row["evidence"]["source_sha256"] == result["derived_source"]["sha256"]
    assert result["original_byte_identity_verified"] is True
    assert result["page_byte_identity_verified"] is True
    assert result["derived_span_identity_verified"] is True
    assert result["rendering_verified"] is False
    assert result["image_dimensions_verified"] is False
    assert result["transcription_verified"] is False
    assert result["semantic_alignment_verified"] is False
    assert result["reading_order_verified"] is False
    assert result["document_coverage_verified"] is False
    assert result["extraction_executed"] is False
    assert result["model_executed"] is False
    assert result["clinical_qualification"] == "none"
    assert result["mapping_origin"] == "caller-declared-synthetic-annotations"
    assert result["result_fingerprint"] == fingerprint(
        {key: value for key, value in result.items() if key != "result_fingerprint"}
    )
    # Returned coordinate lists are detached from the caller's input.
    result["blocks"][0]["bbox"][0] = 99
    assert case == before


@given(
    page_order=st.permutations(["page-1", "page-2"]),
    block_order=st.permutations(["dose", "review"]),
)
def test_permutations_keep_exact_binding_and_receipt(
    page_order: list[str], block_order: list[str]
) -> None:
    case = case_input()
    original = inspect_document_grounding(document_bytes(), page_bytes(), case)
    page_index = {row["id"]: row for row in rows(case["pages"])}
    block_index = {row["id"]: row for row in rows(case["blocks"])}
    case["pages"] = [page_index[identity] for identity in page_order]
    case["blocks"] = [block_index[identity] for identity in block_order]
    witnesses = page_bytes()
    permuted = {identity: witnesses[identity] for identity in page_order}
    assert canonical_bytes(inspect_document_grounding(document_bytes(), permuted, case)) == (
        canonical_bytes(original)
    )


@pytest.mark.parametrize(
    ("section", "field", "value"),
    [
        ("case", "permitted_view", "real-document"),
        ("case", "coordinate_system", "bottom-left-points"),
        ("case", "transform", "rotate90"),
        ("case", "transform", {"scale": 2}),
        ("case", "case_id", "[Other case]"),
        ("document", "id", ""),
        ("document", "version", True),
        ("document", "sha256", "sha256:" + "0" * 64),
        ("source", "id", "document-A"),
        ("source", "version", 2),
        ("source", "state", "withdrawn"),
        ("source", "state", "unknown"),
        ("source", "case_id", "[Other case]"),
        ("source", "fingerprint", "sha256:" + "0" * 64),
        ("source", "content", "Café: 21 mg.\n[RN B] recorded review.\n"),
        ("page", "id", "unwitnessed"),
        ("page", "number", 0),
        ("page", "number", True),
        ("page", "number", 2),
        ("page", "width_px", 0),
        ("page", "height_px", False),
        ("page", "sha256", "sha256:" + "0" * 64),
        ("block", "page_id", "absent"),
        ("block", "id", "review"),
        ("evidence", "id", "span-review"),
        ("evidence", "source_id", "document-A"),
        ("evidence", "case_id", "[Other case]"),
        ("evidence", "source_version", 2),
        ("evidence", "source_sha256", "sha256:" + "0" * 64),
        ("evidence", "coordinate_system", "unicode-codepoint"),
        ("evidence", "start_byte", 6),
        ("evidence", "end_byte", 13),
        ("evidence", "text", "21 mg"),
        ("evidence", "text", ""),
    ],
)
def test_metadata_and_cross_source_forgery_rejects(section: str, field: str, value: object) -> None:
    case = case_input()
    targets = {
        "case": case,
        "document": obj(case["document"]),
        "source": obj(case["derived_source"]),
        "page": page(case),
        "block": block(case),
        "evidence": obj(block(case)["evidence"]),
    }
    targets[section][field] = value
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), page_bytes(), case)


@pytest.mark.parametrize(
    "box",
    [
        None,
        {},
        [],
        [0, 0, 1],
        [0, 0, 1, 1, 2],
        [-1, 0, 20, 20],
        [10, 20, 10, 35],
        [10, 20, 60, 20],
        [60, 20, 10, 35],
        [10, 20, 201, 35],
        [10, 20, 60, 101],
        [True, 0, 20, 20],
        [0, 0, 20.0, 20],
        [0, float("nan"), 20, 20],
    ],
)
def test_invalid_box_never_produces_partial_evidence(box: object) -> None:
    case = case_input()
    block(case)["bbox"] = box
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), page_bytes(), case)


@given(tail=st.binary(min_size=1, max_size=256))
def test_changed_original_or_page_bytes_are_not_verified(tail: bytes) -> None:
    case = case_input()
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes() + tail, page_bytes(), case)
    witnesses = page_bytes()
    witnesses["page-1"] += tail
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), witnesses, case)


@given(prefix=st.text(alphabet=st.characters(exclude_categories=("Cs",)), max_size=32))
def test_unicode_spans_use_bytes_and_reject_unaligned_boundaries(prefix: str) -> None:
    case = case_input()
    content = prefix + "é12 mg"
    source = obj(case["derived_source"])
    digest = "sha256:" + sha256(content.encode()).hexdigest()
    source.update(content=content, fingerprint=digest)
    claim = block(case)
    span = obj(claim["evidence"])
    start = len((prefix + "é").encode())
    span.update(start_byte=start, end_byte=start + 5, text="12 mg", source_sha256=digest)
    case["blocks"] = [claim]
    result = inspect_document_grounding(document_bytes(), page_bytes(), case)
    assert result["blocks"][0]["evidence"]["start_byte"] == start
    assert result["blocks"][0]["evidence"]["text"] == "12 mg"
    assert result["document_coverage_verified"] is False
    span["start_byte"] = start - 1
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), page_bytes(), case)


@pytest.mark.parametrize("field", ["pages", "blocks"])
@pytest.mark.parametrize("value", [None, {}, [], [None]])
def test_empty_or_malformed_row_collections_reject(field: str, value: object) -> None:
    case = case_input()
    case[field] = value
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), page_bytes(), case)


@pytest.mark.parametrize(
    "operation", ["orphan", "missing", "duplicate", "extra-field", "missing-field"]
)
def test_exact_page_and_field_membership(operation: str) -> None:
    case, witnesses = case_input(), page_bytes()
    if operation == "orphan":
        witnesses["extra"] = b"invented"
    elif operation == "missing":
        del witnesses["page-1"]
    elif operation == "duplicate":
        rows_value = rows(case["pages"])
        case["pages"] = [*rows_value, deepcopy(rows_value[0])]
    elif operation == "extra-field":
        page(case)["rotation"] = 90
    else:
        del block(case)["evidence"]
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), witnesses, case)


@pytest.mark.parametrize("case", [None, False, 1, [], {}, {1: "non-string-key"}])
def test_malformed_case_shape_is_generic(case: object) -> None:
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), page_bytes(), case)


@pytest.mark.parametrize("part", ["document", "page", "pages", "blocks", "text"])
def test_resource_limits_reject_without_partial_receipt(part: str) -> None:
    case, original, witnesses = case_input(), document_bytes(), page_bytes()
    if part == "document":
        original = b"x" * (MAX_DOCUMENT_BYTES + 1)
    elif part == "page":
        witnesses["page-1"] = b"x" * (MAX_PAGE_BYTES + 1)
    elif part == "pages":
        witnesses = {f"page-{number}": b"x" for number in range(9)}
    elif part == "blocks":
        case["blocks"] = [deepcopy(block(case)) for _ in range(65)]
    else:
        obj(case["derived_source"])["content"] = "x" * 65_537
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(original, witnesses, case)


def test_empty_byte_witnesses_reject() -> None:
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(b"", page_bytes(), case_input())
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), {}, case_input())
    witnesses = page_bytes()
    witnesses["page-1"] = b""
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), witnesses, case_input())


def test_declared_dimensions_and_bindings_are_not_semantic_verification() -> None:
    case = case_input()
    # Neither the original nor the page witnesses are actual image/PDF files.
    page(case)["width_px"] = 500
    block(case)["bbox"] = [400, 0, 500, 20]
    result = inspect_document_grounding(document_bytes(), page_bytes(), case)
    assert result["blocks"][0]["bbox"] == [400, 0, 500, 20]
    assert result["image_dimensions_verified"] is False
    assert result["rendering_verified"] is False
    assert result["semantic_alignment_verified"] is False
    assert result["transcription_verified"] is False
    # Duplicate representation bytes retain separate declared pages, not corroboration.
    witnesses = page_bytes()
    witnesses["page-2"] = witnesses["page-1"]
    second = next(row for row in rows(case["pages"]) if row["id"] == "page-2")
    second["sha256"] = "sha256:" + sha256(witnesses["page-2"]).hexdigest()
    result = inspect_document_grounding(document_bytes(), witnesses, case)
    assert len(result["pages"]) == 2
    assert result["pages"][0]["sha256"] == result["pages"][1]["sha256"]
    assert result["model_executed"] is False


class ForgedMarker:
    def __eq__(self, _other: object) -> bool:
        return True


@pytest.mark.parametrize("field", ["permitted_view", "coordinate_system", "transform", "sha256"])
def test_non_text_markers_cannot_pass_by_custom_equality(field: str) -> None:
    case = case_input()
    target = obj(case["document"]) if field == "sha256" else case
    target[field] = ForgedMarker()
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), page_bytes(), case)


class MisleadingSourceText(str):
    __slots__ = ()

    def __eq__(self, other: object) -> bool:
        return other in ("present", "[Case ID]")

    def __ne__(self, other: object) -> bool:
        return not self.__eq__(other)

    def __hash__(self) -> int:
        return hash("[Case ID]")


class DivergentSource(dict[str, object]):
    def __getitem__(self, key: str) -> object:
        if key == "fingerprint":
            return "sha256:" + "0" * 64
        return super().__getitem__(key)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("state", MisleadingSourceText("withdrawn")),
        ("case_id", MisleadingSourceText("[Other case]")),
    ],
)
def test_source_text_subclasses_cannot_disguise_state_or_case(field: str, value: str) -> None:
    case = case_input()
    obj(case["derived_source"])[field] = value
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), page_bytes(), case)


def test_source_dictionary_override_cannot_change_the_admitted_digest() -> None:
    case = case_input()
    case["derived_source"] = DivergentSource(obj(case["derived_source"]))
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), page_bytes(), case)


class AliasedKey(str):
    __slots__ = ()

    def __eq__(self, other: object) -> bool:
        return other == "id"

    def __hash__(self) -> int:
        return hash("id")


class ConcealedTail(list[object]):
    def __len__(self) -> int:
        return super().__len__() - 1

    def __iter__(self) -> Iterator[object]:
        return iter(super().__getitem__(slice(None, -1)))


def test_aliased_dictionary_keys_cannot_change_the_declared_shape() -> None:
    case = case_input()
    document = obj(case["document"])
    document[AliasedKey("not-id")] = document.pop("id")
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), page_bytes(), case)


@pytest.mark.parametrize("field", ["pages", "blocks", "bbox"])
def test_list_overrides_cannot_hide_unvalidated_contents(field: str) -> None:
    case = case_input()
    target = block(case) if field == "bbox" else case
    value = target[field]
    assert is_array(value)
    target[field] = ConcealedTail([*value, "concealed invalid entry"])
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), page_bytes(), case)


class OversizedWitnesses(Mapping[str, bytes]):
    def __len__(self) -> int:
        return 1

    def __iter__(self) -> Iterator[str]:
        for number in range(9):
            yield f"page-{number}"
        raise AssertionError("witness snapshot exceeded its item limit")

    def __getitem__(self, _key: str) -> bytes:
        return b"synthetic page"


def test_witness_mapping_snapshot_is_bounded_independently_of_declared_length() -> None:
    with pytest.raises(ValueError, match=ERROR):
        inspect_document_grounding(document_bytes(), OversizedWitnesses(), case_input())


def test_read_only_mapping_witnesses_remain_supported() -> None:
    expected = inspect_document_grounding(document_bytes(), page_bytes(), case_input())
    actual = inspect_document_grounding(
        document_bytes(), MappingProxyType(page_bytes()), case_input()
    )
    assert actual == expected
