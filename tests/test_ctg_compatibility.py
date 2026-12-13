"""Saved synthetic/reference contracts; no scan processing or clinical inference."""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import FrozenInstanceError
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from adapters.ctg_evidence import digitize_ctg, receipt_bytes
from adapters.ctg_evidence.compatibility import (
    PROFILE_VERSION,
    RESEARCH_SCHEMA_SHA256,
    CtgReference,
    read_ctg_reference,
)
from tools.faw09_d2_clock import interpret_clock
from tools.json_shapes import JsonObject, is_array, require_object

ROOT = Path(__file__).parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "ctg_reference"
PROTOTYPE_FILE_SHA256 = "sha256:0edfaf267a399d0f678fb64edf99a09ad5f0e03a0acfa2ef88f7cc808df2824a"
PROTOTYPE_LOGICAL_SHA256 = "sha256:1eea506f3c4046d2b7826fde457c04abac755fcdcf87b4c5eb01e23b5d72b6b1"
SYNTHETIC_SOURCE_SHA256 = "sha256:35c7cb684b9e1967faee72b3bba4d3f4747ed649a96a6c78e9d0bdfaa7965c6c"


def _digest(data: bytes) -> str:
    return "sha256:" + sha256(data).hexdigest()


def _prototype() -> JsonObject:
    return require_object(
        json.loads((FIXTURES / "prototype_receipt.json").read_bytes()),
        context="saved synthetic receipt",
    )


def _rehash(receipt: JsonObject) -> bytes:
    receipt["receipt_sha256"] = _digest(
        receipt_bytes({key: value for key, value in receipt.items() if key != "receipt_sha256"})
    )
    return receipt_bytes(receipt)


def _set(receipt: JsonObject, path: tuple[str, ...], value: object) -> None:
    target = receipt
    for key in path[:-1]:
        target = require_object(target[key], context="synthetic mutation parent")
    target[path[-1]] = value


def _negative(reason: str) -> JsonObject:
    """A structural derivative of the saved synthetic receipt, not a new trial."""
    receipt = _prototype()
    receipt["status"] = "negative_evidence"
    receipt["reasons"] = [reason]
    receipt["waveform"] = None
    receipt["overlay"] = None
    return receipt


def test_saved_prototype_has_separate_file_and_logical_identity() -> None:
    data = (FIXTURES / "prototype_receipt.json").read_bytes()
    reference = read_ctg_reference(data)
    assert isinstance(reference, CtgReference)
    assert reference.profile_version == PROFILE_VERSION == "ctg-reference-compatibility-0.1-draft"
    assert reference.document_kind == "prototype_receipt"
    assert reference.schema_version == "ctg-evidence-0.1"
    assert reference.document_sha256 == _digest(data) == PROTOTYPE_FILE_SHA256
    assert reference.logical_receipt_sha256 == PROTOTYPE_LOGICAL_SHA256
    assert reference.document_sha256 != reference.logical_receipt_sha256
    assert reference.original_bytes == data
    assert reference.receipt_status == "accepted_synthetic"
    assert reference.reasons == ("partial_signal_loss",)
    assert reference.source_sha256 == SYNTHETIC_SOURCE_SHA256
    assert reference.validation_scope == "prototype_envelope_bindings_and_waveform"
    assert reference.mapping_status == "not_converted"
    assert reference.clinical_interpretation == "disabled"
    assert reference.timeline_admission == "blocked"
    assert reference.unmapped_sections
    assert read_ctg_reference(data) == reference
    field_name = "receipt_status"
    with pytest.raises(FrozenInstanceError, match="cannot assign to field"):
        setattr(reference, field_name, "clinical_admitted")


def test_whitespace_changes_file_identity_without_changing_logical_receipt() -> None:
    first = read_ctg_reference((FIXTURES / "prototype_receipt.json").read_bytes())
    formatted = json.dumps(_prototype(), indent=2, sort_keys=False).encode()
    second = read_ctg_reference(formatted)
    assert second.original_bytes == formatted
    assert second.document_sha256 != first.document_sha256
    assert second.logical_receipt_sha256 == first.logical_receipt_sha256
    assert second.waveform == first.waveform


