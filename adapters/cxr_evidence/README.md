# Synthetic CXR evidence adapter

This optional Python package produces retrospective evidence receipts for
investigator review. It admits **invented images only**, has no configured model,
does not download weights, and makes no diagnosis or judgement about whether a
tube/line is safe to use. See the
[architecture decision](../../docs/adr/cxr-evidence-adapter.md) for the model audit,
governance, scope and future qualification requirements.

## Install and validate

For the optional package in a checkout:

```bash
uv sync --locked --extra cxr
```

For the complete development and CI environment:

```bash
uv sync --locked --extra validate --extra test --extra lint --extra assurance
uv run python -m tools.validate_repository
uv run python -m tools.full_validation
```

The test extra includes the same image dependencies. Neither installation
includes Transformers, PyTorch, a VLM, a model downloader or model weights. The
portable Markdown skill does not depend on this Python package.

## Public API

| API | Contract |
|---|---|
| `PixelReview` | Exact source SHA-256, synthetic construction method, bounded evidence reference, and zero burned-in-PHI assertion |
| `admit_image(data, review=..., projection=..., rotation=..., inspiration=...)` | Validate the source envelope and synthetic assertion, then return a source-bound image with a metadata-free full-field raster; reject unknown or real origins |
| `CxrInferenceBackend.describe()` | Return a versioned backend identity with runtime/device/preprocessing/head/weight provenance, supported tasks/projections and declared offline execution |
| `CxrInferenceBackend.infer(CxrRaster)` | Receive only width, height, grayscale bytes and raster hash; return checked JSON signals |
| `build_receipt(image, context=..., backend=None)` | Cross-reference supplied source-bound accounts/actions; an absent backend yields an explicit abstention |
| `CxrEvidenceReceipt.from_document(value)` | Validate schema, semantics, source links and derived comparisons; reject altered or inconsistent values |
| `receipt.to_json()`, `receipt.sha256` | Canonical sorted-key finite JSON and its SHA-256; no current time, local filename or random ID |
| `export_overlay_svg(image, receipt)` | Deterministic self-contained SVG with embedded grayscale PNG, boxes, optional heatmaps and visible research labels |

The complete interoperable shape is in
[`receipt.schema.json`](./receipt.schema.json). It supplies separate definitions
for backend identity, backend result, image provenance, account/action context
and the complete `CxrEvidenceReceipt` version `0.1.0`. Unknown keys and versions
fail closed. Inputs are checked as `object` at JSON boundaries; a static type
annotation is not accepted as runtime validation.

The repository's independent
[synthetic helper](../../tests/cxr_helpers.py) illustrates complete context and
mock backend payloads. It is a test fixture, not a model adapter or medical
interpretation example. The
[phantom generator](../../tests/fixtures/synthetic_cxr.py) produces grayscale
thoracic shapes and invented line markers without text or source metadata.

## Supported image envelope

PNG admission requires a single-frame, noninterlaced, 8-bit grayscale image
containing only `IHDR`, `IDAT` and `IEND`, valid checksums and bounded compressed
pixels. Text, EXIF, animation, other ancillary chunks and trailing payloads are
rejected. Source input is at most 32 MiB; dimensions are at most 4096 by 4096.

DICOM admission uses pydicom after a strict Part 10 envelope/field check. The
bounded format is Explicit VR Little Endian, single-frame `MONOCHROME2`, with an
approved image SOP class. Unsigned 8-bit data uses identity rendering. Signed or
unsigned 16-bit data requires full-width stored values, explicit `LINEAR` window
centre/width and finite rescale slope/intercept. Compressed, multiframe,
`MONOCHROME1`, partial-bit, LUT-based and ambiguous rendering formats are rejected.
No min/max intensity guessing or spatial cropping is performed.

The exact original file and the admitted raster have separate hashes. The raster
digest is SHA-256 of `b"rcagent-cxr-raster-v1\0"`, followed by width and height as
four-byte big-endian integers, then the full row-major grayscale bytes. DICOM
window/rescale parameters remain in the versioned transform identity. This is
an inspection raster, not a diagnostic display qualification.

