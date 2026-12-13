# Frozen synthetic CTG PDF feasibility — 6 December 2026

This records an actual engineering replay of one previously saved generated
CTG scan, not a general PDF adapter, clinical trial, runtime qualification,
or model evaluation. Parent [PR #230](https://github.com/edithatogo/rcagent/pull/230)
remains a draft at `76eb451303f58c23cb3dabb10f98a0b0582d6d1e`. Keep the accepted historical
D0–D2 receipts, Track 12 scientific ownership, Track 13 engineering assurance,
Track 14 potential consumption and Track 19 native-document work separate.

## Recorded execution

ReportLab wrapped the exact saved synthetic raster into one zero-origin
unrotated PDF. PDFium rendered at one pixel per PDF canvas point, with no
additional crop, annotations or forms. Both PNG serializations had the same
RGB pixel SHA-256 and dimensions as the original. This is a canvas coordinate
conversion, not evidence of the paper's physical DPI or CTG scale.

- [Compression 6 receipt](./receipt-compression-6.json): file bytes matched the
  original scan; the saved source receipt therefore retains that PNG identity.
- [Compression 1 receipt](./receipt-compression-1.json): different PNG bytes,
  identical RGB pixels; the saved source receipt cannot be used for this
  derivative without new digitisation. No new CTG receipt was produced.
- [Sampling replay](./sampling-replay.json): the exact production sampling
  module (blob `79480faa349ae2bd1454bdeafd13ee3dc12a9283`) with an extracted
  calibration carrier reproduced the full saved values, masks, counts and
  quality fields for both channels on the original scan and both renders.
  Each had 481 samples per channel; FHR 477 observed, TOCO 480 observed.
  This is not execution of the complete adapter.

The exact local `probe.py`, `test_probe.py` and `replay_sampling.py` are
retained as a research execution recipe. Initial pytest collection failed
before implementation; after the probe was added, nine focused tests passed
in 0.27 seconds (source and PDF mutation, unsupported PNG compression,
exact identity, different encoding and governance). The normal repository
suite does not yet qualify this native optional probe.

Local environment: Linux x86_64, Python 3.13.5, ReportLab 4.4.9, pypdfium2
5.8.0, PDFium 149.0.7825.0, Pillow 12.3.0 and pytest 9.0.2.
The installed stack differs from the repository's locked Pillow 13.0.0
and the previous Track 19 native runtime. Package version checks are not
a hash-qualified native executable, licence or full dependency lock.

## Reproduction and scope

The owner received a separate complete synthetic replay bundle
(`ctg_pdf_feasibility_bundle.zip`, SHA-256
`1a37c44937f4428cabd3af700f688ca5da0a22241188b8747445cd8af335a41d`),
containing the exact already-saved scan, saved receipt, derived PDF, both
page PNGs, the executed scripts, extracted carrier, receipts and file
manifest. Binary inputs and the prior byte-exact receipt are not duplicated
in this repository increment. To replay, unpack the bundle and run
`python probe.py`, `python -m pytest -q test_probe.py`, then
`python replay_sampling.py` in a separately provisioned matching environment.
The prior receipt also remains at
`tests/fixtures/ctg_reference/prototype_receipt.json`. No dependency install
or network access was requested for the actual local run.

This draft accepts only the exact generated PDF bytes, before native parsing.
No production adapter, normal dependency lock, quality workflow, portable
skill, original receipt schema, privacy registry or clinical gate is changed.
The probe records execution but cannot authenticate it for an external
consumer. A general PDF adapter needs separately qualified renderer rights
and exact runtime artifacts, source-bound page/render receipts, resource and
format limits, negative receipts, crop/rotation/scale tests and full integrated
validation. Physical calibration must remain separately evidenced. Clinical
interpretation, timeline admission, real records and model execution stay
disabled. No further clinical study or shared schema conversion was started.
