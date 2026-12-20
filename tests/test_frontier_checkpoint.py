"""Checkpoint runner must preserve the independent literal oracle and failures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.frontier_checkpoint import evaluate_checkpoint
from tools.json_shapes import is_array, require_object

ORACLE = Path(__file__).parent / "fixtures/frontier-assurance/checkpoint-b.json"
DIGEST = "30472b20d0069104cb678448a18e8fa2f4a4d5786c26ea285b930c1a5bb025fc"


def test_every_independent_case_has_an_observed_outcome() -> None:
    report = evaluate_checkpoint(ORACLE.read_bytes(), expected_sha256=DIGEST)
    assert report["attempted_cases"] == 25
    cases = report["cases"]
    assert is_array(cases) and len(cases) == 25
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
