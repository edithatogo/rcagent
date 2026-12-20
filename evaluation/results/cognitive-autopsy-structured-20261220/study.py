"""Paths and explicit reuse of the preserved native-study replay helpers."""

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OLD = ROOT / "evaluation/results/cognitive-autopsy-neural-20261216"
MANIFEST = ROOT / "evaluation/results/cognitive-autopsy-neurosymbolic-20261216/manifest.json"
HISTORICAL = ROOT / "evaluation/results/timeline-generator-20261213"
PROFILE = HISTORICAL / "repair-01/native-load-profile.json"
GENERATION_REFERENCE = HISTORICAL / "repair-01/observed/outputs/batch-0/model.json"
ARMS = ("free", "constrained")
sys.path.insert(0, str(ROOT))


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            result.update(chunk)
    return result.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    raw = json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + "\n"
    if len(raw.encode()) > 4 * 1024**2:
        raise ValueError("study receipt exceeds its byte bound")
    with path.open("x", encoding="utf-8") as stream:
        stream.write(raw)


def historical_pins():
    """Read original immutable source pins; never rewrite the consumed plan."""
    plan = read(OLD / "frozen/run-plan.json")
    pins = {}
    for row in plan["artifacts"]:
        path = row["path"]
        if "/rcagent/" in path:
            pins[ROOT / path.split("/rcagent/", 1)[1]] = row["sha256"]
    return pins


def verify_historical_sources():
    for path, expected in historical_pins().items():
        if digest(path) != expected:
            raise ValueError("consumed historical source changed: " + str(path.relative_to(ROOT)))


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError("study module unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def previous_evaluator():
    """Load old replay code with its own path module, restoring import state."""
    previous = sys.modules.get("study")
    try:
        sys.modules["study"] = load_module("ca20_previous_study", OLD / "study.py")
        return load_module("ca20_previous_evaluator", OLD / "evaluate.py")
    finally:
        if previous is None:
            sys.modules.pop("study", None)
        else:
            sys.modules["study"] = previous


def reviewed_sources():
    """The review is a source-bound agent judgment, not runtime attestation."""
    review = read(HERE / "setup/pre-execution-review.json")
    if review["status"] != "approved_for_bounded_execution" or review["model_calls"] != 0:
        raise ValueError("source review does not admit the bounded experiment")
    for row in review["source_snapshot"]:
        path = ROOT / row["path"]
        if path.stat().st_size != row["bytes"] or digest(path) != row["sha256"]:
            raise ValueError("reviewed source changed: " + row["path"])
    return review
