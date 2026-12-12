# CXR synthetic adapter implementation and verification

## Continuation

This document retains the original local checkpoint. The
[hosted-validation and review follow-up](./cxr-hosted-20261202.md) records
[PR #232](https://github.com/edithatogo/rcagent/pull/232), supported-runner
results, the canonicalisation repair and the queued optional offline security scan.

## Ownership and scope

The owner's 2 December 2026 request authorises a CXR evidence adapter, an ADR
before implementation, generated phantoms and strict local validation.
Track 12 retains scientific component ownership; Track 13 supplies engineering
assurance and Track 14 remains a future consumer. No clinical model is qualified.

Base: `eec2e8c88e421b1845e16a10e9fc1b66c964a176` on `master`.
ADR-first commit: `e7e1ead476834bade08e718b9216eaf587c076d6` (`docs: record CXR evidence adapter decision before implementation`).
Tested implementation: `ee4419057566f0ae80e2a357220e62156fe3429d`.
Local branch: `feat/cxr-evidence-adapter-20261202`.

The [ADR](../../../docs/adr/cxr-evidence-adapter.md) records the primary-source
model/licence audit, existing-system fit, schema, privacy and rollback decisions.
The [adapter guide](../../../adapters/cxr_evidence/README.md) documents supported
formats, precise timestamps, source-bound assertions and the public API.

## Implemented contract

- Optional `CxrInferenceBackend`, with no configured real-model implementation.
- Strict synthetic image admission, source-to-raster identity and separate
  metadata versus burned-in-text construction assertions.
- Immutable `CxrEvidenceReceipt` version `0.1.0`, JSON Schema plus runtime
  semantic validation, deterministic finite canonical JSON and SHA-256.
- Separate NGT/ETT/CVC localisation and parenchymal/pleural research scores.
- Source-linked accounts, action/report/acquisition clocks, recipient and report
  revision handling; model outputs remain retrospective.
- Deterministic embedded-raster SVG boxes and heatmaps with visible review labels.
- Procedural PNG and unsigned/signed 16-bit DICOM phantoms; no patient inputs.
- Existing quality scopes expanded to the optional Python adapter; strict
  typing, empty debt baseline, 90% branch coverage and reviewed Bandit source
  identities are preserved. No workflow YAML or portable skill bytes change.

## Review protocol and observations

The primary coding agent integrated two non-overlapping implementation lanes:
image/fixture admission and quality/dependency scope. A separate agent wrote
receipt/overlay acceptance tests. The quality agent also performed an adversarial
read-only architecture/privacy review. These are agent reviews, not independent
human clinical validation. Shared instructions and model-family errors can be
correlated; the tests establish bounded software behaviour only.

The review reproduced source-constructor bypass, unknown-offset timestamp
promotion, lazy DICOM warning disclosure and backend-description exception
disclosure. All four were fixed, covered by regressions and independently
rechecked on the implementation source. Agent model revisions were not exposed.
Earlier test failures from an overly narrow DICOM transform schema and absent
account chronology observations were repaired without weakening rejection rules.

## Original local validation state

**The original local full-validation run was blocked by this environment's
Unix-socket restrictions.** The
[machine-readable verification receipt](./cxr-verification-20261202.json)
contains the exact implementation/source hashes, dependency versions, original
failure IDs, independent baseline comparison and installed-package results.

| Actual check | Result |
|---|---|
| Locked dependency synchronisation | Passed; only Pillow 13.0.0 and pydicom 3.0.2 are new locked packages; existing jsonschema 4.26.0 is also declared by the optional `cxr` extra |
| `uv run python -m tools.validate_repository` | Passed |
| CXR image, receipt, overlay and review-regression tests | 195 passed; 91.35% branch coverage for the adapter |
| Ruff check/format, ty, basedpyright and zero-debt policy | Passed; basedpyright reports 0 errors, warnings and notes |
| Bandit, Vulture, source gremlins and benchmark registry | Passed; existing Bandit annotation warnings remain visible |
| Deterministic benchmark suite | 7/7 passed |
| `uv run python -m tools.full_validation` | Exit 1: 4,083 passed, 53 failed, 11 skipped; 93.83% branch coverage, exceeding the unchanged 90% floor |
| Missing-history repair | Retrieved required historical commit `e6c1453d68b562829b99f40b925de6d287496601`; its previously failing focused test passed without a source change |
| Remaining 52 failures on unchanged original base | All 52 reproduced with exactly matching test IDs; 26 direct socket `EPERM` traces and 26 downstream session/controller failures |
| Fresh installed-wheel `[cxr]` environment | Passed import-origin, receipt, source-binding and exact committed-overlay replay checks under isolated Python; no NumPy, Torch or Transformers imports |

Tests ran on Linux/x86-64 with CPython 3.15.2 and uv 0.13.9. The CXR suite has
one visible upstream pydicom `ByteString` deprecation warning. No new skip,
baseline allowance, suppression, lower coverage floor or workflow change was
introduced. The complete gate is not represented as passing: the later focused
history repair and baseline comparison explain its failure without rewriting it.

Continuation review corrected the JSON receipt's interpreter field from the
system Python version to CPython 3.15.2, using the retained full-validation
pytest header, benchmark runtime and baseline traces. The result counts and
source identities are unchanged; the correction is recorded in the receipt.

The independently built wheel came from the exact implementation commit; SHA-256
`888a6ba1853fcfca06df66103102b2f71ef415829537f891f139d847eb099167`.
Its ten adapter members, including the schema, match the committed source.
Only the optional `cxr` extra was installed in its fresh environment. The
[example exports](../../../docs/examples/cxr-evidence/README.md) contain fixed
synthetic signals, not model inference. The PNG preview was rendered through
Inkscape 1.4 and visually inspected; the self-contained SVG is the canonical
adapter export.

The original integration unblock required a supported authorised runner permitting
`AF_UNIX` sockets and containing the historical Git object, followed by the
existing hosted matrix/review gates. The reproduced baseline failures did not
indicate a source repair. Subsequent cross-platform results and a separately
identified canonicalisation repair are recorded in the continuation above.

## Remaining scope and rollback

Real-image admission, privacy approval, model/task-head qualification, target-device
measurement, enforced model-process egress, clinical validation and deployment
remain unperformed. RAD-DINO is a future backbone candidate with missing task
heads; CheXagent-8b exact-weight rights remain unresolved. No model weights were
downloaded and no real inference was run.

Revert this adapter and its corresponding dependency, test, documentation and
quality-scope changes to roll back the increment. This original local checkpoint
predates publication; later branch/PR state is recorded in the continuation.
