"""Literal table topology must survive projection without invented cell boxes."""

from __future__ import annotations

import copy
import json
from hashlib import sha256

import pytest

from tools import doclang_projection as projection
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object


def _cell(row: int, col: int, text: str) -> JsonObject:
    return {
        "row_span": 1,
        "col_span": 1,
        "start_row_offset_idx": row,
        "end_row_offset_idx": row + 1,
        "start_col_offset_idx": col,
        "end_col_offset_idx": col + 1,
        "text": text,
        "column_header": row == 0,
        "row_header": False,
        "row_section": False,
        "fillable": False,
    }


def _document() -> JsonObject:
    # Authored observations follow the pinned upstream 2.109.0 export schema.
    # These bytes are not an executed OCR or image-alignment observation.
    rows = (
        ("Person", "Value", "Unit", "Recorded"),
        ("[Patient A]", "5", "mg", "2026-12-20"),
        ("[Patient B]", "", "µg", "not given"),
    )
    grid = [
        [_cell(row, col, text) for col, text in enumerate(values)]
        for row, values in enumerate(rows)
    ]
    table: JsonObject = {
        "self_ref": "#/tables/0",
        "parent": {"$ref": "#/body"},
        "children": [],
        "content_layer": "body",
        "label": "table",
        "prov": [
            {
                "page_no": 1,
                "bbox": {
                    "l": 10.0,
                    "t": 20.0,
                    "r": 500.0,
                    "b": 300.0,
                    "coord_origin": "TOPLEFT",
                },
                "charspan": [0, 0],
            }
        ],
        "captions": [],
        "references": [],
        "footnotes": [],
        "data": {
            "table_cells": [cell for row in grid for cell in row],
            "num_rows": 3,
            "num_cols": 4,
            "orientation": "rot_0",
            "grid": copy.deepcopy(grid),
        },
        "annotations": [],
    }
    return {
        "schema_name": "DoclingDocument",
        "version": "1.12.0",
        "name": "Authored table",
        "furniture": {
            "self_ref": "#/furniture",
            "children": [],
            "content_layer": "furniture",
            "name": "_root_",
            "label": "unspecified",
        },
        "body": {
            "self_ref": "#/body",
            "children": [{"$ref": "#/tables/0"}],
            "content_layer": "body",
            "name": "_root_",
            "label": "unspecified",
        },
        "groups": [],
        "texts": [],
        "pictures": [],
        "tables": [table],
        "key_value_items": [],
        "form_items": [],
        "pages": {"1": {"size": {"width": 512.0, "height": 512.0}, "page_no": 1}},
    }


def _rows(value: object) -> list[object]:
    assert is_array(value)
    return value


def _table(document: JsonObject) -> JsonObject:
    return require_object(_rows(document["tables"])[0], context="test table")


def _data(document: JsonObject) -> JsonObject:
    return require_object(_table(document)["data"], context="test table data")


def _project(document: JsonObject, *, version: str = "1.1") -> projection.ProjectionReceipt:
    original, page = b"authored document witness", b"authored page witness"
    export = json.dumps(document, ensure_ascii=False, allow_nan=False).encode()
    profile: JsonObject = {
        "schema_version": f"doclang-projection-profile-{version}",
        "case_id": "table-projection",
        "privacy_mode": "generated-synthetic-only",
        "transform": projection.TRANSFORM,
        "source_width_px": 1024,
        "source_height_px": 1024,
        "doclang_resolution": 512,
        "document_sha256": sha256(original).hexdigest(),
        "page_sha256": sha256(page).hexdigest(),
        "export_sha256": sha256(export).hexdigest(),
    }
    return projection.project_doclang_page(
        original,
        page,
        export,
        profile=profile,
        expected_profile_fingerprint=fingerprint(profile),
    )


def test_literal_cells_and_empty_slot_have_fresh_offsets_without_cell_geometry() -> None:
    document = _document()
    original = copy.deepcopy(document)
    result = _project(document)
    assert document == original
    assert result["schema_version"] == "doclang-projection-1.1"
    assert result["derived_text"] == (
        "Person\tValue\tUnit\tRecorded\n"
        "[Patient A]\t5\tmg\t2026-12-20\n"
        "[Patient B]\t\tµg\tnot given"
    )
    tables = _rows(result.get("tables"))
    table = require_object(tables[0], context="projected table")
    assert table["source_bbox"] == [20, 40, 1000, 600]
    assert (table["num_rows"], table["num_cols"], table["grid_slots"]) == (3, 4, 12)
    cells = [require_object(value, context="cell") for value in _rows(table["cells"])]
    assert len(cells) == 12
    for cell in cells:
        start, end = cell["start_byte"], cell["end_byte"]
        assert isinstance(start, int)
        assert isinstance(end, int)
        assert result["derived_text"].encode()[start:end].decode() == cell["text"]
        assert cell["source_bbox"] is None
        assert cell["doclang_bbox"] is None
    assert cells[9]["text"] == ""
    assert cells[9]["start_byte"] == cells[9]["end_byte"]
    assert result["model_execution_observed"] is False
    assert result["prequantised_geometry_recovered"] is False


