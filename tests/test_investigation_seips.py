"""Version, attribution, partial-order and replay regressions for SEIPS."""

from __future__ import annotations

import json
from collections.abc import Callable
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest

from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_seips import (
    PROFILE_2006,
    PROFILE_2013,
    PROFILE_2020,
    project_seips,
    verify_seips_view,
)
from tools.json_shapes import JsonObject, is_array, object_rows, require_object

Fixture = tuple[JsonObject, JsonObject, JsonObject | None]
FixtureFactory = Callable[[], Fixture]


def _claim(author: str = "rva", basis: list[str] | None = None) -> JsonObject:
    return {"author_role_id": author, "basis_statement_ids": basis or []}


def _statement(
    source: JsonObject, identity: str, content: str, kind: str = "reported_account"
) -> None:
    digest = "sha256:" + sha256(content.encode("utf-8")).hexdigest()
    source["sources"] = [
        *object_rows(source["sources"]),
        {
            "source_id": "src-" + identity,
            "source_type": "account",
            "title": "Original synthetic " + identity,
            "fingerprint": digest,
            "acquired_at": "2026-12-20T00:00:00Z",
            "authority": "generated fixture only",
            "screening_state": "included",
        },
    ]
    source["evidence"] = [
        *object_rows(source["evidence"]),
        {
            "evidence_id": "ev-" + identity,
            "source_id": "src-" + identity,
            "content": content,
            "fingerprint": digest,
            "custody_state": "verified",
            "redacted": False,
        },
    ]
    source["statements"] = [
        *object_rows(source["statements"]),
        {
            "statement_id": identity,
            "kind": kind,
            "text": content,
            "provenance": {
                "source_id": "src-" + identity,
                "author_role_id": "rva",
                "recorded_at": "2026-12-20T00:10:00Z",
                "review_state": "reviewed",
                "reviewer_role_id": "rvb",
                "reviewed_at": "2026-12-20T00:15:00Z",
            },
        },
    ]


def _record() -> JsonObject:
    source = require_object(
        json.loads((Path(__file__).parent / "fixtures/accimap/record.json").read_text("utf-8")),
        context="synthetic record",
    )
    source.update(case_id="case-seips-synthetic-01", authority="original generated SEIPS fixture")
    origin = require_object(source["system_of_record"], context="origin")
    origin.update(external_case_id="synthetic-seips-01", reconciled_at="2026-12-20T00:00:00Z")
    for collection in (
        "sources",
        "artefacts",
        "evidence",
        "statements",
        "relationships",
        "factors",
        "events",
        "actions",
        "reviews",
        "outcomes",
        "referrals",
    ):
        source[collection] = []
    source["roles"] = [
        {"role_id": "rva", "role_type": "synthetic author", "authority": "fixture only"},
        {"role_id": "rvb", "role_type": "synthetic reviewer", "authority": "fixture only"},
        {"role_id": "pat", "role_type": "synthetic [Patient A]", "authority": "fixture only"},
        {"role_id": "stf", "role_type": "synthetic [Clinician A]", "authority": "fixture only"},
    ]
    for identity, content, kind in (
        ("wsh", "Synthetic work system at [Home A].", "reported_account"),
        ("wss", "Synthetic work system at [Facility Z].", "reported_account"),
        ("tsk", "Synthetic message review task.", "reported_account"),
        ("tol", "Synthetic queue availability is uncertain.", "hypothesis"),
        ("ctr", "Another synthetic account describes an available queue.", "reported_account"),
        ("org", "Synthetic review-work allocation.", "reported_account"),
        ("int", "Synthetic shared room layout.", "reported_account"),
        ("ext", "Synthetic regional allocation rule.", "reported_account"),
        ("prc", "Synthetic message-review process.", "reported_account"),
        ("out", "Synthetic outcome remains adverse.", "observed_fact"),
        ("wfo", "Synthetic workforce workload increased.", "reported_account"),
        ("ctx", "Synthetic cross-service coordination arrangement.", "reported_account"),
        (
            "per",
            "Synthetic [Patient A] describes between-encounter message work.",
            "reported_account",
        ),
        ("jnt", "The supplied joint configuration is unconfirmed.", "hypothesis"),
        ("rec", "Test a synthetic fallback.", "recommendation"),
    ):
        _statement(source, identity, content, kind)
    statements = {row["statement_id"]: row for row in object_rows(source["statements"])}
    statements["tol"].update(withdrawn=True, uncertainty="Alternative account unresolved.")
    next(row for row in object_rows(source["evidence"]) if row["evidence_id"] == "ev-ctr")[
        "custody_state"
    ] = "withdrawn"
    next(row for row in object_rows(source["sources"]) if row["source_id"] == "src-ctr").update(
        screening_state="excluded", late=True
    )
    source["relationships"] = [
        {
            "from_id": "ev-ctr",
            "relation": "contradicts",
            "to_id": "tol",
            "rationale": "Two original synthetic accounts disagree.",
        }
    ]
    source["factors"] = [
        {
            "factor_id": identity,
            "kind": "system_condition",
            "statement_id": statement,
            "status": "candidate",
        }
        for identity, statement in (
            ("ftk", "tsk"),
            ("ftl", "tol"),
            ("for", "org"),
            ("fin", "int"),
            ("fex", "ext"),
        )
    ]
    source["actions"] = [
        {
            "action_id": "act",
            "recommendation_id": "rec",
            "owner_role_id": "stf",
            "status": "implemented",
            "effectiveness_state": "ineffective",
            "implementation_evidence_ids": ["ev-out"],
            "residual_risk": "Adverse simulated outcome remains; no effect inferred.",
        }
    ]
    return source


