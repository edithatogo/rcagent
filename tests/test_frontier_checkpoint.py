"""Checkpoint runner must preserve the independent literal oracle and failures."""

from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path

import pytest

from tools.decision_model_contracts import strict_decode
from tools.evidence_core import canonical_bytes
from tools.frontier_checkpoint import evaluate_checkpoint, main
from tools.json_shapes import is_array, require_object

ORACLE = Path(__file__).parent / "fixtures/frontier-assurance/checkpoint-b.json"
DIGEST = "30472b20d0069104cb678448a18e8fa2f4a4d5786c26ea285b930c1a5bb025fc"


def test_every_independent_case_has_an_observed_outcome() -> None:
    report = evaluate_checkpoint(ORACLE.read_bytes(), expected_sha256=DIGEST)
    assert report["attempted_cases"] == 25
    cases = report["cases"]
    assert is_array(cases)
    assert len(cases) == 25
    assert report["empirical_holdout_qualified"] is False
    assert report["clinical_qualification"] == "none"
    assert report["matched_cases"] == 25, json.dumps(cases, indent=2)
    stages = require_object(report["stages"], context="stages")
    assert set(stages) == {"D0", "D1", "D2", "D3"}
    assert require_object(stages["D1"], context="D1")["precision"] == 1.0
    assert require_object(stages["D1"], context="D1")["recall"] == 1.0


def test_changed_frozen_oracle_is_rejected() -> None:
    with pytest.raises(ValueError, match="checkpoint oracle fingerprint mismatch"):
        evaluate_checkpoint(ORACLE.read_bytes() + b" ", expected_sha256=DIGEST)


def test_execution_failure_retains_original_denominators() -> None:
    baseline = evaluate_checkpoint(ORACLE.read_bytes(), expected_sha256=DIGEST)
    diagnostic = strict_decode(ORACLE.read_bytes(), max_bytes=1_048_576)
    cases = diagnostic["cases"]
    assert is_array(cases)
    target = next(
        require_object(row, context="case")
        for row in cases
        if require_object(row, context="case")["stage"] == "D1"
    )
    target["input"] = None
    raw = canonical_bytes(diagnostic)
    result = evaluate_checkpoint(raw, expected_sha256=sha256(raw).hexdigest())
    assert result["attempted_cases"] == baseline["attempted_cases"]
    assert result["matched_cases"] == 24
    stages = require_object(result["stages"], context="stages")
    original = require_object(
        require_object(baseline["stages"], context="stages")["D1"], context="D1"
    )
    d1 = require_object(stages["D1"], context="D1")
    assert d1["execution_failures"] == 1
    assert d1["expected_asserted_targets"] == original["expected_asserted_targets"]
    assert d1["expected_uncertain_targets"] == original["expected_uncertain_targets"]


@pytest.mark.parametrize("change", ["empty", "duplicate", "stage", "schema"])
def test_malformed_diagnostic_oracles_fail_closed(change: str) -> None:
    diagnostic = strict_decode(ORACLE.read_bytes(), max_bytes=1_048_576)
    cases = diagnostic["cases"]
    assert is_array(cases)
    if change == "empty":
        diagnostic["cases"] = []
    elif change == "duplicate":
        cases.append(cases[0])
    elif change == "stage":
        require_object(cases[0], context="case")["stage"] = "D9"
    else:
        diagnostic["schema_version"] = "unknown"
    raw = canonical_bytes(diagnostic)
    with pytest.raises(ValueError, match=r"checkpoint|synthetic"):
        evaluate_checkpoint(raw, expected_sha256=sha256(raw).hexdigest())


def test_cli_replays_the_fixed_oracle(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    receipt = strict_decode(capsys.readouterr().out.encode(), max_bytes=1_048_576)
    assert receipt["matched_cases"] == 25
