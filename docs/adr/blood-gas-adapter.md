# Blood gas thermal slip evidence adapter

## Decision and scope

Date: 2 December 2026. Base: `eec2e8c88e421b1845e16a10e9fc1b66c964a176`
(`master`). Status: accepted for the user-authorised, reversible synthetic
implementation; clinical use and manufacturer-layout qualification remain open.
This ADR was written before adapter production code.

Implement an optional, offline adapter in `adapters/blood_gas_evidence/` for
cropped, single-slip raster images. Preserve the source, restore a separate
view, run local OCR, parse explicit labels and units, and check mathematical
consistency. Produce review candidates, never diagnoses or automatically
verified clinical values. The approved clinical record and incident system
remain the systems of record. The portable `skills/rca-investigation/` package
remains unchanged and contains no runtime, network client or model weights.

This is a bounded extension of Track 13 FAW08–10 and FAW12, with Track 12
CAW02/04/08/10 retaining scientific qualification ownership. It does not reopen
accepted D0–D3 receipts or complete Checkpoint B. The current task uses invented
synthetic data only. Source review, organisational authority and a separately
governed pathway are required before handling real slips.

## Fit and gap

| Existing component | Decision |
| --- | --- |
| Clinical record, laboratory system and incident registry | Remain authoritative; no write-back or shadow registry |
| Tesseract 5 local OCR and Pillow image operations | Reuse maintained tools; no generative restoration, cloud OCR or new OCR engine |
| D0 immutable source hashes and exact text spans | Preserve original image, processed image and OCR transcript identities; a faithful text span does not prove recognition against pixels |
| `tools.faw09_d2_clock.interpret_clock` | Reuse interval, precision, offset and unknown-time handling without changing historical contracts |
| Existing D1 narrative grammar | Retain it; blood-gas labels and units need their own small parser |
| Existing D3 decision packet | Preserve recipient/cutoff admission; this increment supplies conservative timeline bindings, not automatic D3 admission |

Project code owns only the analyte grammar, explicit unit conversion,
manufacturer equation profiles, consistency receipts and conservative clock
binding. No new orchestration engine, model download, vendor SDK or service is
needed. Replacing the OCR provider later must retain the source/coordinate and
abstention contracts. Remove the optional adapter and its extra to roll back;
do not rewrite earlier evidence.

## Image and OCR contract

1. Admit a bounded PNG or single-page TIFF/JPEG crop with a caller-supplied
   source locator. Reject oversized files, dimensions, multiple frames and
   unsupported formats before expensive processing. PDF pages must first be
   rasterised by an approved external renderer, with page/crop identity retained;
   PDF parsing and automatic detection of taped slips are outside this increment.
2. Preserve original bytes and SHA-256. Composite transparency onto white,
   convert to greyscale and enhance contrast. Estimate small rotation through a
   bounded projection-profile search. Deskew a copy, then apply local mean
   adaptive thresholding. Record dimensions, rotation, algorithm/version and
   processed-view digest. Do not inpaint missing digits or overwrite the source.
3. Invoke an installed Tesseract executable with fixed argument structure, no
   shell, a timeout and bounded output. Retain the actual engine version, OCR
   configuration and TSV source identity. OCR word scores are uncalibrated
   recognition scores, not probabilities that the clinical value is correct.
4. Parse one explicit analyte row at a time. Keep raw label, value, unit, line,
   text span and bounding box in the named processed-image coordinate system.
   Preserve duplicates, malformed numbers, inequality results, missing units,
   unsupported units and low OCR scores as review/abstention states. Never use
   physiology to choose a digit, fill a missing value or silently repair `O/0`.
5. Read arterial, venous, capillary or unknown specimen only from explicit
   source labels. Do not infer specimen from oxygen values. A single crop is a
   single specimen; repeated headers or analytes cannot be combined across slips.

