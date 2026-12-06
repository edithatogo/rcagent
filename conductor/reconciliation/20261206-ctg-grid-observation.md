# Synthetic CTG grid observation — 6 December 2026

Refs [Track 12 #116](https://github.com/edithatogo/rcagent/issues/116),
[Track 13 #125](https://github.com/edithatogo/rcagent/issues/125),
[PR #230](https://github.com/edithatogo/rcagent/pull/230) and
[PDF qualification #250](https://github.com/edithatogo/rcagent/pull/250).
Track 12 owns scientific/calibration qualification; Track 13 owns engineering
assurance; Track 14 remains a potential downstream consumer. This is an
independent dependent draft on #230 at `76eb451303f58c23cb3dabb10f98a0b0582d6d1e`:
the grid detector requires only the existing guarded PNG reader, not PDFium
or the other PDF experiments. Do not add a needless dependency on #250.

## Contract and rationale

Introduce the optional `inspect_grid` entry point in
`adapters/ctg_evidence/grid.py`, returning the separate
`ctg-grid-observation-0.1-draft` receipt. Input is explicitly declared
generated synthetic bytes; this declaration is not a real-record detector.
Reuse the lazy guarded Pillow reader. Bound encoded input at 16 MB, dimensions
at 4096 per axis and four million pixels; require a PNG IHDR, matching decoded
dimensions, a single RGB frame and complete RGB bytes. Reject malformed,
unavailable and unsupported inputs with source-bound negative receipts.

The deliberately narrow algorithm recognises the original synthetic fixture's
exact pink/green major and minor palettes. It collects row and column
colour counts, requires at least 80% support along the corresponding
occupied grid span and at least five candidate lines per axis. Horizontal
repeat spacing is estimated from the first and last observed vertical lines
and number of intervals; require positions within one pixel of the uniform
sequence. The vertical repeat is the median of observed horizontal-line gaps;
require at least 80% of gaps within one pixel of that repeat and no gaps
below its lower tolerance. Retain all vertical-axis gaps, including separated
bands and unavailable rows. Both repeat estimates must be within 4–64 pixels.

This is a projection-based observation of long coloured line evidence, not
verification of complete contiguous lines, channel bands, a particular
millimetre division or the fundamental grid period. Uniformly missing lines
or sufficiently small skew can be indistinguishable from another observed
period at this resolution. The profile has no general skew or completeness
detector, no OCR, no physical scale or channel identification, no independent
clinical calibration, no timing or model inference. Never promote an observed
period directly into `Calibration.pixels_per_cm`, speed, bpm or pressure.
The successful and negative receipts always keep physical calibration null,
calibration and timeline admission blocked, clinical interpretation disabled,
and source and logical receipt hashes distinct. No existing digitiser or
receipt schema is modified.

## Local evidence

The exact guarded PNG helper Git blob
`dc499f735dbe59bf52d26849174b35bb2491cc8e` was reconstructed in an isolated
namespace checkout. The new tests first failed collection because the module
was absent. After implementation and the final test-name correction:

```sh
python -m pytest -q tests/test_ctg_grid.py --cov=adapters.ctg_evidence.grid \
  --cov-branch --cov-report=term-missing
```

31 passed in 1.05 seconds; 103/103 executable statements, 28/28 branch
directions (100% branch-enabled coverage for the new module). Cases use
independently authored synthetic line fixtures, both colours and darker major
lines, fractional spacing and black occlusion, mixed/monochrome/blank/irregular
grids, a clear synthetic skew, dimensions/media/read failures and resource
cleanup. Two distinct printed speed and FHR-scale labels leave the grid
observation equal while exact source and receipt digests differ; physical
calibration remains unavailable. This proves the boundary, not label recognition.

A separate local replay of the previously retained skewed synthetic CTG
scan (`sha256:35c7cb684b9e1967faee72b3bba4d3f4747ed649a96a6c78e9d0bdfaa7965c6c`,
760 by 940 pixels, 46,134 bytes) returned `insufficient_straight_grid_lines`.
Its logical grid observation receipt is
`sha256:0438ba75fa3c748675ab4dc9892405a7b192513c71ad09628f43139e809ac753`.
The original waveform and its receipt were not changed. Four positive
observations and that negative observation are retained in the separate
owner-delivered `observations.json`, SHA-256
`62aa4ded1d37d91bc8e7998d3a245141d552838c804a8b20c97cd8a9c03ce90f`.

Local Python 3.13.5, Pillow 12.3.0, pytest 9.0.2 and pytest-cov 7.0.0;
the normal repository stack has Pillow 13.0.0. A `python -S` namespace
replay imported the module and returned a negative media receipt without
optional site packages. This is not the complete installed-package
isolation or locked repository gate. The ordinary full suite, pinned Ruff,
ty/basedpyright, native pre-push scanner and independent panel were
unavailable locally. GitHub DNS failed, so publish via connector only
after exact local Git blob checks. New source blob
`68a6cb973540a364c829bba274c00ba1e6d6c4fa`; test blob
`e926dc636d456afe769c42c0df6c8d00624af180`.
Require fresh hosted checks and independent review.

## Remaining gates and next ready work

The original #230 head has passing four-platform Quality, combined and
patch coverage, and privacy checks. The latest #250 revision
`2c432a557ec996a1adc12a1e5eaab386700ccfa3` still had queued checks at
read-back. Preserve both; do not infer an integration result. Shared
offline-security restoration remains with
[repository-standards #180](https://github.com/edithatogo/repository-standards/issues/180).
The native runtime acquisition and rights/security review remain distinct.

Next qualify straight-line orientation and affine rectification with separately
authored geometry, original/derived coordinate and hash receipts, failures
and independently retained reference anchors. Then test labelled physical
scale evidence with explicit unresolved/ambiguous results and human review.
Do not replace the existing explicit calibration guard or merge this draft
into an unqualified parent. No changes to prior receipts, workflows,
dependencies, portable skill, clinical or security gates. No real records,
model execution or release. Revert this isolated increment independently.
