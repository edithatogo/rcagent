# Observation chart receiving and SAGO reference structure

- Date: 2 December 2026 (Australia/Brisbane).
- Parent authority: [approved integration continuation](./20261202-obs-chart-integration.md).
- Engineering decision: [reference-layout ADR](../../docs/adr/obs-chart-reference-qualification.md).
- Tracks 12/13/14 retain their scientific, assurance and application ownership;
  none of their parent acceptance gates is closed by this increment.

## Approved adapter received

The owner approved the recommended integration of the experimental synthetic
adapter and continuation of official-form qualification. PR
[#234](https://github.com/edithatogo/rcagent/pull/234) merged normally at
00:16:12 UTC on 2 December 2026 (10:16:12 Australia/Brisbane), receiving commit
`e7457040a0ad3bc63e7ee6fd16c07ceb856ad024`. Its ordered parents are base
`5689d64c5d8db64c7cfdee149b6a7306ced35c2d` and source
`fef72d14911edc491b1566e27900fdf8f125103f`.

The received tree `14874adac0b73b98072acb1eba5e3b440b84a6f2` is identical to the
tree tested through PR merge `1996c11c3143fc456adde90df9252686cf3253b7`; both Git
objects and ordered parents were fetched and independently checked. The earlier
988341c/3b1a86 results remain historical and are not substituted for this run.

[Quality 46775893055](https://github.com/edithatogo/rcagent/actions/runs/46775893055)
passed all nine jobs on the refreshed PR source and tested merge:

| Gate | Observed result |
| --- | --- |
| Linux, Python 3.11 | 4,606 passed, 1 skipped; 95.10% branch coverage |
| Linux, Python 3.15.2 | 4,606 passed, 1 skipped; 95.10% branch coverage |
| macOS | 4,590 passed, 17 skipped; 94.48% branch coverage |
| Windows | 4,329 passed, 278 skipped; branch database retained |
| Combined coverage | All four databases accepted; 95% rounded; unchanged 90% floor passed |
| Release-boundary mutation | All 24 mutants killed; no exclusions or survivors |
| CPU/memory profile | 300 synthetic schema/provenance round trips, valid measured receipt |
| Required aggregate | Every strict validation, mutation, profile and coverage dependency succeeded |

The additional common skip is the incoming optional native-document producer
test: PDFium was not installed by the normal validation extra. All observation
OCR tests executed on both Linux members with Tesseract 5.5.0 and English data.
Privacy/secrets, Dependency Review, Agent Skill Conformance, Synthetic input
properties, Mermaid extensions and OpenGrep SAST also succeeded. Offline AI
remained queued with `enforce_ai: false`; no completed AI scan is claimed.

Automatic receiving checks are recorded separately from those PR checks. The
[master Conformance run](https://github.com/edithatogo/rcagent/actions/runs/46777396544)
succeeded after checking out `e7457040`, including receipt emission and its
contract tests. The [master Quality run](https://github.com/edithatogo/rcagent/actions/runs/46777396455)
also completed successfully with all nine jobs, including the four-platform
coverage and required aggregate. Receiving privacy/secrets, Mermaid, OpenGrep,
CodeQL and dependency-graph checks succeeded. Offline AI remained queued and
is not reported as an executed scan.

## Bounded SAGO continuation

The reference ADR was created and committed first as local
`8856ff92fcd9e33b083b9c35175926cc15413574`, then reconciled with the received
base before implementation publication. The new offline `inspect-reference`
command admits only the exact unmodified public CEC SAGO PDF, checks source
bytes before loading a renderer, measures its grid and checks printed anchors.
The existing synthetic `audit` and `demo` entry points retain their boundaries.

The actual [reference execution receipt](../../evaluation/results/obs-chart-reference-20261202/reference-layout.json)
and its [interpretation](../../evaluation/results/obs-chart-reference-20261202/README.md)
record 21/24 independent panel columns, eight coordinate-bound anchors and 34
horizontal guides on the pinned source and local runtime. They retain source,
configuration and implementation identities. No official PDF, raster or
modified artwork is copied into the repository or deliverable archives.

Typed layout records revalidate concrete nested values and fixed false clinical
input/extraction claims on export. Source, structure and capability errors stay
distinct. Native resources close on success and failure; this entry point
serialises its own PDFium use. It cannot coordinate unrelated PDFium callers,
so the separate CLI is the supported isolation boundary for such callers.

The optional `obs-chart-reference` extra adds pinned pypdfium2 5.13.0 and Pillow
13.0.0 beside the existing image dependencies. The reviewed lock diff adds only
those two packages and extra metadata; no locked package is removed or upgraded.
Core dependencies remain empty and `skills/rca-investigation` is unchanged.
The existing optional native-document test keeps its exact availability
condition; only its reason text is corrected because PDFium now has an optional
locked extra. Normal CI still does not install that extra.

## Review and verification

The final actual CLI returned zero on the pinned public reference and created
the receipt exclusively. Its SHA-256 is
`845dccd5e687e6ee993c9358d8b86d878b710f929a72ff532bf9f41e765d7bcc`.
Both implementation fingerprints were compared with the current module bytes.
The first successful development receipt remains separately identified because
receipt-validation hardening subsequently changed those source bytes.

The implementation agent's focused reference/CLI suite passed **106 tests**.
Root executed `uv run --no-sync python -m tools.validate_repository` and
`uv run --no-sync python -m tools.full_validation` in the locked Python 3.15.2
environment, including the optional reference extra. Governance, Ruff, ty,
basedpyright, Bandit, Vulture and all seven benchmarks passed; strict typing
reported zero errors, warnings and notes. Full pytest collected 4,713 cases:
**4,650 passed, 52 failed and 11 skipped** in 106.68 seconds, with **94.29%**
branch-measured coverage. The 52 failure IDs exactly match the retained receiving
baseline where this host denies Unix-domain socket creation. No new failure IDs
appeared. The added optional PDF runtime allowed the existing native-document
test to execute, accounting for one fewer skip than the earlier local run.

This local full run remains failed evidence. Its retained log SHA-256 is
`278840483c90b19a1df0e8f90436ee0bc32fdf988a0ebe570f4cac523d3fb845`.
No skip, test, typing allowance or gate was changed to conceal those failures.
An isolated Python 3.11.18 review environment used the same lock and NumPy 2.4.6
(rather than the primary environment's 2.5.4). Strict basedpyright across the
five new producer/model/fixture/test files reported zero diagnostics, and both
reference test modules passed all 106 cases without skips. File and lock hashes
were unchanged before and after. This specifically checks the NumPy-version
portability risk exposed in earlier adapter work. Follow-up hosted validation
remains a separate check; no terminal hosted result is claimed at this checkpoint.

An independent agent reviewed source admission, runtime cleanup, receipt
integrity, dependencies, source rights, CLI behaviour and scope claims, with
isolated numeric-boundary probes. The review found no remaining blocker after
four concrete repairs: implementation identity was added to exported receipts;
exporters bypass overridable validation methods; malformed runtime signatures
produce controlled capability errors; huge integers produce bounded validation
errors instead of uncaught overflow. Regressions retain each counterexample.
Its review-record SHA-256 is
`c47039b1da9a0ae4446af65da6bb0c09e139874f7b3112764ce838556b91705a`.
These are agent engineering reviews with shared model/context limitations,
not independent human or clinical validation.

### First hosted attempt and portability repair

The first follow-up source `57c62d3d7aa996a67b4c29d4f54c21062e97428a`, tested
through merge `b532606c2668e60b380a72a9900c805476e7d0d8`, exposed a Windows
static-check defect in [Quality 46780494039](https://github.com/edithatogo/rcagent/actions/runs/46780494039).
The `ty` gate rejected the FIFO test's direct `os.mkfifo` reference before pytest
ran. The pytest Windows marker controlled runtime admission but did not narrow
the API for static analysis. Root reproduced that diagnostic and the matching
Windows-target basedpyright failure locally.

A test-only explicit Windows branch now states the same existing FIFO exclusion
inside the function. The marker, Linux FIFO execution and rejection assertion
are retained. Windows-target ty and basedpyright pass, and the 106 focused tests
still execute and pass on Linux. Producer, receipt, lock, availability category
and repository gates are unchanged. The local full-run receipt above predates
this test-only repair; final hosted validation must check the new source. Keep
the failed attempt rather than replacing it with an earlier successful job.

## Source and capability gaps

Queensland Health's [D-WTS01 instruction](https://www.health.qld.gov.au/__data/assets/pdf_file/0024/735117/d-wts01.pdf),
v2.4, reviewed 12 December 2025, identifies adult tertiary/secondary SW150
v10.00–01/2025 in the page 11 reference section and points to QHEPS. Its 2024a
bibliography label is inconsistent with the stated 01/2025 imprint. The complete
inpatient master, matching response pages, source-specific rights and latest
revision status remain unverified. Keep the implemented v6/default120 profile
pinned and historical; do not substitute ambulance, HITH or teaching variants.

The [CEC copyright notice](https://cec.health.nsw.gov.au/about/copyright) does not
establish permission to distribute modified form fixtures. Original unbranded
grids support development while source artwork remains outside the repository.
The two SAGO panel clocks must not be joined by ordinal position; timezone and
clinical applicability remain unknown. BP marker discrimination, oxygen text,
altered calling criteria, handwriting/scans, temporal linkage and governed
clinical evaluation remain separate qualification work.

Neither an exact blank-reference match nor successful software checks establish
clinical readiness. Rollback is a reviewed revert of the optional reference
increment, preserving the received synthetic adapter and historical evidence.
