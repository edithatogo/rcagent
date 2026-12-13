"""Bounded lexical extraction; no inferred digits, units, specimen or normality."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Literal

from adapters.blood_gas_evidence.contracts import Context, Observation, Profile
from adapters.blood_gas_evidence.imaging import OCRLine

KPA_PER_MMHG = 0.13332236842105263
_NUMBER = re.compile(r"[+-]?(?:[0-9]{1,6}(?:\.[0-9]{1,4})?|\.[0-9]{1,4})")
_TRANSLATION = str.maketrans("₂₃⁺⁻\u2212", "23+--")
_LABELS = (
    (r"HCO3\s*-?\s*(?:std|standard|\(st\))", "hco3_standard"),
    (r"HCO3\s*-?\s*(?:actual|act|\(P\))", "hco3_actual"),
    (r"HCO3-?", "hco3_unspecified"),
    (r"pCO2\s*\(T\)", "pco2_corrected"),
    (r"pH\s*\(T\)", "ph_corrected"),
    (r"pO2\s*\(T\)", "po2_corrected"),
    (r"pCO2", "pco2"),
    (r"pO2", "po2"),
    (r"pH", "ph"),
    (r"(?:ctCO2|TCO2)", "total_co2"),
    (r"(?:AG|AnGap|Anion gap)\s*\(K\)", "ag_with_k"),
    (r"(?:AG|AnGap|Anion gap)\s*\(no K\)", "ag_without_k"),
    (r"(?:AG|AnGap|Anion gap)", "ag_unspecified"),
    (r"(?:Na\+?|Sodium)", "sodium"),
    (r"(?:K\+?|Potassium)", "potassium"),
    (r"(?:Cl-?|Chloride)", "chloride"),
    (r"(?:Glu|Glucose)", "glucose"),
    (r"(?:Lac|Lactate)", "lactate"),
)
_PATTERNS = tuple(
    (re.compile(rf"(?P<label>{pattern})(?:\s*[:=]\s*|\s+)(?P<body>.*)", re.IGNORECASE), name)
    for pattern, name in _LABELS
)
_STAMP = re.compile(
    r"(?:Analysis time|Collection time|Print time|Timestamp)\s*:\s*(.*)", re.IGNORECASE
)
_SPECIMEN = re.compile(r"(?:Specimen|Sample type)\s*:\s*(.*)", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ParsedSlip:
    observations: list[Observation]
    specimen: Literal["arterial", "venous", "capillary", "unknown"]
    timestamp: str | None
    timestamp_role: str
    timestamp_usable: bool
    issues: list[str]
    temperature_conflict: bool


def _conversion(analyte: str, raw_unit: str) -> tuple[str, float] | None:
    unit = re.sub(r"\s+", "", raw_unit).lower()
    if analyte.startswith("ph"):
        return ("1", 1.0) if unit in ("", "1", "ph", "phunits") else None
    if analyte.startswith(("pco2", "po2")):
        if unit == "mmhg":
            return "mmHg", 1.0
        return ("mmHg", 1.0 / KPA_PER_MMHG) if unit == "kpa" else None
    if unit == "mmol/l":
        return "mmol/L", 1.0
    if unit == "meq/l" and analyte not in ("glucose", "lactate", "total_co2"):
        return "mmol/L", 1.0
    # Manufacturer-documented mass conversions, never applied to another analyte.
    if unit == "mg/dl" and analyte == "glucose":
        return "mmol/L", 0.055
    if unit == "mg/dl" and analyte == "lactate":
        return "mmol/L", 1.0 / 9.01
    return None


def _row(
    line: OCRLine, index: int, start: int, match: re.Match[str], analyte: str, context: Context
) -> Observation:
    body = line.text[match.start("body") : match.end("body")].strip()
    parts = body.split(maxsplit=1)
    raw_value, raw_unit = (parts[0] if parts else ""), (parts[1] if len(parts) > 1 else "")
    # An explicit H/L/* flag is retained in raw_line; it is not a confidence correction.
    raw_unit = re.sub(r"(?:^|\s+)[HL*]$", "", raw_unit).strip()
    if analyte == "hco3_unspecified" and context.profile == Profile.ISTAT:
        analyte = "hco3_actual"
    reasons: list[str] = []
    numeric: float | None = None
    half_quantum: float | None = None
    unit: str | None = None
    if _NUMBER.fullmatch(raw_value) is None:
        reasons.append("censored_or_invalid_number")
    else:
        conversion = _conversion(analyte, raw_unit)
        if conversion is None:
            reasons.append("missing_or_unsupported_unit")
        else:
            unit, factor = conversion
            numeric = float(raw_value) * factor
            decimals = len(raw_value.partition(".")[2])
            half_quantum = 0.5 * 10.0 ** (-decimals) * factor
            if analyte.startswith("ph") and not 0 <= numeric <= 14:
                reasons.append("outside_computational_domain")
            if analyte.startswith(("pco2", "po2")) and numeric - half_quantum <= 0:
                reasons.append("nonpositive_pressure_interval")
            if unit == "mmol/L" and not analyte.startswith("ag_") and numeric < 0:
                reasons.append("negative_concentration_outside_computational_domain")
    if line.confidence < context.minimum_ocr_confidence:
        reasons.append("low_ocr_score")
    if analyte.endswith("corrected"):
        reasons.append("temperature_corrected_field")
    if analyte == "hco3_unspecified":
        reasons.append("bicarbonate_basis_unspecified")
    return {
        "observation_id": f"obs-{index + 1}",
        "analyte": analyte,
        "raw_label": line.text[match.start("label") : match.end("label")],
        "raw_value": raw_value,
        "raw_unit": raw_unit,
        "candidate_value": numeric,
        "canonical_unit": unit,
        "half_quantum": half_quantum,
        "status": "unresolved" if numeric is None else "withheld" if reasons else "candidate",
        "reasons": reasons,
        "raw_line": line.text,
        "line_index": index,
        "char_start": start,
        "char_end": start + len(line.text),
        "bbox": list(line.bbox),
        "ocr_confidence": float(line.confidence),
        "measurement_origin": "calculated"
        if context.profile != Profile.UNKNOWN
        and (analyte in ("hco3_actual", "hco3_standard", "total_co2") or analyte.startswith("ag_"))
        else "unspecified",
    }


def parse_lines(lines: tuple[OCRLine, ...], context: Context) -> ParsedSlip:
    """Preserve exact OCR character spans; normalisation is limited to label matching."""
    observations: list[Observation] = []
    specimens: list[str] = []
    timestamps: list[tuple[str, str, bool]] = []
    issues: list[str] = []
    temperature_conflict = False
    offset = 0
    for index, line in enumerate(lines):
        normalised = line.text.translate(_TRANSLATION)
        specimen = _SPECIMEN.fullmatch(normalised)
        stamp = _STAMP.fullmatch(normalised)
        if specimen:
            specimens.append(specimen.group(1).strip().lower())
            if line.confidence < context.minimum_ocr_confidence:
                issues.append("low_score_specimen")
        elif stamp:
            role = normalised.partition(":")[0].split()[0].lower()
            timestamps.append(
                (
                    line.text[stamp.start(1) : stamp.end(1)].strip(),
                    role,
                    line.confidence >= context.minimum_ocr_confidence,
                )
            )
        elif normalised.lower().startswith("temperature basis:"):
            basis = line.text.partition(":")[2].strip().lower()
            if (
                basis not in ("37 c", "37c", "37.0 c")
                or line.confidence < context.minimum_ocr_confidence
            ):
                temperature_conflict = True
        else:
            for pattern, analyte in _PATTERNS:
                match = pattern.fullmatch(normalised)
                if match is not None:
                    observations.append(_row(line, index, offset, match, analyte, context))
                    break
            else:
                if re.match(r"(?:AG|AnGap|Anion gap)\b", normalised, re.IGNORECASE):
                    issues.append("unrecognised_anion_gap_row")
                elif re.match(
                    r"(?:pH|pCO2|pO2|HCO3|Na|K|Cl|Glu|Glucose|Lac|Lactate)\b",
                    normalised,
                    re.IGNORECASE,
                ):
                    issues.append("unrecognised_analyte_row")
        offset += len(line.text) + 1
    counts = Counter(row["analyte"] for row in observations)
    for row in observations:
        if counts[row["analyte"]] > 1:
            row["status"] = "withheld"
            row["reasons"].append("duplicate_analyte")
    if len(specimens) != 1 or specimens[0] not in ("arterial", "venous", "capillary"):
        issues.append("missing_ambiguous_or_unsupported_specimen")
    selected: Literal["arterial", "venous", "capillary", "unknown"] = "unknown"
    if len(specimens) == 1 and "low_score_specimen" not in issues:
        if specimens[0] == "arterial":
            selected = "arterial"
        elif specimens[0] == "venous":
            selected = "venous"
        elif specimens[0] == "capillary":
            selected = "capillary"
    if len(timestamps) != 1:
        issues.append("missing_or_ambiguous_timestamp")
    if not observations:
        issues.append("no_analytes_extracted")
    if any(count > 1 for count in counts.values()) or len(specimens) > 1 or len(timestamps) > 1:
        issues.append("possible_multiple_slips")
        # Do not combine even distinct analytes across a suspected multi-slip crop.
        for row in observations:
            row["status"] = "withheld"
            row["reasons"].append("ambiguous_slip_boundary")
    stamp_value, role_value, usable = (
        timestamps[0] if len(timestamps) == 1 else (None, "unknown", False)
    )
    if stamp_value is not None and not usable:
        issues.append("low_score_timestamp")
    return ParsedSlip(
        observations, selected, stamp_value, role_value, usable, issues, temperature_conflict
    )
