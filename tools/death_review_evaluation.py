"""Finite development accounting over existing synthetic death-review contracts.

This module runs no models. Full-source D1 audits are separate from the D3
decision-time inputs and never feed the packet or classification methods.
References are authored/derived development fixtures, not semantic adjudication.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path

from tools.death_review import assemble_death_review_packet
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw08_d1_extraction import VIEW as D1_VIEW
from tools.faw08_d1_extraction import extract_case
from tools.faw11_b1_evaluation import context_predictions
from tools.faw11_d4_comparison import D4View, Prediction, make_view, regex_predictions
from tools.json_shapes import JsonObject, is_array, require_object

ROOT = Path(__file__).parents[1]
FIXTURE_PATH = "tests/fixtures/death-review/profile-cases.json"
PREPARATION_PATH = "conductor/research/death-review/evaluation-preparation-20261220.json"
_ERROR = "invalid death-review development manifest"
_REJECTIONS = (KeyError, TypeError, ValueError, UnicodeError, RecursionError, OverflowError)
_CASE_FIELDS = {
    "case_id",
    "root_family_id",
    "partition",
    "fixture_provenance",
    "source_families",
    "case",
    "profile",
    "concern_inventory",
    "reference_visible_event_ids",
    "reference_family_concern_event_ids",
}
_METHODS: tuple[tuple[str, Callable[[object, D4View], list[Prediction]]], ...] = (
    ("regex", regex_predictions),
    ("token_section_context", context_predictions),
)


def _text(value: object, limit: int = 128) -> str:
    if not isinstance(value, str) or type(value) is not str or not 1 <= len(value) <= limit:
        raise ValueError(_ERROR)
    return value


def _rows(value: object, maximum: int = 64) -> list[JsonObject]:
    if not is_array(value) or type(value) is not list or len(value) > maximum:
        raise ValueError(_ERROR)
    return [require_object(row, context="development record") for row in value]


def _ids(value: object) -> list[str]:
    if not is_array(value) or type(value) is not list or len(value) > 64:
        raise ValueError(_ERROR)
    result = [_text(item) for item in value]
    if len(result) != len(set(result)):
        raise ValueError(_ERROR)
    return result


def _prepare(fixtures: object, expected: object) -> list[JsonObject]:
    try:
        root = require_object(fixtures, context="development fixtures")
        if (
            set(root) != {"schema_version", "data_class", "reference_origin", "cases"}
            or root["schema_version"] != "death-review-fixtures-1.0"
            or root["data_class"] != "generated_synthetic"
        ):
            raise ValueError(_ERROR)
        _text(root["reference_origin"], 1024)
        cases = _rows(root["cases"], 32)
        if not cases:
            raise ValueError(_ERROR)
        identities: set[str] = set()
        source_families: dict[str, str] = {}
        for case in cases:
            if set(case) != _CASE_FIELDS or case["partition"] != "development":
                raise ValueError(_ERROR)
            identity, family = _text(case["case_id"]), _text(case["root_family_id"])
            if identity in identities:
                raise ValueError(_ERROR)
            identities.add(identity)
            _text(case["fixture_provenance"], 1024)
            declared_sources = require_object(case["source_families"], context="source families")
            _ids(case["reference_visible_event_ids"])
            _ids(case["reference_family_concern_event_ids"])
            decision = require_object(case["case"], context="decision case")
            timeline = require_object(decision["timeline"], context="timeline")
            if timeline["case_id"] != identity:
                raise ValueError(_ERROR)
            sources = _rows(timeline["sources"], 32)
            if set(declared_sources) != {_text(source["id"]) for source in sources}:
                raise ValueError(_ERROR)
            for source in sources:
                _text(declared_sources[_text(source["id"])])
                digest = _text(source["fingerprint"])
                if source_families.setdefault(digest, family) != family:
                    raise ValueError(_ERROR)
        if len(canonical_bytes(fixtures)) > 2_097_152 or fingerprint(fixtures) != expected:
            raise ValueError(_ERROR)
        return cases
    except _REJECTIONS:
        raise ValueError(_ERROR) from None


def audit_sources(case_id: str, sources: object) -> list[JsonObject]:
    """Retain every source's independent D1 attempt and its existing 32-item limit."""
    result: list[JsonObject] = []
    for index, source in enumerate(_rows(sources, 32)):
        row: JsonObject = {
            "source_index": index,
            "scope": "full_source_audit_not_recipient_scoped",
            "status": "invalid",
            "extraction": None,
            "reason": "existing_d1_rejected_source",
        }
        if source.get("state") in ("missing", "withdrawn"):
            row.update(status="unavailable", reason="source_not_available")
        else:
            try:
                extraction = extract_case(
                    {
                        "case_id": case_id,
                        "permitted_view": D1_VIEW,
                        "date_order": "unknown",
                        "sources": [source],
                    }
                )
                row.update(status="completed", extraction=extraction, reason=None)
            except _REJECTIONS:
                result.append(row)
                continue
        result.append(row)
    return result


