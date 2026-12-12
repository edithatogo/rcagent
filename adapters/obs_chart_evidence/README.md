# Paper observation chart evidence adapter

An optional offline **synthetic engineering prototype** for extracting plotted
observations, comparing chart totals and inspecting escalation timing. It runs
from a repository checkout. It does not admit patient charts, determine clinical
necessity or diagnose deterioration. The portable Markdown skill is unchanged.

The [ADR](../../docs/adr/obs-chart-adapter.md) records the source audit, architecture,
applicability boundaries and implementation order.
The separate [reference-layout ADR](../../docs/adr/obs-chart-reference-qualification.md)
defines the exact-source SAGO blank-form probe below.

## Run the demonstrated pathway

Install the locked optional image dependencies and provide a local Tesseract 5
executable with English language data. This implementation was exercised with
OpenCV 4.13.0.92 and Tesseract 5.5.0. There are no runtime downloads or model
endpoints. Installing the pure package or importing `models`, `rules`, `timing`
or `audit` does not load native image libraries.

```bash
uv sync --locked --extra validate --extra test --extra lint --extra assurance --extra obs-chart
uv run python -m adapters.obs_chart_evidence demo --synthetic --output-dir /tmp/obs-chart-demo
```

Use a fresh output directory. The command creates an original colour-grid PNG,
a separate invented escalation record and a JSON receipt. It also prints the
receipt. Source hashes, pixel regions, raw OCR, rule identity, extraction/source
fingerprints, calculated scores, gaps and clock comparisons remain inspectable.
The dates and clinical values are invented engineering inputs; they do not
establish historical policy applicability.

Expected observations on the generated fixture:

| Column | Explicit chart time | Audit outcome |
| --- | --- | --- |
| c1 | 08:00, +10:00 | Seven-component Q-ADDS total 0; written 0 |
| c2 | 08:15, +10:00 | Total **4**, written **2**, discrepancy **+2**; clinical-review criterion |
| c3 | 08:30, +10:00 | Independent `E` observations and sedation 3 trigger rapid response; no numeric `E` total |
| c4 | 08:45, +10:00 | Nine illegible plot gaps; zero accepted vital points; no computed total |

The invented c2 request is at 08:27, twelve minutes after the charted criterion.
Attendance is at 08:50. Under the historical Q-ADDS observation-clock convention,
the measured 35 minutes exceeds the source's 30-minute review target. These are
descriptive comparisons, not a clinical judgement or proof of deficient care.
The same supplied review request has a 23-minute request-to-attendance interval
under the separately selected SAGO policy. An actual SAGO review request can be
assessed without inventing a mandatory review call from a Yellow observation.

```bash
uv run python -m adapters.obs_chart_evidence demo --synthetic --profile sago --output-dir /tmp/obs-chart-sago-demo
```

## Supported rules and layout

| Selection | What is supported | What remains withheld |
| --- | --- | --- |
| `qadds-sw150-v6-default120` | Historical Queensland-authored SW150 v6.00, September 2016, seven scored components and separate sedation/emergency criteria | Current inpatient revisions, chronic-hypoxaemia variants, usual/target BP, modifications and real-case applicability |
| `sago-smr110010-061125` | SAGO SMR110010/NH606512 061125 numeric/ACVPU Yellow and Red criteria, plus request-based clinical-review attendance comparison | Additive EWS; numeric oxygen-flow or sedation cutoffs imported from Q-ADDS; unrecorded contextual criteria |
| `synthetic-obs-v1` | Original 1800 × 2280 RGB PNG, four columns, registered anchors and grid, blue marks, visible ISO basic date and UTC offset | Official clinical-form geometry, arbitrary scans, PDFs, handwriting qualification, skew, scaling, translation, grayscale/alpha images and other layouts |

The synthetic template has Q-ADDS-style **interval** rows. Under SAGO, some rows
span more than one trigger band; these observations abstain instead of being
silently assigned a value. Rule tests separately cover exact SAGO boundaries.
Colour helps identify the layout; the rule engine does not infer severity from
the colour of an image region. SBP and DBP have distinct symbol checks, and only
systolic BP participates in the score.