def test_saved_schema_is_a_design_reference_and_never_a_research_receipt() -> None:
    data = (FIXTURES / "research_schema.json").read_bytes()
    reference = read_ctg_reference(data)
    assert reference.document_kind == "research_schema"
    assert reference.schema_version == "0.1.0-draft"
    assert reference.document_sha256 == _digest(data) == RESEARCH_SCHEMA_SHA256
    assert reference.original_bytes == data
    assert reference.validation_scope == "pinned_design_reference"
    assert reference.logical_receipt_sha256 is None
    assert reference.receipt_status is None
    assert reference.source_sha256 is None
    assert reference.waveform is None
    assert reference.mapping_status == "not_converted"
    assert reference.clinical_interpretation == "disabled"
    assert reference.timeline_admission == "blocked"


def test_modified_research_schema_is_not_silently_repinned() -> None:
    data = (FIXTURES / "research_schema.json").read_bytes()
    with pytest.raises(ValueError, match="unsupported or changed CTG research schema reference"):
        read_ctg_reference(data + b"\n")


def test_research_instance_requires_a_future_versioned_mapping() -> None:
    candidate: JsonObject = {"schema_version": "0.1.0-draft", "raw_source": {}}
    with pytest.raises(
        ValueError, match="research receipt instances require a future versioned mapping"
    ):
        read_ctg_reference(receipt_bytes(candidate))


@pytest.mark.parametrize(
    "change",
    [
        {"schema_version": "ctg-evidence-0.2"},
        {"schema_version": "0.1.0-draft", "raw_source": {}},
        {"raw_source": {}},
        {"$schema": "https://json-schema.org/draft/2020-12/schema"},
        {"unrecognised": True},
    ],
)
def test_unknown_versions_and_mixed_envelopes_are_rejected(change: JsonObject) -> None:
    receipt = _prototype()
    receipt.update(change)
    with pytest.raises(ValueError, match=r"(version|schema|unsupported)"):
        read_ctg_reference(_rehash(receipt))


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"\xff",
        b"[]",
        b"null",
        b'{"schema_version":"ctg-evidence-0.1","schema_version":"ctg-evidence-0.1"}',
        b'{"field":NaN}',
        b'{"field":Infinity}',
        b'{"field":-Infinity}',
        b'{"field":1e999}',
        b'{"field":"\\ud800"}',
    ],
)
def test_ambiguous_or_non_json_documents_are_rejected(data: bytes) -> None:
    with pytest.raises(ValueError, match=r"(JSON|object|UTF)"):
        read_ctg_reference(data)


@given(st.binary(min_size=0, max_size=64))
def test_small_arbitrary_bytes_cannot_be_admitted_as_ctg_evidence(data: bytes) -> None:
    with pytest.raises(ValueError, match=r"(CTG|JSON|object|UTF|version)"):
        read_ctg_reference(data)


def test_outer_fingerprint_detects_unrehased_receipt_changes() -> None:
    receipt = _prototype()
    receipt["reasons"] = ["invented_reason"]
    with pytest.raises(ValueError, match="receipt fingerprint"):
        read_ctg_reference(receipt_bytes(receipt))


