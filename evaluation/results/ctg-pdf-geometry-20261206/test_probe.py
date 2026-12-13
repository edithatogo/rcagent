"""Visible synthetic geometry checks; never clinical or arbitrary PDF admission."""

import math

import pytest

from probe import PAGE_SPECS, affine, expected_box, run_probe


def test_unrotated_top_left_origin():
    assert affine((10, 20, 130, 120), 0, 1, (0, 0, 0, 0))[1] == (1, 0, -10, 0, -1, 120)


@pytest.mark.parametrize(
    ("rotation", "expected"),
    [(0, (1, 0, 0, 0, -1, 100)), (90, (0, 1, 0, 1, 0, 0)),
     (180, (-1, 0, 120, 0, 1, 0)), (270, (0, -1, 100, -1, 0, 120))],
)
def test_four_affine_directions(rotation, expected):
    assert affine((0, 0, 120, 100), rotation, 1, (0, 0, 0, 0))[1] == expected


def test_asymmetric_crop_is_applied_after_rotation():
    size, transform = affine((0, 0, 120, 100), 90, 2, (7, 11, 13, 5))
    assert size == (160, 208)
    assert transform == (0, 2, -14, 2, 0, -10)
    assert expected_box((0, 0, 20, 20), size, transform) == (0, 0, 26, 30)


def test_fractional_scale_uses_rounded_canvas_and_crop():
    size, transform = affine((0, 0, 121, 101), 0, 1.25, (1.2, 2.2, 3.2, 4.2))
    assert size == (math.ceil(121 * 1.25) - 2 - 4, math.ceil(101 * 1.25) - 3 - 6)
    assert transform[0] == math.ceil(121 * 1.25) / 121
    assert transform[4] == -math.ceil(101 * 1.25) / 101


@pytest.mark.parametrize("rotation", [False, 45, -90, 360])
def test_unsupported_rotation_rejected(rotation):
    with pytest.raises(ValueError, match="rotation"):
        affine((0, 0, 120, 100), rotation, 1, (0, 0, 0, 0))


@pytest.mark.parametrize("scale", [True, 0, float("inf"), 4])
def test_unsupported_scale_rejected(scale):
    with pytest.raises(ValueError, match="scale"):
        affine((0, 0, 120, 100), 0, scale, (0, 0, 0, 0))


def test_overcrop_rejected():
    with pytest.raises(ValueError, match="crop"):
        affine((0, 0, 120, 100), 0, 1, (60, 0, 60, 0))


def test_native_geometry_matrix(tmp_path):
    result = run_probe(tmp_path)
    assert len(PAGE_SPECS) == 4
    assert result["page_count"] == 4
    assert len(result["attempts"]) == 96
    assert result["passed"] == 96
    assert result["failed"] == 0
    assert result["model_executed"] is False
    assert result["timeline_admission"] == "blocked"
