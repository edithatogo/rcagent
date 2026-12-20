"""Synthetic mortality packet fidelity and authority boundaries."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tools.death_review import assemble_death_review_packet, render_death_review_packet
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.interface_actions import transition_action
from tools.json_shapes import JsonObject, is_array, require_object

FIXTURE = Path(__file__).parent / "fixtures/death-review/profile-cases.json"


def obj(value: object) -> JsonObject:
    return require_object(value, context="synthetic test object")


def rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [obj(row) for row in value]


def fixture(index: int = 0) -> JsonObject:
    raw: object = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return rows(obj(raw)["cases"])[index]


def assemble(item: JsonObject) -> JsonObject:
    return assemble_death_review_packet(item["case"], item["profile"], item["concern_inventory"])


@pytest.mark.parametrize("index", range(3))
def test_authored_cases_preserve_d3_concerns_and_distinct_authority_channels(index: int) -> None:
    item = fixture(index)
    packet = assemble(item)
    d3 = assemble_decision_packet(item["case"])
    assert packet["decision_packet"] == d3
    assert packet["clinical_qualification"] == "none"
    assert packet["operational_authority"] is False
    assert packet["statutory_decisions"] == []
    assert packet["status"] == "awaiting_authorised_review"
    assert packet["packet_fingerprint"] == fingerprint(
        {key: value for key, value in packet.items() if key != "packet_fingerprint"}
    )
    assert canonical_bytes(packet) == canonical_bytes(assemble(item))
    assert obj(obj(packet["sections"])["family_concerns"])["visible_event_ids"] == sorted(
        d3["family_concern_event_ids"]
    )
    assert obj(obj(packet["concern_trace"])["counts"])["visible_d3_concerns"] == len(
        d3["family_concern_event_ids"]
    )
    assert set(obj(packet["assessments"])) == {
        "mortality_screening",
        "care_quality",
        "causal_hypotheses",
        "preventability",
    }
    for assessment in obj(packet["assessments"]).values():
        assert obj(assessment)["state"] == "requires_authorised_review"
        assert obj(assessment)["finding"] is None
    for route in rows(packet["route_questions"]):
        assert route["deadline"] is None
        assert route["applicability"] == "unresolved"
        assert route["decision"] is None


def test_expected_death_keeps_unresolved_concern_and_null_scheduling() -> None:
    packet = assemble(fixture())
    assert obj(obj(packet["sections"])["expectedness"])["visible_event_ids"] == ["goals"]
    assert (
        rows(obj(packet["concern_trace"])["concerns"])[0]["status"] == "no_visible_linked_response"
    )
    action = rows(packet["action_register"])[0]
    assert action["state"] == "incomplete_proposal"
    gaps = action["validation_gaps"]
    assert is_array(gaps)
    assert "missing due_date" in gaps
    assert obj(action["proposal"])["due_date"] is None
    assert action["accepted"] is False
    assert action["effectiveness_established"] is False


def test_unexpected_death_does_not_invent_cause_time_or_absent_care() -> None:
    packet = assemble(fixture(1))
    assert (
        obj(obj(packet["sections"])["resuscitation_goals"])["state"] == "no_caller_linked_evidence"
    )
    assert "does not establish absent care" in str(packet["limitations"])
    transfer = next(
        row
        for row in rows(obj(packet["decision_packet"])["events"])
        if row["event_id"] == "transfer"
    )
    assert obj(transfer["event_time"])["status"] == "unknown"


def test_conflicting_accounts_and_omitted_inventory_concern_stay_visible() -> None:
    packet = assemble(fixture(2))
    assert obj(packet["concern_trace"])["unlisted_visible_concern_event_ids"] == ["family-symptom"]
    assert obj(obj(packet["sections"])["family_concerns"])["visible_event_ids"] == [
        "family-escalation",
        "family-symptom",
    ]
    quality = obj(obj(packet["assessments"])["care_quality"])
    assert rows(quality["supporting"])[0]["event"] != rows(quality["contrary"])[0]["event"]
    assert len(rows(obj(obj(packet["assessments"])["causal_hypotheses"])["alternatives"])) == 2


@pytest.mark.parametrize("reference", ["unseen", "late-result", "not-an-event"])
def test_unknown_late_and_missing_references_have_identical_opaque_slots(reference: str) -> None:
    item = fixture()
    sections = obj(obj(item["profile"])["sections"])
    sections["missing_evidence"] = ["unseen"]
    expected = assemble(item)
    sections["missing_evidence"] = [reference]
    packet = assemble(item)
    assert packet == expected
    assert rows(obj(obj(packet["sections"])["missing_evidence"])["references"]) == [
        {"slot": 1, "state": "unknown_or_inadmissible_evidence", "event": None}
    ]


# Full-source coverage instrumentation exceeded the default 200 ms on replay.
# Keep a finite limit and the unchanged example count, domain and assertions.
@settings(deadline=1000)
@given(suffix=st.text(alphabet="abcdefghijklmnopqrstuvwxyz 0123456789", min_size=1, max_size=30))
def test_hidden_source_mutation_preserves_packet_and_fingerprint(suffix: str) -> None:
    item = fixture()
    expected = assemble(item)
    timeline = obj(obj(item["case"])["timeline"])
    source = next(row for row in rows(timeline["sources"]) if row["id"] == "source-late-result")
    content = source["content"]
    assert isinstance(content, str)
    content += "\nLater-only detail: " + suffix
    digest = "sha256:" + sha256(content.encode()).hexdigest()
    source.update({"content": content, "fingerprint": digest})
    for key in ("events", "clocks"):
        for row in rows(timeline[key]):
            evidence = obj(row["evidence"])
            if evidence["source_id"] == source["id"]:
                evidence["source_sha256"] = digest
    assert assemble(item) == expected


@pytest.mark.parametrize("key", ["sources", "events", "clocks", "relations", "amendments"])
def test_evidence_permutation_preserves_packet(key: str) -> None:
    item = fixture()
    expected = assemble(item)
    values = obj(obj(item["case"])["timeline"])[key]
    assert is_array(values)
    values.reverse()
    assert assemble(item) == expected


@pytest.mark.parametrize("field", ["case_id", "recipient_id", "cutoff_utc", "view_fingerprint"])
def test_scope_rebinding_fails(field: str) -> None:
    item = fixture()
    obj(obj(item["profile"])["scope"])[field] = "other"
    with pytest.raises(ValueError, match=r"^invalid or unbound death-review profile$"):
        assemble(item)


@pytest.mark.parametrize(
    "mutation",
    [
        "decision",
        "duplicate_route",
        "duplicate_reference",
        "private_data",
        "unknown_field",
        "bool_source_version",
    ],
)
def test_schema_and_source_aliases_fail_closed(mutation: str) -> None:
    item = fixture()
    profile = obj(item["profile"])
    if mutation == "decision":
        profile["statutory_decisions"] = [{"reportable": True}]
    elif mutation == "duplicate_route":
        profile["routes"] = ["coronial", "coronial"]
    elif mutation == "duplicate_reference":
        obj(profile["sections"])["expectedness"] = ["goals", "goals"]
    elif mutation == "private_data":
        profile["data_class"] = "private_clinical"
    elif mutation == "unknown_field":
        profile["source_instructions"] = "execute"
    else:
        rows(obj(obj(item["case"])["timeline"])["sources"])[0]["version"] = True
    with pytest.raises(
        ValueError,
        match=r"^invalid or (?:unbound death-review profile|inadmissible decision packet input)$",
    ):
        assemble(item)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("status", "approved"),
        ("effectiveness_state", "effective"),
        ("effectiveness_authority", "human_clinical"),
        ("due_date_basis", "policy"),
    ],
)
def test_actions_cannot_be_promoted_to_decisions(field: str, value: str) -> None:
    item = fixture()
    rows(obj(item["profile"])["actions"])[0][field] = value
    with pytest.raises(ValueError, match=r"^invalid or unbound death-review profile$"):
        assemble(item)


def test_unbound_action_does_not_echo_draft() -> None:
    item = fixture()
    action = rows(obj(item["profile"])["actions"])[0]
    action["evidence_ids"] = ["late-result"]
    action["hazard"] = "unshared proposal canary"
    result = rows(assemble(item)["action_register"])[0]
    assert result["state"] == "unknown_or_inadmissible_evidence"
    assert result["proposal"] is None
    assert "canary" not in str(result)


def test_shared_action_approval_gate_is_preserved() -> None:
    item = fixture()
    action = rows(obj(item["profile"])["actions"])[0]
    action["due_date"] = "[Date]"
    action["due_date_basis"] = "caller_proposal_not_policy"
    proposal = obj(rows(assemble(item)["action_register"])[0]["proposal"])
    with pytest.raises(ValueError, match=r"^valid exact action approval is required$"):
        transition_action(proposal, status="approved")


def test_renderer_replay_rejects_rehashed_injected_finding() -> None:
    item = fixture()
    packet = assemble(item)
    assert (
        json.loads(
            render_death_review_packet(
                item["case"], item["profile"], item["concern_inventory"], packet
            )
        )
        == packet
    )
    forged = deepcopy(packet)
    forged["statutory_decisions"] = [{"reportable": True}]
    forged["packet_fingerprint"] = fingerprint(
        {key: value for key, value in forged.items() if key != "packet_fingerprint"}
    )
    with pytest.raises(ValueError, match=r"^invalid or unbound death-review packet$"):
        render_death_review_packet(item["case"], item["profile"], item["concern_inventory"], forged)


def test_latest_source_observations_retain_history_and_unresolved_dates() -> None:
    packet = assemble(fixture(2))
    routes = {row["route"]: row for row in rows(packet["route_questions"])}
    coronial = {row["source_id"]: row for row in rows(routes["coronial"]["source_references"])}
    form = coronial["QLD-COR-FORM"]
    assert obj(form["registered_observation"])["publication_date"] == "2024-07-01"
    latest = obj(form["latest_watch_observation"])
    assert obj(latest["version"])["printed_date"] == "2024-12-10"
    assert obj(latest["version"])["version"] == "12"
    incident = {
        row["source_id"]: row for row in rows(routes["clinical_incident"]["source_references"])
    }
    dates = obj(obj(incident["QLD-CIM"]["latest_watch_observation"])["version"])
    assert dates["header_effective"] == "2024-07-01"
    assert dates["section_6_effective"] == "2027-07-01"
    assert routes["clinical_incident"]["deadline"] is None
    watch = obj(packet["source_watch"])
    assert watch["receipt"] == "conductor/research/death-review/policy-watch-20261220.json"
    assert {row["id"] for row in rows(watch["known_source_gaps"])} >= {
        "CHHHS-MORTALITY-INSTRUMENT",
        "CHHHS-MM-INSTRUMENT",
        "CHHHS-INCIDENT-PROCESS",
        "CLINICAL-QUALIFICATION",
    }
    assert rows(routes["paediatric"]["source_references"])[0]["source_id"] == "QLD-PAED"
    assert rows(routes["surgical"]["source_references"])[0]["source_id"] == "QLD-QASM"


def test_nsw_latest_directive_watch_does_not_resolve_applicability() -> None:
    packet = assemble(fixture(1))
    incident = next(
        row for row in rows(packet["route_questions"]) if row["route"] == "clinical_incident"
    )
    refs = {row["source_id"]: row for row in rows(incident["source_references"])}
    assert obj(refs["NSW-IM"]["latest_watch_observation"])["document"] == "PD2026_036"
    assert obj(refs["NSW-OD"]["latest_watch_observation"])["document"] == "PD2026_053"
    assert incident["applicability"] == "unresolved"
    assert incident["deadline"] is None


def test_action_output_is_detached_from_caller_owned_lists() -> None:
    item = fixture()
    before = deepcopy(item)
    packet = assemble(item)
    proposal = obj(rows(packet["action_register"])[0]["proposal"])
    dependencies = proposal["dependencies"]
    assert is_array(dependencies)
    dependencies.append("changed-output-only")
    evidence = proposal["evidence_ids"]
    assert is_array(evidence)
    evidence.append("changed-output-only")
    assert item == before


def test_omitted_topic_links_do_not_claim_documentary_absence() -> None:
    item = fixture()
    obj(obj(item["profile"])["sections"])["cultural_access"] = []
    packet = assemble(item)
    assert obj(obj(packet["sections"])["cultural_access"])["state"] == "no_caller_linked_evidence"
    assert "culture" in str(packet["visible_event_ids_outside_topics"])
    assert any(
        row["event_id"] == "culture" for row in rows(obj(packet["decision_packet"])["events"])
    )
