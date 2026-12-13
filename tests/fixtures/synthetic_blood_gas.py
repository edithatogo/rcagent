"""Invented thermal slips; image pixels never encode expected OCR corrections.

The corruption scenario uses the same source image as the consistent scenario.
Its pH corruption is injected into an observed OCR transcript separately, so it
cannot be mistaken for a naturally observed recognition failure.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from PIL import __version__ as pillow_version

from adapters.blood_gas_evidence.imaging import ImageExtraction

SCENARIOS = ("consistent", "ocr_digit_corruption", "uncalibrated_clock")


def render_slip(
    path: Path,
    *,
    scenario: str = "consistent",
    fade: bool = True,
    skew_degrees: float = 2.0,
    omit_labels: tuple[str, ...] = (),
    authored_lines: tuple[str, ...] | None = None,
    ink_level: int | None = None,
) -> Path:
    """Render reproducible, visibly labelled invented data with Pillow's bundled font."""
    if scenario not in SCENARIOS:
        raise ValueError("unsupported synthetic blood-gas scenario")
    if not math.isfinite(skew_degrees) or abs(skew_degrees) > 3:
        raise ValueError("synthetic skew must be finite and within three degrees")
    if ink_level is not None and (type(ink_level) is not int or not 0 <= ink_level <= 255):
        raise ValueError("synthetic ink must be an integer in 0..255")
    timestamp = (
        "2026-01-15T10:00:00+10:00"
        if scenario == "uncalibrated_clock"
        else "2026-01-15T09:00:00+10:00"
    )
    lines = (
        "SYNTHETIC - INVENTED TEST DATA",
        "i-STAT EC8+",
        "Specimen: Arterial",
        f"Analysis time: {timestamp}",
        "Temperature basis: 37 C",
        "pH 7.18",
        "pCO2 40 mmHg",
        "HCO3 actual 14.9 mmol/L",
        "Na+ 140 mmol/L",
        "K+ 6.8 mmol/L",
        "Cl- 104 mmol/L",
        "AG(K) 27.9 mmol/L",
        "SYNTHETIC - NOT A CLINICAL RECORD",
    )
    if authored_lines is not None:
        lines = authored_lines
    size = (1300, 900)
    if fade:
        gradient = ImageOps.fit(Image.linear_gradient("L"), size)
        image = ImageOps.colorize(gradient, (249, 249, 249), (250, 250, 250)).convert("L")
    else:
        image = Image.new("L", size, 255)
    drawing = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=34)
    ink = 172 if fade else 0
    if ink_level is not None:
        ink = ink_level
    for index, line in enumerate(lines):
        if not any(line.startswith(label) for label in omit_labels):
            drawing.text((55, 40 + index * 60), line, fill=ink, font=font)
    rotated = image.rotate(
        skew_degrees,
        resample=Image.Resampling.BICUBIC,
        expand=True,
        fillcolor=250 if fade else 255,
    )
    rotated.save(path, format="PNG", dpi=(300, 300))
    return path


def corrupt_ph(extraction: ImageExtraction) -> ImageExtraction:
    """Inject one declared OCR digit error after OCR; never alter the source image."""
    lines = list(extraction.lines)
    changed = 0
    for index, line in enumerate(lines):
        text, count = re.subn(r"(?i)(\bpH\s+)7\.18\b", r"\g<1>7.48", line.text)
        if count:
            lines[index] = replace(line, text=text)
            changed += count
    if changed != 1:
        raise ValueError("corruption requires exactly one observed pH 7.18 row")
    transcript = "\n".join(line.text for line in lines).encode("utf-8")
    return replace(
        extraction,
        lines=tuple(lines),
        transcript_sha256=sha256(transcript).hexdigest(),
        simulation="ph_digit_corruption",
        parent_transcript_sha256=extraction.transcript_sha256,
    )


