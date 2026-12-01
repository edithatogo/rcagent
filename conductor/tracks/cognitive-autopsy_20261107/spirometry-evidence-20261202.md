# Spirometry evidence adapter delivery

## Outcome and scope

Owner-requested synthetic engineering extension, 2 December 2026
(Australia/Brisbane). The optional adapter is implemented and its 269 focused
tests pass. The requested repository governance command passes. The complete
hosted Quality matrix passed on review head `1af29c9`; its exact results are
recorded below. The requested full validation command remains unsuccessful
in this local execution environment:
all 52 failing tests reproduce on the untouched base, with Unix-socket creation
denied. These failures are retained; no test, security or coverage gate is waived.
The subsequent coverage follow-up adds 42 receipt-integrity tests. Final checks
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
are existing conditional tests; all 269 adapter tests ran in the latest focused check.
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
tests passed. Production Python is unchanged from the initial reviewed tree.
The new test module digest is
`378c066e8aa3fec9339cbd8188d018fd4d49b1a7bf4d8bc1bbfef216c7432e38`;
the complete 21-file follow-up manifest digest is
`7ae051326dba45b589bfd7a933039c940fc13f688c5a90f3f7b9a9d9db1b46d2`.
The JSON record retains both snapshots. This receipt binds that follow-up's
files; the PR's exact-head checks supply its hosted outcome. A green earlier
matrix is not substituted for the follow-up's patch or matrix results.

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
