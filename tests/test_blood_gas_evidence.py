from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from adapters.blood_gas_evidence import contracts
from adapters.blood_gas_evidence.adapter import build_receipt, read_receipt, validate_receipt
from adapters.blood_gas_evidence.contracts import (
    Calibration,
    ClockRole,
    Context,
    GapConvention,
    Profile,
    TemperatureBasis,
    validate_shape,
)
from adapters.blood_gas_evidence.imaging import ImageExtraction, OCRLine
from tools.evidence_core import canonical_bytes
from tools.json_shapes import JsonObject

LINES = (
    "SYNTHETIC - INVENTED TEST DATA",
    "Specimen: Arterial",
    "Analysis time: 2026-01-15T09:00:00+10:00",
    "Temperature basis: 37 C",
    "pH 7.18",
    "pCO2 40 mmHg",
    "HCO3 actual 14.9 mmol/L",
    "Na+ 140 mmol/L",
    "K+ 6.8 mmol/L",
    "Cl- 104 mmol/L",
    "AG(K) 27.9 mmol/L",
)


def context() -> Context:
    return Context(
        source_locator="synthetic:invented-slip-1/page-1/crop-1",
        note_timestamp="2026-01-15T09:01:00+10:00",
        note_source_ref="synthetic:invented-note-1",
        profile=Profile.ISTAT,
        gap_convention=GapConvention.WITH_K,
        temperature_basis=TemperatureBasis.STANDARD,
        calibration=Calibration.VERIFIED,
        calibration_ref="synthetic:invented-calibration-1",
        clock_role=ClockRole.ANALYSIS,
        reference_ag=16.0,
        reference_hco3=24.0,
        reference_source="synthetic:illustrative-reference-values-not-a-clinical-policy",
    )


def extraction(lines: tuple[str, ...] = LINES, *, low_score: str | None = None) -> ImageExtraction:
    transcript = "\n".join(lines).encode("utf-8")
    return ImageExtraction(
        "a" * 64,
        "b" * 64,
        hashlib.sha256(transcript).hexdigest(),
        tuple(
            OCRLine(line, 40.0 if line == low_score else 99.0, (10, 20 * i + 1, 990, 20 * i + 19))
            for i, line in enumerate(lines)
        ),
        1000,
        2000,
        0.0,
        "synthetic transcript fixture; no OCR run",
        source_width=1000,
        source_height=2000,
    )


def changed(old: str, new: str) -> tuple[str, ...]:
    return tuple(line.replace(old, new) for line in LINES)


def test_consistent_slip_preserves_candidates_and_binds_only_candidate_event() -> None:
    receipt = build_receipt(extraction(), context())
    assert receipt["checks"][0]["status"] == "consistent"
    assert receipt["checks"][0]["calculated"] == pytest.approx(14.930006311828823, rel=1e-10)
    assert receipt["checks"][1]["status"] == "consistent"
    assert receipt["checks"][1]["calculated"] == pytest.approx(27.9)
    assert receipt["checks"][2]["derived"] == pytest.approx(
        {"delta_ag": 11.9, "delta_hco3": 9.1, "delta_gap": 2.8, "delta_ratio": 11.9 / 9.1}
    )
    assert receipt["confidence"] == "unverified"
    assert receipt["timeline"]["status"] == "candidate_bound"
    assert receipt["timeline"]["recipient_availability"] == "unknown"
    assert receipt["timeline"]["admitted_values"] == {}
    assert receipt["interpretation_allowed"] is False
    assert receipt["review_required"] is True
    assert validate_receipt(receipt, expected_source_sha256="a" * 64) == receipt


def test_ph_digit_corruption_is_detected_not_repaired_or_admitted() -> None:
    receipt = build_receipt(extraction(changed("pH 7.18", "pH 7.48")), context())
    check = receipt["checks"][0]
    assert check["status"] == "inconsistent"
    assert check["calculated"] == pytest.approx(29.78927895623956, rel=1e-10)
    assert check["observed"] == 14.9
    ph = next(row for row in receipt["observations"] if row["analyte"] == "ph")
    assert ph["candidate_value"] == 7.48
    assert ph["raw_value"] == "7.48"
    assert ph["status"] == "withheld"
    assert receipt["confidence"] == "low"
    assert receipt["checks"][2]["derived"] == {}
    assert receipt["timeline"]["admitted_values"] == {}


