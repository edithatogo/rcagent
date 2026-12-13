"""Manufacturer-profile arithmetic with propagated printed rounding intervals."""

from __future__ import annotations

from dataclasses import dataclass

from adapters.blood_gas_evidence.contracts import (
    Context,
    GapConvention,
    Observation,
    PhysiologicalConsistencyCheck,
    Profile,
    TemperatureBasis,
)
from adapters.blood_gas_evidence.parsing import KPA_PER_MMHG, ParsedSlip

_EPSILON = 1e-9  # Floating-point comparison only, not a clinical tolerance.


@dataclass(frozen=True, slots=True)
class Quantity:
    value: float
    half_quantum: float
    observation_id: str

    @property
    def lower(self) -> float:
        return self.value - self.half_quantum

    @property
    def upper(self) -> float:
        return self.value + self.half_quantum


def _quantity(observations: list[Observation], analyte: str) -> Quantity | None:
    rows = [row for row in observations if row["analyte"] == analyte]
    if len(rows) != 1:
        return None
    row = rows[0]
    value, half = row["candidate_value"], row["half_quantum"]
    if row["status"] != "candidate" or value is None or half is None:
        return None
    return Quantity(value, half, row["observation_id"])


def _empty(
    check_id: str, formula: str, reasons: list[str] | None = None
) -> PhysiologicalConsistencyCheck:
    if check_id not in ("henderson_hasselbalch", "anion_gap", "delta_delta"):
        raise ValueError("unsupported consistency check")
    return {
        "check_id": check_id,
        "status": "not_assessable",
        "formula": formula,
        "input_ids": [],
        "observed": None,
        "calculated": None,
        "expected_interval": None,
        "derived": {},
        "reasons": reasons or [],
    }


def _compare(
    check: PhysiologicalConsistencyCheck,
    observed: Quantity,
    expected: float,
    lower: float,
    upper: float,
) -> None:
    check["observed"] = observed.value
    check["calculated"] = expected
    check["expected_interval"] = [lower, upper]
    compatible = observed.upper + _EPSILON >= lower and observed.lower - _EPSILON <= upper
    check["status"] = "consistent" if compatible else "inconsistent"
    check["reasons"] = [
        "rounding_intervals_overlap" if compatible else "rounding_intervals_disjoint"
    ]


def _bicarbonate(ph: float, pco2_mmhg: float, profile: Profile) -> float:
    if profile == Profile.ISTAT:
        return pco2_mmhg * 10.0 ** (ph - 7.608)
    if profile == Profile.ABL90:
        return 0.23 * pco2_mmhg * KPA_PER_MMHG * 10.0 ** (ph - 6.095)
    if profile == Profile.RAPIDPOINT:
        return 0.0307 * pco2_mmhg * 10.0 ** (ph - 6.105)
    raise ValueError("unknown Henderson-Hasselbalch profile")


def henderson_hasselbalch(slip: ParsedSlip, context: Context) -> PhysiologicalConsistencyCheck:
    check = _empty("henderson_hasselbalch", f"actual_HCO3_from_pH_pCO2:{context.profile}:37C")
    if context.profile == Profile.UNKNOWN:
        check["reasons"] = ["unknown_equation_profile"]
        return check
    if context.temperature_basis != TemperatureBasis.STANDARD or slip.temperature_conflict:
        check["reasons"] = ["temperature_basis_not_confirmed_37C"]
        return check
    ph = _quantity(slip.observations, "ph")
    pco2 = _quantity(slip.observations, "pco2")
    hco3 = _quantity(slip.observations, "hco3_actual")
    if ph is None or pco2 is None or hco3 is None:
        check["reasons"] = ["missing_ambiguous_or_unusable_actual_triplet"]
        return check
    check["input_ids"] = [ph.observation_id, pco2.observation_id, hco3.observation_id]
    _compare(
        check,
        hco3,
        _bicarbonate(ph.value, pco2.value, context.profile),
        _bicarbonate(ph.lower, pco2.lower, context.profile),
        _bicarbonate(ph.upper, pco2.upper, context.profile),
    )
    return check


