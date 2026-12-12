# Spirometry and flow-volume evidence adapter

## Status and authority

Decision date: 2 December 2026 (Australia/Brisbane). Authorised scope: the
owner's spirometry adapter implementation request in this session. Base:
`eec2e8c88e421b1845e16a10e9fc1b66c964a176` on `master`. This ADR is written
before implementation. The decision admits reversible engineering and invented
fixtures, not clinical use, model qualification, patient data or a release.

Track 12 owns the scientific component, Track 13 its engineering assurance, and
Track 14 any later death-review composition. The existing D0–D5 receipts are
unchanged. The portable `skills/rca-investigation` package remains pure Markdown
with no runtime imports, dependencies, weights or network calls.

## Problem and fit-gap

Scanned reports contain printed measurements and graphical representations of
individual manoeuvres, sometimes with pre/post curves superimposed. These are
different representations of one source, not independent corroboration. A
printed summary can contain the largest FEV1 and FVC from different manoeuvres;
it must not silently be compared with an arbitrary displayed loop.

The current repository has provenance, optional-adapter and D5 comparison
contracts but no actual PDF rasterisation, OCR or waveform digitiser. Reuse
Pillow for images and pypdfium2 for PDF rendering/text extraction behind a thin
adapter; use an explicitly selected local OCR backend for raster text. Do not
build a PDF parser, general OCR engine or new clinical reporting service.
The initial compatibility pins are Pillow 13.0.0 and pypdfium2 5.13.0, subject
to a reviewed lock and actual tests. OCR is replaceable and is never downloaded
or silently enabled. Existing organisational spirometer exports remain the
preferred source when available.

The remaining project-owned gap is bounded axis calibration, trace extraction,
source-linked table normalisation, evidence-aware quality rules and receipts.
Dependencies are optional for users and installed for image/PDF tests; the base
project dependencies remain empty. Remove the thin bridge when a maintained
upstream can satisfy the same contract and frozen fixtures. Unsupported layouts
abstain rather than being forced into an apparently valid result.

## Stage 1: extraction

Use an explicit, versioned report layout with page/crop coordinates, labelled
axis ticks and separate pre/post trace selectors. Calibrate each linear axis
from at least two distinct labelled ticks; use additional ticks to check
linearity, ordering and residuals. Record physical units (`L`, `L/s`, `s`),
pixel orientation, scale, fit residual and quantisation uncertainty. Reject
non-finite inputs, duplicate ticks, non-linear axes, incompatible units,
out-of-page crops, unresolved overlaps and truncated traces. Never infer axis
units or pre/post identity from curve shape.

Extract expiratory and inspiratory branches separately where they are visible.
Flow-volume coordinates cannot recover a unique time base: FEV1 and start/end
timing require a separately calibrated volume-time curve. Volume-time samples
remain chronological; a descending inspiratory branch must not be sorted into
an expiratory time series. Preserve missing/disconnected portions and limit
interpolation to explicitly bounded gaps. A scan is not a native 100 Hz device
signal and must not be resampled and described as one.

PDF native text or bounded OCR supplies FEV1, FVC, FEV1/FVC and PEF with explicit
pre/post and manoeuvre association. Preserve raw tokens, crop/page, units,
extraction method and source digest. Support explicit percent-to-fraction and
litres/minute-to-litres/second normalisation; ambiguous columns, missing units,
duplicate/conflicting values or implausible values fail closed. Reported values
and curve estimates are retained separately; discrepancies cause review rather
than replacement. Source bytes, rendered page and extraction configuration have
distinct hashes. Paths and original document metadata are not copied into the
receipt.

## Stage 2: technical quality and reference comparisons

The technical rules are a transparent implementation of the supported portions
of ATS/ERS 2019, not an assertion that every criterion can be observed on paper.
Each check is `pass`, `fail` or `unknown`, with the measurement, threshold,
evidence basis and reason. Unknown is never converted to pass or zero.

- Back-extrapolated volume (BEV) must be at most the greater of 0.100 L and 5%
  of FVC. A tangent at peak flow defines time zero; FEV1 includes the BEV.
  Missing baseline, time zero, insufficient temporal resolution or excessive
  calibration uncertainty withholds a definitive scan-derived BEV assessment.
- End of forced expiration (EOFE) can be established by a volume change at most
  0.025 L during the last second, forced expiration at least 15 seconds, or the
  specified repeatability comparison with prior FVC in the same pre/post set.
  There is no universal six-second minimum. A flat segment following an abrupt
  cutoff is not proof of a physiological plateau.
- Cough within the first second invalidates FEV1 acceptability and usability;
  it does not by itself invalidate FVC. Glottic closure or termination in the
  first second affects both. Later closure/termination can leave FEV1 usable.
  Geometrical spikes/discontinuities are candidate artefacts for review, not
  proof of cough or of its absence.
- Faulty zero flow, leak, mouthpiece obstruction and incomplete inspiration
  require appropriate device/operator evidence. A clean-looking trace does not
  establish their absence. FIVC minus FVC, where applicable and observed, uses
  the greater of 0.100 L and 5% of FVC.
- FEV1 and FVC acceptability, usability, repeatability and session grades are
  separate, and pre/post sets are separate. Repeatability is 0.150 L above age
  six; at age six or younger it is the greater of 0.100 L and 10% of the largest
  value. A/B/C/D/E/U/F grades follow Table 10 only when evidence supports them;
  unknown manoeuvres or incomplete session inventory prevent a definitive
  whole-session grade. A single displayed best loop is not a complete session.

