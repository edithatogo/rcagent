"""Decision inventory preserves declarations without inventing temporal admission."""

from __future__ import annotations

import re
from copy import deepcopy
from itertools import permutations

from tools.evidence_core import fingerprint
from tools.investigation_decision_display import (
    project_decision_display,
    verify_decision_display_view,
)
from tools.json_shapes import JsonObject, object_rows

INSTANT = "2026-12-28T00:00:00Z"


def _fixture() -> tuple[JsonObject, JsonObject]:
    sources: list[JsonObject] = []
    statements: list[JsonObject] = []
    points: list[JsonObject] = []
    for identity, compartment, assistance in (
        ("reported", "available_at_decision_time", "abstained"),
        ("later", "retrospective_only", "human_only"),
        ("uncertain", "unknown", "insufficient_evidence"),
    ):
        statement_id = f"st-{identity}"
        source_id = f"src-{identity}"
        statement_text = f"Synthetic {identity} decision account."
        sources.append(
            {
                "source_id": source_id,
                "source_type": "record",
                "title": f"Synthetic {identity} source",
                "fingerprint": fingerprint(statement_text),
                "acquired_at": INSTANT,
                "authority": "synthetic",
                "screening_state": "included",
            }
        )
        statements.append(
            {
                "statement_id": statement_id,
                "kind": "hypothesis",
                "text": statement_text,
                "provenance": {
                    "source_id": source_id,
                    "author_role_id": "aut",
                    "recorded_at": INSTANT,
                    "review_state": "unreviewed",
                },
            }
        )
        points.append(
            {
                "id": f"point-{identity}",
                "statement_id": statement_id,
                "author_role_id": "aut",
                "basis_statement_ids": [],
                "counterevidence_statement_ids": [],
                "uncertainty": "Generated synthetic declaration.",
                "compartment": compartment,
                "assistance_state": assistance,
                "uncertainty_note": "Availability and recipient entitlement are unverified.",
            }
        )
    points[0]["human_authority_role_id"] = "rev"
    points[0]["counterevidence_statement_ids"] = ["st-later"]
    record: JsonObject = {
        "schema_version": "1.1",
        "case_id": "case-decision-display-synthetic",
        "version": 1,
        "state": "investigation",
        "jurisdiction": "synthetic-au",
        "privacy_mode": "fully_local",
        "authority": "generated synthetic worksheet",
        "system_of_record": {
            "kind": "generated-synthetic",
            "external_case_id": "syn-decision-display",
            "reconciled_at": INSTANT,
            "external_version": "1",
        },
        "roles": [
            {"role_id": "aut", "role_type": "synthetic author"},
            {"role_id": "rev", "role_type": "synthetic reviewer"},
        ],
        "sources": sources,
        "artefacts": [],
        "evidence": [],
        "statements": statements,
        "relationships": [],
        "factors": [],
        "events": [],
        "actions": [],
        "reviews": [],
        "outcomes": [],
        "referrals": [],
    }
    spec: JsonObject = {
        "schema_version": "decision-display-1",
        "scope_statement_id": None,
        "assumption_statement_ids": [],
        "decision_points": points,
        "review_ids": [],
        "decision_statement_ids": [],
        "action_ids": [],
    }
    return record, spec


def test_decision_ids_and_array_order_do_not_create_chronological_relationships() -> None:
    record, spec = _fixture()
    points = object_rows(spec["decision_points"])
    for identifiers in permutations(("point-z", "point-a", "point-m")):
        renamed: list[JsonObject] = [
            {**point, "id": identifier}
            for point, identifier in zip(points, identifiers, strict=True)
        ]
        supplied: JsonObject = {**spec, "decision_points": list(reversed(renamed))}
        view = project_decision_display(record, supplied, expected_fingerprint=fingerprint(record))
        assert re.search(r"^\s*n\d+\s+[.=-]", view["mermaid"], re.MULTILINE) is None
        assert "declared sequence" not in view["mermaid"]
        assert view["reading"]["chronology_inferred"] is False
        assert view["reading"]["method_spec"] == supplied
        assert {row["canonical_id"] for row in object_rows(view["reading"]["bindings"])} == {
            "st-reported",
            "st-later",
            "st-uncertain",
        }


def test_supplied_compartments_do_not_establish_admission_or_hindsight_prevention() -> None:
    record, spec = _fixture()
    for compartment in ("available_at_decision_time", "retrospective_only", "unknown"):
        supplied = deepcopy(spec)
        for point in object_rows(supplied["decision_points"]):
            point["compartment"] = compartment
        view = project_decision_display(record, supplied, expected_fingerprint=fingerprint(record))
        assert view["reading"]["retrospective_leakage_prevented_by_compartment"] is False
        assert view["reading"]["decision_time_admission_performed"] is False
        bindings = object_rows(view["reading"]["bindings"])
        assert {row["compartment"] for row in bindings} == {compartment}
        assert all(f"declared {compartment}" in str(row["display_label"]) for row in bindings)
        assert verify_decision_display_view(view)


def test_inventory_preserves_source_attribution_uncertainty_and_inputs() -> None:
    record, spec = _fixture()
    original_record, original_spec = deepcopy(record), deepcopy(spec)
    view = project_decision_display(record, spec, expected_fingerprint=fingerprint(record))
    assert record == original_record
    assert spec == original_spec
    assert view["reading"]["canonical_record"] == original_record
    assert view["reading"]["method_spec"] == original_spec
    bindings = {row["canonical_id"]: row for row in object_rows(view["reading"]["bindings"])}
    assert bindings["st-reported"]["human_authority_role_id"] == "rev"
    assert bindings["st-later"]["human_authority_role_id"] is None
    assert bindings["st-reported"]["assistance_state"] == "abstained"
    assert bindings["st-later"]["assistance_state"] == "human_only"
    assert bindings["st-uncertain"]["compartment"] == "unknown"
    assert all(
        row["uncertainty_note"] == "Availability and recipient entitlement are unverified."
        for row in bindings.values()
    )
    assert verify_decision_display_view(view)