`CxrImage` privately retains the admitted synthetic source bytes so every
provenance/export check can recheck the source hash, metadata envelope and exact
rendering. These bytes are omitted from representations and serialised receipts;
only the separate `CxrRaster` is passed to a backend. Replacing both source hash
and review fields cannot manufacture admission for source bytes never checked.

Admission and each provenance check decode the source. The current 16-bit
`LINEAR` renderer uses a bounded Python loop, so a near-limit image can take
seconds per check. No latency or peak-memory budget is qualified. The
[continuation receipt](../../conductor/tracks/cognitive-autopsy_20261107/cxr-hosted-20261202.md)
records one synthetic timing observation and its limits.

Metadata admission is separate from the burned-in-PHI assertion. The fixture
assertion is supported by construction without text and bound to exact bytes;
it is not OCR, a general PHI detector, or proof that an arbitrary caller's image
is anonymous. Missing, nonzero or mismatched assertions stop admission. No patient
data or governed real-image override is provided.

## Signals and overlays

Tube/line results keep `NGT`, `ETT` and `CVC` localisation confidence and tip boxes
separate from `pneumothorax`, `airspace_opacity` and `pleural_effusion` research
scores. A localisation score says nothing about placement appropriateness.
Unsupported/abstained results have null scores and geometry, never an invented
zero. All scores have `uncalibrated_research_signal` semantics.

Boxes use `[x0, y0, x1, y1]` normalised to the full admitted raster, upper-left
origin, positive area, bounded to `[0, 1]`. Heatmaps have up to 64 by 64 finite
samples, also mapped over the full raster. Backend output must echo its exact
raster hash and declare identity geometry. Cropped/model-space coordinates
cannot be passed through as source coordinates.

Overlays verify the entire image provenance before rendering. Cyan boxes mark
candidate device tips; amber boxes mark candidate abnormality regions; red
heatmap cells show the model response. The image is embedded, with no script or
external image reference. The 48-pixel header preserves the original raster
dimensions and labels the output as synthetic research requiring human review.
SVG bytes and PNG encoding are deterministic under the pinned dependencies;
retain the receipt and exporter revision when comparing artefacts across
different runtime/library versions.

## Accounts and time

Context contains separate acquisition, report signing and recipient-availability
anchors. Every anchor names its source hash/reference and time basis. Known
timestamps require a timezone and seconds; unknown or partially known values
remain null with a reason. Account and action documentation times remain distinct
from occurrence/availability. Byte spans are source references; this adapter
does not load the source text or independently prove its truth.
The unknown-offset form `-00:00` is rejected; it cannot become a definite UTC
instant.

Each account names a role (`ED`, `ward`, `radiology`), recipient and assertions
(`affirmed`, `negated`, `uncertain`, `not_mentioned`). Report versions may refer to
the account they supersede. A replacement only supersedes its predecessor for
an action when that replacement was documented and available to that recipient
by the action time. Later and unknown availability remain visible and cannot
become evidence of historical knowledge.

The declared `review_threshold` only filters which scores produce software
review questions. It is not a clinical decision threshold. `signal_account_disagreement`
means a model signal and a supplied negated account warrant inspection;
`signal_not_documented` means there is no affirmative/negative statement for that
topic. Neither identifies negligence, a missed diagnosis or a perception failure.
Timing questions report elapsed seconds and ordering only. Different time bases,
unknown availability, recipient mismatch and chronological conflicts remain
explicit. Availability is not proof that a person read or perceived something.

## Execution and remaining qualification

An injected backend's offline flag is a declaration, not a sandbox. This package
has no network operations; a future model runner needs separately evidenced
OS/process egress isolation, pinned local artefacts and task/device qualification.
Expected backend runtime/I/O failures produce a generic abstention without the
exception body; identity failures raise a sanitised error before inference.
Malformed successful outputs are rejected, and no partial receipt/overlay is
written. Caller-owned file writes occur only after a returned value exists.

RAD-DINO currently supplies an embedding backbone and requires separately
qualified task heads. CheXagent-8b weight rights remain unresolved. No real
inference, accuracy, sensitivity, specificity, calibration, diagnostic utility,
clinical deployment or patient benefit is established by these software tests.
