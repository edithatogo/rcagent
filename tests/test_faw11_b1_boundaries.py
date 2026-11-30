"""Public admission boundaries for the frozen synthetic B1 comparison."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Literal

import pytest

from tools import faw11_b1_evaluation as b1
from tools.faw11_d4_comparison import D4View, make_view
from tools.json_shapes import JsonObject, require_object


def _case_view(
    partition: Literal["train", "development", "test"] = "train",
) -> tuple[JsonObject, D4View]:
    row = b1.load_frozen()[0]
    case = b1.build_case(row)
    return case, make_view(case, row["root_family_id"], partition)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", None),
        ("root_family_id", ""),
        ("partition", "unassigned"),
        ("partition", 1),
        ("expected_kind", "unknown-class"),
        ("expected_kind", True),
        ("text", "x" * 257),
        ("text", "\ud800"),
    ],
)
def test_corpus_rejects_malformed_fields_without_changing_reference(
    field: str, value: object
) -> None:
    original = b1.load_frozen()
    candidate = deepcopy(original)
    candidate[0][field] = value
    with pytest.raises(ValueError, match=r"^invalid frozen B1 corpus$"):
        b1.validate_frozen(candidate)
    assert b1.load_frozen() == original


@pytest.mark.parametrize("candidate", [None, [], ["not-a-record"] * 48])
def test_corpus_requires_the_declared_number_of_object_records(candidate: object) -> None:
    with pytest.raises(ValueError, match=r"^invalid frozen B1 corpus$"):
        b1.validate_frozen(candidate)


@pytest.mark.parametrize(
    "violation", ["extra-field", "family-count", "test-balance", "split-count"]
)
def test_corpus_preserves_declared_fields_family_sizes_and_partition_denominators(
    violation: str,
) -> None:
    candidate = deepcopy(b1.load_frozen())
    if violation == "extra-field":
        candidate[0]["producer_prediction"] = "observation"
    elif violation == "family-count":
        candidate[0]["root_family_id"] = "new-isolated-family"
    elif violation == "test-balance":
        row = next(item for item in candidate if item["partition"] == "test")
        row["expected_kind"] = "outcome" if row["expected_kind"] != "outcome" else "observation"
    else:
        family = candidate[0]["root_family_id"]
        for row in candidate:
            if row["root_family_id"] == family:
                row["partition"] = "development"
    with pytest.raises(ValueError, match=r"^invalid frozen B1 corpus$"):
        b1.validate_frozen(candidate)


@pytest.mark.parametrize("failure", ["missing", "invalid-json", "non-object"])
def test_loader_reports_an_unavailable_or_invalid_manifest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    path = tmp_path / "synthetic-manifest.json"
    if failure != "missing":
        path.write_text("{" if failure == "invalid-json" else "[]", encoding="utf-8")
    monkeypatch.setattr(b1, "ORACLE_PATH", path)
    with pytest.raises(ValueError, match=r"^frozen synthetic B1 labels unavailable or invalid$"):
        b1.load_frozen()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("schema_version", "unknown-manifest-revision"),
        ("root_family_count", 23),
        ("case_count", 47),
        ("unexpected_field", "synthetic"),
    ],
)
def test_loader_rejects_changed_manifest_revision_counts_and_unknown_fields(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, field: str, value: object
) -> None:
    raw: object = json.loads(b1.ORACLE_PATH.read_text(encoding="utf-8"))
    manifest = require_object(raw, context="synthetic manifest copy")
    manifest[field] = value
    path = tmp_path / "synthetic-manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(b1, "ORACLE_PATH", path)
    with pytest.raises(ValueError, match=r"^frozen synthetic B1 labels unavailable or invalid$"):
        b1.load_frozen()


@pytest.mark.parametrize("field", ["view_fingerprint", "event-text"])
def test_context_arm_refuses_a_view_that_no_longer_matches_its_source(field: str) -> None:
    case, view = _case_view("test")
    assert b1.context_predictions(case, view)
    changed = deepcopy(view)
    if field == "view_fingerprint":
        changed["view_fingerprint"] = "sha256:" + "0" * 64
    else:
        changed["events"][0]["text"] = "Substituted synthetic interpretation."
    with pytest.raises(ValueError, match=r"^out-of-scope contextual arm view$"):
        b1.context_predictions(case, changed)


@pytest.mark.parametrize("count", [0, 129])
def test_linear_training_requires_a_nonempty_bounded_set(count: int) -> None:
    _case, view = _case_view()
    with pytest.raises(ValueError, match=r"^invalid linear training set$"):
        b1.fit_linear([(view, "observation")] * count)


@pytest.mark.parametrize("partition", ["development", "test"])
def test_linear_training_refuses_evaluation_partitions(
    partition: Literal["development", "test"],
) -> None:
    _case, view = _case_view(partition)
    with pytest.raises(ValueError, match=r"^linear training requires one event per train case$"):
        b1.fit_linear([(view, "observation")])


@pytest.mark.parametrize("event_count", [0, 2])
def test_linear_training_refuses_missing_or_multiple_events(event_count: int) -> None:
    _case, view = _case_view()
    view["events"] = view["events"] * event_count
    view["event_count"] = event_count
    with pytest.raises(ValueError, match=r"^linear training requires one event per train case$"):
        b1.fit_linear([(view, "observation")])


def test_training_order_does_not_change_model_identity_or_predictions() -> None:
    rows = [row for row in b1.load_frozen() if row["partition"] == "train"]
    training = [
        (make_view(b1.build_case(row), row["root_family_id"], "train"), row["expected_kind"])
        for row in rows
    ]
    first = b1.fit_linear(training)
    second = b1.fit_linear(list(reversed(training)))
    assert first == second
    _case, view = _case_view("test")
    assert b1.linear_predictions(first, view) == b1.linear_predictions(second, view)


def test_a_tied_linear_model_abstains_instead_of_inventing_a_winner() -> None:
    _case, view = _case_view()
    # An observation-only example requires no perceptron weight update from the
    # deterministic initial tie rule; all class scores therefore remain tied.
    model = b1.fit_linear([(view, "observation")])
    predictions = b1.linear_predictions(model, view)
    assert predictions == [
        {
            "view_fingerprint": view["view_fingerprint"],
            "event_id": view["events"][0]["event_id"],
            "predicted_kind": None,
        }
    ]
