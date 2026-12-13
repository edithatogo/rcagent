# ADR: Synthetic scanned CTG evidence adapter

- Date: 2 December 2026
- Status: accepted for bounded synthetic implementation; clinical use and model execution unqualified
- Base: `eec2e8c88e421b1845e16a10e9fc1b66c964a176` (`master`)
- Owner: Track 12 scientific components; Track 13 engineering assurance; Track 14 potential review consumer
- Authority: the owner's current request to explore and implement this optional adapter using generated synthetic inputs only

This ADR was written before adapter or fixture implementation. It records a new
synthetic modality experiment, not completion of a historical D0–D8 demonstration.

## Context and existing contracts

The portable `skills/rca-investigation` package remains Markdown and assets,
without model weights, binaries, imports or network calls. The current
[product safeguards](../../conductor/product-guidelines.md),
[privacy notice](../../PRIVACY.md), [constraints](../../CONSTRAINTS.md) and
[workflow](../../conductor/workflow.md) govern this work. Root `product.md` and
`tech-stack.md` describe an older content-only state; the Conductor documents
are the current architectural authority.

[Track 12](../../conductor/tracks/cognitive-autopsy_20261107/index.md) retains
scientific ownership and decision-time/outcome/appraisal separation.
[Track 13](../../conductor/research/frontier-assurance/capability-ladder.md)
provides D0 source fixity, D1 extraction fidelity and D2 clock invariants.
[Track 14](../../conductor/tracks/death-review_20261113/index.md) may later consume
qualified evidence, without this adapter deciding causation, preventability,
standard of care, culpability or maternity-review findings. Existing accepted
receipts and clinical/jurisdictional gates are unchanged.

The existing medical-signal contract does not digitise CTG. Reuse the stdlib-only
`tools.faw09_d2_clock.interpret_clock` clock parser. Use the same sorted compact
UTF-8 JSON and `sha256:<hex>` identity convention as the evidence core, without
importing its optional JSON Schema runtime into a base installation.

## Decision and supported envelope

Create `adapters/ctg_evidence/` as an optional, local, synthetic-only adapter.
Use a pinned Pillow extra for PNG decoding and drawing. Import it lazily through
a narrow checked interface so imports and strict checking work without the extra.
No runtime downloads, model loaders, telemetry, subprocesses or network clients
belong in this adapter. Base project dependencies remain empty. Include the new
package in the wheel and in lint, typing, security, dead-code and coverage scopes.

This increment supports single-page synthetic PNG strips with two labelled,
non-overlapping channel bands, dark trace ink, pink/green grids, explicitly
supplied scale anchors and a bounded affine scan transform. It samples the
actual raster; hidden generator waveforms remain test oracles only. Known affine
skew is corrected by mapping paper coordinates into the original raster. This
does not establish automatic landmark detection or arbitrary nonlinear dewarping.

PDF bytes produce a source-bound `unsupported_media` negative receipt in this
increment. A future local PDF rasteriser must retain the original PDF SHA-256,
derived page-image SHA-256, page index, renderer/version/settings and coordinate
mapping. It must not substitute a rendered page hash for the PDF identity.
Photographs, monochrome photocopies with indistinguishable grids, curved paper,
unlabelled channels, twins, maternal/FHR ambiguity and unresolved overlapping ink
need separate qualification; do not identify channels by physiological plausibility.

## Paper calibration and resolution

RANZCOG's **C-Obs 1 v5.2 (June 2026), p42** and Queensland's **MN25.15-V12-R30
(amended September 2026), p13** specify 1 cm/min. FIGO describes 1/2/3 cm/min
formats and the common North American/Japanese 3 cm/min convention. These are
context, never evidence of an individual strip's speed. Queensland explicitly
warns that vertical scales differ between manufacturers. The Philips Series 50
manual's table 4-2 lists 30–240 and 50–210 bpm profiles. Therefore 30–240 is a
supported explicit fixture scale, not a universal AU/NZ default. See sources below.

Calibration contains the exact scan digest, speed in cm/min, horizontal px/cm,
FHR axis limits and band boundaries, relative TOCO limits/boundaries, time-axis
extent, affine transform, visible-axis assertion, evidence reference and declared
confidence. Confidence is an assessor/fixture declaration, not a calibrated
probability. Require finite, consistent values, a well-conditioned supported
transform, complete visible bounds and sufficient declared confidence.

