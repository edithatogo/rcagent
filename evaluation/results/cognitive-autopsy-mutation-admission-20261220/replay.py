"""Reproduce the five-candidate synthetic admission receipt; no model execution."""

from __future__ import annotations

import json
from pathlib import Path

from tools.cognitive_autopsy_mutation_admission import audit_mutation_candidates
from tools.evidence_core import fingerprint
from tools.json_shapes import object_rows, require_object

fixture = Path(__file__).resolve().parents[3] / "tests/fixtures/cognitive-autopsy-conditions.json"
conditions = require_object(json.loads(fixture.read_text()), context="authored fixture")
family = object_rows(conditions["families"])[0]
parent = next(
    row for row in object_rows(family["variants"])
    if row["slot_id"] == family["parent_slot_id"]
)
invalid = {"schema_version": "invalid-candidate", "untrusted_diagnostic": "synthetic-only"}
payloads = [conditions, invalid, conditions, conditions, conditions]
plan = {
    "schema_version": "cognitive-autopsy-mutation-plan-1.0",
    "data_class": "caller-declared-synthetic-only",
    "study_id": "mutation-admission-development",
    "root_family_id": family["id"],
    "parent_case_fingerprint": fingerprint(parent["decision_case"]),
    "candidates": [
        {"candidate_id": f"m{i + 1:04d}", "input_fingerprint": fingerprint(payload)}
        for i, payload in enumerate(payloads)
    ],
}
submissions = [
    {"candidate_id": "m0001", "status": "submitted", "conditions": conditions, "rejection_reason": None},
    {"candidate_id": "m0002", "status": "submitted", "conditions": invalid, "rejection_reason": None},
    {"candidate_id": "m0003", "status": "rejected", "conditions": None, "rejection_reason": "source_fidelity_check_failed"},
    {"candidate_id": "m0004", "status": "unattempted", "conditions": None, "rejection_reason": None},
]
receipt = audit_mutation_candidates(plan, submissions, expected_fingerprint=fingerprint(plan))
print(json.dumps({"plan": plan, "receipt": receipt}, indent=2, sort_keys=True))

