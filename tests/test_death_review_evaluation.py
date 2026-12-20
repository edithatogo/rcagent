"""Finite synthetic development checks; these do not qualify clinical reviews."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest

from tools import death_review_evaluation as evaluation
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object

FIXTURES = Path(__file__).parent / "fixtures/death-review/profile-cases.json"


def _fixtures() -> JsonObject:
    return require_object(json.loads(FIXTURES.read_text(encoding="utf-8")), context="fixtures")


def _run(value: JsonObject) -> JsonObject:
    return evaluation.evaluate_development(value, expected_fingerprint=fingerprint(value))


def _rows(value: object) -> list[JsonObject]:
    if not is_array(value):
        raise AssertionError("expected array")
    return [require_object(item, context="test row") for item in value]


def test_every_authored_case_remains_a_development_attempt() -> None:
    fixtures = _fixtures()
    result = _run(fixtures)
    attempts = _rows(result["attempts"])
    assert len(attempts) == len(_rows(fixtures["cases"])) == 3
    assert result["declared_case_families"] == 1
    assert result["partition"] == "development"
    assert result["clinical_qualification"] == "none"
    assert result["operational_authority"] is False
    assert result["confidence_intervals"] is None
    assert result["clinician_correction_burden"] == {
        "status": "not_observed",
        "observations": 0,
        "active_review_seconds": None,
        "corrections": None,
    }
    for attempt in attempts:
        assert require_object(attempt["packet"], context="packet")["status"] == "completed"
        assert {row["method"] for row in _rows(attempt["classification"])} == {
            "regex",
            "token_section_context",
        }
        for method in _rows(attempt["classification"]):
            assert method["status"] == "completed"
            observations = _rows(method["observations"])
            assert _rows(method["mismatches"]) == [
                row for row in observations if row["predicted_kind"] != row["expected_kind"]
            ]


def test_frozen_fixture_identity_is_required() -> None:
    with pytest.raises(ValueError, match="invalid death-review development manifest"):
        evaluation.evaluate_development(_fixtures(), expected_fingerprint="sha256:" + "0" * 64)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("partition", "test"),
        ("root_family_id", ""),
        ("reference_visible_event_ids", ["duplicate", "duplicate"]),
    ],
)
def test_invalid_development_metadata_is_rejected(field: str, value: object) -> None:
    fixtures = _fixtures()
    _rows(fixtures["cases"])[0][field] = value
    with pytest.raises(ValueError, match="invalid death-review development manifest"):
        _run(fixtures)


def test_bad_packet_keeps_its_attempt_and_does_not_stop_other_cases() -> None:
    fixtures = _fixtures()
    first = _rows(fixtures["cases"])[0]
    first["profile"] = {}
    result = _run(fixtures)
    attempts = _rows(result["attempts"])
    assert len(attempts) == 3
    assert require_object(attempts[0]["packet"], context="packet")["status"] == "invalid"
    assert require_object(attempts[0]["packet"], context="packet")["reference_comparison"] is None
    assert all(
        require_object(row["packet"], context="packet")["status"] == "completed"
        for row in attempts[1:]
    )
    assert result["unscored_packet_cases"] == 1


def test_author_reference_mismatch_remains_visible() -> None:
    fixtures = _fixtures()
    first = _rows(fixtures["cases"])[0]
    first["reference_visible_event_ids"] = ["authored-missing-event"]
    result = _run(fixtures)
    packet = require_object(_rows(result["attempts"])[0]["packet"], context="packet")
    reference = require_object(packet["reference_comparison"], context="reference")
    assert reference["missing_visible_event_ids"] == ["authored-missing-event"]
    assert reference["unexpected_visible_event_ids"]
    assert result["semantic_material_error_rate"] is None


def _integer(value: object) -> int:
    if not isinstance(value, int) or type(value) is not int:
        raise AssertionError("expected integer")
    return value


def _source(identity: str, text: str) -> JsonObject:
    return {
        "id": identity,
        "version": 1,
        "case_id": "synthetic-audit",
        "state": "present",
        "content": text,
        "fingerprint": "sha256:" + sha256(text.encode("utf-8")).hexdigest(),
    }


def test_d1_audit_uses_each_source_without_aggregate_observation_truncation() -> None:
    sources = [
        _source("source-a", " ".join(["Dose 1 mg."] * 20)),
        _source("source-b", " ".join(["Dose 2 mg."] * 20)),
    ]
    result = evaluation.audit_sources("synthetic-audit", sources)
    assert len(result) == 2
    assert all(row["status"] == "completed" for row in result)
    assert (
        sum(
            _integer(require_object(row["extraction"], context="extraction")["observation_count"])
            for row in result
        )
        == 40
    )
    assert all(row["scope"] == "full_source_audit_not_recipient_scoped" for row in result)


def test_d1_per_source_limit_failure_is_retained_without_partial_success() -> None:
    source = _source("over-limit", " ".join(["Dose 1 mg."] * 33))
    result = evaluation.audit_sources("synthetic-audit", [source])
    assert result == [
        {
            "source_index": 0,
            "scope": "full_source_audit_not_recipient_scoped",
            "status": "invalid",
            "extraction": None,
            "reason": "existing_d1_rejected_source",
        }
    ]


def test_d1_unavailable_source_is_an_explicit_unattempted_slot() -> None:
    source = _source("missing", "No available record.")
    source["state"] = "missing"
    result = evaluation.audit_sources("synthetic-audit", [source])
    assert result[0]["status"] == "unavailable"
    assert result[0]["extraction"] is None


def test_empty_inventory_does_not_hide_visible_family_concerns() -> None:
    fixtures = _fixtures()
    first = _rows(fixtures["cases"])[0]
    inventory = require_object(first["concern_inventory"], context="inventory")
    inventory["concerns"] = []
    inventory["responses"] = []
    result = _run(fixtures)
    packet = require_object(_rows(result["attempts"])[0]["packet"], context="packet")
    reference = require_object(packet["reference_comparison"], context="reference")
    assert reference["unrepresented_reference_concern_event_ids"]
    assert packet["status"] == "completed"


def test_evaluation_does_not_modify_frozen_inputs() -> None:
    fixtures = _fixtures()
    before = deepcopy(fixtures)
    _run(fixtures)
    assert fixtures == before


def test_unavailable_packet_dependency_retains_every_failed_slot(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable(_case: object, _profile: object, _inventory: object) -> JsonObject:
        raise FileNotFoundError("synthetic missing policy-watch dependency")

    monkeypatch.setattr(evaluation, "assemble_death_review_packet", unavailable)
    result = _run(_fixtures())
    assert result["unscored_packet_cases"] == 3
    attempts = _rows(result["attempts"])
    assert len(attempts) == 3
    for attempt in attempts:
        packet = require_object(attempt["packet"], context="packet")
        assert packet["status"] == "failed"
        assert packet["reference_comparison"] is None