@pytest.mark.parametrize(
    ("profile", "bicarbonate", "expected"),
    [
        (Profile.ISTAT, "24.8", 24.777643003071257),
        (Profile.ABL90, "24.8", 24.75659132316203),
        (Profile.RAPIDPOINT, "24.2", 24.221351199490404),
    ],
)
def test_named_manufacturer_formulas(profile: Profile, bicarbonate: str, expected: float) -> None:
    lines = tuple(line.replace("pH 7.18", "pH 7.40").replace("14.9", bicarbonate) for line in LINES)
    check = build_receipt(extraction(lines), replace(context(), profile=profile))["checks"][0]
    assert check["status"] == "consistent"
    assert check["calculated"] == pytest.approx(expected, rel=1e-10)


@pytest.mark.parametrize("printed", ["27.9", "27.95", "28", "28.0"])
def test_anion_gap_accepts_printed_rounding_not_exact_float_equality(printed: str) -> None:
    receipt = build_receipt(extraction(changed("AG(K) 27.9", f"AG(K) {printed}")), context())
    assert receipt["checks"][1]["status"] == "consistent"


def test_k_corruption_detected_only_by_usable_k_inclusive_gap() -> None:
    receipt = build_receipt(extraction(changed("K+ 6.8", "K+ 3.8")), context())
    assert receipt["checks"][0]["status"] == "consistent"
    assert receipt["checks"][1]["status"] == "inconsistent"
    assert receipt["checks"][1]["calculated"] == pytest.approx(24.9)
    assert receipt["confidence"] == "low"
    assert receipt["checks"][2]["derived"] == {}


def test_k_excluded_gap_cannot_validate_k_digit() -> None:
    lines = tuple(
        line.replace("K+ 6.8", "K+ 3.8").replace("AG(K) 27.9", "AG(no K) 21.1") for line in LINES
    )
    receipt = build_receipt(
        extraction(lines), replace(context(), gap_convention=GapConvention.WITHOUT_K)
    )
    assert receipt["checks"][1]["status"] == "consistent"
    potassium = next(row for row in receipt["observations"] if row["analyte"] == "potassium")
    assert potassium["observation_id"] not in receipt["checks"][1]["input_ids"]
    assert receipt["confidence"] == "unverified"
    assert receipt["timeline"]["admitted_values"] == {}


@pytest.mark.parametrize("convention", [GapConvention.WITHOUT_K, GapConvention.UNKNOWN])
def test_gap_convention_is_never_selected_to_fit_printout(convention: GapConvention) -> None:
    receipt = build_receipt(extraction(), replace(context(), gap_convention=convention))
    assert receipt["checks"][1]["status"] == "not_assessable"
    assert receipt["checks"][2]["derived"] == {}


def test_missing_printed_gap_is_calculation_only_and_negative_gap_is_not_a_typo() -> None:
    lines = tuple(line.replace("Na+ 140", "Na+ 100") for line in LINES if not line.startswith("AG"))
    check = build_receipt(extraction(lines), context())["checks"][1]
    assert check["status"] == "computed"
    assert check["calculated"] == pytest.approx(-12.1)
    assert check["observed"] is None


def test_negative_concentrations_are_unusable_but_negative_gap_is_allowed() -> None:
    lines = tuple(
        line.replace("K+ 6.8", "K+ -6.8").replace("AG(K) 27.9", "AG(K) 14.3") for line in LINES
    )
    receipt = build_receipt(extraction(lines), context())
    assert receipt["checks"][1]["status"] == "not_assessable"
    potassium = next(row for row in receipt["observations"] if row["analyte"] == "potassium")
    assert potassium["candidate_value"] == -6.8
    assert potassium["status"] == "withheld"
    assert receipt["checks"][2]["derived"] == {}


def test_bare_gap_label_cannot_override_documented_vendor_convention() -> None:
    receipt = build_receipt(
        extraction(changed("AG(K) 27.9", "AG 21.1")),
        replace(context(), gap_convention=GapConvention.WITHOUT_K),
    )
    assert receipt["checks"][1]["status"] == "not_assessable"
    assert receipt["checks"][1]["reasons"] == ["profile_printed_gap_convention_conflict"]


@pytest.mark.parametrize("profile", [Profile.ABL90, Profile.RAPIDPOINT, Profile.UNKNOWN])
def test_bare_bicarbonate_requires_a_documented_actual_alias(profile: Profile) -> None:
    receipt = build_receipt(
        extraction(changed("HCO3 actual", "HCO3")), replace(context(), profile=profile)
    )
    assert receipt["checks"][0]["status"] == "not_assessable"
    assert any(row["analyte"] == "hco3_unspecified" for row in receipt["observations"])


