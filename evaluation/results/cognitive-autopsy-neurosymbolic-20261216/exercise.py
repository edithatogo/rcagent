"""Run the frozen synthetic comparison; supplied candidates are authored faults."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from tools.cognitive_autopsy_comparison import (
    cognitive_autopsy_inputs,
    compare_cognitive_autopsy,
)
from tools.evidence_core import fingerprint

ROOT = Path(__file__).parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    frozen = (ROOT / "manifest.fingerprint").read_text(encoding="utf-8").strip()
    fixture = json.loads((ROOT / "candidate-fixture.json").read_text(encoding="utf-8"))
    inputs = cognitive_autopsy_inputs(manifest, expected_fingerprint=frozen)
    by_id = {row["case_id"]: row for row in inputs}
    observations = {
        "schema_version": "cognitive-autopsy-observations-1.0",
        "provenance": {"kind": "fixture", "source_fingerprint": fingerprint(fixture)},
        "attempts": [
            dict(row, view_fingerprint=by_id[row["case_id"]]["view_fingerprint"])
            for row in fixture["records"]
        ],
    }
    result = compare_cognitive_autopsy(manifest, observations, expected_fingerprint=frozen)
    # The source timeline identity is held fixed within this paired manipulation.
    unchanged = by_id["c007"]["source_view_fingerprint"] == by_id["c008"]["source_view_fingerprint"]
    changed = by_id["c009"]["source_view_fingerprint"] != by_id["c010"]["source_view_fingerprint"]
    if not unchanged or not changed:
        raise ValueError("the paired cutoff/amendment controls failed")
    receipt = {
        "schema_version": "cognitive-autopsy-engineering-exercise-1.0",
        "date": "2026-12-16",
        "date_basis": "Australia/Brisbane",
        "manifest_fingerprint": frozen,
        "candidate_fixture_fingerprint": fingerprint(fixture),
        "evaluation_fingerprint": fingerprint(result),
        "case_slots": len(inputs),
        "declared_authored_families": 1,
        "new_model_calls": 0,
        "candidate_origin": "authored injected answers; no neural execution",
        "hidden_outcome_view_unchanged": unchanged,
        "visible_amendment_changes_view": changed,
        "clinical_cases": 0,
        "clinical_capability_qualified": False,
        "source_sha256": {
            name: sha256((ROOT.parents[2] / name).read_bytes()).hexdigest()
            for name in [
                "tools/cognitive_autopsy_comparison.py",
                "tools/faw09_d2_timeline.py",
                "tools/faw10_d3_decision_view.py",
                "evaluation/results/cognitive-autopsy-neurosymbolic-20261216/exercise.py",
            ]
        },
    }
    args.output.mkdir(parents=True, exist_ok=False)
    for name, value in [
        ("inputs.json", inputs),
        ("observations.json", observations),
        ("evaluation.json", result),
        ("receipt.json", receipt),
    ]:
        (args.output / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
