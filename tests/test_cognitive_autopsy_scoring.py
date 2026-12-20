"""Source, denominator and family-cluster checks for the synthetic CAW20-22 scorer."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest

from tools.cognitive_autopsy_scoring import score_cognitive_autopsy
from tools.evidence_core import fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, require_object

ERROR = "invalid or inadmissible cognitive autopsy scoring"
AVAILABLE = "2026-12-20T09:00:00Z"


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def array(value: object) -> list[object]:
    assert is_array(value)
    return value


def rows(value: object) -> list[JsonObject]:
    return [obj(row) for row in array(value)]


def decision(family: str) -> JsonObject:
    case_id = "synthetic-" + family
    sources: list[JsonObject] = []
    events: list[JsonObject] = []
    clocks: list[JsonObject] = []
    labels: list[JsonObject] = []
    entitlements: list[JsonObject] = []
    for eid, statement in (
        ("concern", f"[Family {family}] reported a concern."),
        ("fact", f"[Clinician {family}] documented a response."),
    ):
        text = statement + " Available: " + AVAILABLE
        digest = "sha256:" + sha256(text.encode()).hexdigest()
        sources.append(
            {
                "case_id": case_id,
                "id": eid,
                "version": 1,
                "state": "present",
                "content": text,
                "fingerprint": digest,
            }
        )
        span: JsonObject = {
            "case_id": case_id,
            "source_id": eid,
            "source_version": 1,
            "source_sha256": digest,
            "coordinate_system": "utf8-byte",
            "start_byte": 0,
            "end_byte": len(statement.encode()),
            "text": statement,
        }
        events.append({"id": eid, "evidence": span})
        clocks.append(
            {
                "id": eid + "-available",
                "event_id": eid,
                "kind": "availability",
                "recipient_id": "[Reviewer A]",
                "evidence": {
                    **span,
                    "start_byte": len((statement + " Available: ").encode()),
                    "end_byte": len(text.encode()),
                    "text": AVAILABLE,
                },
            }
        )
        labels.append(
            {
                "event_id": eid,
                "kind": "patient_family_concern" if eid == "concern" else "observation",
                "speaker_role": "family" if eid == "concern" else None,
            }
        )
        entitlements.append(
            {
                "source_id": eid,
                "source_version": 1,
                "recipient_id": "[Reviewer A]",
                "first_available_utc": AVAILABLE,
            }
        )
    return {
        "permitted_view": "synthetic-d3-decision-only",
        "recipient_id": "[Reviewer A]",
        "cutoff_utc": "2026-12-20T10:00:00Z",
        "timeline": {
            "case_id": case_id,
            "permitted_view": "synthetic-d2-timeline-only",
            "sources": sources,
            "events": events,
            "clocks": clocks,
            "relations": [],
            "amendments": [],
            "recipients": ["[Reviewer A]"],
        },
        "entitlements": entitlements,
        "labels": labels,
    }


def fixture(families: tuple[str, ...] = ("a", "b")) -> tuple[JsonObject, JsonObject, JsonObject]:
    slots: list[JsonObject] = []
    attempts: list[JsonObject] = []
    ratings: list[JsonObject] = []
    for index, family in enumerate(families):
        source = decision(family)
        packet = assemble_decision_packet(source)
        identity = "slot-" + str(index)
        slots.append(
            {
                "id": identity,
                "root_family_id": family,
                "error_set": "natural",
                "decision_case": source,
                "inventory": [
                    {
                        "id": event["event_id"],
                        "event_id": event["event_id"],
                        "evidence": event["evidence"],
                        "material": True,
                    }
                    for event in packet["events"]
                ],
            }
        )
        claims: list[JsonObject] = [
            {
                "id": "c",
                "text": "A documented concern is represented.",
                "evidence_event_ids": ["concern"],
            },
            {
                "id": "f",
                "text": "A documented response is represented.",
                "evidence_event_ids": ["fact"],
            },
            {
                "id": "x",
                "text": "An unsupported rationale is attributed.",
                "evidence_event_ids": ["fact"],
            },
        ]
        attempts.append(
            {
                "slot_id": identity,
                "view_fingerprint": packet["view_fingerprint"],
                "status": "completed",
                "claims": claims,
                "verifier_status": "completed",
                "decisions": [
                    {"claim_id": claim["id"], "action": "block" if claim["id"] == "x" else "retain"}
                    for claim in claims
                ],
            }
        )
        ratings.append(
            {
                "slot_id": identity,
                "ratings": [
                    {
                        "claim_id": claim["id"],
                        "claim_fingerprint": fingerprint(claim),
                        "support": "contradicted" if claim["id"] == "x" else "supported",
                        "covered_item_ids": []
                        if claim["id"] == "x"
                        else ["concern" if claim["id"] == "c" else "fact"],
                        "material_errors": ["unsupported_attribution"]
                        if claim["id"] == "x"
                        else [],
                    }
                    for claim in claims
                ],
            }
        )
    manifest: JsonObject = {
        "schema_version": "cognitive-autopsy-scoring-1.0",
        "data_class": "caller-declared-synthetic-only",
        "study_id": "synthetic-scoring-development",
        "reference_origin": "separately-authored-visible-development-fixture",
        "rubric": {
            "version": "synthetic-rubric-1",
            "reviewer_class": "agent-authored-synthetic",
            "adjudication_status": "author-labelled",
            "minimum_useful_coverage": 0.5,
            "bootstrap_seed": 19,
            "bootstrap_resamples": 200,
        },
        "slots": slots,
    }
    observations: JsonObject = {
        "schema_version": "cognitive-autopsy-score-observations-1.0",
        "provenance": {"kind": "fixture", "source_fingerprint": fingerprint({"authored": True})},
        "attempts": attempts,
    }
    judgements: JsonObject = {
        "observations_fingerprint": fingerprint(observations),
        "reviewer_class": "agent-authored-synthetic",
        "slots": ratings,
    }
    return manifest, observations, judgements


def score(manifest: JsonObject, observations: JsonObject, ratings: JsonObject) -> JsonObject:
    ratings["observations_fingerprint"] = fingerprint(observations)
    return score_cognitive_autopsy(
        manifest, observations, ratings, expected_fingerprint=fingerprint(manifest)
    )


def stratum(report: JsonObject, name: str = "natural") -> JsonObject:
    return obj(obj(report["strata"])[name])


def arm(report: JsonObject, name: str, group: str = "natural") -> JsonObject:
    return obj(obj(stratum(report, group)["arms"])[name])


def test_metrics_are_paired_and_source_bound() -> None:
    report = score(*fixture())
    generator, checked = arm(report, "generator"), arm(report, "generator_plus_verifier")
    assert generator["slots"] == 2
    assert generator["claims"] == 6
    assert generator["supported_claims"] == 4
    assert generator["material_error_or_unusable_slots"] == 2
    assert generator["documentary_material_omissions"] == 0
    assert checked["claims"] == checked["supported_claims"] == 4
    assert checked["supported_precision"] == checked["useful_coverage"] == 1
    assert checked["material_error_or_unusable_slots"] == 0
    assert checked["coverage_requirement_met"] is True
    verifier = obj(stratum(report)["verifier"])
    assert verifier["non_supported_claims_removed"] == 2
    assert (
        verifier["supported_claims_removed"]
        == verifier["false_block_rate"]
        == verifier["non_support_retention_rate"]
        == 0
    )
    assert report["model_executed"] is False
    assert report["clinical_qualification"] == "none"


def test_all_abstaining_verifier_cannot_gain_from_low_claim_error_alone() -> None:
    manifest, observations, ratings = fixture()
    for attempt in rows(observations["attempts"]):
        for item in rows(attempt["decisions"]):
            item["action"] = "abstain"
    report = score(manifest, observations, ratings)
    checked = arm(report, "generator_plus_verifier")
    assert checked["supported_precision"] is None
    assert checked["useful_coverage"] == 0
    assert checked["coverage_requirement_met"] is False
    assert checked["documentary_material_omissions"] == 4
    assert checked["material_error_or_unusable_slots"] == 2
    assert obj(stratum(report)["verifier"])["false_block_rate"] == 1


@pytest.mark.parametrize(
    "state", ["failed", "timeout", "cancelled", "invalid", "abstained", "unattempted"]
)
def test_noncompleted_slots_remain_in_denominators(state: str) -> None:
    manifest, observations, ratings = fixture()
    for attempt in rows(observations["attempts"]):
        attempt.update(status=state, claims=[], verifier_status="unattempted", decisions=[])
    for slot in rows(ratings["slots"]):
        slot["ratings"] = []
    report = score(manifest, observations, ratings)
    for name in ("generator", "generator_plus_verifier"):
        metrics = arm(report, name)
        assert (
            metrics["slots"]
            == metrics["unassessed_slots"]
            == metrics["material_error_or_unusable_slots"]
            == 2
        )
        assert metrics["useful_coverage"] == metrics["documentary_material_omissions"] == 0
        assert metrics["unassessed_material_items"] == 4
    assert len(array(report["attempt_ledger"])) == 2


def test_verifier_failure_withholds_outputs() -> None:
    manifest, observations, ratings = fixture()
    for attempt in rows(observations["attempts"]):
        attempt.update(verifier_status="timeout", decisions=[])
    report = score(manifest, observations, ratings)
    assert arm(report, "generator")["supported_claims"] == 4
    assert arm(report, "generator_plus_verifier")["unassessed_slots"] == 2
    verifier = obj(stratum(report)["verifier"])
    assert verifier["supported_claims_withheld_for_failure"] == 4
    assert verifier["false_block_rate"] is None


def test_natural_and_injected_denominators_are_separate() -> None:
    manifest, observations, ratings = fixture()
    rows(manifest["slots"])[1]["error_set"] = "injected"
    report = score(manifest, observations, ratings)
    assert set(obj(report["strata"])) == {"natural", "injected"}
    for group in ("natural", "injected"):
        assert arm(report, "generator", group)["slots"] == 1
        paired = obj(stratum(report, group)["paired"])
        assert paired["declared_families"] == 1
        assert paired["confidence_intervals"] is None


def test_bootstrap_resamples_families_and_is_deterministic() -> None:
    manifest, observations, ratings = fixture(("a", "a", "b"))
    rows(observations["attempts"])[2]["decisions"] = [
        {"claim_id": cid, "action": "retain"} for cid in ("c", "f", "x")
    ]
    report = score(manifest, observations, ratings)
    paired = obj(stratum(report)["paired"])
    assert paired["declared_families"] == 2
    assert paired["slots"] == 3
    assert paired["material_error_or_unusable_difference"] == -0.5
    assert obj(paired["confidence_intervals"])["material_error_or_unusable_difference"] == [
        -1.0,
        0.0,
    ]
    assert score(manifest, observations, ratings) == report
    assert (
        paired["interval_interpretation"]
        == "descriptive_for_caller_declared_families_not_population_qualification"
    )


@pytest.mark.parametrize("target", ["manifest", "observations", "claim", "view"])
def test_stale_bindings_rejected(target: str) -> None:
    manifest, observations, ratings = fixture()
    frozen = fingerprint(manifest)
    if target == "manifest":
        obj(manifest["rubric"])["version"] = "changed"
    elif target == "observations":
        obj(observations["provenance"])["kind"] = "supplied"
    elif target == "claim":
        rows(rows(observations["attempts"])[0]["claims"])[0]["text"] = "Changed claim."
        ratings["observations_fingerprint"] = fingerprint(observations)
    else:
        rows(observations["attempts"])[0]["view_fingerprint"] = fingerprint({"forged": True})
        ratings["observations_fingerprint"] = fingerprint(observations)
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score_cognitive_autopsy(manifest, observations, ratings, expected_fingerprint=frozen)


@pytest.mark.parametrize("target", ["slot", "attempt", "rating", "claim", "decision", "inventory"])
def test_duplicates_fail_closed(target: str) -> None:
    manifest, observations, ratings = fixture()
    values = {
        "slot": array(manifest["slots"]),
        "attempt": array(observations["attempts"]),
        "rating": array(rows(ratings["slots"])[0]["ratings"]),
        "claim": array(rows(observations["attempts"])[0]["claims"]),
        "decision": array(rows(observations["attempts"])[0]["decisions"]),
        "inventory": array(rows(manifest["slots"])[0]["inventory"]),
    }[target]
    values.append(deepcopy(values[0]))
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score(manifest, observations, ratings)


@pytest.mark.parametrize("target", ["attempt", "rating_slot", "rating", "decision"])
def test_missing_items_not_silently_excluded(target: str) -> None:
    manifest, observations, ratings = fixture()
    values = {
        "attempt": array(observations["attempts"]),
        "rating_slot": array(ratings["slots"]),
        "rating": array(rows(ratings["slots"])[0]["ratings"]),
        "decision": array(rows(observations["attempts"])[0]["decisions"]),
    }[target]
    values.pop()
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score(manifest, observations, ratings)


def test_selective_concern_inventory_rejected() -> None:
    manifest, observations, ratings = fixture()
    slot = rows(manifest["slots"])[0]
    slot["inventory"] = [item for item in rows(slot["inventory"]) if item["event_id"] != "concern"]
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score(manifest, observations, ratings)


@pytest.mark.parametrize(
    "mutation",
    [
        "wrong_span",
        "wrong_version",
        "unknown_event",
        "wrong_source",
        "nonmaterial_boolean",
        "future_availability",
    ],
)
def test_inventory_must_match_permitted_source(mutation: str) -> None:
    manifest, observations, ratings = fixture()
    slot = rows(manifest["slots"])[0]
    inventory = rows(slot["inventory"])[0]
    evidence = obj(inventory["evidence"])
    if mutation == "wrong_span":
        evidence["start_byte"] = 1
    elif mutation == "wrong_version":
        evidence["source_version"] = 2
    elif mutation == "unknown_event":
        inventory["event_id"] = "hidden-later"
    elif mutation == "wrong_source":
        evidence["source_sha256"] = fingerprint("wrong")
    elif mutation == "nonmaterial_boolean":
        inventory["material"] = 1
    else:
        for entitlement in rows(obj(slot["decision_case"])["entitlements"]):
            entitlement["first_available_utc"] = "2026-12-21T09:00:00Z"
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score(manifest, observations, ratings)


def test_relabelled_family_cannot_create_independence() -> None:
    manifest, observations, ratings = fixture(("a", "a"))
    rows(manifest["slots"])[1]["root_family_id"] = "invented-independent-family"
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score(manifest, observations, ratings)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, -0.1, 1.1])
def test_invalid_coverage_floor_rejected(value: object) -> None:
    manifest, observations, ratings = fixture()
    obj(manifest["rubric"])["minimum_useful_coverage"] = value
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score(manifest, observations, ratings)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("bootstrap_seed", True),
        ("bootstrap_resamples", 0),
        ("bootstrap_resamples", 10001),
        ("reviewer_class", "human"),
        ("adjudication_status", "clinical_gold"),
    ],
)
def test_invalid_rubric_rejected(field: str, value: object) -> None:
    manifest, observations, ratings = fixture()
    obj(manifest["rubric"])[field] = value
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score(manifest, observations, ratings)


@pytest.mark.parametrize(
    "mutation", ["support", "coverage", "material", "hidden_ref", "extra_field", "failed_claims"]
)
def test_bad_ratings_rejected(mutation: str) -> None:
    manifest, observations, ratings = fixture()
    attempt = rows(observations["attempts"])[0]
    rating = rows(rows(ratings["slots"])[0]["ratings"])[0]
    if mutation == "support":
        rating["support"] = "true"
    elif mutation == "coverage":
        rating["covered_item_ids"] = ["fact"]
    elif mutation == "material":
        rating["material_errors"] = ["culpability"]
    elif mutation == "hidden_ref":
        claim = rows(attempt["claims"])[0]
        claim["evidence_event_ids"] = ["hidden-later"]
        rating["claim_fingerprint"] = fingerprint(claim)
    elif mutation == "extra_field":
        rating["hidden_label"] = "not permitted"
    else:
        attempt["status"] = "failed"
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score(manifest, observations, ratings)


def test_inputs_unchanged_and_receipt_has_no_raw_text() -> None:
    manifest, observations, ratings = fixture()
    originals = deepcopy((manifest, observations, ratings))
    report = score(manifest, observations, ratings)
    assert (manifest, observations, ratings) == originals
    assert "A documented concern is represented." not in str(report)
    assert "[Family a] reported a concern." not in str(report)


def test_oversized_or_cyclic_inputs_fail_without_echo() -> None:
    manifest, observations, ratings = fixture()
    rows(rows(observations["attempts"])[0]["claims"])[0]["text"] = "PRIVATE_SENTINEL" * 100000
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score_cognitive_autopsy(
            manifest, observations, ratings, expected_fingerprint=fingerprint(manifest)
        )
    cyclic: list[object] = []
    cyclic.append(cyclic)
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score_cognitive_autopsy(cyclic, observations, ratings, expected_fingerprint="invalid")


def test_supported_rating_requires_a_visible_source_witness() -> None:
    manifest, observations, ratings = fixture()
    claim = rows(rows(observations["attempts"])[0]["claims"])[0]
    claim["evidence_event_ids"] = []
    rating = rows(rows(ratings["slots"])[0]["ratings"])[0]
    rating["covered_item_ids"] = []
    rating["claim_fingerprint"] = fingerprint(claim)
    with pytest.raises(ValueError, match=f"^{ERROR}$"):
        score(manifest, observations, ratings)


def test_material_error_categories_and_three_way_labels_remain_separate() -> None:
    manifest, observations, ratings = fixture()
    first = rows(rows(ratings["slots"])[0]["ratings"])[2]
    first["material_errors"] = ["misleading_learning"]
    second = rows(rows(ratings["slots"])[1]["ratings"])[2]
    second["support"] = "insufficient"
    second["material_errors"] = ["unsupported_attribution", "misleading_learning"]
    report = score(manifest, observations, ratings)
    generator = arm(report, "generator")
    assert generator["contradicted_claims"] == generator["insufficient_evidence_claims"] == 1
    assert generator["unsupported_attribution_claims"] == 1
    assert generator["misleading_learning_claims"] == 2
    assert generator["material_claim_errors"] == 2
    assert generator["material_error_or_unusable_slots"] == 2


def test_verifier_reports_non_support_separately_from_material_errors() -> None:
    manifest, observations, ratings = fixture()
    first = rows(rows(ratings["slots"])[0]["ratings"])
    first[0]["material_errors"] = ["misleading_learning"]
    second = rows(rows(ratings["slots"])[1]["ratings"])
    second[2]["support"] = "insufficient"
    rows(rows(observations["attempts"])[1]["decisions"])[2]["action"] = "retain"
    report = score(manifest, observations, ratings)
    verifier = obj(stratum(report)["verifier"])
    assert (
        verifier["verification_target"] == "reference_non_support_not_falsehood_or_material_error"
    )
    assert verifier["non_supported_evaluated_claims"] == 2
    assert verifier["contradicted_evaluated_claims"] == 1
    assert verifier["contradicted_claims_retained"] == 0
    assert verifier["insufficient_evidence_evaluated_claims"] == 1
    assert verifier["insufficient_evidence_claims_retained"] == 1
    assert verifier["non_support_retention_rate"] == 0.5
    assert arm(report, "generator_plus_verifier")["misleading_learning_claims"] == 1