@pytest.mark.parametrize(
    "field", ["source_locator", "note_source_ref", "calibration_ref", "reference_source"]
)
def test_whitespace_provenance_cannot_admit_clock_or_delta(field: str) -> None:
    data = context().as_dict()
    data[field] = "   "
    with pytest.raises(ValueError, match=r"schema violation|nonblank"):
        Context.from_dict(data)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("HCO3 actual", "HCO3 std"),
        ("HCO3 actual", "TCO2"),
        ("pH 7.18", "pH(T) 7.18"),
        ("pCO2 40", "pCO2(T) 40"),
        ("Temperature basis: 37 C", "Temperature basis: 36 C"),
        ("pCO2 40 mmHg", "pCO2 40"),
        ("pH 7.18", "pH 7,18"),
        ("pH 7.18", "pH 7.O8"),
        ("pH 7.18", "pH >7.18"),
        ("pH 7.18", "pH NaN"),
        ("pCO2 40", "pCO2 0"),
        ("pH 7.18", "pH 100"),
    ],
)
def test_unusable_or_nonactual_triplets_abstain(old: str, new: str) -> None:
    receipt = build_receipt(extraction(changed(old, new)), context())
    assert receipt["checks"][0]["status"] == "not_assessable"
    assert receipt["timeline"]["admitted_values"] == {}


@pytest.mark.parametrize("basis", [TemperatureBasis.UNKNOWN, TemperatureBasis.CORRECTED])
def test_temperature_basis_must_be_explicit(basis: TemperatureBasis) -> None:
    check = build_receipt(extraction(), replace(context(), temperature_basis=basis))["checks"][0]
    assert check["status"] == "not_assessable"


def test_unknown_equation_profile_abstains() -> None:
    receipt = build_receipt(extraction(), replace(context(), profile=Profile.UNKNOWN))
    assert receipt["checks"][0]["reasons"] == ["unknown_equation_profile"]


def test_pressure_electrolyte_and_mass_units_are_explicit() -> None:
    lines = (
        *(
            line.replace("pCO2 40 mmHg", "pCO2 5.33 kPa").replace("mmol/L", "mEq/L")
            for line in LINES
        ),
        "Glucose 100 mg/dL",
        "Lactate 9.01 mg/dL",
    )
    receipt = build_receipt(extraction(lines), context())
    assert receipt["checks"][0]["status"] == "consistent"
    values = {row["analyte"]: row["candidate_value"] for row in receipt["observations"]}
    assert values["glucose"] == pytest.approx(5.5)
    assert values["lactate"] == pytest.approx(1.0)
    bad = build_receipt(extraction(changed("Na+ 140 mmol/L", "Na+ 140 mg/dL")), context())
    assert bad["checks"][1]["status"] == "not_assessable"


def test_duplicate_and_low_score_rows_are_not_resolved_by_equations() -> None:
    repeated = build_receipt(extraction((*LINES, "pH 7.48")), context())
    assert repeated["checks"][0]["status"] == "not_assessable"
    assert "possible_multiple_slips" in repeated["extraction_issues"]
    assert all(row["status"] == "withheld" for row in repeated["observations"])
    low = build_receipt(extraction(low_score="pH 7.18"), context())
    assert low["checks"][0]["status"] == "not_assessable"
    assert low["confidence"] == "low"


def test_delta_requires_explicit_references_and_positive_denominator_interval() -> None:
    absent = replace(context(), reference_ag=None, reference_hco3=None, reference_source=None)
    assert build_receipt(extraction(), absent)["checks"][2]["status"] == "not_assessable"
    for reference in (14.9, 14.94, 10.0):
        delta = build_receipt(extraction(), replace(context(), reference_hco3=reference))["checks"][
            2
        ]
        assert "delta_gap" in delta["derived"]
        assert "delta_ratio" not in delta["derived"]


@pytest.mark.parametrize("specimen", ["Arterial", "Venous", "Capillary"])
def test_explicit_specimen_and_unicode_provenance(specimen: str) -> None:
    lines = tuple(
        line.replace("Arterial", specimen).replace("pCO2", "pCO₂").replace("HCO3", "HCO₃")
        for line in LINES
    )
    receipt = build_receipt(extraction(lines), context())
    transcript = "\n".join(lines)
    assert receipt["specimen"] == specimen.lower()
    assert receipt["checks"][0]["status"] == "consistent"
    for row in receipt["observations"]:
        assert transcript[row["char_start"] : row["char_end"]] == row["raw_line"]


