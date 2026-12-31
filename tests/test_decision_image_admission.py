"""Tests for bounded Track 17 DM07.1 image-input admission contracts."""

from __future__ import annotations

import pytest

from tools.decision_image_admission import (
    SCHEMA_VERSION,
    ImageInputSpec,
    ImageRegion,
    MediaLimits,
    ModalityComparison,
    TransformRecord,
    evaluate_image_admission,
)

_SHA_A = "sha256:" + "a" * 64
_SHA_B = "sha256:" + "b" * 64
_DEFAULT_REGION = ImageRegion(x=10, y=20, width=200, height=100)
_DEFAULT_LIMITS = MediaLimits()


def _valid_spec(
    *,
    input_id: str = "img-001",
    input_kind: str = "document_region",
    source_tier: str = "synthetic",
    media_type: str = "image/png",
    width_px: int = 800,
    height_px: int = 600,
    byte_size: int = 120_000,
    content_sha256: str = _SHA_A,
    source_doc_id: str = "doc-01",
    privacy_screened: bool = True,
    contains_pii: bool = False,
    prompt_injection_flagged: bool = False,
    region: ImageRegion | None = _DEFAULT_REGION,
    transforms: tuple[TransformRecord, ...] = (),
    limits: MediaLimits = _DEFAULT_LIMITS,
) -> ImageInputSpec:
    return ImageInputSpec(
        input_id=input_id,
        input_kind=input_kind,
        source_tier=source_tier,
        media_type=media_type,
        width_px=width_px,
        height_px=height_px,
        byte_size=byte_size,
        content_sha256=content_sha256,
        source_doc_id=source_doc_id,
        privacy_screened=privacy_screened,
        contains_pii=contains_pii,
        prompt_injection_flagged=prompt_injection_flagged,
        region=region,
        transforms=transforms,
        limits=limits,
    )


def test_admits_valid_synthetic_document_region_with_transform() -> None:
    transform = TransformRecord(
        transform_id="t1",
        kind="crop",
        output_sha256=_SHA_B,
    )
    spec = _valid_spec(transforms=(transform,))
    result = evaluate_image_admission(spec)

    assert result["schema_version"] == SCHEMA_VERSION
    assert result["input_id"] == "img-001"
    assert result["admitted"] is True
    assert result["blocking_reasons"] == []
    assert result["comparison"] is None
    assert result["authority_label"] == "advisory_candidate"
    assert result["authorises_action"] is False
    assert result["image_qualification"] == "unqualified"
    assert result["clinical_qualification"] == "unqualified"
    digest = result["digest"]
    assert isinstance(digest, str)
    assert digest.startswith("sha256:")
    assert result == evaluate_image_admission(spec)


def test_admits_screenshot_without_region_bounds() -> None:
    spec = _valid_spec(input_kind="screenshot", source_tier="public", region=None)
    result = evaluate_image_admission(spec)

    assert result["admitted"] is True
    assert result["blocking_reasons"] == []


def test_blocks_document_region_without_bounds() -> None:
    spec = _valid_spec(input_kind="document_region", region=None)
    result = evaluate_image_admission(spec)

    assert result["admitted"] is False
    assert result["blocking_reasons"] == ["document_region_missing_bounds"]


def test_blocks_media_limits_exceeded() -> None:
    spec = _valid_spec(
        width_px=2048,
        height_px=1536,
        byte_size=500_000,
        limits=MediaLimits(max_width_px=1024, max_height_px=1024, max_bytes=250_000),
    )
    result = evaluate_image_admission(spec)

    assert result["admitted"] is False
    reasons = result["blocking_reasons"]
    assert isinstance(reasons, list)
    assert "media_width_exceeds_limit" in reasons
    assert "media_height_exceeds_limit" in reasons
    assert "media_bytes_exceeds_limit" in reasons


def test_blocks_privacy_and_prompt_injection_vetoes() -> None:
    spec = _valid_spec(
        privacy_screened=False,
        contains_pii=True,
        prompt_injection_flagged=True,
    )
    result = evaluate_image_admission(spec)

    assert result["admitted"] is False
    reasons = result["blocking_reasons"]
    assert isinstance(reasons, list)
    assert "privacy_not_screened" in reasons
    assert "pii_detected" in reasons
    assert "prompt_injection_flagged" in reasons