def anion_gap(slip: ParsedSlip, context: Context) -> PhysiologicalConsistencyCheck:
    formula = (
        "Na+K-Cl-HCO3_actual"
        if context.gap_convention == GapConvention.WITH_K
        else "Na-Cl-HCO3_actual"
    )
    check = _empty("anion_gap", formula)
    if context.gap_convention == GapConvention.UNKNOWN:
        check["reasons"] = ["unknown_anion_gap_convention"]
        return check
    if "unrecognised_anion_gap_row" in slip.issues:
        check["reasons"] = ["printed_gap_label_unreadable"]
        return check
    sodium = _quantity(slip.observations, "sodium")
    chloride = _quantity(slip.observations, "chloride")
    hco3 = _quantity(slip.observations, "hco3_actual")
    potassium = _quantity(slip.observations, "potassium")
    if (
        sodium is None
        or chloride is None
        or hco3 is None
        or (context.gap_convention == GapConvention.WITH_K and potassium is None)
    ):
        check["reasons"] = ["missing_ambiguous_or_unusable_electrolytes"]
        return check
    inputs = [sodium, chloride, hco3]
    expected = sodium.value - chloride.value - hco3.value
    if context.gap_convention == GapConvention.WITH_K and potassium is not None:
        expected += potassium.value
        inputs.append(potassium)
    half = sum(item.half_quantum for item in inputs)
    check["input_ids"] = [item.observation_id for item in inputs]
    check["calculated"] = expected
    check["expected_interval"] = [expected - half, expected + half]
    # Never select the convention that happens to agree with the printed number.
    explicit_label = (
        "ag_with_k" if context.gap_convention == GapConvention.WITH_K else "ag_without_k"
    )
    labels = (explicit_label, "ag_unspecified")
    printed = [row for row in slip.observations if row["analyte"].startswith("ag_")]
    if not printed:
        check["status"] = "computed"
        check["reasons"] = ["no_printed_gap_for_comparison"]
        return check
    if len(printed) != 1 or printed[0]["analyte"] not in labels:
        check["reasons"] = ["printed_gap_convention_conflict_or_duplicates"]
        return check
    if printed[0]["analyte"] == "ag_unspecified":
        documented = {
            Profile.ISTAT: GapConvention.WITH_K,
            Profile.RAPIDPOINT: GapConvention.WITH_K,
            Profile.ABL90: GapConvention.WITHOUT_K,
        }.get(context.profile)
        if documented != context.gap_convention:
            check["reasons"] = ["profile_printed_gap_convention_conflict"]
            return check
    observed = _quantity(slip.observations, printed[0]["analyte"])
    if observed is None:
        check["reasons"] = ["printed_gap_unusable"]
        return check
    check["input_ids"].append(observed.observation_id)
    _compare(check, observed, expected, expected - half, expected + half)
    return check


def delta_delta(
    slip: ParsedSlip,
    context: Context,
    hh: PhysiologicalConsistencyCheck,
    gap: PhysiologicalConsistencyCheck,
) -> PhysiologicalConsistencyCheck:
    check = _empty(
        "delta_delta",
        "delta_gap=(AG-reference_AG)-(reference_HCO3-HCO3); delta_ratio=(AG-reference_AG)/(reference_HCO3-HCO3)",
    )
    if context.reference_ag is None or context.reference_hco3 is None:
        check["reasons"] = ["explicit_delta_reference_values_required"]
        return check
    hco3 = _quantity(slip.observations, "hco3_actual")
    if (
        hh["status"] != "consistent"
        or gap["status"] not in ("consistent", "computed")
        or hco3 is None
        or gap["calculated"] is None
    ):
        check["reasons"] = ["dependency_check_not_usable"]
        return check
    check["input_ids"] = list(gap["input_ids"])
    delta_ag = gap["calculated"] - context.reference_ag
    delta_hco3 = context.reference_hco3 - hco3.value
    check["derived"] = {
        "delta_ag": delta_ag,
        "delta_hco3": delta_hco3,
        "delta_gap": delta_ag - delta_hco3,
    }
    check["status"] = "computed"
    check["reasons"] = ["derived_from_unverified_candidates_no_clinical_interpretation"]
    if context.reference_hco3 - hco3.upper > 0:
        check["derived"]["delta_ratio"] = delta_ag / delta_hco3
    else:
        check["reasons"].append("delta_ratio_denominator_not_strictly_positive")
    return check


def consistency_checks(slip: ParsedSlip, context: Context) -> list[PhysiologicalConsistencyCheck]:
    hh = henderson_hasselbalch(slip, context)
    gap = anion_gap(slip, context)
    delta = delta_delta(slip, context, hh, gap)
    for check in (hh, gap):
        if check["status"] == "inconsistent":
            for row in slip.observations:
                if row["observation_id"] in check["input_ids"]:
                    row["status"] = "withheld"
                    row["reasons"].append(f"{check['check_id']}_mismatch")
    return [hh, gap, delta]