def _snapshot(identity: str, system: str = "wsh", view: str = "as_done") -> JsonObject:
    return {"id": identity, "work_system_statement_id": system, "view": view, **_claim()}


def _placement(identity: str, snapshot: str, kind: str, canonical: str) -> JsonObject:
    return {
        "id": identity,
        "snapshot_id": snapshot,
        "kind": kind,
        "canonical_id": canonical,
        **_claim(),
    }


def _relation(identity: str, kind: str, start: str, end: str) -> JsonObject:
    return {"id": identity, "kind": kind, "from_id": start, "to_id": end, **_claim()}


def fixture_2006() -> Fixture:
    """Compact original values exercise full labels through the existing extension."""
    spec: JsonObject = {
        "schema_version": "seips-1",
        "profile": PROFILE_2006,
        "snapshots": [
            {
                **_snapshot("done"),
                "uncertainty": (
                    'Original synthetic notes; style observations; "quoted account" remains uncertain. '
                    "Literal markers #65; and #amp; retained."
                ),
            }
        ],
        "placements": [
            _placement("person", "done", "person", "pat"),
            _placement("task", "done", "task", "ftk"),
            _placement("tool", "done", "tool", "ftl"),
            _placement("process", "done", "process", "prc"),
            _placement("outcome", "done", "outcome", "out"),
        ],
        "relations": [
            _relation("interaction", "interaction", "person", "tool"),
            _relation("work", "process", "task", "process"),
            _relation("result", "outcome", "process", "outcome"),
            _relation("feedback", "feedback", "outcome", "tool"),
        ],
        "engagement": [],
        "adaptations": [],
        "journey": None,
    }
    return _record(), spec, None


def fixture_2_0() -> Fixture:
    source, spec, _ = fixture_2006()
    spec["profile"] = PROFILE_2013
    spec["snapshots"] = [*object_rows(spec["snapshots"]), _snapshot("plan", view="as_imagined")]
    spec["placements"] = [
        *object_rows(spec["placements"]),
        _placement("staff", "done", "person", "stf"),
        _placement("organisation", "done", "organisation", "for"),
        _placement("internal", "done", "internal_environment", "fin"),
        _placement("external", "done", "external_environment", "fex"),
        _placement("workforce", "done", "outcome", "wfo"),
        _placement("tool-plan", "plan", "tool", "ftl"),
        _placement("process-plan", "plan", "process", "prc"),
    ]
    spec["relations"] = [
        *object_rows(spec["relations"]),
        {
            "id": "joint",
            "kind": "joint_interaction",
            "participant_ids": ["person", "task", "tool"],
            "process_id": "process",
            **_claim(basis=["jnt"]),
            "uncertainty": "No pairwise or causal conclusion.",
        },
        _relation("compare", "comparison", "tool", "tool-plan"),
    ]
    spec["engagement"] = [
        {
            "process_id": "process",
            "work_type": "collaborative",
            "agent_role_ids": ["pat", "stf"],
            "co_agent_role_ids": [],
            **_claim(basis=["per"]),
        },
        {
            "process_id": "process",
            "work_type": "professional",
            "agent_role_ids": ["stf"],
            "co_agent_role_ids": ["pat"],
            **_claim("rvb", ["prc"]),
            "uncertainty": "The attributed accounts differ.",
        },
    ]
    spec["adaptations"] = [
        {
            "relation_id": "feedback",
            "adaptation": "planned",
            "action_id": "act",
            **_claim(basis=["rec"]),
        },
        {"relation_id": "feedback", "adaptation": "unplanned", "action_id": None, **_claim("rvb")},
    ]
    return source, spec, None


def _span(case_id: str, content: str, excerpt: str, version: int = 1) -> JsonObject:
    start = len(content[: content.index(excerpt)].encode("utf-8"))
    return {
        "case_id": case_id,
        "source_id": "d2-source",
        "source_version": version,
        "source_sha256": "sha256:" + sha256(content.encode("utf-8")).hexdigest(),
        "coordinate_system": "utf8-byte",
        "start_byte": start,
        "end_byte": start + len(excerpt.encode("utf-8")),
        "text": excerpt,
    }


