# ADR: optional paper observation chart evidence adapter

- Date: 2026-12-02 (Australia/Brisbane)
- Status: accepted for bounded synthetic engineering implementation; clinical use unqualified
- Base: `eec2e8c88e421b1845e16a10e9fc1b66c964a176` (`master`)
- Owners: Track 12 scientific components; Track 13 D0–D5 assurance; Track 14 DR-17 consumer

## Decision and scope

Implement an opt-in, offline `adapters/obs_chart_evidence/` component. It produces
inspectable observations, arithmetic comparisons, charted trigger events and
explicit evidence gaps. It does not diagnose deterioration, infer care from
missing documentation, assess blame or establish that a response was clinically
required in an individual case. `skills/rca-investigation/` remains unchanged and
dependency-free. No patient chart, model weights, hosted inference or network
client enters the adapter or its tests.

This ADR precedes implementation. The user has authorised exploration,
implementation, synthetic validation and the repository gates. Existing
clinical, organisational, records and release authority is preserved.

## Fit, dependencies and replacement

The original chart and contemporaneous clinical records remain the system of
record. Existing evidence/time contracts remain unchanged. There is no existing
canonical `EvidenceGap` Python type to extend, so the three requested receipt
types and an adapter-local gap type use frozen, runtime-validated dataclasses.
An eventual canonical evidence mapping requires its own receiving tests.

Use maintained OpenCV image primitives and local Tesseract OCR behind a small
typed interface. Pure scoring and timeline comparison require only the Python
standard library. Image dependencies are optional and locked; the base project
still has no runtime dependencies. This is a thin, removable adapter, not a
replacement clinical observation system. A maintained qualified chart reader
can replace extraction through the same typed column contract. Remove a template
when its registration or holdout fidelity fails; retain earlier receipts.

## Source and applicability findings

| Profile | Verified source | Implemented boundary |
| --- | --- | --- |
| `qadds-sw150-v6-default120` | Queensland-authored SW150 v6.00, 09/2016, tertiary/secondary form, publicly available as a CQUniversity **TRAINING ONLY** reproduction | Historical factual scoring rules only; explicit default systolic BP of 120 mmHg, standard adult scope and no modifications required |
| `sago-smr110010-061125` | NSW CEC SAGO SMR110010, literal imprint NH606512 061125; PD2025_014 | Single-parameter Yellow/Red criteria, with contextual limitations; no aggregate early warning score |
| Any other/unknown version, chronic-hypoxaemia chart, usual/target BP or altered criteria | Not verified in this increment | Retain extracted evidence and emit an applicability gap; withhold that standard-rule audit |

Sources inspected on 2026-12-02:

