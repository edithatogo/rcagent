"""Immutable canonical CXR receipts with revalidated derived cross-references."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, is_array, require_object

from .comparison import comparisons
from .contract import checked, normalise_context, normalise_result, rows, text_field


def _unique_pairs(pairs: list[tuple[str, object]]) -> JsonObject:
    result: JsonObject = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate CXR JSON key")
        result[key] = value
    return result


def _document(value: object) -> JsonObject:
    document = checked("receipt", value)
    document = require_object(json.loads(canonical_bytes(document)), context="CXR receipt")
    image = require_object(document["image"], context="CXR image provenance")
    review = require_object(image["pixel_review"], context="CXR pixel review")
    if review["source_sha256"] != image["source_sha256"]:
        raise ValueError("CXR pixel review source hash mismatch")
    if image["source_format"] == "PNG" and image["transform"] != "identity-gray8-v1":
        raise ValueError("CXR PNG transform mismatch")
    context = normalise_context(document["context"], text_field(image, "source_sha256"))
    document["context"] = context
    identity = document["backend"]
    result = document["result"]
    status = document["backend_status"]
    abstentions = document["abstentions"]
    if not is_array(abstentions):
        raise ValueError("invalid CXR abstentions")
    abstentions = sorted(abstentions, key=str)
    document["abstentions"] = abstentions
    if status == "not_configured":
        if identity is not None or result is not None or abstentions != ["backend_unavailable"]:
            raise ValueError("inconsistent CXR backend status")
    else:
        identity = checked("identity", identity)
        # These sets have no semantic ordering; canonical receipts sort them.
        for key in ("supported_tasks", "supported_projections"):
            items = identity[key]
            if not is_array(items):
                raise ValueError("invalid CXR backend support")
            identity[key] = sorted(items, key=str)
        projections = identity["supported_projections"]
        if not is_array(projections):
            raise ValueError("invalid CXR backend projections")
        if status == "completed":
            if image["projection"] not in projections:
                raise ValueError("CXR completed status has unsupported projection")
            if image["rotation"] != "acceptable" or image["inspiration"] != "acceptable":
                raise ValueError("CXR completed status has unreviewed image quality")
            result = normalise_result(result, text_field(image, "raster_sha256"), identity)
            observed = any(
                signal["status"] == "observed"
                for group in ("tube_signals", "abnormality_signals")
                for signal in rows(result[group])
            )
            expected = [] if observed else ["no_observed_signals"]
            if abstentions != expected:
                raise ValueError("inconsistent CXR signal abstention status")
        elif result is not None:
            raise ValueError("non-completed CXR backend status cannot contain results")
        elif status == "failed" and abstentions != ["backend_failed"]:
            raise ValueError("inconsistent CXR failed backend status")
        elif status == "unsupported_view":
            expected = (
                "unknown_projection"
                if image["projection"] == "unknown"
                else "unsupported_projection"
            )
            if abstentions != [expected] or image["projection"] in projections:
                raise ValueError("inconsistent CXR unsupported projection status")
        elif status == "quality_abstention":
            quality = (image["rotation"], image["inspiration"])
            expected = [
                reason
                for flag, reason in (("limited", "limited_quality"), ("unknown", "unknown_quality"))
                if flag in quality
            ]
            if not expected or abstentions != expected:
                raise ValueError("inconsistent CXR quality abstention status")
        document["backend"] = identity
    document["result"] = result
    normal_result = None if result is None else require_object(result, context="CXR result")
    derived = comparisons(context, normal_result)
    if document["comparisons"] != derived:
        raise ValueError("CXR derived comparison integrity mismatch")
    return document


@dataclass(frozen=True, slots=True)
class CxrEvidenceReceipt:
    """Validated immutable bytes; returned dictionaries are detached copies.

    The digest binds this software receipt. It does not authenticate its caller,
    prove source accuracy, establish privacy or confer clinical authority.
    """

    _canonical: bytes

    def __post_init__(self) -> None:
        if type(self._canonical) is not bytes or len(self._canonical) > 16 * 1024 * 1024:
            raise ValueError("invalid CXR receipt byte envelope")
        try:
            value: object = json.loads(self._canonical, object_pairs_hook=_unique_pairs)
        except (ValueError, UnicodeError, RecursionError) as exc:
            raise ValueError("invalid CXR receipt JSON") from exc
        object.__setattr__(self, "_canonical", canonical_bytes(_document(value)))

    @classmethod
    def from_document(cls, value: object) -> CxrEvidenceReceipt:
        return cls(canonical_bytes(_document(value)))

    def to_dict(self) -> JsonObject:
        return require_object(json.loads(self._canonical), context="CXR receipt")

    def to_json(self) -> str:
        return self._canonical.decode("utf-8")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self._canonical).hexdigest()