def _packet_attempt(row: JsonObject) -> JsonObject:
    try:
        packet = assemble_death_review_packet(row["case"], row["profile"], row["concern_inventory"])
        decision = require_object(packet["decision_packet"], context="packet decision")
        trace = require_object(packet["concern_trace"], context="concern trace")
        actual = {_text(event["event_id"]) for event in _rows(decision["events"])}
        visible_concerns = set(_ids(decision["family_concern_event_ids"]))
        represented = set(_ids(trace["represented_visible_concern_event_ids"]))
        expected = set(_ids(row["reference_visible_event_ids"]))
        expected_concerns = set(_ids(row["reference_family_concern_event_ids"]))
        return {
            "status": "completed",
            "packet_fingerprint": packet["packet_fingerprint"],
            "reference_comparison": {
                "basis": "authored_or_d3_derived_development_reference_not_semantic_truth",
                "expected_visible_event_count": len(expected),
                "observed_visible_event_count": len(actual),
                "missing_visible_event_ids": sorted(expected - actual),
                "unexpected_visible_event_ids": sorted(actual - expected),
                "reference_concern_count": len(expected_concerns),
                "missing_visible_concern_event_ids": sorted(expected_concerns - visible_concerns),
                "unexpected_visible_concern_event_ids": sorted(
                    visible_concerns - expected_concerns
                ),
                "unrepresented_reference_concern_event_ids": sorted(
                    expected_concerns - represented
                ),
            },
            "authority_flags_preserved": (
                packet["clinical_qualification"] == "none"
                and packet["operational_authority"] is False
            ),
            "semantic_verification": "not_performed",
        }
    except OSError:
        return {
            "status": "failed",
            "reference_comparison": None,
            "reason": "existing_packet_source_dependency_unavailable",
        }
    except _REJECTIONS:
        return {
            "status": "invalid",
            "reference_comparison": None,
            "reason": "existing_packet_contract_rejected_case",
        }


def _classification_attempts(case: object, family: str) -> list[JsonObject]:
    result: list[JsonObject] = []
    try:
        view = make_view(case, family, "development")
        record = require_object(case, context="decision case")
        labels = {_text(row["event_id"]): _text(row["kind"]) for row in _rows(record["labels"])}
        expected = {event["event_id"]: labels[event["event_id"]] for event in view["events"]}
    except _REJECTIONS:
        return [
            {"method": method, "status": "invalid", "reason": "existing_d3_rejected_case"}
            for method, _ in _METHODS
        ]
    for method, predict in _METHODS:
        try:
            predictions = predict(case, view)
            observed: dict[str, str | None] = {}
            for prediction in predictions:
                identity = prediction["event_id"]
                if (
                    prediction["view_fingerprint"] != view["view_fingerprint"]
                    or identity not in expected
                    or identity in observed
                ):
                    raise ValueError(_ERROR)
                observed[identity] = prediction["predicted_kind"]
            if set(observed) != set(expected):
                raise ValueError(_ERROR)
            observations: list[JsonObject] = [
                {"event_id": identity, "expected_kind": kind, "predicted_kind": observed[identity]}
                for identity, kind in sorted(expected.items())
            ]
            covered = sum(value is not None for value in observed.values())
            result.append(
                {
                    "method": method,
                    "status": "completed",
                    "scope": "existing_d3_recipient_cutoff_projection",
                    "reference_origin": "authored_fixture_d3_labels",
                    "view_fingerprint": view["view_fingerprint"],
                    "eligible_events": len(expected),
                    "covered_events": covered,
                    "abstentions": len(expected) - covered,
                    "coverage": covered / len(expected) if expected else None,
                    "observations": observations,
                    "mismatches": [
                        item
                        for item in observations
                        if item["predicted_kind"] != item["expected_kind"]
                    ],
                }
            )
        except _REJECTIONS:
            result.append(
                {
                    "method": method,
                    "status": "invalid",
                    "reason": "existing_classifier_or_prediction_contract_rejected_case",
                }
            )
    return result