def _d2_case(case_id: str) -> JsonObject:
    content = (
        "Original synthetic SEIPS journey.\n"
        "[Patient A] drafts a synthetic message.\n"
        "A synthetic service checks the message.\n"
        "[Patient A] revisits the shared plan.\n"
        "Home occurrence 2026-12-20T00:00:00Z.\n"
        "Service occurrence 2026-12-20T00:05:00Z.\n"
        "Return occurrence unknown.\n"
        "Return recorded 2026-12-20T00:10:00Z.\n"
        "Available to staff 2026-12-20T00:12:00Z.\n"
        "Available to patient 2026-12-20T00:14:00Z.\n"
        "A synthetic account places service before home.\n"
    )
    events: list[JsonObject] = [
        {"id": identity, "evidence": _span(case_id, content, excerpt)}
        for identity, excerpt in (
            ("d2-home", "[Patient A] drafts a synthetic message."),
            ("d2-service", "A synthetic service checks the message."),
            ("d2-return", "[Patient A] revisits the shared plan."),
        )
    ]
    clocks: list[JsonObject] = [
        {
            "id": identity,
            "event_id": event_id,
            "kind": kind,
            "recipient_id": recipient,
            "evidence": _span(case_id, content, expression),
        }
        for identity, event_id, kind, recipient, expression in (
            ("clk-home", "d2-home", "event", None, "2026-12-20T00:00:00Z"),
            ("clk-service", "d2-service", "event", None, "2026-12-20T00:05:00Z"),
            ("clk-record", "d2-return", "recording", None, "2026-12-20T00:10:00Z"),
            ("clk-staff", "d2-return", "availability", "recipient-staff", "2026-12-20T00:12:00Z"),
            (
                "clk-patient",
                "d2-return",
                "availability",
                "recipient-patient",
                "2026-12-20T00:14:00Z",
            ),
        )
    ]
    return {
        "case_id": case_id,
        "permitted_view": "synthetic-d2-timeline-only",
        "sources": [
            {
                "id": "d2-source",
                "version": 1,
                "case_id": case_id,
                "state": "present",
                "content": content,
                "fingerprint": "sha256:" + sha256(content.encode("utf-8")).hexdigest(),
            }
        ],
        "recipients": ["recipient-staff", "recipient-patient"],
        "events": events,
        "clocks": clocks,
        "relations": [],
        "amendments": [],
    }


def fixture_3_0() -> Fixture:
    source = _record()
    snapshots = [_snapshot("home-before"), _snapshot("service", "wss"), _snapshot("home-after")]
    contexts: list[JsonObject] = [
        {
            "id": "context-" + identity,
            "snapshot_id": identity,
            "kind": "socio_organisational",
            "statement_id": "ctx",
            **_claim(),
        }
        for identity in ("home-before", "service", "home-after")
    ]
    contexts.extend(
        {
            "id": "external-" + identity,
            "snapshot_id": identity,
            "kind": "external_environment",
            "statement_id": "ext",
            **_claim(),
        }
        for identity in ("home-before", "service")
    )
    spec: JsonObject = {
        "schema_version": "seips-1",
        "profile": PROFILE_2020,
        "snapshots": snapshots,
        "placements": [
            _placement("person-home", "home-before", "person", "pat"),
            _placement("task-home", "home-before", "task", "ftk"),
            _placement("internal-home", "home-before", "internal_environment", "fin"),
            _placement("person-service", "service", "person", "pat"),
            _placement("staff-service", "service", "person", "stf"),
            _placement("tool-service", "service", "tool", "ftl"),
            _placement("organisation-service", "service", "organisation", "for"),
            _placement("process-service", "service", "process", "prc"),
            _placement("outcome-service", "service", "outcome", "out"),
            _placement("workforce-service", "service", "outcome", "wfo"),
            _placement("person-return", "home-after", "person", "pat"),
        ],
        "relations": [
            _relation("interaction", "interaction", "person-service", "tool-service"),
            _relation("work", "process", "person-service", "process-service"),
            _relation("result", "outcome", "process-service", "outcome-service"),
            _relation("feedback", "feedback", "outcome-service", "context-service"),
        ],
        "engagement": [
            {
                "process_id": "process-service",
                "work_type": "collaborative",
                "agent_role_ids": ["pat", "stf"],
                "co_agent_role_ids": [],
                **_claim(basis=["per"]),
            }
        ],
        "adaptations": [
            {
                "relation_id": "feedback",
                "adaptation": "planned",
                "action_id": "act",
                **_claim(basis=["rec"]),
            }
        ],
        "journey": {
            "focus_role_ids": ["pat"],
            "perspective_statement_ids": ["per"],
            "snapshot_contexts": contexts,
            "steps": [
                {"id": "first", "snapshot_id": "home-before", "timeline_event_id": "d2-home"},
                {"id": "middle", "snapshot_id": "service", "timeline_event_id": "d2-service"},
                {"id": "last", "snapshot_id": "home-after", "timeline_event_id": "d2-return"},
            ],
            "interfaces": [
                {
                    "id": "send",
                    "from_step_id": "first",
                    "to_step_id": "middle",
                    **_claim(basis=["per"]),
                },
                {"id": "return", "from_step_id": "middle", "to_step_id": "last", **_claim()},
            ],
            **_claim(basis=["per"]),
        },
    }
    return source, spec, _d2_case(str(source["case_id"]))


def _project(fixture: Fixture, presentation: str = "flowchart") -> JsonObject:
    source, spec, case = fixture
    return dict(
        project_seips(
            source,
            spec,
            expected_fingerprint=fingerprint(source),
            timeline_case=case,
            presentation=presentation,
        )
    )


def _reading(view: JsonObject) -> JsonObject:
    return require_object(view["reading"], context="reading")


def _labels(view: JsonObject) -> str:
    return "\n".join(str(row["display_label"]) for row in object_rows(_reading(view)["bindings"]))


