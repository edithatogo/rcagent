"""Tests for the bounded SCCT 18-segment coronary arterial schematic validator (Track 18 CM06)."""

from __future__ import annotations

import copy

import pytest

from tools.coronary_schematic import (
    MODEL_ID,
    SCCT_18_SEGMENTS,
    SCHEMA_VERSION,
    evaluate_coronary_schematic,
)
from tools.json_shapes import JsonObject, is_array, require_object


def _segment(
    number: int,
    *,
    segment_id: str | None = None,
    name: str | None = None,
    status: str = "assessed_normal",
    finding: str | None = None,
    source_refs: list[str] | None = None,
) -> JsonObject:
    spec = SCCT_18_SEGMENTS[number]
    return {
        "segment_number": number,
        "segment_id": spec.segment_id if segment_id is None else segment_id,
        "name": spec.name if name is None else name,
        "status": status,
        "finding": finding,
        "source_refs": ["src:ccta-syn-1"] if source_refs is None else source_refs,
    }


def _full_payload(
    *,
    dominance: str = "right",
    geometry_mode: str = "schematic",
    overrides: dict[int, JsonObject] | None = None,
) -> JsonObject:
    segments: list[JsonObject] = []
    for num in range(1, 19):
        if overrides and num in overrides:
            segments.append(overrides[num])
        else:
            segments.append(_segment(num))
    return {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": "coronary_schematic_syn_01",
        "model_id": MODEL_ID,
        "dominance": dominance,
        "geometry_mode": geometry_mode,
        "segments": segments,
        "limitations": ["Synthetic contract fixture only; not clinical imagery."],
    }


