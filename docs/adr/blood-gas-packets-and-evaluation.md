# Blood-gas document selection, bundle verification and OCR measurement

## Decision and authority

Date: 13 December 2026 (Australia/Brisbane). Status: accepted for bounded
synthetic engineering under the user's instruction to continue implementation.
Base: `c389877e5d8143525df92b2c93f3aa9cab284dc0`, the received blood-gas PR #233.
This decision is recorded before the continuation's production implementation.

Extend the optional blood-gas adapter with physical evidence-bundle verification,
explicit document/page/crop selection and an executable synthetic OCR evaluation.
Retain [the original ADR](./blood-gas-adapter.md), its historical observations,
and the unchanged `blood-gas-1.0` receipt contract. This increment extends the
earlier document-ingestion exclusion only within the explicit bounds below.
It does not qualify clinical data, manufacturer layouts or decision-time numeric
admission. Track 13 owns assurance, Track 12 scientific qualification, and
Track 19 general document geometry/runtime qualification.

## Fit and remaining gap

| Existing component | Reuse and bounded addition |
| --- | --- |
| Blood-gas receipt replay | Preserve metadata/semantic replay; add optional verification against actual retained source, processed image and TSV bytes |
| Blood-gas image preprocessing and TSV parser | Reuse the same transformation and parser; normalize oversized TSV-field and decompression-bomb failures at their input boundaries |
| `adapters.spirometry_evidence.document.read_page` | Reuse its bounded PNG/PDF reader and PDFium lock unchanged; no second renderer or native-text extraction path |
| Track 19 document grounding and DocLang projection | Preserve their existing coordinate/qualification contracts; do not pretend their identity/full-page-resize transforms cover deskewed crops |
| D0/D1 independent evaluation conventions | Reuse frozen literal expectations, complete denominators, field errors, useful coverage and null undefined ratios |
| D2/D3 timeline and decision views | Preserve their source, recipient and availability gates; this increment does not infer recipient knowledge or admit numbers |

Current receipt replay intentionally does not open sidecars. A replay success
therefore does not establish that retained `processed.png` or `ocr.tsv` still
matches the receipt. The current image fixture also measures only a narrow
single-column synthetic layout. Those are capability gaps, not retrospective
claims that the received receipt-only interface authenticated OCR pixels.

## Physical bundle verification

Add `verify_evidence_bundle(value, *, source_path, evidence_directory,
expected_source_sha256=None)`, returning the unchanged, still-unverified
`BloodGasEvidenceReceipt` only after all checks succeed:

1. Validate the strict receipt and recompute its semantics before external-file
   access. Preserve the optional independently retained original-image digest.
2. Read the explicitly supplied original image, `processed.png` and `ocr.tsv`
   with existing byte/dimension limits. Reject missing, non-regular, oversized
   or inconsistent evidence rather than falling back to receipt-only replay.
3. Check their exact byte hashes. Decode the retained processed PNG and verify
   its format, mode, dimensions and displayed pixels against preprocessing of
   the supplied original. Check the recorded preprocessing version, OCR
   configuration and deskew angle. Compare decoded pixels rather than requiring
   identical PNG compression bytes from a different encoder build.
4. Parse the retained TSV and require exact line text, order, confidence and
   bounding boxes to agree with the receipt. This proves agreement among retained
   representations, not recognition correctness or authenticated engine execution.
5. For the already supported declared pH injection, first verify the parent TSV
   transcript hash, then exactly one `pH 7.18` to `pH 7.48` substitution. All
   other text, order, scores and boxes remain identical. Undeclared edits and
   unsupported simulations fail.

The old receipt-only API remains available and explicitly named. A caller that
requests physical verification must supply the required files; absence is not
a successful weaker mode. Bundle verification never changes confidence,
review requirements, clinical permission or admitted values.

## Explicit document selection

Add `extract_document_receipt(path, context, *, page_index, crop_bbox,
render_scale, evidence_directory)` and a companion verifier taking the original
document and retained evidence directory explicitly.

The caller must declare a zero-based page index, render scale, and integer
`(left, top, right, bottom)` crop in rendered-page, top-left, half-open pixel
coordinates. PNG requires page zero and scale one. PDF rendering uses the shared
page reader with `text_regions=()`, retaining its 16 MiB input, 100-page,
12-million-pixel and render-scale bounds. Reject multi-frame PNG before calling
the shared reader. The crop must be nonempty, within the page and satisfy the
blood-gas limits of 4 million pixels, a 4096-pixel edge and 8 MiB encoded bytes.
Retained page PNGs have a separate 40 MiB cap. Reject PNGs with any nonopaque
pixels before the shared reader's RGB conversion can expose otherwise hidden
colour values; genuinely opaque alpha/palette sources remain supported. Reject
nonidentity EXIF orientation on source and retained PNGs because this interface
does not apply display-orientation transforms.

