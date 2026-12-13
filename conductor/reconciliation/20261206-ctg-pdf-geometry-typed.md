# CTG typed frozen multipage geometry continuation — 6 December 2026

Refs [#125](https://github.com/edithatogo/rcagent/issues/125),
[#230](https://github.com/edithatogo/rcagent/pull/230),
[#245](https://github.com/edithatogo/rcagent/pull/245),
[#246](https://github.com/edithatogo/rcagent/pull/246),
[#247](https://github.com/edithatogo/rcagent/pull/247) and
[#249](https://github.com/edithatogo/rcagent/pull/249).
Track 12 retains scientific ownership; Track 13 engineering assurance;
Track 14 prospective consumption; Track 19 native-document work remains
separate. This is an in-progress dependent increment, not track closure.

## Parent validation

The parent geometry experiment remains at
`514bafdb959e7cd941408a2ab9bdaec940d0bc4c`. The complete Quality runs for
[#230](https://github.com/edithatogo/rcagent/actions/runs/47594124709),
[#245](https://github.com/edithatogo/rcagent/actions/runs/47595311556),
[#246](https://github.com/edithatogo/rcagent/actions/runs/47609393304),
[#247](https://github.com/edithatogo/rcagent/actions/runs/47609438334) and
[#249](https://github.com/edithatogo/rcagent/actions/runs/47609987158)
passed all four platform jobs, combined coverage and aggregate checks.
Privacy passed. Patch coverage was 98.95%, 98.90% and 93.93% for #230,
#246 and #247 respectively; the evidence-only #245/#249 did not affect
patch coverage. This does not supply independent review or offline
security evidence. All remain draft; shared
[#180](https://github.com/edithatogo/repository-standards/issues/180)
retains the runner/image/policy restoration.

## Implementation boundary

Introduce a separate typed `ctg-frozen-pdf-geometry-0.1-draft` receipt
and public `render_frozen_geometry_page` entry point. It admits only the
exact 1,714-byte authored four-page landmark PDF, before native import.
Supported choices are page 0–3, four additional clockwise rotations,
three scales (1, 1.25 and 2) and the two tested crop profiles. The
16,384-byte PDF cap, fixed source geometry and 1 MB PNG cap remain
bounded. The typed plan distinguishes intrinsic and additional rotation,
media/crop boxes, top-left pixel-edge affine, rounded raster dimensions
and post-rotation rounded crop. Reject boolean/noninteger page indices
and rotations, unsupported scale/crop, mutable/nonbyte source and page
inputs, changed source, wrong page/setting output and modified receipts.

Reuse the existing observed runtime identity check and checked native-call
boundary. Verify page count, actual media/crop/bounding boxes, intrinsic
rotation, output mode and dimensions. Retain the exact 96 expected PNG
hashes from the archived receipt, whose file digest is in every new
receipt. No arbitrary caller-supplied allowlist. The profile records
exact encoded page identity, not a new independent RGB measurement.
The source-bound binding replay does not authenticate native execution.
Negative results expose no page or waveform. Close acquired resources
on each tested failure path. The existing two-PDF single-page profile
continues to reject this new geometry PDF. No calibration or lineage
contract is broadened: these are colour-landmark pages, not CTG strips.
Clinical interpretation and timeline admission remain disabled/blocked.

## Evidence

Recovered the previous geometry archive and verified all ten manifest
entries. The original parent renderer was reconstructed in a local
namespace checkout with exact Git blob
`bd51aa709a4bc9b942c3b44a4b1ab797e9334ff2`. Test-first collection
failed with the absent modules. Final focused command:

```sh
python -m pytest -q tests/test_ctg_pdf_geometry.py \
  --cov=adapters.ctg_evidence.pdf_geometry \
  --cov=adapters.ctg_evidence.pdf_raster --cov-branch --cov-report=term-missing
```

36 passed. The new geometry module has 127/127 executable statements
and 24/24 branch directions covered (100%). All 42 executable statements
in the appended native renderer functions were covered. The whole
existing renderer measured 53% under this geometry-only run; this is
not an aggregate regression or full-matrix coverage result. Tests use
native-interface doubles to exercise admission, failure and resource
handling, not to attest a native runtime.

Separately, in the existing Linux x86_64 Python 3.13.5 environment, with
pypdfium2 5.8.0, PDFium 149.0.7825.0 and Pillow 12.3.0, the exact two
installed RECORD identities and all 213 hashed payload entries matched
the observed profile on each real render. Execute the
[replay script](../../evaluation/results/ctg-pdf-geometry-typed-20261206/replay.py)
from the repository root with `PYTHONPATH=.`, passing the recovered
`outputs/geometry-receipt.json` as `--reference` and an output path.
All 96 actual render/binding combinations passed; each affine, dimension
and encoded-page hash matched the archived attempt exactly. The full
162,836-byte typed receipts file SHA-256 is
`ac2d2cc78baa0590df62d5ad453a98bcee28b7df474bf51e1e664ae453b6a300`.
Four actual previous single-page render/binding combinations also
reproduced their earlier logical receipt fingerprints exactly.

Exact local source/test Git blobs:
- `pdf_geometry.py`: `dccbb5fc8b30baa7fcdc9f74ffab876196f04780`.
- `pdf_raster.py`: `62b39e695007dfc49fee5660dbfaefe1c8b18208`.
- `test_ctg_pdf_geometry.py`: `155cc1078cfa870a91bee9e17b193550219fd2fe`.
- Native replay: `930edbb8a98ffe6cb443c3cd5a5b28d82a982f3a`.

The normal locked repository suite and pinned Ruff, ty and basedpyright
were unavailable locally. GitHub DNS also failed. Native pre-push scanner
and independent agent panel were not run. Publish via exact Git blob
checks only; fresh hosted validation remains required. The five small
synthetic PDF/PNG fixtures are binary and may add scanner coverage gaps.
No actual clinical records, model inference, native package installation,
lock change or policy/coverage gate change.

## Next gates

The observed runtime is not an authorised, rights/security-qualified
dependency lock or an isolated renderer. Do not admit arbitrary PDFs or
infer physical scale, clocks, fetal identity or clinical meaning from
these geometric observations. Qualify exact wheel/source rights and
native execution environment with Track 19 before expanding format or
resource claims; then synthetic calibration detection and rectification
can proceed separately. Preserve previous evidence and revert only this
dependent increment if required. No merge or release in this receipt.

## Hosted lint receiving correction — 6 December 2026

The [Quality matrix](https://github.com/edithatogo/rcagent/actions/runs/47627234643)
at `eb9e5b78e3752bade58c595bf45a4c4fb225ef9f` failed before tests on Ruff E741 (ambiguous
crop-box variable `l`) and eight RUF043 diagnostics (regex metacharacters
in ordinary strings in pytest match expressions). All four platform jobs
failed and combined coverage was skipped. Privacy, dependency review,
mutation, profiling, Mermaid, skill validation and the completed SAST
checks passed on that head only.

Rename `l` to `left` in the crop-box calculation and make the eight
anchored match expressions raw strings. This is a naming/lint correction,
not a geometry or admission change. In the recovered exact local source
checkout, 36 geometry tests passed before the change. Afterwards the same
36 cases passed in 0.29 seconds with 127/127 geometry statements and
24/24 branch directions covered. The exact 96 actual native renders
and binding replays reproduced the prior full typed receipt file
byte-for-byte, SHA-256
`ac2d2cc78baa0590df62d5ad453a98bcee28b7df474bf51e1e664ae453b6a300`.
Corrected local blobs: geometry `c9dfc70c0097c4d209dc1b3b7ac9fc4441504c02`,
tests `2900459e6daa123be7043c6ce52a021433f043de`.

Pinned local lint, strict typing, the full locked repository suite and
native pre-push scanner remain unavailable. Fresh hosted validation and
independent review are required; the original failed run remains recorded.
No gate, test case, runtime identity, fixture, receipt, clinical or
timeline-admission contract is changed. Shared offline security remains held.

### Formatter receiving correction — 6 December 2026

The [next Quality matrix](https://github.com/edithatogo/rcagent/actions/runs/47628822786)
at `0d04447b9aaafc5b55141f4703610048a8965baa` passed Ruff lint but failed
the formatting check before pytest on all four platforms. Apply the
formatter's exact printed multiline argument layout in the appended
geometry render function. No logic changes. The local corrected
`pdf_raster.py` Git blob `8a8058965af35088e034b08768982956ede0b76a`
passed all 36 focused tests (0.35 seconds); geometry module 100%
branch-enabled coverage. All 96 real render and binding replays again
reproduced the prior receipt file byte-for-byte. Combined coverage was
skipped in the failed hosted matrix; retain this result and require
fresh validation, including strict typing, on the new revision.