@pytest.mark.parametrize("case_id", ["asserted-transitive-closure", "equal-reported-second"])
def test_direct_edges_do_not_replace_independent_d2_pair_results(case_id: str) -> None:
    corpus = require_object(
        json.loads(
            (Path(__file__).parent / "fixtures/faw09_independent/d2_oracle.json").read_text()
        ),
        context="independent D2 oracle",
    )
    oracle = next(row for row in object_rows(corpus["cases"]) if row["id"] == case_id)
    case = deepcopy(require_object(oracle["input"], context="oracle input"))
    expected = require_object(oracle["expected"], context="oracle expectations")
    source = _record()
    source["case_id"] = case["case_id"]
    event_ids = [str(row["id"]) for row in object_rows(case["events"])]
    spec: JsonObject = {
        "schema_version": "seips-1",
        "profile": PROFILE_2020,
        "snapshots": [_snapshot("snapshot-" + identity) for identity in event_ids],
        "placements": [],
        "relations": [],
        "engagement": [],
        "adaptations": [],
        "journey": {
            "focus_role_ids": ["pat"],
            "perspective_statement_ids": [],
            "snapshot_contexts": [],
            "steps": [
                {
                    "id": "step-" + identity,
                    "snapshot_id": "snapshot-" + identity,
                    "timeline_event_id": identity,
                }
                for identity in event_ids
            ],
            "interfaces": [],
            **_claim(),
        },
    }
    view = _project((source, spec, case))
    assert verify_seips_view(view)
    timeline = require_object(_reading(view)["timeline"], context="retained D2 timeline")
    assert timeline["pairs"] == expected["pairs"]
    direct = {
        (row["before_event_id"], row["after_event_id"]) for row in object_rows(timeline["edges"])
    }
    if case_id == "asserted-transitive-closure":
        assert direct == {("A", "B"), ("B", "C")}
        pair = next(
            row
            for row in object_rows(timeline["pairs"])
            if row["left_event_id"] == "A" and row["right_event_id"] == "C"
        )
        assert pair["order"] == "before"
        assert pair["basis"] == ["transitive"]
    else:
        assert direct == set()
        assert object_rows(timeline["pairs"])[0]["order"] == "same_reported_time"
    assert "Absence of a temporal edge leaves order undetermined" not in _labels(view)
    assert "Direct edges do not enumerate every D2 pair result" in _labels(view)


def _rehash(view: JsonObject) -> JsonObject:
    view["reading_json"] = canonical_bytes(view["reading"]).decode("utf-8")
    view["view_fingerprint"] = fingerprint(
        {key: value for key, value in view.items() if key not in {"reading", "view_fingerprint"}}
    )
    return view


def test_2006_extension_uses_complete_existing_json_grammar_and_partial_inventory() -> None:
    fixture = fixture_2006()
    before = deepcopy(fixture)
    view = _project(fixture, "seips_beta")
    assert fixture == before
    assert view == _project(fixture, "seips_beta")
    assert verify_seips_view(view)
    reading = _reading(view)
    assert reading["canonical_record"] == fixture[0]
    assert reading["method_spec"] == fixture[1]
    assert view["profile"] == PROFILE_2006
    assert str(view["mermaid"]).startswith("seips-beta\n")
    assert "option mode=as_done\n" in str(view["mermaid"])
    bindings = object_rows(reading["bindings"])
    assert len(bindings) == 5
    assert {row["kind"] for row in bindings} == {"placement"}
    for row in bindings:
        line = next(
            line
            for line in str(view["mermaid"]).splitlines()
            if line.startswith("node " + str(row["id"]) + " ")
        )
        # The decoded JSON value is the contract; standard Unicode escapes are valid.
        decoded, _end = json.JSONDecoder().raw_decode(line.split(" ", 3)[3])
        assert decoded == row["display_label"]
        assert "Snapshot done; declared as_done" in str(row["display_label"])
        assert "Components not described: organisation, environment" in str(row["display_label"])
    for marker in (
        "withdrawn: true",
        "custody_state: withdrawn",
        "screening_state: excluded",
        "source late: true",
        "declared contradicts",
        "kind: hypothesis",
        "review_state: reviewed",
        "no supplied basis; unsupported declaration",
    ):
        assert marker in _labels(view)
    assert reading["missing_engagement_process_ids"] == []
    assert reading["findings_promoted"] is False
    assert reading["causal_effect_estimated"] is False


def test_2006_comparison_keeps_shared_canonical_identity_in_two_explicit_views() -> None:
    source, spec, case = fixture_2006()
    spec["snapshots"] = [*object_rows(spec["snapshots"]), _snapshot("plan", view="as_imagined")]
    spec["placements"] = [
        *object_rows(spec["placements"]),
        _placement("tool-plan", "plan", "tool", "ftl"),
    ]
    spec["relations"] = [
        *object_rows(spec["relations"]),
        _relation("compare", "comparison", "tool", "tool-plan"),
    ]
    view = _project((source, spec, case), "seips_beta")
    assert "option mode=comparison\n" in str(view["mermaid"])
    reading = _reading(view)
    repeated = [row for row in object_rows(reading["bindings"]) if row["canonical_id"] == "ftl"]
    assert len(repeated) == 2
    assert len({row["id"] for row in repeated}) == 2
    assert reading["placement_count"] == 6
    assert reading["unique_canonical_entity_count"] == 5