def test_missing_specimen_not_inferred_and_no_analytes_not_success() -> None:
    receipt = build_receipt(
        extraction(tuple(line for line in LINES if not line.startswith("Specimen"))), context()
    )
    assert receipt["specimen"] == "unknown"
    assert receipt["confidence"] == "low"
    empty = build_receipt(extraction(("SYNTHETIC no readable values",)), context())
    assert empty["confidence"] == "withheld"
    assert empty["timeline"]["admitted_values"] == {}


@pytest.mark.parametrize("calibration", [Calibration.UNKNOWN, Calibration.UNCALIBRATED])
@pytest.mark.parametrize("label", ["Analysis time", "Timestamp"])
def test_uncalibrated_clock_cannot_bind_event_even_if_displayed_times_agree(
    calibration: Calibration,
    label: str,
) -> None:
    receipt = build_receipt(
        extraction(changed("Analysis time", label)),
        replace(context(), calibration=calibration, calibration_ref=None),
    )
    assert receipt["clock_alert"]["status"] == "within_threshold"
    assert receipt["timeline"]["status"] == "withheld"
    assert receipt["timeline"]["candidate_event_windows"] == []
    assert receipt["confidence"] == "unverified"  # Separate chemical and temporal uncertainty.


def test_clock_discrepancy_preserves_signed_interval_and_does_not_prove_skew() -> None:
    receipt = build_receipt(
        extraction(changed("T09:00:00", "T10:00:00")),
        replace(
            context(),
            calibration=Calibration.UNCALIBRATED,
            calibration_ref=None,
            note_timestamp="2026-01-15T09:00:00+10:00",
        ),
    )
    alert = receipt["clock_alert"]
    assert alert["status"] == "timestamp_discrepancy"
    assert alert["note_minus_analyzer_seconds"] == [-3600.0, -3600.0]
    assert alert["clock_skew_proven"] is False
    assert receipt["timeline"]["status"] == "withheld"
    assert "10:00:00" in (alert["printed_timestamp"] or "")
    late = build_receipt(
        extraction(), replace(context(), note_timestamp="2026-01-15T11:00:00+10:00")
    )
    assert late["clock_alert"]["note_minus_analyzer_seconds"] == [7200.0, 7200.0]
    assert late["clock_alert"]["clock_skew_proven"] is False


@pytest.mark.parametrize(
    "stamp",
    [
        "2026-01-15T09:00:00",
        "2026-01-15T09:00:00-00:00",
        "15/01/2026 09:00",
        "2026-01-15",
        "2026-01-15T99:00:00Z",
    ],
)
def test_uncertain_clocks_are_not_forced_to_a_point(stamp: str) -> None:
    receipt = build_receipt(extraction(changed("2026-01-15T09:00:00+10:00", stamp)), context())
    assert receipt["clock_alert"]["status"] == "not_assessable"
    assert receipt["timeline"]["candidate_event_windows"] == []


def test_minute_precision_threshold_is_interval_comparison() -> None:
    receipt = build_receipt(
        extraction(changed("T09:00:00", "T09:00")),
        replace(context(), note_timestamp="2026-01-15T09:05+10:00"),
    )
    assert receipt["clock_alert"]["note_minus_analyzer_seconds"] == [241.0, 359.0]
    assert receipt["clock_alert"]["status"] == "not_assessable"
    assert receipt["timeline"]["status"] == "withheld"


@pytest.mark.parametrize("role", [ClockRole.PRINT, ClockRole.UNKNOWN, ClockRole.COLLECTION])
def test_print_unknown_or_conflicting_roles_never_become_collection_time(role: ClockRole) -> None:
    receipt = build_receipt(extraction(), replace(context(), clock_role=role))
    assert receipt["timeline"]["status"] == "withheld"