Current inpatient Q-ADDS material was not publicly verified in this increment.
The publicly accessible QAS adaptation is a different setting and was not
substituted. Source PDFs and branded artwork are not distributed. The ADR records
the source URLs, imprints, retrieval date, observed hashes and rights boundary.
Queensland Health's [D-WTS01 instruction](https://www.health.qld.gov.au/__data/assets/pdf_file/0024/735117/d-wts01.pdf)
(v2.4, reviewed 12 December 2025, page 11) cites SW150 v10.00–01/2025 and points
to QHEPS. The bibliography labels that reference 2024a. This newer revision
pointer does not supply its complete inpatient chart, matching response pages,
thresholds, permitted reuse or confirmation of the latest issue. The historical
v6 rule profile therefore remains unchanged.

## Inspect the pinned public SAGO blank reference

The `inspect-reference` command checks the exact unmodified
[CEC SAGO PDF](https://www.cec.health.nsw.gov.au/__data/assets/pdf_file/0012/258699/NSW-Health-Standard-Adult-General-Observation-Chart.PDF).
Its admitted source is **476,329 bytes**, SHA-256
`c0d20ede85b89a18e1b1685cfce5022f72bb272b06174cf1754becbb901d1d8f`.
Obtain that reference separately and supply its local path. The command performs
no download and rejects every other digest before importing a PDF renderer or
parsing PDF bytes. Patient charts, edited copies and newer source revisions
cannot enter this pathway. The flag acknowledges the intended public source;
it does not classify arbitrary files as public.

```bash
uv sync --locked --extra obs-chart-reference
uv run --no-sync python -m adapters.obs_chart_evidence inspect-reference \
  --public-reference \
  --pdf /tmp/official-sago.pdf \
  --output /tmp/sago-reference-receipt.json
```

Use a new output path. This optional extra pins PDFium's Python wrapper and
Pillow alongside the existing image dependencies. Tesseract is not needed for
the reference probe; printed anchors come from the PDF text layer. The pure
layout receipt model imports no native libraries.

The probe checks both physical pages' dimensions, rotation and boxes, then
measures grid boundaries on the rendered observation page and checks printed
anchors at their expected coordinates. Its two panels retain **21**
cardiorespiratory columns and **24** neurological/temperature columns, with
independent date/time rows and unknown timezone. It never pairs their columns
by ordinal position. The receipt identifies the actual runtime, measured
geometry and implementation/configuration fingerprints, with fixed status
`reference_structure_verified`, `clinical_input_admitted: false` and
`observation_extraction_available: false`. It contains no vital observations,
scores, escalation events, full source text or image payload.

Source artwork and rasters stay outside the repository and evidence archives.
The [CEC copyright notice](https://cec.health.nsw.gov.au/about/copyright) does
not establish permission to distribute modified form fixtures. Development
tests use original unbranded grids. A successful blank-reference run establishes
structure on that runtime; it does not qualify handwriting, patient scans or
clinical use. Mock renderer tests, authored-grid tests and actual reference
execution are recorded separately.

## Audit an existing generated image

```bash
uv run python -m adapters.obs_chart_evidence audit \
  --synthetic \
  --image /tmp/obs-chart-demo/synthetic-observation-chart.png \
  --profile qadds-sw150-v6-default120 \
  --standard-adult-unmodified \
  --bp-reference default120 \
  --escalations /tmp/obs-chart-demo/synthetic-escalations.json \
  --output /tmp/obs-chart-receipt-copy.json
```

Output files are created exclusively, preserving existing evidence/receipts.
Omitting the applicability confirmations withholds standard-rule results while
retaining extraction. `--synthetic` is a declaration of permitted input, not an
anonymisation tool or proof about arbitrary pixels.

Escalation input contains exactly `data_class` and `records`. Each record has
exactly `evidence_id`, `column_id`, `response_level`, `requested_at` and
`attended_at`. Times are ISO 8601 with explicit offsets, or `null`. Allowed
response categories are `team_leader`, `nurse_in_charge`, `clinical_review`,
`senior_review` and `rapid_response`. The reader binds every record to the exact
JSON file hash and array location; it does not accept a user-supplied hash as
verification of the input bytes.

## Evidence and uncertainty

- `VitalObservationPoint` retains a bounded interval or ACVPU category, unit,
  original-image region, raw extraction method and acceptance confidence. The
  confidence is an OCR/shape acceptance heuristic, not a calibrated probability.
- `ObsChartReceipt` preserves image identity, source/template/configuration
  fingerprints, columns, rule audits, all supplied escalation records and source
  gaps. `verify_receipt` re-derives computed claims; exported JSON includes its
  content digest and the current verification implementation digests. A digest
  establishes byte identity, not authenticity or clinical correctness.
- Public Python entry points require concrete record, container and scalar
  types and revalidate nested values. Receipt export preserves fixed capability
  flags and compares re-derived content without trusting overridable equality.
  Aware datetimes use concrete fixed-offset or `ZoneInfo` timezones.
- `EscalationBreachEvent` records the first **observed** time for each response
  category. Earlier missing, undated or unlocated observations keep an earlier
  breach possible. Page order does not establish chronological order; daylight
  saving offsets are compared as instants.
- `ResponseTimingComparison` separates request and attendance. SAGO's 30-minute
  review target starts at an actual documented request. For historical Q-ADDS,
  observation-to-attendance is an explicit engineering convention because the
  form attaches actions to observations without separately specifying a clock
  origin. A numeric rapid-response deadline is not invented.
- Missing/blurred/ambiguous values, unknown dates/timezones, unsupported precision,
  missing oxygen mode and modified/unknown applicability produce `EvidenceGap`
  records. No interpolation, zero filling, carry-forward or language-model repair
  occurs. A numeric total needs all seven scored components; independent `E`
  criteria survive missing other observations. Sedation is never added to EWS.
- Missing escalation documentation is not evidence that escalation did not occur.
  Raw written score and calculated-score discrepancies require inspection of the
  source crops and applicable chart context. Recording and recipient-availability
  clocks remain unknown in this bounded implementation.
- Concern, oxygen trends, pain, lactate and other non-covered/contextual criteria
  need contemporaneous records. A normal covered numeric subset does not rule
  out deterioration or another escalation criterion.

The reader bounds PNG bytes/pixels before decoding, checks registration before
accepting values, limits each OCR process and the whole page, and rejects
unsupported/transparent input. These are application checks, not an operating
system sandbox or empirical qualification of clinical handwriting.

## Validation and promotion

```bash
uv run python -m pytest tests/test_obs_chart_models.py tests/test_obs_chart_rules.py tests/test_obs_chart_timing.py tests/test_obs_chart_audit.py tests/test_obs_chart_vision.py tests/test_obs_chart_cli.py tests/test_obs_chart_reference.py tests/test_obs_chart_reference_cli.py
uv run python -m tools.validate_repository
uv run python -m tools.full_validation
```

Native OCR tests are explicitly skipped only when Tesseract is unavailable; that
environment cannot claim image-path execution. The test extra installs OpenCV
and NumPy, while the base package still has no runtime dependencies. The new
adapter is included in strict typing, lint, security and branch-coverage scopes.
The Linux validation jobs install Tesseract and its English data, then require
both before entering the full gate. Missing native OCR is a fatal CI capability
failure on those jobs. Other operating systems retain the explicit optional
capability semantics; inspect their actual test results before claiming native
execution there.

See the [bounded receiving receipt](../../conductor/reconciliation/20261202-obs-chart.md)
and [continuation record](../../conductor/reconciliation/20261202-obs-chart-continuation.md)
for actual executed checks, agent review, remaining limitations and rollback.
The [reference continuation](../../conductor/reconciliation/20261202-obs-chart-reference.md)
records the approved adapter merge and the separate SAGO reference execution,
including the final measured receipt and preserved development calibration.
Clinical-form registration, governed handwriting/scan datasets, current local
policy applicability and operational deployment remain separate acceptance work.
