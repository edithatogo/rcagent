"""Unit tests for Track 17 DM07.2 bounded audio-input admission contract."""

from __future__ import annotations

from dataclasses import replace

import pytest

from tools.decision_audio_admission import (
    SCHEMA_VERSION,
    AudioEnvelope,
    AudioInputSpec,
    TimecodeSpan,
    TranscriptComparison,
    evaluate_audio_admission,
)

_HASH_A = "sha256:" + "a" * 64


def _base_spec() -> AudioInputSpec:
    return AudioInputSpec(
        input_id="aud-001",
        source_tier="synthetic",
        media_type="audio/wav",
        model_tuple_id="audio-decision-dev-1",
        audio_capable=True,
        duration_s=12.5,
        language="en-AU",
        content_sha256=_HASH_A,
        source_doc_id="doc-audio-1",
        recording_rights_verified=True,
        privacy_screened=True,
        contains_pii=False,
        audio_present=True,
        output_kind="decision_only",
        claims_transcript_or_diagnosis=False,
        timecode=TimecodeSpan(start_s=1.0, end_s=11.0),
        challenge_tags=("number_negation",),
    )


def test_admits_valid_audio_input_and_stays_unqualified() -> None:
    result = evaluate_audio_admission(_base_spec())
    assert result["schema_version"] == SCHEMA_VERSION
    assert result["admitted"] is True
    assert result["blocking_reasons"] == []
    assert result["comparison"] is None
    assert result["authority_label"] == "advisory_candidate"
    assert result["authorises_action"] is False
    assert result["audio_qualification"] == "unqualified"
    assert result["clinical_qualification"] == "unqualified"
    digest = result["digest"]
    assert isinstance(digest, str)
    assert digest.startswith("sha256:")
    assert evaluate_audio_admission(_base_spec())["digest"] == digest


def test_blocks_tuple_envelope_rights_privacy_and_missing_audio() -> None:
    spec = replace(
        _base_spec(),
        audio_capable=False,
        audio_present=False,
        duration_s=400.0,
        language="fr-FR",
        timecode=None,
        recording_rights_verified=False,
        privacy_screened=False,
        contains_pii=True,
        claims_transcript_or_diagnosis=True,
        challenge_tags=("noise", "accent", "missing_audio", "uncertain_speaker"),
    )
    result = evaluate_audio_admission(spec)
    assert result["admitted"] is False
    assert result["blocking_reasons"] == [
        "tuple_not_audio_capable",
        "missing_audio",
        "duration_exceeds_envelope",
        "language_outside_envelope",
        "recording_rights_unverified",
        "privacy_not_screened",
        "pii_detected",
        "decision_only_claim_forbidden",
    ]


def test_blocks_missing_timecode_when_audio_present() -> None:
    result = evaluate_audio_admission(replace(_base_spec(), timecode=None))
    assert result["admitted"] is False
    assert result["blocking_reasons"] == ["missing_timecode_binding"]


def test_compares_direct_and_transcript_paths() -> None:
    same_source = evaluate_audio_admission(
        _base_spec(),
        TranscriptComparison(
            direct_label="present",
            transcript_label="present",
            transcript_source_doc_id="doc-audio-1",
            transcript_admitted=True,
        ),
    )
    assert same_source["admitted"] is True
    assert same_source["comparison"] == {
        "direct_label": "present",
        "transcript_label": "present",
        "transcript_source_doc_id": "doc-audio-1",
        "transcript_admitted": True,
        "representation_agreement": True,
        "independent_source": False,
        "corroboration_status": "same_source_representation",
    }

    independent = evaluate_audio_admission(
        _base_spec(),
        TranscriptComparison(
            direct_label="present",
            transcript_label="present",
            transcript_source_doc_id="doc-transcript-2",
            transcript_admitted=True,
        ),
    )
    ind_cmp = independent["comparison"]
    assert isinstance(ind_cmp, dict)
    assert ind_cmp["corroboration_status"] == "independent_source"

    disagree = evaluate_audio_admission(
        _base_spec(),
        TranscriptComparison(
            direct_label="present",
            transcript_label="absent",
            transcript_source_doc_id="doc-transcript-2",
            transcript_admitted=False,
        ),
    )
    assert disagree["admitted"] is False
    assert disagree["blocking_reasons"] == ["transcript_path_not_admitted"]
    dis_cmp = disagree["comparison"]
    assert isinstance(dis_cmp, dict)
    assert dis_cmp["corroboration_status"] == "none"


def test_allows_transcript_claim_only_for_admitted_transcript_output() -> None:
    result = evaluate_audio_admission(
        replace(
            _base_spec(),
            output_kind="admitted_transcript",
            claims_transcript_or_diagnosis=True,
        )
    )
    assert result["admitted"] is True
    assert result["blocking_reasons"] == []


@pytest.mark.parametrize(
    ("spec", "match"),
    [
        (replace(_base_spec(), input_id="  "), "input_id must be a non-empty string"),
        (replace(_base_spec(), source_tier="clinical"), "unsupported source_tier"),
        (replace(_base_spec(), media_type="audio/aac"), "unsupported media_type"),
        (replace(_base_spec(), output_kind="diagnosis"), "unsupported output_kind"),
        (
            replace(_base_spec(), duration_s=-1.0),
            "duration_s must be finite and non-negative",
        ),
        (
            replace(_base_spec(), duration_s=float("nan")),
            "duration_s must be finite and non-negative",
        ),
        (replace(_base_spec(), content_sha256="md5:1234"), "content_sha256 must match"),
        (
            replace(_base_spec(), envelope=AudioEnvelope(max_duration_s=0.0)),
            "max_duration_s must be finite",
        ),
        (
            replace(_base_spec(), envelope=AudioEnvelope(allowed_languages=frozenset())),
            "allowed_languages must be non-empty",
        ),
        (
            replace(_base_spec(), timecode=TimecodeSpan(start_s=-0.5, end_s=2.0)),
            "timecode start_s must be",
        ),
        (
            replace(_base_spec(), timecode=TimecodeSpan(start_s=5.0, end_s=5.0)),
            "timecode end_s must be",
        ),
        (
            replace(_base_spec(), timecode=TimecodeSpan(start_s=1.0, end_s=20.0)),
            "timecode exceeds duration_s",
        ),
        (
            replace(_base_spec(), challenge_tags=("unknown_tag",)),
            "unsupported challenge tag",
        ),
        (
            replace(_base_spec(), challenge_tags=("noise", "noise")),
            "duplicate challenge tag",
        ),
    ],
)
def test_rejects_invalid_specs(spec: AudioInputSpec, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        evaluate_audio_admission(spec)