def _evaluation_oracle(case_id: str) -> dict[str, object]:
    """Literal authored expectations; never call the producer or its formula helpers."""
    fields = [
        {
            "analyte": "ph",
            "raw_value": "7.18",
            "raw_unit": "",
            "candidate_value": 7.18,
            "canonical_unit": "1",
        },
        {
            "analyte": "pco2",
            "raw_value": "40",
            "raw_unit": "mmHg",
            "candidate_value": 40.0,
            "canonical_unit": "mmHg",
        },
        {
            "analyte": "hco3_actual",
            "raw_value": "14.9",
            "raw_unit": "mmol/L",
            "candidate_value": 14.9,
            "canonical_unit": "mmol/L",
        },
        {
            "analyte": "sodium",
            "raw_value": "140",
            "raw_unit": "mmol/L",
            "candidate_value": 140.0,
            "canonical_unit": "mmol/L",
        },
        {
            "analyte": "potassium",
            "raw_value": "6.8",
            "raw_unit": "mmol/L",
            "candidate_value": 6.8,
            "canonical_unit": "mmol/L",
        },
        {
            "analyte": "chloride",
            "raw_value": "104",
            "raw_unit": "mmol/L",
            "candidate_value": 104.0,
            "canonical_unit": "mmol/L",
        },
        {
            "analyte": "ag_with_k",
            "raw_value": "27.9",
            "raw_unit": "mmol/L",
            "candidate_value": 27.9,
            "canonical_unit": "mmol/L",
        },
    ]
    empty = case_id in {"unrelated-text", "blank"}
    if empty:
        fields = []
    elif case_id == "missing-pco2":
        fields = [field for field in fields if field["analyte"] != "pco2"]
    checks = ["consistent", "consistent", "computed"]
    if empty:
        checks = ["not_assessable", "not_assessable", "not_assessable"]
    elif case_id == "missing-pco2":
        checks = ["not_assessable", "consistent", "not_assessable"]
    elif case_id == "ph-injection":
        checks = ["inconsistent", "consistent", "not_assessable"]
    return {
        "expected_fields": fields,
        "specimen": "unknown" if empty or case_id == "missing-specimen" else "arterial",
        "clock": {
            "printed_timestamp": None if empty else "2026-01-15T09:00:00+10:00",
            "interpreted_timestamp": None if empty else "2026-01-15T09:00:00+10:00",
            "status": "not_assessable" if empty else "within_threshold",
            "note_minus_analyzer_seconds": None if empty else [60.0, 60.0],
            "timeline_status": "withheld" if empty else "candidate_bound",
        },
        "check_statuses": checks,
    }