@pytest.mark.parametrize(
    "path",
    [
        ("source", "source_sha256"),
        ("calibration", "parameters", "source_sha256"),
        ("calibration", "calibration_sha256"),
        ("waveform", "waveform_sha256"),
        ("overlay", "source_sha256"),
        ("overlay", "calibration_sha256"),
        ("overlay", "waveform_sha256"),
    ],
)
def test_outer_rehash_cannot_repair_broken_inner_bindings(path: tuple[str, ...]) -> None:
    receipt = _prototype()
    _set(receipt, path, "sha256:" + "0" * 64)
    with pytest.raises(ValueError, match=r"(binding|fingerprint)"):
        read_ctg_reference(_rehash(receipt))


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("source", "data_class"), "institutionally_authorized_source"),
        (("calibration", "confidence_basis"), "independent_probability"),
        (("model", "status"), "research_scored"),
        (("model", "model_identity"), "unqualified-model"),
        (("model", "features", "acidosis_risk"), 0.8),
        (("overlay", "verification"), "human_verified"),
        (("clinical_interpretation",), "enabled"),
    ],
)
def test_self_consistent_hashes_do_not_admit_promoted_claims(
    path: tuple[str, ...], value: object
) -> None:
    receipt = _prototype()
    _set(receipt, path, value)
    with pytest.raises(ValueError, match=r"(source|confidence|model|overlay|clinical|governance)"):
        read_ctg_reference(_rehash(receipt))


def test_masks_units_and_pixel_resolution_are_preserved_without_interpolation() -> None:
    reference = read_ctg_reference((FIXTURES / "prototype_receipt.json").read_bytes())
    waveform = reference.waveform
    assert waveform is not None
    assert waveform.sample_rate_hz == 4
    assert len(waveform.fhr_bpm) == len(waveform.toco_relative) == 481
    assert waveform.effective_pixel_rate_hz == 4.0008
    assert waveform.fhr_status.count("ambiguous") == waveform.fhr_bpm.count(None) == 4
    assert waveform.toco_status.count("ambiguous") == waveform.toco_relative.count(None) == 1
    assert waveform.fhr_status.count("missing") == waveform.toco_status.count("missing") == 0
    original = require_object(json.loads(reference.original_bytes), context="retained receipt")
    saved_waveform = require_object(original["waveform"], context="retained waveform")
    fhr = require_object(saved_waveform["fhr"], context="saved FHR")
    toco = require_object(saved_waveform["toco"], context="saved TOCO")
    assert fhr["units"] == "bpm"
    assert toco["units"] == "relative"
    assert fhr["signal_loss_percent"] == 0.831601
    assert toco["signal_loss_percent"] == 0.2079


def test_clock_and_uninspected_annotation_inventory_are_not_promoted() -> None:
    reference = read_ctg_reference((FIXTURES / "prototype_receipt.json").read_bytes())
    original = require_object(json.loads(reference.original_bytes), context="retained receipt")
    timing = require_object(original["timing"], context="retained timing")
    assert timing["start_utc"] == "2000-01-01T14:00:30Z"
    assert timing["strip_offset_seconds"] == 120
    assert timing["clock_correction_seconds"] == -30
    assert original["contemporaneous_annotations"] == []
    assert original["retrospective_panel_review"] == []
    assert "contemporaneous_annotations" in reference.unmapped_sections
    assert "retrospective_panel_review" in reference.unmapped_sections
    assert reference.timeline_admission == "blocked"


def _unverified_annotations(receipt: JsonObject) -> None:
    receipt["contemporaneous_annotations"] = [
        {
            "source_sha256": SYNTHETIC_SOURCE_SHA256,
            "region": [1.0, 2.0, 3.0, 4.0],
            "text": "Synthetic caller transcription",
            "author_role": "midwife",
            "recorded_at": interpret_clock("unknown"),
            "available_at": interpret_clock("unknown"),
            "verification": "caller_transcription_unverified",
        }
    ]
    receipt["retrospective_panel_review"] = [
        {
            "source_sha256": SYNTHETIC_SOURCE_SHA256,
            "text": "Synthetic retrospective statement; reviewer identity unavailable",
            "reviewed_at": interpret_clock("unknown"),
            "verification": "caller_appraisal_unverified",
        }
    ]