def evaluate_development(fixtures: object, *, expected_fingerprint: object) -> JsonObject:
    """Evaluate every frozen development slot without inferring semantic validity."""
    cases = _prepare(fixtures, expected_fingerprint)
    attempts: list[JsonObject] = []
    unscored = 0
    for row in cases:
        identity, family = _text(row["case_id"]), _text(row["root_family_id"])
        decision = require_object(row["case"], context="decision case")
        timeline = require_object(decision["timeline"], context="timeline")
        packet = _packet_attempt(row)
        unscored += packet["status"] != "completed"
        attempts.append(
            {
                "case_id": identity,
                "root_family_id": family,
                "partition": "development",
                "packet": packet,
                "source_audit": audit_sources(identity, timeline["sources"]),
                "classification": _classification_attempts(row["case"], family),
            }
        )
    result: JsonObject = {
        "schema_version": "death-review-development-receipt-1.0",
        "fixture_fingerprint": expected_fingerprint,
        "reference_origin": "authored_or_d3_derived_development_fixtures",
        "partition": "development",
        "planned_case_count": len(cases),
        "attempted_case_count": len(attempts),
        "declared_case_families": len({_text(row["root_family_id"]) for row in cases}),
        "unscored_packet_cases": unscored,
        "attempts": attempts,
        "unattempted_methods": [
            {"method": "linear_classifier", "reason": "no_frozen_training_pool_or_holdout"},
            {"method": "structured_generation", "reason": "no_model_run_in_this_increment"},
            {
                "method": "independent_semantic_verifier",
                "reason": "no_independent_semantic_adjudication",
            },
        ],
        "clinician_correction_burden": {
            "status": "not_observed",
            "observations": 0,
            "active_review_seconds": None,
            "corrections": None,
        },
        "semantic_material_error_rate": None,
        "confidence_intervals": None,
        "compute_measurements": None,
        "model_runs": 0,
        "clinical_qualification": "none",
        "operational_authority": False,
        "limitations": [
            "Authored development cases and declared family IDs do not establish clinical independence or a holdout.",
            "Reference differences and class mismatches are engineering observations, not clinical severe-error prevalence.",
            "D1 audits include full sources; they are not actor-facing inputs and never feed packet or classifiers.",
            "D3 labels, availability and family links remain caller declarations; exact source support is not semantic truth.",
            "Invalid packets remain unscored; absent scores are not zero errors.",
            "Clinician effort, patient benefit, equity, policy applicability and operational readiness are unobserved.",
        ],
    }
    result["receipt_fingerprint"] = fingerprint(result)
    return result


def generate_receipt() -> JsonObject:
    """Bind the committed prospective fixture bytes before executing comparisons."""
    raw = (ROOT / FIXTURE_PATH).read_bytes()
    preparation = require_object(
        json.loads((ROOT / PREPARATION_PATH).read_text(encoding="utf-8")),
        context="prospective preparation",
    )
    if (
        preparation["schema_version"] != "death-review-evaluation-preparation-1.0"
        or preparation["fixture_path"] != FIXTURE_PATH
        or sha256(raw).hexdigest() != preparation["fixture_sha256"]
    ):
        raise ValueError(_ERROR)
    fixtures = json.loads(raw)
    result = evaluate_development(fixtures, expected_fingerprint=fingerprint(fixtures))
    result.pop("receipt_fingerprint")
    result["preparation_fingerprint"] = fingerprint(preparation)
    result["fixture_raw_sha256"] = sha256(raw).hexdigest()
    result["python"] = sys.version
    result["dependency_lock_sha256"] = sha256((ROOT / "uv.lock").read_bytes()).hexdigest()
    result["implementation_sha256"] = {
        path: sha256((ROOT / path).read_bytes()).hexdigest()
        for path in (
            "tools/death_review_evaluation.py",
            "tools/death_review.py",
            "tools/cognitive_autopsy_concerns.py",
            "tools/faw08_d1_extraction.py",
            "tools/faw11_d4_comparison.py",
            "tools/faw11_b1_evaluation.py",
        )
    }
    result["receipt_fingerprint"] = fingerprint(result)
    return result


if __name__ == "__main__":
    sys.stdout.buffer.write(canonical_bytes(generate_receipt()) + b"\n")
