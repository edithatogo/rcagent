"""Bounded audio-input admission contract validator for Track 17 DM07.2.

Validates synthetic/public audio admission metadata: audio-capable model tuple,
duration and language envelope, recording rights, timecode binding, privacy/PII
screening, challenge tags (number/negation, noise, accent, missing audio,
uncertain speaker), direct-vs-transcript comparison that separates
representation agreement from independent-source corroboration, and prohibition
of transcript or diagnosis claims from decision-only outputs. Emits
advisory-only records with canonical SHA-256 digests and claims no model
execution, runtime admission, or clinical qualification.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject

SCHEMA_VERSION = "dm07.2-audio-admission-1"
SUPPORTED_MEDIA_TYPES: frozenset[str] = frozenset(
    {"audio/wav", "audio/flac", "audio/ogg", "audio/mpeg"}
)
VALID_SOURCE_TIERS: frozenset[str] = frozenset({"synthetic", "public"})
VALID_OUTPUT_KINDS: frozenset[str] = frozenset({"decision_only", "admitted_transcript"})
VALID_CHALLENGE_TAGS: frozenset[str] = frozenset(
    {"number_negation", "noise", "accent", "missing_audio", "uncertain_speaker"}
)
DEFAULT_ALLOWED_LANGUAGES: frozenset[str] = frozenset({"en", "en-AU", "en-GB", "en-US"})
_SHA256_RE = re.compile(r"sha256:[0-9a-f]{64}")


@dataclass(frozen=True, slots=True)
class AudioEnvelope:
    """Maximum permitted duration and allowed language tags."""

    max_duration_s: float = 300.0
    allowed_languages: frozenset[str] = DEFAULT_ALLOWED_LANGUAGES


@dataclass(frozen=True, slots=True)
class TimecodeSpan:
    """Non-empty timecode interval bound inside the audio duration."""

    start_s: float
    end_s: float


@dataclass(frozen=True, slots=True)
class AudioInputSpec:
    """Bounded specification submitted for DM07.2 audio-input admission."""

    input_id: str
    source_tier: str
    media_type: str
    model_tuple_id: str
    audio_capable: bool
    duration_s: float
    language: str
    content_sha256: str
    source_doc_id: str
    recording_rights_verified: bool
    privacy_screened: bool
    contains_pii: bool
    audio_present: bool = True
    output_kind: str = "decision_only"
    claims_transcript_or_diagnosis: bool = False
    timecode: TimecodeSpan | None = None
    challenge_tags: tuple[str, ...] = ()
    envelope: AudioEnvelope = AudioEnvelope()


@dataclass(frozen=True, slots=True)
class TranscriptComparison:
    """Comparison between a direct audio decision and a transcript path."""

    direct_label: str
    transcript_label: str
    transcript_source_doc_id: str
    transcript_admitted: bool


def _require_non_empty(value: str, label: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{label} must be a non-empty string")
    return stripped


def _require_sha256(value: str, label: str) -> str:
    if not _SHA256_RE.fullmatch(value):
        raise ValueError(f"{label} must match sha256:<64 lowercase hex>")
    return value


def _validate_spec(spec: AudioInputSpec) -> None:
    _require_non_empty(spec.input_id, "input_id")
    if spec.source_tier not in VALID_SOURCE_TIERS:
        raise ValueError(f"unsupported source_tier: {spec.source_tier}")
    if spec.media_type not in SUPPORTED_MEDIA_TYPES:
        raise ValueError(f"unsupported media_type: {spec.media_type}")
    _require_non_empty(spec.model_tuple_id, "model_tuple_id")
    if not math.isfinite(spec.duration_s) or spec.duration_s < 0.0:
        raise ValueError("duration_s must be finite and non-negative")
    _require_non_empty(spec.language, "language")
    _require_sha256(spec.content_sha256, "content_sha256")
    _require_non_empty(spec.source_doc_id, "source_doc_id")
    if spec.output_kind not in VALID_OUTPUT_KINDS:
        raise ValueError(f"unsupported output_kind: {spec.output_kind}")
    if not math.isfinite(spec.envelope.max_duration_s) or spec.envelope.max_duration_s <= 0.0:
        raise ValueError("max_duration_s must be finite and positive")
    if not spec.envelope.allowed_languages:
        raise ValueError("allowed_languages must be non-empty")
    if spec.timecode is not None:
        tc = spec.timecode
        if not math.isfinite(tc.start_s) or tc.start_s < 0.0:
            raise ValueError("timecode start_s must be finite and non-negative")
        if not math.isfinite(tc.end_s) or tc.end_s <= tc.start_s:
            raise ValueError("timecode end_s must be finite and greater than start_s")
        if tc.end_s > spec.duration_s:
            raise ValueError("timecode exceeds duration_s")
    seen_tags: set[str] = set()
    for tag in spec.challenge_tags:
        if tag not in VALID_CHALLENGE_TAGS:
            raise ValueError(f"unsupported challenge tag: {tag}")
        if tag in seen_tags:
            raise ValueError(f"duplicate challenge tag: {tag}")
        seen_tags.add(tag)


def _compare_transcript(spec: AudioInputSpec, comparison: TranscriptComparison) -> JsonObject:
    direct = _require_non_empty(comparison.direct_label, "direct_label")
    transcript = _require_non_empty(comparison.transcript_label, "transcript_label")
    transcript_source = _require_non_empty(
        comparison.transcript_source_doc_id, "transcript_source_doc_id"
    )
    agreement = direct == transcript
    independent = transcript_source != spec.source_doc_id
    if agreement and independent:
        status = "independent_source"
    elif agreement:
        status = "same_source_representation"
    else:
        status = "none"
    return {
        "direct_label": direct,
        "transcript_label": transcript,
        "transcript_source_doc_id": transcript_source,
        "transcript_admitted": comparison.transcript_admitted,
        "representation_agreement": agreement,
        "independent_source": independent,
        "corroboration_status": status,
    }


def evaluate_audio_admission(
    spec: AudioInputSpec,
    comparison: TranscriptComparison | None = None,
) -> JsonObject:
    """Evaluate a DM07.2 audio-input admission spec without claiming qualification."""
    _validate_spec(spec)
    blocking_reasons: list[str] = []

    if not spec.audio_capable:
        blocking_reasons.append("tuple_not_audio_capable")
    if not spec.audio_present:
        blocking_reasons.append("missing_audio")
    if spec.duration_s > spec.envelope.max_duration_s:
        blocking_reasons.append("duration_exceeds_envelope")
    if spec.language not in spec.envelope.allowed_languages:
        blocking_reasons.append("language_outside_envelope")
    if spec.audio_present and spec.timecode is None:
        blocking_reasons.append("missing_timecode_binding")
    if not spec.recording_rights_verified:
        blocking_reasons.append("recording_rights_unverified")
    if not spec.privacy_screened:
        blocking_reasons.append("privacy_not_screened")
    if spec.contains_pii:
        blocking_reasons.append("pii_detected")
    if spec.output_kind == "decision_only" and spec.claims_transcript_or_diagnosis:
        blocking_reasons.append("decision_only_claim_forbidden")
    if comparison is not None and not comparison.transcript_admitted:
        blocking_reasons.append("transcript_path_not_admitted")

    comparison_payload: JsonObject | None = (
        _compare_transcript(spec, comparison) if comparison is not None else None
    )
    timecode_payload: JsonObject | None = (
        {"start_s": spec.timecode.start_s, "end_s": spec.timecode.end_s}
        if spec.timecode is not None
        else None
    )

    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "input_id": spec.input_id,
        "source_tier": spec.source_tier,
        "media_type": spec.media_type,
        "model_tuple_id": spec.model_tuple_id,
        "audio_capable": spec.audio_capable,
        "duration_s": spec.duration_s,
        "language": spec.language,
        "content_sha256": spec.content_sha256,
        "source_doc_id": spec.source_doc_id,
        "recording_rights_verified": spec.recording_rights_verified,
        "privacy_screened": spec.privacy_screened,
        "contains_pii": spec.contains_pii,
        "audio_present": spec.audio_present,
        "output_kind": spec.output_kind,
        "claims_transcript_or_diagnosis": spec.claims_transcript_or_diagnosis,
        "timecode": timecode_payload,
        "challenge_tags": list(spec.challenge_tags),
        "envelope": {
            "max_duration_s": spec.envelope.max_duration_s,
            "allowed_languages": sorted(spec.envelope.allowed_languages),
        },
        "comparison": comparison_payload,
        "admitted": not blocking_reasons,
        "blocking_reasons": blocking_reasons,
        "authority_label": "advisory_candidate",
        "authorises_action": False,
        "audio_qualification": "unqualified",
        "clinical_qualification": "unqualified",
    }
    payload["digest"] = fingerprint(payload)
    return payload