def test_nonempty_unverified_annotations_are_retained_without_inventing_authority() -> None:
    receipt = _prototype()
    _unverified_annotations(receipt)
    data = _rehash(receipt)
    reference = read_ctg_reference(data)
    assert reference.original_bytes == data
    retained = require_object(json.loads(reference.original_bytes), context="retained receipt")
    assert retained["contemporaneous_annotations"] == receipt["contemporaneous_annotations"]
    assert retained["retrospective_panel_review"] == receipt["retrospective_panel_review"]
    assert reference.mapping_status == "not_converted"
    assert reference.timeline_admission == "blocked"


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("contemporaneous_annotations", "verification", "manual_verified"),
        ("retrospective_panel_review", "verification", "human_verified"),
        ("retrospective_panel_review", "reviewer_kind", "human"),
        ("contemporaneous_annotations", "source_sha256", "sha256:" + "f" * 64),
        ("retrospective_panel_review", "source_sha256", "sha256:" + "f" * 64),
    ],
)
def test_annotations_cannot_silently_gain_verification_or_change_source(
    section: str, key: str, value: str
) -> None:
    receipt = _prototype()
    _unverified_annotations(receipt)
    entries = receipt[section]
    assert is_array(entries)
    require_object(entries[0], context="synthetic annotation")[key] = value
    with pytest.raises(ValueError, match=r"(annotation|panel|review|binding)"):
        read_ctg_reference(_rehash(receipt))


@pytest.mark.parametrize(
    ("reason", "status", "confidence", "keep_parameters"),
    [
        ("calibration_missing", "missing", None, False),
        ("calibration_missing_scale", "rejected", 1.0, False),
        ("insufficient_calibration_confidence", "rejected", -1.0, False),
        ("insufficient_calibration_confidence", "rejected", 2.0, False),
        ("calibration_outside_scan", "rejected", 1.0, True),
        ("invalid_png", "rejected", 1.0, True),
    ],
)
def test_negative_calibration_evidence_is_retained_without_admission(
    reason: str, status: str, confidence: float | None, keep_parameters: bool
) -> None:
    receipt = _negative(reason)
    calibration = require_object(receipt["calibration"], context="negative calibration")
    calibration["status"] = status
    calibration["confidence"] = confidence
    if not keep_parameters:
        calibration["parameters"] = None
        calibration["calibration_sha256"] = None
    data = _rehash(receipt)
    reference = read_ctg_reference(data)
    assert reference.receipt_status == "negative_evidence"
    assert reference.reasons == (reason,)
    assert reference.original_bytes == data
    assert reference.waveform is None
    assert reference.validation_scope == "prototype_envelope_and_bindings"
    assert reference.timeline_admission == "blocked"


def test_negative_extraction_can_retain_a_waveform_without_admitting_it() -> None:
    receipt = _prototype()
    receipt["status"] = "negative_evidence"
    receipt["reasons"] = ["channel_extraction_failed"]
    receipt["overlay"] = None
    wave = require_object(receipt["waveform"], context="negative waveform")
    fhr = require_object(wave["fhr"], context="negative FHR")
    fhr.update(
        {
            "values": [None] * 481,
            "sample_status": ["missing"] * 481,
            "missing_samples": 481,
            "ambiguous_samples": 0,
            "signal_loss_percent": 100.0,
            "ambiguous_percent": 0.0,
        }
    )
    wave["waveform_sha256"] = _digest(
        receipt_bytes({key: value for key, value in wave.items() if key != "waveform_sha256"})
    )
    data = _rehash(receipt)
    reference = read_ctg_reference(data)
    assert reference.original_bytes == data
    assert reference.receipt_status == "negative_evidence"
    assert reference.reasons == ("channel_extraction_failed",)
    assert reference.waveform is None
    assert reference.validation_scope == "prototype_envelope_and_bindings"


def test_empty_source_negative_receipt_is_valid_failed_input_evidence() -> None:
    receipt = digitize_ctg(b"", calibration=None, data_class="generated_synthetic").receipt
    reference = read_ctg_reference(receipt_bytes(receipt))
    assert reference.receipt_status == "negative_evidence"
    assert reference.reasons == ("unsupported_media",)
    assert reference.source_sha256 == _digest(b"")
    assert reference.waveform is None