@pytest.mark.parametrize("prefix", ["Timestamp: ", "Timestamp:", "tImEsTaMp : ", "TIMESTAMP\t:\t"])
@pytest.mark.parametrize("role", [ClockRole.ANALYSIS, ClockRole.COLLECTION])
def test_generic_timestamp_uses_declared_event_role(prefix: str, role: ClockRole) -> None:
    receipt = build_receipt(
        extraction(changed("Analysis time: ", prefix)), replace(context(), clock_role=role)
    )
    assert receipt["clock_alert"]["printed_timestamp"] == "2026-01-15T09:00:00+10:00"
    assert receipt["clock_alert"]["normalisations"] == []
    assert receipt["timeline"]["status"] == "candidate_bound"
    assert receipt["timeline"]["event_role"] == role
    assert receipt["timeline"]["candidate_event_windows"]
    assert "printed_timestamp_role_conflicts_with_context" not in receipt["timeline"]["reasons"]
    assert receipt["timeline"]["admitted_values"] == {}
    assert receipt["review_required"] is True
    assert validate_receipt(receipt, expected_source_sha256="a" * 64) == receipt


@pytest.mark.parametrize("role", [ClockRole.PRINT, ClockRole.UNKNOWN])
def test_generic_timestamp_requires_declared_event_role(role: ClockRole) -> None:
    receipt = build_receipt(
        extraction(changed("Analysis time", "Timestamp")), replace(context(), clock_role=role)
    )
    assert receipt["timeline"]["status"] == "withheld"
    assert receipt["timeline"]["candidate_event_windows"] == []
    assert "analyzer_timestamp_role_not_event" in receipt["timeline"]["reasons"]
    assert receipt["timeline"]["admitted_values"] == {}


@pytest.mark.parametrize("label", ["Collection time", "Print time"])
def test_explicit_timestamp_role_conflict_still_withholds_binding(label: str) -> None:
    receipt = build_receipt(extraction(changed("Analysis time", label)), context())
    assert receipt["timeline"]["status"] == "withheld"
    assert "printed_timestamp_role_conflicts_with_context" in receipt["timeline"]["reasons"]
    assert receipt["timeline"]["candidate_event_windows"] == []
    assert receipt["timeline"]["admitted_values"] == {}


def test_context_strictness_and_required_provenance() -> None:
    assert Context.from_dict(context().as_dict()) == context()
    for invalid in (
        replace(context(), calibration_ref=None),
        replace(context(), note_source_ref=None),
        replace(context(), reference_source=None),
    ):
        with pytest.raises(ValueError, match=r"requires|require"):
            invalid.validate()
    extra = context().as_dict()
    extra["unexpected"] = True
    with pytest.raises(ValueError, match="additionalProperties"):
        Context.from_dict(extra)
    for invalid_number in (True, float("nan"), float("inf"), -1):
        value = context().as_dict()
        value["minimum_ocr_confidence"] = invalid_number
        with pytest.raises(ValueError, match=r"schema violation|finite JSON"):
            Context.from_dict(value)


