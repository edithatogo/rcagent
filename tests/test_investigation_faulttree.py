"""Independent source-bound structural FTA fixtures, admission and replay expectations."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_faulttree import (
    FAULTTREE_PROFILE,
    project_faulttree,
    verify_faulttree_view,
)
from tools.investigation_representations import View
from tools.json_shapes import JsonObject, object_rows, require_object

FIXTURE_NAMES = ("faulttree_shared", "faulttree_partial")
SHARED_EVENT = "The shared synthetic request condition A holds."
CONTRARY_ACCOUNT = "Another synthetic account says the request condition A did not hold."
UNDEVELOPED_EVENT = "The alternate-route condition U is not developed in this worksheet."
SCOPE = "This supplied synthetic worksheet concerns a non-operational notification."
ASSUMPTION = (
    "The listed conditions define this worksheet; chronology and independence are not supplied."
)


def _claim(identity: str, statement: str, **fields: object) -> JsonObject:
    return {
        "id": identity,
        "statement_id": statement,
        "author_role_id": "aut",
        "basis_statement_ids": [],
        "counterevidence_statement_ids": [],
        "uncertainty": "Supplied synthetic structural assumption.",
        **fields,
    }


def _record(content: dict[str, str], case: str, *, with_actions: bool = True) -> JsonObject:
    instant = "2026-12-21T00:00:00Z"
    sources: list[JsonObject] = []
    statements: list[JsonObject] = []
    for identity, value in content.items():
        origin: JsonObject = {
            "source_id": "src-" + identity,
            "source_type": "record",
            "title": "Synthetic " + identity,
            "fingerprint": fingerprint(value),
            "acquired_at": instant,
            "authority": "synthetic",
            "screening_state": "included",
        }
        statement: JsonObject = {
            "statement_id": identity,
            "kind": {
                "st-alt": "reported_account",
                "st-basis": "reported_account",
                "st-rec": "recommendation",
                "st-dec": "decision",
            }.get(identity, "hypothesis"),
            "text": value,
            "provenance": {
                "source_id": origin["source_id"],
                "author_role_id": "aut",
                "recorded_at": instant,
                "review_state": "withdrawn" if identity == "st-alt" else "reviewed",
            },
        }
        if identity == "st-alt":
            origin.update(screening_state="excluded", late=True)
            statement["withdrawn"] = True
        sources.append(origin)
        statements.append(statement)
    record: JsonObject = {
        "schema_version": "1.1",
        "case_id": "case-fta-" + case,
        "version": 1,
        "state": "investigation",
        "jurisdiction": "synthetic-au",
        "privacy_mode": "fully_local",
        "authority": "generated synthetic worksheet",
        "system_of_record": {
            "kind": "generated-synthetic",
            "external_case_id": "synthetic-fta-" + case,
            "reconciled_at": instant,
            "external_version": "1",
        },
        "roles": [
            {"role_id": "aut", "role_type": "synthetic author"},
            {"role_id": "own", "role_type": "synthetic action owner"},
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
    if with_actions:
        implementation = "The synthetic notification review was installed."
        sources.append(
            {
                "source_id": "src-impl",
                "source_type": "record",
                "title": "Synthetic implementation",
                "fingerprint": fingerprint(implementation),
                "acquired_at": instant,
                "authority": "synthetic",
                "screening_state": "included",
            }
        )
        record["evidence"] = [
            {
                "evidence_id": "ev-impl",
                "source_id": "src-impl",
                "content": implementation,
                "fingerprint": fingerprint(implementation),
                "custody_state": "verified",
            }
        ]
        record["actions"] = [
            {
                "action_id": "action-1",
                "recommendation_id": "st-rec",
                "owner_role_id": "own",
                "status": "implemented",
                "effectiveness_state": "ineffective",
                "implementation_evidence_ids": ["ev-impl"],
                "residual_risk": "",
            }
        ]
        record["reviews"] = [
            {
                "review_id": "review-1",
                "review_type": "other",
                "reviewer_role_ids": ["aut"],
                "status": "complete",
                "statement_ids": ["st-a", "st-alt"],
            }
        ]
    return record


def canonical_fixture(case: str = "shared") -> tuple[JsonObject, JsonObject]:
    """Original explicit models; no production graph or mathematical helper is used."""
    if case not in {"shared", "partial"}:
        raise ValueError("unknown fault-tree fixture case")
    node_definitions = [
        ("T", "top", "st-top", "The synthetic notification is unavailable."),
        ("OR", "or", "st-or", "At least one listed branch condition holds in this supplied model."),
        ("A", "basic", "st-a", SHARED_EVENT),
        ("U", "undeveloped", "st-u", UNDEVELOPED_EVENT),
    ]
    if case == "shared":
        node_definitions.extend(
            [
                ("AB", "intermediate", "st-ab", "The supplied A-and-B branch condition holds."),
                ("AU", "intermediate", "st-au", "The supplied A-and-U branch condition holds."),
                ("AND_AB", "and", "st-and-ab", "This supplied branch requires both A and B."),
                ("AND_AU", "and", "st-and-au", "This supplied branch requires both A and U."),
                ("B", "basic", "st-b", "The synthetic condition B holds."),
            ]
        )
        pairs = [
            ("d01", "T", "OR"),
            ("d02", "OR", "AB"),
            ("d03", "OR", "AU"),
            ("d04", "AB", "AND_AB"),
            ("d05", "AU", "AND_AU"),
            ("d06", "AND_AB", "A"),
            ("d07", "AND_AB", "B"),
            ("d08", "AND_AU", "A"),
            ("d09", "AND_AU", "U"),
        ]
    else:
        pairs = [("d01", "T", "OR"), ("d02", "OR", "A"), ("d03", "OR", "U")]
    content = {statement: label for _, _, statement, label in node_definitions}
    content.update(
        {
            "st-alt": CONTRARY_ACCOUNT,
            "st-basis": "The synthetic author supplied the listed conditions for discussion.",
            "st-rec": "Trial a synthetic notification review.",
            "st-dec": "Record the synthetic structural question for later assessment.",
        }
    )
    if case == "shared":
        content.update({"st-scope": SCOPE, "st-assume": ASSUMPTION})
    for identity, start, end in pairs:
        content["st-" + identity] = (
            f"Supplied relation: {start} decomposes to {end} within this synthetic worksheet."
        )
    nodes = [
        _claim(
            identity,
            statement,
            kind=kind,
            basis_statement_ids=["st-basis"] if identity == "A" else [],
            counterevidence_statement_ids=["st-alt"] if identity == "A" else [],
            uncertainty=(
                "Development and occurrence are unassessed."
                if kind == "undeveloped"
                else "Supplied synthetic structural assumption."
            ),
        )
        for identity, kind, statement, _ in node_definitions
    ]
    links = [
        _claim(
            identity,
            "st-" + identity,
            from_id=start,
            to_id=end,
            kind="decomposition",
            status="unknown" if case == "partial" and end == "U" else "hypothesis",
        )
        for identity, start, end in pairs
    ]
    return _record(content, case), {
        "schema_version": "faulttree-1",
        "scope_statement_id": "st-scope" if case == "shared" else None,
        "assumption_statement_ids": ["st-assume"] if case == "shared" else [],
        "nodes": nodes,
        "links": links,
        "review_ids": ["review-1"],
        "decision_statement_ids": [],
        "action_ids": ["action-1"],
    }


def fixture(name: str) -> View:
    """Actual producer output for both mandatory committed consumer fixtures."""
    cases = {"faulttree_shared": "shared", "faulttree_partial": "partial"}
    if name not in cases:
        raise ValueError("unknown fault-tree fixture")
    record, spec = canonical_fixture(cases[name])
    return project_faulttree(record, spec, expected_fingerprint=fingerprint(record))


def _project(record: JsonObject, spec: JsonObject) -> View:
    return project_faulttree(record, spec, expected_fingerprint=fingerprint(record))


def _row(container: JsonObject, key: str, identity: str) -> JsonObject:
    return next(row for row in object_rows(container[key]) if row["id"] == identity)


def _statement(record: JsonObject, identity: str) -> JsonObject:
    return next(row for row in object_rows(record["statements"]) if row["statement_id"] == identity)


def _set_text(record: JsonObject, identity: str, value: str) -> None:
    statement = _statement(record, identity)
    statement["text"] = value
    provenance = require_object(statement["provenance"], context="fixture provenance")
    origin = next(
        row for row in object_rows(record["sources"]) if row["source_id"] == provenance["source_id"]
    )
    origin["fingerprint"] = fingerprint(value)


def _model(view: View) -> JsonObject:
    return require_object(view["reading"]["render_model"], context="manifest")


def _worksheet(view: View) -> JsonObject:
    return require_object(view["reading"]["worksheet"], context="worksheet")


def _rehashed(view: View) -> JsonObject:
    changed: JsonObject = deepcopy(dict(view))
    changed["reading_json"] = canonical_bytes(changed["reading"]).decode("utf-8")
    changed["view_fingerprint"] = fingerprint(
        {key: value for key, value in changed.items() if key not in {"reading", "view_fingerprint"}}
    )
    return changed


def _element_case(kind: str) -> tuple[JsonObject, JsonObject]:
    """Explicit valid structures isolate node/edge budgets from other invalid inputs."""
    record = _record(
        {
            "st-top": "Supplied top event.",
            "st-gate": "Supplied logical gate.",
            "st-event": "Supplied event.",
            "st-link": "This example supplies each listed decomposition relationship.",
        },
        "boundary-" + kind,
        with_actions=False,
    )
    nodes = [_claim("T", "st-top", kind="top"), _claim("ROOT", "st-gate", kind="or")]
    pairs: list[tuple[str, str]] = [("T", "ROOT")]
    if kind == "nodes":
        for index in range(126):
            identity = f"A{index:03d}"
            nodes.append(_claim(identity, "st-event", kind="basic"))
            pairs.append(("ROOT", identity))
    elif kind == "edges":
        for branch in range(15):
            event, gate = f"I{branch:02d}", f"G{branch:02d}"
            nodes.extend(
                [
                    _claim(event, "st-event", kind="intermediate"),
                    _claim(gate, "st-gate", kind="and"),
                ]
            )
            pairs.extend([("ROOT", event), (event, gate)])
        for leaf in range(15):
            identity = f"A{leaf:02d}"
            nodes.append(_claim(identity, "st-event", kind="basic"))
            pairs.extend((f"G{branch:02d}", identity) for branch in range(15))
    elif kind == "small":
        nodes.extend([_claim("A", "st-event", kind="basic"), _claim("B", "st-event", kind="basic")])
        pairs.extend([("ROOT", "A"), ("ROOT", "B")])
    else:
        raise ValueError("unknown boundary case")
    links = [
        _claim(
            f"link-{index:03d}",
            "st-link",
            from_id=start,
            to_id=end,
            kind="decomposition",
            status="hypothesis",
        )
        for index, (start, end) in enumerate(pairs)
    ]
    return record, {
        "schema_version": "faulttree-1",
        "scope_statement_id": None,
        "assumption_statement_ids": [],
        "nodes": nodes,
        "links": links,
        "review_ids": [],
        "decision_statement_ids": [],
        "action_ids": [],
    }


@pytest.mark.parametrize("name", FIXTURE_NAMES)
def test_required_fixture_matches_actual_canonical_projection(name: str) -> None:
    view = fixture(name)
    path = (
        Path(__file__).parents[1]
        / "packages"
        / "mermaid-investigation-diagrams"
        / "examples"
        / "canonical"
        / f"{name}.json"
    )
    committed: object = json.loads(path.read_text(encoding="utf-8"))
    assert canonical_bytes(committed) == canonical_bytes(dict(view))
    assert view["method"] == "faulttree"
    assert view["profile"] == FAULTTREE_PROFILE
    assert json.loads(view["reading_json"]) == view["reading"]
    assert verify_faulttree_view(view)


@pytest.mark.parametrize("case", ["shared", "partial"])
def test_record_specification_and_complete_reading_are_preserved(case: str) -> None:
    record, spec = canonical_fixture(case)
    original = canonical_bytes([record, spec])
    view = _project(record, spec)
    assert canonical_bytes([record, spec]) == original
    assert view["reading"]["canonical_record"] == record
    assert view["reading"]["method_spec"] == spec
    assert _model(view)["kind"] == "faulttree"
    assert _model(view)["options"] == {}
    assert _model(view)["loops"] == []
    assert _model(view)["series"] is None
    assert _model(view)["baseline"] is None
    assert view["mermaid"].startswith("faulttree-beta\n")
    assert "\noption " not in view["mermaid"]
    for key in [
        "complete_analysis_established",
        "causation_established",
        "probability_quantification_performed",
        "cut_sets_computed",
        "independence_assumed",
        "method_approval_inferred",
        "action_mutation_performed",
    ]:
        assert view["reading"][key] is False
    assert view["reading"]["source_linked_partial_inventory"] is True
    assert verify_faulttree_view(view)


def test_shared_a_is_one_literal_identity_used_by_two_and_subtrees() -> None:
    view = fixture("faulttree_shared")
    bindings = object_rows(view["reading"]["bindings"])
    assert [(row["declaration_id"], row["kind"]) for row in bindings] == [
        ("A", "basic"),
        ("AB", "intermediate"),
        ("AND_AB", "and"),
        ("AND_AU", "and"),
        ("AU", "intermediate"),
        ("B", "basic"),
        ("OR", "or"),
        ("T", "top"),
        ("U", "undeveloped"),
    ]
    shared = [row for row in bindings if row["declaration_id"] == "A"]
    assert len(shared) == 1
    assert shared[0]["canonical_id"] == "st-a"
    assert SHARED_EVENT in str(shared[0]["display_label"])
    relationships = object_rows(view["reading"]["relationships"])
    assert [(row["from_declaration_id"], row["to_declaration_id"]) for row in relationships] == [
        ("T", "OR"),
        ("OR", "AB"),
        ("OR", "AU"),
        ("AB", "AND_AB"),
        ("AU", "AND_AU"),
        ("AND_AB", "A"),
        ("AND_AB", "B"),
        ("AND_AU", "A"),
        ("AND_AU", "U"),
    ]
    references = [row for row in relationships if row["to_id"] == shared[0]["id"]]
    assert [
        (row["source_link_id"], row["from_declaration_id"], row["to_declaration_id"])
        for row in references
    ] == [("d06", "AND_AB", "A"), ("d08", "AND_AU", "A")]
    assert all(row["kind"] == "decomposition" for row in relationships)
    assert "Supplied AND gate; all declared inputs" in view["mermaid"]
    assert "Supplied inclusive OR gate; at least one declared input" in view["mermaid"]


def test_undeveloped_condition_and_contrary_account_are_not_resolved() -> None:
    view = fixture("faulttree_shared")
    bindings = object_rows(view["reading"]["bindings"])
    undeveloped = next(row for row in bindings if row["declaration_id"] == "U")
    assert undeveloped["kind"] == "undeveloped"
    assert UNDEVELOPED_EVENT in str(undeveloped["display_label"])
    assert "Development and occurrence are unassessed." in str(undeveloped["display_label"])
    shared = next(row for row in bindings if row["declaration_id"] == "A")
    label = str(shared["display_label"])
    for literal in [
        CONTRARY_ACCOUNT,
        "kind: reported_account",
        "withdrawn: true",
        "review_state: withdrawn",
        "source_id: src-st-alt",
        "source screening_state: excluded",
        "source late: true",
        '"recorded_at":"2026-12-21T00:00:00Z"',
        "Selected counterevidence",
        "Selected assessment basis",
    ]:
        assert literal in label
    assert all(
        row["from_declaration_id"] != "U" for row in object_rows(view["reading"]["relationships"])
    )
    assert all(
        "probability" not in require_object(row["attributes"], context="render attributes")
        for key in ("nodes", "edges")
        for row in object_rows(_model(view)[key])
    )


def test_partial_scope_remains_unselected_without_inventing_a_node_or_assumption() -> None:
    view = fixture("faulttree_partial")
    worksheet = _worksheet(view)
    assert worksheet["scope"] is None
    assert worksheet["assumptions"] == []
    missing = require_object(view["reading"]["missing_selections"], context="missing selections")
    assert missing["scope_statement_id"] is True
    assert missing["assumption_statement_ids"] is True
    assert [
        (row["declaration_id"], row["kind"]) for row in object_rows(view["reading"]["bindings"])
    ] == [
        ("A", "basic"),
        ("OR", "or"),
        ("T", "top"),
        ("U", "undeveloped"),
    ]
    assert [row["status"] for row in object_rows(view["reading"]["relationships"])] == [
        "hypothesis",
        "hypothesis",
        "unknown",
    ]
    assert "Missing scope or assumptions remain unselected" in str(_model(view)["description"])


def test_selected_scope_assumptions_and_source_states_remain_complete() -> None:
    record, spec = canonical_fixture()
    assumption = _statement(record, "st-assume")
    assumption["withdrawn"] = True
    require_object(assumption["provenance"], context="assumption provenance")["review_state"] = (
        "withdrawn"
    )
    origin = next(
        row for row in object_rows(record["sources"]) if row["source_id"] == "src-st-assume"
    )
    origin.update(screening_state="excluded", late=True)
    worksheet = _worksheet(_project(record, spec))
    scope = require_object(worksheet["scope"], context="scope")
    assert scope["canonical_id"] == "st-scope"
    assert SCOPE in str(scope["display_label"])
    selected = object_rows(worksheet["assumptions"])
    assert len(selected) == 1
    assert selected[0]["canonical_id"] == "st-assume"
    assert selected[0]["record"] == assumption
    for literal in [
        ASSUMPTION,
        "withdrawn: true",
        "review_state: withdrawn",
        "source screening_state: excluded",
        "source late: true",
    ]:
        assert literal in str(selected[0]["display_label"])


def test_equal_event_text_does_not_merge_explicit_method_identities() -> None:
    record, spec = canonical_fixture()
    _set_text(record, "st-b", SHARED_EVENT)
    view = _project(record, spec)
    selected = [
        row
        for row in object_rows(view["reading"]["bindings"])
        if row["declaration_id"] in {"A", "B"}
    ]
    assert [row["declaration_id"] for row in selected] == ["A", "B"]
    assert [row["canonical_id"] for row in selected] == ["st-a", "st-b"]
    assert selected[0]["id"] != selected[1]["id"]
    assert all(SHARED_EVENT in str(row["display_label"]) for row in selected)


def test_existing_action_and_complete_review_do_not_become_approval_or_fault_events() -> None:
    view = fixture("faulttree_shared")
    worksheet = _worksheet(view)
    action = require_object(object_rows(worksheet["actions"])[0]["record"], context="action")
    assert action["action_id"] == "action-1"
    assert action["status"] == "implemented"
    assert action["effectiveness_state"] == "ineffective"
    assert action["residual_risk"] == ""
    assert action["implementation_evidence_ids"] == ["ev-impl"]
    assert (
        require_object(object_rows(worksheet["reviews"])[0]["record"], context="review")["status"]
        == "complete"
    )
    assert worksheet["decisions"] == []
    assert view["reading"]["method_approval_inferred"] is False
    assert view["reading"]["action_mutation_performed"] is False
    assert len(object_rows(view["reading"]["bindings"])) == 9
    assert "Trial a synthetic notification review." in canonical_bytes(worksheet).decode("utf-8")


def test_selected_decision_retains_kind_and_provenance_without_signoff_inference() -> None:
    record, spec = canonical_fixture()
    spec["decision_statement_ids"] = ["st-dec"]
    view = _project(record, spec)
    decision = object_rows(_worksheet(view)["decisions"])[0]
    assert decision["canonical_id"] == "st-dec"
    assert require_object(decision["record"], context="decision")["kind"] == "decision"
    assert "Stored provenance:" in str(decision["display_label"])
    assert view["reading"]["method_approval_inferred"] is False


@pytest.mark.parametrize("target", ["worksheet", "node", "link"])
@pytest.mark.parametrize("value", [0, 0.25, 1, None, False, "unknown"])
def test_probability_fields_are_rejected_including_zero_and_null(
    target: str, value: object
) -> None:
    record, spec = canonical_fixture()
    location = (
        spec
        if target == "worksheet"
        else _row(
            spec, "nodes" if target == "node" else "links", "A" if target == "node" else "d01"
        )
    )
    location["probability"] = value
    with pytest.raises(ValueError, match="fields are invalid or incomplete"):
        _project(record, spec)


@pytest.mark.parametrize(
    ("section", "identity", "field", "bad", "message"),
    [
        ("nodes", "A", "statement_id", "aut", "wrong-type canonical statements"),
        ("nodes", "A", "author_role_id", "st-a", "wrong-type canonical roles"),
        ("nodes", "A", "basis_statement_ids", ["own"], "wrong-type canonical statements"),
        (
            "nodes",
            "A",
            "counterevidence_statement_ids",
            ["missing"],
            "unknown or wrong-type canonical statements",
        ),
        ("nodes", "A", "kind", "xor", "unsupported supplied fault-tree node kind"),
        ("nodes", "A", "uncertainty", "", "non-empty bounded text"),
        ("links", "d01", "from_id", "missing", "unknown supplied node"),
        ("links", "d01", "to_id", "missing", "unknown supplied node"),
        ("links", "d01", "statement_id", "own", "wrong-type canonical statements"),
        ("links", "d01", "kind", "causes", "must be supplied decomposition"),
        ("links", "d01", "status", "effective", "unsupported supplied decomposition status"),
    ],
)
def test_typed_method_references_and_enums_fail_closed(
    section: str, identity: str, field: str, bad: object, message: str
) -> None:
    record, spec = canonical_fixture()
    _row(spec, section, identity)[field] = bad
    with pytest.raises(ValueError, match=message):
        _project(record, spec)


@pytest.mark.parametrize(
    ("field", "bad", "message"),
    [
        ("schema_version", "faulttree-2", "unsupported fault-tree worksheet version"),
        ("scope_statement_id", "aut", "wrong-type canonical statements"),
        ("assumption_statement_ids", ["aut"], "wrong-type canonical statements"),
        ("review_ids", ["action-1"], "wrong-type canonical reviews"),
        ("action_ids", ["review-1"], "wrong-type canonical actions"),
        ("decision_statement_ids", ["st-a"], "canonical kind=decision"),
        ("nodes", {}, "fault-tree node must be a bounded array"),
        ("links", {}, "fault-tree link must be a bounded array"),
    ],
)
def test_invalid_top_level_content_is_rejected(field: str, bad: object, message: str) -> None:
    record, spec = canonical_fixture()
    spec[field] = bad
    with pytest.raises(ValueError, match=message):
        _project(record, spec)


@pytest.mark.parametrize("section", ["nodes", "links"])
def test_duplicate_occurrence_ids_are_not_merged(section: str) -> None:
    record, spec = canonical_fixture()
    rows = object_rows(spec[section])
    spec[section] = [*rows, deepcopy(rows[0])]
    with pytest.raises(ValueError, match="duplicate"):
        _project(record, spec)


@pytest.mark.parametrize("extra", ["approved", "options", "cut_sets", "independent"])
def test_unsupported_analysis_or_configuration_fields_are_not_discarded(extra: str) -> None:
    record, spec = canonical_fixture()
    spec[extra] = True
    with pytest.raises(ValueError, match="fault-tree worksheet fields"):
        _project(record, spec)


def test_python_replay_does_not_port_or_claim_specialist_graph_validation() -> None:
    record, spec = canonical_fixture()
    # All references remain canonical. The public TypeScript validator must reject
    # this event-to-event connection; Python does not repair the supplied logic.
    _row(spec, "links", "d01")["to_id"] = "A"
    view = _project(record, spec)
    assert verify_faulttree_view(view)
    assert view["reading"]["specialist_structural_validation_performed"] is False
    assert "validateFaulttree" in str(view["reading"]["specialist_structural_validation_required"])
    relationship = object_rows(view["reading"]["relationships"])[0]
    assert relationship["from_declaration_id"] == "T"
    assert relationship["to_declaration_id"] == "A"


@pytest.mark.parametrize(
    "target", ["worksheet", "model", "source", "binding", "relationship", "method"]
)
def test_rehashed_tampering_does_not_replace_canonical_replay(target: str) -> None:
    view = deepcopy(fixture("faulttree_shared"))
    if target == "worksheet":
        _worksheet(view)["assumptions"] = []
    elif target == "model":
        object_rows(_model(view)["nodes"])[0]["type"] = "undeveloped"
    elif target == "source":
        view["mermaid"] = view["mermaid"].replace("node n2 and ", "node n2 or ", 1)
    elif target == "binding":
        object_rows(view["reading"]["bindings"])[0]["canonical_id"] = "st-b"
    elif target == "relationship":
        object_rows(view["reading"]["relationships"])[0]["kind"] = "causes"
    else:
        view["method"] = "eventtree"
    assert not verify_faulttree_view(_rehashed(view))


def test_self_consistent_replacement_drawing_is_not_canonical_admission_proof() -> None:
    view = deepcopy(fixture("faulttree_shared"))
    node = object_rows(_model(view)["nodes"])[0]
    original = node["label"]
    assert isinstance(original, str)
    replacement = original.replace(SHARED_EVENT, "A substituted synthetic condition.")
    node["label"] = replacement
    object_rows(view["reading"]["bindings"])[0]["display_label"] = replacement
    view["mermaid"] = view["mermaid"].replace(
        json.dumps(original, ensure_ascii=False), json.dumps(replacement, ensure_ascii=False)
    )
    assert view["mermaid"] != fixture("faulttree_shared")["mermaid"]
    assert not verify_faulttree_view(_rehashed(view))


@pytest.mark.parametrize("kind", ["nodes", "edges"])
def test_exact_element_boundaries_use_otherwise_valid_fault_trees(kind: str) -> None:
    record, spec = _element_case(kind)
    accepted = _project(record, spec)
    if kind == "nodes":
        assert len(object_rows(_model(accepted)["nodes"])) == 128
        assert len(object_rows(_model(accepted)["edges"])) == 127
        spec["nodes"] = [*object_rows(spec["nodes"]), _claim("A126", "st-event", kind="basic")]
        spec["links"] = [
            *object_rows(spec["links"]),
            _claim(
                "extra",
                "st-link",
                from_id="ROOT",
                to_id="A126",
                kind="decomposition",
                status="hypothesis",
            ),
        ]
        message = "fault-tree node must be a bounded array"
    else:
        assert len(object_rows(_model(accepted)["nodes"])) == 47
        assert len(object_rows(_model(accepted)["edges"])) == 256
        spec["nodes"] = [*object_rows(spec["nodes"]), _claim("A15", "st-event", kind="basic")]
        spec["links"] = [
            *object_rows(spec["links"]),
            _claim(
                "extra",
                "st-link",
                from_id="G00",
                to_id="A15",
                kind="decomposition",
                status="hypothesis",
            ),
        ]
        message = "fault-tree link must be a bounded array"
    with pytest.raises(ValueError, match=message):
        _project(record, spec)


def test_complete_decoded_label_accepts_2000_utf16_units_and_rejects_2001() -> None:
    record, spec = _element_case("small")
    baseline = _project(record, spec)
    binding = next(
        row for row in object_rows(baseline["reading"]["bindings"]) if row["declaration_id"] == "A"
    )
    label = str(binding["display_label"])
    original = str(_statement(record, "st-event")["text"])
    assert label.count(original) == 1
    remaining = 2000 - len(label.encode("utf-16-le")) // 2
    value = original + "🧪" * (remaining // 2) + "x" * (remaining % 2)
    _set_text(record, "st-event", value)
    accepted = _project(record, spec)
    complete = next(
        row for row in object_rows(accepted["reading"]["bindings"]) if row["declaration_id"] == "A"
    )
    assert value in str(complete["display_label"])
    assert len(str(complete["display_label"]).encode("utf-16-le")) // 2 == 2000
    _set_text(record, "st-event", value + "x")
    with pytest.raises(ValueError, match="complete faulttree extension label exceeds"):
        _project(record, spec)


def test_quoted_token_limit_has_an_independent_8000_unit_positive_control() -> None:
    record, spec = _element_case("small")
    baseline = _project(record, spec)
    binding = next(
        row for row in object_rows(baseline["reading"]["bindings"]) if row["declaration_id"] == "A"
    )
    label = str(binding["display_label"])
    original = str(_statement(record, "st-event")["text"])
    quoted = json.dumps(label, ensure_ascii=False).replace("#", "\\u0023")
    remaining = 8000 - len(quoted.encode("utf-16-le")) // 2
    hashes, plain = divmod(remaining, 6)
    value = original + "#" * hashes + "x" * plain
    expected = label.replace(original, value)
    assert len(expected.encode("utf-16-le")) // 2 < 2000
    assert (
        len(json.dumps(expected, ensure_ascii=False).replace("#", "\\u0023").encode("utf-16-le"))
        // 2
        == 8000
    )
    _set_text(record, "st-event", value)
    accepted = _project(record, spec)
    complete = next(
        row for row in object_rows(accepted["reading"]["bindings"]) if row["declaration_id"] == "A"
    )
    assert complete["display_label"] == expected
    _set_text(record, "st-event", value + "x")
    with pytest.raises(ValueError, match="complete faulttree extension label exceeds"):
        _project(record, spec)


def test_source_byte_limit_accepts_exact_utf8_boundary_then_rejects_one_byte() -> None:
    record, spec = _element_case("edges")
    baseline = _project(record, spec)
    remaining = 262144 - len(baseline["mermaid"].encode("utf-8"))
    assert remaining > 0
    original_link = str(_statement(record, "st-link")["text"])
    _set_text(record, "st-link", original_link + "é" * (remaining // (2 * 256)))
    intermediate = _project(record, spec)
    remainder = 262144 - len(intermediate["mermaid"].encode("utf-8"))
    assert 0 <= remainder < 2 * 256
    original_top = str(_statement(record, "st-top")["text"])
    _set_text(record, "st-top", original_top + "x" * remainder)
    accepted = _project(record, spec)
    assert len(accepted["mermaid"].encode("utf-8")) == 262144
    assert len(accepted["mermaid"]) < 262144
    _set_text(record, "st-top", original_top + "x" * (remainder + 1))
    with pytest.raises(ValueError, match="Mermaid source exceeds the representation byte limit"):
        _project(record, spec)


def test_literal_source_text_is_preserved_without_changing_structure() -> None:
    record, spec = canonical_fixture("partial")
    value = "Synthetic #35; literal, notes; style observations: plan&review\nNext line."
    _set_text(record, "st-u", value)
    view = _project(record, spec)
    binding = next(
        row for row in object_rows(view["reading"]["bindings"]) if row["declaration_id"] == "U"
    )
    assert value in str(binding["display_label"])
    assert "\\u0023" in view["mermaid"]
    assert len(object_rows(_model(view)["nodes"])) == 4
    assert len(object_rows(_model(view)["edges"])) == 3
    assert verify_faulttree_view(view)


def test_invalid_canonical_admission_and_non_synthetic_inputs_fail() -> None:
    record, spec = canonical_fixture()
    with pytest.raises(ValueError, match="record fingerprint mismatch"):
        project_faulttree(record, spec, expected_fingerprint="sha256:" + "0" * 64)
    with pytest.raises(ValueError, match="only generated_synthetic"):
        project_faulttree(record, spec, expected_fingerprint=fingerprint(record), data_class="real")
    record["privacy_mode"] = "external"
    with pytest.raises(ValueError, match="fully_local safety-work"):
        _project(record, spec)


@pytest.mark.parametrize("bad", [None, [], {}, {"method": "faulttree"}])
def test_malformed_views_fail_replay(bad: object) -> None:
    assert not verify_faulttree_view(bad)


def test_cyclic_view_and_unknown_fixture_fail_without_partial_projection() -> None:
    cyclic: JsonObject = {"method": "faulttree", "profile": FAULTTREE_PROFILE}
    cyclic["reading"] = cyclic
    assert not verify_faulttree_view(cyclic)
    with pytest.raises(ValueError, match="unknown fault-tree fixture"):
        fixture("unknown")
