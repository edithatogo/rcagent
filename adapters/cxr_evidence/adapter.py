"""Synthetic-only image/account orchestration with an injected offline backend."""

from __future__ import annotations

import json

from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject, is_array

from .backend import CxrInferenceBackend, CxrRaster
from .comparison import comparisons
from .contract import checked, normalise_context, normalise_result, rows
from .images import CxrImage
from .receipt import CxrEvidenceReceipt


def build_receipt(
    image: CxrImage,
    *,
    context: object,
    backend: CxrInferenceBackend | None = None,
) -> CxrEvidenceReceipt:
    """Bind an admitted image, retrospective signals and supplied source accounts.

    No backend is configured by default. The backend receives no narrative,
    timestamps, source metadata or outcome information. Bad output is rejected;
    bounded backend execution failures are reported without exception contents.
    """
    image.validate()
    provenance = checked("image", image.provenance())
    context = normalise_context(context, image.source_sha256)
    identity: JsonObject | None = None
    result: JsonObject | None = None
    status = "not_configured"
    abstentions = ["backend_unavailable"]
    if backend is not None:
        try:
            description = backend.describe()
        except (RuntimeError, OSError):
            raise ValueError("CXR backend identity unavailable") from None
        identity = checked("identity", description)
        identity = checked("identity", json.loads(canonical_bytes(identity)))
        supported = identity["supported_projections"]
        if not is_array(supported):
            raise ValueError("invalid CXR backend projection support")
        if image.projection == "unknown" or image.projection not in supported:
            status = "unsupported_view"
            abstentions = [
                "unknown_projection" if image.projection == "unknown" else "unsupported_projection"
            ]
        elif image.rotation != "acceptable" or image.inspiration != "acceptable":
            status = "quality_abstention"
            abstentions = [
                reason
                for flag, reason in (("limited", "limited_quality"), ("unknown", "unknown_quality"))
                if flag in (image.rotation, image.inspiration)
            ]
        else:
            raster = CxrRaster(image.width, image.height, image.pixels, image.raster_sha256)
            try:
                raw = backend.infer(raster)
            except (RuntimeError, OSError):
                status, abstentions = "failed", ["backend_failed"]
            else:
                result = normalise_result(raw, image.raster_sha256, identity)
                status = "completed"
                observed = any(
                    signal["status"] == "observed"
                    for group in ("tube_signals", "abnormality_signals")
                    for signal in rows(result[group])
                )
                abstentions = [] if observed else ["no_observed_signals"]
    return CxrEvidenceReceipt.from_document(
        {
            "schema_version": "0.1.0",
            "purpose": "retrospective_evidence_review",
            "clinical_status": "research_only",
            "human_review_required": True,
            "model_signals_are_retrospective": True,
            "image": provenance,
            "context": context,
            "backend": identity,
            "backend_status": status,
            "result": result,
            "abstentions": sorted(abstentions),
            "comparisons": comparisons(context, result),
        }
    )
