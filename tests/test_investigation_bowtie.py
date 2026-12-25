"""Bow-Tie role, shared-control identity and placement-specific escalation regressions."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_bowtie import BOWTIE_PROFILE, project_bowtie, verify_bowtie_view
from tools.investigation_defences import project_swiss_cheese, verify_swiss_cheese_view
from tools.json_shapes import JsonObject, object_rows, require_object


def fixture(scenario: str = "clinical") -> tuple[JsonObject, JsonObject]:
    """Original synthetic scenarios; identities are scoped to this canonical case."""
    if scenario not in {"clinical", "sre"}:
        raise ValueError("synthetic scenario must be clinical or sre")
    time = "2026-12-20T00:00:00Z"
    narratives = {
        "clinical": {
            "sth": "Synthetic infusion treatment carries dose-related risk.",
            "stt": "Synthetic pump output leaves the intended dosing range.",
            "sta": "Synthetic concentration entry differs from the planned value.",
            "stb": "Synthetic transfer selects a different prepared container.",
            "stq": "Synthetic treatment may produce an adverse effect.",
            "stz": "Synthetic treatment interruption may delay care.",
            "ste": "Synthetic outdated concentration mapping may weaken the check.",
            "str": "Synthetic alert delay may weaken recovery.",
            "stf": "Synthetic independent concentration check may be unavailable.",
            "stc": "Synthetic observer recalls the concentration check being completed.",
            "stp": "Synthetic mapping review was proposed as a protective function.",
            "rcm": "Trial a synthetic discrepancy alert and recovery routine.",
        },
        "sre": {
            "sth": "Synthetic workload writes shared records.",
            "stt": "Synthetic writes reach an inconsistent data state.",
            "sta": "Synthetic deployment applies an incompatible field mapping.",
            "stb": "Synthetic retry repeats a write operation.",
            "stq": "Synthetic users may receive incorrect results.",
            "stz": "Synthetic interrupted writes may delay processing.",
            "ste": "Synthetic outdated fixture mapping may weaken the staged check.",
            "str": "Synthetic alert delay may weaken recovery.",
            "stf": "Synthetic staged compatibility check may be unavailable.",
            "stc": "Synthetic observer recalls the compatibility check being completed.",
            "stp": "Synthetic fixture refresh was proposed as a protective function.",
            "rcm": "Trial a synthetic discrepancy alert and recovery routine.",
        },
    }
    descriptions = narratives[scenario]
    source: JsonObject = {
        "schema_version": "1.1",
        "case_id": "case-bowtie-" + scenario + "-01",
        "version": 1,
        "state": "investigation",
        "jurisdiction": "synthetic-au",
        "privacy_mode": "fully_local",
        "authority": "generated synthetic Bow-Tie fixture",
        "system_of_record": {
            "kind": "generated-synthetic",
            "external_case_id": "synthetic-bowtie-" + scenario + "-01",
            "reconciled_at": time,
            "external_version": "1",
        },
        "roles": [
            {"role_id": "aut", "role_type": "synthetic " + scenario + " author"},
            {"role_id": "own", "role_type": "synthetic " + scenario + " action owner"},
            {"role_id": "alt", "role_type": "synthetic " + scenario + " alternative author"},
        ],
        "sources": [],
        "artefacts": [],
        "evidence": [],
        "statements": [],
        "relationships": [],
        "factors": [],
        "events": [],
        "actions": [],
        "reviews": [],
        "outcomes": [],
        "referrals": [],
    }
    sources: list[JsonObject] = []
    statements: list[JsonObject] = []
    for identity, content in descriptions.items():
        kind = {"stc": "reported_account", "stp": "strength", "rcm": "recommendation"}.get(
            identity, "hypothesis"
        )
        origin: JsonObject = {
            "source_id": "src-" + identity,
            "source_type": "account"
            if identity == "stc"
            else "policy"
            if identity == "rcm"
            else "record",
            "title": "Synthetic " + scenario + " " + identity,
            "fingerprint": fingerprint(content),
            "acquired_at": time,
            "authority": "synthetic",
            "screening_state": "included",
        }
        provenance: JsonObject = {
            "source_id": origin["source_id"],
            "author_role_id": "alt" if identity == "stc" else "aut",
            "recorded_at": time,
            "review_state": "accepted" if identity == "stf" else "reviewed",
        }
        statement: JsonObject = {
            "statement_id": identity,
            "kind": kind,
            "text": content,
            "provenance": provenance,
            "uncertainty": "unverified synthetic declaration",
        }
        if identity == "stc":
            origin.update(screening_state="excluded", late=True)
            provenance["review_state"] = "withdrawn"
            statement["withdrawn"] = True
        if identity == "stp":
            provenance["review_state"] = "rejected"
            statement["withdrawn"] = True
        sources.append(origin)
        statements.append(statement)
    implemented = "Synthetic " + scenario + " control routine was installed."
    sources.append(
        {
            "source_id": "src-imp",
            "source_type": "record",
            "title": "Synthetic " + scenario + " installation",
            "fingerprint": fingerprint(implemented),
            "acquired_at": time,
            "authority": "synthetic",
            "screening_state": "included",
        }
    )
    source["sources"] = sources
    source["statements"] = statements
    source["evidence"] = [
        {
            "evidence_id": "evc",
            "source_id": "src-stc",
            "content": descriptions["stc"],
            "fingerprint": fingerprint(descriptions["stc"]),
            "custody_state": "withdrawn",
        },
        {
            "evidence_id": "evi",
            "source_id": "src-imp",
            "content": implemented,
            "fingerprint": fingerprint(implemented),
            "custody_state": "verified",
        },
    ]
    source["factors"] = [
        {"factor_id": "fac", "kind": "barrier", "statement_id": "stf", "status": "accepted"},
        {"factor_id": "fpx", "kind": "protective", "statement_id": "stp", "status": "withdrawn"},
    ]
    source["actions"] = [
        {
            "action_id": "act",
            "recommendation_id": "rcm",
            "owner_role_id": "own",
            "status": "implemented",
            "effectiveness_state": "pending_evidence",
            "implementation_evidence_ids": ["evi"],
            "residual_risk": "unassessed",
        }
    ]
    source["relationships"] = [
        {
            "from_id": "evc",
            "relation": "contradicts",
            "to_id": "fac",
            "rationale": "Synthetic contrary source retained; no preferred account.",
        }
    ]

    def assessment() -> JsonObject:
        return {
            "author_role_id": "aut",
            "basis_statement_ids": [],
            "counterevidence_statement_ids": [],
        }

    def element(identity: str, kind: str, statement: str) -> JsonObject:
        return {"id": identity, "kind": kind, "statement_id": statement, **assessment()}

    def control(
        identity: str, kind: str, barrier: str, functions: list[str], status: str
    ) -> JsonObject:
        return {
            "id": identity,
            "kind": kind,
            "barrier_id": scenario + "-" + barrier,
            "functions": functions,
            "status": status,
            **assessment(),
        }

    first = control("prev-a", "preventive_control", "primary", ["prevention"], "failed")
    first.update(
        basis_statement_ids=["stf"],
        counterevidence_statement_ids=["stc"],
        uncertainty="Synthetic accounts disagree about this placement.",
    )
    alternative = control(
        "prev-b", "preventive_control", "primary", ["elimination", "prevention"], "effective"
    )
    alternative.update(
        author_role_id="alt",
        basis_statement_ids=["stc"],
        counterevidence_statement_ids=["stf"],
        uncertainty="Supplied effectiveness claim; withdrawn basis remains visible.",
    )
    reduction = control("rec-a", "recovery_control", "recovery", ["reduction"], "unknown")
    mitigation = control("rec-b", "recovery_control", "recovery", ["mitigation"], "unassessed")
    escalation_control = control(
        "efc-a", "escalation_factor_control", "escalation", ["manage_escalation"], "unknown"
    )
    escalation_control["author_role_id"] = "alt"

    def link(
        identity: str, start: str, end: str, kind: str, status: str = "hypothesis"
    ) -> JsonObject:
        return {
            "id": identity,
            "from_id": start,
            "to_id": end,
            "kind": kind,
            "status": status,
            **assessment(),
        }

    contested = link("threat-primary", "threat-a", "prev-a", "threat_path", "contested")
    contested.update(
        basis_statement_ids=["sta"],
        counterevidence_statement_ids=["stc"],
        uncertainty="Synthetic scenario association remains contested.",
    )
    spec: JsonObject = {
        "schema_version": "bowtie-1",
        "barriers": [
            {
                "barrier_id": scenario + "-primary",
                "label": "Synthetic " + scenario + " primary check #35; literal",
                "factor_ids": ["fac"],
                "action_ids": [],
            },
            {
                "barrier_id": scenario + "-recovery",
                "label": "Synthetic " + scenario + " recovery function",
                "factor_ids": [],
                "action_ids": ["act"],
            },
            {
                "barrier_id": scenario + "-escalation",
                "label": "Synthetic " + scenario + " escalation management",
                "factor_ids": ["fpx"],
                "action_ids": ["act"],
            },
        ],
        "elements": [
            element("hazard", "hazard", "sth"),
            element("top", "top_event", "stt"),
            element("threat-a", "threat", "sta"),
            element("threat-b", "threat", "stb"),
            element("consequence-a", "consequence", "stq"),
            element("consequence-b", "consequence", "stz"),
            element("ef-primary", "escalation_factor", "ste"),
            element("ef-recovery", "escalation_factor", "str"),
        ],
        # Array order is intentionally unrelated to risk-path or operational order.
        "controls": [reduction, alternative, escalation_control, first, mitigation],
        "links": [
            link("context", "hazard", "top", "context"),
            contested,
            link("primary-top", "prev-a", "top", "threat_path"),
            link("threat-alternative", "threat-b", "prev-b", "threat_path"),
            link("alternative-top", "prev-b", "top", "threat_path"),
            link("top-reduction", "top", "rec-a", "consequence_path"),
            link("reduction-consequence", "rec-a", "consequence-a", "consequence_path"),
            link("top-mitigation", "top", "rec-b", "consequence_path"),
            link("mitigation-consequence", "rec-b", "consequence-a", "consequence_path"),
            link("top-other-consequence", "top", "consequence-b", "consequence_path"),
            link("degrade-primary", "ef-primary", "prev-a", "degrades"),
            link("degrade-recovery", "ef-recovery", "rec-a", "degrades", "unknown"),
            link("manage-primary", "efc-a", "ef-primary", "manages_escalation"),
        ],
    }
    return source, spec


def _project(source: JsonObject, spec: JsonObject) -> JsonObject:
    return dict(project_bowtie(source, spec, expected_fingerprint=fingerprint(source)))


def _reading(view: JsonObject) -> JsonObject:
    return require_object(view["reading"], context="reading")


def _binding(reading: JsonObject, identity: str) -> JsonObject:
    return next(
        row for row in object_rows(reading["bindings"]) if row["declaration_id"] == identity
    )


def _declaration(spec: JsonObject, collection: str, identity: str) -> JsonObject:
    return next(row for row in object_rows(spec[collection]) if row["id"] == identity)


def _rehash(view: JsonObject) -> JsonObject:
    view["reading_json"] = canonical_bytes(view["reading"]).decode("utf-8")
    view["view_fingerprint"] = fingerprint(
        {key: value for key, value in view.items() if key not in {"reading", "view_fingerprint"}}
    )
    return view


@pytest.mark.parametrize("scenario", ["clinical", "sre"])
def test_complete_role_bindings_keep_source_and_control_identity(scenario: str) -> None:
    source, spec = fixture(scenario)
    view = _project(source, spec)
    reading = _reading(view)
    assert view["method"] == "bowtie"
    assert view["profile"] == BOWTIE_PROFILE == "caa-bowtie-elements-1"
    assert reading["presentation"] == "flowchart"
    assert str(view["mermaid"]).startswith("flowchart LR\n")
    assert reading["canonical_record"] == source
    assert reading["method_spec"] == spec
    assert len(object_rows(reading["bindings"])) == 13
    assert len(object_rows(reading["relationships"])) == 13
    assert reading["unique_barrier_count"] == 3
    assert reading["control_placement_count"] == 5
    assert reading["unique_factor_count"] == 2
    assert reading["unique_action_count"] == 1
    assert reading["unique_statement_count"] == 8
    assert reading["repeated_barrier_ids"] == [scenario + "-primary", scenario + "-recovery"]
    assert reading["shared_canonical_ids"] == ["act"]
    assert reading["consequences_without_selected_controls"] == ["consequence-b"]
    assert reading["escalation_factors_without_selected_controls"] == ["ef-recovery"]
    bindings = object_rows(reading["bindings"])
    assert {row["kind"] for row in bindings} == {
        "hazard",
        "top_event",
        "threat",
        "consequence",
        "escalation_factor",
        "preventive_control",
        "recovery_control",
        "escalation_factor_control",
    }
    for control in object_rows(spec["controls"]):
        bound = _binding(reading, str(control["id"]))
        assert bound["canonical_id"] is None
        assert bound["status"] == control["status"]
        assert bound["barrier_id"] == control["barrier_id"]
    for element in object_rows(spec["elements"]):
        bound = _binding(reading, str(element["id"]))
        assert bound["canonical_id"] == element["statement_id"]
        original = next(
            row
            for row in object_rows(source["statements"])
            if row["statement_id"] == element["statement_id"]
        )
        assert str(original["text"]) in str(bound["display_label"])
    for key in (
        "findings_promoted",
        "causation_established",
        "chronology_inferred",
        "control_sequence_inferred",
        "and_or_logic_inferred",
        "probability_estimated",
        "effectiveness_inferred",
        "independent_controls_assumed",
        "action_state_changed",
    ):
        assert reading[key] is False
    assert verify_bowtie_view(view)


def test_escalation_targets_one_placement_and_control_targets_the_factor() -> None:
    source, spec = fixture()
    reading = _reading(_project(source, spec))
    links = object_rows(reading["relationships"])
    degradation = [row for row in links if row["kind"] == "degrades"]
    assert {(row["from_declaration_id"], row["to_declaration_id"]) for row in degradation} == {
        ("ef-primary", "prev-a"),
        ("ef-recovery", "rec-a"),
    }
    managed = [row for row in links if row["kind"] == "manages_escalation"]
    assert [(row["from_declaration_id"], row["to_declaration_id"]) for row in managed] == [
        ("efc-a", "ef-primary")
    ]
    assert reading["controls_without_selected_escalation_factors"] == ["prev-b", "rec-b"]
    assert "No escalation-factor control association selected" in str(
        _binding(reading, "ef-recovery")["display_label"]
    )
    assert _binding(reading, "prev-b")["status"] == "effective"
    assert _binding(reading, "prev-a")["kind"] == "preventive_control"
    assert _binding(reading, "prev-a")["status"] == "failed"


def _without_controls(spec: JsonObject) -> JsonObject:
    """Explicit risk associations with no selected control or invented placeholder."""
    elements = [
        deepcopy(row) for row in object_rows(spec["elements"]) if row["kind"] != "escalation_factor"
    ]
    links: list[JsonObject] = []
    template = _declaration(spec, "links", "context")
    for identity, start, end, kind in (
        ("context", "hazard", "top", "context"),
        ("direct-a", "threat-a", "top", "threat_path"),
        ("direct-b", "threat-b", "top", "threat_path"),
        ("outcome-a", "top", "consequence-a", "consequence_path"),
        ("outcome-b", "top", "consequence-b", "consequence_path"),
    ):
        row = deepcopy(template)
        row.update(id=identity, from_id=start, to_id=end, kind=kind)
        links.append(row)
    return {
        "schema_version": "bowtie-1",
        "barriers": [],
        "elements": elements,
        "controls": [],
        "links": links,
    }


def test_identical_case_bound_barrier_definitions_are_reused_by_swiss_cheese() -> None:
    source, spec = fixture()
    layers: list[JsonObject] = []
    for order, control in enumerate(object_rows(spec["controls"]), start=1):
        layer: JsonObject = {
            "id": control["id"],
            "barrier_id": control["barrier_id"],
            "order": order,
            "status": control["status"],
            "author_role_id": control["author_role_id"],
            "basis_statement_ids": deepcopy(control["basis_statement_ids"]),
            "counterevidence_statement_ids": deepcopy(control["counterevidence_statement_ids"]),
        }
        if "uncertainty" in control:
            layer["uncertainty"] = control["uncertainty"]
        layers.append(layer)
    swiss_spec: JsonObject = {
        "schema_version": "swiss-cheese-1",
        "barriers": deepcopy(spec["barriers"]),
        "layers": layers,
        "links": [],
    }
    before = canonical_bytes(source)
    swiss_view = project_swiss_cheese(
        source, swiss_spec, expected_fingerprint=fingerprint(source), presentation="flowchart"
    )
    bowtie_view = _project(source, spec)
    swiss = require_object(swiss_view["reading"], context="Swiss reading")
    bowtie = _reading(bowtie_view)
    assert canonical_bytes(swiss["barrier_bindings"]) == canonical_bytes(bowtie["barrier_bindings"])
    for declared, binding in zip(
        object_rows(spec["barriers"]), object_rows(bowtie["barrier_bindings"]), strict=True
    ):
        assert binding == {**declared, "binding_fingerprint": fingerprint(declared)}
    assert swiss_view["record_fingerprint"] == bowtie_view["record_fingerprint"]
    assert canonical_bytes(source) == before
    assert swiss["trajectory_count"] == 0
    assert verify_swiss_cheese_view(swiss_view)
    assert verify_bowtie_view(bowtie_view)


def test_fixtures_do_not_join_barrier_identity_across_canonical_cases() -> None:
    clinical_record, clinical_spec = fixture("clinical")
    sre_record, sre_spec = fixture("sre")
    assert fingerprint(clinical_record) != fingerprint(sre_record)
    clinical_ids = {str(row["barrier_id"]) for row in object_rows(clinical_spec["barriers"])}
    sre_ids = {str(row["barrier_id"]) for row in object_rows(sre_spec["barriers"])}
    assert clinical_ids.isdisjoint(sre_ids)
    assert clinical_record["case_id"] != sre_record["case_id"]


def test_no_selected_control_needs_no_invented_barrier_or_claim_of_absence() -> None:
    source, populated = fixture()
    spec = _without_controls(populated)
    view = _project(source, spec)
    reading = _reading(view)
    assert reading["barrier_bindings"] == []
    assert reading["control_placement_count"] == 0
    assert reading["unique_barrier_count"] == 0
    assert reading["unique_factor_count"] == 0
    assert reading["unique_action_count"] == 0
    assert reading["threats_without_selected_controls"] == ["threat-a", "threat-b"]
    assert reading["consequences_without_selected_controls"] == ["consequence-a", "consequence-b"]
    assert len(object_rows(reading["bindings"])) == 6
    assert len(object_rows(reading["relationships"])) == 5
    assert "actual control presence unknown" in str(_binding(reading, "threat-a")["display_label"])
    assert "actual control presence unknown" in str(
        _binding(reading, "consequence-a")["display_label"]
    )
    assert all(
        "not proof of an uncontrolled bypass" in str(row["meaning"])
        for row in object_rows(reading["relationships"])
        if row["kind"] != "context"
    )
    assert reading["probability_estimated"] is False
    assert reading["independent_controls_assumed"] is False
    assert verify_bowtie_view(view)


def test_direct_association_alongside_controlled_association_does_not_infer_a_bypass() -> None:
    source, spec = fixture()
    direct = deepcopy(_declaration(spec, "links", "primary-top"))
    direct.update(id="explicit-direct", from_id="threat-a", to_id="top", status="observed")
    spec["links"] = [*object_rows(spec["links"]), direct]
    reading = _reading(_project(source, spec))
    link = next(
        row
        for row in object_rows(reading["relationships"])
        if row["source_link_id"] == "explicit-direct"
    )
    assert "not proof of an uncontrolled bypass" in str(link["meaning"])
    assert reading["threats_without_selected_controls"] == []
    assert reading["control_placement_count"] == 5
    assert reading["causation_established"] is False


def test_observed_path_and_effective_control_remain_separate_supplied_claims() -> None:
    source, spec = fixture()
    _declaration(spec, "links", "alternative-top")["status"] = "observed"
    reading = _reading(_project(source, spec))
    bound = _binding(reading, "prev-b")
    assert bound["kind"] == "preventive_control"
    assert bound["status"] == "effective"
    assert "not independently established" in str(bound["display_label"])
    assert "withdrawn" in str(bound["display_label"])
    link = next(
        row
        for row in object_rows(reading["relationships"])
        if row["source_link_id"] == "alternative-top"
    )
    assert link["status"] == "observed"
    assert "not actual chronology" in str(link["meaning"])
    assert "causal proof" in str(link["meaning"])
    assert reading["effectiveness_inferred"] is False


def test_recovery_functions_and_unspecified_function_do_not_imply_measured_effects() -> None:
    source, spec = fixture()
    _declaration(spec, "controls", "rec-a")["functions"] = ["reduction", "mitigation"]
    _declaration(spec, "controls", "rec-b")["functions"] = []
    reading = _reading(_project(source, spec))
    reduction = str(_binding(reading, "rec-a")["display_label"])
    assert "reduce the likelihood of the consequence" in reduction
    assert "reduce the severity of the consequence" in reduction
    assert "Control function not supplied; function not inferred" in str(
        _binding(reading, "rec-b")["display_label"]
    )
    assert reading["control_placement_count"] == 5
    assert reading["probability_estimated"] is False


def test_complete_provenance_contrary_material_and_action_context_are_visible() -> None:
    source, spec = fixture()
    reading = _reading(_project(source, spec))
    primary = str(_binding(reading, "prev-a")["display_label"])
    for marker in (
        "stf",
        "stc",
        "fac",
        "evc",
        "contradicts",
        "withdrawn",
        "excluded",
        "late",
        "Stored provenance:",
        "author_role_id",
        "recorded_at",
    ):
        assert marker in primary
    recovery = str(_binding(reading, "rec-a")["display_label"])
    for marker in (
        "act",
        "status: implemented",
        "effectiveness_state: pending_evidence",
        "Stored action residual risk: unassessed",
        "Action recommendation",
        "rcm",
        "Action owner role",
        "own",
        "evi",
        "not effectiveness proof",
    ):
        assert marker in recovery
    escalation = str(_binding(reading, "efc-a")["display_label"])
    for marker in ("fpx", "withdrawn", "rejected", "Shared canonical bindings: act"):
        assert marker in escalation
    assert _binding(reading, "rec-a")["status"] == "unknown"


@pytest.mark.parametrize("residual", [None, "", " \t "])
def test_literal_residual_risk_remains_distinct_from_absence(residual: str | None) -> None:
    source, spec = fixture()
    action = object_rows(source["actions"])[0]
    if residual is None:
        del action["residual_risk"]
    else:
        action["residual_risk"] = residual
    view = _project(source, spec)
    label = str(_binding(_reading(view), "rec-a")["display_label"])
    if residual is None:
        assert "Stored action residual risk:" not in label
    else:
        assert "Stored action residual risk: " + residual + " | " in label
        stored_action = object_rows(
            require_object(_reading(view)["canonical_record"], context="record")["actions"]
        )[0]
        assert stored_action["residual_risk"] == residual
    assert verify_bowtie_view(view)


def test_reordering_inputs_never_creates_sequence_or_changes_displayed_associations() -> None:
    source, spec = fixture()
    original = _project(source, spec)
    reordered = deepcopy(spec)
    for key in ("elements", "controls", "links"):
        reordered[key] = list(reversed(object_rows(reordered[key])))
    changed = _project(source, reordered)
    assert original["mermaid"] == changed["mermaid"]
    assert _reading(original)["bindings"] == _reading(changed)["bindings"]
    assert _reading(original)["relationships"] == _reading(changed)["relationships"]
    assert original["input_fingerprint"] != changed["input_fingerprint"]
    assert _reading(changed)["control_sequence_inferred"] is False
    assert _reading(changed)["and_or_logic_inferred"] is False
    assert verify_bowtie_view(changed)


def test_repeated_statement_role_is_one_canonical_identity_and_method_ids_are_separate() -> None:
    source, spec = fixture()
    _declaration(spec, "elements", "threat-b")["statement_id"] = "sta"
    first = _declaration(spec, "elements", "threat-a")
    first["id"] = "sta"
    for link in object_rows(spec["links"]):
        if link["from_id"] == "threat-a":
            link["from_id"] = "sta"
    view = _project(source, spec)
    reading = _reading(view)
    assert reading["unique_statement_count"] == 7
    assert reading["repeated_statement_ids"] == ["sta"]
    assert len(object_rows(reading["bindings"])) == 13
    bound = _binding(reading, "sta")
    assert bound["canonical_id"] == "sta"
    assert bound["id"] != "sta"
    assert "Repeated canonical statement identity; not independent findings" in str(
        bound["display_label"]
    )
    assert "Repeated canonical statement identity; not independent findings" in str(
        _binding(reading, "threat-b")["display_label"]
    )
    assert verify_bowtie_view(view)


@pytest.mark.parametrize(
    "case",
    [
        "wrong_schema",
        "unknown_field",
        "duplicate_declaration",
        "duplicate_hazard",
        "missing_consequence",
        "wrong_statement_type",
        "wrong_author_type",
        "wrong_basis_type",
        "wrong_counterevidence_type",
        "unknown_barrier",
        "unused_barrier",
        "duplicate_barrier",
        "incompatible_function",
        "duplicate_function",
        "invented_probability",
        "invalid_control_status",
        "unknown_endpoint",
        "duplicate_link",
        "invalid_link_status",
        "serial_control_chain",
        "ef_targets_top",
        "ef_targets_shared_barrier_id",
        "efc_targets_primary_control",
        "second_escalation_level",
        "orphan_control",
        "orphan_escalation_factor",
        "orphan_escalation_control",
        "empty_links",
        "wrong_path_side",
    ],
)
def test_invalid_roles_references_or_unsupported_inferences_are_rejected(case: str) -> None:
    source, spec = fixture()
    primary = _declaration(spec, "controls", "prev-a")
    top = _declaration(spec, "links", "primary-top")
    if case == "wrong_schema":
        spec["schema_version"] = "bowtie-auto-risk-2"
    elif case == "unknown_field":
        spec["risk_score"] = 3
    elif case == "duplicate_declaration":
        primary["id"] = "hazard"
    elif case == "duplicate_hazard":
        extra = deepcopy(_declaration(spec, "elements", "hazard"))
        extra["id"] = "hazard-extra"
        spec["elements"] = [*object_rows(spec["elements"]), extra]
    elif case == "missing_consequence":
        spec["elements"] = [
            row for row in object_rows(spec["elements"]) if row["kind"] != "consequence"
        ]
    elif case == "wrong_statement_type":
        _declaration(spec, "elements", "hazard")["statement_id"] = "fac"
    elif case == "wrong_author_type":
        primary["author_role_id"] = "sta"
    elif case == "wrong_basis_type":
        primary["basis_statement_ids"] = ["fac"]
    elif case == "wrong_counterevidence_type":
        primary["counterevidence_statement_ids"] = ["evc"]
    elif case == "unknown_barrier":
        primary["barrier_id"] = "not-selected"
    elif case == "unused_barrier":
        extra_barrier = deepcopy(object_rows(spec["barriers"])[0])
        extra_barrier["barrier_id"] = "unplaced"
        spec["barriers"] = [*object_rows(spec["barriers"]), extra_barrier]
    elif case == "duplicate_barrier":
        spec["barriers"] = [
            *object_rows(spec["barriers"]),
            deepcopy(object_rows(spec["barriers"])[0]),
        ]
    elif case == "incompatible_function":
        primary["functions"] = ["mitigation"]
    elif case == "duplicate_function":
        primary["functions"] = ["prevention", "prevention"]
    elif case == "invented_probability":
        primary["failure_probability"] = 0.2
    elif case == "invalid_control_status":
        primary["status"] = "threat"
    elif case == "unknown_endpoint":
        top["to_id"] = "missing"
    elif case == "duplicate_link":
        spec["links"] = [*object_rows(spec["links"]), deepcopy(top)]
    elif case == "invalid_link_status":
        top["status"] = "proven"
    elif case == "serial_control_chain":
        top["to_id"] = "prev-b"
    elif case == "ef_targets_top":
        _declaration(spec, "links", "degrade-primary")["to_id"] = "top"
    elif case == "ef_targets_shared_barrier_id":
        _declaration(spec, "links", "degrade-primary")["to_id"] = "clinical-primary"
    elif case == "efc_targets_primary_control":
        _declaration(spec, "links", "manage-primary")["to_id"] = "prev-a"
    elif case == "second_escalation_level":
        _declaration(spec, "links", "degrade-primary")["to_id"] = "efc-a"
    elif case == "orphan_control":
        spec["links"] = [
            row for row in object_rows(spec["links"]) if row["id"] != "alternative-top"
        ]
    elif case == "orphan_escalation_factor":
        spec["links"] = [
            row for row in object_rows(spec["links"]) if row["id"] != "degrade-primary"
        ]
    elif case == "orphan_escalation_control":
        spec["links"] = [row for row in object_rows(spec["links"]) if row["id"] != "manage-primary"]
    elif case == "empty_links":
        spec["links"] = []
    elif case == "wrong_path_side":
        top["kind"] = "consequence_path"
    else:
        raise AssertionError(case)
    with pytest.raises(ValueError):
        _project(source, spec)


def test_many_explicit_links_are_bounded_without_becoming_independent_protection() -> None:
    source, populated = fixture()
    spec = _without_controls(populated)
    links = object_rows(spec["links"])
    template = _declaration(spec, "links", "direct-a")
    for index in range(256 - len(links)):
        extra = deepcopy(template)
        extra["id"] = f"extra-{index}"
        links.append(extra)
    spec["links"] = links
    view = _project(source, spec)
    reading = _reading(view)
    assert len(object_rows(reading["relationships"])) == 256
    assert reading["control_placement_count"] == 0
    assert reading["independent_controls_assumed"] is False
    assert verify_bowtie_view(view)
    overflow = deepcopy(template)
    overflow["id"] = "overflow"
    spec["links"] = [*links, overflow]
    with pytest.raises(ValueError, match=r"bounded array|relationship limit"):
        _project(source, spec)


def test_combined_node_limit_counts_all_element_and_control_roles() -> None:
    source, _ = fixture()
    # Original compact synthetic declarations isolate the node bound without
    # weakening full-label, edge or source limits or shortening existing evidence.
    instant = "2026-12-20T00:00:00Z"
    boundary_text = "Q"
    source["roles"] = [
        *object_rows(source["roles"]),
        {"role_id": "bnd", "role_type": "B"},
    ]
    source["sources"] = [
        *object_rows(source["sources"]),
        {
            "source_id": "bns",
            "source_type": "record",
            "title": "Synthetic node-boundary source",
            "fingerprint": fingerprint(boundary_text),
            "acquired_at": instant,
            "authority": "synthetic",
            "screening_state": "included",
        },
    ]
    source["statements"] = [
        *object_rows(source["statements"]),
        {
            "statement_id": "bnt",
            "kind": "hypothesis",
            "text": boundary_text,
            "provenance": {
                "source_id": "bns",
                "author_role_id": "bnd",
                "recorded_at": instant,
                "review_state": "unreviewed",
            },
        },
    ]
    assessment: JsonObject = {
        "author_role_id": "bnd",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "uncertainty": "?",
    }
    elements: list[JsonObject] = [
        {"id": identity, "kind": kind, "statement_id": "bnt", **assessment}
        for identity, kind in (("haz", "hazard"), ("top", "top_event"), ("con", "consequence"))
    ]
    control: JsonObject = {
        "id": "guard",
        "kind": "preventive_control",
        "barrier_id": "boundary",
        "functions": ["prevention"],
        "status": "unknown",
        **assessment,
    }

    def link(identity: str, start: str, end: str, kind: str) -> JsonObject:
        return {
            "id": identity,
            "from_id": start,
            "to_id": end,
            "kind": kind,
            "status": "unknown",
            **assessment,
        }

    links = [
        link("context", "haz", "top", "context"),
        link("to-top", "guard", "top", "threat_path"),
        link("to-consequence", "top", "con", "consequence_path"),
    ]
    for index in range(156):
        identity = f"t{index}"
        elements.append({"id": identity, "kind": "threat", "statement_id": "bnt", **assessment})
        links.append(link(f"p{index}", identity, "guard", "threat_path"))
    spec: JsonObject = {
        "schema_version": "bowtie-1",
        "barriers": [
            {"barrier_id": "boundary", "label": "Boundary", "factor_ids": ["fac"], "action_ids": []}
        ],
        "elements": elements,
        "controls": [control],
        "links": links,
    }
    assert len(elements) == 159
    assert len(links) == 159
    view = _project(source, spec)
    assert len(object_rows(_reading(view)["bindings"])) == 160
    assert _reading(view)["control_placement_count"] == 1
    assert len(str(view["mermaid"]).encode("utf-8")) <= 262_144
    assert verify_bowtie_view(view)

    extra = deepcopy(control)
    extra["id"] = "extra-guard"
    spec["controls"] = [control, extra]
    spec["links"] = [
        *links,
        link("extra-in", "t0", "extra-guard", "threat_path"),
        link("extra-out", "extra-guard", "top", "threat_path"),
    ]
    # Neither individual array nor the edge budget is exceeded.
    assert len(object_rows(spec["elements"])) == 159
    assert len(object_rows(spec["controls"])) == 2
    assert len(object_rows(spec["links"])) == 161
    with pytest.raises(ValueError, match="combined node limit"):
        _project(source, spec)


def test_complete_labels_and_combined_source_fail_without_truncation() -> None:
    source, populated = fixture()
    long_label = deepcopy(populated)
    _declaration(long_label, "controls", "rec-a")["uncertainty"] = "x" * 4096
    with pytest.raises(ValueError, match="bounded text"):
        _project(source, long_label)
    spec = _without_controls(populated)
    elements = object_rows(spec["elements"])
    links = object_rows(spec["links"])
    template_element = deepcopy(_declaration(spec, "elements", "threat-a"))
    template_link = deepcopy(_declaration(spec, "links", "direct-a"))
    for index in range(90):
        extra = deepcopy(template_element)
        extra.update(id=f"wide-threat-{index}", uncertainty="🧭" * 600)
        elements.append(extra)
        edge = deepcopy(template_link)
        edge.update(id=f"wide-path-{index}", from_id=extra["id"])
        links.append(edge)
    spec["elements"], spec["links"] = elements, links
    with pytest.raises(ValueError, match="Mermaid source exceeds"):
        _project(source, spec)


def test_inputs_are_detached_deterministic_and_subject_to_canonical_admission() -> None:
    source, spec = fixture()
    before_record, before_spec = canonical_bytes(source), canonical_bytes(spec)
    first = _project(source, spec)
    assert canonical_bytes(first) == canonical_bytes(_project(source, spec))
    assert canonical_bytes(source) == before_record
    assert canonical_bytes(spec) == before_spec
    spec["links"] = []
    object_rows(source["statements"])[0]["text"] = "Changed after projection."
    assert canonical_bytes(_reading(first)["canonical_record"]) == before_record
    assert canonical_bytes(_reading(first)["method_spec"]) == before_spec
    assert verify_bowtie_view(first)
    with pytest.raises(ValueError, match="fingerprint mismatch"):
        project_bowtie(source, _reading(first)["method_spec"], expected_fingerprint="0" * 64)
    with pytest.raises(ValueError, match="generated_synthetic"):
        project_bowtie(
            _reading(first)["canonical_record"],
            _reading(first)["method_spec"],
            expected_fingerprint=str(first["record_fingerprint"]),
            data_class="clinical",
        )


@pytest.mark.parametrize(
    "case",
    [
        "diagram",
        "binding_label",
        "edge_meaning",
        "binding_fingerprint",
        "false_as_zero",
        "count",
        "invented_edition",
        "changed_bound_action",
    ],
)
def test_replay_rejects_consistently_rehashed_interpretation_changes(case: str) -> None:
    source, spec = fixture()
    view = _project(source, spec)
    reading = _reading(view)
    if case == "diagram":
        view["mermaid"] = str(view["mermaid"]) + "    n0 -. altered .-> n1\n"
    elif case == "binding_label":
        _binding(reading, "prev-a")["display_label"] = "Effective control."
    elif case == "edge_meaning":
        object_rows(reading["relationships"])[0]["meaning"] = "Verified cause."
    elif case == "binding_fingerprint":
        object_rows(reading["barrier_bindings"])[0]["binding_fingerprint"] = "changed"
    elif case == "false_as_zero":
        reading["effectiveness_inferred"] = 0
    elif case == "count":
        reading["unique_barrier_count"] = 5
    elif case == "invented_edition":
        require_object(reading["source_profile"], context="source profile")["edition"] = "CAA 2026"
    elif case == "changed_bound_action":
        record = require_object(reading["canonical_record"], context="record")
        object_rows(record["actions"])[0]["residual_risk"] = "different supplied risk"
        view["record_fingerprint"] = fingerprint(record)
        view["input_fingerprint"] = fingerprint(
            {"canonical_record": record, "method_spec": reading["method_spec"]}
        )
    else:
        raise AssertionError(case)
    assert not verify_bowtie_view(_rehash(view))


@pytest.mark.parametrize("scenario", ["clinical", "sre"])
def test_required_actual_python_fixtures_replay_exactly(scenario: str) -> None:
    path = (
        Path(__file__).resolve().parents[1]
        / "packages/mermaid-investigation-diagrams/examples/canonical"
        / f"bowtie_{scenario}.json"
    )
    assert path.is_file(), "required Python-generated Bow-Tie fixture is missing"
    saved = require_object(json.loads(path.read_text(encoding="utf-8")), context="saved fixture")
    source, spec = fixture(scenario)
    assert canonical_bytes(saved) == canonical_bytes(_project(source, spec))
    assert verify_bowtie_view(saved)
