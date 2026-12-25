"""Frozen-output receipt and non-overwrite checks for the reporting recipe."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from tools.json_shapes import JsonObject, require_object

ROOT = Path(__file__).parents[1]
RECIPE = ROOT / "evaluation/results/timeline-analysis-20261220/analyse.py"


def obj(value: object) -> JsonObject:
    return require_object(value, context="report")


def run_report(output: Path, input_root: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(RECIPE), "--output", str(output), "--input-root", str(input_root)],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_report_replays_frozen_ledgers_and_separates_estimands(tmp_path: Path) -> None:
    output = tmp_path / "report"
    result = run_report(output)
    assert result.returncode == 0, result.stderr
    report = obj(json.loads((output / "comparison.json").read_text(encoding="utf-8")))
    assert report["new_model_calls"] == report["new_statistical_fits"] == 0
    assert report["clinical_qualification"] == "none"
    assert obj(report["clock_extraction"])["attempts"] == 72
    assert obj(report["authored_oracle_reasoning"])["attempts"] == 42
    neural = obj(report["observed_neural_oracle_reasoning"])
    assert neural["attempts"] == 42
    candidate = obj(obj(neural["scores"])["candidate"])
    assert obj(candidate["states"]) == {
        "completed": 0,
        "failed": 9,
        "timeout": 0,
        "invalid": 5,
        "abstained": 0,
    }
    assert candidate["correct_known"] == 0
    document = obj(report["document_ingestion"])
    assert document["condition_rows"] == 18
    assert document["family_interval_95"] is None
    maven = obj(report["gold_endpoint_relation_typing"])
    assert maven["validation_documents"] == 32
    assert maven["validation_candidates"] == 12571
    assert report["whole_system_clinical_reconstruction"] is None
    receipt = obj(json.loads((output / "receipt.json").read_text(encoding="utf-8")))
    assert receipt["status"] == "completed"
    assert receipt["original_comparison_replays_match"] is True


def test_report_refuses_to_replace_existing_output(tmp_path: Path) -> None:
    output = tmp_path / "report"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("keep", encoding="utf-8")
    result = run_report(output)
    assert result.returncode != 0
    assert "output already exists" in result.stderr
    assert marker.read_text(encoding="utf-8") == "keep"
    assert list(output.iterdir()) == [marker]


def test_report_rejects_changed_frozen_input_before_scoring(tmp_path: Path) -> None:
    plan = obj(json.loads((RECIPE.parent / "analysis-plan.json").read_text(encoding="utf-8")))
    inputs = obj(plan["inputs"])
    first = obj(inputs[min(inputs)])
    relative = first["path"]
    assert isinstance(relative, str)
    altered = tmp_path / relative
    altered.parent.mkdir(parents=True)
    altered.write_text("{}", encoding="utf-8")
    output = tmp_path / "rejected"
    result = run_report(output, input_root=tmp_path)
    assert result.returncode != 0
    assert "frozen input mismatch" in result.stderr
    assert not output.exists()
