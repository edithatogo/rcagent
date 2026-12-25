"""Synthetic lexical linking controls; no clinical terminology or model inference."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace

import pytest

from tests.test_decision_model_contract_matrix import (
    choice_decision,
    decision_payload,
    sample_decision,
)
from tools import decision_model_contracts as dm
from tools.decision_linking import NIL_ID, lexical_candidates, recall_at_k
from tools.evidence_core import fingerprint
from tools.json_shapes import JsonObject, is_array, require_object
from tools.retrieval_system import (
    RetrievalManifest,
    RetrievalUnit,
    canonical_hash,
    content_checksum,
)


def _corpus() -> RetrievalManifest:
    units: list[RetrievalUnit] = []
    for identifier, content, status in (
        ("alpha", "amber vector", "current"),
        ("beta", "amber rotor", "current"),
        ("gamma", "azure rotor", "current"),
        ("retired", "obsolete gear", "superseded"),
    ):
        units.append(
            {
                "id": identifier,
                "source": "generated://linking/" + identifier,
                "authority": "authored synthetic controls",
                "jurisdiction": "not clinical",
                "rights": "generated",
                "rights_basis": {
                    "kind": "generated_origin",
                    "evidence": "authored for deterministic software controls",
                },
                "version": "synthetic-1",
                "timestamp": "2026-12-20T00:00:00Z",
                "location": {"kind": "section", "section": identifier},
                "transformation": ["authored synthetic text"],
                "compartment": "public",
                "status": status,
                "content": content,
                "checksum": content_checksum(content),
                "retention": "retain with test evidence",
            }
        )
    return {
        "schema_version": "1.0",
        "corpus_id": "synthetic-linking",
        "compartment": "public",
        "units": units,
    }


def _candidates(query: str = "amber", *, k: int = 2) -> JsonObject:
    corpus = _corpus()
    return lexical_candidates(corpus, query, release_hash=fingerprint(corpus), k=k)


def _objects(value: object) -> list[JsonObject]:
    assert is_array(value)
    return [require_object(item, context="test object") for item in value]


def test_lexical_candidates_freeze_source_order_descriptions_and_release() -> None:
    frozen = _candidates()
    assert frozen == _candidates()
    assert frozen["status"] == "ready"
    assert frozen["candidates"] == [
        {"candidate_id": "alpha", "description": "amber vector"},
        {"candidate_id": "beta", "description": "amber rotor"},
        {"candidate_id": NIL_ID, "description": "No matching concept in this release."},
    ]
    assert frozen["candidate_set_hash"] == fingerprint(frozen["candidates"])
    assert frozen["ontology_release_hash"] == fingerprint(_corpus())
    receipt = require_object(frozen["retrieval_receipt"], context="retrieval")
    hits = _objects(receipt["results"])
    assert [hit["unit_id"] for hit in hits] == ["alpha", "beta"]
    assert hits[0]["source"] == "generated://linking/alpha"
    assert hits[0]["version"] == "synthetic-1"
    assert hits[0]["rights"] == "generated"
    assert hits[0]["checksum"] == content_checksum("amber vector")
    assert isinstance(hits[0]["score"], float)
    assert receipt["receipt_sha256"] == canonical_hash(
        {key: value for key, value in receipt.items() if key != "receipt_sha256"}
    )


def test_empty_retrieval_abstains_without_claiming_nil() -> None:
    for query in ("ambr", "obsolete", "quartz"):
        frozen = _candidates(query)
        assert frozen["status"] == "abstained"
        assert frozen["reason"] == "empty_retrieval"
        assert frozen["candidates"] == []
        assert frozen["candidate_set_hash"] == fingerprint([])


def test_existing_dm02_choice_accepts_frozen_candidates_and_preserves_order_binding() -> None:
    frozen = _candidates()
    request, result, capability, context = sample_decision()
    context = choice_decision(request, result, context)
    question = _objects(request["questions"])[0]
    for field in ("candidates", "candidate_set_hash", "ontology_release_hash"):
        question[field] = frozen[field]
    context = replace(
        context,
        trusted_candidate_sets={"q-other": str(frozen["candidate_set_hash"])},
        ontology_release_hash=str(frozen["ontology_release_hash"]),
    )
    payload = decision_payload(result)
    payload["probabilities"] = {"alpha": 0.6, "beta": 0.3, NIL_ID: 0.1}
    payload["selected_ids"] = ["alpha"]
    assert dm.validate_request(request, context, capability) == []
    assert dm.validate_result(result, request, context, capability) == []
    question["candidates"] = list(reversed(_objects(question["candidates"])))
    assert "choice.candidate_hash" in dm.validate_request(request, context, capability)


def test_explicit_nil_is_a_candidate_and_invented_codes_are_rejected() -> None:
    frozen = _candidates()
    request, result, capability, context = sample_decision()
    context = choice_decision(request, result, context)
    question = _objects(request["questions"])[0]
    for field in ("candidates", "candidate_set_hash", "ontology_release_hash"):
        question[field] = frozen[field]
    context = replace(
        context,
        trusted_candidate_sets={"q-other": str(frozen["candidate_set_hash"])},
        ontology_release_hash=str(frozen["ontology_release_hash"]),
    )
    payload = decision_payload(result)
    payload["probabilities"] = {"alpha": 0.1, "beta": 0.1, NIL_ID: 0.8}
    payload["selected_ids"] = [NIL_ID]
    payload["nil_reason"] = "authored synthetic no-match response"
    assert dm.validate_result(result, request, context, capability) == []
    payload["selected_ids"] = ["invented-code"]
    assert dm.validate_result(result, request, context, capability)


@pytest.mark.parametrize("k", [0, 32, True])
def test_candidate_budget_preserves_room_for_nil(k: int) -> None:
    with pytest.raises(ValueError, match="k"):
        _candidates(k=k)


def test_changed_release_rejected_before_candidate_generation() -> None:
    corpus = _corpus()
    release_hash = fingerprint(corpus)
    corpus["units"][0]["version"] = "synthetic-2"
    with pytest.raises(ValueError, match="release"):
        lexical_candidates(corpus, "amber", release_hash=release_hash, k=2)


@pytest.mark.parametrize("mutation", ["version", "rights", "compartment", "reserved", "long"])
def test_unadmitted_or_incompatible_corpus_rejected(mutation: str) -> None:
    corpus = _corpus()
    unit = corpus["units"][0]
    if mutation == "version":
        unit["version"] = "another-release"
    elif mutation == "rights":
        unit["rights"] = "restricted"
    elif mutation == "compartment":
        corpus["compartment"] = "governed_private"
        for item in corpus["units"]:
            item["compartment"] = "governed_private"
    elif mutation == "reserved":
        unit["id"] = NIL_ID
    else:
        unit["content"] = "x" * 513
        unit["checksum"] = content_checksum(unit["content"])
    with pytest.raises(ValueError):
        lexical_candidates(corpus, "amber", release_hash=fingerprint(corpus), k=2)


def test_recall_retains_retrieval_loss_missing_attempts_and_nil_denominators() -> None:
    report = recall_at_k(
        _corpus(),
        {
            "exact": ("azure", "gamma"),
            "truncated": ("amber", "beta"),
            "typo": ("ambr", "alpha"),
            "nil": ("quartz", None),
            "missing": ("azure", "gamma"),
        },
        {
            "exact": _candidates("azure", k=1),
            "truncated": _candidates("amber", k=1),
            "typo": _candidates("ambr", k=1),
            "nil": _candidates("quartz", k=1),
        },
        release_hash=fingerprint(_corpus()),
        k=1,
    )
    assert report["planned"] == 5
    assert report["non_nil_references"] == 4
    assert report["nil_references"] == 1
    assert report["retrieved_gold"] == 1
    assert report["retrieval_lost"] == 2
    assert report["not_recalled"] == 3
    assert report["unavailable"] == 1
    assert report["invalid"] == 0
    assert report["recall_at_k"] == 0.25
    assert report["reranking"] == "not_run"
    cases = _objects(report["cases"])
    assert [case["case_id"] for case in cases] == ["exact", "truncated", "typo", "nil", "missing"]
    assert cases[2]["status"] == "abstained"
    assert cases[3]["gold_rank"] is None
    assert cases[4]["status"] == "unavailable"


def test_known_retrieval_gap_is_retained_and_k_change_is_explicit() -> None:
    one = recall_at_k(
        _corpus(),
        {"case": ("amber", "beta")},
        {"case": _candidates(k=1)},
        release_hash=fingerprint(_corpus()),
        k=1,
    )
    two = recall_at_k(
        _corpus(),
        {"case": ("amber", "beta")},
        {"case": _candidates(k=2)},
        release_hash=fingerprint(_corpus()),
        k=2,
    )
    assert one["recall_at_k"] == 0.0
    assert two["recall_at_k"] == 1.0
    assert _objects(two["cases"])[0]["gold_rank"] == 2


@pytest.mark.parametrize("mutation", ["candidates", "edition", "k", "receipt"])
def test_invalid_frozen_attempt_stays_in_denominator(mutation: str) -> None:
    frozen = deepcopy(_candidates(k=1))
    if mutation == "candidates":
        frozen["candidates"] = []
    elif mutation == "edition":
        frozen["ontology_release_hash"] = fingerprint("another-release")
    elif mutation == "k":
        frozen["k"] = 2
    else:
        receipt = require_object(frozen["retrieval_receipt"], context="retrieval")
        receipt["receipt_sha256"] = "0" * 64
    report = recall_at_k(
        _corpus(),
        {"case": ("amber", "alpha")},
        {"case": frozen},
        release_hash=fingerprint(_corpus()),
        k=1,
    )
    assert report["invalid"] == 1
    assert report["non_nil_references"] == 1
    assert report["recall_at_k"] == 0.0


def test_nil_only_and_empty_reference_sets_do_not_invent_recall() -> None:
    reference_sets: tuple[dict[str, tuple[str, str | None]], ...] = (
        {},
        {"nil": ("quartz", None)},
    )
    for references in reference_sets:
        report = recall_at_k(_corpus(), references, {}, release_hash=fingerprint(_corpus()), k=1)
        assert report["recall_at_k"] is None
    with pytest.raises(ValueError, match="unexpected"):
        recall_at_k(_corpus(), {}, {"extra": None}, release_hash=fingerprint(_corpus()), k=1)


def test_k_changes_procedure_identity_even_when_the_candidates_are_unchanged() -> None:
    one = _candidates("azure", k=1)
    two = _candidates("azure", k=2)
    assert one["candidate_set_hash"] == two["candidate_set_hash"]
    assert one["candidate_procedure_sha256"] != two["candidate_procedure_sha256"]


@pytest.mark.parametrize("swap", ["relabelled_release", "swapped_receipt"])
def test_receipt_from_another_release_cannot_be_relabelled(swap: str) -> None:
    original = _candidates(k=1)
    other_corpus = _corpus()
    for unit in other_corpus["units"]:
        unit["version"] = "synthetic-2"
    foreign = lexical_candidates(other_corpus, "amber", release_hash=fingerprint(other_corpus), k=1)
    if swap == "relabelled_release":
        attempt = foreign
        attempt["ontology_release_hash"] = original["ontology_release_hash"]
    else:
        attempt = deepcopy(original)
        attempt["retrieval_receipt"] = foreign["retrieval_receipt"]
    report = recall_at_k(
        _corpus(),
        {"case": ("amber", "alpha")},
        {"case": attempt},
        release_hash=fingerprint(_corpus()),
        k=1,
    )
    assert report["invalid"] == 1
    assert report["not_recalled"] == 1
    assert report["recall_at_k"] == 0.0


@pytest.mark.parametrize("mutation", ["description", "hit", "query"])
def test_recomputed_hashes_do_not_replace_trusted_corpus_and_query(mutation: str) -> None:
    attempt = _candidates(k=1)
    if mutation == "description":
        _objects(attempt["candidates"])[0]["description"] = "different description"
        attempt["candidate_set_hash"] = fingerprint(attempt["candidates"])
    elif mutation == "hit":
        receipt = require_object(attempt["retrieval_receipt"], context="retrieval")
        _objects(receipt["results"])[0]["source"] = "generated://another-corpus/alpha"
        receipt["receipt_sha256"] = canonical_hash(
            {key: value for key, value in receipt.items() if key != "receipt_sha256"}
        )
    else:
        attempt = _candidates("azure", k=1)
    report = recall_at_k(
        _corpus(),
        {"case": ("amber", "alpha")},
        {"case": attempt},
        release_hash=fingerprint(_corpus()),
        k=1,
    )
    assert report["invalid"] == 1
    assert report["recall_at_k"] == 0.0


@pytest.mark.parametrize("expected", ["invented", "retired", NIL_ID])
def test_non_nil_reference_must_belong_to_current_release(expected: str) -> None:
    with pytest.raises(ValueError, match="current concept"):
        recall_at_k(
            _corpus(),
            {"case": ("amber", expected)},
            {},
            release_hash=fingerprint(_corpus()),
            k=1,
        )


def test_reference_plan_has_a_fixed_work_bound() -> None:
    references = {f"case-{index}": ("amber", "alpha") for index in range(65)}
    with pytest.raises(ValueError, match="64 cases"):
        recall_at_k(_corpus(), references, {}, release_hash=fingerprint(_corpus()), k=1)


@pytest.mark.parametrize("query", ["", "  ", "x" * 513])
def test_queries_are_bounded_even_when_the_attempt_is_unavailable(query: str) -> None:
    with pytest.raises(ValueError, match="query"):
        _candidates(query, k=1)
    with pytest.raises(ValueError, match="query"):
        recall_at_k(
            _corpus(),
            {"case": (query, "alpha")},
            {},
            release_hash=fingerprint(_corpus()),
            k=1,
        )


@pytest.mark.parametrize("field", ["k", "limit"])
def test_boolean_cannot_replace_integer_in_exact_replay(field: str) -> None:
    attempt = _candidates(k=1)
    if field == "k":
        attempt["k"] = True
    else:
        receipt = require_object(attempt["retrieval_receipt"], context="retrieval")
        receipt["limit"] = True
    report = recall_at_k(
        _corpus(),
        {"case": ("amber", "alpha")},
        {"case": attempt},
        release_hash=fingerprint(_corpus()),
        k=1,
    )
    assert report["invalid"] == 1
    assert report["non_nil_references"] == 1
    assert report["recall_at_k"] == 0.0


@pytest.mark.parametrize("value", [complex(1, 0), object()])
def test_non_json_attempt_retains_the_planned_denominator(value: object) -> None:
    attempt = _candidates(k=1)
    attempt["k"] = value
    report = recall_at_k(
        _corpus(),
        {"case": ("amber", "alpha")},
        {"case": attempt},
        release_hash=fingerprint(_corpus()),
        k=1,
    )
    assert report["invalid"] == 1
    assert report["non_nil_references"] == 1
    assert report["not_recalled"] == 1
    assert report["recall_at_k"] == 0.0


def test_circular_attempt_retains_the_planned_denominator() -> None:
    attempt = _candidates(k=1)
    attempt["cycle"] = attempt
    report = recall_at_k(
        _corpus(),
        {"case": ("amber", "alpha")},
        {"case": attempt},
        release_hash=fingerprint(_corpus()),
        k=1,
    )
    assert report["invalid"] == 1
    assert report["non_nil_references"] == 1
    assert report["recall_at_k"] == 0.0
