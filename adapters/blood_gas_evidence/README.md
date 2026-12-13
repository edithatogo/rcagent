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

To verify the actual retained files as well, supply **both** the original image
and evidence directory:

```bash
uv run --no-sync python -m adapters.blood_gas_evidence validate blood-gas-demo/receipt.json --source blood-gas-demo/slip.png --evidence-dir blood-gas-demo/receipt.evidence
```

This checks exact source/sidecar byte hashes, replays preprocessing and compares
decoded processed pixels, deskew geometry and every TSV line's text, score and
box. It supports the explicitly declared pH-injection parent/child relationship.
Missing files, unsupported transformations and inconsistent retained data fail;
requesting only one physical-verification argument is an error. Receipt-only
replay remains available and is identified as such in the command's summary.
Neither mode authenticates OCR execution or proves that recognized text matches
the source image. Physical verification returns the same unverified receipt.

The Python API is `extract_receipt(image_path, context,
evidence_directory=new_directory)`. Omitting the evidence directory gives an
ephemeral extraction API; retain sidecars for inspectable evidence. For
already-produced structured OCR, `build_receipt(extraction, context)` applies
the same checks. Neither API supplies clinical verification or D3 entitlement.

## Explicit document page and crop

PNG/PDF selection uses the existing bounded spirometry page renderer. Install
the separately optional PDF dependencies with `--extra blood-gas-pdf`; core
dependencies remain empty. Select the page, scale and rectangle yourself. For
example, for an invented packet with a slip at these declared coordinates:

```bash
uv run --no-sync python -m adapters.blood_gas_evidence extract-document synthetic-packet.pdf --context blood-gas-demo/context.json --page-index 1 --render-scale 2 --crop 120 240 1420 1140 --output blood-gas-demo/document-receipt.json
uv run --no-sync python -m adapters.blood_gas_evidence validate-document blood-gas-demo/document-receipt.json --source synthetic-packet.pdf --evidence-dir blood-gas-demo/document-receipt.evidence
```

`--page-index` is zero-based. The rectangle is `(left, top, right, bottom)` in
the rendered page's pixels, with top-left origin and excluded right/bottom
edges. PNG requires page zero and scale one. The new `blood-gas-document-1.0`
envelope binds the original document, renderer/runtime versions, selected page
and crop, and the unchanged nested `blood-gas-1.0` receipt. The nested source
hash belongs to `crop.png`, not to the original PDF. Verification takes the
original document and retained directory explicitly, re-renders the page,
reconstructs its crop, and verifies the nested OCR bundle.

The fresh evidence directory contains `page.png`, `crop.png`,
`ocr/processed.png`, and `ocr/ocr.tsv`. A failed extraction retains artifacts
already produced and emits no successful document receipt. The wrapper rejects
animated PNGs, nonopaque pixels and nonidentity EXIF orientation. PDF input is
limited to 16 MiB, 100 pages, render scale 0.25–4 and 12 million pixels per page;
crop limits match the single-slip adapter. Runtime mismatch is an explicit
unsupported replay state. Retained PNG byte hashes must match, while replay
compares decoded pixels so valid alternative compression does not masquerade as
a changed rendering.

The Python APIs are `extract_document_receipt(...)` and
`verify_document_receipt(...)` in `adapters.blood_gas_evidence.document`.
`validate_document_receipt(...)` checks metadata and nested semantics only;
it is not physical verification. OCR boxes remain in `processed_image_pixels`:
deskew can expand the crop canvas, so adding the crop offset is not a valid
inverse mapping. The caller's selection does not establish that a page contains
exactly one slip or that every slip in a packet has been found.

## Opt-in, traceable clock review

The separate `blood-gas-clock-review-1.0` envelope can propose removal of OCR
spaces from a uniquely recognised timestamp. The
[clock-review ADR](../../docs/adr/blood-gas-clock-review.md) defines the bounded
`iso-t-ascii-space-1.0` profile. It deletes only literal ASCII spaces when the
complete result has fixed-width ISO fields and an existing uppercase `T`.
Every digit, sign and separator is preserved. Unsupported labels, missing
digits, Unicode whitespace, alternatives and absent/unknown offsets are not
repaired. Calendar and offset validity still use the existing interpreter.

```bash
uv run --no-sync python -m adapters.blood_gas_evidence review-clock blood-gas-demo/receipt.json --output blood-gas-demo/clock-review.json
uv run --no-sync python -m adapters.blood_gas_evidence validate-clock-review blood-gas-demo/clock-review.json
uv run --no-sync python -m adapters.blood_gas_evidence validate-clock-review blood-gas-demo/clock-review.json --source blood-gas-demo/slip.png --evidence-dir blood-gas-demo/receipt.evidence
```

The review embeds the complete unchanged parent. Its `normalisation` records
the original body, exact source span, original box and confidence, proposed
expression and every deleted space run. Source spans use Unicode code points
in the original joined transcript; deletion spans are relative to the printed
timestamp body. The derivative `assessment` omits the original alert's
`printed_timestamp` field so a candidate cannot be presented as printed evidence.
`comparison_basis` identifies whether the assessment uses the original receipt
or a proposed candidate. Existing extraction commands remain unchanged.

