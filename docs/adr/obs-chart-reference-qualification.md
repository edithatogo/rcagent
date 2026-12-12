# ADR: exact-reference SAGO layout qualification

- Date: 2 December 2026 (Australia/Brisbane).
- Status: accepted for bounded reference-structure engineering; clinical extraction unqualified.
- Predecessor: [observation-chart adapter ADR](./obs-chart-adapter.md).
- Base: `fef72d14911edc491b1566e27900fdf8f125103f`, approved experimental receiving candidate for PR #234.

## Decision and fit

Add a separate, offline reference-layout probe for one unmodified public SAGO
PDF. It verifies the actual source identity, rendered grid structure and printed
anchors before returning a typed structural receipt. It does not add a clinical
input route to the existing observation extractor, infer observed vital values,
join panel columns, calculate scores or declare a chart applicable to a case.
The original `synthetic-obs-v1` extraction contract remains unchanged.

This is the next ready step in the owner's approved official-form qualification
work. Reuse installed PDFium/Pillow through a narrow optional runtime boundary,
following the repository's native-document producer pattern; use existing
OpenCV/NumPy primitives for rendered grid measurements. Keep the core models and
rules dependency-free. Do not fork a renderer, add a model or download a runtime
or reference at execution time.

## Source and rights evidence

The [official SAGO reference](https://www.cec.health.nsw.gov.au/__data/assets/pdf_file/0012/258699/NSW-Health-Standard-Adult-General-Observation-Chart.PDF)
was reverified as 476,329 bytes, SHA-256
`c0d20ede85b89a18e1b1685cfce5022f72bb272b06174cf1754becbb901d1d8f`.
Preserve the literal identifiers SMR110010 and NH606512 061125; metadata dates
do not establish an effective policy date. The file contains two physical
landscape PDF pages, each approximately 1133.86 by 841.89 points. The first
contains logical observation pages 2 and 3; the second contains logical pages
1 and 4 for instructions, frequency and altered criteria.

The [CEC copyright notice](https://cec.health.nsw.gov.au/about/copyright)
reserves modification rights and does not establish permission to distribute a
marked-up form as a fixture. Retain factual geometry, hashes and limited source
identifiers in the repository. Keep source artwork and rasters outside the
repository and deliverable archives, inspect an unmodified local reference only,
and use original unbranded grid fixtures for development. No rights exception
or institutional contact is implied by this engineering approval.

## Form facts that change the design

The cardiorespiratory panel contains 21 observation columns; the neurological
and temperature panel contains 24. Each panel has independent date/time rows.
Never join them by column index, proximity or an assumed shared time. The form
has no timezone field. A future observation reader needs separately evidenced
date/year/timezone and explicit panel linkage; patient DOB and facility name
cannot supply missing observation clocks.

Systolic and diastolic BP share one plotting region and need marker
disambiguation. Oxygen flow and mode are text rows. SAGO supplies no additive
total or numeric sedation scale. Altered-calling-criteria boxes and associated
records remain distinct from the numeric vital plots. These facts are profile
metadata, not claims that the probe reads patient observations or modifications.

## Minimal implementation contract

1. Admit only an explicitly selected local public-reference path with bounded
   regular-file bytes. Verify the exact source digest before optional import,
   PDF parsing or rendering. Unknown, edited, truncated or clinical PDF bytes
   are rejected. Public accessibility alone is not a privacy classifier.
2. Verify two physical pages, finite expected page dimensions, zero rotation
   and consistent crop/media boxes. Render the observation page at a fixed
   bounded scale with form/annotation drawing disabled. Record renderer and
   image-library versions and source/configuration fingerprints.
3. Independently measure grid lines in known regions and compare the observed
   21/24-column geometry with the profile. Verify a small set of printed
   identifier/title/page anchors at their own coordinates. A matching hash
   alone must not manufacture a successful measured-structure receipt.
4. Return strict frozen `ObsChartLayoutReceipt` and panel/check records. Preserve
   actual measured counts/positions and anchor outcomes. Fix the result to
   `reference_structure_verified`, with clinical input and observation
   extraction unavailable. Do not export artwork, full source text, patient
   fields, computed clinical events or fabricated timestamps.
5. Fail with explicit source/capability/structure errors; malformed runtime
   output, missing anchors, wrong dimensions or grid mismatch cannot become
   low-confidence accepted geometry. Close every acquired native resource on
   success and failure. Export should revalidate fixed receipt claims.

The optional reference command is separate from `audit` and `demo`. It creates
output exclusively and never overwrites an earlier receipt. The local runtime
is supplied by the operator; missing dependencies are capability failures.

## Tests and qualification evidence

Before a probe is described as executed, run it against the pinned unmodified
local reference and record actual source, runtime, output and implementation
identities. Keep this observation separate from mock-runtime CI tests and the
original authored-grid tests. A successful reference probe proves only the
observed blank-source structure on that runtime.

Discriminating tests cover both independent panel counts, removed/extra/shifted
grid lines, boundary tolerances, changed/cropped/scaled/rotated inputs, missing
anchors, wrong source bytes before runtime import, bounded reads and dimensions,
resource cleanup and fixed-claim mutation. Original fixtures must be visibly
distinct from the official form and contain no copied artwork or real data.
Synthetic transformations test registration/abstention; they do not establish
handwriting performance. Do not tune on an unseen evaluation set and then call
it a holdout result.

Apply strict typing with zero allowances, the existing security/coverage gates,
agent review and normal protected integration. Revert the optional probe/profile
if its source identity or structural measurements fail; retain earlier receipts.

## Remaining qualification

Current Queensland content remains a separate source dependency. Queensland
Health's [D-WTS01 instruction](https://www.health.qld.gov.au/__data/assets/pdf_file/0024/735117/d-wts01.pdf),
v2.4, reviewed 12 December 2025, cites SW150 v10.00–01/2025 on page 11 and points
to QHEPS EWARS forms. Its bibliography says 2024a; retain that inconsistency.
This identifies a revision reference but does not verify the master, matching
response pages, thresholds, permitted reuse or whether it is the latest issue.
Keep the historical v6 rule profile pinned until the complete authoritative
source is available. No ambulance, HITH or teaching variant is substituted.

Official-form ink extraction, date/time linkage, governed handwriting datasets,
case-date/local-policy applicability and clinical deployment remain open. The
present increment is a measurable reference-structure step towards that work.
