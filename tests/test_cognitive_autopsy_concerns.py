"""CAW20 supplied-inventory and D3 visibility boundary checks."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tools.cognitive_autopsy_concerns import trace_concern_responses
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import D3Packet, assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, require_object

FIXTURE = Path(__file__).parent / "fixtures" / "cognitive-autopsy-concerns.json"


def _object(value: object) -> JsonObject:
    return require_object(value, context="synthetic test object")


def _rows(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [_object(row) for row in value]


def _fixture() -> tuple[JsonObject, D3Packet, JsonObject]:
    raw: object = json.loads(FIXTURE.read_text(encoding="utf-8"))
    fixture = _object(raw)
    case = _object(fixture["case"])
    return case, assemble_decision_packet(case), _object(fixture["inventory"])


def _reference(packet: D3Packet, event_id: str) -> JsonObject:
    event = next(event for event in packet["events"] if event["event_id"] == event_id)
    return {"event_id": event_id, "evidence": dict(event["evidence"])}


def _hidden_reference(case: JsonObject, event_id: str) -> JsonObject:
    events = _rows(_object(case["timeline"])["events"])
    event = next(event for event in events if event["id"] == event_id)
    return {
        "event_id": event_id,
        "evidence": {
            **_object(event["evidence"]),
            "evidence_id": f"events:{event_id}",
            "verified": True,
        },
    }


def _scope(packet: D3Packet) -> JsonObject:
    return {
        "case_id": packet["case_id"],
        "permitted_view": packet["permitted_view"],
        "recipient_id": packet["recipient_id"],
        "cutoff_utc": packet["cutoff_utc"],
        "view_fingerprint": packet["view_fingerprint"],
    }


def test_exact_visible_trace_keeps_unlinked_concern_and_explicit_denominators() -> None:
    case, packet, inventory = _fixture()
    report = trace_concern_responses(case, packet, inventory)
    assert report["status"] == "concern_trace"
    assert report["counts"] == {
        "supplied_concerns": 2,
        "admitted_concerns": 2,
        "concerns_with_visible_caller_declared_response": 1,
        "supplied_response_links": 1,
        "visible_caller_declared_response_links": 1,
        "visible_d3_concerns": 2,
        "represented_visible_d3_concerns": 2,
    }
    assert [item["status"] for item in report["concerns"]] == [
        "visible_caller_declared_response",
        "no_visible_linked_response",
    ]
    assert report["linkage_basis"] == "caller-declared-not-semantic-verification"
    assert report["authorises_action"] is False
    assert report["assesses_adequacy_of_care"] is False
    assert report["unlisted_visible_concern_event_ids"] == []
    assert report["output_fingerprint"] == fingerprint(
        {key: value for key, value in report.items() if key != "output_fingerprint"}
    )
    assert trace_concern_responses(case, packet, inventory) == report


@pytest.mark.parametrize("event_id", ["missing-event", "reply-later", "reply-unavailable"])
def test_missing_later_and_unavailable_references_have_identical_public_results(
    event_id: str,
) -> None:
    case, packet, inventory = _fixture()
    response = _rows(inventory["responses"])[0]
    response["reference"] = None
    expected = trace_concern_responses(case, packet, inventory)
    response["reference"] = (
        {"event_id": event_id, "evidence": {"text": "rejected-secret"}}
        if event_id == "missing-event"
        else _hidden_reference(case, event_id)
    )
    report = trace_concern_responses(case, packet, inventory)
    assert canonical_bytes(report) == canonical_bytes(expected)
    assert report["concerns"][0]["status"] == "no_visible_linked_response"
    assert report["concerns"][0]["responses"][0] == {
        "response_id": "r1",
        "status": "unknown_or_inadmissible_evidence",
        "response_event": None,
    }
    assert event_id.encode() not in canonical_bytes(report)
    assert b"rejected-secret" not in canonical_bytes(report)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("case_id", "other-case"),
        ("source_id", "other-source"),
        ("source_version", 2),
        ("source_version", True),
        ("start_byte", True),
        ("end_byte", 999),
        ("coordinate_system", "unicode-character"),
        ("source_sha256", "sha256:" + "0" * 64),
        ("evidence_id", "events:other"),
        ("text", "rejected-secret"),
        ("verified", 1),
    ],
)
def test_exact_reference_mismatch_stays_unresolved_without_echo(field: str, value: object) -> None:
    case, packet, inventory = _fixture()
    reference = _object(_rows(inventory["responses"])[0]["reference"])
    _object(reference["evidence"])[field] = value
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["supplied_concerns"] == 2
    assert report["counts"]["admitted_concerns"] == 2
    assert report["counts"]["visible_caller_declared_response_links"] == 0
    assert report["concerns"][0]["responses"][0]["response_event"] is None
    assert b"rejected-secret" not in canonical_bytes(report)


def test_multibyte_coordinate_is_exact_and_not_reinterpreted_as_characters() -> None:
    case, packet, inventory = _fixture()
    reference = _object(_rows(inventory["responses"])[0]["reference"])
    evidence = _object(reference["evidence"])
    assert evidence["start_byte"] == len("Café synthetic account.\n".encode())
    evidence["start_byte"] = len("Café synthetic account.\n")
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["visible_caller_declared_response_links"] == 0


def test_same_bytes_in_another_entitled_version_do_not_rebind_event() -> None:
    case, packet, inventory = _fixture()
    timeline = _object(case["timeline"])
    sources = _rows(timeline["sources"])
    revision = dict(next(source for source in sources if source["id"] == "source-reply-a"))
    revision["version"] = 2
    timeline["sources"] = [*sources, revision]
    case["entitlements"] = [
        *_rows(case["entitlements"]),
        {
            "source_id": "source-reply-a",
            "source_version": 2,
            "recipient_id": "reader-a",
            "first_available_utc": "2026-12-19T09:00:00Z",
        },
    ]
    assert assemble_decision_packet(case) == packet
    reference = _object(_rows(inventory["responses"])[0]["reference"])
    _object(reference["evidence"])["source_version"] = 2
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["visible_caller_declared_response_links"] == 0


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("case_id", "other"),
        ("recipient_id", "reader-b"),
        ("cutoff_utc", "2026-12-19T13:00:00Z"),
        ("permitted_view", "unscoped"),
        ("view_fingerprint", "sha256:" + "0" * 64),
    ],
)
def test_wrong_inventory_scope_rejects_before_any_trace(field: str, value: str) -> None:
    case, packet, inventory = _fixture()
    _object(inventory["scope"])[field] = value
    with pytest.raises(
        ValueError, match=r"^concern inventory scope does not match decision packet$"
    ):
        trace_concern_responses(case, packet, inventory)


def test_recomputed_fingerprint_cannot_make_a_forged_packet_valid() -> None:
    case, packet, inventory = _fixture()
    forged = deepcopy(packet)
    forged["events"][0]["evidence"]["text"] = "forged admitted text"
    forged["view_fingerprint"] = fingerprint(
        {key: value for key, value in forged.items() if key != "view_fingerprint"}
    )
    with pytest.raises(ValueError, match=r"^invalid or unbound concern-trace packet$"):
        trace_concern_responses(case, forged, inventory)


def test_hidden_admission_error_has_no_source_detail() -> None:
    case, packet, inventory = _fixture()
    source = next(
        source
        for source in _rows(_object(case["timeline"])["sources"])
        if source["id"] == "source-reply-later"
    )
    source["content"] = "hidden-corruption-canary"
    with pytest.raises(ValueError, match=r"^invalid or unbound concern-trace packet$") as caught:
        trace_concern_responses(case, packet, inventory)
    assert "canary" not in str(caught.value)


@settings(max_examples=12, deadline=None)
@given(suffix=st.text(alphabet="abcdefghijklmnopqrstuvwxyz 0123456789", min_size=1, max_size=24))
def test_valid_hidden_source_mutation_leaves_entire_trace_unchanged(suffix: str) -> None:
    case, packet, inventory = _fixture()
    expected = trace_concern_responses(case, packet, inventory)
    timeline = _object(case["timeline"])
    source = next(
        source for source in _rows(timeline["sources"]) if source["id"] == "source-reply-later"
    )
    content = source["content"]
    assert isinstance(content, str)
    content += "\nUnshared suffix: " + suffix
    digest = "sha256:" + sha256(content.encode()).hexdigest()
    source.update({"content": content, "fingerprint": digest})
    for collection in ("events", "clocks"):
        for row in _rows(timeline[collection]):
            evidence = _object(row["evidence"])
            if evidence["source_id"] == "source-reply-later":
                evidence["source_sha256"] = digest
    assert assemble_decision_packet(case) == packet
    assert trace_concern_responses(case, packet, inventory) == expected


def test_one_bad_concern_keeps_two_slot_denominator_and_missing_visible_id() -> None:
    case, packet, inventory = _fixture()
    _rows(inventory["concerns"])[1]["reference"] = None
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["supplied_concerns"] == 2
    assert report["counts"]["admitted_concerns"] == 1
    assert report["counts"]["visible_d3_concerns"] == 2
    assert report["concerns"][1]["status"] == "unknown_or_inadmissible_evidence"
    assert report["unlisted_visible_concern_event_ids"] == ["concern-b"]


def test_visible_response_does_not_resolve_an_unadmitted_concern() -> None:
    case, packet, inventory = _fixture()
    _rows(inventory["concerns"])[0]["reference"] = None
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["supplied_concerns"] == 2
    assert report["counts"]["concerns_with_visible_caller_declared_response"] == 0
    assert report["concerns"][0]["responses"][0]["response_event"] is None


def test_subset_inventory_exposes_all_omitted_visible_concerns() -> None:
    case, packet, inventory = _fixture()
    inventory["concerns"] = _rows(inventory["concerns"])[:1]
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["supplied_concerns"] == 1
    assert report["counts"]["concerns_with_visible_caller_declared_response"] == 1
    assert report["counts"]["visible_d3_concerns"] == 2
    assert report["represented_visible_concern_event_ids"] == ["concern-a"]
    assert report["unlisted_visible_concern_event_ids"] == ["concern-b"]


@pytest.mark.parametrize("empty_packet", [False, True])
def test_empty_inventory_distinguishes_visible_concerns_from_no_documented_concern(
    empty_packet: bool,
) -> None:
    case, packet, inventory = _fixture()
    if empty_packet:
        case["recipient_id"] = "reader-b"
        packet = assemble_decision_packet(case)
        inventory["scope"] = _scope(packet)
    inventory.update({"concerns": [], "responses": []})
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["supplied_concerns"] == 0
    assert report["status"] == (
        "no_documented_concern_in_permitted_view"
        if empty_packet
        else "documented_concerns_outside_inventory"
    )
    assert report["unlisted_visible_concern_event_ids"] == (
        [] if empty_packet else ["concern-a", "concern-b"]
    )


def test_empty_packet_with_supplied_unknown_concern_is_not_no_concern() -> None:
    case, _, inventory = _fixture()
    case["recipient_id"] = "reader-b"
    packet = assemble_decision_packet(case)
    inventory["scope"] = _scope(packet)
    inventory["concerns"] = [{"concern_id": "unknown-c", "reference": None}]
    inventory["responses"] = []
    report = trace_concern_responses(case, packet, inventory)
    assert report["status"] == "concern_trace"
    assert report["counts"]["supplied_concerns"] == 1
    assert report["counts"]["visible_d3_concerns"] == 0
    assert report["concerns"][0]["status"] == "unknown_or_inadmissible_evidence"


def test_competing_caller_declared_accounts_survive_without_double_coverage() -> None:
    case, packet, inventory = _fixture()
    inventory["responses"] = [
        *_rows(inventory["responses"]),
        {"response_id": "r2", "concern_id": "c1", "reference": _reference(packet, "reply-b")},
    ]
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["visible_caller_declared_response_links"] == 2
    assert report["counts"]["concerns_with_visible_caller_declared_response"] == 1
    texts = [
        response["response_event"]["evidence"]["text"]
        for response in report["concerns"][0]["responses"]
        if response["response_event"] is not None
    ]
    assert texts == [
        "Staff account: the meeting time was explained.",
        "Family account: no explanation was heard.",
    ]


def test_response_eligibility_checks_membership_not_semantic_relevance() -> None:
    case, packet, inventory = _fixture()
    _rows(inventory["responses"])[0]["reference"] = _reference(packet, "concern-b")
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["concerns_with_visible_caller_declared_response"] == 1
    assert report["linkage_basis"] == "caller-declared-not-semantic-verification"


def test_self_link_cannot_supply_a_response() -> None:
    case, packet, inventory = _fixture()
    _rows(inventory["responses"])[0]["reference"] = _reference(packet, "concern-a")
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["visible_caller_declared_response_links"] == 0


def test_observation_cannot_manufacture_a_documented_concern() -> None:
    case, packet, inventory = _fixture()
    _rows(inventory["concerns"])[0]["reference"] = _reference(packet, "reply-a")
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["supplied_concerns"] == 2
    assert report["concerns"][0]["status"] == "unknown_or_inadmissible_evidence"


@pytest.mark.parametrize(
    ("collection", "identity_key", "new_identity", "message"),
    [
        ("concerns", "concern_id", "c1", "duplicate concern inventory identity"),
        ("concerns", "concern_id", "c3", "duplicate visible concern reference"),
        ("responses", "response_id", "r1", "duplicate response inventory identity"),
        ("responses", "response_id", "r2", "duplicate caller-declared response link"),
    ],
)
def test_duplicate_slots_and_visible_links_reject(
    collection: str,
    identity_key: str,
    new_identity: str,
    message: str,
) -> None:
    case, packet, inventory = _fixture()
    rows = _rows(inventory[collection])
    inventory[collection] = [*rows, {**rows[0], identity_key: new_identity}]
    with pytest.raises(ValueError, match=f"^{message}$"):
        trace_concern_responses(case, packet, inventory)


def test_dangling_response_does_not_create_a_concern_slot() -> None:
    case, packet, inventory = _fixture()
    _rows(inventory["responses"])[0]["concern_id"] = "not-supplied"
    with pytest.raises(ValueError, match=r"^response must name a supplied concern$"):
        trace_concern_responses(case, packet, inventory)


@pytest.mark.parametrize("reference", [None, [], {}, {"event_id": True, "evidence": {}}, object()])
def test_malformed_reference_retains_slot_with_generic_status(reference: object) -> None:
    case, packet, inventory = _fixture()
    _rows(inventory["concerns"])[1]["reference"] = reference
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["supplied_concerns"] == 2
    assert report["concerns"][1] == {
        "concern_id": "c2",
        "status": "unknown_or_inadmissible_evidence",
        "concern_event": None,
        "responses": [],
    }


def test_non_json_reference_content_is_not_echoed_or_fingerprinted() -> None:
    case, packet, inventory = _fixture()
    response = _rows(inventory["responses"])[0]
    response["reference"] = None
    expected = trace_concern_responses(case, packet, inventory)
    response["reference"] = {"event_id": "reply-a", "evidence": object()}
    assert trace_concern_responses(case, packet, inventory) == expected


@pytest.mark.parametrize("version", [True, 0, -1, "1"])
def test_invalid_inventory_version_rejects(version: object) -> None:
    case, packet, inventory = _fixture()
    inventory["inventory_version"] = version
    with pytest.raises(ValueError, match=r"^inventory version must be a positive integer$"):
        trace_concern_responses(case, packet, inventory)


@pytest.mark.parametrize("identity", [None, "", "contains space", "é", "a" * 65])
def test_invalid_inventory_identity_rejects_without_echo(identity: object) -> None:
    case, packet, inventory = _fixture()
    inventory["inventory_id"] = identity
    with pytest.raises(ValueError, match=r"^invalid opaque inventory identity$"):
        trace_concern_responses(case, packet, inventory)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("schema_version", "future", "unsupported concern inventory schema"),
        ("provenance", dict[str, object](), "invalid concern inventory structure"),
        ("concerns", None, "invalid concern inventory collection"),
        ("concerns", [dict[str, object]()], "invalid concern inventory structure"),
        ("responses", None, "invalid concern inventory collection"),
    ],
)
def test_invalid_inventory_structure_rejects(field: str, value: object, message: str) -> None:
    case, packet, inventory = _fixture()
    inventory[field] = value
    with pytest.raises(ValueError, match=f"^{message}$"):
        trace_concern_responses(case, packet, inventory)


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("adjudication_status", "invalid inventory adjudication declaration"),
        ("uncertainty", "invalid inventory uncertainty declaration"),
    ],
)
def test_invalid_provenance_declaration_rejects(field: str, message: str) -> None:
    case, packet, inventory = _fixture()
    _object(inventory["provenance"])[field] = "unsupported"
    with pytest.raises(ValueError, match=f"^{message}$"):
        trace_concern_responses(case, packet, inventory)


@pytest.mark.parametrize("adjudication", ["not_adjudicated", "caller_adjudicated", "disputed"])
@pytest.mark.parametrize("uncertainty", ["not_assessed", "declared_uncertain", "none_declared"])
def test_provenance_declarations_are_retained_without_promoting_authority(
    adjudication: str,
    uncertainty: str,
) -> None:
    case, packet, inventory = _fixture()
    _object(inventory["provenance"]).update(
        {
            "reviewer_class": "synthetic_reviewer",
            "adjudication_status": adjudication,
            "uncertainty": uncertainty,
        }
    )
    report = trace_concern_responses(case, packet, inventory)
    assert report["inventory"]["provenance"] == inventory["provenance"]
    assert report["assesses_adequacy_of_care"] is False


@pytest.mark.parametrize(("collection", "limit"), [("concerns", 64), ("responses", 128)])
def test_bounded_inventory_collection_rejects_overflow(collection: str, limit: int) -> None:
    case, packet, inventory = _fixture()
    inventory[collection] = [{}] * (limit + 1)
    with pytest.raises(ValueError, match=r"^invalid concern inventory collection$"):
        trace_concern_responses(case, packet, inventory)


def test_all_unknown_inventory_slots_survive_at_documented_bounds() -> None:
    case, packet, inventory = _fixture()
    inventory["concerns"] = [{"concern_id": f"c{i}", "reference": None} for i in range(64)]
    inventory["responses"] = [
        {"response_id": f"r{i}", "concern_id": "c0", "reference": None} for i in range(128)
    ]
    report = trace_concern_responses(case, packet, inventory)
    assert report["counts"]["supplied_concerns"] == 64
    assert report["counts"]["supplied_response_links"] == 128
    assert report["counts"]["admitted_concerns"] == 0
    assert len(report["concerns"]) == 64
    assert len(report["concerns"][0]["responses"]) == 128