def test_receipt_replay_rejects_modified_numbers_even_with_recomputed_digest() -> None:
    receipt = deepcopy(build_receipt(extraction(), context()))
    receipt["observations"][0]["candidate_value"] = 7.4
    body = {key: value for key, value in receipt.items() if key != "receipt_sha256"}
    receipt["receipt_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    with pytest.raises(ValueError, match="differs from deterministic source replay"):
        validate_receipt(receipt)


def test_receipt_schema_forbids_admission_and_binds_independent_original_digest() -> None:
    receipt = build_receipt(extraction(), context())
    with pytest.raises(ValueError, match="independently retained image digest"):
        validate_receipt(receipt, expected_source_sha256="c" * 64)
    receipt["timeline"]["admitted_values"]["ph"] = 7.18
    with pytest.raises(ValueError, match="schema violation"):
        validate_receipt(receipt)
    for name in ("PhysiologicalConsistencyCheck", "ClockSkewAlert"):
        with pytest.raises(ValueError, match="schema violation"):
            validate_shape({"unknown": True}, name)


def test_schema_selection_is_isolated_across_interleaved_validation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    receipt = build_receipt(extraction(), context())
    original_validator = contracts.Draft202012Validator
    interleaved = False

    def interleave(document: JsonObject) -> object:
        nonlocal interleaved
        if not interleaved:
            interleaved = True
            # Pause between schema selection and validator construction, then
            # validate a different definition as another caller could do.
            validate_shape(context().as_dict(), "Context")
        return original_validator(document)

    monkeypatch.setattr(contracts, "Draft202012Validator", interleave)
    validate_shape(receipt["checks"][0], "PhysiologicalConsistencyCheck")
    assert interleaved
    with pytest.raises(ValueError, match="PhysiologicalConsistencyCheck schema violation"):
        validate_shape(context().as_dict(), "PhysiologicalConsistencyCheck")


def test_receipt_file_roundtrip_and_bound(tmp_path: Path) -> None:
    path = tmp_path / "receipt.json"
    receipt = build_receipt(extraction(), context())
    path.write_text(json.dumps(receipt))
    assert read_receipt(path) == receipt
    path.write_bytes(b" " * 1_048_577)
    with pytest.raises(ValueError, match="receipt exceeds 1 MiB"):
        read_receipt(path)


def test_numeric_integers_and_floats_have_identical_receipt_identity() -> None:
    initial = extraction()
    integers = replace(
        initial,
        rotation_degrees=0,
        lines=tuple(replace(line, confidence=99) for line in initial.lines),
    )
    integer_context = replace(
        context(),
        reference_ag=16,
        reference_hco3=24,
        minimum_ocr_confidence=80,
        clock_threshold_seconds=300,
    )
    receipt = build_receipt(integers, integer_context)
    assert validate_receipt(receipt) == receipt
    assert receipt == build_receipt(initial, context())


def test_receipt_json_rejects_duplicate_privacy_fields(tmp_path: Path) -> None:
    receipt = build_receipt(extraction(), context())
    encoded = json.dumps(receipt).replace(
        '"data_class": "generated_synthetic_only"',
        '"data_class": "private-patient", "data_class": "generated_synthetic_only"',
        1,
    )
    path = tmp_path / "conflicting.json"
    path.write_text(encoded)
    with pytest.raises(ValueError, match="duplicate JSON object key"):
        read_receipt(path)


def test_malformed_gap_is_an_extraction_issue_not_an_absent_normal_result() -> None:
    receipt = build_receipt(extraction(changed("AG(K)", "AG(K}")), context())
    assert "unrecognised_anion_gap_row" in receipt["extraction_issues"]
    assert receipt["checks"][1]["status"] == "not_assessable"
    assert receipt["confidence"] == "low"


def test_offset_whitespace_normalisation_preserves_raw_clock_and_provenance() -> None:
    receipt = build_receipt(extraction(changed("+10:00", "+ 10:00")), context())
    alert = receipt["clock_alert"]
    assert alert["printed_timestamp"] == "2026-01-15T09:00:00+ 10:00"
    assert alert["interpreted_timestamp"] == "2026-01-15T09:00:00+10:00"
    assert alert["normalisations"] == ["remove_whitespace_after_numeric_offset_sign"]
    assert alert["note_minus_analyzer_seconds"] == [60.0, 60.0]


def test_non_numeric_unicode_is_not_silently_rewritten_as_a_digit() -> None:
    receipt = build_receipt(extraction(changed("pH 7.18", "pH 7.₂8")), context())
    ph = next(row for row in receipt["observations"] if row["analyte"] == "ph")
    assert ph["raw_value"] == "7.₂8"
    assert ph["candidate_value"] is None
    assert receipt["checks"][0]["status"] == "not_assessable"


def test_timestamp_numeric_glyphs_are_preserved_without_silent_repair() -> None:
    receipt = build_receipt(
        extraction(changed("2026-01-15T09:00:00", "₂0₂6-01-15T09:00:00")), context()
    )
    assert receipt["clock_alert"]["printed_timestamp"] == "₂0₂6-01-15T09:00:00+10:00"
    assert receipt["clock_alert"]["normalisations"] == []
    assert receipt["timeline"]["status"] == "withheld"


@given(ph_hundredths=st.integers(680, 760), pco2=st.integers(20, 80))
def test_rounding_propagation_accepts_generated_triplets_and_rejects_digit_shift(
    ph_hundredths: int, pco2: int
) -> None:
    ph = ph_hundredths / 100
    bicarbonate = pco2 * 10 ** (ph - 7.608)
    lines = (
        "Specimen: Venous",
        f"pH {ph:.2f}",
        f"pCO2 {pco2} mmHg",
        f"HCO3 actual {bicarbonate:.1f} mmol/L",
    )
    assert build_receipt(extraction(lines), context())["checks"][0]["status"] == "consistent"
    corrupted = tuple(
        line if not line.startswith("pH ") else f"pH {ph + 0.3:.2f}" for line in lines
    )
    assert build_receipt(extraction(corrupted), context())["checks"][0]["status"] == "inconsistent"
