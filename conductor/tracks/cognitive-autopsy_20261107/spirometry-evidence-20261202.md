# Spirometry evidence adapter delivery

## Outcome and scope

Owner-requested synthetic engineering extension, 2 December 2026
(Australia/Brisbane). The optional adapter is implemented and its 287 focused
tests pass. The requested repository governance command passes. Adapter `0.1.1`
passed the complete hosted Quality matrix and 91.75% patch coverage on
`16bb5717d34d4ebe9bf686130cf7bc1631001bd1`. Exact results for this correction and
the earlier `1af29c9`/`3c9eb72` snapshots are retained below. The requested
full validation command remains unsuccessful
in this local execution environment:
all 52 failing tests reproduce on the untouched base, with Unix-socket creation
denied. These failures are retained; no test, security or coverage gate is waived.
The coverage follow-up adds 42 receipt-integrity tests; the review correction
adds another 18 spacing/precision cases. Final checks
are assessed on the exact head of [draft PR 231](https://github.com/edithatogo/rcagent/pull/231),
including the separate changed-line coverage check.

This receipt records engineering evidence, not clinical qualification or closure
of Track 12, 13 or 14. See the [ADR](../../../docs/adr/spirometry-adapter.md),
[context pack](../../context-packs/spirometry-evidence.md),
[adapter guide](../../../adapters/spirometry_evidence/README.md) and
[machine-readable evidence](./spirometry-evidence-20261202.json).

## Source identity and ADR-first history

The base is `eec2e8c88e421b1845e16a10e9fc1b66c964a176` on `master`.
The ADR was written and committed before production implementation. The
authenticated GitHub connector published the same Git trees; its commit
identities differ from the local authoring commits because commit metadata
differs. Both identities are retained rather than substituting one for the other.

| Checkpoint | Local reviewed commit | Published commit | Identical tree |
|---|---|---|---|
| ADR first | `687c0e9b29637b541a96a48c8a617a0d97a76e0b` | `713a0117cf8b4d94c9ce6fcde64b1c56b9d297cd` | `676f510916ae1f6c3d642812b38de8b57f90622b` |
| Implementation | `fd7577fb33aef7886c9340d0cf0dc5037e58c2ad` | `e5c4559459ed8264b8a42d456b21cccfa76f687b` | `9bb6cdf005cd7461443af2c60c8cdb0cae73db7e` |

The published implementation directly follows the published ADR. The
[review branch](https://github.com/edithatogo/rcagent/tree/feat/spirometry-evidence-20261202)
contains these commits and the subsequent documentation receipt. A read-only
merge calculation against then-current `master`
`341b35780e42bfa109346b0164b3c643bc86b42b` had no conflicts. This is not a claim
that the later master changes were included in the local full-validation run.

## Delivered behaviour

Stage 1 reads actual PNG pixels, renders actual PDF pages and extracts visible
native PDF text or explicitly configured local OCR. Observed tick declarations
calibrate linear volume, flow and time axes. Pre/post identity, expiratory and
inspiratory branches, manoeuvre tables and session summaries remain distinct.
Duplicate physical trace aliases cannot manufacture repeatability. Source,
render, layout/OCR and analysis settings have separate identities. Printed
values and curve estimates remain separate when they disagree.

Stage 2 implements evidence-aware ATS/ERS technical checks and separate
FEV1 and FVC acceptability, usability and session grading. Missing evidence remains
unknown. Geometric cough-like reversal and abrupt-cutoff observations are
candidate artefacts; a scan does not establish their clinical cause. The
reference layer supplies deterministic LMS and LLN arithmetic for explicitly
supplied, rights- and applicability-tagged references. No GLI coefficient tables
or demographic reference selection are bundled. Restriction and mixed
impairment are not confirmed from spirometry alone.

`SpirometryEvidenceReceipt` separates extracted evidence, technical assessment,
reference patterns and optional model signals. Clinical interpretation remains
`not_performed`, clinical qualification remains `none`, and authorised review
is required. The model Protocol is an interface only: no weights, inference
runtime, checkpoint download, remote service or SpiroLLM execution is included.

Original fixtures generate normal, scooped/obstructive, poor-effort and
cough-like examples as PNG, native-text PDF and scanned PDF. The independent
oracle is not supplied to the extractor. The mandatory synthetic declaration
is a caller contract, not an identity detector or de-identification procedure.

## Executed validation

Environment: Linux x86-64, CPython 3.15.2, uv 0.13.9, locked development extras,
Pillow 13.0.0, pypdfium2 5.13.0. Hosted CI separately pins uv 0.13.8. Local
Tesseract 5.5.0 and English trained data were available, so the focused real-OCR
tests executed without skips. Exact tool and source digests are in the JSON
evidence record.

| Command or verification | Observed result |
|---|---|
| `uv run python -m tools.validate_repository` | Exit 0; repository governance validation passed |
| Initial seven adapter test modules, independent reviewer | 227 passed, zero skips, exit 0, 4.40 seconds |
| All eight adapter test modules after the coverage follow-up, independent reviewer | 269 passed, zero skips, exit 0, 5.01 seconds |
| Ruff correctness and format, ty, strict basedpyright | Passed; 230 files formatted; zero typing errors, warnings or notes |
| Empty typing-baseline ratchet, Bandit, Vulture, repository contracts | Passed; pre-existing Bandit comment warnings were retained |
| Deterministic regression benchmark | All seven cases passed |
| `uv run python -m tools.full_validation` | Exit 1; 4,115 passed, 52 failed, 11 skipped; 4,178 collected; 84.34 seconds |
| Full-run branch-enabled coverage | 93.80%; the unchanged 90% floor passed |
| Untouched-base reproduction of the four failing modules | 89 passed, the identical 52 failed; 141 tests; 2.13 seconds |
| `uv build --wheel` and isolated wheel installation | Passed; correct `adapters.spirometry_evidence` namespace and optional dependencies |
| Installed CLI outside the source checkout | Wrote and validated a synthetic PDF receipt; exit 0 |
| `git diff --check` | Passed |

All pre-pytest stages of local full validation passed. The 11 full-suite skips
are existing conditional tests; all 287 adapter tests ran in the latest focused check.
The isolated wheel's base import works without Pillow. Installing its
`spirometry` extra installs the two pinned optional dependencies, after which
the installed CLI reads a generated PDF and its layout from a directory outside
the checkout. Its output receipt SHA-256 is
`e93ef02ab1900c8e1fc4a8808a0c93b92745477d1f70e2f39b2244db29d2781a`.

### Full-gate failure reconciliation

The independent reviewer compared complete failing node IDs, preserving spaces
inside parameter values, and verified that both sets are identical:

| Existing module | Full run failures | Base reproduction failures |
|---|---:|---:|
| `test_prospective_primary_session.py` | 9 | 9 |
| `test_prospective_server_session.py` | 17 | 17 |
| `test_prospective_study_controller.py` | 1 | 1 |
| `test_unix_http_capture.py` | 25 | 25 |
| Total | 52 | 52 |

Representative traces fail at `socket.socket(AF_UNIX, SOCK_STREAM)` with
`PermissionError: [Errno 1] Operation not permitted`, before bind/listen. The
higher-level synthetic session failures are consistent with their workers
being unable to create those sockets. The baseline checkout was clean at the
recorded base SHA; imports resolved to that checkout even when using the same
Python interpreter. The four test files and corresponding implementation files
have no changes between the base and reviewed implementation.

This was a targeted baseline reproduction, not a full baseline repository run.
The result establishes the same failure set on unmodified code; it neither
proves every causal detail nor changes the full gate to a pass. No environment
restriction was bypassed. Full socket/process tests remain enabled for supported
CI runners. Hosted results were obtained after the local failure reconciliation
and are recorded separately below.

### Hosted matrix and coverage follow-up

[Quality run 46748488937](https://github.com/edithatogo/rcagent/actions/runs/46748488937)
passed all nine jobs on exact head
`1af29c9d802a5321f5f9d12802c40d3534a63f75`, with base
`341b35780e42bfa109346b0164b3c643bc86b42b`. It completed on 2 December 2026
at 07:31:42 AEST. The later base contains additional tests, so its counts differ
from the initial local run.

| Hosted environment | Pytest result | Branch-enabled coverage |
|---|---:|---:|
| Linux, Python 3.15.2 | 4,346 passed, 1 skipped | 94.64% |
| Linux, Python 3.11 | 4,346 passed, 1 skipped | 94.64% |
| macOS, Python 3.15.2 | 4,346 passed, 1 skipped | 94.65% |
| Windows, Python 3.15.2 | 4,085 passed, 262 skipped | 90% as printed; existing per-platform deferral |

The combined gate verified all four branch databases, reported 95% rounded
coverage and passed the unchanged 90% floor. Mutation killed all 24 mutants;
the profiling gate completed its 300 synthetic round-trips. The stable Ubuntu
aggregate, strict typing and prose jobs passed. The Linux/macOS skip is the
optional local Tesseract test; actual OCR was exercised without skips locally.
Windows retained its existing platform-dependent skips and supplied coverage
to the required union gate.

The separate Codecov patch check on that head reported 88.67% against a 90%
target. It prompted 42 additional tests of meaningful receipt-integrity
boundaries, not a threshold or exclusion change. The focused schema measurement
then covered 228/230 statements and 98/100 branches: 98.79% combined coverage.
The remaining guards are redundant with earlier rejection checks; tests do not
bypass those checks to manufacture hits.

Independent review found no blocking issue in the new tests, and all 269 adapter
tests passed. That coverage-only follow-up left production Python unchanged.
The new test module digest is
`378c066e8aa3fec9339cbd8188d018fd4d49b1a7bf4d8bc1bbfef216c7432e38`;
the complete 21-file follow-up manifest digest is
`7ae051326dba45b589bfd7a933039c940fc13f688c5a90f3f7b9a9d9db1b46d2`.
The JSON record retains both snapshots. This receipt binds that follow-up's
files; the PR's exact-head checks supply its hosted outcome. A green earlier
matrix is not substituted for the follow-up's patch or matrix results.

### Completed coverage follow-up: `3c9eb72`

The follow-up manifest above is now explicitly bound to published commit
`3c9eb72b88d0580359fec3bf51e0101330918d29`.
[Quality run 46752375386](https://github.com/edithatogo/rcagent/actions/runs/46752375386)
completed successfully at 07:52:02 AEST on 2 December 2026. All nine jobs passed.
Linux/Python 3.15.2 and 3.11 each passed 4,388 tests with one optional OCR skip
and 94.86% coverage. macOS passed 4,388 with one skip and 94.87%; Windows passed
4,127 with 262 existing platform-dependent skips and 90% as printed. The union
validated all four databases, printed 95% and passed its 90% floor. Mutation
killed all 24 mutants and the profile completed all 300 round-trips.

The separate Codecov patch check passed at 91.26% against its 90% target.
These are results for `3c9eb72`, not for the later production correction below.

### PR review correction: adapter `0.1.1`

PR review identified a real boundary mismatch: extraction accepted
`FEV1:3.5L`, but downstream whitespace splitting crashed. `FEV1 3.5L` instead
silently inflated rounding uncertainty from 0.05 L to 0.5 L. Both behaviours
were reproduced before the fix. `PrintedValue.rounding_uncertainty` now uses
the extraction grammar and its shared conversion factors. Numeric grammar,
physical bounds and serialized printed-value fields are unchanged. The adapter
version distinguishes corrected execution receipts.

Eighteen new tests cover spacing, integer/decimal precision, trailing zeroes,
volume/flow/ratio units, discrepancy intervals and malformed source tokens.
Two complete PNG receipt tests use an explicitly scripted OCR port; these are
composition tests, not OCR-recognition claims. The existing real OCR test also
ran. Independent review passed all eight modules: **287 passed, zero skips,
5.21 seconds**, under Python 3.15.2. The corrected 21-file manifest is
`3310ce6c99743e2d05fffc1a288500c79e79d74bee3e51e3dcecd4d6e676ce28`.

The separate packaging finding was not reproduced under the supported contract.
`tools/__init__.py` exists, the wheel includes both `tools` and `adapters`, and
the JSON guard is a bundled standard-library-only helper. Independent wheel
inspection and isolated serialization passed. The rebuilt `0.1.1` adapter also
passed base import without Pillow, compact-row composition after installing
the extra, and installed CLI processing of an actual synthetic PDF outside the
checkout. Its receipt digest is
`164c0d198d051484a90e8179a09b0480e661474f2db4942e99c71229583117e5`.

The review branch incorporates verified master
`341b35780e42bfa109346b0164b3c643bc86b42b` without conflicts. Both PR review threads
were resolved with the recorded fix or supported-installation evidence.

### Final corrected payload validation: `16bb571`

[Quality run 46762654070](https://github.com/edithatogo/rcagent/actions/runs/46762654070)
passed all nine jobs on exact head
`16bb5717d34d4ebe9bf686130cf7bc1631001bd1`, completing at 08:52:15 AEST on
2 December 2026. GitHub's generated merge checkout `32c846a40121dce1125aebbd4878d9ab3888a660`
has the same tree as that head: `3be3e43f7b9c5b4850ff6b13dc2ffb2e96035305`.

| Corrected environment | Pytest result | Coverage with branches enabled |
|---|---:|---:|
| Linux, Python 3.15.2 | 4,406 passed, 1 skipped | 94.90% |
| Linux, Python 3.11 | 4,406 passed, 1 skipped | 94.90% |
| macOS, Python 3.15.2 | 4,406 passed, 1 skipped | 94.91% |
| Windows, Python 3.15.2 | 4,145 passed, 262 skipped | 90% as printed; existing deferral |

All four branch databases passed the required combined gate, which printed 95%
and enforced the 90% floor. The combined artifact `15547729570` has digest
`5720f3e66152d0dce9ce3d04014ada5237a6341abf78a6f3499c1a81b3f9cd0a`.
Mutation killed all 24 mutants; profiling completed 300 synthetic round-trips.
The separate patch check `143057639367` passed at **91.75%** against **90%**.

This receipt binds the corrected source/test payload at `16bb571` to manifest
`3310ce6c99743e2d05fffc1a288500c79e79d74bee3e51e3dcecd4d6e676ce28`.
Subsequent receipt-only commits do not change that payload. Their repository
checks still apply; an earlier run is not relabelled as testing a later head.
The complete PR-head status remains visible on PR 231.

### Remaining execution dependency

[Offline-security run 46762655106](https://github.com/edithatogo/rcagent/actions/runs/46762655106)
was queued without an assigned runner. Its
[pinned reusable workflow](https://github.com/edithatogo/repository-standards/blob/36362fa872e4ce747266a6e795fcefa3dd343f67/.github/workflows/reusable-ai-sec-pipeline.yml)
requires all four labels `self-hosted`, `linux`, `x64`, `ai-security-offline`,
Docker, a configured `SECURITY_IMAGE_DIGEST`, and the corresponding local offline
image. `enforce_ai: false` does not bypass runner allocation or preflight.

The next operational step belongs to the existing runner operator: make an
eligible, correctly configured runner available to the repository so the queued
job can execute. The observation does not establish whether a runner is offline,
busy, missing or ineligible. The integration could not read branch protection
(HTTP 403), so whether this check is merge-required is not claimed. No runner,
credential, workflow, threshold or gate was changed to bypass this dependency.

## Agent review and resolved defects

The panel used separate extraction/fixture and standards/reference contributors,
plus a reviewer who did not own production edits. Reviewer class: coding agents
with the inherited GPT-6 Astra Pro model; an exact serving revision was not
exposed. Instructions required primary scientific sources, synthetic inputs,
runtime boundary checks, meaningful adversarial tests and no gate weakening.
This is agent engineering review with correlated-error limitations, not
independent human or clinical review.

The final independent review examined local commit `fd7577f`, confirmed ADR-first
ancestry and the untouched skill core, and ran all 227 adapter tests. It reported
no remaining blocking defect in the reviewed synthetic scope. Its 20-file
manifest covers all adapter Python sources, all seven adapter test modules,
the fixture generator and ADR. The canonical manifest digest is
`dc782b1866767d6c9aac46bae05854356f81c7d69d325e9cca0c4124b3d6bf15`.

Review findings led to retained regressions for uncertain tangent time zero,
untimed early cutoff, actual image artefact detection, the fixture's independent
FEV1 clock, complete printed-row token retention, nested clinical-authority
guards, analysis-configuration digest integrity, complete phase/manoeuvre
coverage and duplicate physical attempts disguised by crop/tolerance changes.
The published implementation's tree matches that review exactly. The subsequent
42-case follow-up received a second independent review and focused run, as
recorded above.

## Governance and remaining qualification

`skills/rca-investigation`, `.basedpyright/baseline.json` and
`quality/typing-debt.json` have no diff from the base. The base dependency list
remains empty. Only the optional adapter, its tests/fixtures, documentation,
packaging and necessary quality-gate scope changed. Existing security baselines,
coverage floor and workflow definitions are preserved.

The implementation supports declared templates and invented examples. It does
not qualify arbitrary vendor layouts, monochrome overprinted curves, scanners,
real devices, paediatric populations or patient use. Lower quality results may
still be useful to a clinician; the conservative automatic A/B eligibility
policy is not a claim that all other results are clinically unusable. GLI
reference material, any model runner and real clinical operation each retain
their separately governed admission requirements. Rollback and follow-up
ownership are in the context pack; no merge or public release is part of this
delivery receipt.

Supporting evidence retains its own source digest, which may differ from the
report. Supplying it to the API is an explicit caller assertion of association
with the report and manoeuvre identifiers; hashing records that association but
does not prove its factual correctness or detect reuse with another report
using the same identifiers. The adapter guide now states that limitation.
