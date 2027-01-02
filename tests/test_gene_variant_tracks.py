"""Tests for Track 18 CM10 bounded gene/variant coordinate track validator."""

from __future__ import annotations

from copy import deepcopy

import pytest

from tools.gene_variant_tracks import (
    MODEL_ID,
    SCHEMA_VERSION,
    evaluate_gene_variant_tracks,
)
from tools.json_shapes import JsonObject, is_array, require_object


def _track(payload: JsonObject, track_idx: int) -> JsonObject:
    tracks = payload["tracks"]
    assert is_array(tracks)
    return require_object(tracks[track_idx], context="track")


def _feature(payload: JsonObject, track_idx: int, feat_idx: int) -> JsonObject:
    features = _track(payload, track_idx)["features"]
    assert is_array(features)
    return require_object(features[feat_idx], context="feature")


def _valid_grch38_1based_fixture() -> JsonObject:
    return {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": "synthetic_brca_like_1based",
        "model_id": MODEL_ID,
        "assembly": "GRCh38",
        "contig": "chr17",
        "coordinate_convention": "1-based-closed",
        "region_start": 1000,
        "region_end": 2500,
        "tracks": [
            {
                "track_id": "track:annotations",
                "label": "Reference annotations",
                "features": [
                    {
                        "feature_id": "feat:gene_alpha",
                        "kind": "gene",
                        "label": "GENE_A",
                        "start": 1000,
                        "end": 2500,
                        "strand": "-",
                        "assembly": "GRCh38",
                        "contig": "chr17",
                        "coordinate_convention": "1-based-closed",
                        "parent_feature_id": None,
                        "source_refs": ["src:ref_gff_v1"],
                    },
                    {
                        "feature_id": "feat:exon_1",
                        "kind": "exon",
                        "label": "Exon 1",
                        "start": 1100,
                        "end": 1300,
                        "strand": "-",
                        "assembly": "GRCh38",
                        "contig": "chr17",
                        "coordinate_convention": "1-based-closed",
                        "parent_feature_id": "feat:gene_alpha",
                        "source_refs": ["src:ref_gff_v1"],
                    },
                ],
            },
            {
                "track_id": "track:variants",
                "label": "Observed variants",
                "features": [
                    {
                        "feature_id": "feat:var_snv_1",
                        "kind": "variant",
                        "label": "SNV c.100A>G (synthetic)",
                        "start": 1200,
                        "end": 1200,
                        "strand": ".",
                        "assembly": "GRCh38",
                        "contig": "chr17",
                        "coordinate_convention": "1-based-closed",
                        "parent_feature_id": "feat:exon_1",
                        "source_refs": ["src:vcf_synth_01"],
                    },
                ],
            },
        ],
        "limitations": ["Synthetic coordinates only; no clinical annotation."],
    }


def _valid_0based_half_open_fixture() -> JsonObject:
    return {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": "synthetic_bed_0based",
        "model_id": MODEL_ID,
        "assembly": "GRCh37",
        "contig": "chr1",
        "coordinate_convention": "0-based-half-open",
        "region_start": 0,
        "region_end": 100,
        "tracks": [
            {
                "track_id": "track:bed_features",
                "label": "BED features",
                "features": [
                    {
                        "feature_id": "feat:region_0",
                        "kind": "gene",
                        "label": "SYNTH_G1",
                        "start": 0,
                        "end": 50,
                        "strand": "+",
                        "assembly": "GRCh37",
                        "contig": "chr1",
                        "coordinate_convention": "0-based-half-open",
                        "parent_feature_id": None,
                        "source_refs": ["src:bed_synth_01"],
                    },
                    {
                        "feature_id": "feat:var_0",
                        "kind": "variant",
                        "label": "SYNTH_V1",
                        "start": 10,
                        "end": 11,
                        "strand": "+",
                        "assembly": "GRCh37",
                        "contig": "chr1",
                        "coordinate_convention": "0-based-half-open",
                        "parent_feature_id": "feat:region_0",
                        "source_refs": ["src:bed_synth_01", "src:audit_note_1"],
                    },
                ],
            },
        ],
        "limitations": [],
    }