def test_two_point_zero_preserves_joint_claim_engagement_disagreement_and_effectiveness() -> None:
    fixture = fixture_2_0()
    before = deepcopy(fixture)
    view = _project(fixture)
    assert fixture == before
    assert verify_seips_view(view)
    reading = _reading(view)
    assert view["profile"] == PROFILE_2013
    bindings = object_rows(reading["bindings"])
    assert {row["component_kind"] for row in bindings if row["snapshot_id"] == "done"} >= {
        "person",
        "task",
        "tool",
        "organisation",
        "internal_environment",
        "external_environment",
    }
    assert len([row for row in bindings if row["kind"] == "joint_interaction"]) == 1
    relationships = object_rows(reading["relationships"])
    members = [row for row in relationships if row["kind"] == "joint_member"]
    assert len(members) == 3
    assert len({row["to_id"] for row in members}) == 1
    assert all(row["basis_statement_ids"] == ["jnt"] for row in members)
    assert len([row for row in relationships if row["kind"] == "joint_process"]) == 1
    assert len([row for row in relationships if row["kind"] == "interaction"]) == 1
    assert reading["differing_engagement_process_ids"] == ["process"]
    assert reading["missing_engagement_process_ids"] == ["process-plan"]
    assert len([row for row in bindings if row["kind"] == "engagement"]) == 2
    for marker in (
        "collaborative",
        "professional",
        "Different supplied engagement descriptions",
        "adaptation: planned",
        "adaptation: unplanned",
        "No canonical action supplied",
        "status: implemented",
        "effectiveness_state: ineffective",
        "Canonical fields:",
        "Stored implementation_evidence_ids",
        "Process engagement unassessed",
        "withdrawn: true",
    ):
        assert marker in _labels(view)
    assert reading["consent_inferred"] is False
    assert reading["effectiveness_inferred_from_completion"] is False
    assert reading["placement_count"] == 12
    assert reading["unique_canonical_entity_count"] == 10


def test_three_point_zero_retains_repeated_systems_and_three_clock_domains_without_forced_order() -> (
    None
):
    fixture = fixture_3_0()
    before = deepcopy(fixture)
    view = _project(fixture)
    assert fixture == before
    assert verify_seips_view(view)
    reading = _reading(view)
    timeline = require_object(reading["timeline"], context="timeline")
    assert reading["timeline_case"] == fixture[2]
    assert reading["snapshot_count"] == 3
    snapshots = [row for row in object_rows(reading["bindings"]) if row["kind"] == "snapshot"]
    assert [row["canonical_id"] for row in snapshots] == ["wsh", "wss", "wsh"]
    assert len({row["id"] for row in snapshots}) == 3
    returned = next(row for row in object_rows(timeline["events"]) if row["id"] == "d2-return")
    assert require_object(returned["event_time"], context="event clock")["status"] == "unknown"
    assert (
        require_object(returned["recording_time"], context="recording clock")["status"] == "known"
    )
    availability = object_rows(returned["availability"])
    assert {row["recipient_id"] for row in availability} == {"recipient-staff", "recipient-patient"}
    windows = [
        require_object(row["clock"], context="availability")["windows"] for row in availability
    ]
    assert windows[0] != windows[1]
    assert [
        (row["before_event_id"], row["after_event_id"]) for row in object_rows(timeline["edges"])
    ] == [("d2-home", "d2-service")]
    pairs = object_rows(timeline["pairs"])
    assert all(
        row["order"] == "unknown"
        for row in pairs
        if "d2-return" in {row["left_event_id"], row["right_event_id"]}
    )
    assert reading["step_order_is_temporal_evidence"] is False
    assert reading["interface_is_temporal_evidence"] is False
    assert require_object(reading["missing_context_kinds"], context="missing contexts")[
        "home-after"
    ] == ["external_environment"]
    assert "Context kinds not described: external_environment" in _labels(view)
    for marker in (
        '"kind":"recording"',
        '"kind":"availability"',
        '"active":true',
        '"polarity":"not_interpreted"',
        "socio_organisational",
        "external_environment",
    ):
        assert marker in _labels(view)


def test_reordered_steps_and_interfaces_do_not_change_d2_temporal_results() -> None:
    source, spec, case = fixture_3_0()
    first = _project((source, spec, case))
    journey = require_object(spec["journey"], context="journey")
    journey["steps"] = list(reversed(object_rows(journey["steps"])))
    journey["interfaces"] = list(reversed(object_rows(journey["interfaces"])))
    second = _project((source, spec, case))
    assert _reading(first)["timeline"] == _reading(second)["timeline"]
    assert first["input_fingerprint"] != second["input_fingerprint"]
    assert verify_seips_view(second)


def test_inconsistent_d2_accounts_remain_visible_instead_of_selecting_a_chronology() -> None:
    source, spec, supplied = fixture_3_0()
    case = require_object(supplied, context="case")
    content = str(object_rows(case["sources"])[0]["content"])
    case["relations"] = [
        {
            "id": "reverse",
            "before_event_id": "d2-service",
            "after_event_id": "d2-home",
            "evidence": _span(
                str(case["case_id"]), content, "A synthetic account places service before home."
            ),
        }
    ]
    view = _project((source, spec, case))
    timeline = require_object(_reading(view)["timeline"], context="timeline")
    assert (
        require_object(timeline["consistency"], context="consistency")["status"] == "inconsistent"
    )
    assert timeline["display_order"] is None
    assert all(row["order"] == "inconsistent" for row in object_rows(timeline["pairs"]))
    assert '"status":"inconsistent"' in _labels(view)
    assert any(row["kind"] == "d2_relation" for row in object_rows(_reading(view)["bindings"]))
    assert any(
        "consistency inconsistent" in str(row["meaning"])
        for row in object_rows(_reading(view)["relationships"])
    )


