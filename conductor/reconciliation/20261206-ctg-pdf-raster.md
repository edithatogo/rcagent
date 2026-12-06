# Typed frozen synthetic CTG PDF raster continuation — 6 December 2026

Refs [#125](https://github.com/edithatogo/rcagent/issues/125), [#230](https://github.com/edithatogo/rcagent/pull/230), and [#245](https://github.com/edithatogo/rcagent/pull/245).
Track 12 retains scientific ownership, Track 13 engineering assurance, Track 14
potential downstream consumption and Track 19 its separate native-document
programme. This is an in-progress dependent increment; no track is closed.

## Parent evidence and scope

The two parent drafts remain at `76eb451303f58c23cb3dabb10f98a0b0582d6d1e` and `608768bd00ed4fcd2fd0891b650c7544c777f461`.
Their [Quality](https://github.com/edithatogo/rcagent/actions/runs/47594124709)
and [Quality](https://github.com/edithatogo/rcagent/actions/runs/47595311556)
runs, respectively, and privacy checks passed. The offline jobs remain queued;
shared [issue #180](https://github.com/edithatogo/repository-standards/issues/180)
owns image and runner restoration. Independent review is still outstanding.
Do not infer integration or clinical admission from these results.

The previous unpublished implementation was not recoverable; the original
feasibility bundle was recovered and all 14 manifest entries verified. This
increment reconstructs a new narrow typed producer rather than claiming the
unavailable patch or earlier execution receipt. Only two exact generated PDF
byte identities may reach the native parser: the retained lossless
raster-embedded example and a newly authored 937-byte vector drawing.
The latter has no text or personal data, a 120-by-100 point canvas, pink grid
and two invented polylines. Its PNGs and receipt witnesses are in
`tests/fixtures/ctg_pdf`. The original larger PDF is not duplicated.

The separate `ctg-frozen-pdf-raster-0.1-draft` contract reports original PDF
digest and byte count; page index and count; media/crop box; page dimensions;
one pixel per canvas point, top-left pixel-edge affine, unrotated geometry,
fixed render options and compression; encoded page and RGB hashes; observed
runtime profile; and canonical self-excluding receipt fingerprint. Exact
source and settings are checked before importing the optional native parser.
A PDF size cap of 1 MB, fixed supported geometry and a PNG size cap of 1 MB
limit this known-source path. Missing/mismatched runtime, unadmitted source,
unsupported settings or render mismatch return negative evidence with no PNG.

The verifier replays exact known PDF, PNG and receipt bindings without native
execution. A matching receipt does not authenticate execution. PNG compression
may change file identity despite identical decoded pixels. No calibration is
transferred, no CTG receipt is manufactured, and the original PNG digitiser
and both CTG receipt schemas are unchanged. Clinical interpretation and timeline
admission remain disabled/blocked.

## Observed execution and limitations

Local Linux x86_64, Python 3.13.5, pypdfium2 5.8.0, PDFium 149.0.7825.0 and
Pillow 12.3.0. Installed RECORD text hashes and all 71 PDFium-package and 142
Pillow RECORD-hashed file entries were checked against the observed identity
and size; the native shared objects were included. The runtime check also
checks top-level module origins. Installed file integrity is not wheel-source
or loaded-object attestation, supply-chain/rights approval, complete process
isolation, vulnerability acceptance, or qualification of other platforms.
This is an observed local profile and is intentionally unavailable on the
normal locked Pillow 13.0.0 stack. No lock or install step was changed.

Focused command `python -m pytest -q tests/test_ctg_pdf_raster.py` first failed
collection because the module was absent; after implementation and final
changes, 18 passed (0.14 s). This was an isolated namespace checkout of
the new files, not the complete locked repository. Normal tests exercise
negative receipts and frozen binding replay, including two explicitly
identified renderer doubles; they do not execute the native backend.
Separately the actual final local producer rendered both admitted PDFs at
compression 1 and 6: four successes, all exact expected encoded page and RGB
hashes, with four binding replays. Actual receipts:
`evaluation/results/ctg-pdf-raster-20261206/native-receipts.json`.
The source module and test Git blobs are
`e34f51e7efffc6c8de63bc9febb3f69fa9ea1a67` and
`63e035a87d071896b2db925633c18117b604da11`.
Local GitHub DNS and locked tools were unavailable. Publish only byte-matched
synthetic evidence and code via connector. The full native pre-push scanner,
strict typing, locked repository gate and independent review remain outstanding;
hosted checks are unchanged. The three small binary fixtures may introduce
scanner coverage gaps; none may be classified as scanned text without evidence.

## Remaining work

No general PDF input, crop/rotation/scale/multipage handling, arbitrary native
resource/sandbox qualification, full PDF-to-CTG lineage admission, source rights
approval, physical scale inference, real records or clinical model inference
is admitted. Qualify a supported optional native lock and its rights/security
before broadening the profile. Add a separately versioned PDF-to-CTG lineage
handoff with explicit calibration on the rendered page. Preserve the historical
probe, parent heads and existing gates. Normal rollback is a revert of this
dependent increment; do not rewrite the parents.

## Hosted lint receiving correction — 6 December 2026

At `9784a39a40795baa219af3e83454ed83791c82a7`, the [Quality matrix](https://github.com/edithatogo/rcagent/actions/runs/47605539230)
failed on Ruff N818: the exception class `_Rejected` lacks an Error suffix.
All four platform jobs stopped before pytest; combined coverage was skipped.
Privacy and the other completed security checks passed on that head only.

Rename the private exception to `_RejectedError` at its declaration and all
six references. No reasons, control flow, receipt or fixture bytes change.
In an isolated local checkout, the original module, test file and all five
vector fixture blobs matched the published Git identities. The retained
feasibility bundle's 14 manifest entries were also verified. The exact 18
repository test cases passed before and after this naming-only correction
(0.17 and 0.13 seconds respectively). All four actual native render and
binding replay combinations reproduced the exact previously frozen page
bytes and receipt objects after the change. Corrected module Git blob:
`abc9885cb7c6561cdf61444fa3a09ca5d28f52b3`.

The local checkout is a bounded namespace replay, not the full repository;
GitHub DNS, pinned Ruff/basedpyright and the native pre-push scanner remain
unavailable. Fresh hosted Quality and privacy checks and independent review
are required before integration. The shared offline-security runner remains
outside this lane. No dependency, typing allowance, policy, clinical,
source-admission or qualification gate is altered.