Missing, conflicting, cropped or ambiguous calibration produces a deterministic
negative receipt with the raw hash and stable reasons. No geographic, filename,
image-DPI or physiological guess fills missing calibration. An admitted explicit
speed can be 1, 2 or 3 cm/min. External TOCO stays in **relative units**, not mmHg.

The evidence array uses a regular 4 Hz grid, reflecting the CTU-UHB source
dataset's sampling convention. Effective horizontal pixel rate is separately
reported as `pixels_per_cm * paper_speed_cm_min / 60 * hypot(a, d)`, where
`(a, d)` is the affine transform's time-axis vector (unit length without skew
or rescaling). At 300 dpi and 1 cm/min without rescaling
this is approximately 1.97 px/s; a 4 Hz output grid does not recover missing
physiological detail. Low spatial resolution is disclosed and blocks an
unqualified native-resolution claim. No interpolation across missing/ambiguous
samples and no zero filling that could masquerade as a deceleration.

## Two stages and model admission

1. **Digitisation:** validate synthetic provenance/calibration; preserve raw scan
   bytes; remove coloured grid interference by a bounded dark-ink rule; sample
   each explicitly separated band through the affine mapping; retain per-channel
   missing/ambiguous masks and denominators; emit 4 Hz arrays and quality measures.
   Multiple candidate ink runs or over-thick runs are ambiguous, never resolved
   by selecting the most clinically plausible line. Complete extraction failure
   produces a negative receipt; partial loss remains visible.
2. **Feature-model interface:** define an immutable waveform/quality-only input
   and a pluggable model protocol with exact model/checkpoint/preprocessing
   identity, expected sample rate/window and endpoint-specific feature outputs.
   Baseline, variability, deceleration and risk fields are explicitly unavailable
   until a qualified backend exists. The default receipt states `not_run` and
   `no_qualified_backend`. This increment does not execute a foundation model.

| Candidate | Observed primary evidence on 2 December 2026 | Admission consequence |
| --- | --- | --- |
| PRISM-CTG | Official README requires 1 Hz, 20-minute `[N,2,1200]` windows and says a weights link will be added. A README MIT notice does not license unreleased weights. | No admitted checkpoint. Any future 4-to-1 Hz preparation must be explicit, versioned and separate from evidence arrays. |
| CTGDL / PatchTST fetal-stress model | Repository advertises a binary classifier; paper defines the outcome as umbilical arterial pH <7.15 and reports preprocessing/normalisation. | A classifier score is not a validated morphology extractor, measured pH or causal conclusion. Artefact-specific weights rights, hash and preprocessing remain unqualified. |
| CTU-UHB v1.0.0 | 552 selected native 4 Hz recordings; ODC-BY 1.0. The landing page says nine-obstetrician annotations are not yet available. | Future dataset candidate only. No waveform/data acquisition in this task; no claim of an available labelled morphology benchmark. |

Neither model is presently qualified for this scan-to-signal domain shift.
Future admission needs code and weight SHA-256/revision/licence, permitted use,
offline runtime/device evidence, preprocessing and mask policy, patient-level
held-out evaluation, calibration/abstention, label provenance, transportability
and separate morphology/endpoint validation. Historical data rights and clinical
deployment remain accountable authority gates. No model name implies admission.

## Receipt and anti-hindsight boundary

`CtgEvidenceReceipt` keeps five distinct fields:

| Field | Meaning and allowed contents |
| --- | --- |
| `source` and `calibration` | Exact raw-byte digest, declared synthetic provenance, calibration observations/status/confidence and transform identity |
| `waveform` | Digitised values, 4 Hz relative timestamps, per-channel masks, sample denominators, signal-loss/ambiguity percentage and effective resolution |
| `model` | Execution status, model/preprocessing identity, endpoint and feature scores; absent/unrun values remain null |
| `contemporaneous_annotations` | Caller-transcribed sticker text, scan region/hash, midwife/obstetrician role, recorded time and availability time; attribution/semantics unverified |
| `retrospective_panel_review` | Separately attributed later appraisal and review time; never inserted into waveform or model inputs |