def test_d2_amendment_retains_original_clock_and_source_version() -> None:
    source, spec, supplied = fixture_3_0()
    case = require_object(supplied, context="case")
    content = "Synthetic corrected recording 2026-12-20T00:11:00Z replaces recording time."
    case["sources"] = [
        *object_rows(case["sources"]),
        {
            "id": "d2-source",
            "version": 2,
            "case_id": case["case_id"],
            "state": "present",
            "content": content,
            "fingerprint": "sha256:" + sha256(content.encode("utf-8")).hexdigest(),
        },
    ]
    case["clocks"] = [
        *object_rows(case["clocks"]),
        {
            "id": "clk-corrected",
            "event_id": "d2-return",
            "kind": "recording",
            "recipient_id": None,
            "evidence": _span(str(case["case_id"]), content, "2026-12-20T00:11:00Z", 2),
        },
    ]
    case["amendments"] = [
        {
            "id": "amend-record",
            "earlier_clock_id": "clk-record",
            "later_clock_id": "clk-corrected",
            "evidence": _span(str(case["case_id"]), content, "replaces recording time", 2),
        }
    ]
    view = _project((source, spec, case))
    timeline = require_object(_reading(view)["timeline"], context="timeline")
    original = next(
        row for row in object_rows(timeline["clock_assertions"]) if row["id"] == "clk-record"
    )
    assert original["active"] is False
    assert original["superseded_by"] == ["clk-corrected"]
    assert '"active":false' in _labels(view)
    assert '"source_version":2' in _labels(view)
    assert (
        len(
            [
                row
                for row in object_rows(_reading(view)["bindings"])
                if row["kind"] == "d2_amendment"
            ]
        )
        == 1
    )


@pytest.mark.parametrize(
    "case",
    [
        "profile",
        "schema",
        "extra",
        "snapshot_empty",
        "duplicate_snapshot",
        "view",
        "unknown_snapshot",
        "wrong_system_type",
        "wrong_placement_type",
        "wrong_placement_kind",
        "duplicate_placement",
        "unknown_relation",
        "self_relation",
        "cross_view",
        "wrong_process_endpoint",
        "comparison_same_view",
        "duplicate_relation",
        "joint_duplicate",
        "joint_unknown",
        "joint_too_small",
        "joint_process",
        "joint_cross_snapshot",
        "engagement_author",
        "engagement_basis",
        "engagement_process",
        "engagement_duplicate",
        "engagement_role_overlap",
        "engagement_work_type",
        "adaptation_action",
        "adaptation_relation",
        "adaptation_mode",
        "adaptation_duplicate",
        "blank_uncertainty",
    ],
)
def test_invalid_typed_contract_and_declared_topology_fail(case: str) -> None:
    source, spec, timeline = fixture_2_0()
    snapshots = object_rows(spec["snapshots"])
    placements = object_rows(spec["placements"])
    relations = object_rows(spec["relations"])
    engagement = object_rows(spec["engagement"])
    adaptations = object_rows(spec["adaptations"])
    joint = next(row for row in relations if row["kind"] == "joint_interaction")
    if case == "profile":
        spec["profile"] = "SEIPS latest"
    elif case == "schema":
        spec["schema_version"] = "seips-2"
    elif case == "extra":
        spec["score"] = 1
    elif case == "snapshot_empty":
        spec["snapshots"] = []
    elif case == "duplicate_snapshot":
        spec["snapshots"] = [*snapshots, deepcopy(snapshots[0])]
    elif case == "view":
        snapshots[0]["view"] = "observed-and-proven"
    elif case == "unknown_snapshot":
        placements[0]["snapshot_id"] = "missing"
    elif case == "wrong_system_type":
        snapshots[0]["work_system_statement_id"] = "pat"
    elif case == "wrong_placement_type":
        placements[0]["canonical_id"] = "ev-per"
    elif case == "wrong_placement_kind":
        placements[0]["kind"] = "environment"
    elif case == "duplicate_placement":
        spec["placements"] = [*placements, deepcopy(placements[0])]
    elif case == "unknown_relation":
        relations[0]["to_id"] = "missing"
    elif case == "self_relation":
        relations[0]["to_id"] = relations[0]["from_id"]
    elif case == "cross_view":
        relations[0]["to_id"] = "tool-plan"
    elif case == "wrong_process_endpoint":
        relations[1]["to_id"] = "tool"
    elif case == "comparison_same_view":
        relations[-1]["to_id"] = "task"
    elif case == "duplicate_relation":
        spec["relations"] = [*relations, deepcopy(relations[0])]
    elif case == "joint_duplicate":
        joint["participant_ids"] = ["person", "task", "person"]
    elif case == "joint_unknown":
        joint["participant_ids"] = ["person", "task", "missing"]
    elif case == "joint_too_small":
        joint["participant_ids"] = ["person", "task"]
    elif case == "joint_process":
        joint["process_id"] = "tool"
    elif case == "joint_cross_snapshot":
        joint["participant_ids"] = ["person", "task", "tool-plan"]
    elif case == "engagement_author":
        engagement[0]["author_role_id"] = "prc"
    elif case == "engagement_basis":
        engagement[0]["basis_statement_ids"] = ["ev-per"]
    elif case == "engagement_process":
        engagement[0]["process_id"] = "tool"
    elif case == "engagement_duplicate":
        engagement[1]["author_role_id"] = "rva"
    elif case == "engagement_role_overlap":
        engagement[0]["co_agent_role_ids"] = ["pat"]
    elif case == "engagement_work_type":
        engagement[0]["work_type"] = "consented"
    elif case == "adaptation_action":
        adaptations[0]["action_id"] = "rec"
    elif case == "adaptation_relation":
        adaptations[0]["relation_id"] = "interaction"
    elif case == "adaptation_mode":
        adaptations[0]["adaptation"] = "effective"
    elif case == "adaptation_duplicate":
        adaptations[1]["author_role_id"] = "rva"
    elif case == "blank_uncertainty":
        placements[0]["uncertainty"] = " "
    with pytest.raises(ValueError):
        _project((source, spec, timeline))