GLI supplies reference equations, not effort-quality criteria. The adapter
accepts provenance-tagged, applicability-confirmed predicted values/LLNs or LMS
coefficients from an authorised source. It may perform deterministic LMS and
threshold arithmetic; it does not bundle GLI lookup tables, select an equation
or infer demographic inputs. GLI's published software/equations have CC-BY-NC
terms. Rights, exact equation/version and applicability must be explicit before
using real reference material. Fixtures use invented coefficients only. There
is no remote GLI API call or automatic race/ethnicity assumption.

Reference comparisons use LLN (the fifth percentile) rather than a universal
FEV1/FVC of 0.70 or FVC of 80% predicted. Outputs distinguish a low ratio,
preserved ratio with low FVC, and low ratio with low FVC. Restriction and mixed
ventilatory impairment cannot be confirmed without lung-volume evidence such
as TLC. A scooped curve is a shape observation and does not establish COPD or
another diagnosis. A bronchodilator comparison, when valid and comparable,
uses change relative to the predicted value and the 2022 threshold of greater
than 10%; it remains a physiological observation requiring interpretation.

## Receipt and authority separation

`SpirometryEvidenceReceipt` is a versioned typed, validated record comprising:

1. Source/render/configuration identities, page regions, transformations and
   explicit synthetic-only execution mode.
2. Extracted pre/post curves and printed measurements, units, estimates,
   uncertainty, method versions and extraction conflicts.
3. Technical checks, per-measurement status, repeatability and eligible grades.
4. Deterministic reference comparisons and optional model signals in separate
   fields, each with its own provenance and limitations.
5. Clinician interpretation fixed to `not_performed`, clinical qualification
   fixed to `none`, and authorised review required.

The public adapter entry point accepts only declared generated-synthetic inputs
in this implementation. A declaration is not de-identification or a detector of
real patient data; the caller must supply invented material. Errors and receipts
do not echo source text, filenames or patient-like metadata unnecessarily.
No model result may override extraction failures or technical uncertainty.

## Optional model port and SpiroLLM audit

Provide a typed pluggable interface for externally admitted local research
models. No weights, inference runtime, downloads or network client are shipped.
Model signals remain separate from deterministic checks and clinician opinion;
exact checkpoint, licence, runtime and input provenance are prerequisites for
a future runner, not an implicit admission by implementing a Python Protocol.

SpiroLLM's public repository describes raw spirogram CSV plus demographic
inputs, not scanned images. Its repository licence is CC-BY-NC-SA 4.0. The
published code's presence does not establish a retrievable, licensed checkpoint
for this application; deployable weight identity and rights remain unverified.
Its raw-signal training domain does not qualify paper-digitised curves. Record
it as a research candidate, not a functioning or recommended adapter. Do not
execute upstream download scripts or import their demographic defaults.

## Validation, scope and rollback

Create original normal, scooped and poor-effort/cough-like curves as PNG and PDF
using `tests/fixtures/synthetic_spirometry.py`; keep oracle coordinates outside
extractor inputs. Test axis units/orientation/rescaling, pre/post separation,
curve/table round trips, missing/ambiguous evidence, artefacts, cutoff versus
plateau, age and threshold boundaries, independent FEV1/FVC grades, GLI
provenance/LMS arithmetic, model separation and malformed inputs. PDF fixtures
must exercise rendering, not bypass it with hidden expected results. Tests of
an optional native OCR executable must clearly record its availability.

Extend Ruff, ty, strict basedpyright, Bandit, Vulture and branch-coverage scope
to the new production adapter; retain the empty typing baseline and 90% floor.
Extend coverage-shard path validation narrowly to the adapter. Run the user's
repository and full-validation commands and record actual outcomes. Agent
review is engineering evidence only. Synthetic fixture success is not a claim
of general vendor-layout, clinical, scanner, paediatric or device qualification.

Rollback is removal of the optional adapter, its extra, fixtures and bounded
gate extensions; no portable skill or existing release package changes are
required. Follow-up qualification requires actual-device/layout evaluation,
licensed reference material, an admitted offline runtime and separately
authorised clinical governance. These conditions do not block this synthetic
engineering implementation.

## Primary sources

Sources checked on 2 December 2026; titles/versions are authoritative anchors,
not locally redistributed full texts.

- ATS/ERS, **Standardization of Spirometry 2019 Update**, Tables 7 and 10,
  DOI [10.1164/rccm.201908-1590ST](https://doi.org/10.1164/rccm.201908-1590ST):
  [publisher](https://academic.oup.com/ajrccm/article/200/8/e70/8497012).
- ERS/ATS, **Technical standard on interpretive strategies for routine lung
  function tests** (2022), DOI
  [10.1183/13993003.01499-2021](https://doi.org/10.1183/13993003.01499-2021):
  [publisher](https://publications.ersnet.org/index.php/content/erj/60/1/2101499).
- ERS, [Global Lung Function Initiative FAQ and licensing](https://www.ersnet.org/science-and-research/ongoing-clinical-research-collaborations/the-global-lung-function-initiative/)
  and [GLI resources](https://www.ersnet.org/science-and-research/ongoing-clinical-research-collaborations/the-global-lung-function-initiative/gli-resources/).
- Mei et al., **SpiroLLM** (2026),
  [paper](https://doi.org/10.1371/journal.pdig.0001300) and
  [author code/license](https://github.com/yudaleng/SpiroLLM).
- [Pillow Image API](https://pillow.readthedocs.io/en/stable/reference/Image.html)
  and [pypdfium2 API](https://pypdfium2.readthedocs.io/en/stable/python_api.html):
  rendering scale, text regions, explicit object lifetime and no concurrent
  PDFium calls across threads.