Changing a panel conclusion or sticker text must not change extraction or the
model-input fingerprint. Model input excludes all narrative annotations, panel
findings, outcomes, file names and retrospective time-to-birth. Original pixels
can still contain ink/annotation contamination; this is a digitisation failure
mode, not solved merely by separating JSON fields. No OCR or sticker semantic
verification is claimed.

Relative waveform times start at zero at `first_digitized_sample`. The separately
reported `timing.start_utc` already applies the strip offset and any justified
clock correction; sample UTC is `start_utc + relative_seconds[i]`. Require
explicit second-precision numeric timezone offsets for a resolved UTC anchor;
unknown timezone, named zones, alternatives and `-00:00` remain unresolved via
the existing clock parser. A clock correction requires its own evidence reference.
Do not conflate event, recording, availability, scan or retrospective review time.

The deterministic receipt contains no execution wall clock, random ID or local
path. Hash source bytes before transforms; bind calibration, waveform and PNG
overlay independently; hash the receipt with its own fingerprint omitted. The
overlay draws recovered curves in the original scan coordinate system and
requires visual inspection. It is a geometric aid, not independent corroboration
or proof of clinical meaning. Execution environment/commands belong in a separate
engineering receipt. A receipt consumer must revalidate calibration, channel
types/masks/counts, derived resolution and all digest links even when the caller
supplies self-consistent hashes. Hashes provide fixity and internal consistency,
not source authenticity or permission to admit clinical material.

## Validation, ownership and replacement

Use independently retained synthetic truth for normal and decelerative patterns,
pink/green grids, skew/noise, loss and competing ink. Verify deterministic hashes,
source substitution rejection, absent/cropped/invalid scale rejection, speed
effects, unknown clocks/corrections, loss denominators, anti-hindsight separation,
actual overlay alignment and base import without Pillow. Exercise bounded
adversarial calibration inputs. Run the requested repository and full validators,
including the adapter, with zero new typing debt and the existing coverage floor.

Repository review uses the standing three-agent acceptance/evidence/safety panel;
record its inputs, findings and limits. Passing synthetic tests establishes only
this engineering envelope. D3–D8, general scan accuracy, foundation-model utility,
clinical validity and operational use remain unqualified.

Track 12 owns the bounded segmentation rule and its replacement. Replace it with
a maintained digitiser only after matched synthetic fidelity/failure tests and
separately admitted real-world qualification justify that change. Removal test:
base install and portable skill distributions still operate when the optional
adapter/extra is absent. Roll back the isolated adapter, its tests and associated
scope additions; preserve historical receipts and the portable core.

## Primary sources

Sources were inspected as documentation/metadata only; no patient traces or
model weights were acquired. Links are references, not bundled source material.

- [RANZCOG, Intrapartum Fetal Surveillance C-Obs 1, v5.2, June 2026](https://ranzcog.edu.au/wp-content/uploads/Intrapartum-Fetal-Surveillance.pdf).
- [Queensland Clinical Guidelines, Intrapartum fetal surveillance, MN25.15-V12-R30, September 2026 amendment](https://www.health.qld.gov.au/__data/assets/pdf_file/0012/140043/g-ifs.pdf).
- [FIGO consensus guidelines on intrapartum fetal monitoring: Cardiotocography, 2015, sections 3.2 and 3.4](https://obgyn.onlinelibrary.wiley.com/doi/full/10.1016/j.ijgo.2015.06.020).
- [Philips Series 50 service guide, table 4-2, printed p27](https://www.documents.philips.com/doclib/enc/fetch/2000/4504/577242/577243/577247/582636/582882/M1351A_53A_-_Series_50_A_IP-2_Fetal_Monitor_-_Service_Guide_%28ENG%29.pdf).
- [PhysioNet CTU-UHB CTG database, version 1.0.0](https://physionet.org/content/ctu-uhb-ctgdb/1.0.0/).
- [PRISM-CTG official repository](https://github.com/sfwon17/Prism-CTG) and [original paper, arXiv:2605.02917v1](https://arxiv.org/html/2605.02917v1).
- [CTGDL official repository](https://github.com/naomifridman/CTGDL), [original paper, arXiv:2601.06149v1](https://arxiv.org/html/2601.06149v1), and [dataset licence metadata](https://zenodo.org/records/19510407).
- [Pillow 13.0.0 release and compatibility notes](https://pillow.readthedocs.io/en/stable/releasenotes/13.0.0.html).