Use a separately versioned strict `DocumentExtractionReceipt` envelope
(`blood-gas-document-1.0`) around the unchanged blood-gas receipt. Bind the
original document hash, selected page and scale, renderer/runtime versions,
page PNG hash/dimensions, explicit crop rectangle, crop PNG hash/dimensions,
nested receipt and canonical envelope digest. The nested source hash is the
crop PNG hash, never the original PDF hash. Selection is caller-declared; it
does not prove automatic single-slip detection or document completeness.

A fresh evidence directory retains `page.png`, `crop.png`, and the existing
`ocr/processed.png` and `ocr/ocr.tsv` sidecars. Do not overwrite previous outputs.
If extraction fails after artifacts were created, retain that partial attempt
and emit no successful document receipt.

Verification re-renders the supplied original using the recorded supported
runtime, checks retained page pixels and hashes, reconstructs the selected crop,
and then invokes physical bundle verification. Changed source/page/crop bytes,
selection, runtime, geometry or nested identities fail. Runtime mismatch is an
explicit unsupported replay state, not a silent new rendering assumption.

Keep OCR boxes in `processed_image_pixels`. Deskew uses an expanded canvas, so
adding the crop offset is not a valid inverse transform. This increment does
not emit inferred page polygons or native-PDF coordinates.

The shared reader already serializes PDFium calls and closes native objects.
Do not acquire its non-reentrant lock again around `read_page`. The upstream
[Python API documentation](https://pypdfium2.readthedocs.io/en/stable/python_api.html)
requires serialization of PDFium operations and explicit native-object lifetime
care. Other PDFium users in the same process must also serialize their calls or
use process isolation. These bounds are not a sandbox for hostile documents.
Use the already locked PDFium version in an optional `blood-gas-pdf` extra;
retain empty core dependencies and the portable Markdown skill boundary.

## Frozen synthetic OCR evaluation

Freeze a 14-case development manifest and generated image identities before
running the extractor. The generator belongs to the existing synthetic-fixture
module. The installable evaluator consumes already-generated, hash-pinned images
and strict literal expectations; it must not import test fixtures or generate
its expected answers from production extraction/consistency functions.

Prespecify clean, current faded, left/right skew, stronger fade, local fade-band,
blur, downsampled, JPEG, missing-pCO2, missing-specimen, unrelated-text, blank and
declared post-OCR pH-injection cases. Retain authored text, transformation recipes,
case/family identities and explicit contexts. These visible variants are
development material, not independent clinical or manufacturer-layout samples.

Validate the complete manifest, relative paths, contexts, oracle fields and
input hashes before OCR. Reject invalid manifests rather than selectively
executing their usable subset. Count every declared execution, including
failures, no-output states and abstentions. Score exact expected/emitted field
tuples, omissions, duplicates, unexpected fields, wrong numeric candidates,
specimen/timestamp agreement, check/clock outcomes and useful resolved coverage.
Undefined ratios are null. Empty output or correct abstention cannot earn
perfect extraction recall. Separate actual OCR observations from declared
post-OCR fault-injection results.

Retain original images, processed PNGs, TSVs, receipts, per-case errors, aggregate
scores and a runtime/source-identity manifest. Separate runtime observations
from deterministic content. Record the installed engine/configuration and
language-data identity when available; unavailable evidence is explicit.
Test the scorer against missing/duplicate/fabricated outputs and wrong values
with correct analyte labels. Keep failed cases in the reported denominator.

## Acceptance and compatibility

Required evidence includes independent reviews; strict schema and zero-debt
typing; malicious/ambiguous path and byte-limit failures; physical sidecar
tampering; declared simulation ancestry; wrong PDF/page/crop/runtime identities;
PNG multi-frame rejection; nontrivial skew with separate coordinate frames;
actual local PDF rendering and OCR; scorer self-tests; and a retained execution
of every frozen case. The evaluator may honestly report recognition errors:
its software acceptance does not require hiding them or declaring OCR qualified.

Run focused tests, repository governance and the full hosted quality matrix.
Preserve unavailable local socket tests and prior failed CI observations.
Receive through a normal checked PR under the user's standing merge authority.
Keep the previously received adapter's acceptance separate from this increment.
Roll back the new envelope/evaluator/CLI options without rewriting old receipts.
