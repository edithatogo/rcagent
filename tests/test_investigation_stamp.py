"""Canonical worksheet, evidence preservation and mode-specific STAMP expectations."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_representations import View
from tools.investigation_stamp import STAMP_PROFILE, project_stamp, verify_stamp_view
from tools.json_shapes import JsonObject, object_rows, require_object

FIXTURE_NAMES = ("stamp_structure", "stamp_cast", "stamp_stpa", "stamp_context_states")
ACTUAL_CONTEXT = "Required laboratory confirmation is unavailable when release is requested."
CONTROLLER_BELIEF = "Controller believes confirmation has been received."
CAST_CONTRIBUTION = (
    "The controller continued the transfer while the receiving acknowledgment was absent."
)
EXECUTION_SCENARIO = "The requested stop command is not executed by the actuator."


def canonical_fixture(mode: str = "STPA") -> tuple[JsonObject, JsonObject]:
    """Original synthetic declarations, independent of the production projection."""
    if mode not in {"STAMP", "CAST", "STPA"}:
        raise ValueError("unknown synthetic mode")
    instant = "2026-12-20T00:00:00Z"
    content = {
        "st-scp": "Supplied partial synthetic transfer control worksheet.",
        "st-los": "Unintended release may harm a synthetic downstream recipient.",
        "st-haz": "Synthetic transfer proceeds without required confirmation.",
        "st-ctl": "Synthetic release controller.",
        "st-prc": "Controlled synthetic transfer.",
        "st-rsp": "Maintain the supplied release constraint.",
        "st-cst": "Release only when the required confirmation is available.",
        "st-ann": CAST_CONTRIBUTION
        if mode == "CAST"
        else "Release is provided without required confirmation.",
        "st-act": "Continue the synthetic transfer."
        if mode == "CAST"
        else "Release the synthetic transfer.",
        "st-ctx": (
            "Receiving acknowledgment is unavailable during the synthetic transfer."
            if mode == "CAST"
            else ACTUAL_CONTEXT
        ),
        "st-bel": (
            "Controller believes receiving acknowledgment has arrived."
            if mode == "CAST"
            else CONTROLLER_BELIEF
        ),
        "st-suc": "The supplied process-model account differs from the declared condition.",
        "st-sex": EXECUTION_SCENARIO,
        "st-xec": "Stop is requested during the synthetic transfer.",
        "st-cmd": "The controller requests a stop.",
        "st-fbk": "Receiving confirmation is unavailable in the supplied scenario.",
        "st-asg": "The constraint is assigned to the synthetic release controller.",
        "st-src": "The supplied account attributes this control contribution to the controller.",
        "st-tgt": "The contribution concerns the synthetic transfer process.",
        "st-alt": "Another account reports confirmation was present.",
        "st-rec": "Trial a synthetic confirmation review.",
        "st-dec": "Record the synthetic question for later assessment.",
    }
    sources: list[JsonObject] = []
    statements: list[JsonObject] = []
    for identity, value in content.items():
        kind = {
            "st-bel": "reported_account",
            "st-alt": "reported_account",
            "st-rec": "recommendation",
            "st-dec": "decision",
        }.get(
            identity,
            "reported_account" if identity == "st-ann" and mode == "CAST" else "hypothesis",
        )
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
            "kind": kind,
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
    implementation = "The synthetic review step was installed."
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
    record: JsonObject = {
        "schema_version": "1.1",
        "case_id": "case-stamp-" + mode.lower() + "-01",
        "version": 1,
        "state": "investigation",
        "jurisdiction": "synthetic-au",
        "privacy_mode": "fully_local",
        "authority": "generated synthetic worksheet",
        "system_of_record": {
            "kind": "generated-synthetic",
            "external_case_id": "synthetic-" + mode.lower(),
            "reconciled_at": instant,
            "external_version": "1",
        },
        "roles": [
            {"role_id": "aut", "role_type": "synthetic worksheet author"},
            {"role_id": "own", "role_type": "synthetic action owner"},
        ],
        "sources": sources,
        "artefacts": [],
        "evidence": [
            {
                "evidence_id": "ev-impl",
                "source_id": "src-impl",
                "content": implementation,
                "fingerprint": fingerprint(implementation),
                "custody_state": "verified",
            }
        ],
        "statements": statements,
        "relationships": [],
        "factors": [],
        "events": [],
        "actions": [
            {
                "action_id": "action-1",
                "recommendation_id": "st-rec",
                "owner_role_id": "own",
                "status": "implemented",
                "effectiveness_state": "ineffective",
                "implementation_evidence_ids": ["ev-impl"],
                "residual_risk": "",
            }
        ],
        "reviews": [
            {
                "review_id": "review-1",
                "review_type": "other",
                "reviewer_role_ids": ["aut"],
                "status": "complete",
                "statement_ids": ["st-ann", "st-alt"],
            }
        ],
        "outcomes": [],
        "referrals": [],
    }

    def claim(identity: str, statement: str, **fields: object) -> JsonObject:
        return {
            "id": identity,
            "statement_id": statement,
            "author_role_id": "aut",
            "basis_statement_ids": [],
            "counterevidence_statement_ids": [],
            "uncertainty": "Supplied synthetic interpretation.",
            **fields,
        }

    nodes = [
        claim("C1", "st-ctl", kind="controller", responsibility_statement_ids=["st-rsp"]),
        claim("P1", "st-prc", kind="process"),
    ]
    links: list[JsonObject] = []
    scenarios: list[JsonObject] = []
    if mode != "STAMP":
        nodes.extend(
            [
                claim("K1", "st-cst", kind="constraint", hazard_ids=["H1"]),
                claim(
                    "U1",
                    "st-ann",
                    kind="unsafe_action",
                    control_action_statement_id="st-act",
                    actual_context_statement_ids=["st-ctx"],
                    hazard_ids=["H1"],
                    counterevidence_statement_ids=["st-alt"],
                ),
            ]
        )
        if mode == "STPA":
            nodes[-1]["UCAcategory"] = "provided"
        links = [
            claim("control", "st-cmd", from_id="C1", to_id="P1", kind="control", status="unknown"),
            claim("feedback", "st-fbk", from_id="P1", to_id="C1", kind="feedback", status="absent"),
            claim(
                "constraint",
                "st-asg",
                from_id="K1",
                to_id="C1",
                kind="constraint",
                status="hypothesis",
            ),
            claim(
                "owner-a",
                "st-src",
                from_id="C1",
                to_id="U1",
                kind="unsafe_action",
                status="hypothesis",
            ),
            claim(
                "target", "st-tgt", from_id="U1", to_id="P1", kind="unsafe_action", status="unknown"
            ),
        ]
        if mode == "CAST":
            links.append(
                claim(
                    "owner-b",
                    "st-alt",
                    from_id="C1",
                    to_id="U1",
                    kind="unsafe_action",
                    status="contested",
                )
            )
        scenarios = [
            claim(
                "S1",
                "st-suc",
                hazard_ids=["H1"],
                unsafe_action_ids=["U1"],
                control_link_ids=[],
                actual_context_statement_ids=["st-ctx"],
                controller_beliefs=[{"controller_id": "C1", "statement_ids": ["st-bel"]}],
            ),
            claim(
                "S2",
                "st-sex",
                hazard_ids=["H1"],
                unsafe_action_ids=[],
                control_link_ids=["control"],
                actual_context_statement_ids=["st-xec"],
                controller_beliefs=[],
            ),
        ]
    spec: JsonObject = {
        "schema_version": "stamp-1",
        "mode": mode,
        "scope_statement_id": "st-scp",
        "losses": [claim("L1", "st-los")],
        "hazards": [claim("H1", "st-haz", loss_ids=["L1"])],
        "nodes": nodes,
        "links": links,
        "scenarios": scenarios,
        "review_ids": ["review-1"],
        "decision_statement_ids": [],
        "action_ids": ["action-1"],
    }
    return record, spec


def context_states_fixture() -> tuple[JsonObject, JsonObject]:
    """One shared no-scenario case for literal tests and the required consumer fixture."""
    record, spec = canonical_fixture("STPA")
    spec["scenarios"] = []
    context = _statement(record, "st-ctx")
    context["withdrawn"] = True
    require_object(context["provenance"], context="context provenance")["review_state"] = (
        "withdrawn"
    )
    origin = next(row for row in object_rows(record["sources"]) if row["source_id"] == "src-st-ctx")
    origin.update(screening_state="excluded", late=True)
    record["relationships"] = [
        {
            "from_id": "st-ctx",
            "relation": "contradicts",
            "to_id": "st-alt",
            "rationale": "Supplied synthetic contrary association; no preferred account.",
        }
    ]
    return record, spec


def fixture(name: str) -> View:
    """Generate one of the four required canonical consumer fixtures."""
    modes = {"stamp_structure": "STAMP", "stamp_cast": "CAST", "stamp_stpa": "STPA"}
    if name == "stamp_context_states":
        record, spec = context_states_fixture()
    elif name in modes:
        record, spec = canonical_fixture(modes[name])
    else:
        raise ValueError("unknown STAMP fixture")
    return project_stamp(record, spec, expected_fingerprint=fingerprint(record))


def _project(record: JsonObject, spec: JsonObject) -> View:
    return project_stamp(record, spec, expected_fingerprint=fingerprint(record))


def _row(container: JsonObject, key: str, identity: str) -> JsonObject:
    return next(row for row in object_rows(container[key]) if row["id"] == identity)


def _statement(record: JsonObject, identity: str) -> JsonObject:
    return next(row for row in object_rows(record["statements"]) if row["statement_id"] == identity)


def _set_text(record: JsonObject, identity: str, value: str) -> None:
    statement = _statement(record, identity)
    statement["text"] = value
    provenance = require_object(statement["provenance"], context="fixture provenance")
    source = next(
        row for row in object_rows(record["sources"]) if row["source_id"] == provenance["source_id"]
    )
    source["fingerprint"] = fingerprint(value)


def _worksheet(view: View) -> JsonObject:
    return require_object(view["reading"]["worksheet"], context="worksheet")


def _model(view: View) -> JsonObject:
    return require_object(view["reading"]["render_model"], context="manifest")


def _rehashed(view: View) -> JsonObject:
    changed: JsonObject = deepcopy(dict(view))
    changed["reading_json"] = canonical_bytes(changed["reading"]).decode("utf-8")
    changed["view_fingerprint"] = fingerprint(
        {key: value for key, value in changed.items() if key not in {"reading", "view_fingerprint"}}
    )
    return changed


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
    assert view["method"] == "stamp"
    assert view["profile"] == STAMP_PROFILE
    assert json.loads(view["reading_json"]) == view["reading"]
    assert verify_stamp_view(view)


@pytest.mark.parametrize("mode", ["STAMP", "CAST", "STPA"])
def test_record_specification_and_mode_are_preserved_without_mutation(mode: str) -> None:
    record, spec = canonical_fixture(mode)
    original = canonical_bytes([record, spec])
    view = _project(record, spec)
    assert canonical_bytes([record, spec]) == original
    assert view["reading"]["canonical_record"] == record
    assert view["reading"]["method_spec"] == spec
    assert view["reading"]["mode"] == mode
    assert _model(view)["options"] == {"mode": mode}
    assert f"option mode={mode}\n" in view["mermaid"]
    assert view["reading"]["source_linked_partial_inventory"] is True
    assert view["reading"]["complete_analysis_established"] is False
    assert view["reading"]["causation_established"] is False
    assert view["reading"]["control_links_inferred"] is False
    assert verify_stamp_view(view)


def test_stpa_five_parts_actual_context_and_belief_have_literal_expected_bindings() -> None:
    view = fixture("stamp_stpa")
    worksheet = _worksheet(view)
    annotation = object_rows(worksheet["control_annotations"])[0]
    assert annotation["source_attachment_link_ids"] == ["owner-a"]
    assert annotation["target_attachment_link_ids"] == ["target"]
    assert annotation["control_action_statement_id"] == "st-act"
    assert annotation["actual_context_statement_ids"] == ["st-ctx"]
    assert annotation["UCAcategory"] == "provided"
    assert annotation["hazard_ids"] == ["H1"]
    node = next(row for row in object_rows(_model(view)["nodes"]) if row["type"] == "unsafe_action")
    attributes = require_object(node["attributes"], context="node attributes")
    assert (
        attributes["context"] == "Supplied actual-context assertions:\n"
        "Supplied actual-context assertion | st-ctx | statements | kind: hypothesis | text: "
        + ACTUAL_CONTEXT
        + " | review_state: reviewed | source_id: src-st-ctx | source screening_state: included"
        ' | Stored provenance: {"author_role_id":"aut","recorded_at":"2026-12-20T00:00:00Z",'
        '"review_state":"reviewed","source_id":"src-st-ctx"}'
    )
    assert CONTROLLER_BELIEF not in str(attributes["context"])
    scenario = _row(worksheet, "scenarios", "S1")
    assert scenario["actual_context_statement_ids"] == ["st-ctx"]
    belief = object_rows(scenario["controller_beliefs"])[0]
    assert belief["controller_id"] == "C1"
    assert belief["statement_ids"] == ["st-bel"]
    assert CONTROLLER_BELIEF in canonical_bytes(belief).decode("utf-8")
    assert object_rows(worksheet["hazards"])[0]["loss_ids"] == ["L1"]
    assert all(
        str(row["meaning"]).startswith("Supplied unsafe_action relationship ")
        for row in object_rows(view["reading"]["relationships"])
        if row["kind"] == "unsafe_action"
    )


def test_actual_context_retains_full_states_without_any_scenario() -> None:
    view = fixture("stamp_context_states")
    node = next(row for row in object_rows(_model(view)["nodes"]) if row["type"] == "unsafe_action")
    attributes = require_object(node["attributes"], context="context attributes")
    assert (
        attributes["context"] == "Supplied actual-context assertions:\n"
        "Supplied actual-context assertion | st-ctx | statements | kind: hypothesis | text: "
        + ACTUAL_CONTEXT
        + " | withdrawn: true | review_state: withdrawn | source_id: src-st-ctx"
        " | source screening_state: excluded | source late: true"
        " | declared contradicts: st-ctx -> st-alt"
        " | related entity: st-alt | statements | kind: reported_account"
        " | text: Another account reports confirmation was present. | withdrawn: true"
        " | review_state: withdrawn | source_id: src-st-alt"
        " | source screening_state: excluded | source late: true"
        ' | Stored provenance: {"author_role_id":"aut","recorded_at":"2026-12-20T00:00:00Z",'
        '"review_state":"withdrawn","source_id":"src-st-ctx"}'
    )
    assert CONTROLLER_BELIEF not in str(attributes["context"])
    assert _worksheet(view)["scenarios"] == []
    assert object_rows(_worksheet(view)["control_annotations"])[0][
        "actual_context_statement_ids"
    ] == ["st-ctx"]
    assert verify_stamp_view(view)


def test_cast_retains_retrospective_contribution_without_invented_category() -> None:
    view = fixture("stamp_cast")
    assert _model(view)["title"] == "CAST retrospective supplied control contributions"
    node = next(row for row in object_rows(_model(view)["nodes"]) if row["type"] == "unsafe_action")
    assert CAST_CONTRIBUTION in str(node["label"])
    assert "Supplied retrospective control contribution" in str(node["label"])
    assert "Supplied prospective unsafe control action" not in str(node["label"])
    assert "UCAcategory" not in require_object(node["attributes"], context="CAST attributes")
    annotation = object_rows(_worksheet(view)["control_annotations"])[0]
    assert annotation["UCAcategory"] is None
    assert annotation["source_attachment_link_ids"] == ["owner-a", "owner-b"]
    owners = [
        row
        for row in object_rows(view["reading"]["relationships"])
        if row["source_link_id"] in {"owner-a", "owner-b"}
    ]
    assert len(owners) == 2
    assert owners[0]["from_id"] == owners[1]["from_id"]
    assert owners[0]["statement_id"] != owners[1]["statement_id"]


def test_cast_attachment_display_alias_preserves_raw_transport_types_and_ids() -> None:
    view = fixture("stamp_cast")
    attachments = [
        row
        for row in object_rows(view["reading"]["relationships"])
        if row["kind"] == "unsafe_action"
    ]
    assert [
        (row["id"], row["from_id"], row["to_id"], row["source_link_id"]) for row in attachments
    ] == [
        ("e3", "n0", "n3", "owner-a"),
        ("e4", "n0", "n3", "owner-b"),
        ("e5", "n3", "n2", "target"),
    ]
    prefixes = {
        "owner-a": "Supplied control-contribution relationship owner-a | ",
        "owner-b": "Supplied control-contribution relationship owner-b | ",
        "target": "Supplied control-contribution relationship target | ",
    }
    for row in attachments:
        assert str(row["meaning"]).startswith(prefixes[str(row["source_link_id"])])
        assert (
            require_object(row["attributes"], context="attachment attributes")["kind"]
            == "unsafe_action"
        )
        edge = _row(_model(view), "edges", str(row["id"]))
        assert edge["label"] == row["meaning"]
        assert edge["attributes"] == row["attributes"]
    assert "Supplied unsafe_action relationship" not in view["mermaid"]
    assert (
        "In CAST mode, raw unsafe_action node and edge kinds are transport identifiers, "
        "displayed as supplied retrospective control contributions and supplied control-contribution "
        "relationships; these aliases preserve the raw kinds and IDs and do not assign blame."
    ) in view["limitations"]
    assert verify_stamp_view(view)


def test_partial_inventory_does_not_invent_controls_feedback_or_uca() -> None:
    view = fixture("stamp_structure")
    assert [row["type"] for row in object_rows(_model(view)["nodes"])] == ["controller", "process"]
    assert _model(view)["edges"] == []
    assert view["reading"]["relationships"] == []
    assert _worksheet(view)["control_annotations"] == []
    assert view["reading"]["feedback_presence_inferred"] is False


def test_execution_failure_scenario_survives_without_any_uca_occurrence() -> None:
    record, spec = canonical_fixture("STPA")
    spec["nodes"] = [row for row in object_rows(spec["nodes"]) if row["kind"] != "unsafe_action"]
    spec["links"] = [row for row in object_rows(spec["links"]) if row["kind"] != "unsafe_action"]
    spec["scenarios"] = [_row(spec, "scenarios", "S2")]
    view = _project(record, spec)
    scenario = object_rows(_worksheet(view)["scenarios"])[0]
    assert EXECUTION_SCENARIO in str(scenario["display_label"])
    assert scenario["unsafe_action_ids"] == []
    assert scenario["control_link_ids"] == ["control"]
    assert scenario["hazard_ids"] == ["H1"]
    assert _worksheet(view)["control_annotations"] == []
    assert all(row["type"] != "unsafe_action" for row in object_rows(_model(view)["nodes"]))
    assert all(
        row["kind"] != "unsafe_action" for row in object_rows(view["reading"]["relationships"])
    )


def test_absent_feedback_is_explicit_and_omission_does_not_become_absent() -> None:
    record, spec = canonical_fixture("STPA")
    view = _project(record, spec)
    feedback = next(
        row for row in object_rows(view["reading"]["relationships"]) if row["kind"] == "feedback"
    )
    assert feedback["status"] == "absent"
    assert (
        require_object(feedback["attributes"], context="feedback attributes")["status"] == "absent"
    )
    spec["links"] = [row for row in object_rows(spec["links"]) if row["id"] != "feedback"]
    omitted = _project(record, spec)
    assert all(
        row["kind"] != "feedback" for row in object_rows(omitted["reading"]["relationships"])
    )
    assert omitted["reading"]["feedback_presence_inferred"] is False


def test_withdrawn_counteraccount_is_complete_in_labels_and_reading() -> None:
    view = fixture("stamp_stpa")
    label = next(
        str(row["display_label"])
        for row in object_rows(view["reading"]["bindings"])
        if row["declaration_id"] == "U1"
    )
    for marker in (
        "Another account reports confirmation was present.",
        "kind: reported_account",
        "review_state: withdrawn",
        "withdrawn: true",
        "source screening_state: excluded",
        "source late: true",
        "Selected counterevidence",
    ):
        assert marker in label
    original = require_object(view["reading"]["canonical_record"], context="canonical record")
    assert _statement(original, "st-alt")["withdrawn"] is True


def test_existing_actions_reviews_and_decisions_do_not_create_approval_or_protection() -> None:
    view = fixture("stamp_stpa")
    worksheet = _worksheet(view)
    action = require_object(object_rows(worksheet["actions"])[0]["record"], context="action")
    assert action["action_id"] == "action-1"
    assert action["status"] == "implemented"
    assert action["effectiveness_state"] == "ineffective"
    assert action["residual_risk"] == ""
    assert action["implementation_evidence_ids"] == ["ev-impl"]
    review = require_object(object_rows(worksheet["reviews"])[0]["record"], context="review")
    assert review["status"] == "complete"
    assert worksheet["decisions"] == []
    assert view["reading"]["method_approval_inferred"] is False
    assert view["reading"]["action_mutation_performed"] is False
    assert all(
        row["canonical_id"] != "action-1" for row in object_rows(view["reading"]["bindings"])
    )

    record, spec = canonical_fixture("STAMP")
    spec["decision_statement_ids"] = ["st-dec"]
    selected = _project(record, spec)
    decision = require_object(
        object_rows(_worksheet(selected)["decisions"])[0]["record"], context="decision"
    )
    assert decision["kind"] == "decision"
    assert selected["reading"]["method_approval_inferred"] is False


@pytest.mark.parametrize(
    ("category", "action"),
    [
        ("not_provided", "Provide the required stop command."),
        ("provided", "Release the synthetic transfer."),
        ("timing_order", "Issue the release command after confirmation."),
        ("duration", "Maintain continuous controlled flow until the end condition."),
    ],
)
def test_all_four_supplied_uca_categories_keep_their_explicit_action(
    category: str, action: str
) -> None:
    record, spec = canonical_fixture("STPA")
    _row(spec, "nodes", "U1")["UCAcategory"] = category
    _set_text(record, "st-act", action)
    view = _project(record, spec)
    node = next(row for row in object_rows(_model(view)["nodes"]) if row["type"] == "unsafe_action")
    assert require_object(node["attributes"], context="UCA attributes")["UCAcategory"] == category
    assert action in str(node["label"])


@pytest.mark.parametrize(
    "field",
    ["control_action_statement_id", "actual_context_statement_ids", "hazard_ids", "UCAcategory"],
)
def test_stpa_missing_required_content_is_not_filled_from_belief_or_scenario(field: str) -> None:
    record, spec = canonical_fixture("STPA")
    node = _row(spec, "nodes", "U1")
    if field == "UCAcategory":
        del node[field]
    else:
        node[field] = None if field == "control_action_statement_id" else []
    with pytest.raises(
        ValueError,
        match="STPA annotation requires supplied action, actual context, category and hazard linkage",
    ):
        _project(record, spec)


def test_stamp_and_cast_can_keep_explicitly_unselected_annotation_content() -> None:
    record, spec = canonical_fixture("CAST")
    node = _row(spec, "nodes", "U1")
    node["control_action_statement_id"] = None
    node["actual_context_statement_ids"] = []
    node["hazard_ids"] = []
    view = _project(record, spec)
    rendered = next(
        row for row in object_rows(_model(view)["nodes"]) if row["type"] == "unsafe_action"
    )
    assert "context" not in require_object(rendered["attributes"], context="attributes")
    assert "Control action statement not selected" in str(rendered["label"])
    assert verify_stamp_view(view)


@pytest.mark.parametrize(
    ("section", "identity", "field", "bad", "message"),
    [
        ("nodes", "U1", "control_action_statement_id", "aut", "wrong-type canonical statements"),
        ("nodes", "U1", "actual_context_statement_ids", ["aut"], "wrong-type canonical statements"),
        ("nodes", "U1", "hazard_ids", ["L1"], "wrong-role node hazard reference"),
        ("nodes", "U1", "UCAcategory", "invented", "unsupported supplied UCA category"),
        (
            "nodes",
            "C1",
            "responsibility_statement_ids",
            ["action-1"],
            "wrong-type canonical statements",
        ),
        ("nodes", "C1", "kind", "invented", "unsupported STAMP node kind"),
        ("links", "control", "from_id", "missing", "unknown link start"),
        ("links", "control", "kind", "invented", "unsupported supplied STAMP link kind or status"),
        (
            "links",
            "control",
            "status",
            "invented",
            "unsupported supplied STAMP link kind or status",
        ),
        ("scenarios", "S2", "control_link_ids", ["feedback"], "wrong-role scenario control link"),
        ("scenarios", "S1", "unsafe_action_ids", ["C1"], "wrong-role scenario control annotation"),
        ("hazards", "H1", "loss_ids", ["H1"], "wrong-role hazard loss reference"),
        ("losses", "L1", "statement_id", "aut", "wrong-type canonical statements"),
        ("losses", "L1", "author_role_id", "st-los", "wrong-type canonical roles"),
        (
            "losses",
            "L1",
            "counterevidence_statement_ids",
            ["own"],
            "wrong-type canonical statements",
        ),
    ],
)
def test_typed_worksheet_references_fail_closed(
    section: str, identity: str, field: str, bad: object, message: str
) -> None:
    record, spec = canonical_fixture("STPA")
    _row(spec, section, identity)[field] = bad
    with pytest.raises(ValueError, match=message):
        _project(record, spec)


@pytest.mark.parametrize(
    ("field", "bad", "message"),
    [
        ("schema_version", "stamp-2", "unsupported STAMP worksheet version"),
        ("mode", "OTHER", "unsupported STAMP analytical mode"),
        ("scope_statement_id", "aut", "wrong-type canonical statements"),
        ("review_ids", ["action-1"], "wrong-type canonical reviews"),
        ("action_ids", ["review-1"], "wrong-type canonical actions"),
        ("decision_statement_ids", ["st-alt"], "canonical kind=decision"),
        ("nodes", {}, "control node must be a bounded array"),
    ],
)
def test_invalid_top_level_content_is_rejected(field: str, bad: object, message: str) -> None:
    record, spec = canonical_fixture("STPA")
    spec[field] = bad
    with pytest.raises(ValueError, match=message):
        _project(record, spec)


@pytest.mark.parametrize("section", ["losses", "hazards", "nodes", "links", "scenarios"])
def test_duplicate_method_occurrence_is_rejected(section: str) -> None:
    record, spec = canonical_fixture("STPA")
    rows = object_rows(spec[section])
    spec[section] = [*rows, deepcopy(rows[0])]
    with pytest.raises(ValueError, match="duplicate"):
        _project(record, spec)


def test_beliefs_have_typed_controller_groups_and_do_not_supply_actual_context() -> None:
    record, spec = canonical_fixture("STPA")
    scenario = _row(spec, "scenarios", "S1")
    scenario["controller_beliefs"] = [{"controller_id": "P1", "statement_ids": ["st-bel"]}]
    with pytest.raises(ValueError, match="unknown belief controller"):
        _project(record, spec)
    scenario["controller_beliefs"] = [
        {"controller_id": "C1", "statement_ids": ["st-bel"]},
        {"controller_id": "C1", "statement_ids": ["st-alt"]},
    ]
    with pytest.raises(ValueError, match="duplicate controller belief group"):
        _project(record, spec)


def test_unknown_fields_and_uca_attributes_on_other_roles_are_rejected() -> None:
    record, spec = canonical_fixture("STPA")
    spec["inferred_approval"] = True
    with pytest.raises(ValueError, match="STAMP worksheet fields"):
        _project(record, spec)
    del spec["inferred_approval"]
    _row(spec, "nodes", "C1")["UCAcategory"] = "provided"
    with pytest.raises(ValueError, match="control node fields"):
        _project(record, spec)


def test_empty_selections_remain_explicit_without_proving_absence() -> None:
    record, spec = canonical_fixture("STAMP")
    spec["losses"] = []
    spec["hazards"] = []
    spec["review_ids"] = []
    spec["action_ids"] = []
    _row(spec, "nodes", "C1")["responsibility_statement_ids"] = []
    view = _project(record, spec)
    assert _worksheet(view)["losses"] == []
    assert _worksheet(view)["hazards"] == []
    assert _worksheet(view)["actions"] == []
    missing = require_object(view["reading"]["missing_selections"], context="missing selections")
    assert missing["responsibility_controller_ids"] == ["C1"]
    assert missing["review_ids"] is True
    assert missing["decision_statement_ids"] is True
    assert "Missing selections do not establish absence" in str(_model(view)["description"])


def test_python_projection_replay_does_not_claim_specialist_graph_validation() -> None:
    record, spec = canonical_fixture("STPA")
    # These remain bound literal references. Public analyseStamp must reject this
    # process-as-controller attachment; Python must not duplicate that validator.
    _row(spec, "links", "owner-a")["from_id"] = "P1"
    view = _project(record, spec)
    assert verify_stamp_view(view)
    assert view["reading"]["specialist_structural_validation_performed"] is False
    assert "analyseStamp" in str(view["reading"]["specialist_structural_validation_required"])


@pytest.mark.parametrize("target", ["worksheet", "render_model", "source", "mode", "method"])
def test_rehashed_view_tampering_cannot_replace_canonical_replay(target: str) -> None:
    view = deepcopy(fixture("stamp_stpa"))
    if target == "worksheet":
        _row(_worksheet(view), "hazards", "H1")["loss_ids"] = []
    elif target == "render_model":
        object_rows(_model(view)["nodes"])[0]["label"] = "Substituted controller"
    elif target == "source":
        view["mermaid"] = view["mermaid"].replace("option mode=STPA", "option mode=CAST")
    elif target == "mode":
        view["reading"]["mode"] = "CAST"
    else:
        view["method"] = "cast"
    assert not verify_stamp_view(_rehashed(view))


def test_self_consistent_replacement_drawing_is_not_canonical_admission_proof() -> None:
    view = deepcopy(fixture("stamp_structure"))
    node = object_rows(_model(view)["nodes"])[0]
    original = node["label"]
    assert isinstance(original, str)
    replacement = original.replace(
        "Synthetic release controller.", "Substituted synthetic controller."
    )
    node["label"] = replacement
    object_rows(view["reading"]["bindings"])[0]["display_label"] = replacement
    view["mermaid"] = view["mermaid"].replace(
        json.dumps(original, ensure_ascii=False), json.dumps(replacement, ensure_ascii=False)
    )
    assert view["mermaid"] != fixture("stamp_structure")["mermaid"]
    assert not verify_stamp_view(_rehashed(view))


@pytest.mark.parametrize("kind", ["nodes", "edges"])
def test_exact_extension_element_limits_have_valid_positive_controls(kind: str) -> None:
    record, spec = canonical_fixture("STAMP")
    if kind == "nodes":
        template = deepcopy(_row(spec, "nodes", "C1"))
        template["responsibility_statement_ids"] = []
        original = object_rows(spec["nodes"])
        spec["nodes"] = [*original, *[{**template, "id": f"extra-{index}"} for index in range(126)]]
        accepted = _project(record, spec)
        assert len(object_rows(_model(accepted)["nodes"])) == 128
        spec["nodes"] = [*object_rows(spec["nodes"]), {**template, "id": "extra-126"}]
        message = "control node must be a bounded array"
    else:
        _, populated = canonical_fixture("STPA")
        template = deepcopy(_row(populated, "links", "control"))
        spec["links"] = [{**template, "id": f"link-{index}"} for index in range(256)]
        accepted = _project(record, spec)
        assert len(object_rows(_model(accepted)["edges"])) == 256
        spec["links"] = [*object_rows(spec["links"]), {**template, "id": "link-256"}]
        message = "control link must be a bounded array"
    with pytest.raises(ValueError, match=message):
        _project(record, spec)


def test_utf16_label_boundary_accepts_complete_label_then_rejects_one_extra_unit() -> None:
    record, spec = canonical_fixture("STAMP")
    _row(spec, "nodes", "C1")["responsibility_statement_ids"] = []
    baseline = _project(record, spec)
    label = str(object_rows(baseline["reading"]["bindings"])[0]["display_label"])
    original = str(_statement(record, "st-ctl")["text"])
    assert label.count(original) == 1
    remaining = 2000 - len(label.encode("utf-16-le")) // 2
    padded = original + "🧪" * (remaining // 2) + "x" * (remaining % 2)
    _set_text(record, "st-ctl", padded)
    accepted = _project(record, spec)
    complete = str(object_rows(accepted["reading"]["bindings"])[0]["display_label"])
    assert padded in complete
    assert len(complete.encode("utf-16-le")) // 2 == 2000
    _set_text(record, "st-ctl", padded + "x")
    with pytest.raises(ValueError, match="complete STAMP extension label exceeds"):
        _project(record, spec)


def test_quoted_token_budget_is_distinct_from_decoded_label_budget() -> None:
    record, spec = canonical_fixture("STAMP")
    _row(spec, "nodes", "C1")["responsibility_statement_ids"] = []
    baseline = _project(record, spec)
    label = str(object_rows(baseline["reading"]["bindings"])[0]["display_label"])
    original = str(_statement(record, "st-ctl")["text"])
    remaining = 2000 - len(label.encode("utf-16-le")) // 2
    replacement = original + "#" * remaining
    expected_label = label.replace(original, replacement)
    assert len(expected_label.encode("utf-16-le")) // 2 == 2000
    quoted = json.dumps(expected_label, ensure_ascii=False).replace("#", "\\u0023")
    assert len(quoted.encode("utf-16-le")) // 2 > 8000
    _set_text(record, "st-ctl", replacement)
    with pytest.raises(ValueError, match="complete STAMP extension label exceeds"):
        _project(record, spec)


def test_invalid_canonical_admission_and_wrong_fingerprints_cannot_project() -> None:
    record, spec = canonical_fixture("STAMP")
    with pytest.raises(ValueError, match="record fingerprint mismatch"):
        project_stamp(record, spec, expected_fingerprint="sha256:" + "0" * 64)
    with pytest.raises(ValueError, match="only generated_synthetic"):
        project_stamp(record, spec, expected_fingerprint=fingerprint(record), data_class="real")
    record["privacy_mode"] = "external"
    with pytest.raises(ValueError, match="fully_local"):
        _project(record, spec)
    assert not verify_stamp_view(None)
    assert not verify_stamp_view({"method": "stamp", "profile": STAMP_PROFILE})
    cyclic: JsonObject = {}
    cyclic["reading"] = cyclic
    assert not verify_stamp_view(cyclic)


def test_fixture_factory_rejects_unknown_names() -> None:
    with pytest.raises(ValueError, match="unknown STAMP fixture"):
        fixture("unregistered")