A resolved candidate alone cannot establish a usable time. Original OCR
confidence, note uncertainty, calibration provenance, event role and ambiguity
gates still apply. The parent observations, physiological checks and confidence
are unchanged; all reviewed timelines retain empty admitted values and unknown
recipient availability. In particular, a low-score timestamp may gain a lexical
candidate while its comparison remains unassessable and its timeline withheld.

The APIs in `clock_review.py` are `build_clock_review`, `validate_clock_review`,
`read_clock_review` and `verify_clock_review`. Replay rejects changed proposals,
spans, traces, assessments and parents even if an envelope hash is recomputed.
Both validation commands/API modes can also bind an independently retained
source digest and **canonical parent receipt digest** (`receipt_sha256`, not
the hash of the JSON file bytes). Physical verification requires both the
original crop and evidence directory; summaries identify `receipt_only` or
`physical_bundle`. A document's nested `blood_gas` receipt can be reviewed
through the API, using `crop.png` and its `ocr/` directory for physical replay.
No OCR engine is invoked by clock review.

## Frozen OCR development evaluation

The committed [14-case manifest](../../evaluation/blood-gas/thermal-development-v1/manifest.json)
contains literal authored expectations, full synthetic contexts, transformation
recipes and pinned image hashes. The fixture generator authored this set before
the extraction run. The installable evaluator reads existing files and never
imports test fixtures or derives truth from its physiological calculations.

```bash
uv run --no-sync python -m adapters.blood_gas_evidence evaluate evaluation/blood-gas/thermal-development-v1/manifest.json --output blood-gas-development-run
```

The output directory must be new. Every declared image and oracle is validated
before OCR starts; all cases execute, including blank/unrelated inputs and
failed recognition. Each case retains its original image, produced sidecars,
receipt when available, and score or explicit error. `evaluation.json` records
complete denominators, missing/duplicate/extra fields, raw-value/unit and
normalized-value errors, specimen/time/check agreement, useful coverage and
separate native-OCR and injected-fault cohorts. Undefined ratios are `null`;
an empty result cannot earn perfect extraction recall. Correct values withheld
by conservative gates are counted descriptively, without calling every such
decision an error.

`runtime.json` separately records observed implementation hashes, engine and
Python/Pillow versions, language-data identity when available and durations.
Timing observations do not enter the deterministic scoring digest. These
visible generated variants measure one development layout; they are not
manufacturer-layout or clinical qualification. A completed evaluation may
report substantial recognition errors and failed cases.

### Paired replay of retained clocks

The separate [clock-review manifest](../../evaluation/blood-gas/clock-review-development-v1/manifest.json)
declares literal expected outcomes for all 14 retained cases, including the
blank slip's unavailable parent. Its decoded expectations were committed before
the new implementation and replay. A later
[serialization correction](../../evaluation/blood-gas/clock-review-development-v1/serialization-correction.json)
escapes the negative control's U+00A0 without changing any decoded case or
expectation; the original run and raw-input identities remain retained. The
profile and these expectations were designed
after observing the original OCR results: this is development evidence, not a
blinded accuracy study or a new OCR run.

```bash
uv run --no-sync python -m tools.blood_gas_clock_review_probe evaluation/blood-gas/clock-review-development-v1/manifest.json --input-root . --output-dir blood-gas-clock-review-run
```

The runner checks every declared input hash, parent receipt, original report
and complete ordered case denominator before creating output. Relative input
references must remain inside the explicit input root. Available cases undergo
physical image/TSV verification. Original failures remain unavailable; new
execution failures remain visible and produce an unsuccessful CLI result.
Every successful review, original case result and paired result is retained.
The report separates native and injected cohorts and counts resolved candidate
clocks, assessable comparisons and candidate bindings separately. It does not
overwrite or rescore the original OCR evaluation. `runtime.json` records the
installed implementation, dependency-lock and runtime identities separately
from the deterministic study digest and case timings.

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
uv run --no-sync python -m pytest tests/test_blood_gas_evidence.py tests/test_blood_gas_imaging.py tests/test_blood_gas_bundle.py tests/test_blood_gas_document.py tests/test_blood_gas_evaluation.py tests/test_blood_gas_cli.py
uv run --no-sync python -m pytest tests/test_blood_gas_clock_review.py tests/test_blood_gas_clock_review_cli.py tests/test_blood_gas_clock_review_probe.py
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
and a 4,096-pixel edge. OCR has bounded time/output/line/word limits. The explicit
document wrapper adds bounded page/crop selection; automatic detection of
multiple taped slips, broad vendor-layout support, real data, clinical deployment
and complete D3 decision-packet integration are not qualified by these synthetic
tests. Engine version and configuration
are recorded per receipt; the accompanying execution receipt also records the
observed Pillow version and English trained-data digest.