def test_oversized_source_negative_evidence_does_not_inherit_accepted_size_limit() -> None:
    receipt = _negative("invalid_or_oversized_png")
    source = require_object(receipt["source"], context="oversized source declaration")
    source["byte_count"] = 16_000_001
    receipt["calibration"] = {
        "status": "rejected",
        "confidence": None,
        "confidence_basis": "caller_declared_not_probability",
        "parameters": None,
        "calibration_sha256": None,
    }
    data = _rehash(receipt)
    reference = read_ctg_reference(data)
    assert reference.receipt_status == "negative_evidence"
    assert reference.reasons == ("invalid_or_oversized_png",)
    assert reference.original_bytes == data
    assert reference.waveform is None


@pytest.mark.parametrize("defect", ["sample_rate", "pressure_units", "filled_gap"])
def test_rehashed_waveform_still_requires_numeric_domain_checks(defect: str) -> None:
    receipt = _prototype()
    wave = require_object(receipt["waveform"], context="changed waveform")
    if defect == "sample_rate":
        wave["sample_rate_hz"] = 3
        expected_error = "unsupported CTG sample rate or resolution"
    elif defect == "pressure_units":
        require_object(wave["toco"], context="changed TOCO")["units"] = "mmHg"
        expected_error = "invalid CTG channel dimensions or units"
    else:
        fhr = require_object(wave["fhr"], context="changed FHR")
        values, statuses = fhr["values"], fhr["sample_status"]
        assert is_array(values)
        assert is_array(statuses)
        values[statuses.index("ambiguous")] = 0.0
        expected_error = "missing CTG sample must be null"
    wave["waveform_sha256"] = _digest(
        receipt_bytes({key: value for key, value in wave.items() if key != "waveform_sha256"})
    )
    require_object(receipt["overlay"], context="changed overlay")["waveform_sha256"] = wave[
        "waveform_sha256"
    ]
    with pytest.raises(ValueError, match=expected_error):
        read_ctg_reference(_rehash(receipt))