@pytest.mark.parametrize(
    "case",
    [
        "missing_journey",
        "missing_timeline",
        "wrong_case",
        "d3",
        "unknown_event",
        "duplicate_event",
        "missing_snapshot",
        "unknown_interface",
        "self_interface",
        "wrong_context_statement",
        "context_id_collision",
        "context_kind",
        "empty_focus",
        "wrong_focus",
        "wrong_clock_recipient",
        "false_source_binding",
    ],
)
def test_three_point_zero_rejects_invalid_journey_and_d2_bindings(case: str) -> None:
    source, spec, supplied = fixture_3_0()
    timeline = require_object(supplied, context="case")
    journey = require_object(spec["journey"], context="journey")
    steps = object_rows(journey["steps"])
    interfaces = object_rows(journey["interfaces"])
    contexts = object_rows(journey["snapshot_contexts"])
    if case == "missing_journey":
        spec["journey"] = None
    elif case == "missing_timeline":
        supplied = None
    elif case == "wrong_case":
        timeline["case_id"] = "other-case"
    elif case == "d3":
        timeline["permitted_view"] = "synthetic-d3-decision-packet-only"
    elif case == "unknown_event":
        steps[0]["timeline_event_id"] = "workflow-event"
    elif case == "duplicate_event":
        steps[1]["timeline_event_id"] = steps[0]["timeline_event_id"]
    elif case == "missing_snapshot":
        journey["steps"] = steps[:-1]
    elif case == "unknown_interface":
        interfaces[0]["to_step_id"] = "missing"
    elif case == "self_interface":
        interfaces[0]["to_step_id"] = interfaces[0]["from_step_id"]
    elif case == "wrong_context_statement":
        contexts[0]["statement_id"] = "ftl"
    elif case == "context_id_collision":
        contexts[0]["id"] = "tool-service"
    elif case == "context_kind":
        contexts[0]["kind"] = "physical_room"
    elif case == "empty_focus":
        journey["focus_role_ids"] = []
    elif case == "wrong_focus":
        journey["focus_role_ids"] = ["per"]
    elif case == "wrong_clock_recipient":
        object_rows(timeline["clocks"])[-1]["recipient_id"] = "unknown-recipient"
    elif case == "false_source_binding":
        evidence = require_object(object_rows(timeline["events"])[0]["evidence"], context="span")
        evidence["text"] = "Unrelated synthetic statement"
    with pytest.raises(ValueError):
        _project((source, spec, supplied))


def test_extension_rejects_newer_profiles_extra_snapshots_and_utf16_overflow_without_truncation() -> (
    None
):
    with pytest.raises(ValueError, match="2006 subset"):
        _project(fixture_2_0(), "seips_beta")
    source, spec, timeline = fixture_2006()
    spec["snapshots"] = [*object_rows(spec["snapshots"]), _snapshot("second")]
    spec["placements"] = [
        *object_rows(spec["placements"]),
        _placement("second-person", "second", "person", "pat"),
    ]
    with pytest.raises(ValueError, match="one nonempty snapshot"):
        _project((source, spec, timeline), "seips_beta")
    assert verify_seips_view(_project((source, spec, timeline)))
    source, spec, timeline = fixture_2006()
    next(row for row in object_rows(source["statements"]) if row["statement_id"] == "wsh")[
        "text"
    ] = "Original synthetic Unicode field " + "🧪" * 1000
    with pytest.raises(ValueError, match="UTF-16/token"):
        _project((source, spec, timeline), "seips_beta")
    flowchart_view = _project((source, spec, timeline))
    assert "🧪" * 1000 in _labels(flowchart_view)
    assert verify_seips_view(flowchart_view)


