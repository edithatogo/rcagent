"""Independent public-line failure accounting; no OCR or child invocation."""

from __future__ import annotations

import importlib.util
import json
from hashlib import sha256
from pathlib import Path

import pytest


REPO = Path(__file__).resolve().parents[4]
SOURCE = REPO / "evaluation/results/document-handwriting-iam-20261220/public_run.py"


def _subject():
    spec = importlib.util.spec_from_file_location("iam_acceptance_subject", SOURCE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _plan(subject, root: Path) -> dict:
    for name in ("capture", "references", "producer-output"):
        (root / "observed" / name).mkdir(parents=True, exist_ok=True)
    attempts = []
    for line in subject.LINE_IDS:
        reference = root / "observed/references" / (line + ".txt")
        reference.write_bytes(b"unit words")
        attempts.append({
            "line_id": line, "argv": ["unit-only"], "environment": {},
            "timeout_seconds": 1, "output_limit_bytes": 1024,
            "reference": {"path": str(reference)}, "reference_characters": 10,
            "output_directory": str(root / "observed/producer-output" / line),
        })
    return {"privacy_mode": "public-licensed-nonclinical-research", "frozen_artifacts": [],
            "attempts": attempts, "limitations": ["unit test only"]}


@pytest.mark.parametrize("entered_capture", [False, True])
def test_only_pre_capture_rejection_is_known_not_invoked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, entered_capture: bool) -> None:
    subject = _subject()
    plan = _plan(subject, tmp_path)
    monkeypatch.setattr(subject, "HERE", tmp_path)
    monkeypatch.setattr(subject, "load_plan", lambda expected: plan)
    review = json.dumps({"decision": "accept_bounded_noncommercial_eight_line_run", "reviewed_plan_sha256": "unit-plan"}).encode()
    (tmp_path / "pre-execution-review.json").write_bytes(review)
    calls = []
    def verify(_inventory):
        if not entered_capture:
            raise ValueError("unit pre-capture identity rejection")
    def capture(*_args, **_kwargs):
        calls.append("entered")
        raise RuntimeError("unit interrupted capture; execution cannot be inferred")
    monkeypatch.setattr(subject, "verify", verify)
    monkeypatch.setattr(subject, "capture_child", capture)
    if entered_capture:
        subject.execute("unit-plan", sha256(review).hexdigest())
    else:
        with pytest.raises(ValueError, match="unit pre-capture"):
            subject.execute("unit-plan", sha256(review).hexdigest())
    rows = [json.loads(path.read_bytes()) for path in sorted((tmp_path / "observed/capture").glob("*.result.json"))]
    assert len(rows) == 8
    assert len(calls) == (8 if entered_capture else 0)
    expected = "outcome_unknown" if entered_capture else "not_invoked"
    assert {row["disposition"] for row in rows} == {expected}


def test_started_missing_result_is_unknown_with_full_denominator(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    subject = _subject()
    plan = _plan(subject, tmp_path)
    monkeypatch.setattr(subject, "HERE", tmp_path)
    monkeypatch.setattr(subject, "load_plan", lambda expected: plan)
    monkeypatch.setattr(subject, "verify", lambda inventory: None)
    first = subject.LINE_IDS[0]
    (tmp_path / "observed/capture" / (first + ".started.json")).write_text(json.dumps({"line_id": first, "plan_sha256": "unit-plan", "ordinal": 0}), encoding="utf-8")
    subject.score("unit-plan")
    row = json.loads((tmp_path / "observed/scored" / (first + ".json")).read_bytes())
    assert row["disposition"] == "outcome_unknown"
    assert row["character_fidelity"]["all_slots_edits"] == 10
    summary = json.loads((tmp_path / "observed/scored/summary.json").read_bytes())
    assert summary["planned_lines"] == 8
    assert summary["all_slots_reference_characters"] == 80
