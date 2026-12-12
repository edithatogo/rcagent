# Spirometry evidence adapter

An optional, local adapter for **generated-synthetic** PNG/PDF spirometry
reports. It extracts calibrated flow-volume and volume-time traces and printed
FEV1, FVC, FEV1/FVC and PEF values, then records the technical evidence available
for review. It never supplies a clinician's interpretation.

The [ADR](../../docs/adr/spirometry-adapter.md) records the scientific rules,
dependency/rights decisions and support limits. The
[delivery receipt](../../conductor/tracks/cognitive-autopsy_20261107/spirometry-evidence-20261202.md)
records tests and review. `skills/rca-investigation` is unchanged.

## Install and try the invented example

From a repository checkout:

```bash
uv sync --locked --extra spirometry
uv run python - <<'PY'
from pathlib import Path
from tests.fixtures.synthetic_spirometry import generate_report
from adapters.spirometry_evidence.serialization import canonical_json

example = generate_report(Path("spirometry-demo"), "normal")
(example.pdf_path.parent / "layout.json").write_text(
    canonical_json(example.layout), encoding="utf-8"
)
PY
uv run python -m adapters.spirometry_evidence \
  --input spirometry-demo/normal.pdf \
  --layout spirometry-demo/layout.json \
  --age-years 40 --generated-synthetic \
  --output spirometry-demo/receipt.json
```

The built wheel includes both `adapters` and the shared `tools` package. The
serializer's `tools.json_shapes` import is an internal, standard-library-only
helper shipped in that distribution. Install the complete distribution.

The generator also creates a PNG and a scanned PDF. The native-text PDF has
visible printed text; the parser reads actual PDF text and rendered curve
pixels. The separately returned oracle is not given to the extractor.
Available fixture kinds are `normal`, `obstructive`, `poor_effort` and
`cough_artifact`. These illustrate trace shapes and extraction behaviour, not
population physiology or diagnosed conditions.

The CLI refuses to overwrite an existing output file. It requires an explicit
synthetic declaration; that declaration is not a patient-data detector or a
de-identification procedure. Supply invented material only.

## Template and OCR contract

This version requires an explicitly reviewed layout: page/crops, observed axis
tick positions and labels/units, trace colour and branch, pre/post identity and
manoeuvre association. It does not automatically recognise arbitrary vendor
reports. Tick calibration supports orientation changes and declared scale
changes; uncertain overlaps, ambiguous columns, missing units and disconnected
traces are rejected. Monochrome or unresolved overprinted curves require a new
qualified template or explicit abstention.

`configuration.parse_layout` reads the JSON form of `ReportLayout`. Unknown
fields, duplicate JSON fields, non-finite values and incompatible units are
rejected. Tables explicitly declare `manoeuvre` or `session_summary` association.
Summary values are retained without assigning them to a selected loop.

Printed-number rounding uncertainty uses the same table grammar and unit
conversion as extraction. Compact rows such as `FEV1:3.50L` retain their two
decimal places and convert uncertainty consistently with spaced rows. Adapter
version `0.1.1` introduced this correction. Version `0.1.2` additionally checks
printed FEV1, FVC and ratio consistency using their rounding intervals, and
rejects technical session grades that contradict retained manoeuvre quality.
Unknown manoeuvre acceptability cannot be promoted to a definitive session
grade by replacing a typed receipt component.

Raster text requires an explicitly supplied local `OCRPort`. Without it,
curves remain available and printed values remain unavailable. The included
`TesseractOCR` bridge requires an absolute executable path, executable SHA-256,
absolute trained-data directory, English trained-data SHA-256 and declared
engine version. It rechecks both byte identities before each execution, uses
fixed argv without a shell, and applies input/output/time bounds. It does not
install OCR or download language data.

For the CLI, supply those settings in an `--ocr-config` JSON file:

```json
{
  "executable": "/absolute/path/to/tesseract",
  "expected_sha256": "<64-lowercase-hex-digest>",
  "traineddata_directory": "/absolute/path/to/tessdata",
  "traineddata_sha256": "<eng.traineddata-digest>",
  "engine_version": "<observed-version>",
  "timeout_seconds": 10
}
```

The placeholders must be replaced with the actual local tool identities.
Only digests and bounded engine/configuration metadata enter receipts; local
paths are not exported. A caller-supplied OCR implementation remains the
caller's responsibility: a Python interface cannot provide an OS/network
sandbox. PDFium calls in this adapter share a mutex; other PDFium users in the
same process must share it or use process isolation.

## Technical quality and patterns