Version 1 recognises a bounded grammar for pH, pCO2, pO2, actual and standard
HCO3, total CO2, Na, K, Cl, glucose, lactate and explicitly labelled anion gap.
Optional abnormal-result flags remain visible. Manufacturer names do not prove
layout support: the selected equation profile is explicit run configuration,
not a model guess. Conventional pressure units are normalised explicitly;
monovalent electrolytes in mEq/L are numerically equivalent to mmol/L. Mass
units require an analyte-specific conversion; unsupported combinations abstain.
The recorded lexical conversion factors are glucose `mg/dL * 0.055` from the
EC8+ IFU p. 9, and lactate `mg/dL / 9.01` from the
[CG4+ IFU 765788-01B, 16 September 2020](https://www.globalpointofcare.abbott/content/dam/ardx/globalpointofcare/apoc/support/i-stat-1/cti-ifu/english-uk/ifu/765788-01B.pdf),
p. 7. The lactate label does not extend EC8+ cartridge capabilities. Pressure
normalisation uses the recorded factor `0.13332236842105263 kPa/mmHg`; rounding
intervals undergo the same conversion. Negative concentration candidates are
withheld, while negative anion gaps remain permissible arithmetic results.

## Mathematical consistency

`PhysiologicalConsistencyCheck` is the required schema name. Its semantic role
is mathematical/transcription consistency, not clinical interpretation.
All inputs must refer to the same slip, have unique usable observations and
explicit units. Retain measured-versus-calculated labels where available;
absence of a label does not establish independent measurement.

### Henderson–Hasselbalch

Do not apply one approximate formula to every instrument. Use an explicitly
selected, versioned profile at 37 degrees Celsius:

| Profile | Equation for actual HCO3 in mmol/L | Source |
| --- | --- | --- |
| Abbott i-STAT EC8+ | `10 ** (pH + log10(pCO2_mmHg) - 7.608)` | [EC8+ IFU, revision C, 12 May 2023](https://www.globalpointofcare.abbott/content/dam/ardx/globalpointofcare/apoc/support/i-stat-1/cti-ifu/english-uk/ifu/765785-01C.pdf), p. 5 |
| Radiometer ABL90 FLEX | `0.23 * pCO2_kPa * 10 ** (pH - 6.095)` | [Manufacturer IFU, software 3.4, hosted by Royal United Hospitals Bath](https://www.ruh.nhs.uk/pathology/documents/poct/SOP_Radiometer_ABL90_Flex_IFU_Instructions.pdf), equation 4 |
| Siemens RAPIDPoint 500e | `0.0307 * pCO2_mmHg * 10 ** (pH - 6.105)` | [Operator's Guide 11537831, revision E, December 2023](https://doclib.siemens-healthineers.com/rest/v1/view?document-id=858615), F-15 |

The fixture and output name the selected profile. An unknown profile, unknown
temperature basis, temperature-corrected pH/pCO2, standard bicarbonate or total
CO2 must not silently substitute for the actual 37-degree triplet. Comparison
uses intervals propagated from each printed decimal precision, with a small
documented numerical allowance, not a wide clinical reference range. A
mismatch downgrades the receipt and withholds all involved values from
admission; it does not identify which digit was wrong.
Only i-STAT's documented bare `HCO3` alias becomes actual bicarbonate. An
unqualified bicarbonate label under another profile remains unspecified.

These instruments calculate actual bicarbonate from pH/pCO2. Passing this
check is therefore consistency among related printed fields, not independent
corroboration or validation of the physiological measurement. Mutually
consistent OCR errors can pass. An isolated K error cannot be detected by this
equation.

### Anion gap and delta calculations

Calculate `AG = Na - Cl - HCO3` or `AG(K) = Na + K - Cl - HCO3` only with an
explicit convention. Compare to a printed gap only when its convention is
explicit in the label or declared profile. Do not choose the convention that
makes the printout pass. Use propagated printed precision for the comparison.
For a bare AG label, also require the convention documented by the selected
profile: K-inclusive for EC8+/RAPIDPoint, K-exclusive for ABL90's plain AG.
Negative or elevated calculated gaps are not transcription errors on their
own. Abbott EC8+ and Siemens 500e document a K-inclusive calculation;
Radiometer documents both forms. Cartridge and device configuration remain
part of applicability, not assumed from a brand.

Require explicit reference AG and reference bicarbonate for delta calculations:

- `delta_AG = AG - reference_AG`
- `delta_HCO3 = reference_HCO3 - HCO3`
- `delta_gap = delta_AG - delta_HCO3`
- `delta_ratio = delta_AG / delta_HCO3`, only when the entire denominator
  rounding interval is positive.

These are arithmetic outputs labelled as derived from unverified candidates.
They are withheld when dependencies fail. No mixed-disorder diagnosis,
albumin correction, automated treatment or default clinical normality threshold
is supplied. A K digit error may be detected only if usable redundant
K-inclusive information exists. Low-score/unchecked K remains unverified even
when the pH triplet passes.

## Clocks and timeline binding

`ClockSkewAlert` preserves the printed analyser expression, separately sourced
clinical-note timestamp, parsed intervals and signed note-minus-analyser
interval. The configurable discrepancy threshold is an engineering review
trigger, not a clinical standard. Compare interval bounds, so minute precision
is not converted to a falsely precise instant. Unknown offsets, ambiguous
dates, missing timestamps and uncalibrated devices remain unresolved.

A large difference flags a **timestamp discrepancy**; it does not prove clock
drift. Collection, analysis, print, documentation and recipient-availability
times can legitimately differ. Do not offset-correct the analyser automatically.
An OCR-inserted space after the sign of an otherwise complete numeric UTC
offset may be removed as an explicitly recorded lexical normalisation. The
original printed expression is retained; unsupported digit glyphs are never
silently converted into timestamp digits.
Only an explicit clock-calibration assertion with provenance and an explicit
collection/result role permits a candidate event-time binding. A clock alert
withholds that binding. The original displayed time always remains available
for review. Note creation never establishes when a clinician knew a result.

Timeline observations retain their IDs and image/text references. Recipient
availability and clinical verification remain unknown; the adapter returns no
automatically admitted numeric values. Existing D3 admission must separately
establish review, recipient entitlement and availability before using these
candidates in a decision-time packet. This increment does not claim full
end-to-end D3 integration.

## Schemas and failure behaviour

Provide strict, versioned JSON schemas with required fields and
`additionalProperties: false` for `BloodGasEvidenceReceipt`,
`PhysiologicalConsistencyCheck` and `ClockSkewAlert`, plus typed Python
interfaces. Validate raw boundaries, reject booleans as numbers, NaN, infinity,
out-of-bound inputs and unknown enum values. A receipt binds its source,
configuration, observations, checks, clock state and confidence. Later reads
recompute semantics and the digest and reject conflicting duplicate JSON keys.
An independently retained source-image digest can additionally bind the read
to its source. An unkeyed self-hash is not authentication and cannot detect
complete, internally consistent source replacement by itself. Schema validity
alone is not proof of recognition or clinical validity.

Keep candidate values and raw OCR visible for correction, but mark them
unverified. A failed consistency check lowers confidence and preserves the
conflict; never emit a corrected digit as evidence. No missing/error path may
produce an empty successful receipt or silently fall back to a remote service.

## Dependencies, checks and acceptance

Pillow is an optional adapter dependency and an explicit synthetic-test
dependency; core project dependencies remain empty. Use a reviewed pinned
version and generated uv lock diff. Tesseract is an optional external local
executable; record its actual version and absence/failure honestly. No network
calls occur in adapter execution. Portable skill artefacts remain unchanged.
Expand existing lint, strict typing, security, dead-code and coverage scopes
additively to include Python adapter code; preserve zero typing debt and the
90% coverage floor.

Generate reproducible faded/rotated images in
`tests/fixtures/synthetic_blood_gas.py`. Include a consistent reference, a
separately labelled simulated OCR pH digit corruption, and an uncalibrated
analyser clock. Expected values are never fed into OCR or digit selection.
Keep injected corruption separate from naturally observed OCR errors.

Acceptance includes actual local OCR on synthetic images when the executable
is present; strict schema rejection; HH mismatch and confidence downgrade;
both AG conventions and incorrect printed AG; conventional units; duplicate,
missing and low-score values; standard-versus-actual bicarbonate; corrected
temperature; delta denominator abstention; unknown timezone and calibration;
timestamp discrepancy without automatic correction; and absence of numeric
admission or implied recipient knowledge. Run focused tests and then
`uv run python -m tools.validate_repository` and
`uv run python -m tools.full_validation`. Record actual failures and unavailable
checks separately from passes. Agent review does not supply clinical authority.

## Sources and remaining qualification

Sources above were inspected on 2 December 2026; manufacturer documents are
linked, not redistributed. [Tesseract's image-quality guidance](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html)
supports adaptive thresholding, skew correction and appropriate segmentation;
[Pillow's image filters](https://pillow.readthedocs.io/en/stable/reference/ImageFilter.html)
provide maintained image primitives. These sources do not qualify this
implementation on faded clinical printouts.

Next qualification requires rights-cleared device/layout fixtures, exact
firmware/cartridge applicability, recognition error and omission measurement,
thermal damage and page-crop variation, and authorised reviewer workflow
evaluation. Multi-slip pages, image-to-original coordinate projection beyond
the recorded transform, PDF rendering, clinical interpretation and operational
deployment remain outside this bounded implementation.

## 13 December continuation

PR #233 was received as `c389877e5d8143525df92b2c93f3aa9cab284dc0` with successful
source and postmerge validation. The user then requested continued implementation.
The [document/bundle/evaluation decision](./blood-gas-packets-and-evaluation.md)
extends explicit PNG/PDF page/crop ingestion and physical retained-file verification
within a new synthetic-only contract. It preserves this receipt version and its
historical qualification limits; automatic segmentation, clinical use and D3
numeric admission remain outside the accepted increment.
