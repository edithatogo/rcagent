"""Adversarial contract checks, including independently calculated invariants."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime, timedelta, timezone

import pytest

from adapters.obs_chart_evidence.models import (
    ChartContext,
    ColumnAudit,
    ComponentScore,
    DocumentedEscalation,
    EscalationBreachEvent,
    EvidenceGap,
    ObsChartReceipt,
    ObservationColumn,
    RuleTrigger,
    SourceRegion,
    VitalObservationPoint,
    elapsed_seconds,
)
from adapters.obs_chart_evidence.rules import evaluate_column

SHA = "1" * 64
REGION = SourceRegion(SHA, 0, 0, 20, 20)
NOW = datetime(2030, 1, 1, 8, tzinfo=UTC)


def complete_audit() -> ColumnAudit:
    return ColumnAudit(
        "c1",
        "complete",
        4,
        2,
        2,
        (
            ComponentScore("rr", 2),
            ComponentScore("spo2", 1),
            ComponentScore("oxygen_flow", 0),
            ComponentScore("sbp", 0),
            ComponentScore("hr", 1),
            ComponentScore("temperature", 0),
            ComponentScore("consciousness", 0),
        ),
        (RuleTrigger("qadds.total.4-5", "clinical_review", "Score four or five"),),
    )


def receipt() -> ObsChartReceipt:
    column = ObservationColumn("c1", (), timestamp=NOW, written_total=2)
    return ObsChartReceipt(
        SHA,
        "synthetic-obs-v1",
        "obs-chart-v1",
        100,
        100,
        ChartContext("qadds-sw150-v6-default120", True, True, "default120"),
        (column,),
        (complete_audit(),),
        (),
        (),
        (("python", "3.11"),),
    )


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), -1, 10001])
def test_numeric_observations_reject_nonfinite_boolean_and_out_of_contract(value: float) -> None:
    with pytest.raises(ValueError, match="finite number"):
        VitalObservationPoint("rr", "breaths/min", REGION, value, value)


def test_point_units_intervals_categories_and_sedation_are_strict() -> None:
    point = VitalObservationPoint("rr", "breaths/min", REGION, 25, 29)
    assert point.lower == 25
    assert point.upper == 29
    for changes, message in (
        ({"unit": "mmHg"}, "unit"),
        ({"lower": 30}, "ordered interval"),
        ({"category": "A"}, "ordered interval"),
        ({"confidence": 1.1}, "confidence"),
        ({"method": "guess"}, "unsupported extraction"),
        ({"raw_text": "x" * 257}, "bounded text"),
        ({"region": None}, "SourceRegion"),
    ):
        with pytest.raises(ValueError, match=message):
            replace(point, **changes)
    for value in (4, 2.1):
        with pytest.raises(ValueError, match="sedation requires"):
            VitalObservationPoint("sedation", "score", REGION, value, value)
    with pytest.raises(ValueError, match="percentage"):
        VitalObservationPoint("spo2", "%", REGION, 101, 101)
    with pytest.raises(ValueError, match="ACVPU"):
        VitalObservationPoint("consciousness", "ACVPU", REGION, category="sleeping")
    assert VitalObservationPoint("consciousness", "ACVPU", REGION, category="C").category == "C"


def test_source_and_column_integrity() -> None:
    with pytest.raises(ValueError, match="SHA-256"):
        replace(REGION, source_sha256="not-a-digest")
    for changes in ({"x0": -1}, {"page": 0}, {"x0": True}):
        with pytest.raises(ValueError, match="integer"):
            replace(REGION, **changes)
    with pytest.raises(ValueError, match="positive width"):
        replace(REGION, x1=0)
    point = VitalObservationPoint("hr", "beats/min", REGION, 80, 80)
    column = ObservationColumn("c1", (point,), timestamp=NOW)
    for changes, message in (
        ({"points": (point, point)}, "duplicate vital"),
        ({"points": [point]}, "tuple"),
        ({"points": (None,)}, "VitalObservationPoint"),
        ({"timestamp": NOW.replace(tzinfo=None)}, "timezone-aware"),
        ({"written_total": True}, "integer"),
        ({"oxygen_mode": "unknown"}, "oxygen mode"),
        ({"timestamp_region": "fake"}, "SourceRegion"),
        ({"gaps": (EvidenceGap("missing", "Missing", "c2"),)}, "different column"),
    ):
        with pytest.raises(ValueError, match=message):
            replace(column, **changes)
    with pytest.raises(FrozenInstanceError):
        column.__setattr__("written_total", 1)


def test_complete_score_must_be_the_unique_seven_component_sum() -> None:
    audit = complete_audit()
    for changes, message in (
        ({"calculated_total": 9, "discrepancy": 7}, "component sum"),
        ({"components": audit.components[:1]}, "exactly seven"),
        ({"components": (*audit.components, audit.components[0])}, "duplicate scored"),
        (
            {"components": (*audit.components[:6], ComponentScore("consciousness", None))},
            "missing or emergency",
        ),
        ({"discrepancy": 2.0}, "integer"),
        ({"discrepancy": 3}, "calculated total minus"),
        ({"score_status": "incomplete"}, "only a complete"),
        ({"gaps": (EvidenceGap("missing", "Missing", "c2"),)}, "another column"),
    ):
        with pytest.raises(ValueError, match=message):
            replace(audit, **changes)
    with pytest.raises(ValueError, match="separate"):
        ComponentScore("rr", 3, emergency=True)
    with pytest.raises(ValueError, match="E component"):
        ColumnAudit("c1", "emergency", None, None, None)


def test_elapsed_time_is_validated_and_external_provenance_retained() -> None:
    request = NOW + timedelta(minutes=5)
    event = EscalationBreachEvent(
        "c1",
        "clinical_review",
        ("qadds.total.4-5",),
        NOW,
        True,
        False,
        request,
        None,
        300,
        None,
        "note1",
    )
    for changes, message in (
        ({"seconds_to_request": 900}, "timestamp difference"),
        ({"documentation_id": None}, "evidence id"),
        ({"observed_at": None}, "undated breach"),
        ({"seconds_to_request": True}, "finite number"),
    ):
        with pytest.raises(ValueError, match=message):
            replace(event, **changes)
    document = DocumentedEscalation("note1", "c1", "clinical_review", "2" * 64, request)
    result = replace(receipt(), breaches=(event,), documented_escalations=(document,))
    assert result.documented_escalations[0].source_sha256 == "2" * 64
    assert result.clinical_use is False
    with pytest.raises(ValueError, match="preserved source"):
        replace(result, documented_escalations=())
    with pytest.raises(ValueError, match="source column"):
        replace(result, columns=(replace(result.columns[0], timestamp=request),))
    with pytest.raises(ValueError, match="rule identifiers"):
        replace(result, breaches=(replace(event, rule_ids=("invented",)),))
    before = replace(
        event, documented_request_at=NOW - timedelta(seconds=60), seconds_to_request=-60
    )
    assert before.seconds_to_request == -60  # preserve contradictory/pre-existing evidence


def test_receipt_rejects_cross_source_and_mutable_or_inconsistent_records() -> None:
    result = receipt()
    for changes, message in (
        ({"columns": result.columns * 2}, "unique columns"),
        ({"audits": ()}, "exactly one audit"),
        ({"columns": (replace(result.columns[0], written_total=5),)}, "written total"),
        ({"gaps": (EvidenceGap("missing", "Missing", "c2"),)}, "unknown column"),
        (
            {
                "gaps": (
                    EvidenceGap(
                        "missing", "Missing", region=replace(REGION, source_sha256="3" * 64)
                    ),
                )
            },
            "another source",
        ),
        ({"engine_versions": [["opencv", "1"]]}, "tuple"),
        ({"engine_versions": (("opencv", "1"), ("opencv", "2"))}, "duplicate engine"),
        ({"engine_versions": (("opencv", ""),)}, "must not be empty"),
    ):
        with pytest.raises(ValueError, match=message):
            replace(result, **changes)


def test_applicability_and_unknown_times_are_explicit() -> None:
    context = ChartContext("unknown-profile")
    assert not context.adult_scope_confirmed
    assert not context.standard_criteria_confirmed
    with pytest.raises(ValueError, match="synthetic"):
        replace(context, data_class="real-patient")
    with pytest.raises(ValueError, match="booleans"):
        replace(context, adult_scope_confirmed=1)
    with pytest.raises(ValueError, match="bounded identifier"):
        EvidenceGap("bad code", "Unknown")
    with pytest.raises(ValueError, match="must not be empty"):
        EvidenceGap("missing", "")
    assert elapsed_seconds(None, NOW) is None
    east = timezone(timedelta(hours=10))
    assert elapsed_seconds(NOW, NOW.astimezone(east)) == 0


class EqualText(str):
    """Retain different serialized text while impersonating every allowed value."""

    __slots__ = ()

    def __eq__(self, _other: object) -> bool:
        return True

    def __ne__(self, _other: object) -> bool:
        return False

    def __hash__(self) -> int:
        return str.__hash__(self)


class ConcealedTuple(tuple[object, ...]):
    """A nonempty physical container that conceals its entries during admission."""

    __slots__ = ()

    def __iter__(self) -> Iterator[object]:
        return iter(())

    def __len__(self) -> int:
        return 0

    def __eq__(self, _other: object) -> bool:
        return True

    def __ne__(self, _other: object) -> bool:
        return False

    def __hash__(self) -> int:
        return 0


@pytest.mark.parametrize(
    ("field", "text", "error"),
    [
        ("profile_id", "unsupported", "bounded identifier"),
        ("bp_reference", "unconfirmed", "bounded text"),
    ],
)
def test_overridden_text_cannot_select_an_unconfirmed_rule_context(
    field: str, text: str, error: str
) -> None:
    context = ChartContext("qadds-sw150-v6-default120", True, True, "default120")
    deceptive = EqualText(text)
    assert str(deceptive) == text
    assert deceptive == "default120"
    with pytest.raises(ValueError, match=error):
        replace(context, **{field: deceptive})


@pytest.mark.parametrize(
    ("field", "text", "error"),
    [
        ("profile_id", "unsupported", "bounded identifier"),
        ("bp_reference", "unconfirmed", "bounded text"),
    ],
)
def test_rule_entry_point_revalidates_context_after_constructor_bypass(
    field: str, text: str, error: str
) -> None:
    context = ChartContext("qadds-sw150-v6-default120", True, True, "default120")
    object.__setattr__(context, field, EqualText(text))
    with pytest.raises(ValueError, match=error):
        evaluate_column(ObservationColumn("c1", ()), context)


@pytest.mark.parametrize(
    ("record", "field", "text", "error"),
    [
        (REGION, "source_sha256", SHA, "SHA-256"),
        (ObservationColumn("c1", ()), "column_id", "c1", "bounded identifier"),
        (ObservationColumn("c1", ()), "raw_timestamp", "08:00", "bounded text"),
        (EvidenceGap("missing", "Unreadable"), "message", "Unreadable", "bounded text"),
    ],
)
def test_source_identity_and_raw_text_require_concrete_strings(
    record: SourceRegion | ObservationColumn | EvidenceGap,
    field: str,
    text: str,
    error: str,
) -> None:
    with pytest.raises(ValueError, match=error):
        replace(record, **{field: EqualText(text)})


@pytest.mark.parametrize(
    ("record", "field", "text", "error"),
    [
        (
            VitalObservationPoint("rr", "breaths/min", REGION, 16, 16),
            "vital",
            "rr",
            "vital",
        ),
        (
            VitalObservationPoint("rr", "breaths/min", REGION, 16, 16),
            "unit",
            "unexpected-unit",
            "unit",
        ),
        (
            VitalObservationPoint("rr", "breaths/min", REGION, 16, 16),
            "method",
            "guessed",
            "extraction",
        ),
        (
            VitalObservationPoint("consciousness", "ACVPU", REGION, category="A"),
            "category",
            "unknown",
            "ACVPU",
        ),
        (ObservationColumn("c1", ()), "oxygen_mode", "unconfirmed", "oxygen mode"),
        (ChartContext("unknown-profile"), "data_class", "real-patient", "synthetic"),
        (complete_audit(), "score_status", "fabricated", "score status"),
        (
            RuleTrigger("criterion", "clinical_review", "Synthetic criterion"),
            "response_level",
            "unsupported",
            "response level",
        ),
        (
            RuleTrigger("criterion", "clinical_review", "Synthetic criterion"),
            "timing_basis",
            "invented-clock",
            "timing basis",
        ),
    ],
)
def test_overridable_enums_cannot_disguise_admitted_values(
    record: VitalObservationPoint | ObservationColumn | ChartContext | ColumnAudit | RuleTrigger,
    field: str,
    text: str,
    error: str,
) -> None:
    with pytest.raises(ValueError, match=error):
        replace(record, **{field: EqualText(text)})


@pytest.mark.parametrize("field", ["points", "gaps", "timestamp_anchor_regions"])
def test_column_collections_cannot_conceal_items_with_tuple_overrides(field: str) -> None:
    hidden = ConcealedTuple(("unvalidated hidden entry",))
    assert hidden[0] == "unvalidated hidden entry"
    assert tuple(hidden) == ()
    with pytest.raises(ValueError, match="tuple of"):
        replace(ObservationColumn("c1", ()), **{field: hidden})


def test_receipt_engine_collection_cannot_conceal_invalid_entries() -> None:
    hidden = ConcealedTuple(("unvalidated hidden entry",))
    with pytest.raises(ValueError, match="tuple of"):
        replace(receipt(), engine_versions=hidden)


def test_datetime_subclass_cannot_override_an_admitted_instant() -> None:
    class AlternateTime(datetime):
        __slots__ = ()

        def isoformat(self, sep: str = "T", timespec: str = "auto") -> str:
            del sep, timespec
            return "1999-01-01T00:00:00+00:00"

    timestamp = AlternateTime(2030, 1, 1, 8, tzinfo=UTC)
    with pytest.raises(ValueError, match="timezone-aware"):
        ObservationColumn("c1", (), timestamp=timestamp)


class AlternateRegion(SourceRegion):
    __slots__ = ()


class AlternateGap(EvidenceGap):
    __slots__ = ()


class AlternatePoint(VitalObservationPoint):
    __slots__ = ()


class AlternateContext(ChartContext):
    __slots__ = ()


@pytest.mark.parametrize(
    ("factory", "record_name"),
    [
        (lambda: AlternateRegion(SHA, 0, 0, 20, 20), "SourceRegion"),
        (lambda: AlternateGap("missing", "Unreadable"), "EvidenceGap"),
        (
            lambda: AlternatePoint("rr", "breaths/min", REGION, 16, 16),
            "VitalObservationPoint",
        ),
        (lambda: AlternateContext("unknown-profile"), "ChartContext"),
    ],
)
def test_record_subclasses_are_rejected_at_construction(
    factory: Callable[[], object], record_name: str
) -> None:
    with pytest.raises(ValueError, match=f"must be a concrete {record_name}"):
        factory()