def test_valid_1based_closed_with_single_base_variant() -> None:
    payload = _valid_grch38_1based_fixture()
    result = evaluate_gene_variant_tracks(payload)

    assert result["schema_version"] == SCHEMA_VERSION
    assert result["model_id"] == MODEL_ID
    assert result["assembly"] == "GRCh38"
    assert result["contig"] == "chr17"
    assert result["coordinate_convention"] == "1-based-closed"
    assert result["region_length"] == 1501
    assert result["track_count"] == 2
    assert result["feature_count"] == 3
    assert result["variant_count"] == 1
    assert result["unstranded_feature_count"] == 1
    assert result["new_renderer_added"] is False
    assert result["liftover_performed"] is False
    assert result["clinical_qualification"] == "none"

    mermaid = result["mermaid_source"]
    assert isinstance(mermaid, str)
    assert mermaid.startswith("flowchart LR")
    assert "GRCh38" in mermaid
    assert "1-based-closed" in mermaid

    table = result["markdown_table"]
    assert isinstance(table, str)
    assert "| feat:var_snv_1 |" in table
    assert "| src:vcf_synth_01 |" in table


def test_valid_0based_half_open_starts_at_zero() -> None:
    result = evaluate_gene_variant_tracks(_valid_0based_half_open_fixture())

    assert result["assembly"] == "GRCh37"
    assert result["coordinate_convention"] == "0-based-half-open"
    assert result["region_length"] == 100
    assert result["track_count"] == 1
    assert result["feature_count"] == 2
    assert result["variant_count"] == 1
    assert result["unstranded_feature_count"] == 0


def test_permutation_invariance_and_non_mutation() -> None:
    payload = _valid_grch38_1based_fixture()
    original = deepcopy(payload)

    reordered = deepcopy(payload)
    tracks = reordered["tracks"]
    assert is_array(tracks)
    tracks.reverse()
    for idx in range(len(tracks)):
        features = _track(reordered, idx)["features"]
        assert is_array(features)
        features.reverse()

    first = evaluate_gene_variant_tracks(payload)
    second = evaluate_gene_variant_tracks(reordered)

    assert payload == original
    assert first["result_fingerprint"] == second["result_fingerprint"]
    assert first["mermaid_source"] == second["mermaid_source"]
    assert first["markdown_table"] == second["markdown_table"]


def test_rejects_mixed_assembly_without_liftover() -> None:
    payload = _valid_grch38_1based_fixture()
    _feature(payload, 1, 0)["assembly"] = "GRCh37"

    with pytest.raises(ValueError, match="assembly"):
        evaluate_gene_variant_tracks(payload)


def test_rejects_mixed_coordinate_convention() -> None:
    payload = _valid_grch38_1based_fixture()
    _feature(payload, 1, 0)["coordinate_convention"] = "0-based-half-open"

    with pytest.raises(ValueError, match="coordinate_convention"):
        evaluate_gene_variant_tracks(payload)


def test_rejects_mixed_contig() -> None:
    payload = _valid_grch38_1based_fixture()
    _feature(payload, 1, 0)["contig"] = "chr18"

    with pytest.raises(ValueError, match="contig"):
        evaluate_gene_variant_tracks(payload)


def test_rejects_invalid_interval_boundaries_per_convention() -> None:
    # 1-based-closed rejects start == 0
    one_based = _valid_grch38_1based_fixture()
    one_based["region_start"] = 0
    with pytest.raises(ValueError, match="region_start"):
        evaluate_gene_variant_tracks(one_based)

    # 1-based-closed rejects inverted end < start
    inverted = _valid_grch38_1based_fixture()
    _feature(inverted, 0, 1)["start"] = 1400
    _feature(inverted, 0, 1)["end"] = 1300
    with pytest.raises(ValueError, match="end"):
        evaluate_gene_variant_tracks(inverted)

    # 0-based-half-open rejects empty interval end == start
    zero_len = _valid_0based_half_open_fixture()
    _feature(zero_len, 0, 1)["start"] = 10
    _feature(zero_len, 0, 1)["end"] = 10
    with pytest.raises(ValueError, match="end"):
        evaluate_gene_variant_tracks(zero_len)

    # Feature outside region bounds
    out_of_bounds = _valid_grch38_1based_fixture()
    _feature(out_of_bounds, 1, 0)["end"] = 2501
    with pytest.raises(ValueError, match="region"):
        evaluate_gene_variant_tracks(out_of_bounds)

    # Boolean coordinate rejected
    bool_coord = _valid_0based_half_open_fixture()
    bool_coord["region_start"] = False
    with pytest.raises(ValueError, match="integer"):
        evaluate_gene_variant_tracks(bool_coord)


