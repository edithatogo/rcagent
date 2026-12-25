"""Source-account, attribution and native London 2024 projection regressions."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tools.evidence_core import canonical_bytes, fingerprint
from tools.investigation_london import LONDON_PROFILE, project_london, verify_london_view
from tools.json_shapes import JsonObject, is_array, object_rows, require_object

# Independent transcription of the 2024 supplement's Figure 2, printed page 13.
EXPECTED_CATEGORIES = {
    "patient_factors": "Patient Factors",
    "individual_staff_factors": "Individual (staff) Factors",
    "task": "Task",
    "team_factors": "Team Factors",
    "work_environmental_factors": "Work Environmental Factors",
    "electronic_information_systems_technology": "Electronic Information Systems and Technology",
    "organisational_management_cultural_factors": "Organisational, Management and Cultural Factors",
    "institutional_context_factors": "Institutional Context Factors",
}


def fixture() -> tuple[JsonObject, JsonObject]:
    """Disagreeing interviews, a separate written account, good care and unknown support."""
    source = require_object(
        json.loads((Path(__file__).parent / "fixtures/accimap/record.json").read_text("utf-8")),
        context="original synthetic record",
    )
    source["roles"] = [
        *object_rows(source["roles"]),
        {
            "role_id": "role-participant",
            "role_type": "synthetic participant",
            "authority": "fixture only",
        },
    ]
    statements = object_rows(source["statements"])
    account = next(row for row in statements if row["statement_id"] == "statement-context")
    account["text"] = "I recall the synthetic board was visible; note: workstyle:plan&review."
    account["uncertainty"] = "This recollection conflicts with another supplied account."
    provenance = require_object(account["provenance"], context="provenance")
    provenance.update(
        {
            "review_state": "accepted",
            "transformation": "synthetic transcription; supplied wording retained",
            "model_involvement": "synthetic fixture authoring only",
            "fingerprint": fingerprint("synthetic account provenance"),
        }
    )
    peer = deepcopy(account)
    peer.update(
        {
            "statement_id": "statement-peer",
            "text": "I recall that the synthetic board was unavailable.",
            "withdrawn": True,
        }
    )
    require_object(peer["provenance"], context="peer provenance").update(
        {
            "source_id": "source-conflict",
            "review_state": "withdrawn",
            "recorded_at": "2026-11-16T00:12:00Z",
        }
    )
    written = deepcopy(account)
    written.update(
        {
            "statement_id": "statement-written",
            "text": "On the synthetic form, I wrote that the backup was unclear.",
            "uncertainty": "No selected interview association is supplied.",
        }
    )
    require_object(written["provenance"], context="written provenance").update(
        {
            "author_role_id": "role-participant",
            "review_state": "unreviewed",
        }
    )
    contexts: list[JsonObject] = []
    for identity, kind, wording in (
        (
            "statement-good-care",
            "strength",
            "A second synthetic check was performed; its effect on harm is unknown.",
        ),
        (
            "statement-recovery",
            "inference",
            "The team adjusted simulated care after the event; outcome effects remain unknown.",
        ),
        (
            "statement-support",
            "problem",
            "Support needs, participant wishes, cultural arrangements, access and privilege remain unknown in this synthetic record.",
        ),
    ):
        contexts.append(
            {
                "statement_id": identity,
                "kind": kind,
                "text": wording,
                "provenance": deepcopy(provenance),
                "uncertainty": "A supplied synthetic declaration, not independently established.",
            }
        )
    source["statements"] = [*statements, peer, written, *contexts]
    object_rows(source["sources"])[3].update(screening_state="excluded", late=True)
    object_rows(source["evidence"])[3]["custody_state"] = "withdrawn"
    source["factors"] = [
        *object_rows(source["factors"]),
        {
            "factor_id": "factor-protective",
            "kind": "protective",
            "statement_id": "statement-good-care",
            "status": "candidate",
        },
    ]
    source["reviews"] = [
        {
            "review_id": "review-interview-a",
            "review_type": "interview",
            "reviewer_role_ids": ["role-facilitator", "role-reviewer"],
            "status": "complete",
            "statement_ids": [
                "statement-context",
                "statement-good-care",
                "statement-recovery",
                "statement-support",
            ],
        },
        {
            "review_id": "review-interview-b",
            "review_type": "interview",
            "reviewer_role_ids": ["role-owner"],
            "status": "withdrawn",
            "statement_ids": ["statement-peer"],
        },
    ]
    source["relationships"] = [
        *object_rows(source["relationships"]),
        {
            "from_id": "statement-context",
            "relation": "contradicts",
            "to_id": "statement-peer",
            "rationale": "The original synthetic accounts disagree; neither is selected as true.",
        },
        {
            "from_id": "statement-context",
            "relation": "supports",
            "to_id": "factor-policy",
            "rationale": "A supplied account is relevant to this candidate interpretation; no causal proof.",
        },
        {
            "from_id": "statement-peer",
            "relation": "contradicts",
            "to_id": "factor-availability",
            "rationale": "Contrary withdrawn account remains part of the declared source context.",
        },
        {
            "from_id": "statement-good-care",
            "relation": "supports",
            "to_id": "factor-protective",
            "rationale": "The supplied strength statement is a candidate protective explanation.",
        },
    ]
    spec: JsonObject = {
        "schema_version": "london-2024-1",
        "problem_statement_id": "statement-outcome",
        "interview_review_ids": ["review-interview-a", "review-interview-b"],
        "accounts": [
            {
                "statement_id": "statement-context",
                "participant_role_id": "role-participant",
                "attribution_basis_statement_ids": [],
            },
            {
                "statement_id": "statement-peer",
                "participant_role_id": None,
                "attribution_basis_statement_ids": [],
            },
            {
                "statement_id": "statement-written",
                "participant_role_id": None,
                "attribution_basis_statement_ids": [],
            },
        ],
        "questions": [
            {
                "id": "statement-context",
                "text": "Which synthetic board was available?",
                "interview_review_id": "review-interview-a",
                "author_role_id": "role-facilitator",
                "response_statement_ids": ["statement-context"],
            },
            {
                "id": "question-support",
                "text": "What support was requested in the simulation?",
                "interview_review_id": "review-interview-a",
                "author_role_id": "role-participant",
                "response_statement_ids": [],
            },
            {
                "id": "question-peer",
                "text": "What did the synthetic peer recall?",
                "interview_review_id": "review-interview-b",
                "author_role_id": "role-owner",
                "response_statement_ids": ["statement-peer"],
            },
        ],
        "context_statement_ids": ["statement-good-care", "statement-recovery", "statement-support"],
        "factor_ids": ["factor-policy", "factor-availability", "factor-protective", "factor-queue"],
        "memberships": [
            {
                "factor_id": "factor-policy",
                "category_id": "task",
                "author_role_id": "role-reviewer",
                "basis_statement_ids": ["statement-context"],
                "uncertainty": "The supplied account does not establish the interpretation.",
            },
            {
                "factor_id": "factor-policy",
                "category_id": "organisational_management_cultural_factors",
                "author_role_id": "role-reviewer",
                "basis_statement_ids": [],
            },
            {
                "factor_id": "factor-availability",
                "category_id": "electronic_information_systems_technology",
                "author_role_id": "role-facilitator",
                "basis_statement_ids": ["statement-peer"],
            },
            {
                "factor_id": "factor-protective",
                "category_id": "team_factors",
                "author_role_id": "role-reviewer",
                "basis_statement_ids": ["statement-good-care"],
            },
        ],
        "alternatives": [
            {
                "from_id": "statement-context",
                "to_id": "statement-peer",
                "author_role_id": "role-reviewer",
                "basis_statement_ids": ["statement-context"],
                "uncertainty": "The conflicting recollections remain unresolved.",
            },
            {
                "from_id": "factor-policy",
                "to_id": "factor-availability",
                "author_role_id": "role-facilitator",
                "basis_statement_ids": [],
            },
        ],
    }
    return source, spec


def _project(source: JsonObject, spec: JsonObject) -> JsonObject:
    return dict(project_london(source, spec, expected_fingerprint=fingerprint(source)))


def _reading(view: JsonObject) -> JsonObject:
    return require_object(view["reading"], context="reading")


def _statement(source: JsonObject, identity: str) -> JsonObject:
    return next(row for row in object_rows(source["statements"]) if row["statement_id"] == identity)


def _rehash(view: JsonObject) -> JsonObject:
    view["reading_json"] = canonical_bytes(view["reading"]).decode("utf-8")
    view["view_fingerprint"] = fingerprint(
        {key: value for key, value in view.items() if key not in {"reading", "view_fingerprint"}}
    )
    return view


def _minimal() -> tuple[JsonObject, JsonObject]:
    source, spec = fixture()
    for key in (
        "interview_review_ids",
        "accounts",
        "questions",
        "context_statement_ids",
        "factor_ids",
        "memberships",
        "alternatives",
    ):
        spec[key] = []
    return source, spec


def test_original_eight_headings_and_shared_factor_identity_are_exact() -> None:
    source, spec = fixture()
    view = _project(source, spec)
    reading = _reading(view)
    assert view["method"] == "london_protocol"
    assert view["profile"] == LONDON_PROFILE == "london-protocol-2024-accounts-1"
    categories = [row for row in object_rows(reading["bindings"]) if row["kind"] == "category"]
    assert [row["taxonomy_id"] for row in categories] == list(EXPECTED_CATEGORIES)
    for row in categories:
        assert EXPECTED_CATEGORIES[str(row["taxonomy_id"])] + "; grouping, not a finding" in str(
            row["display_label"]
        )
    assert reading["unique_factor_count"] == 4
    assert reading["placement_count"] == 4
    assert reading["classified_factor_count"] == 3
    assert reading["unclassified_factor_ids"] == ["factor-queue"]
    unused = reading["unmapped_category_ids"]
    assert is_array(unused)
    assert len(unused) == 4
    factors = [row for row in object_rows(reading["bindings"]) if row["kind"] == "factor"]
    assert len(factors) == len({row["canonical_id"] for row in factors}) == 4
    policy = next(row for row in factors if row["canonical_id"] == "factor-policy")
    placements = [
        row
        for row in object_rows(reading["relationships"])
        if row["kind"] == "candidate_factor_mapping" and row["from_id"] == policy["id"]
    ]
    assert {row["category_id"] for row in placements} == {
        "task",
        "organisational_management_cultural_factors",
    }
    assert len(object_rows(reading["bindings"])) == 25
    assert len(object_rows(reading["relationships"])) == 36
    profile = require_object(reading["source_profile"], context="source profile")
    assert profile["edition"] == "2024"
    assert profile["figure"] == 2
    assert profile["printed_page"] == 13
    assert profile["host_article_year"] == 2025
    assert profile["source_licence"] == "CC BY-NC-SA 4.0"
    assert verify_london_view(view)


def test_exact_account_wording_and_complete_provenance_are_separate_from_participant() -> None:
    source, spec = fixture()
    view = _project(source, spec)
    reading = _reading(view)
    assert reading["account_count"] == 3
    accounts = [row for row in object_rows(reading["bindings"]) if row["kind"] == "account"]
    assert len(accounts) == 3
    for binding in accounts:
        original = _statement(source, str(binding["canonical_id"]))
        assert str(original["text"]) in str(binding["display_label"])
        provenance = require_object(original["provenance"], context="provenance")
        assert canonical_bytes(provenance).decode("utf-8") in str(binding["display_label"])
        assert original["kind"] == "reported_account"
    explicit = next(row for row in accounts if row["canonical_id"] == "statement-context")
    assert explicit["participant_role_id"] == "role-participant"
    assert "role-facilitator" in str(explicit["display_label"])
    assert "Canonical record author; not inferred participant" in str(explicit["display_label"])
    assert "association unsupported or unspecified" in str(explicit["display_label"])
    assert reading["unsupported_attribution_account_ids"] == ["statement-context"]
    assert reading["unattributed_account_statement_ids"] == ["statement-peer", "statement-written"]
    assert reading["unassociated_account_statement_ids"] == ["statement-written"]
    written = next(row for row in accounts if row["canonical_id"] == "statement-written")
    assert "No selected interview association" in str(written["display_label"])
    assert "Participant association unspecified" in str(written["display_label"])
    assert "role-participant" in str(written["display_label"])
    assert not any(
        row["kind"] == "source_account" and row["to_id"] == written["id"]
        for row in object_rows(reading["relationships"])
    )
    source_ref = require_object(
        _statement(source, "statement-context")["provenance"], context="provenance"
    )["source_id"]
    assert (
        next(row for row in object_rows(source["sources"]) if row["source_id"] == source_ref)[
            "source_type"
        ]
        == "record"
    )


def test_question_association_is_not_answer_status_and_question_ids_have_separate_namespace() -> (
    None
):
    source, spec = fixture()
    reading = _reading(_project(source, spec))
    assert reading["questions_without_supplied_response_ids"] == ["question-support"]
    bindings = object_rows(reading["bindings"])
    question = next(row for row in bindings if row["question_id"] == "question-support")
    assert "No response association supplied in this overlay; actual answer status unknown" in str(
        question["display_label"]
    )
    assert "Question display does not establish that it was asked" in str(question["display_label"])
    interview = next(row for row in bindings if row["canonical_id"] == "review-interview-a")
    assert '"status":"complete"' in str(interview["display_label"])
    # The participant can author a supplied question without being a review-team member.
    assert "role-participant" in str(question["display_label"])
    same_named_question = next(row for row in bindings if row["question_id"] == "statement-context")
    account = next(row for row in bindings if row["canonical_id"] == "statement-context")
    assert same_named_question["id"] != account["id"]
    assert same_named_question["canonical_id"] is None
    responses = [
        row for row in object_rows(reading["relationships"]) if row["kind"] == "question_response"
    ]
    assert len(responses) == 2
    assert all(
        "not proof the question was asked or the account is true" in str(row["meaning"])
        for row in responses
    )
    assert not any(
        row["from_id"] == question["id"] and row["kind"] == "question_response"
        for row in object_rows(reading["relationships"])
    )


def test_withdrawal_contradiction_strength_recovery_and_unknown_support_remain_visible() -> None:
    source, spec = fixture()
    reading = _reading(_project(source, spec))
    labels = "\n".join(str(row["display_label"]) for row in object_rows(reading["bindings"]))
    for marker in (
        "kind: reported_account",
        "withdrawn: true",
        "source screening_state: excluded",
        "source late: true",
        "custody_state: withdrawn",
        "review_state: accepted",
        "review_state: withdrawn",
        "status: complete",
        "status: withdrawn",
        "declared contradicts",
        "kind: protective",
        "kind: strength",
        "Support needs, participant wishes, cultural arrangements, access and privilege remain unknown",
        "The team adjusted simulated care after the event",
        "category mapping is supplied classification, not method approval",
    ):
        assert marker in labels
    assert reading["canonical_record"] == source
    assert reading["method_spec"] == spec
    assert reading["unsupported_membership_count"] == 1
    assert reading["unsupported_alternative_count"] == 1
    contexts = [row for row in object_rows(reading["bindings"]) if row["kind"] == "context"]
    assert {row["canonical_id"] for row in contexts} == {
        "statement-good-care",
        "statement-recovery",
        "statement-support",
    }
    for field in (
        "findings_promoted",
        "causal_effect_estimated",
        "chronology_inferred",
        "preferred_account_inferred",
        "participant_identity_verified",
        "consent_inferred",
        "access_permission_inferred",
        "privilege_inferred",
        "cultural_approval_inferred",
        "support_completion_inferred",
        "method_approval_inferred",
        "process_approval_inferred",
        "audience_release_authorized",
    ):
        assert reading[field] is False


def test_alternatives_do_not_rewrite_canonical_disagreements_or_create_preference() -> None:
    source, spec = fixture()
    reading = _reading(_project(source, spec))
    original_relations = object_rows(source["relationships"])
    edges = object_rows(reading["relationships"])
    canonical = [row for row in edges if row["kind"] == "canonical_relationship"]
    assert reading["canonical_relationship_count"] == len(canonical) == 4
    for row in canonical:
        index = row["canonical_relationship_index"]
        assert isinstance(index, int)
        original = original_relations[index]
        assert row["from_canonical_id"] == original["from_id"]
        assert row["to_canonical_id"] == original["to_id"]
        assert str(original["relation"]) in str(row["meaning"])
        assert str(original["rationale"]) in str(row["meaning"])
    alternatives = [row for row in edges if row["kind"] == "alternative"]
    assert len(alternatives) == 2
    assert all(
        "no forced preference, contradiction, chronology or causal order" in str(row["meaning"])
        for row in alternatives
    )
    assert all(row["canonical_relationship_index"] is None for row in alternatives)
    changed_spec = deepcopy(spec)
    supplied = object_rows(changed_spec["alternatives"])
    supplied[0]["from_id"], supplied[0]["to_id"] = supplied[0]["to_id"], supplied[0]["from_id"]
    changed_spec["questions"] = list(reversed(object_rows(changed_spec["questions"])))
    changed = _reading(_project(source, changed_spec))
    assert changed["canonical_record"] == reading["canonical_record"]
    assert changed["account_count"] == 3
    assert changed["unique_factor_count"] == 4
    assert changed["preferred_account_inferred"] is False
    assert changed["chronology_inferred"] is False
    assert changed["causal_effect_estimated"] is False


def test_participant_association_changes_only_the_declared_association_and_not_source_words() -> (
    None
):
    source, spec = fixture()
    original_source = deepcopy(source)
    first = _project(source, spec)
    changed_spec = deepcopy(spec)
    object_rows(changed_spec["accounts"])[0]["participant_role_id"] = "role-owner"
    changed = _project(source, changed_spec)
    assert _reading(changed)["canonical_record"] == original_source
    assert _reading(first)["canonical_record"] == original_source
    assert first["input_fingerprint"] != changed["input_fingerprint"]
    account = next(
        row
        for row in object_rows(_reading(changed)["bindings"])
        if row["canonical_id"] == "statement-context"
    )
    assert account["participant_role_id"] == "role-owner"
    original = _statement(source, "statement-context")
    assert str(original["text"]) in str(account["display_label"])
    assert canonical_bytes(original["provenance"]).decode("utf-8") in str(account["display_label"])
    assert _reading(changed)["participant_identity_verified"] is False
    # A real supplied basis is retained, but still cannot authenticate the association.
    object_rows(changed_spec["accounts"])[0]["attribution_basis_statement_ids"] = [
        "statement-good-care"
    ]
    supported = _reading(_project(source, changed_spec))
    assert supported["unsupported_attribution_account_ids"] == []
    assert supported["participant_identity_verified"] is False
    association_label = next(
        row["display_label"]
        for row in object_rows(supported["bindings"])
        if row["canonical_id"] == "statement-context"
    )
    assert "Supplied participant-attribution basis" in str(association_label)


def test_written_accounts_need_no_interview_and_one_account_can_be_in_multiple_reviews() -> None:
    source, spec = fixture()
    spec["interview_review_ids"] = []
    spec["questions"] = []
    independent = _reading(_project(source, spec))
    assert independent["interview_count"] == 0
    assert independent["unassociated_account_statement_ids"] == [
        "statement-context",
        "statement-peer",
        "statement-written",
    ]
    assert not any(
        row["kind"] == "source_account" for row in object_rows(independent["relationships"])
    )
    assert not any(row["kind"] == "interview" for row in object_rows(independent["bindings"]))
    assert independent["canonical_record"] == source
    source, spec = fixture()
    second_review = object_rows(source["reviews"])[1]
    second_review["statement_ids"] = ["statement-peer", "statement-context"]
    object_rows(spec["questions"])[2]["response_statement_ids"] = ["statement-context"]
    shared = _reading(_project(source, spec))
    account_nodes = [
        row for row in object_rows(shared["bindings"]) if row["canonical_id"] == "statement-context"
    ]
    assert len(account_nodes) == 1
    assert shared["account_count"] == 3
    account_edges = [
        row
        for row in object_rows(shared["relationships"])
        if row["kind"] == "source_account" and row["to_id"] == account_nodes[0]["id"]
    ]
    assert len(account_edges) == 2
    assert {row["from_canonical_id"] for row in account_edges} == {
        "review-interview-a",
        "review-interview-b",
    }


def test_different_authors_can_supply_competing_mappings_and_alternatives_without_consensus() -> (
    None
):
    source, spec = fixture()
    memberships = object_rows(spec["memberships"])
    other_mapping = deepcopy(memberships[0])
    other_mapping["author_role_id"] = "role-owner"
    other_mapping["uncertainty"] = "This author does not treat the category choice as established."
    spec["memberships"] = [*memberships, other_mapping]
    alternatives = object_rows(spec["alternatives"])
    other_alternative = deepcopy(alternatives[0])
    other_alternative["author_role_id"] = "role-owner"
    other_alternative["from_id"], other_alternative["to_id"] = (
        other_alternative["to_id"],
        other_alternative["from_id"],
    )
    spec["alternatives"] = [*alternatives, other_alternative]
    reading = _reading(_project(source, spec))
    assert reading["unique_factor_count"] == 4
    assert reading["classified_factor_count"] == 3
    assert reading["placement_count"] == 5
    assert reading["alternative_count"] == 3
    assert reading["account_count"] == 3
    assert reading["preferred_account_inferred"] is False
    alternatives_shown = [
        row for row in object_rows(reading["relationships"]) if row["kind"] == "alternative"
    ]
    assert {row["author_role_id"] for row in alternatives_shown} == {
        "role-facilitator",
        "role-reviewer",
        "role-owner",
    }


def test_empty_selection_keeps_framework_and_question_only_view_does_not_infer_an_answer() -> None:
    source, spec = _minimal()
    empty = _reading(_project(source, spec))
    assert len(object_rows(empty["bindings"])) == 9
    assert len(object_rows(empty["relationships"])) == 8
    assert empty["account_count"] == 0
    unused = empty["unmapped_category_ids"]
    assert is_array(unused)
    assert len(unused) == 8
    spec["interview_review_ids"] = ["review-interview-a"]
    spec["questions"] = [
        {
            "id": "question-only",
            "text": "What remains unknown in this synthetic review?",
            "interview_review_id": "review-interview-a",
            "author_role_id": "role-facilitator",
            "response_statement_ids": [],
        }
    ]
    question_only = _reading(_project(source, spec))
    assert question_only["account_count"] == 0
    assert question_only["questions_without_supplied_response_ids"] == ["question-only"]
    assert question_only["process_approval_inferred"] is False


@pytest.mark.parametrize(
    "case",
    [
        "wrong_schema",
        "wrong_problem_type",
        "unknown_problem",
        "wrong_review_type",
        "unknown_review",
        "non_interview_review",
        "duplicate_review",
        "unknown_account",
        "wrong_account_type",
        "reported_account_promoted",
        "duplicate_account",
        "account_problem_overlap",
        "wrong_participant_type",
        "unknown_participant",
        "wrong_attribution_basis",
        "duplicate_attribution_basis",
        "context_account_overlap",
        "context_problem_overlap",
        "context_is_account",
        "wrong_context_type",
        "duplicate_context",
        "duplicate_question",
        "blank_question",
        "unknown_question_review",
        "unselected_question_review",
        "wrong_question_author",
        "unknown_question_author",
        "response_other_interview",
        "response_unassociated_written",
        "response_not_account",
        "duplicate_response",
        "wrong_response_type",
        "wrong_factor_type",
        "unknown_factor",
        "duplicate_factor",
        "unselected_membership_factor",
        "historical_category",
        "unknown_category",
        "duplicate_membership",
        "wrong_mapping_author",
        "wrong_mapping_basis",
        "duplicate_mapping_basis",
        "blank_mapping_uncertainty",
        "null_mapping_uncertainty",
        "unknown_alternative",
        "self_alternative",
        "mixed_alternative",
        "duplicate_alternative",
        "reversed_duplicate_alternative",
        "wrong_alternative_author",
        "wrong_alternative_basis",
    ],
)
def test_invalid_shapes_and_typed_source_links_are_rejected(case: str) -> None:
    source, spec = fixture()
    accounts = object_rows(spec["accounts"])
    questions = object_rows(spec["questions"])
    memberships = object_rows(spec["memberships"])
    alternatives = object_rows(spec["alternatives"])
    if case == "wrong_schema":
        spec["schema_version"] = "london-2004-1"
    elif case == "wrong_problem_type":
        spec["problem_statement_id"] = "factor-policy"
    elif case == "unknown_problem":
        spec["problem_statement_id"] = "missing"
    elif case == "wrong_review_type":
        spec["interview_review_ids"] = ["statement-context"]
    elif case == "unknown_review":
        spec["interview_review_ids"] = ["missing"]
    elif case == "non_interview_review":
        object_rows(source["reviews"])[0]["review_type"] = "huddle"
    elif case == "duplicate_review":
        spec["interview_review_ids"] = ["review-interview-a", "review-interview-a"]
    elif case == "unknown_account":
        accounts[0]["statement_id"] = "missing"
    elif case == "wrong_account_type":
        accounts[0]["statement_id"] = "factor-policy"
    elif case == "reported_account_promoted":
        _statement(source, "statement-context")["kind"] = "observed_fact"
    elif case == "duplicate_account":
        spec["accounts"] = [*accounts, deepcopy(accounts[0])]
    elif case == "account_problem_overlap":
        spec["problem_statement_id"] = "statement-context"
    elif case == "wrong_participant_type":
        accounts[0]["participant_role_id"] = "statement-policy"
    elif case == "unknown_participant":
        accounts[0]["participant_role_id"] = "missing"
    elif case == "wrong_attribution_basis":
        accounts[0]["attribution_basis_statement_ids"] = ["evidence-policy"]
    elif case == "duplicate_attribution_basis":
        accounts[0]["attribution_basis_statement_ids"] = ["statement-policy", "statement-policy"]
    elif case == "context_account_overlap":
        spec["context_statement_ids"] = ["statement-context"]
    elif case == "context_problem_overlap":
        spec["context_statement_ids"] = ["statement-outcome"]
    elif case == "context_is_account":
        spec["context_statement_ids"] = ["statement-written"]
        spec["accounts"] = accounts[:2]
    elif case == "wrong_context_type":
        spec["context_statement_ids"] = ["factor-policy"]
    elif case == "duplicate_context":
        spec["context_statement_ids"] = ["statement-good-care", "statement-good-care"]
    elif case == "duplicate_question":
        spec["questions"] = [*questions, deepcopy(questions[0])]
    elif case == "blank_question":
        questions[0]["text"] = " "
    elif case == "unknown_question_review":
        questions[0]["interview_review_id"] = "missing"
    elif case == "unselected_question_review":
        spec["interview_review_ids"] = ["review-interview-a"]
    elif case == "wrong_question_author":
        questions[0]["author_role_id"] = "statement-policy"
    elif case == "unknown_question_author":
        questions[0]["author_role_id"] = "missing"
    elif case == "response_other_interview":
        questions[0]["response_statement_ids"] = ["statement-peer"]
    elif case == "response_unassociated_written":
        questions[0]["response_statement_ids"] = ["statement-written"]
    elif case == "response_not_account":
        questions[0]["response_statement_ids"] = ["statement-good-care"]
    elif case == "duplicate_response":
        questions[0]["response_statement_ids"] = ["statement-context", "statement-context"]
    elif case == "wrong_response_type":
        questions[0]["response_statement_ids"] = ["factor-policy"]
    elif case == "wrong_factor_type":
        spec["factor_ids"] = ["statement-policy"]
    elif case == "unknown_factor":
        spec["factor_ids"] = ["missing"]
    elif case == "duplicate_factor":
        spec["factor_ids"] = ["factor-policy", "factor-policy"]
    elif case == "unselected_membership_factor":
        spec["factor_ids"] = ["factor-policy"]
    elif case == "historical_category":
        memberships[0]["category_id"] = "task_and_technology"
    elif case == "unknown_category":
        memberships[0]["category_id"] = "new_category"
    elif case == "duplicate_membership":
        spec["memberships"] = [*memberships, deepcopy(memberships[0])]
    elif case == "wrong_mapping_author":
        memberships[0]["author_role_id"] = "statement-policy"
    elif case == "wrong_mapping_basis":
        memberships[0]["basis_statement_ids"] = ["evidence-policy"]
    elif case == "duplicate_mapping_basis":
        memberships[0]["basis_statement_ids"] = ["statement-context", "statement-context"]
    elif case == "blank_mapping_uncertainty":
        memberships[0]["uncertainty"] = " "
    elif case == "null_mapping_uncertainty":
        memberships[0]["uncertainty"] = None
    elif case == "unknown_alternative":
        alternatives[0]["to_id"] = "missing"
    elif case == "self_alternative":
        alternatives[0]["to_id"] = alternatives[0]["from_id"]
    elif case == "mixed_alternative":
        alternatives[0]["to_id"] = "factor-policy"
    elif case == "duplicate_alternative":
        spec["alternatives"] = [*alternatives, deepcopy(alternatives[0])]
    elif case == "reversed_duplicate_alternative":
        duplicate = deepcopy(alternatives[0])
        duplicate["from_id"], duplicate["to_id"] = duplicate["to_id"], duplicate["from_id"]
        spec["alternatives"] = [*alternatives, duplicate]
    elif case == "wrong_alternative_author":
        alternatives[0]["author_role_id"] = "source-policy"
    elif case == "wrong_alternative_basis":
        alternatives[0]["basis_statement_ids"] = ["review-interview-a"]
    with pytest.raises(ValueError):
        _project(source, spec)


@pytest.mark.parametrize(
    "field",
    [
        "consent",
        "release_to_audience",
        "verified_identity",
        "approved_method",
        "approve_process",
        "privileged",
        "cultural_approval",
        "resolved",
        "chosen_account",
        "causal_order",
    ],
)
def test_no_permission_or_resolution_workflow_fields_are_admitted(field: str) -> None:
    source, spec = fixture()
    spec[field] = True
    with pytest.raises(ValueError, match="specification fields"):
        _project(source, spec)
    source, spec = fixture()
    object_rows(spec["accounts"])[0][field] = True
    with pytest.raises(ValueError, match="account fields"):
        _project(source, spec)
    source, spec = fixture()
    object_rows(spec["questions"])[0][field] = True
    with pytest.raises(ValueError, match="question fields"):
        _project(source, spec)


MALFORMED_CASES: list[tuple[str, object]] = [
    ("accounts", None),
    ("accounts", ["not an object"]),
    ("accounts", [{"statement_id": "statement-context"}]),
    ("questions", "not an array"),
    ("questions", [{}]),
    ("interview_review_ids", "review-interview-a"),
    ("memberships", [{}]),
    ("alternatives", [{}]),
    ("factor_ids", False),
    ("context_statement_ids", [None]),
]


@pytest.mark.parametrize(("field", "value"), MALFORMED_CASES)
def test_malformed_rows_and_collections_fail(field: str, value: object) -> None:
    source, spec = fixture()
    spec[field] = value
    with pytest.raises(ValueError):
        _project(source, spec)


def _contexts_fixture(
    count: int, wording: str = "Bounded synthetic context."
) -> tuple[JsonObject, JsonObject]:
    source, spec = _minimal()
    template = _statement(source, "statement-queue")
    statements = object_rows(source["statements"])
    identities: list[str] = []
    for index in range(count):
        row = deepcopy(template)
        identity = f"context-{index:03d}"
        identities.append(identity)
        row.update(statement_id=identity, text=wording)
        statements.append(row)
    source["statements"] = statements
    spec["context_statement_ids"] = identities
    return source, spec


def _questions_fixture(count: int) -> tuple[JsonObject, JsonObject]:
    source, spec = fixture()
    spec["interview_review_ids"] = ["review-interview-a"]
    spec["accounts"] = object_rows(spec["accounts"])[:1]
    spec["context_statement_ids"] = []
    spec["factor_ids"] = []
    spec["memberships"] = []
    spec["alternatives"] = []
    spec["questions"] = [
        {
            "id": f"question-{index:03d}",
            "text": "What was supplied in this synthetic account?",
            "interview_review_id": "review-interview-a",
            "author_role_id": "role-facilitator",
            "response_statement_ids": ["statement-context"],
        }
        for index in range(count)
    ]
    return source, spec


def test_all_nodes_and_all_edge_types_share_the_existing_graph_budget() -> None:
    source, spec = _contexts_fixture(151)
    maximum_nodes = _reading(_project(source, spec))
    assert len(object_rows(maximum_nodes["bindings"])) == 160
    source, spec = _contexts_fixture(152)
    with pytest.raises(ValueError, match="shared node or relationship"):
        _project(source, spec)
    source, spec = _questions_fixture(123)
    maximum_edges = _reading(_project(source, spec))
    assert len(object_rows(maximum_edges["relationships"])) == 256
    source, spec = _questions_fixture(124)
    with pytest.raises(ValueError, match="shared node or relationship"):
        _project(source, spec)
    source, spec = _questions_fixture(122)
    spec["accounts"] = [
        *object_rows(spec["accounts"]),
        {
            "statement_id": "statement-written",
            "participant_role_id": None,
            "attribution_basis_statement_ids": [],
        },
    ]
    bounded_alternative: JsonObject = {
        "from_id": "statement-context",
        "to_id": "statement-written",
        "author_role_id": "role-facilitator",
        "basis_statement_ids": [],
    }
    spec["alternatives"] = [bounded_alternative]
    source["relationships"] = [
        *object_rows(source["relationships"]),
        {
            "from_id": "statement-context",
            "relation": "contradicts",
            "to_id": "statement-written",
            "rationale": "Synthetic declared alternative-account difference.",
        },
    ]
    maximum_mixed = _reading(_project(source, spec))
    assert len(object_rows(maximum_mixed["relationships"])) == 256
    spec["alternatives"] = [
        *object_rows(spec["alternatives"]),
        {
            "from_id": "statement-written",
            "to_id": "statement-context",
            "author_role_id": "role-reviewer",
            "basis_statement_ids": [],
        },
    ]
    with pytest.raises(ValueError, match="shared node or relationship"):
        _project(source, spec)
    source, spec = _questions_fixture(123)
    spec["factor_ids"] = ["factor-policy"]
    spec["memberships"] = [
        {
            "factor_id": "factor-policy",
            "category_id": "task",
            "author_role_id": "role-reviewer",
            "basis_statement_ids": ["statement-context"],
        }
    ]
    with pytest.raises(ValueError, match="shared node or relationship"):
        _project(source, spec)


def test_complete_labels_sources_and_row_arrays_fail_instead_of_being_shortened() -> None:
    source, spec = fixture()
    object_rows(spec["questions"])[0]["text"] = "q" * 4096
    with pytest.raises(ValueError, match="London display label"):
        _project(source, spec)
    source, spec = fixture()
    provenance = require_object(
        _statement(source, "statement-context")["provenance"], context="provenance"
    )
    provenance["model_involvement"] = "m" * 4096
    with pytest.raises(ValueError, match="bounded text"):
        _project(source, spec)
    source, spec = _contexts_fixture(16, "🧪" * 3000)
    with pytest.raises(ValueError, match="Mermaid source exceeds"):
        _project(source, spec)
    source, spec = fixture()
    question = object_rows(spec["questions"])[0]
    spec["questions"] = [deepcopy(question) for _ in range(161)]
    with pytest.raises(ValueError, match="bounded array"):
        _project(source, spec)
    source, spec = fixture()
    member = object_rows(spec["memberships"])[0]
    spec["memberships"] = [deepcopy(member) for _ in range(257)]
    with pytest.raises(ValueError, match="bounded array"):
        _project(source, spec)


def test_literal_source_fidelity_immutable_inputs_and_shared_admission_guards() -> None:
    source, spec = fixture()
    original = deepcopy((source, spec))
    expected_hash = fingerprint(source)
    view = _project(source, spec)
    assert (source, spec) == original
    assert view == _project(source, spec)
    assert "workstyle#58;plan#38;review" in str(view["mermaid"])
    source["version"] = 2
    object_rows(spec["accounts"])[0]["participant_role_id"] = None
    assert verify_london_view(view)
    with pytest.raises(ValueError, match="fingerprint mismatch"):
        project_london(source, spec, expected_fingerprint=expected_hash)
    with pytest.raises(ValueError, match="only generated_synthetic"):
        project_london(
            source, spec, expected_fingerprint=fingerprint(source), data_class="clinical"
        )
    source["privacy_mode"] = "approved_cloud"
    with pytest.raises(ValueError, match="fully_local"):
        project_london(source, spec, expected_fingerprint=fingerprint(source))


def test_exact_replay_rejects_rehashed_account_promotion_and_permission_claims() -> None:
    source, spec = fixture()
    original = _project(source, spec)
    assert verify_london_view(original)
    for field, value in (
        ("method", "other"),
        ("profile", "london-2004"),
        ("data_class", "clinical"),
        ("mermaid", "flowchart TB\n"),
        ("schema_version", "other"),
        ("extra", "new"),
    ):
        changed: JsonObject = {**deepcopy(original), field: value}
        assert not verify_london_view(_rehash(changed))
    reading_changes: JsonObject = {
        "findings_promoted": True,
        "participant_identity_verified": True,
        "consent_inferred": 0,
        "audience_release_authorized": True,
        "process_approval_inferred": True,
        "method_approval_inferred": True,
        "support_completion_inferred": True,
        "preferred_account_inferred": True,
        "questions_without_supplied_response_ids": [],
        "unassociated_account_statement_ids": [],
        "unique_factor_count": 8,
    }
    for field, value in reading_changes.items():
        changed = deepcopy(original)
        _reading(changed)[field] = value
        assert not verify_london_view(_rehash(changed))
    changed = deepcopy(original)
    source_record = require_object(_reading(changed)["canonical_record"], context="source")
    _statement(source_record, "statement-context")["kind"] = "observed_fact"
    assert not verify_london_view(_rehash(changed))
    changed = deepcopy(original)
    account = next(
        row for row in object_rows(_reading(changed)["bindings"]) if row["kind"] == "account"
    )
    account["display_label"] = "Verified participant account accepted as fact"
    assert not verify_london_view(_rehash(changed))
    changed = deepcopy(original)
    object_rows(_reading(changed)["relationships"])[-1]["meaning"] = "Preferred causal explanation"
    assert not verify_london_view(_rehash(changed))
    changed = deepcopy(original)
    object_rows(_reading(changed)["relationships"])[-1]["to_id"] = "n0"
    assert not verify_london_view(_rehash(changed))
    changed = deepcopy(original)
    require_object(_reading(changed)["source_profile"], context="source profile")[
        "source_licence"
    ] = "CC0"
    assert not verify_london_view(_rehash(changed))
    assert not verify_london_view({})
    assert not verify_london_view(None)


def test_required_committed_fixture_is_the_actual_complete_python_projection() -> None:
    path = (
        Path(__file__).parents[1]
        / "packages/mermaid-investigation-diagrams/examples/canonical/london_2024.json"
    )
    fixture_view = require_object(
        json.loads(path.read_text("utf-8")), context="London browser fixture"
    )
    source, spec = fixture()
    assert canonical_bytes(fixture_view) == canonical_bytes(_project(source, spec))
    assert verify_london_view(fixture_view)
    reading = _reading(fixture_view)
    assert reading["account_count"] == 3
    assert reading["unassociated_account_statement_ids"] == ["statement-written"]
    assert reading["unattributed_account_statement_ids"] == ["statement-peer", "statement-written"]
    assert reading["questions_without_supplied_response_ids"] == ["question-support"]
    assert reading["unique_factor_count"] == 4
    assert reading["placement_count"] == 4
    assert reading["classified_factor_count"] == 3
    assert reading["alternative_count"] == 2
    assert len([row for row in object_rows(reading["bindings"]) if row["kind"] == "category"]) == 8
