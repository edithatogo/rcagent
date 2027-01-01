"""Tests for the bounded AHA 17-segment LV polar map validator (Track 18 CM07)."""

from __future__ import annotations

import copy
import math

import pytest

from tools.json_shapes import JsonObject, is_array, require_object
from tools.lv_polar_map import (
    AHA_17_SEGMENTS,
    MODEL_ID,
    SCHEMA_VERSION,
    evaluate_lv_polar_map,
)


def _segment(
    number: int,
    *,
    name: str | None = None,
    status: str = "observed",
    value: float | None = 1.0,
    source_refs: list[str] | None = None,
) -> JsonObject:
    spec = AHA_17_SEGMENTS[number]
    return {
        "segment_number": number,
        "segment_id": spec.segment_id,
        "name": spec.name if name is None else name,
        "status": status,
        "value": value,
        "source_refs": ["src:echo-1"] if source_refs is None else source_refs,
    }


def _full_payload(*, overrides: dict[int, JsonObject] | None = None) -> JsonObject:
    segments: list[JsonObject] = []
    for num in range(1, 18):
        if overrides and num in overrides:
            segments.append(overrides[num])
        else:
            segments.append(_segment(num, value=float(num)))
    return {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": "lv_polar_synthetic_01",
        "model_id": MODEL_ID,
        "view_orientation": "anterior_top_septal_left",
        "legend": {
            "label": "Synthetic wall-motion index",
            "unit": "score_unit",
            "min_value": 0.0,
            "max_value": 20.0,
            "missing_encoding": "hatched_gray_no_default",
        },
        "segments": segments,
        "limitations": ["Synthetic contract fixture only; not clinical imagery."],
    }


