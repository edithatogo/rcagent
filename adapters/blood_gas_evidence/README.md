# Blood gas thermal slip adapter

Optional local extraction and mathematical consistency checks for **generated
synthetic slips only**. See the [ADR](../../docs/adr/blood-gas-adapter.md) for
scientific sources, design decisions and qualification limits.

The adapter restores a separate image view, runs local Tesseract, retains exact
OCR text and coordinates, and emits a `BloodGasEvidenceReceipt`. It never
diagnoses an acid-base disorder or automatically verifies a clinical number.
`timeline.admitted_values` is always empty. A consistent equation still
requires review against the original image.

## Install and generate an example

From the repository checkout, use the committed lock:

```bash
uv sync --locked --extra validate --extra test --extra lint --extra assurance --extra blood-gas
```

Image extraction additionally requires an **already installed local Tesseract
5 executable with English language data**. Missing engines fail explicitly;
this adapter never downloads dependencies, weights or language data. Pillow
and jsonschema are pinned optional Python dependencies; the Markdown skill
package is unaffected.

Generate an invented image and its explicitly synthetic configuration:

```python
import json
from pathlib import Path

from adapters.blood_gas_evidence.contracts import (
    Context,
    ClockRole,
    GapConvention,
    Profile,
    TemperatureBasis,
)
from tests.fixtures.synthetic_blood_gas import render_slip

out = Path("blood-gas-demo")
out.mkdir(exist_ok=False)
render_slip(out / "slip.png", fade=True, skew_degrees=2.0)
context = Context(
    source_locator="synthetic:slip-1/page-1/crop-1",
    note_timestamp="2026-01-15T09:00:00+10:00",
    note_source_ref="synthetic:note-1",
    profile=Profile.ISTAT,
    gap_convention=GapConvention.WITH_K,
    temperature_basis=TemperatureBasis.STANDARD,
    clock_role=ClockRole.ANALYSIS,
    reference_ag=16.0,
    reference_hco3=24.0,
    reference_source="synthetic:illustrative-reference-values",
)
(out / "context.json").write_text(json.dumps(context.as_dict(), indent=2))
```

The example leaves clock calibration unknown. Its reference values are
invented fixture inputs, not a clinical reference policy. The synthetic-data
declaration is a caller assertion, not an automated test of anonymisation or
permission to process patient material.

## Extract and replay

```bash
uv run --no-sync python -m adapters.blood_gas_evidence extract blood-gas-demo/slip.png --context blood-gas-demo/context.json --output blood-gas-demo/receipt.json
uv run --no-sync python -m adapters.blood_gas_evidence validate blood-gas-demo/receipt.json
```

Extraction creates `receipt.evidence/processed.png` and
`receipt.evidence/ocr.tsv` beside the receipt. The original input remains
unchanged. These sidecars match the recorded hashes; bounding boxes use the
processed image's pixels, and text spans use Unicode code points in the
newline-joined OCR transcript. Use `--evidence-dir` to choose another **new**
directory. Existing receipts and evidence directories are never overwritten.

Use `validate --source-sha256 <independently-retained-image-digest>` to bind
replay to a separately retained image identity. Semantic replay detects
changed results, provenance inconsistency and conflicting duplicate JSON
keys; an unkeyed receipt digest is not authentication.

The Python API is `extract_receipt(image_path, context,
evidence_directory=new_directory)`. Omitting the evidence directory gives an
ephemeral extraction API; retain sidecars for inspectable evidence. For
already-produced structured OCR, `build_receipt(extraction, context)` applies
the same checks. Neither API supplies clinical verification or D3 entitlement.

## Reading the result

| Field | Meaning |
| --- | --- |
| `observations` | Raw label/value/unit, normalised **candidate**, rounding precision, OCR score, exact line/span/box and withholding reasons |
| `checks[0]` | Henderson–Hasselbalch consistency under the explicitly selected manufacturer equation, actual bicarbonate and 37°C basis |
| `checks[1]` | Explicit K-inclusive or K-exclusive AG and comparison with a readable, compatible printed gap |
| `checks[2]` | Delta gap and, when mathematically defined, delta ratio using supplied reference values; no clinical interpretation |
| `clock_alert` | Original/parsed analyser time, separate note clock, signed note-minus-analyser interval and discrepancy reasons |
| `timeline` | Candidate event windows only with supported role, verified calibration provenance and no timing conflict; recipient availability stays unknown |
| `confidence` | `unverified`, `low` after extraction/conflict issues, or `withheld` when no analytes are readable; never a probability of clinical correctness |

A pH candidate of `7.48` beside pCO₂ `40 mmHg` and actual HCO₃ `14.9 mmol/L`
fails the i-STAT consistency check. All three involved candidates are withheld;
the adapter does not replace `7.48` with `7.18`. K corruption requires relevant
redundancy, such as a readable K-inclusive printed AG; HH alone cannot catch it.
Standard bicarbonate, total CO₂, corrected-temperature fields, unknown units,
duplicated rows and unreadable labels are never silently substituted.

## Validation and limits

```bash
uv run --no-sync python -m pytest tests/test_blood_gas_evidence.py tests/test_blood_gas_imaging.py tests/test_blood_gas_cli.py
uv run python -m tools.validate_repository
uv run python -m tools.full_validation
```

The synthetic generator has `consistent`, `ocr_digit_corruption` and
`uncalibrated_clock` scenarios. `corrupt_ph` deliberately changes an observed
OCR transcript after extraction, retaining the original image/TSV identity and
parent transcript hash. It is a separate controlled fault injection, not a
claim that the OCR engine naturally produced that error. Actual OCR tests skip
explicitly if the optional Tesseract executable is absent; parser, arithmetic,
schema and image-preprocessing tests still run.

Inputs are cropped single PNG/JPEG/TIFF slips, at most 8 MiB, 4 million pixels
and a 4,096-pixel edge. OCR has bounded time/output/line/word limits. PDF
rasterisation, multiple taped slips on a page, broad vendor-layout support,
real data, clinical deployment and complete D3 decision-packet integration
are not qualified by these synthetic tests. Engine version and configuration
are recorded per receipt; the accompanying execution receipt also records the
observed Pillow version and English trained-data digest.
