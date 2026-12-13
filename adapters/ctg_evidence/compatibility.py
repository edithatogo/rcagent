"""Read pinned CTG references without converting them into research receipts.

The projection is for technical reference handling only. Negative receipts keep
their failed-input evidence opaque; neither source authenticity nor timeline,
clinical, annotation-inventory or research-schema admission is established.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Literal

from tools.json_shapes import is_array, require_object

from . import prepare_model_input, receipt_bytes
from .contracts import CtgModelInput

PROFILE_VERSION = "ctg-reference-compatibility-0.1-draft"
RESEARCH_SCHEMA_SHA256 = "sha256:b93b6e4f98bf9d5c4986e1708d1c51c51a274698fdae0bf3aeeb1ef693d02b07"
_RESEARCH_ID = "urn:rcagent:ctg-evidence-receipt:draft:0.1.0"
_ROOT_FIELDS: frozenset[str] = frozenset(
    [
        "schema_version",
        "algorithm_version",
        "status",
        "reasons",
        "source",
        "calibration",
        "timing",
        "waveform",
        "model",
        "contemporaneous_annotations",
        "retrospective_panel_review",
        "overlay",
        "clinical_interpretation",
        "receipt_sha256",
    ]
)
_UNMAPPED = (
    "source",
    "calibration",
    "timing",
    "waveform",
    "model",
    "contemporaneous_annotations",
    "retrospective_panel_review",
    "overlay",
)


@dataclass(frozen=True)
class CtgReference:
    """Immutable partial view; original bytes retain every unmapped statement.

    ``waveform`` reuses the existing immutable technical-input container. It
    contains no narrative or clocks and does not invoke a model. The source and
    overlay digests are references: their image bytes are not read or verified.
    """

    document_kind: Literal["prototype_receipt", "research_schema"]
    schema_version: Literal["ctg-evidence-0.1", "0.1.0-draft"]
    original_bytes: bytes = field(repr=False)
    document_sha256: str
    logical_receipt_sha256: str | None
    receipt_status: Literal["accepted_synthetic", "negative_evidence"] | None
    reasons: tuple[str, ...]
    source_sha256: str | None
    waveform: CtgModelInput | None
    validation_scope: Literal[
        "prototype_envelope_bindings_and_waveform",
        "prototype_envelope_and_bindings",
        "pinned_design_reference",
    ]
    unmapped_sections: tuple[str, ...]
    profile_version: str = field(default=PROFILE_VERSION, init=False)
    mapping_status: Literal["not_converted"] = field(default="not_converted", init=False)
    clinical_interpretation: Literal["disabled"] = field(default="disabled", init=False)
    timeline_admission: Literal["blocked"] = field(default="blocked", init=False)


def _digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _fingerprint(value: object, omitted: str) -> str:
    body = require_object(value, context="CTG fingerprint body")
    return _digest(receipt_bytes({key: item for key, item in body.items() if key != omitted}))


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def _object(value: object, fields: str, label: str) -> dict[str, object]:
    result = require_object(value, context=label)
    if set(result) != set(fields.split()):
        raise ValueError(f"unsupported {label} fields")
    return result


def _hash(value: object, label: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 71
        or not value.startswith("sha256:")
        or any(char not in "0123456789abcdef" for char in value[7:])
    ):
        raise ValueError(f"invalid {label} digest")
    return value


def _finite(value: object) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _governance(receipt: dict[str, object], source_hash: str) -> None:
    if receipt["clinical_interpretation"] != "disabled":
        raise ValueError("CTG clinical interpretation must remain disabled")
    model = _object(receipt["model"], "status reason model_identity features", "CTG model")
    features = _object(
        model["features"],
        "baseline_bpm variability_bpm decelerations acidosis_risk risk_endpoint",
        "CTG model features",
    )
    if (
        model["status"] != "not_run"
        or model["reason"] != "no_qualified_backend"
        or model["model_identity"] is not None
        or any(value is not None for value in features.values())
    ):
        raise ValueError("CTG model evidence must remain unrun with null features")
    for section, verification, extra in (
        (
            "contemporaneous_annotations",
            "caller_transcription_unverified",
            "region author_role recorded_at available_at",
        ),
        ("retrospective_panel_review", "caller_appraisal_unverified", "reviewed_at"),
    ):
        entries = receipt[section]
        if not is_array(entries) or len(entries) > 64:
            raise ValueError(f"invalid CTG {section}")
        for entry in entries:
            annotation = _object(
                entry, "source_sha256 text verification " + extra, "CTG annotation"
            )
            if (
                annotation["source_sha256"] != source_hash
                or annotation["verification"] != verification
                or not _text(annotation["text"])
            ):
                raise ValueError("CTG annotation binding or verification invalid")
            if section == "contemporaneous_annotations":
                if annotation["author_role"] not in ("midwife", "obstetrician"):
                    raise ValueError("invalid CTG annotation role")
                region = annotation["region"]
                if not is_array(region) or len(region) != 4 or not all(map(_finite, region)):
                    raise ValueError("invalid CTG annotation region")
            for clock_key in ("recorded_at", "available_at", "reviewed_at"):
                if clock_key in annotation:
                    require_object(annotation[clock_key], context="CTG annotation clock")


def _bindings(receipt: dict[str, object], source_hash: str) -> None:
    calibration = _object(
        receipt["calibration"],
        "status confidence confidence_basis parameters calibration_sha256",
        "CTG calibration",
    )
    if (
        calibration["status"] not in ("missing", "rejected", "accepted")
        or calibration["confidence_basis"] != "caller_declared_not_probability"
        or (calibration["confidence"] is not None and not _finite(calibration["confidence"]))
    ):
        raise ValueError("invalid CTG calibration status or confidence basis")
    parameters, calibration_hash = calibration["parameters"], calibration["calibration_sha256"]
    if parameters is None:
        if calibration_hash is not None or calibration["status"] == "accepted":
            raise ValueError("CTG calibration binding invalid")
    else:
        params = require_object(parameters, context="CTG calibration parameters")
        if (
            calibration["status"] == "missing"
            or params.get("source_sha256") != source_hash
            or params.get("confidence") != calibration["confidence"]
            or _digest(receipt_bytes(params)) != _hash(calibration_hash, "CTG calibration")
        ):
            raise ValueError("CTG calibration binding invalid")
    if calibration["status"] == "missing" and calibration["confidence"] is not None:
        raise ValueError("missing CTG calibration cannot assert confidence")
    waveform = receipt["waveform"]
    waveform_hash: str | None = None
    if waveform is not None:
        wave = require_object(waveform, context="CTG waveform")
        waveform_hash = _hash(wave.get("waveform_sha256"), "CTG waveform")
        if (
            calibration["status"] != "accepted"
            or _fingerprint(wave, "waveform_sha256") != waveform_hash
        ):
            raise ValueError("CTG waveform binding invalid")
    overlay = receipt["overlay"]
    if overlay is not None:
        image = _object(
            overlay,
            "source_sha256 calibration_sha256 waveform_sha256 overlay_sha256 renderer verification",
            "CTG overlay",
        )
        _hash(image["overlay_sha256"], "CTG overlay")
        if (
            image["source_sha256"] != source_hash
            or image["calibration_sha256"] != calibration_hash
            or image["waveform_sha256"] != waveform_hash
            or waveform_hash is None
            or image["verification"] != "visual_review_required"
            or not _text(image["renderer"])
        ):
            raise ValueError("CTG overlay binding or verification invalid")
    if receipt["status"] == "negative_evidence" and overlay is not None:
        raise ValueError("negative CTG evidence cannot assert an overlay")


def read_ctg_reference(document: object) -> CtgReference:
    """Read one bounded UTF-8 reference, without I/O, inference or conversion.

    Exact saved research-schema bytes are recognised, never treated as an
    instance or executed as a validator. Research instances remain unsupported.
    Prototype negative evidence receives envelope/binding checks only; failed
    waveform/calibration content stays in ``original_bytes``, without projection.
    Accepted waveform projection reuses the existing technical domain checks.
    """
    if not isinstance(document, bytes) or not 0 < len(document) <= 8_000_000:
        raise ValueError("CTG reference requires 1 to 8000000 UTF-8 bytes")
    try:
        decoded: object = json.loads(document.decode("utf-8"), object_pairs_hook=_unique_object)
        # Reject NaN, Infinity, overflow-to-infinity and unpaired Unicode surrogates.
        receipt_bytes(decoded)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ValueError("invalid CTG reference JSON") from exc
    value = require_object(decoded, context="CTG reference")
    document_hash = _digest(document)
    if "$schema" in value or "$id" in value:
        if value.get("$id") != _RESEARCH_ID or document_hash != RESEARCH_SCHEMA_SHA256:
            raise ValueError("unsupported or changed CTG research schema reference")
        return CtgReference(
            "research_schema",
            "0.1.0-draft",
            document,
            document_hash,
            None,
            None,
            (),
            None,
            None,
            "pinned_design_reference",
            tuple(sorted(value)),
        )
    if value.get("schema_version") == "0.1.0-draft":
        raise ValueError("research receipt instances require a future versioned mapping")
    if value.get("schema_version") != "ctg-evidence-0.1":
        raise ValueError("unsupported CTG receipt schema version")
    if (
        frozenset(value) != _ROOT_FIELDS
        or value["algorithm_version"] != "synthetic-affine-dark-ink-0.1"
    ):
        raise ValueError("unsupported CTG prototype fields or algorithm version")
    logical_hash = _hash(value["receipt_sha256"], "CTG receipt")
    if _fingerprint(value, "receipt_sha256") != logical_hash:
        raise ValueError("CTG receipt fingerprint mismatch")
    status: Literal["accepted_synthetic", "negative_evidence"]
    if value["status"] == "accepted_synthetic":
        status = "accepted_synthetic"
    elif value["status"] == "negative_evidence":
        status = "negative_evidence"
    else:
        raise ValueError("invalid CTG receipt status")
    raw_reasons = value["reasons"]
    if not is_array(raw_reasons):
        raise ValueError("invalid CTG receipt reasons")
    reasons: list[str] = []
    for reason in raw_reasons:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("invalid CTG receipt reason")
        reasons.append(reason)
    if status == "negative_evidence" and not reasons:
        raise ValueError("negative CTG evidence requires a reason")
    source = _object(
        value["source"], "source_sha256 byte_count media_type data_class", "CTG source"
    )
    source_hash = _hash(source["source_sha256"], "CTG source")
    size = source["byte_count"]
    if (
        source["data_class"] != "generated_synthetic"
        or type(size) is not int
        or size < 0
        or source["media_type"] not in ("image/png", "unsupported")
    ):
        raise ValueError("invalid CTG synthetic source declaration")
    _object(
        value["timing"],
        "anchor strip_offset_seconds clock_correction_seconds correction_evidence_ref start_utc status",
        "CTG timing",
    )
    _governance(value, source_hash)
    _bindings(value, source_hash)
    waveform = prepare_model_input(value) if status == "accepted_synthetic" else None
    return CtgReference(
        "prototype_receipt",
        "ctg-evidence-0.1",
        document,
        document_hash,
        logical_hash,
        status,
        tuple(reasons),
        source_hash,
        waveform,
        "prototype_envelope_bindings_and_waveform"
        if waveform is not None
        else "prototype_envelope_and_bindings",
        _UNMAPPED,
    )