def test_reader_works_in_a_stdlib_only_process() -> None:
    script = """
import sys
from pathlib import Path
from adapters.ctg_evidence.compatibility import read_ctg_reference
root = Path('tests/fixtures/ctg_reference')
for name in ('prototype_receipt.json', 'research_schema.json'):
    reference = read_ctg_reference((root / name).read_bytes())
    assert reference.timeline_admission == 'blocked'
assert 'PIL' not in sys.modules
assert 'jsonschema' not in sys.modules
print('reference reader uses no optional runtime')
"""
    result = subprocess.run(
        [sys.executable, "-S", "-c", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert result.stdout == "reference reader uses no optional runtime\n"


@pytest.mark.parametrize("document", [None, "{}", 0, bytearray(b"{}")])
def test_reference_boundary_requires_immutable_bytes(document: object) -> None:
    with pytest.raises(ValueError, match="requires 1 to 8000000 UTF-8 bytes"):
        read_ctg_reference(document)


def test_oversized_and_deeply_nested_nonreceipt_documents_are_rejected() -> None:
    with pytest.raises(ValueError, match="requires 1 to 8000000 UTF-8 bytes"):
        read_ctg_reference(b" " * 8_000_001)
    # Python versions differ in when deep arrays exceed their JSON recursion limit.
    with pytest.raises(
        ValueError,
        match=r"(invalid CTG reference JSON|CTG reference must be a string-keyed object)",
    ):
        read_ctg_reference(b"[" * 2_000 + b"]" * 2_000)


@pytest.mark.parametrize(
    "digest",
    [None, "0" * 64, "SHA256:" + "0" * 64, "sha256:" + "A" * 64],
)
def test_receipt_digest_requires_the_prototype_convention(digest: object) -> None:
    receipt = _prototype()
    receipt["receipt_sha256"] = digest
    with pytest.raises(ValueError, match="invalid CTG receipt digest"):
        read_ctg_reference(receipt_bytes(receipt))


@pytest.mark.parametrize(
    ("path", "value", "error"),
    [
        (("algorithm_version",), "synthetic-affine-dark-ink-0.2", "algorithm version"),
        (("status",), "complete", "invalid CTG receipt status"),
        (("reasons",), None, "invalid CTG receipt reasons"),
        (("reasons",), [None], "invalid CTG receipt reason"),
        (("reasons",), [" "], "invalid CTG receipt reason"),
        (("source", "byte_count"), True, "invalid CTG synthetic source declaration"),
        (("source", "byte_count"), -1, "invalid CTG synthetic source declaration"),
        (("source", "media_type"), "application/pdf", "invalid CTG synthetic source declaration"),
        (("calibration", "status"), "verified", "invalid CTG calibration status"),
        (("calibration", "confidence"), True, "invalid CTG calibration status"),
        (("calibration", "confidence"), 10**400, "invalid CTG calibration status"),
    ],
)
def test_rehashed_envelope_cannot_change_contract_or_declaration(
    path: tuple[str, ...], value: object, error: str
) -> None:
    receipt = _prototype()
    _set(receipt, path, value)
    with pytest.raises(ValueError, match=error):
        read_ctg_reference(_rehash(receipt))


def test_negative_evidence_requires_an_explanation() -> None:
    receipt = _negative("calibration_missing")
    receipt["reasons"] = []
    with pytest.raises(ValueError, match="negative CTG evidence requires a reason"):
        read_ctg_reference(_rehash(receipt))


@pytest.mark.parametrize(
    "contradiction",
    ["hash_without_parameters", "accepted_without_parameters", "missing_with_confidence"],
)
def test_negative_calibration_retention_does_not_admit_contradictory_bindings(
    contradiction: str,
) -> None:
    receipt = _negative("calibration_missing")
    calibration = require_object(receipt["calibration"], context="missing calibration")
    calibration.update(
        {
            "status": "missing",
            "confidence": None,
            "parameters": None,
            "calibration_sha256": None,
        }
    )
    if contradiction == "hash_without_parameters":
        calibration["calibration_sha256"] = "sha256:" + "0" * 64
        error = "CTG calibration binding invalid"
    elif contradiction == "accepted_without_parameters":
        calibration["status"] = "accepted"
        error = "CTG calibration binding invalid"
    else:
        calibration["confidence"] = 1.0
        error = "missing CTG calibration cannot assert confidence"
    with pytest.raises(ValueError, match=error):
        read_ctg_reference(_rehash(receipt))


def test_negative_evidence_cannot_claim_a_completed_overlay() -> None:
    receipt = _prototype()
    receipt["status"] = "negative_evidence"
    receipt["reasons"] = ["channel_extraction_failed"]
    with pytest.raises(ValueError, match="negative CTG evidence cannot assert an overlay"):
        read_ctg_reference(_rehash(receipt))


@pytest.mark.parametrize("entries", [None, "uninspected", [None] * 65])
def test_annotation_container_and_count_remain_bounded(entries: object) -> None:
    receipt = _prototype()
    receipt["contemporaneous_annotations"] = entries
    with pytest.raises(ValueError, match="invalid CTG contemporaneous_annotations"):
        read_ctg_reference(_rehash(receipt))


@pytest.mark.parametrize(
    ("key", "value", "error"),
    [
        ("author_role", "radiologist", "invalid CTG annotation role"),
        ("region", [1.0, 2.0, 3.0], "invalid CTG annotation region"),
        ("region", [1.0, 2.0, True, 4.0], "invalid CTG annotation region"),
        ("text", " ", "CTG annotation binding or verification invalid"),
        ("recorded_at", "unknown", "CTG annotation clock must be a string-keyed object"),
    ],
)
def test_unverified_annotations_still_require_their_declared_structure(
    key: str, value: object, error: str
) -> None:
    receipt = _prototype()
    _unverified_annotations(receipt)
    entries = receipt["contemporaneous_annotations"]
    assert is_array(entries)
    require_object(entries[0], context="changed annotation")[key] = value
    with pytest.raises(ValueError, match=error):
        read_ctg_reference(_rehash(receipt))