def test_tables_require_explicit_new_profile() -> None:
    with pytest.raises(ValueError, match=f"^{projection.ERROR}$"):
        _project(_document(), version="1.0")


def test_cell_locations_are_only_supplied_locations() -> None:
    document = _document()
    data = _data(document)
    cell = require_object(_rows(data["table_cells"])[0], context="cell")
    cell["bbox"] = {
        "l": 12.5,
        "t": 25.5,
        "r": 90.25,
        "b": 40.75,
        "coord_origin": "TOPLEFT",
    }
    _rows(_rows(data["grid"])[0])[0] = copy.deepcopy(cell)
    table = require_object(_rows(_project(document).get("tables"))[0], context="table")
    first = require_object(_rows(table["cells"])[0], context="cell")
    assert first["doclang_bbox"] == [12.5, 25.5, 90.25, 40.75]
    assert first["source_bbox"] == [25, 51, 181, 82]


@pytest.mark.parametrize(
    "mutation",
    [
        "overlap",
        "gap",
        "span",
        "grid",
        "out_of_bounds",
        "rich",
        "fillable",
        "rotated",
        "huge",
        "empty",
        "caption",
        "nonliteral",
        "cell_outside_table",
        "boolean_offset",
        "row_span",
        "flag_type",
        "no_provenance",
        "table_page",
        "table_span_start",
        "table_span_end",
        "grid_rows",
        "grid_cols",
        "blank_table",
        "table_identity",
        "table_parent",
        "table_layer",
        "table_label",
        "grid_budget",
        "grid_boolean",
        "outside_top",
        "outside_right",
        "outside_bottom",
    ],
)
def test_ambiguous_or_unsupported_tables_reject(mutation: str) -> None:
    document = _document()
    data = _data(document)
    cells = _rows(data["table_cells"])
    first = require_object(cells[0], context="cell")
    if mutation == "overlap":
        cells.append(copy.deepcopy(first))
    elif mutation == "gap":
        cells.pop()
    elif mutation == "span":
        first["col_span"] = 2
    elif mutation == "grid":
        require_object(_rows(_rows(data["grid"])[0])[0], context="grid cell")["text"] = "wrong"
    elif mutation == "out_of_bounds":
        first["end_col_offset_idx"] = 5
    elif mutation == "rich":
        first["ref"] = {"$ref": "#/groups/0"}
    elif mutation == "fillable":
        first["fillable"] = True
    elif mutation == "rotated":
        data["orientation"] = "rot_90"
    elif mutation == "huge":
        data["num_rows"] = 1_000_000
    elif mutation == "empty":
        data["table_cells"] = []
    elif mutation == "caption":
        _table(document)["captions"] = [{"$ref": "#/texts/0"}]
    elif mutation == "nonliteral":
        _table(document)["annotations"] = [{"kind": "description", "text": "inferred"}]
    elif mutation == "cell_outside_table":
        first["bbox"] = {"l": 0, "t": 0, "r": 20, "b": 30, "coord_origin": "TOPLEFT"}
    elif mutation == "boolean_offset":
        first["start_row_offset_idx"] = False
    elif mutation == "row_span":
        first["row_span"] = 2
    elif mutation == "flag_type":
        first["column_header"] = 1
    elif mutation == "no_provenance":
        _table(document)["prov"] = []
    elif mutation == "table_page":
        require_object(_rows(_table(document)["prov"])[0], context="prov")["page_no"] = 2
    elif mutation in ("table_span_start", "table_span_end"):
        require_object(_rows(_table(document)["prov"])[0], context="prov")["charspan"] = (
            [1, 0] if mutation == "table_span_start" else [0, 1]
        )
    elif mutation == "grid_rows":
        _rows(data["grid"]).pop()
    elif mutation == "grid_cols":
        _rows(_rows(data["grid"])[0]).pop()
    elif mutation == "blank_table":
        for value in cells:
            require_object(value, context="cell")["text"] = ""
    elif mutation == "table_identity":
        _table(document)["self_ref"] = "#/tables/1"
    elif mutation == "table_parent":
        _table(document)["parent"] = {"$ref": "#/groups/0"}
    elif mutation == "table_layer":
        _table(document)["content_layer"] = "furniture"
    elif mutation == "table_label":
        _table(document)["label"] = "picture"
    elif mutation == "grid_budget":
        data.update(num_rows=8, num_cols=9)
    elif mutation == "grid_boolean":
        require_object(_rows(_rows(data["grid"])[0])[0], context="cell")["column_header"] = 1
    else:
        box: JsonObject = {"l": 10, "t": 20, "r": 500, "b": 300, "coord_origin": "TOPLEFT"}
        box[{"outside_top": "t", "outside_right": "r", "outside_bottom": "b"}[mutation]] = {
            "outside_top": 19,
            "outside_right": 501,
            "outside_bottom": 301,
        }[mutation]
        first["bbox"] = box
    with pytest.raises(ValueError, match=f"^{projection.ERROR}$"):
        _project(document)