class TestEvaluateLvPolarMap:
    def test_valid_full_17_segment_map_produces_canonical_output(self) -> None:
        result = evaluate_lv_polar_map(_full_payload())

        assert result["schema_version"] == SCHEMA_VERSION
        assert result["model_id"] == MODEL_ID
        assert result["segment_count"] == 17
        assert result["observed_count"] == 17
        assert result["missing_count"] == 0
        assert result["unassessed_count"] == 0
        assert result["defaulted_to_normal_count"] == 0
        assert result["complete_17_coverage"] is True
        assert result["vascular_territory_inferred"] is False
        assert result["new_renderer_added"] is False
        assert result["clinical_qualification"] == "none"
        assert result["view_orientation"] == "anterior_top_septal_left"
        assert isinstance(result["result_fingerprint"], str)
        assert result["result_fingerprint"].startswith("sha256:")
        assert len(result["result_fingerprint"]) == 71

        table = result["markdown_table"]
        assert isinstance(table, str)
        assert "basal anterior" in table
        assert "apex" in table
        assert "score_unit" in table

    def test_permutation_invariance_of_fingerprint_and_table(self) -> None:
        payload_a = _full_payload()
        payload_b = copy.deepcopy(payload_a)
        raw_segments = payload_b["segments"]
        assert isinstance(raw_segments, list)
        raw_segments.reverse()

        result_a = evaluate_lv_polar_map(payload_a)
        result_b = evaluate_lv_polar_map(payload_b)

        assert result_a["result_fingerprint"] == result_b["result_fingerprint"]
        assert result_a["markdown_table"] == result_b["markdown_table"]
        assert result_a["segments"] == result_b["segments"]

    def test_missing_and_unassessed_segments_never_default_to_normal(self) -> None:
        payload = _full_payload(
            overrides={
                3: _segment(3, status="missing", value=None),
                17: _segment(17, status="unassessed", value=None),
            }
        )
        result = evaluate_lv_polar_map(payload)

        assert result["segment_count"] == 17
        assert result["observed_count"] == 15
        assert result["missing_count"] == 1
        assert result["unassessed_count"] == 1
        assert result["defaulted_to_normal_count"] == 0
        assert result["complete_17_coverage"] is True

        segments = result["segments"]
        assert is_array(segments)
        seg3 = require_object(segments[2], context="seg3")
        seg17 = require_object(segments[16], context="seg17")
        assert seg3["value"] is None
        assert seg3["status"] == "missing"
        assert seg17["value"] is None
        assert seg17["status"] == "unassessed"
        table = result["markdown_table"]
        assert isinstance(table, str)
        assert "missing" in table
        assert "unassessed" in table

    def test_partial_subset_marks_incomplete_coverage_without_inventing_segments(self) -> None:
        payload = _full_payload()
        payload["segments"] = [_segment(1, value=2.0), _segment(13, value=3.0)]

        result = evaluate_lv_polar_map(payload)
        assert result["segment_count"] == 2
        assert result["observed_count"] == 2
        assert result["complete_17_coverage"] is False
        assert result["absent_segment_numbers"] == [
            2,
            3,
            4,
            5,
            6,
            7,
            8,
            9,
            10,
            11,
            12,
            14,
            15,
            16,
            17,
        ]

    def test_polar_geometry_matches_aha_counterclockwise_orientation(self) -> None:
        result = evaluate_lv_polar_map(_full_payload())
        segments = result["segments"]
        assert is_array(segments)

        seg1 = require_object(segments[0], context="seg1")
        seg2 = require_object(segments[1], context="seg2")
        seg4 = require_object(segments[3], context="seg4")
        seg13 = require_object(segments[12], context="seg13")
        seg14 = require_object(segments[13], context="seg14")
        seg17 = require_object(segments[16], context="seg17")
        assert seg1["ring"] == "basal"
        assert seg1["start_deg"] == 330
        assert seg1["end_deg"] == 30
        assert seg2["start_deg"] == 270
        assert seg2["end_deg"] == 330
        assert seg4["start_deg"] == 150
        assert seg4["end_deg"] == 210
        assert seg13["ring"] == "apical"
        assert seg13["start_deg"] == 315
        assert seg13["end_deg"] == 45
        assert seg14["start_deg"] == 225
        assert seg14["end_deg"] == 315
        assert seg17["ring"] == "apical_cap"
        assert seg17["start_deg"] == 0
        assert seg17["end_deg"] == 360

    def test_rejects_wrong_schema_version_or_model_id(self) -> None:
        bad_schema = _full_payload()
        bad_schema["schema_version"] = "wrong"
        with pytest.raises(ValueError, match="schema_version"):
            evaluate_lv_polar_map(bad_schema)

        bad_model = _full_payload()
        bad_model["model_id"] = "scct-18-segment-coronary-2026"
        with pytest.raises(ValueError, match="model_id"):
            evaluate_lv_polar_map(bad_model)

    def test_rejects_duplicate_or_out_of_range_segment_numbers(self) -> None:
        dup = _full_payload()
        segs = dup["segments"]
        assert isinstance(segs, list)
        segs[1] = _segment(1, value=2.0)
        with pytest.raises(ValueError, match="duplicate segment_number"):
            evaluate_lv_polar_map(dup)

        oor = _full_payload()
        oor["segments"] = [
            {
                "segment_number": 18,
                "segment_id": "aha17:18",
                "name": "unknown",
                "status": "observed",
                "value": 1.0,
                "source_refs": ["src:1"],
            }
        ]
        with pytest.raises(ValueError, match="segment_number must be an integer between 1 and 17"):
            evaluate_lv_polar_map(oor)

    def test_rejects_mismatched_segment_id_or_name(self) -> None:
        bad_id = _full_payload(
            overrides={
                1: {
                    "segment_number": 1,
                    "segment_id": "scct:1",
                    "name": "basal anterior",
                    "status": "observed",
                    "value": 1.0,
                    "source_refs": ["src:1"],
                }
            }
        )
        with pytest.raises(ValueError, match="segment_id"):
            evaluate_lv_polar_map(bad_id)

        bad_name = _full_payload(overrides={1: _segment(1, name="basal inferior")})
        with pytest.raises(ValueError, match="segment name"):
            evaluate_lv_polar_map(bad_name)

    def test_rejects_inconsistent_status_value_and_non_finite_or_out_of_range(self) -> None:
        obs_none = _full_payload(overrides={1: _segment(1, status="observed", value=None)})
        with pytest.raises(ValueError, match="observed segment requires a numeric value"):
            evaluate_lv_polar_map(obs_none)

        miss_val = _full_payload(overrides={1: _segment(1, status="missing", value=1.0)})
        with pytest.raises(ValueError, match="missing/unassessed segment value must be null"):
            evaluate_lv_polar_map(miss_val)

        nan_val = _full_payload(overrides={1: _segment(1, status="observed", value=math.nan)})
        with pytest.raises(ValueError, match="finite number"):
            evaluate_lv_polar_map(nan_val)

        bool_val = _full_payload(overrides={1: _segment(1, status="observed", value=True)})
        with pytest.raises(ValueError, match="finite number"):
            evaluate_lv_polar_map(bool_val)

        out_of_legend = _full_payload(overrides={1: _segment(1, status="observed", value=25.0)})
        with pytest.raises(ValueError, match="outside legend range"):
            evaluate_lv_polar_map(out_of_legend)

    def test_rejects_invalid_legend_orientation_extra_keys_and_empty_segments(self) -> None:
        bad_orient = _full_payload()
        bad_orient["view_orientation"] = "unknown_flip"
        with pytest.raises(ValueError, match="view_orientation"):
            evaluate_lv_polar_map(bad_orient)

        bad_legend = _full_payload()
        legend = bad_legend["legend"]
        assert isinstance(legend, dict)
        legend["min_value"] = 30.0
        with pytest.raises(ValueError, match="min_value must be < max_value"):
            evaluate_lv_polar_map(bad_legend)

        extra = _full_payload()
        extra["unexpected"] = 1
        with pytest.raises(ValueError, match="keys must equal"):
            evaluate_lv_polar_map(extra)

        empty = _full_payload()
        empty["segments"] = []
        with pytest.raises(ValueError, match="non-empty list"):
            evaluate_lv_polar_map(empty)
