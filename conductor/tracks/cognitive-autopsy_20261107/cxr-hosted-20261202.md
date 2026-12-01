# CXR hosted validation and review follow-up

## Scope and current state

The owner's instruction to proceed continues the CXR software and verification
work. [PR #232](https://github.com/edithatogo/rcagent/pull/232) contains the
optional synthetic adapter and the ADR-first history, integrated with `master`
at `341b35780e42bfa109346b0164b3c643bc86b42b`. This lane does not merge the owner's
protected branch or receive the separate CTG and spirometry drafts.

**Both the initial and repaired-source hosted Quality runs passed. Owner
integration remains pending; optional Offline AI security remains queued.**
The [machine-readable continuation receipt](./cxr-hosted-20261202.json) binds
commits, file hashes, run URLs, observed logs, review results and the resume step.
The [original local receipt](./cxr-verification-20261202.json) retains the
failed local run and exact original-base comparison; those results are not
rewritten as passes.

## Supported-runner evidence

The initial remote head `f217c25deadb7913cbc63c01cbb48851bc0c3692` passed
[Quality run 46760562906](https://github.com/edithatogo/rcagent/actions/runs/46760562906).
The workflow tested integration commit `b028cb854265cda81d84d3fd7e5a2bfec0d0cbcf`
against the master revision above, with full Git history and the unchanged
socket tests enabled.

| Initial hosted check | Observed result |
|---|---|
| Linux / CPython 3.15.2 | 4,316 passed; 94.79% branch coverage |
| Linux / CPython 3.11.18 | 4,316 passed; 94.79% branch coverage |
| macOS / CPython 3.15.2 | 4,316 passed; 94.81% branch coverage |
| Windows / CPython 3.15.2 | 4,055 passed; 261 existing platform skips; combined-floor policy retained |
| Combined coverage | All four artifacts validated; unchanged 90% floor passed |
| Mutation | 24/24 real kills; no excluded verdicts |
| Profiling | 300 synthetic validation/provenance iterations and actual measurements verified |
| Required Quality aggregate | Passed |

All four matrix jobs reported zero basedpyright diagnostics and successful
repository validation. The original local socket restriction did not recur on
the supported Linux/macOS runners. Python 3.15 retains the visible upstream
pydicom `ByteString` deprecation warning. These observations establish bounded
software behaviour, without qualifying a model or clinical workflow.

## Review repair and its validation

Automated PR review identified an actual valid-input rejection: a receipt with
both `limited_quality` and `unknown_quality` reasons failed rehydration when
those reasons were supplied in the reverse order. The original integrity checks
used the unsorted local list after writing a sorted copy into the document.
A regression reproduced that failure before the repair.

Local commit `74fc7ae2bef9451199b9666c8a61af89111bbe27`, published as
`a93f4fe3666ec23433ed9217d8b92e319f34e39f` with the identical tree, binds the sorted
list before every status check. Five new regressions verify stable bytes and
hashes, detached caller data, no inference during quality abstention, and
continued rejection of missing or incorrect reason sets. The numeric guard now
performs `isinstance` narrowing before the exact built-in type check; booleans
and numeric subclasses remain excluded.

The repaired CXR suite passes **200 tests with 91.51% branch coverage**. Ruff,
formatting, ty and strict basedpyright pass, with zero typing diagnostics. An
independent agent reran the five new regressions and checked nine invalid and
four valid numeric boundary values. Sorting preserves all entries; schema
uniqueness and exact expected-reason checks still reject invalid input.

The initial hosted success predates this source change. Its own
[Quality run 46761931309](https://github.com/edithatogo/rcagent/actions/runs/46761931309)
also passed, testing integration commit
`24ca2182b5a916d3c33f4cfc8b68e36290d35395` against the same master revision.

| Repaired-source check | Observed result |
|---|---|
| Linux / CPython 3.15.2 | 4,321 passed; 94.80% branch coverage |
| Linux / CPython 3.11.18 | 4,321 passed; 94.80% branch coverage |
| macOS / CPython 3.15.2 | 4,321 passed; 94.82% branch coverage |
| Windows / CPython 3.15.2 | 4,060 passed; 261 existing platform skips |
| Combined coverage | All four artifacts validated; unchanged 90% floor passed |
| Mutation / profiling / required aggregate | Passed; 24/24 kills and 300 profile iterations |

All four matrix jobs again reported zero strict-typing diagnostics and successful
repository validation. Current PR checks remain authoritative for the subsequent
test-and-documentation commit; this receipt does not pre-claim that later result.

## Changed-code coverage follow-up

The separate Codecov patch check on `a93f4fe` failed at **87.47%**, against its
unchanged 90% target, despite the native full-repository coverage gate passing.
Its public result reported 740 fully hit lines, 57 missed lines and 49 partial
lines. Native coverage gives partial branch credit; Codecov's patch percentage
distinguishes those lines from fully exercised branches. The downloaded Linux
coverage artifact's digest matched the workflow artifact digest.

Two separate agents added 72 public-API adversarial cases: 26 for malformed PNG
or DICOM envelopes and source/rendering binding, and 46 for contradictory saved
receipts, resource limits and UTC overflow. They exercise the real decoders and
validators, without production monkeypatching or private guard calls. The
injected synthetic backend supplies fixed invented signals.
No new production defect was found, and no production or coverage configuration
changed.

The complete local CXR suite now passes **272 tests with 95.84% branch-enabled
coverage**. It exercises 799 adapter lines fully, leaving 29 missed and 23
partially exercised lines: 93.89% fully hit adapter lines. This local calculation
does not pre-claim the hosted Codecov patch result. Whole-scope Ruff, formatting,
ty, strict basedpyright and repository validation pass; typing diagnostics remain
zero. The final published test-and-documentation head must run the full hosted
checks, and its observed result belongs in the PR record.

## Image review disposition

The PNG signature comment did not reproduce a public admission bypass. Both
`admit_image` and ordinary construction/revalidation pass through the signature
check in `_decode_source`; corrupted-prefix probes were rejected as unsupported
image format. The private envelope helper assumes that dispatcher precondition,
and Pillow also checks the format during decoding.

The DICOM performance comment was assessed with one generated near-limit frame:
4096 by 4095 pixels, unsigned 16-bit `MONOCHROME2`, with an explicit `LINEAR`
window and constant invented pixel values. On the observed Linux/x86-64,
CPython 3.15.2 environment, admission took **7.9356 seconds**, including constructor
re-decoding, and one later `CxrImage.validate` took **4.0178 seconds**. The input
was 33,546,836 bytes; source and raster hashes, the recipe and operation scope
are retained in the JSON receipt.

This single workload has no variance, peak-memory or device-generalised
measurement. It demonstrates CPU cost rather than a breached latency budget;
no such budget is qualified. A Pillow lookup-table renderer would need separate
signed-value, rounding, overflow and memory parity checks. The tested renderer
is retained, and the adapter guide discloses repeated decode cost.

## Provenance and independent review

The connected GitHub service recreated commits because local Git had no push
credential. Every remote tree exactly matched the corresponding local tree,
including the ADR-only first commit, implementation, original verification,
current-master merge, interpreter-metadata correction and review repair. The
JSON receipt records the implementation mapping; the PR description extends
it for this follow-up. Commit metadata differs; code and document content are
not silently substituted.

A continuation reviewer found that the original JSON receipt captured system
Python 3.12.16 instead of the actual uv interpreter. Retained benchmark and
pytest headers explicitly record Python 3.15.2. The correction preserves the
previous value and its rationale; counts and source identities are unchanged.

Separate agents reviewed the current-base overlap, CXR provenance/boundaries,
numeric/canonicalisation repair and image findings. These are agent reviews;
exact model revisions were not exposed, shared errors may be correlated, and
they do not replace human clinical, privacy, rights or organisational authority.

## Integration handoff and optional scan

The optional Offline AI security workflow awaits the existing runner labelled
`self-hosted`, `linux`, `x64`, `ai-security-offline`. Its queued state is not a
pass. The independently read active
[master ruleset](https://github.com/edithatogo/rcagent/rules/21834601) requires
`dependency-review`, `validate (ubuntu-latest)`, `validate (macos-latest)` and
`validate (windows-latest)`, with strict branch freshness. Offline AI security
is not a required context. The repository's
[retained distinction](../decision-models_20261116/dm01/decisions.md) likewise
requires its actual state to be recorded separately.

This lane neither reconfigures that runner nor changes a workflow, rule,
typing allowance, coverage floor or socket test. The legacy branch-protection
administration endpoint returned HTTP 403; its settings were not read. The
separate public ruleset above was read directly, and no bypass was used.

CTG [#230](https://github.com/edithatogo/rcagent/pull/230) and spirometry
[#231](https://github.com/edithatogo/rcagent/pull/231) remain separate drafts.
Their adapter files do not overlap. Owner receiving integration must preserve
the union of accepted package/dependency/scanner/coverage scopes and reconcile
the shared exact-argument tests. Retain CTG's explicit exact-parent coverage
restriction; do not broaden admission to all adapters. Additive Conductor
sections and each lane's original evidence must survive the merge.

The next step is to verify the final documentation head and prepare the PR for
owner integration review. Keep the optional offline workflow's actual state
visible; its queue does not become a passed scan or a new required merge check.
No merge, release, deployment, patient-image admission, model
download, inference, task-head calibration or clinical qualification has occurred.
The portable skill tree remains `3c648e47d5029114b18ea4a9e1c0ad01cb608f18`.