def test_rejects_unknown_or_self_parent_feature() -> None:
    missing_parent = _valid_grch38_1based_fixture()
    _feature(missing_parent, 1, 0)["parent_feature_id"] = "feat:nonexistent"
    with pytest.raises(ValueError, match="parent_feature_id"):
        evaluate_gene_variant_tracks(missing_parent)

    self_parent = _valid_grch38_1based_fixture()
    _feature(self_parent, 0, 0)["parent_feature_id"] = "feat:gene_alpha"
    with pytest.raises(ValueError, match="self"):
        evaluate_gene_variant_tracks(self_parent)


def test_rejects_duplicate_track_and_feature_ids() -> None:
    dup_track = _valid_grch38_1based_fixture()
    _track(dup_track, 1)["track_id"] = "track:annotations"
    with pytest.raises(ValueError, match="duplicate track_id"):
        evaluate_gene_variant_tracks(dup_track)

    dup_feat = _valid_grch38_1based_fixture()
    _feature(dup_feat, 1, 0)["feature_id"] = "feat:gene_alpha"
    with pytest.raises(ValueError, match="duplicate feature_id"):
        evaluate_gene_variant_tracks(dup_feat)


def test_rejects_out_of_scope_clinical_keys() -> None:
    for bad_key in ("acmg_classification", "pathogenicity", "liftover_performed", "diagnosis"):
        payload = _valid_grch38_1based_fixture()
        payload[bad_key] = "not_allowed"
        with pytest.raises(ValueError, match="extra"):
            evaluate_gene_variant_tracks(payload)


def test_rejects_invalid_headers_and_identifiers() -> None:
    bad_schema = _valid_grch38_1based_fixture()
    bad_schema["schema_version"] = "wrong"
    with pytest.raises(ValueError, match="schema_version"):
        evaluate_gene_variant_tracks(bad_schema)

    bad_model = _valid_grch38_1based_fixture()
    bad_model["model_id"] = "wrong"
    with pytest.raises(ValueError, match="model_id"):
        evaluate_gene_variant_tracks(bad_model)

    bad_fixture_id = _valid_grch38_1based_fixture()
    bad_fixture_id["fixture_id"] = "bad id!"
    with pytest.raises(ValueError, match="fixture_id"):
        evaluate_gene_variant_tracks(bad_fixture_id)

    bad_assembly = _valid_grch38_1based_fixture()
    bad_assembly["assembly"] = "hg19"
    with pytest.raises(ValueError, match="assembly"):
        evaluate_gene_variant_tracks(bad_assembly)

    bad_strand = _valid_grch38_1based_fixture()
    _feature(bad_strand, 0, 0)["strand"] = "?"
    with pytest.raises(ValueError, match="strand"):
        evaluate_gene_variant_tracks(bad_strand)

    bad_kind = _valid_grch38_1based_fixture()
    _feature(bad_kind, 0, 0)["kind"] = "protein"
    with pytest.raises(ValueError, match="kind"):
        evaluate_gene_variant_tracks(bad_kind)

    empty_refs = _valid_grch38_1based_fixture()
    _feature(empty_refs, 0, 0)["source_refs"] = []
    with pytest.raises(ValueError, match="source_refs"):
        evaluate_gene_variant_tracks(empty_refs)

    empty_tracks = _valid_grch38_1based_fixture()
    empty_tracks["tracks"] = []
    with pytest.raises(ValueError, match="tracks"):
        evaluate_gene_variant_tracks(empty_tracks)

    empty_features = _valid_grch38_1based_fixture()
    _track(empty_features, 0)["features"] = []
    with pytest.raises(ValueError, match="features"):
        evaluate_gene_variant_tracks(empty_features)