def test_separates_representation_agreement_from_independent_corroboration() -> None:
    spec = _valid_spec(source_doc_id="doc-01")

    same_doc = evaluate_image_admission(
        spec,
        comparison=ModalityComparison(
            direct_label="present",
            text_ocr_label="present",
            ocr_source_doc_id="doc-01",
        ),
    )
    assert same_doc["comparison"] == {
        "direct_label": "present",
        "text_ocr_label": "present",
        "ocr_source_doc_id": "doc-01",
        "representation_agreement": True,
        "independent_source": False,
        "corroboration_status": "same_source_representation",
    }

    indep_doc = evaluate_image_admission(
        spec,
        comparison=ModalityComparison(
            direct_label="present",
            text_ocr_label="present",
            ocr_source_doc_id="doc-02",
        ),
    )
    assert indep_doc["comparison"] == {
        "direct_label": "present",
        "text_ocr_label": "present",
        "ocr_source_doc_id": "doc-02",
        "representation_agreement": True,
        "independent_source": True,
        "corroboration_status": "independent_source",
    }

    disagree = evaluate_image_admission(
        spec,
        comparison=ModalityComparison(
            direct_label="present",
            text_ocr_label="absent",
            ocr_source_doc_id="doc-02",
        ),
    )
    assert disagree["comparison"] == {
        "direct_label": "present",
        "text_ocr_label": "absent",
        "ocr_source_doc_id": "doc-02",
        "representation_agreement": False,
        "independent_source": True,
        "corroboration_status": "none",
    }


def test_structural_validation_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="input_id"):
        evaluate_image_admission(_valid_spec(input_id="  "))
    with pytest.raises(ValueError, match="input_kind"):
        evaluate_image_admission(_valid_spec(input_kind="video"))
    with pytest.raises(ValueError, match="source_tier"):
        evaluate_image_admission(_valid_spec(source_tier="private_clinical"))
    with pytest.raises(ValueError, match="media_type"):
        evaluate_image_admission(_valid_spec(media_type="application/pdf"))
    with pytest.raises(ValueError, match="dimensions"):
        evaluate_image_admission(_valid_spec(width_px=0))
    with pytest.raises(ValueError, match="byte_size"):
        evaluate_image_admission(_valid_spec(byte_size=-1))
    with pytest.raises(ValueError, match="content_sha256"):
        evaluate_image_admission(_valid_spec(content_sha256="md5:1234"))
    with pytest.raises(ValueError, match="source_doc_id"):
        evaluate_image_admission(_valid_spec(source_doc_id=""))
    with pytest.raises(ValueError, match="limits"):
        evaluate_image_admission(_valid_spec(limits=MediaLimits(max_width_px=0)))
    with pytest.raises(ValueError, match="region coordinates"):
        evaluate_image_admission(_valid_spec(region=ImageRegion(x=-1, y=0, width=10, height=10)))
    with pytest.raises(ValueError, match="region dimensions"):
        evaluate_image_admission(_valid_spec(region=ImageRegion(x=0, y=0, width=0, height=10)))
    with pytest.raises(ValueError, match="region exceeds image bounds"):
        evaluate_image_admission(_valid_spec(region=ImageRegion(x=700, y=0, width=200, height=10)))
    with pytest.raises(ValueError, match="transform_id"):
        evaluate_image_admission(
            _valid_spec(
                transforms=(TransformRecord(transform_id=" ", kind="crop", output_sha256=_SHA_B),)
            )
        )
    with pytest.raises(ValueError, match="transform kind"):
        evaluate_image_admission(
            _valid_spec(
                transforms=(TransformRecord(transform_id="t1", kind="blur", output_sha256=_SHA_B),)
            )
        )
    with pytest.raises(ValueError, match="output_sha256"):
        evaluate_image_admission(
            _valid_spec(
                transforms=(TransformRecord(transform_id="t1", kind="crop", output_sha256="bad"),)
            )
        )
    dup = TransformRecord(transform_id="t1", kind="crop", output_sha256=_SHA_B)
    with pytest.raises(ValueError, match="duplicate transform_id"):
        evaluate_image_admission(_valid_spec(transforms=(dup, dup)))
    with pytest.raises(ValueError, match="direct_label"):
        evaluate_image_admission(
            _valid_spec(),
            comparison=ModalityComparison(
                direct_label="", text_ocr_label="present", ocr_source_doc_id="doc-02"
            ),
        )
