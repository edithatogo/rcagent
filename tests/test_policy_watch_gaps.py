from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime

import pytest

from tools.json_shapes import JsonObject, is_array, require_object
from tools.policy_watch import compare_sources

NOW = datetime(2026, 12, 7, 12, tzinfo=UTC)


def source() -> JsonObject:
    return {
        "source_id": "SYNTHETIC-A",
        "urls": ["https://example.org/policy"],
        "retrieved_at": "2026-12-07T10:00:00Z",
        "retrieval_status": "full_text",
        "full_policy_text_verified": True,
    }


def observation(previous: JsonObject, current: JsonObject) -> tuple[JsonObject, JsonObject]:
    receipt = compare_sources({"sources": [previous]}, {"sources": [current]}, now=NOW)
    rows = receipt["observations"]
    assert is_array(rows)
    return receipt, require_object(rows[0], context="synthetic source observation")


@pytest.mark.parametrize(
    "status", ["metadata_only", "full_text", "failed", "blocked", "unavailable"]
)
def test_repeated_access_gap_remains_unresolved_without_new_candidate(status: str) -> None:
    old = dict(source(), retrieval_status=status, full_policy_text_verified=False)
    new = dict(old, retrieved_at="2026-12-07T11:00:00Z")
    receipt, row = observation(old, new)
    assert row["status"] != "unchanged_observation"
    assert row["retrieval_gap"] is True
    assert row["requires_review"] is True
    assert row["new_review_candidate"] is False
    assert receipt["has_new_review_candidates"] is False
    assert receipt["automatic_policy_acceptance"] is False
    assert receipt["acquisition_performed"] is False


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("header_effective_date", "2027-01-01"),
        ("approval_block_effective_date", "2027-01-01"),
        ("version_history_date", "2027-01-01"),
        ("edition_month", "2027-01"),
        ("supersedes", "SYNTHETIC-2025"),
        ("publication_date_basis", "cover"),
        ("review_date_basis", "index"),
        ("status_basis", "cover"),
        ("last_updated", "2026-12-07"),
        ("date_precision", "month"),
        ("resource_listing_date", "2026-12-07"),
    ],
)
def test_edition_metadata_change_is_reported(field: str, value: object) -> None:
    old, new = source(), source()
    new[field] = value
    receipt, row = observation(old, new)
    assert row["changed_fields"] == [field]
    assert row["new_review_candidate"] is True
    assert receipt["has_new_review_candidates"] is True


def test_historical_copy_clock_alone_is_not_a_new_review_candidate() -> None:
    old = dict(
        source(),
        historical_host_copy={"review_date": "2025-01-01", "observed_at": "2026-12-07T10:00:00Z"},
    )
    new = dict(
        old,
        historical_host_copy={"review_date": "2025-01-01", "observed_at": "2026-12-07T11:00:00Z"},
    )
    receipt, row = observation(old, new)
    assert row["changed_fields"] == []
    assert receipt["has_new_review_candidates"] is False


def test_historical_copy_metadata_change_is_not_silently_dropped() -> None:
    old = dict(source(), historical_host_copy={"review_date": "2025-01-01"})
    new = dict(source(), historical_host_copy={"review_date": "2026-01-01"})
    saved = deepcopy(old), deepcopy(new)
    receipt, row = observation(old, new)
    assert row["changed_fields"] == ["historical_host_copy"]
    assert row["requires_review"] is True
    assert receipt["has_new_review_candidates"] is True
    assert (old, new) == saved


def test_new_blocker_and_recovery_are_new_review_candidates() -> None:
    full = source()
    blocked = dict(full, retrieval_status="blocked", full_policy_text_verified=False)
    for before, after in ((full, blocked), (blocked, full)):
        receipt, row = observation(before, after)
        assert row["new_review_candidate"] is True
        assert receipt["has_new_review_candidates"] is True
        assert row["requires_review"] is True
    _, recovered = observation(blocked, full)
    assert recovered["retrieval_gap"] is False


def test_missing_observation_is_a_review_candidate() -> None:
    old = {"sources": [source(), dict(source(), source_id="SYNTHETIC-B")]}
    receipt = compare_sources(old, {"sources": [source()]}, now=NOW)
    rows = receipt["observations"]
    assert is_array(rows)
    missing = require_object(rows[1], context="missing synthetic observation")
    assert missing["status"] == "missing_observation"
    assert missing["retrieval_gap"] is True
    assert missing["new_review_candidate"] is True
    assert receipt["has_new_review_candidates"] is True


def test_stale_unchanged_observation_remains_reviewable_without_new_candidate() -> None:
    old = dict(source(), retrieved_at="2026-11-01T10:00:00Z")
    receipt, row = observation(old, old)
    assert row["status"] == "unchanged_observation"
    assert row["freshness"] == "stale"
    assert row["retrieval_gap"] is False
    assert row["requires_review"] is True
    assert receipt["has_new_review_candidates"] is False


def test_new_blocked_source_remains_a_new_review_candidate() -> None:
    new = dict(source(), source_id="SYNTHETIC-B", retrieval_status="blocked")
    receipt = compare_sources({"sources": [source()]}, {"sources": [source(), new]}, now=NOW)
    rows = receipt["observations"]
    assert is_array(rows)
    row = require_object(rows[1], context="new synthetic source observation")
    assert row["status"] == "unavailable"
    assert row["retrieval_gap"] is True
    assert row["new_review_candidate"] is True
    assert receipt["has_new_review_candidates"] is True


def test_historical_copy_removal_requires_review() -> None:
    old = dict(source(), historical_host_copy={"review_date": "2025-01-01"})
    receipt, row = observation(old, source())
    assert row["changed_fields"] == ["historical_host_copy"]
    assert row["new_review_candidate"] is True
    assert receipt["requires_review"] is True
