"""Reproduce visible synthetic Frontier receipts using existing native APIs.

This is a receipt generator, not a model runner or empirical study.
Run: python evaluation/results/frontier-assurance-20261220/replay.py
"""
from __future__ import annotations

import json
import platform
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tools.decision_model_contracts import strict_decode
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.frontier_assurance import compose_packet, research_handoff
from tools.frontier_checkpoint import ORACLE, ORACLE_SHA256, evaluate_checkpoint
from tools.frontier_comparison import compare_frontier_attempts
from tools.json_shapes import is_array, require_object

DESTINATION = Path(__file__).resolve().parent


def main() -> None:
    raw = ORACLE.read_bytes()
    checkpoint = evaluate_checkpoint(raw, expected_sha256=ORACLE_SHA256)
    comparison_path = ROOT / "tests/fixtures/frontier-assurance/comparison.json"
    comparison_raw = comparison_path.read_bytes()
    if sha256(comparison_raw).hexdigest() != "f5035e1f47c1d452963afeefce64a394ca0f1a4128c374645e7e3d9524d48439":
        raise ValueError("changed comparison fixture")
    supplied = strict_decode(comparison_raw, max_bytes=1_048_576)
    comparison = compare_frontier_attempts(
        supplied["manifest"], supplied["observations"],
        expected_fingerprint=supplied["expected_fingerprint"],
    )
    oracle = strict_decode(raw, max_bytes=1_048_576)
    cases = oracle["cases"]
    if not is_array(cases):
        raise ValueError("invalid oracle cases")
    case = next(
        row["input"] for value in cases
        if (row := require_object(value, context="oracle case"))["stage"] == "D3"
    )
    packet = assemble_decision_packet(case)
    candidates = [
        {"claim_id": f"claim-{i}", "attempts": [{"event_id": event["event_id"], "statement": event["evidence"]["text"]}]}
        for i, event in enumerate(packet["events"])
    ]
    specification = {
        "schema_version": "frontier-assurance-1.0",
        "view_fingerprint": packet["view_fingerprint"],
        "critical_event_ids": [event["event_id"] for event in packet["events"]],
        "opposition": [],
        "outputs": [{
            "id": "example-view", "kind": "view",
            "claim_ids": [candidate["claim_id"] for candidate in candidates],
            "depends_on": [],
        }] if candidates else [],
        "repair_limit": 0,
    }
    frozen = fingerprint(specification)
    composition = {
        "scope": "deterministic_visible_quote_roundtrip_not_an_independent_accuracy_oracle",
        "input": case, "specification": specification, "candidates": candidates,
        "expected_specification_fingerprint": frozen,
        "packet": compose_packet(case, specification, candidates, expected_specification_fingerprint=frozen),
        "research": research_handoff(case, specification, candidates, evidence_budget=2, expected_specification_fingerprint=frozen),
    }
    for name, value in (("checkpoint-report.json", checkpoint), ("comparison-report.json", comparison), ("composition-example.json", composition)):
        (DESTINATION / name).write_bytes(canonical_bytes(value) + b"\n")
    print(json.dumps({
        "checkpoint_cases": checkpoint["attempted_cases"],
        "checkpoint_matches": checkpoint["matched_cases"],
        "comparison_attempts": comparison["attempts"],
        "comparison_schema": comparison["schema_version"],
        "python": platform.python_version(),
        "model_calls": 0,
        "clinical_qualification": "none",
    }, sort_keys=True))


if __name__ == "__main__":
    main()
