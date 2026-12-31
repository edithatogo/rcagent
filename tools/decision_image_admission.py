"""Bounded image-input admission contract validator for Track 17 DM07.1.

Validates synthetic/public screenshot and document-region admission metadata:
media limits, SHA-256 content and transform hashes, bounding-box coordinates,
prompt-injection and privacy screening flags, and direct-vs-text/OCR comparison
that separates representation agreement from independent-source corroboration.
Emits advisory-only records with canonical SHA-256 digests and claims no model
execution, runtime admission, or clinical qualification.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject

SCHEMA_VERSION = "dm07.1-image-admission-1"
SUPPORTED_MEDIA_TYPES: frozenset[str] = frozenset({"image/png", "image/jpeg", "image/webp"})
VALID_SOURCE_TIERS: frozenset[str] = frozenset({"synthetic", "public"})
VALID_INPUT_KINDS: frozenset[str] = frozenset({"screenshot", "document_region"})
VALID_TRANSFORM_KINDS: frozenset[str] = frozenset(
    {"crop", "resize", "rotate", "grayscale", "deskew"}
)
_SHA256_RE = re.compile(r"sha256:[0-9a-f]{64}")


@dataclass(frozen=True, slots=True)
class MediaLimits:
    """Maximum permitted image dimensions and payload size."""

    max_width_px: int = 4096
    max_height_px: int = 4096
    max_bytes: int = 10_485_760


@dataclass(frozen=True, slots=True)
class ImageRegion:
    """Pixel bounding box inside the image dimensions."""

    x: int
    y: int
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class TransformRecord:
    """One deterministic preprocessing transform applied to the image."""

    transform_id: str
    kind: str
    output_sha256: str


@dataclass(frozen=True, slots=True)
class ImageInputSpec:
    """Bounded specification submitted for DM07.1 image-input admission."""

    input_id: str
    input_kind: str
    source_tier: str
    media_type: str
    width_px: int
    height_px: int
    byte_size: int
    content_sha256: str
    source_doc_id: str
    privacy_screened: bool
    contains_pii: bool
    prompt_injection_flagged: bool
    region: ImageRegion | None = None
    transforms: tuple[TransformRecord, ...] = ()
    limits: MediaLimits = MediaLimits()


@dataclass(frozen=True, slots=True)
class ModalityComparison:
    """Comparison between a direct image decision and a text/OCR decision."""

    direct_label: str
    text_ocr_label: str
    ocr_source_doc_id: str


def _require_non_empty(value: str, label: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{label} must be a non-empty string")
    return stripped


def _require_sha256(value: str, label: str) -> str:
    if not _SHA256_RE.fullmatch(value):
        raise ValueError(f"{label} must match sha256:<64 lowercase hex>")
    return value


def _validate_spec(spec: ImageInputSpec) -> None:
    _require_non_empty(spec.input_id, "input_id")
    if spec.input_kind not in VALID_INPUT_KINDS:
        raise ValueError(f"unsupported input_kind: {spec.input_kind}")
    if spec.source_tier not in VALID_SOURCE_TIERS:
        raise ValueError(f"unsupported source_tier: {spec.source_tier}")
    if spec.media_type not in SUPPORTED_MEDIA_TYPES:
        raise ValueError(f"unsupported media_type: {spec.media_type}")
    if spec.width_px <= 0 or spec.height_px <= 0:
        raise ValueError("image dimensions must be positive")
    if spec.byte_size < 0:
        raise ValueError("byte_size must be non-negative")
    _require_sha256(spec.content_sha256, "content_sha256")
    _require_non_empty(spec.source_doc_id, "source_doc_id")
    if (
        spec.limits.max_width_px <= 0
        or spec.limits.max_height_px <= 0
        or spec.limits.max_bytes <= 0
    ):
        raise ValueError("media limits must be positive")
    if spec.region is not None:
        r = spec.region
        if r.x < 0 or r.y < 0:
            raise ValueError("region coordinates must be non-negative")
        if r.width <= 0 or r.height <= 0:
            raise ValueError("region dimensions must be positive")
        if r.x + r.width > spec.width_px or r.y + r.height > spec.height_px:
            raise ValueError("region exceeds image bounds")
    seen_transforms: set[str] = set()
    for transform in spec.transforms:
        tid = _require_non_empty(transform.transform_id, "transform_id")
        if tid in seen_transforms:
            raise ValueError(f"duplicate transform_id: {tid}")
        seen_transforms.add(tid)
        if transform.kind not in VALID_TRANSFORM_KINDS:
            raise ValueError(f"unsupported transform kind: {transform.kind}")
        _require_sha256(transform.output_sha256, "output_sha256")


def _compare_modalities(spec: ImageInputSpec, comparison: ModalityComparison) -> JsonObject:
    direct = _require_non_empty(comparison.direct_label, "direct_label")
    text_ocr = _require_non_empty(comparison.text_ocr_label, "text_ocr_label")
    ocr_source = _require_non_empty(comparison.ocr_source_doc_id, "ocr_source_doc_id")
    agreement = direct == text_ocr
    independent = ocr_source != spec.source_doc_id
    if agreement and independent:
        status = "independent_source"
    elif agreement:
        status = "same_source_representation"
    else:
        status = "none"
    return {
        "direct_label": direct,
        "text_ocr_label": text_ocr,
        "ocr_source_doc_id": ocr_source,
        "representation_agreement": agreement,
        "independent_source": independent,
        "corroboration_status": status,
    }


def evaluate_image_admission(
    spec: ImageInputSpec,
    comparison: ModalityComparison | None = None,
) -> JsonObject:
    """Evaluate a DM07.1 image-input admission spec without claiming qualification."""
    _validate_spec(spec)
    blocking_reasons: list[str] = []

    if spec.width_px > spec.limits.max_width_px:
        blocking_reasons.append("media_width_exceeds_limit")
    if spec.height_px > spec.limits.max_height_px:
        blocking_reasons.append("media_height_exceeds_limit")
    if spec.byte_size > spec.limits.max_bytes:
        blocking_reasons.append("media_bytes_exceeds_limit")
    if spec.input_kind == "document_region" and spec.region is None:
        blocking_reasons.append("document_region_missing_bounds")
    if not spec.privacy_screened:
        blocking_reasons.append("privacy_not_screened")
    if spec.contains_pii:
        blocking_reasons.append("pii_detected")
    if spec.prompt_injection_flagged:
        blocking_reasons.append("prompt_injection_flagged")

    comparison_payload: JsonObject | None = (
        _compare_modalities(spec, comparison) if comparison is not None else None
    )
    region_payload: JsonObject | None = (
        {
            "x": spec.region.x,
            "y": spec.region.y,
            "width": spec.region.width,
            "height": spec.region.height,
        }
        if spec.region is not None
        else None
    )

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "input_id": spec.input_id,
        "input_kind": spec.input_kind,
        "source_tier": spec.source_tier,
        "media_type": spec.media_type,
        "width_px": spec.width_px,
        "height_px": spec.height_px,
        "byte_size": spec.byte_size,
        "content_sha256": spec.content_sha256,
        "source_doc_id": spec.source_doc_id,
        "privacy_screened": spec.privacy_screened,
        "contains_pii": spec.contains_pii,
        "prompt_injection_flagged": spec.prompt_injection_flagged,
        "region": region_payload,
        "transforms": [
            {
                "transform_id": t.transform_id,
                "kind": t.kind,
                "output_sha256": t.output_sha256,
            }
            for t in spec.transforms
        ],
        "limits": {
            "max_width_px": spec.limits.max_width_px,
            "max_height_px": spec.limits.max_height_px,
            "max_bytes": spec.limits.max_bytes,
        },
        "comparison": comparison_payload,
        "admitted": not blocking_reasons,
        "blocking_reasons": blocking_reasons,
        "authority_label": "advisory_candidate",
        "authorises_action": False,
        "image_qualification": "unqualified",
        "clinical_qualification": "unqualified",
    }
    payload["digest"] = fingerprint(payload)
    return payload
