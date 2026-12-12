"""Discriminate projection, identity, body order and UTF-8 span contracts."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from typing import TypeAlias

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools import doclang_projection as projection
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

ROOT = Path(__file__).parents[1]
Witnesses: TypeAlias = tuple[bytes, bytes, bytes, JsonObject]


def _load(path: str) -> JsonObject:
    value: object = json.loads((ROOT / path).read_text(encoding="utf-8"))
    return require_object(value, context="test fixture")


@pytest.fixture
def witnesses() -> Witnesses:
    fixture = _load("tests/fixtures/doclang-projection.json")
    return (
        (ROOT / "tests/fixtures/native-document/source.pdf").read_bytes(),
        (ROOT / "tests/fixtures/native-document/input-page-1.png").read_bytes(),
        (
            ROOT / "evaluation/results/granite-docling-500m-20261202/outputs/docling-document.json"
        ).read_bytes(),
        require_object(fixture["profile"], context="profile"),
    )


def _project(witnesses: Witnesses) -> projection.ProjectionReceipt:
    original, page, export, profile = witnesses
    return projection.project_doclang_page(
        original, page, export, profile=profile, expected_profile_fingerprint=fingerprint(profile)
    )


def _export(witnesses: Witnesses) -> JsonObject:
    value: object = json.loads(witnesses[2])
    return require_object(value, context="export")


def _rows(value: object) -> list[object]:
    if not is_array(value):
        raise ValueError("test needs an array")
    return value


def _rebind(witnesses: Witnesses, value: object) -> Witnesses:
    raw = json.dumps(value, ensure_ascii=False, allow_nan=True).encode()
    profile = dict(witnesses[3])
    profile["export_sha256"] = sha256(raw).hexdigest()
    return witnesses[0], witnesses[1], raw, profile


def _set(value: object, path: tuple[str | int, ...], replacement: object) -> None:
    owner = value
    for key in path[:-1]:
        owner = (
            _rows(owner)[key]
            if isinstance(key, int)
            else require_object(owner, context="path")[key]
        )
    last = path[-1]
    if isinstance(last, int):
        _rows(owner)[last] = replacement
    else:
        require_object(owner, context="path")[last] = replacement


def test_archived_projection_matches_frozen_literal_reference(witnesses: Witnesses) -> None:
    before = deepcopy(witnesses)
    result = _project(witnesses)
    reference = _load("tests/fixtures/doclang-projection.json")
    items = result["items_in_body_order"]
    assert result["derived_text"] == reference["expected_text"]
    assert [item["source_bbox"] for item in items] == reference["expected_boxes"]
    assert [[item["start_byte"], item["end_byte"]] for item in items] == reference["expected_spans"]
    assert [item["source_ref"] for item in items] == reference["expected_order"]
    assert result["grounding"]["original_byte_identity_verified"] is True
    assert result["grounding"]["derived_span_identity_verified"] is True
    assert result["source_dimensions_verified"] is False
    assert result["model_execution_observed"] is False
    assert result["prequantised_geometry_recovered"] is False
    assert result["grounding"]["transcription_verified"] is False
    assert result["result_fingerprint"] == fingerprint(
        {k: v for k, v in result.items() if k != "result_fingerprint"}
    )
    assert witnesses == before


def test_raw_array_permutation_with_stale_pointers_rejects(witnesses: Witnesses) -> None:
    value = _export(witnesses)
    value["texts"] = list(reversed(_rows(value["texts"])))
    with pytest.raises(ValueError, match=f"^{projection.ERROR}$"):
        _project(_rebind(witnesses, value))


def test_consistent_array_permutation_preserves_body_semantics(witnesses: Witnesses) -> None:
    value = _export(witnesses)
    value["texts"] = list(reversed(_rows(value["texts"])))
    for index, item in enumerate(_rows(value["texts"])):
        require_object(item, context="item")["self_ref"] = f"#/texts/{index}"
    _set(value, ("body", "children"), [{"$ref": "#/texts/1"}, {"$ref": "#/texts/0"}])
    result = _project(_rebind(witnesses, value))
    original = _project(witnesses)
    assert result["derived_text"] == original["derived_text"]
    assert [
        {k: v for k, v in item.items() if k != "source_ref"}
        for item in result["items_in_body_order"]
    ] == [
        {k: v for k, v in item.items() if k != "source_ref"}
        for item in original["items_in_body_order"]
    ]
    assert [item["source_ref"] for item in result["items_in_body_order"]] == [
        "#/texts/1",
        "#/texts/0",
    ]
    assert result["export_sha256"] != original["export_sha256"]


def test_body_order_changes_derived_spans_without_claiming_chronology(witnesses: Witnesses) -> None:
    value = _export(witnesses)
    body = require_object(value["body"], context="body")
    body["children"] = list(reversed(_rows(body["children"])))
    result = _project(_rebind(witnesses, value))
    assert result["derived_text"] == "[RN B] gave 12 mg.\n[Case ID]"
    assert result["items_in_body_order"][0]["source_bbox"] == [38, 126, 122, 141]
    assert result["grounding"]["reading_order_verified"] is False


def test_multibyte_text_gets_fresh_byte_offsets(witnesses: Witnesses) -> None:
    value = _export(witnesses)
    _set(value, ("texts", 0, "text"), "Café 🩺")
    _set(value, ("texts", 0, "orig"), "Café 🩺")
    _set(value, ("texts", 0, "prov", 0, "charspan"), [0, 6])
    result = _project(_rebind(witnesses, value))
    first, second = result["items_in_body_order"]
    assert (first["start_byte"], first["end_byte"], second["start_byte"]) == (0, 10, 11)
    for block in result["grounding"]["blocks"]:
        span = block["evidence"]
        assert (
            result["derived_text"].encode()[span["start_byte"] : span["end_byte"]].decode()
            == span["text"]
        )


def test_fractional_coordinates_round_outward(witnesses: Witnesses) -> None:
    value = _export(witnesses)
    _set(
        value,
        ("texts", 0, "prov", 0, "bbox"),
        {
            "l": 0.25,
            "t": 0.25,
            "r": 1.25,
            "b": 1.5,
            "coord_origin": "TOPLEFT",
        },
    )
    assert _project(_rebind(witnesses, value))["items_in_body_order"][0]["source_bbox"] == [
        0,
        0,
        2,
        2,
    ]


@given(width=st.integers(1, 1_000_000), height=st.integers(1, 1_000_000))
def test_full_frame_projects_to_full_declared_page(width: int, height: int) -> None:
    original = b"invented original"
    page = b"invented page witness; dimensions declared, not decoded"
    value = _load("evaluation/results/granite-docling-500m-20261202/outputs/docling-document.json")
    for item in _rows(value["texts"]):
        _set(
            item,
            ("prov", 0, "bbox"),
            {"l": 0, "t": 0, "r": 512, "b": 512, "coord_origin": "TOPLEFT"},
        )
    profile = dict(
        require_object(
            _load("tests/fixtures/doclang-projection.json")["profile"], context="profile"
        )
    )
    profile.update(
        source_width_px=width,
        source_height_px=height,
        document_sha256=sha256(original).hexdigest(),
        page_sha256=sha256(page).hexdigest(),
    )
    result = _project(_rebind((original, page, b"", profile), value))
    assert all(
        item["source_bbox"] == [0, 0, width, height] for item in result["items_in_body_order"]
    )


EXPORT_MUTATIONS: list[tuple[tuple[str | int, ...], object]] = [
    (("schema_name",), "OtherDocument"),
    (("version",), "1.13.0"),
    (("name",), ""),
    (("body", "self_ref"), "#/furniture"),
    (("body", "content_layer"), "furniture"),
    (("body", "name"), "changed"),
    (("body", "label"), "text"),
    (("body", "children"), []),
    (("body", "children"), [{"$ref": "#/texts/0"}, {"$ref": "#/texts/0"}]),
    (("body", "children", 0), {"$ref": "#/missing"}),
    (("furniture", "children"), [{"$ref": "#/texts/0"}]),
    (("groups",), [{}]),
    (("pictures",), [{}]),
    (("tables",), [{}]),
    (("key_value_items",), [{}]),
    (("form_items",), [{}]),
    (("pages", "1", "page_no"), True),
    (("pages", "1", "page_no"), 2),
    (("pages", "1", "size", "height"), 384),
    (("texts",), []),
    (("texts",), {}),
    (("texts", 1, "self_ref"), "#/texts/0"),
    (("texts", 0, "text"), "changed"),
    (("texts", 0, "text"), ""),
    (("texts", 0, "parent"), {"$ref": "#/furniture"}),
    (("texts", 0, "children"), [{"$ref": "#/texts/1"}]),
    (("texts", 0, "content_layer"), "furniture"),
    (("texts", 0, "label"), "picture"),
    (("texts", 0, "prov"), []),
    (("texts", 0, "prov", 0, "page_no"), 2),
    (("texts", 0, "prov", 0, "charspan"), [1, 9]),
    (("texts", 0, "prov", 0, "charspan"), [0, 8]),
    (("texts", 0, "prov", 0, "charspan"), [False, 9]),
    (("texts", 0, "prov", 0, "charspan"), [0]),
    (("texts", 0, "prov", 0, "bbox", "coord_origin"), "BOTTOMLEFT"),
    (("texts", 0, "prov", 0, "bbox", "l"), -1),
    (("texts", 0, "prov", 0, "bbox", "l"), 77),
    (("texts", 0, "prov", 0, "bbox", "t"), 79),
    (("texts", 0, "prov", 0, "bbox", "r"), 513),
    (("texts", 0, "prov", 0, "bbox", "r"), True),
    (("texts", 0, "prov", 0, "bbox", "r"), "77"),
    (("texts", 0, "prov", 0, "bbox", "r"), float("inf")),
    (("texts", 0, "prov", 0, "bbox", "r"), float("nan")),
]


@pytest.mark.parametrize(("path", "replacement"), EXPORT_MUTATIONS)
def test_unsupported_or_ambiguous_exports_reject(
    witnesses: Witnesses, path: tuple[str | int, ...], replacement: object
) -> None:
    value = _export(witnesses)
    _set(value, path, replacement)
    with pytest.raises(ValueError, match=f"^{projection.ERROR}$"):
        _project(_rebind(witnesses, value))


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("schema_version", "other"),
        ("privacy_mode", "clinical"),
        ("transform", "crop"),
        ("source_width_px", True),
        ("source_height_px", 0),
        ("source_height_px", 1_000_001),
        ("doclang_resolution", 1024),
        ("case_id", ""),
        ("case_id", "x" * 129),
        ("page_sha256", "0" * 64),
        ("document_sha256", "0" * 64),
        ("export_sha256", "0" * 64),
    ],
)
def test_profile_rejections(witnesses: Witnesses, key: str, value: object) -> None:
    witnesses[3][key] = value
    with pytest.raises(ValueError, match=f"^{projection.ERROR}$"):
        _project(witnesses)


@pytest.mark.parametrize("index", [0, 1, 2])
def test_changed_byte_witness_rejects(witnesses: Witnesses, index: int) -> None:
    raw = list(witnesses[:3])
    raw[index] += b"changed"
    with pytest.raises(ValueError, match=f"^{projection.ERROR}$"):
        _project((raw[0], raw[1], raw[2], witnesses[3]))


def test_duplicate_json_key_and_oversized_export_reject(witnesses: Witnesses) -> None:
    for raw in [
        b'{"schema_name":"a","schema_name":"b"}',
        b" " * (projection.MAX_EXPORT_BYTES + 1),
        b"{",
        b"[]",
    ]:
        profile = dict(witnesses[3], export_sha256=sha256(raw).hexdigest())
        with pytest.raises(ValueError, match=f"^{projection.ERROR}$"):
            _project((witnesses[0], witnesses[1], raw, profile))


def test_stale_fingerprint_and_custom_values_reject(witnesses: Witnesses) -> None:
    class PretendString(str):
        __slots__ = ()

        def __eq__(self, _other: object) -> bool:
            pytest.fail("custom equality must not execute")

    profile = dict(witnesses[3])
    original_pin = fingerprint(profile)
    profile["source_width_px"] = 513
    with pytest.raises(ValueError, match=f"^{projection.ERROR}$"):
        projection.project_doclang_page(
            *witnesses[:3], profile=profile, expected_profile_fingerprint=original_pin
        )
    profile["case_id"] = PretendString("synthetic")
    with pytest.raises(ValueError, match=f"^{projection.ERROR}$"):
        projection.project_doclang_page(
            *witnesses[:3],
            profile=profile,
            expected_profile_fingerprint=PretendString(original_pin),
        )