def test_source_and_json_ceilings_are_shared_and_count_every_drawn_node_and_edge() -> None:
    source, spec, timeline = fixture_2006()
    spec.update(profile=PROFILE_2013, relations=[], engagement=[], adaptations=[])
    spec["placements"] = [
        _placement("person-" + str(index), "done", "person", "pat") for index in range(159)
    ]
    view = _project((source, spec, timeline))
    assert len(object_rows(_reading(view)["bindings"])) == 160
    spec["relations"] = [
        _relation("relation-" + str(index), "interaction", "person-0", "person-1")
        for index in range(97)
    ]
    view = _project((source, spec, timeline))
    assert len(object_rows(_reading(view)["relationships"])) == 256
    spec["relations"] = [
        *object_rows(spec["relations"]),
        _relation("one-too-many", "interaction", "person-0", "person-1"),
    ]
    with pytest.raises(ValueError, match="combined relationship"):
        _project((source, spec, timeline))
    spec["relations"] = []
    spec["placements"] = [
        *object_rows(spec["placements"]),
        _placement("one-too-many", "done", "person", "pat"),
    ]
    with pytest.raises(ValueError, match="combined node"):
        _project((source, spec, timeline))
    source, spec, timeline = fixture_2006()
    object_rows(spec["snapshots"])[0]["uncertainty"] = "x" * 4096
    with pytest.raises(ValueError, match="display label"):
        _project((source, spec, timeline))


def test_missing_inputs_stay_unassessed_and_no_effect_is_inferred_from_action_status() -> None:
    source, spec, timeline = fixture_2_0()
    spec["engagement"] = []
    action = object_rows(source["actions"])[0]
    action.update(status="proposed", effectiveness_state="not_due", implementation_evidence_ids=[])
    view = _project((source, spec, timeline))
    assert _reading(view)["missing_engagement_process_ids"] == ["process", "process-plan"]
    assert "status: proposed" in _labels(view)
    assert "effectiveness_state: not_due" in _labels(view)
    assert "no supplied basis; unsupported declaration" in _labels(view)
    assert _reading(view)["effectiveness_inferred_from_completion"] is False
    source, spec, timeline = fixture_3_0()
    journey = require_object(spec["journey"], context="journey")
    journey["perspective_statement_ids"] = []
    journey["snapshot_contexts"] = []
    spec["relations"] = [row for row in object_rows(spec["relations"]) if row["kind"] != "feedback"]
    spec["adaptations"] = []
    view = _project((source, spec, timeline))
    assert _reading(view)["missing_context_snapshot_ids"] == [
        "home-before",
        "service",
        "home-after",
    ]
    assert "No patient/workforce perspective statement supplied" in _labels(view)
    assert "Context kinds not described: socio_organisational, external_environment" in _labels(
        view
    )


def test_exact_replay_admission_and_detached_inputs_cover_route_spec_timeline_and_typed_flags() -> (
    None
):
    fixture = fixture_3_0()
    original = _project(fixture)
    source, spec, case = fixture
    source["version"] = 2
    spec["engagement"] = []
    assert case is not None
    case["events"] = []
    assert verify_seips_view(original)
    for field, value in (
        ("method", "other"),
        ("profile", PROFILE_2006),
        ("data_class", "clinical"),
        ("mermaid", "flowchart TB\n"),
        ("extra", True),
    ):
        changed: JsonObject = {**deepcopy(original), field: value}
        assert not verify_seips_view(_rehash(changed))
    reading_changes: JsonObject = {
        "consent_inferred": 0,
        "step_order_is_temporal_evidence": True,
        "unique_canonical_entity_count": 99,
        "presentation": "seips_beta",
        "timeline": {},
    }
    for field, value in reading_changes.items():
        changed = deepcopy(original)
        _reading(changed)[field] = value
        assert not verify_seips_view(_rehash(changed))
    changed = deepcopy(original)
    object_rows(_reading(changed)["bindings"])[0]["display_label"] = (
        "Established technological cause"
    )
    assert not verify_seips_view(_rehash(changed))
    assert not verify_seips_view(None)
    assert not verify_seips_view({})
    source, spec, case = fixture_2006()
    with pytest.raises(ValueError, match="only generated_synthetic"):
        project_seips(source, spec, expected_fingerprint=fingerprint(source), data_class="clinical")
    with pytest.raises(ValueError, match="fingerprint mismatch"):
        project_seips(source, spec, expected_fingerprint="wrong")
    with pytest.raises(ValueError, match="presentation"):
        _project((source, spec, case), "new-engine")
    with pytest.raises(ValueError, match=r"only by the SEIPS 3\.0"):
        _project((source, spec, _d2_case(str(source["case_id"]))))


@pytest.mark.parametrize(
    ("name", "factory", "presentation"),
    [
        ("seips_2006.json", fixture_2006, "seips_beta"),
        ("seips_2_0.json", fixture_2_0, "flowchart"),
        ("seips_3_0.json", fixture_3_0, "flowchart"),
    ],
)
def test_required_committed_fixture_is_the_actual_complete_python_projection(
    name: str, factory: FixtureFactory, presentation: str
) -> None:
    path = (
        Path(__file__).parents[1]
        / "packages/mermaid-investigation-diagrams/examples/canonical"
        / name
    )
    value = require_object(json.loads(path.read_text("utf-8")), context="SEIPS fixture")
    assert canonical_bytes(value) == canonical_bytes(_project(factory(), presentation))
    assert verify_seips_view(value)
    reading = _reading(value)
    assert reading["findings_promoted"] is False
    assert reading["causal_effect_estimated"] is False
    assert is_array(reading["bindings"])
    assert reading["bindings"]