The Python API is `pipeline.build_receipt`. It accepts optional, explicitly
associated `QualityEvidence`, `SessionDeclaration` and `ReferenceValues`.
The default has no operator evidence, complete inventory, acquisition order or
reference values. Accordingly, a clean-looking scan normally produces unknown
technical checks, no definitive session grade and `not_assessed` patterns.

The `source_sha256` on a quality or inventory declaration identifies its
supporting evidence source, which may differ from the report. Supplying that
declaration to `build_receipt` explicitly associates it with this invocation's
report and listed manoeuvres. The adapter validates those identifiers and
records the association; it does not independently establish that the supporting
evidence belongs to the report or detect accidental reuse across reports with
the same manoeuvre identifiers. Standalone pre-associated evidence would need
a separately validated target-report identity before such a contract is offered.

Quality checks implement the supported ATS/ERS 2019 rules with conservative
measurement intervals. FEV1 and FVC acceptability, usability and grades are
independent; pre/post sessions are independent. A missing assessment is never
converted to a failed effort or a passing test. Candidate cough/cutoff geometry
can withhold a conflicting clean-effort assertion; it cannot establish the
clinical cause of the shape or the absence of other artefacts.

The displayed flow-volume loop does not supply a unique time base. FEV1 and
BEV need suitable volume-time evidence and time origin. Nonzero image
uncertainty prevents use of an unqualified inferred tangent origin; an explicit
source-supported origin can be assessed with its uncertainty. Resolution may
still prevent a useful BEV, derivative or 25 mL plateau estimate. Raw signed
samples whose interval includes zero are preserved with an explicit flag;
they are not silently clipped to make a test pass.

GLI is a source of reference values, not an effort-quality test. This adapter
does not select an equation or include GLI coefficient tables. It accepts
source/version-, rights- and applicability-tagged supplied references and
provides general LMS arithmetic. Test coefficients are invented. No ethnicity,
sex, age or height is inferred for reference selection.

Automated LLN observations require complete, eligible A/B sessions under this
adapter's conservative engineering policy. Lower-quality results may still be
useful to a clinician; the software withholds its automatic pattern. Labels
include `low_ratio`, `preserved_ratio_low_fvc` and `low_ratio_low_fvc`.
Restriction or a mixed impairment is not confirmed by spirometry alone.
Bronchodilator comparisons require comparable pre/post evidence and use
`(post - pre) / predicted * 100 > 10`, with uncertainty retained.

## Receipt and optional model interface

`SpirometryEvidenceReceipt` is an immutable, runtime-checked dataclass with:

- Separate source, render, extraction/layout/OCR and analysis-configuration
  digests; exact runtime versions and canonical JSON.
- Printed tokens/units/regions, calibrated curves, uncertainty and conflicts.
- Geometric observations, technical checks/session grades and reference
  observations in distinct fields.
- Source-tagged supplemental evidence and inventory/order declarations.
- Optional model assessments bound to the exact source and extraction digest.
- Fixed `clinician_interpretation="not_performed"`,
  `clinical_qualification="none"` and `requires_authorised_review=true`.

Nested runtime validation rejects unsupported diagnostic labels and attempts
to change those authority fields. Receipt pattern/bronchodilator assessments
must agree with the supplied technical/reference evidence. This verifies the
software record's consistency; it does not certify the truth of a caller's
source or operator declarations.

`SpirometryModelPort` defines a replaceable research interface. No model is
invoked by `build_receipt` or the CLI. A separately admitted runner can produce
a `ModelAssessment`, which can be attached using `dataclasses.replace`; a
mismatched source/extraction digest is rejected and technical checks are
preserved. The port does not enforce a third-party implementation's isolation.

SpiroLLM remains an unqualified candidate. Its author repository describes raw
signal inputs and CC-BY-NC-SA code; a deployable checkpoint/version and its
effective licence were not verified. No weights, clinical data, upstream
download script or inference runtime are included.

## Validation

```bash
uv sync --locked --extra validate --extra test --extra lint --extra assurance
uv run python -m tools.validate_repository
uv run python -m tools.full_validation
```

The test extra installs the pinned image/PDF dependencies, so their tests do
not silently skip. Actual local Tesseract tests report a skip only if that
optional executable or its language data are absent. Fixtures cover native
and raster PDFs, phase/branch identity, units, scaling, malformed inputs,
technical/reference boundaries and provenance/authority tampering. Existing
zero typing debt, security baselines and the 90% branch-coverage floor apply
to the adapter too. See the delivery receipt for exact observed results and
the remaining real-device/layout/clinical qualification work.