def test_spanned_cell_is_not_repeated_in_derived_text() -> None:
    document = _document()
    data = _data(document)
    cells = _rows(data["table_cells"])
    first = require_object(cells[0], context="cell")
    first.update(text="Merged header", col_span=2, end_col_offset_idx=2)
    cells.pop(1)
    row = _rows(_rows(data["grid"])[0])
    row[0], row[1] = copy.deepcopy(first), copy.deepcopy(first)
    result = _project(document)
    assert result["derived_text"].count("Merged header") == 1
    assert result["derived_text"].startswith("Merged header\t\tUnit\tRecorded\n")
    table = require_object(_rows(result.get("tables"))[0], context="table")
    assert len(_rows(table["cells"])) == 11
    assert table["grid_slots"] == 12


def test_mixed_body_order_preserves_global_cell_offsets() -> None:
    document = _document()
    document["texts"] = [
        {
            "self_ref": "#/texts/0",
            "parent": {"$ref": "#/body"},
            "children": [],
            "content_layer": "body",
            "label": "text",
            "prov": [
                {
                    "page_no": 1,
                    "bbox": {"l": 10, "t": 2, "r": 40, "b": 10, "coord_origin": "TOPLEFT"},
                    "charspan": [0, 6],
                }
            ],
            "orig": "Before",
            "text": "Before",
        }
    ]
    body = require_object(document["body"], context="body")
    body["children"] = [{"$ref": "#/texts/0"}, {"$ref": "#/tables/0"}]
    result = _project(document)
    table = require_object(_rows(result.get("tables"))[0], context="table")
    first = require_object(_rows(table["cells"])[0], context="cell")
    assert result["derived_text"].startswith("Before\nPerson\t")
    assert table["start_byte"] == first["start_byte"] == 7
    body["children"] = [{"$ref": "#/tables/0"}, {"$ref": "#/texts/0"}]
    reversed_result = _project(document)
    reversed_table = require_object(_rows(reversed_result.get("tables"))[0], context="table")
    assert reversed_result["derived_text"].endswith("\nBefore")
    assert reversed_table["start_byte"] == 0


def test_raw_cell_permutation_keeps_grid_order_and_original_references() -> None:
    document = _document()
    expected = _project(document)["derived_text"]
    _rows(_data(document)["table_cells"]).reverse()
    result = _project(document)
    assert result["derived_text"] == expected
    table = require_object(_rows(result.get("tables"))[0], context="table")
    first = require_object(_rows(table["cells"])[0], context="cell")
    assert first["source_ref"] == "#/tables/0/data/table_cells/11"


@pytest.mark.parametrize("text", ["µg", "e\u0301", "line\nbreak", "inside\ttab"])
def test_literal_cell_text_is_not_repaired(text: str) -> None:
    document = _document()
    data = _data(document)
    cell = require_object(_rows(data["table_cells"])[6], context="cell")
    cell["text"] = text
    _rows(_rows(data["grid"])[1])[2] = copy.deepcopy(cell)
    result = _project(document)
    table = require_object(_rows(result.get("tables"))[0], context="table")
    projected = require_object(_rows(table["cells"])[6], context="cell")
    start, end = projected["start_byte"], projected["end_byte"]
    assert isinstance(start, int)
    assert isinstance(end, int)
    assert result["derived_text"].encode()[start:end].decode() == text