1. [Queensland-authored SW150 training reproduction](https://delivery-cqucontenthub.stylelabs.cloud/api/public/content/TTPSS_Sim2_Scen1_Q-ADDS.pdf?v=ea0e96e3),
   two PDF pages, SHA-256 `8e82d963f4e11bd9b5e1968bae2aca7414ca05f74eab5eca178549eae14c5f68`.
   It contains a teaching example and annotations, not an unannotated master.
   Its historical rules must not be represented as current Queensland policy.
2. [Official NSW SAGO chart](https://www.cec.health.nsw.gov.au/__data/assets/pdf_file/0012/258699/NSW-Health-Standard-Adult-General-Observation-Chart.PDF),
   two PDF pages containing four chart panels. Preserve the printed imprint;
   do not invent a formal revision date from it. Observed 476,329 bytes, SHA-256
   `c0d20ede85b89a18e1b1685cfce5022f72bb272b06174cf1754becbb901d1d8f`.
3. [NSW PD2025_014, Recognition and management of patients who are deteriorating](https://www1.health.nsw.gov.au/pds/ActivePDSDocuments/PD2025_014.pdf),
   issued 7 April 2025, observed Active. Sections 3.4, 4.2, 4.3 and 9.2 distinguish
   altered criteria, consultation, call and attendance. The front matter has an
   inconsistent `PD2024_014` footer; the cover, revision history and body identify
   `PD2025_014`. Preserve this source inconsistency.
   Observed 642,123 bytes, SHA-256
   `decf6a4e04026823eb054aefab074544a0ae4c9d8183a767eeabdc0b0d3359ed`.
4. [Hughes et al., Between the flags, 2014](https://doi.org/10.1136/bmjqs-2014-002845),
   the programme designers' primary account, corroborates the inclusive numeric
   SAGO boundaries; the current chart governs the expanded ACVPU labels.

Only factual rule transcriptions and short source descriptions are retained.
Neither branded form nor source PDF is redistributed. The Q-ADDS reproduction
states CC BY-NC-ND 3.0 AU; that is not permission to redistribute a modified form.
All test artwork is newly generated and labelled synthetic/non-clinical.

### Rule semantics

Q-ADDS has seven scored components: respiratory rate, saturation, oxygen,
systolic BP, pulse, temperature and consciousness. An `E` is an emergency
criterion, not a number to add. Sedation is a separate trigger, not an eighth
component. Oxygen device/mode and the selected BP reference affect the rules.
A full score is unavailable when a required component is missing or its
extracted interval straddles scoring boundaries. A readable independent
emergency trigger remains reportable. A discrepancy with the extracted written
total requires review of both source crops before calling it an arithmetic error.
For the historical 15/30-minute review actions, observation-to-attendance is an
explicit retrospective engineering convention: the printed form attaches the
action to the observation but does not separately define a clock-origin sentence.
Receipt timing comparisons describe that convention and preserve request time
separately; they do not declare a clinical timeliness failure.

SAGO has no additive total. Yellow records a consultation/review-decision
criterion; it does not prove that a clinical-review call was required. Red
records a rapid-response criterion. A 30-minute attendance target starts from
a documented clinical-review request, not automatically from the first yellow
observation. Oxygen change, concern, pain, lactate and other contextual triggers
cannot be declared absent from a vital-sign-only page. The adapter explicitly
limits its trigger coverage. Modified criteria and escalation plans require
separate source applicability assessment.

## Extraction architecture

1. Admit only the explicitly enabled synthetic pathway, with bounded local PNG
   compressed bytes and dimensions checked before decoding. The declaration and
   known template are an input contract, not an automated privacy guarantee.
   Hash the exact bytes and retain the image size, template/rule versions
   and extraction configuration. Reject unsupported formats and dimensions.
2. Select an explicitly identified original test template; check its registration
   anchors, grid lines and dimensions using OpenCV. Apply only recorded, bounded
   transforms. Unknown layouts, cropped grids or registration ambiguity abstain.
   Automatic clinical-form identification and PDF rasterisation are future
   qualification work, not hidden assumptions in this implementation.
3. Locate column timestamp, score, oxygen-mode and observation regions from the
   registered template. Run local OCR with per-call and whole-page budgets and
   a token confidence floor.
   Preserve recognised text and crop coordinates. Missing or invalid date/time
   anchors remain unknown; do not infer midnight rollover, date or timezone.
4. Remove known grid/background features and locate plotted markers using
   deterministic colour/shape/connected-component checks. Colour zones help
   registration; risk is calculated from the pinned rule profile, not from pixel
   colour. Distinguish systolic and diastolic marks. Never invent precision finer
   than the template's row interval or a legible numeric annotation.
5. Reject blurred, smudged, missing, multiple or off-grid markers and uncertain
   handwriting. Emit a source-linked `EvidenceGap`; never smooth, interpolate,
   carry values forward, substitute zero, or repair text with a language model.
6. Audit typed columns using pure functions, returning component scores, exact
   complete total when supported, the written total and signed discrepancy.
   Group first observed breaches by response category without treating page
   order as time order. Explicitly record when an earlier unreadable/undated
   observation could conceal an earlier breach.
7. Compare only explicitly linked, compatible escalation evidence. Keep request
   and attendance separate. Report elapsed time as an observation, retaining
   negative/pre-existing or unknown times. Missing documentation is a gap, never
   evidence that escalation did not occur. Recording and recipient-availability
   times remain unknown unless separately supplied.

The runnable image reader is qualified only against its original synthetic
template and finite tests. An arbitrary clinical Q-ADDS/SAGO scan must not be
accepted merely because it is a colour grid. Handwriting, fax/compression,
skew, site-specific forms and official-layout mapping need separately governed
datasets, registration profiles and measured error/abstention before promotion.

## Contracts and implementation order

`VitalObservationPoint` binds value or interval, unit, raw extraction and image
region. `ObsChartReceipt` binds source/template/rule identity, columns, component
audits, breaches and gaps. `EscalationBreachEvent` distinguishes observed time,
first-observed status, earlier uncertainty, documented request and attendance.
All dataclasses reject invalid enums, booleans masquerading as numbers,
nonfinite values, impossible ranges, duplicate observations and naive times.

Implement in order: this ADR; typed contracts and boundary tests; pure rules and
synthetic image/OCR extraction in two non-overlapping lanes; integration,
adversarial tests and independent agent review; Conductor receipt and full gates.
Use normal repository style, for example `@dataclass(frozen=True, slots=True)`
with explicit `__post_init__` validation and source references beside rule tables.

Owned paths are `docs/adr/obs-chart-adapter.md`,
`adapters/obs_chart_evidence/`, `tests/fixtures/synthetic_obs_chart.py`, focused
`tests/test_obs_chart_*.py`, optional dependency/quality scope configuration and
bounded Conductor links/receipt. Do not revise accepted historical receipts,
canonical evidence schemas, unrelated adapter lanes or release packages.

## Acceptance and validation

- Generate independent known trajectories with a normal column, a complete
  under-scored deterioration column, an emergency criterion, and a blurred or
  missing column. Keep expected labels outside the reader's input.
- Demonstrate actual plotted-value extraction and local OCR, source coordinates,
  arithmetic discrepancy, first-observed trigger and documented-call interval.
- Test threshold endpoints, incomplete totals, `E` handling, oxygen/BP context,
  SAGO non-additivity, missing dates/timezones, duplicate/unordered columns,
  earlier unreadable columns, altered criteria, unsupported profiles, missing
  call documentation, blur and source integrity. Include discriminating
  property/metamorphic tests, not only examples generated from the rule table.
- Include the new adapter in strict typing, lint, security and coverage; preserve
  the empty typing baseline and the existing 90% floor. Missing optional native
  OCR is reported explicitly, never called a successful image execution.
- Run `uv run python -m tools.validate_repository` and
  `uv run python -m tools.full_validation`, recording exact environment and results.

Primary implementation references:
[OpenCV contours](https://docs.opencv.org/4.13.0/dd/d49/tutorial_py_contour_features.html),
[OpenCV grid-line morphology](https://docs.opencv.org/4.13.0/dd/dd7/tutorial_morph_lines_detection.html),
and [Tesseract command-line/TSV output](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html).

## Qualification, consequences and rollback

This completes a synthetic engineering increment only. It does not close Track
12, Track 13 D5, Track 14, clinical accuracy, historical applicability or
operational deployment. Publish source versions, finite test counts, abstention
limitations and actual executed backends in the receiving receipt. The standing
agent panel reviews engineering and source fidelity; accountable humans retain
clinical and organisational decisions. Roll back the additive adapter, its
optional dependencies and navigation links without rewriting source history.
