"""Invented CXR evidence with independently specified times and model signals."""

from __future__ import annotations

import hashlib

from adapters.cxr_evidence import CxrRaster
from adapters.cxr_evidence.images import CxrImage, Projection, QualityFlag, admit_image
from tests.fixtures.synthetic_cxr import phantom_png, synthetic_review
from tools.json_shapes import JsonObject, is_array, require_object

CASE_REF = "synthetic:case-a"
RECIPIENT_REF = "synthetic:ward-a"
TIME_BASIS = "synthetic:clock-a"
REPORT_REF = "synthetic:radiology-source"
ACTION_REF = "synthetic:action-source"
REPORT_HASH = hashlib.sha256(b"invented radiology account without patient data").hexdigest()
ACTION_HASH = hashlib.sha256(b"invented feeding action without patient data").hexdigest()
_DEFAULT_OUTPUT = object()


def mapping(value: object) -> JsonObject:
    return require_object(value, context="synthetic CXR test value")


def sequence(value: object) -> list[object]:
    assert is_array(value), "synthetic CXR test value must be a list"
    return value


def first_row(document: JsonObject, key: str) -> JsonObject:
    return mapping(sequence(document[key])[0])


def accepted_image(
    *,
    variant: int = 0,
    width: int = 192,
    height: int = 256,
    projection: Projection = "AP",
    rotation: QualityFlag = "acceptable",
    inspiration: QualityFlag = "acceptable",
) -> CxrImage:
    data = phantom_png(width=width, height=height, variant=variant)
    return admit_image(
        data,
        review=synthetic_review(data),
        projection=projection,
        rotation=rotation,
        inspiration=inspiration,
    )


def time_anchor(
    timestamp: str | None,
    *,
    source_ref: str = REPORT_REF,
    source_sha256: str = REPORT_HASH,
    time_basis: str = TIME_BASIS,
) -> JsonObject:
    return {
        "timestamp": timestamp,
        "source_ref": source_ref,
        "source_sha256": source_sha256,
        "time_basis": time_basis,
        "unknown_reason": "not_documented" if timestamp is None else None,
    }


def evidence_context(image: CxrImage) -> JsonObject:
    """No dates, references, accounts or clinical events come from a real record."""
    return {
        "case_ref": CASE_REF,
        "acquisition": time_anchor(
            "2040-01-01T10:00:00Z",
            source_ref="synthetic:cxr-source",
            source_sha256=image.source_sha256,
        ),
        "report_signed": time_anchor("2040-01-01T10:04:00Z"),
        "report_available": time_anchor("2040-01-01T10:05:00Z"),
        "report_recipient_ref": RECIPIENT_REF,
        "accounts": [
            {
                "account_id": "synthetic:account-a",
                "case_ref": CASE_REF,
                "image_source_sha256": image.source_sha256,
                "source_ref": REPORT_REF,
                "source_sha256": REPORT_HASH,
                "source_span": {"start_byte": 0, "end_byte": 16},
                "role": "radiology",
                "recipient_ref": RECIPIENT_REF,
                "documented_at": time_anchor("2040-01-01T10:04:00Z"),
                "available_at": time_anchor("2040-01-01T10:05:00Z"),
                "supersedes": None,
                "assertions": [
                    {"topic": "pneumothorax", "polarity": "negated"},
                    {"topic": "NGT", "polarity": "affirmed"},
                ],
            }
        ],
        "actions": [
            {
                "action_id": "synthetic:action-a",
                "case_ref": CASE_REF,
                "image_source_sha256": image.source_sha256,
                "source_ref": ACTION_REF,
                "source_sha256": ACTION_HASH,
                "source_span": {"start_byte": 0, "end_byte": 12},
                "action_type": "feeding_started",
                "recipient_ref": RECIPIENT_REF,
                "occurred_at": time_anchor(
                    "2040-01-01T10:06:00Z", source_ref=ACTION_REF, source_sha256=ACTION_HASH
                ),
                "documented_at": time_anchor(
                    "2040-01-01T10:07:00Z", source_ref=ACTION_REF, source_sha256=ACTION_HASH
                ),
            }
        ],
        "review_threshold": 0.5,
    }


def backend_identity() -> JsonObject:
    return {
        "backend_id": "synthetic:fixed-backend",
        "model_id": "synthetic:phantom-signals",
        "model_revision": "test-v1",
        "runtime": "python-test-double",
        "device": "cpu",
        "quantisation": "none",
        "preprocessing_revision": "identity-v1",
        "task_head_revision": None,
        "weights_sha256": None,
        "supported_projections": ["AP", "PA"],
        "supported_tasks": ["tube_localisation", "abnormality_scoring"],
        "network_access": "disabled",
        "data_boundary": "synthetic_only",
    }


def result_document(raster_sha256: str) -> JsonObject:
    return {
        "schema_version": "0.1.0",
        "raster_sha256": raster_sha256,
        "coordinate_system": "full_raster_normalised_xyxy",
        "geometry_transform": "identity",
        "score_semantics": "uncalibrated_research_signal",
        "tube_signals": [
            {
                "signal_id": "synthetic:ngt-signal",
                "device": "NGT",
                "status": "observed",
                "localisation_confidence": 0.8,
                "tip_box": [0.45, 0.65, 0.55, 0.75],
                "heatmap": None,
                "reason": None,
            }
        ],
        "abnormality_signals": [
            {
                "signal_id": "synthetic:pleural-signal",
                "label": "pneumothorax",
                "status": "observed",
                "score": 0.9,
                "region": [0.1, 0.15, 0.25, 0.45],
                "heatmap": {
                    "width": 2,
                    "height": 2,
                    "values": [0.0, 0.5, 1.0, 0.25],
                    "method": "synthetic_fixture",
                },
                "reason": None,
            }
        ],
    }


class SyntheticBackend:
    """Protocol double whose fixed signals are not an image-analysis result."""

    def __init__(
        self,
        *,
        identity: object = _DEFAULT_OUTPUT,
        output: object = _DEFAULT_OUTPUT,
        failure: Exception | None = None,
    ) -> None:
        self.identity = backend_identity() if identity is _DEFAULT_OUTPUT else identity
        self.output = output
        self.failure = failure
        self.seen: list[CxrRaster] = []

    def describe(self) -> object:
        return self.identity

    def infer(self, image: CxrRaster) -> object:
        self.seen.append(image)
        if self.failure is not None:
            raise self.failure
        return (
            result_document(image.raster_sha256) if self.output is _DEFAULT_OUTPUT else self.output
        )


def comparisons(document: JsonObject, *, kind: str | None = None) -> list[JsonObject]:
    rows = [mapping(row) for row in sequence(document["comparisons"])]
    return rows if kind is None else [row for row in rows if row["kind"] == kind]
