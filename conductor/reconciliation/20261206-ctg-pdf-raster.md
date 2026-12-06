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

## Runtime integrity and coverage correction — 6 December 2026

The naming-only follow-up `5f989a54b5d51343ab057eae5e68974499d33a00` passed all four platform jobs,
combined coverage and the aggregate [Quality run](https://github.com/edithatogo/rcagent/actions/runs/47606655943),
and privacy. [Codecov patch](https://github.com/edithatogo/rcagent/runs/145947813484)
failed: 65.19% of diff lines hit versus its unchanged 90% target. The Linux
3.15.2 job reported 59% branch-enabled coverage for the new PDF module
(181 statements, 62 missed; 48 branches, one partial). Native integrity and
resource handling were not adequately exercised by the prior normal tests.

Add 29 targeted tests exercising the runtime checks and resource acquisition
and cleanup through the public renderer. They use actual temporary stdlib
distribution metadata and explicitly identified invented native-interface
doubles. Test-only identities are not production allowlist changes, nor
native executable or supply-chain qualification. A changed RECORD containing
an extra blank row reproduced a real TypeError on Python 3.13.5 before its
digest check. The initial run had one failure and 45 passes. Check RECORD
identity before reading the parsed inventory, and treat runtime metadata
TypeError as negative evidence. No parser exception or assertion from a
test double is counted as a successful render.

The final local focused run across raster, runtime and dependent lineage
tests passed 71 tests. Branch-enabled measurement covered 182 of 183
renderer statements, 49 of 50 branch directions (rounded 99% total), and
95% for the dependent lineage module. Exact local source blob
`bd51aa709a4bc9b942c3b44a4b1ab797e9334ff2`, runtime-test blob
`663b4e81e3716c2f3590a280cba169ed032cd0d7`. A separate fresh process reran
actual native rendering of both frozen sources with both encodings; all
four page bytes and original receipt objects reproduced. The old failed
run and the hosted patch failure are retained; the new patch check is
not claimed to have passed before its actual result.

The full locked repository and native pre-push checks remain unavailable
locally. The correction does not change the supported PDF set, renderer
profile, package lock, coverage floor, privacy/security gates or clinical
admission. Shared offline security and independent review remain open.


### Test-lint follow-up

The runtime-integrity revision `897cceb72a4c76ac4ace502627e747bda32dc52d` received a fresh [Quality run](https://github.com/edithatogo/rcagent/actions/runs/47607843485). The matrix failed before tests at Ruff PT018 on a compound assertion in the new runtime test. Privacy passed on that revision. Split the assertion into two independent checks; no production code or test case removed. Revised test blob `5cfcdc5b959b92dae35efce2bc960110e476343e` passed the 71-test local combined focused run, with 99% renderer and 95% lineage branch-enabled coverage (98% combined, rounded). Fresh hosted matrix and Codecov patch checks remain required; preserve the failed result, with no lint suppression or gate change.

### Strict-typing receiving follow-up — 6 December 2026

The next [Quality run](https://github.com/edithatogo/rcagent/actions/runs/47608344545)
at `a6307c3237a3a3853b53c2c1e69fb628e3b250b5` failed in all four platform jobs
after Ruff, formatting and ty passed. Basedpyright reported eight
unknown-argument/unknown-lambda-type diagnostics in the three
`find_spec` replacements in `tests/test_ctg_pdf_runtime.py`.
The [dependent #247 run](https://github.com/edithatogo/rcagent/actions/runs/47608376078)
reported the same eight diagnostics. Both combined coverage jobs were
skipped. Both privacy jobs passed. These failures do not establish
current-head Quality or patch acceptance.

Replace only the three test lambdas with one explicitly typed
`invalid_spec(name: str) -> ModuleSpec | None` test double. The same
missing-module, missing-origin and wrong-origin cases remain. No
production module, receipt, fixture, dependency, lint or typing setting
changes. The exact local runtime test blob
`0b9e5286e3c5d84feda499650ef1c3f3506d94fb` passed the focused command
`python -m pytest -q tests/test_ctg_pdf_runtime.py tests/test_ctg_pdf_raster.py tests/test_ctg_pdf_lineage.py --cov=adapters.ctg_evidence.pdf_raster --cov=adapters.ctg_evidence.pdf_ctg_lineage --cov-branch --cov-report=term-missing`:
71 passed in 0.51 s, renderer 99%, lineage 95%, combined 98%
(rounded). These are isolated namespace-checkout results on Python
3.13.5, not a full locked suite, native pre-push scan or independent panel.
Local GitHub DNS and pinned Ruff/ty/basedpyright remain unavailable.
Fresh hosted Quality, privacy and Codecov patch checks are required.

Receive the parent correction into #247 without rewriting its history
or changing the tested lineage implementation. Both drafts remain
unmerged. The shared offline-security runner and native-runtime
qualification remain open; clinical interpretation and timeline
admission remain blocked. No test, coverage floor or gate removed.
