"""Tests for the bounded anatomical body-region map validator (Track 18 CM08)."""

from __future__ import annotations

import copy

import pytest

from tools.body_region_map import (
    BODY_REGIONS,
    MODEL_ID,
    SCHEMA_VERSION,
    evaluate_body_region_map,
    expected_viewer_side,
)
from tools.json_shapes import JsonObject, is_array, require_object

_ASSET_SHA256 = "sha256:" + "a" * 64


def _asset(
    *,
    asset_id: str = "body_outline_v1",
    origin: str = "original",
    licence: str = "CC0-1.0",
    reuse_verified: bool = True,
    asset_sha256: str = _ASSET_SHA256,
    views: list[str] | None = None,
) -> JsonObject:
    return {
        "asset_id": asset_id,
        "origin": origin,
        "licence": licence,
        "reuse_verified": reuse_verified,
        "asset_sha256": asset_sha256,
        "views": ["anterior", "posterior"] if views is None else views,
    }


def _region(
    region_id: str,
    view: str,
    *,
    name: str | None = None,
    laterality: str | None = None,
    viewer_side: str | None = None,
    status: str = "assessed_normal",
    finding: str | None = None,
    source_refs: list[str] | None = None,
) -> JsonObject:
    spec = BODY_REGIONS[region_id]
    resolved_viewer_side = (
        expected_viewer_side(view, spec.laterality) if viewer_side is None else viewer_side
    )
    return {
        "region_id": region_id,
        "name": spec.name if name is None else name,
        "view": view,
        "laterality": spec.laterality if laterality is None else laterality,
        "viewer_side": resolved_viewer_side,
        "status": status,
        "finding": finding,
        "source_refs": ["src:exam-syn-1"] if source_refs is None else source_refs,
    }


def _payload(
    *,
    asset: JsonObject | None = None,
    regions: list[JsonObject] | None = None,
    limitations: list[str] | None = None,
) -> JsonObject:
    if regions is None:
        regions = [
            _region("body:head", "anterior"),
            _region(
                "body:left_forearm",
                "anterior",
                status="finding_present",
                finding="Superficial ecchymosis on volar aspect",
            ),
            _region("body:right_forearm", "anterior", status="unassessed", source_refs=[]),
            _region("body:upper_back", "posterior", status="absent", source_refs=[]),
        ]
    return {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": "body_region_syn_01",
        "model_id": MODEL_ID,
        "asset": _asset() if asset is None else asset,
        "regions": regions,
        "limitations": (
            ["Synthetic annotation fixture only; no clinical qualification."]
            if limitations is None
            else limitations
        ),
    }


def test_expected_viewer_side_mirroring_rules() -> None:
    assert expected_viewer_side("anterior", "left") == "viewer_right"
    assert expected_viewer_side("anterior", "right") == "viewer_left"
    assert expected_viewer_side("anterior", "midline") == "viewer_center"
    assert expected_viewer_side("posterior", "left") == "viewer_left"
    assert expected_viewer_side("posterior", "right") == "viewer_right"
    assert expected_viewer_side("posterior", "midline") == "viewer_center"
    assert expected_viewer_side("left_lateral", "left") == "viewer_center"
    assert expected_viewer_side("left_lateral", "midline") == "viewer_center"
    assert expected_viewer_side("right_lateral", "right") == "viewer_center"
    assert expected_viewer_side("right_lateral", "midline") == "viewer_center"
    with pytest.raises(ValueError, match="incompatible with view"):
        expected_viewer_side("left_lateral", "right")
    with pytest.raises(ValueError, match="incompatible with view"):
        expected_viewer_side("right_lateral", "left")


def test_valid_payload_produces_canonical_summary_and_markdown() -> None:
    result = evaluate_body_region_map(_payload())
    assert result["schema_version"] == SCHEMA_VERSION
    assert result["model_id"] == MODEL_ID
    assert result["region_count"] == 4
    assert result["assessed_normal_count"] == 1
    assert result["finding_present_count"] == 1
    assert result["unassessed_count"] == 1
    assert result["absent_count"] == 1
    assert result["defaulted_to_normal_count"] == 0
    assert result["mirroring_verified"] is True
    assert result["new_renderer_added"] is False
    assert result["lesion_localisation_inferred"] is False
    assert result["clinical_qualification"] == "none"

    missing = result["missing_region_ids"]
    assert is_array(missing)
    assert "body:abdomen" in missing
    assert "body:left_forearm" not in missing

    md = result["markdown_table"]
    assert isinstance(md, str)
    assert (
        "| Region ID | Name | View | Laterality | Viewer side | Status | Finding | Source refs |"
        in md
    )
    assert "body:left_forearm" in md
    assert "Superficial ecchymosis on volar aspect" in md
    fp = result["result_fingerprint"]
    assert isinstance(fp, str)
    assert fp.startswith("sha256:")
    assert len(fp) == 71


