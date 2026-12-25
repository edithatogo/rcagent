"""Source-bound, authored engineering controls for the existing benchmark CLI.

This adapter supplies hard labels to decision_benchmark. It neither loads a model
nor changes the seven legacy cases or frozen native-v1 trial.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from tools import decision_benchmark, decision_model_contracts
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

FIXTURE = (
    Path(__file__).resolve().parents[1] / "evaluation/benchmark/fixtures/decision-baseline-v1.json"
)
LABELS = ["ready", "review", "insufficient"]


def _digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def explicit_fact_baseline(source: str) -> str | None:
    """Classify only the declared four-field grammar; unsupported prose abstains.

    Unknown assertions do not refute known assertions. Opposing observations
    remain a conflict. This is a source-fact baseline, never an action grant.
    """
    facts: dict[str, set[str]] = {
        key: set() for key in ("source_id", "timestamp", "permission", "hazard")
    }
    for line in source.splitlines():
        if not line.strip():
            continue
        key, separator, value = (part.strip() for part in line.partition(":"))
        if not separator or key not in facts or value not in {"present", "absent", "unknown"}:
            return None
        if value != "unknown":
            facts[key].add(value)
    disposition = decision_model_contracts.gate_disposition(
        hard_review="present" in facts["hazard"],
        source_conflict=any(len(values) > 1 for values in facts.values()),
        all_required_valid=all(
            facts[key] == {"present"} for key in ("source_id", "timestamp", "permission")
        ),
        uncertain=any(not values for values in facts.values()),
        eligible_continue=True,
    )
    return {
        "continue_bounded_step": "ready",
        "escalate": "review",
        "abstain": "insufficient",
    }[disposition]


def run_baseline(path: Path = FIXTURE) -> JsonObject:
    """Run the public authored development cases through existing decision metrics."""
    raw = path.read_bytes()
    value: object = json.loads(raw)
    fixture = require_object(value, context="baseline references")
    if (
        fixture.get("schema_version") != "decision-baseline-references/0.1"
        or fixture.get("task_id") != "engineering-explicit-review-v1"
        or fixture.get("data_class") != "synthetic"
        or fixture.get("reference_origin") != "authored_synthetic"
        or fixture.get("labels") != LABELS
    ):
        raise ValueError("baseline.reference_contract")
    cases = fixture.get("cases")
    if not is_array(cases) or not 1 <= len(cases) <= 128:
        raise ValueError("baseline.reference_cases")
    rubric = require_object(fixture.get("rubric"), context="baseline rubric")
    metadata = require_object(fixture.get("reference_metadata"), context="reference metadata")
    references: list[JsonObject] = []
    records: list[JsonObject] = []
    for value in cases:
        case = require_object(value, context="baseline reference case")
        if set(case) != {
            "case_id",
            "family_id",
            "partition",
            "source_text",
            "source_sha256",
            "expected_id",
            "rationale",
        }:
            raise ValueError("baseline.reference_case_fields")
        source = case["source_text"]
        if not isinstance(source, str):
            raise ValueError("baseline.source_text")
        digest = _digest(source.encode("utf-8"))
        if digest != case["source_sha256"]:
            raise ValueError("baseline.source_digest_mismatch")
        references.append(
            {
                "case_id": case["case_id"],
                "family_id": case["family_id"],
                "partition": case["partition"],
                "source_sha256": digest,
                "view_sha256": digest,
                "expected_id": case["expected_id"],
            }
        )
        selected = explicit_fact_baseline(source)
        records.append(
            {
                "case_id": case["case_id"],
                "source_sha256": digest,
                "view_sha256": digest,
                "status": "prediction" if selected is not None else "abstain",
                "selected_id": selected,
                "probabilities": None,
            }
        )
    runtime: JsonObject = {
        "python_implementation": sys.implementation.name,
        "python_version": sys.version,
        "interpreter_sha256": _digest(Path(sys.executable).read_bytes()),
        "policy_source_sha256": _digest(Path(decision_model_contracts.__file__).read_bytes()),
        "metrics_source_sha256": _digest(Path(decision_benchmark.__file__).read_bytes()),
    }
    identity: JsonObject = {
        "task_sha256": fingerprint(
            {"task_id": fixture["task_id"], "view": "complete_original_source_utf8"}
        ),
        "model_revision": _digest(Path(__file__).read_bytes()),
        "runtime_sha256": fingerprint(runtime),
        "precision": "hard_labels_no_probabilities",
        "rubric_sha256": fingerprint(rubric),
        "candidate_procedure_sha256": fingerprint(
            {"labels": LABELS, "selection": "one_hard_label_or_explicit_abstention"}
        ),
        "population_sha256": _digest(raw),
    }
    manifest: JsonObject = {
        "identity": identity,
        "labels": list(LABELS),
        "reference_origin": "authored_synthetic",
        "references": references,
    }
    observations: JsonObject = {"identity": dict(identity), "records": records}
    report: JsonObject = {
        "schema_version": "decision-baseline/0.1",
        "reference_file_sha256": _digest(raw),
        "reference_metadata": metadata,
        "reference_manifest": manifest,
        "observations": observations,
        "runtime_observation": runtime,
        "metrics": decision_benchmark.score_decisions(manifest, observations),
        "model_inference_executed": False,
        "authorises_action": False,
        "qualification_status": "unqualified",
        "resource_measurements": None,
        "limitations": [
            "Public authored development engineering controls, not held-out capability evidence.",
            "Ready/review/insufficient are task labels, not operational permissions.",
            "Coverage counts grammar predictions; it is not permission to continue a workflow.",
            "Unsupported prose stays in the denominator as abstention; no probability is invented.",
            "Recorded runtime/source hashes are observations, not complete dependency or device admission.",
            "No clinical reference, empirical calibration or model comparison is established.",
        ],
    }
    return {**report, "receipt_fingerprint": fingerprint(report)}