class TestEvaluateCoronarySchematic:
    def test_valid_full_18_segment_schematic(self) -> None:
        result = evaluate_coronary_schematic(_full_payload())

        assert result["schema_version"] == SCHEMA_VERSION
        assert result["model_id"] == MODEL_ID
        assert result["dominance"] == "right"
        assert result["geometry_mode"] == "schematic"
        assert result["segment_count"] == 18
        assert result["assessed_normal_count"] == 18
        assert result["finding_present_count"] == 0
        assert result["absent_count"] == 0
        assert result["unassessed_count"] == 0
        assert result["defaulted_to_normal_count"] == 0
        assert result["complete_18_coverage"] is True
        assert result["absent_segment_numbers"] == []
        assert result["score_computed"] is False
        assert result["new_renderer_added"] is False
        assert result["clinical_qualification"] == "none"
        fp = result["result_fingerprint"]
        assert isinstance(fp, str)
        assert fp.startswith("sha256:")
        assert len(fp) == 71

        table = result["markdown_table"]
        assert isinstance(table, str)
        assert "scct:1" in table
        assert "Proximal RCA" in table
        assert "scct:5" in table
        assert "Left main" in table
        assert "scct:18" in table
        assert "Left posterolateral branch" in table

    def test_permutation_invariance(self) -> None:
        payload_a = _full_payload()
        payload_b = copy.deepcopy(payload_a)
        segs = payload_b["segments"]
        assert is_array(segs)
        segs.reverse()
        payload_b["limitations"] = [
            "Second limitation.",
            "Synthetic contract fixture only; not clinical imagery.",
            "Second limitation.",
        ]
        payload_a["limitations"] = [
            "Synthetic contract fixture only; not clinical imagery.",
            "Second limitation.",
        ]
        first_seg_a = payload_a["segments"]
        assert is_array(first_seg_a)
        seg0_a = require_object(first_seg_a[0], context="seg0_a")
        seg0_a["source_refs"] = ["src:a", "src:b"]
        seg17_b = require_object(segs[-1], context="seg17_b")
        seg17_b["source_refs"] = ["src:b", "src:a", "src:b"]

        res_a = evaluate_coronary_schematic(payload_a)
        res_b = evaluate_coronary_schematic(payload_b)
        assert res_a["result_fingerprint"] == res_b["result_fingerprint"]
        assert res_a["markdown_table"] == res_b["markdown_table"]

    def test_distinct_status_counts_and_findings(self) -> None:
        overrides = {
            4: _segment(4, status="absent"),
            9: _segment(9, status="unassessed"),
            10: _segment(10, status="finding_present", finding="Calcified plaque | note\ncheck"),
        }
        result = evaluate_coronary_schematic(
            _full_payload(dominance="co_dominant", overrides=overrides)
        )

        assert result["dominance"] == "co_dominant"
        assert result["assessed_normal_count"] == 15
        assert result["finding_present_count"] == 1
        assert result["absent_count"] == 1
        assert result["unassessed_count"] == 1
        assert result["defaulted_to_normal_count"] == 0
        table = result["markdown_table"]
        assert isinstance(table, str)
        assert "absent" in table
        assert "unassessed" in table
        assert "Calcified plaque \\| note check" in table

    def test_partial_coverage_preserves_absent_segment_numbers(self) -> None:
        payload = _full_payload()
        payload["segments"] = [_segment(1), _segment(5), _segment(6)]
        result = evaluate_coronary_schematic(payload)

        assert result["segment_count"] == 3
        assert result["complete_18_coverage"] is False
        assert result["absent_segment_numbers"] == [
            2,
            3,
            4,
            7,
            8,
            9,
            10,
            11,
            12,
            13,
            14,
            15,
            16,
            17,
            18,
        ]
        assert result["defaulted_to_normal_count"] == 0

    @pytest.mark.parametrize("dominance", ["right", "left", "co_dominant", "unknown"])
    def test_valid_dominance_values(self, dominance: str) -> None:
        result = evaluate_coronary_schematic(_full_payload(dominance=dominance))
        assert result["dominance"] == dominance

    @pytest.mark.parametrize(
        ("bad_id", "match"),
        [
            ("1", "segment_id"),
            ("syntax:1", "segment_id"),
            ("dicom:1", "segment_id"),
            ("scct:2", "segment_id"),
        ],
    )
    def test_rejects_cross_vocabulary_or_bare_segment_ids(self, bad_id: str, match: str) -> None:
        payload = _full_payload(overrides={1: _segment(1, segment_id=bad_id)})
        with pytest.raises(ValueError, match=match):
            evaluate_coronary_schematic(payload)

    @pytest.mark.parametrize("extra_key", ["grafts", "stents", "collaterals", "anomalous_origins"])
    def test_rejects_unsupported_top_level_fields(self, extra_key: str) -> None:
        payload = _full_payload()
        payload[extra_key] = []
        with pytest.raises(ValueError, match="keys must equal"):
            evaluate_coronary_schematic(payload)

    def test_rejects_non_schematic_geometry_mode(self) -> None:
        with pytest.raises(ValueError, match="geometry_mode"):
            evaluate_coronary_schematic(_full_payload(geometry_mode="measured"))

    def test_rejects_invalid_dominance(self) -> None:
        with pytest.raises(ValueError, match="dominance"):
            evaluate_coronary_schematic(_full_payload(dominance="super_right"))

    def test_rejects_wrong_schema_and_model_and_fixture_id(self) -> None:
        bad_schema = _full_payload()
        bad_schema["schema_version"] = "wrong"
        with pytest.raises(ValueError, match="schema_version"):
            evaluate_coronary_schematic(bad_schema)

        bad_model = _full_payload()
        bad_model["model_id"] = "syntax-2005"
        with pytest.raises(ValueError, match="model_id"):
            evaluate_coronary_schematic(bad_model)

        bad_id = _full_payload()
        bad_id["fixture_id"] = "bad id!"
        with pytest.raises(ValueError, match="fixture_id"):
            evaluate_coronary_schematic(bad_id)

    def test_rejects_duplicate_and_invalid_segment_numbers(self) -> None:
        dup = _full_payload()
        dup["segments"] = [_segment(1), _segment(1)]
        with pytest.raises(ValueError, match="duplicate segment_number"):
            evaluate_coronary_schematic(dup)

        empty = _full_payload()
        empty["segments"] = []
        with pytest.raises(ValueError, match="non-empty list"):
            evaluate_coronary_schematic(empty)

        bool_num = _full_payload()
        bool_seg = _segment(1)
        bool_seg["segment_number"] = True
        bool_num["segments"] = [bool_seg]
        with pytest.raises(ValueError, match="between 1 and 18"):
            evaluate_coronary_schematic(bool_num)

        out_of_range = _full_payload()
        oor_seg = _segment(1)
        oor_seg["segment_number"] = 19
        out_of_range["segments"] = [oor_seg]
        with pytest.raises(ValueError, match="between 1 and 18"):
            evaluate_coronary_schematic(out_of_range)

    def test_rejects_mismatched_anatomical_name(self) -> None:
        payload = _full_payload(overrides={1: _segment(1, name="Mid RCA")})
        with pytest.raises(ValueError, match="segment name"):
            evaluate_coronary_schematic(payload)

    def test_rejects_inconsistent_finding_and_status(self) -> None:
        missing_finding = _full_payload(
            overrides={1: _segment(1, status="finding_present", finding=None)}
        )
        with pytest.raises(ValueError, match="finding_present"):
            evaluate_coronary_schematic(missing_finding)

        unexpected_finding = _full_payload(
            overrides={1: _segment(1, status="assessed_normal", finding="should be null")}
        )
        with pytest.raises(ValueError, match="must be null"):
            evaluate_coronary_schematic(unexpected_finding)

        bad_status = _full_payload(overrides={1: _segment(1, status="normal")})
        with pytest.raises(ValueError, match="status"):
            evaluate_coronary_schematic(bad_status)

    def test_rejects_empty_source_refs_and_limitations(self) -> None:
        no_refs = _full_payload(overrides={1: _segment(1, source_refs=[])})
        with pytest.raises(ValueError, match="source_refs"):
            evaluate_coronary_schematic(no_refs)

        no_limits = _full_payload()
        no_limits["limitations"] = []
        with pytest.raises(ValueError, match="limitations"):
            evaluate_coronary_schematic(no_limits)

    def test_fingerprint_changes_when_status_changes(self) -> None:
        res_normal = evaluate_coronary_schematic(_full_payload())
        res_absent = evaluate_coronary_schematic(
            _full_payload(overrides={18: _segment(18, status="absent")})
        )
        assert res_normal["result_fingerprint"] != res_absent["result_fingerprint"]