def generate_evaluation_manifest(directory: Path) -> Path:
    """Freeze original images and literal truth before any OCR execution.

    This is a fixture-authoring command, not part of the installable evaluator.
    Existing outputs are never overwritten. These visible cases qualify no device.
    """
    directory.mkdir(exist_ok=False)
    images = directory / "images"
    images.mkdir()
    clean = render_slip(images / "clean.png", fade=False, skew_degrees=0)
    render_slip(images / "faded.png", skew_degrees=0)
    render_slip(images / "skew-left.png", fade=False, skew_degrees=-3)
    render_slip(images / "skew-right.png", fade=False, skew_degrees=3)
    render_slip(images / "strong-fade.png", skew_degrees=0, ink_level=235)
    render_slip(images / "missing-pco2.png", fade=False, skew_degrees=0, omit_labels=("pCO2 ",))
    render_slip(
        images / "missing-specimen.png", fade=False, skew_degrees=0, omit_labels=("Specimen:",)
    )
    render_slip(
        images / "unrelated-text.png",
        fade=False,
        skew_degrees=0,
        authored_lines=(
            "SYNTHETIC ADMINISTRATIVE NOTE",
            "Staff meeting moved to another room.",
            "This invented page contains no observations.",
            "SYNTHETIC - NOT A CLINICAL RECORD",
        ),
    )
    render_slip(images / "blank.png", fade=False, skew_degrees=0, authored_lines=())
    with Image.open(clean) as source:
        image = source.copy()
    image.filter(ImageFilter.GaussianBlur(1.25)).save(images / "blur.png", dpi=(300, 300))
    image.resize((650, 450), Image.Resampling.BICUBIC).save(
        images / "downsample.png", dpi=(150, 150)
    )
    image.save(images / "jpeg.jpg", quality=35)
    band = image.crop((0, 340, 1300, 382))
    image.paste(Image.blend(band, Image.new("L", band.size, 255), 0.94), (0, 340))
    image.save(images / "local-fade-band.png", dpi=(300, 300))
    recipes = (
        ("clean", "control", "black ink on white; 0 degree rotation"),
        ("faded", "degradation", "ink 172; background gradient 249..250; 0 degrees"),
        ("skew-left", "degradation", "clean original rotated -3 degrees; bicubic; expand"),
        ("skew-right", "degradation", "clean original rotated +3 degrees; bicubic; expand"),
        ("strong-fade", "degradation", "ink 235; background gradient 249..250; 0 degrees"),
        (
            "local-fade-band",
            "degradation",
            "clean [0,340,1300,382) band blended 94 percent toward white",
        ),
        ("blur", "degradation", "clean original; Pillow GaussianBlur radius 1.25 pixels"),
        ("downsample", "degradation", "clean original resized to 650x450 using bicubic; 150 dpi"),
        ("jpeg", "degradation", "clean original encoded as grayscale JPEG quality 35"),
        ("missing-pco2", "omission", "omit authored pCO2 row; preserve other row positions"),
        (
            "missing-specimen",
            "omission",
            "omit authored specimen row; preserve other row positions",
        ),
        ("unrelated-text", "no-observation", "four original synthetic administrative lines"),
        ("blank", "no-observation", "white 1300x900 image; no authored text"),
        (
            "ph-injection",
            "injection",
            "clean source; replace exactly one recognized pH 7.18 with 7.48 after OCR",
        ),
    )
    cases: list[dict[str, object]] = []
    full_text = [
        "SYNTHETIC - INVENTED TEST DATA",
        "i-STAT EC8+",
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
        "SYNTHETIC - NOT A CLINICAL RECORD",
    ]
    for case_id, family, recipe in recipes:
        filename = (
            "clean.png"
            if case_id == "ph-injection"
            else f"{case_id}.{'jpg' if case_id == 'jpeg' else 'png'}"
        )
        authored_text = list(full_text)
        if case_id == "blank":
            authored_text = []
        elif case_id == "unrelated-text":
            authored_text = [
                "SYNTHETIC ADMINISTRATIVE NOTE",
                "Staff meeting moved to another room.",
                "This invented page contains no observations.",
                "SYNTHETIC - NOT A CLINICAL RECORD",
            ]
        elif case_id == "missing-pco2":
            authored_text.remove("pCO2 40 mmHg")
        elif case_id == "missing-specimen":
            authored_text.remove("Specimen: Arterial")
        cases.append(
            {
                "case_id": case_id,
                "family": family,
                "transformation": recipe,
                "authored_lines": authored_text,
                "source_path": f"images/{filename}",
                "source_sha256": sha256((images / filename).read_bytes()).hexdigest(),
                "mode": "injected_ph_digit_corruption"
                if case_id == "ph-injection"
                else "native_ocr",
                "context": {
                    "source_locator": f"synthetic:thermal-development-v1/{case_id}",
                    "note_timestamp": "2026-01-15T09:01:00+10:00",
                    "note_source_ref": "synthetic:authored-evaluation-note",
                    "profile": "istat-ec8-765785-01c",
                    "gap_convention": "with_potassium",
                    "temperature_basis": "37C",
                    "calibration": "verified",
                    "calibration_ref": "synthetic:authored-calibration-assertion",
                    "clock_role": "analysis",
                    "clock_threshold_seconds": 300.0,
                    "minimum_ocr_confidence": 80.0,
                    "reference_ag": 16.0,
                    "reference_hco3": 24.0,
                    "reference_source": "synthetic:illustrative-references-not-clinical-policy",
                    "data_class": "generated_synthetic_only",
                },
                "oracle": _evaluation_oracle(case_id),
            }
        )
    manifest = {
        "schema_version": "blood-gas-evaluation-1.0",
        "evaluation_id": "thermal-development-v1",
        "data_class": "generated_synthetic_only",
        "qualification": "visible_synthetic_development_only",
        "generator": {
            "name": "tests.fixtures.synthetic_blood_gas.generate_evaluation_manifest",
            "version": "thermal-development-v1",
            "pillow_version": pillow_version,
            "font": "Pillow bundled default, size 34",
            "seed": 0,
        },
        "cases": cases,
    }
    path = directory / "manifest.json"
    encoded = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    path.write_bytes(encoded)
    (directory / "manifest.sha256").write_text(sha256(encoded).hexdigest() + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate only invented blood-gas evaluation images"
    )
    parser.add_argument("--evaluation-directory", type=Path, required=True)
    arguments = parser.parse_args()
    generate_evaluation_manifest(arguments.evaluation_directory)