def test_permutation_invariant_fingerprint_and_no_input_mutation() -> None:
    first = _payload()
    second = copy.deepcopy(first)
    second_regions = second["regions"]
    assert is_array(second_regions)
    second["regions"] = list(reversed(second_regions))
    second_asset = require_object(second["asset"], context="asset")
    second_asset["views"] = ["posterior", "anterior"]

    snapshot = copy.deepcopy(first)
    r1 = evaluate_body_region_map(first)
    r2 = evaluate_body_region_map(second)
    assert first == snapshot
    assert r1["result_fingerprint"] == r2["result_fingerprint"]
    assert r1["markdown_table"] == r2["markdown_table"]


def test_rejects_unverified_or_restricted_asset_rights() -> None:
    with pytest.raises(ValueError, match="reuse_verified"):
        evaluate_body_region_map(_payload(asset=_asset(reuse_verified=False)))

    with pytest.raises(ValueError, match="origin"):
        evaluate_body_region_map(_payload(asset=_asset(origin="unknown")))

    with pytest.raises(ValueError, match="licence"):
        evaluate_body_region_map(_payload(asset=_asset(licence="all-rights-reserved")))

    with pytest.raises(ValueError, match="asset_sha256"):
        evaluate_body_region_map(_payload(asset=_asset(asset_sha256="not-a-digest")))


def test_rejects_bad_mirroring_laterality_and_view_incompatibility() -> None:
    wrong_mirror = _region("body:left_forearm", "anterior", viewer_side="viewer_left")
    with pytest.raises(ValueError, match="viewer_side"):
        evaluate_body_region_map(_payload(regions=[wrong_mirror]))

    wrong_lat = _region("body:left_forearm", "anterior", laterality="right")
    with pytest.raises(ValueError, match="laterality"):
        evaluate_body_region_map(_payload(regions=[wrong_lat]))

    wrong_view_for_side = _region(
        "body:right_shoulder",
        "left_lateral",
        viewer_side="viewer_center",
    )
    with pytest.raises(ValueError, match="not allowed on view"):
        evaluate_body_region_map(
            _payload(
                asset=_asset(views=["left_lateral"]),
                regions=[wrong_view_for_side],
            )
        )

    undeclared_view = _region("body:upper_back", "posterior")
    with pytest.raises(ValueError, match=r"not declared in asset\.views"):
        evaluate_body_region_map(
            _payload(
                asset=_asset(views=["anterior"]),
                regions=[undeclared_view],
            )
        )


def test_rejects_bare_ids_unknown_regions_duplicates_and_bad_names() -> None:
    bare = _region("body:head", "anterior")
    bare["region_id"] = "head"
    with pytest.raises(ValueError, match="body:"):
        evaluate_body_region_map(_payload(regions=[bare]))

    unknown = _region("body:head", "anterior")
    unknown["region_id"] = "body:appendix"
    with pytest.raises(ValueError, match="unknown region_id"):
        evaluate_body_region_map(_payload(regions=[unknown]))

    bad_name = _region("body:head", "anterior", name="Skull")
    with pytest.raises(ValueError, match="canonical name"):
        evaluate_body_region_map(_payload(regions=[bad_name]))

    dup = [_region("body:head", "anterior"), _region("body:head", "anterior")]
    with pytest.raises(ValueError, match="duplicate"):
        evaluate_body_region_map(_payload(regions=dup))


def test_rejects_finding_status_mismatches_and_out_of_scope_keys() -> None:
    missing_finding = _region("body:head", "anterior", status="finding_present", finding=None)
    with pytest.raises(ValueError, match="finding"):
        evaluate_body_region_map(_payload(regions=[missing_finding]))

    unexpected_finding = _region(
        "body:head", "anterior", status="assessed_normal", finding="Normal contour"
    )
    with pytest.raises(ValueError, match="must be null"):
        evaluate_body_region_map(_payload(regions=[unexpected_finding]))

    missing_refs = _region(
        "body:head",
        "anterior",
        status="finding_present",
        finding="Erythema",
        source_refs=[],
    )
    with pytest.raises(ValueError, match="source_refs"):
        evaluate_body_region_map(_payload(regions=[missing_refs]))

    for forbidden in (
        "dermatome",
        "dental_chart",
        "visual_field",
        "isncsci",
        "homunculus",
        "lesion_localisation",
    ):
        payload = _payload()
        payload[forbidden] = "unsupported"
        with pytest.raises(ValueError, match="keys must equal"):
            evaluate_body_region_map(payload)
