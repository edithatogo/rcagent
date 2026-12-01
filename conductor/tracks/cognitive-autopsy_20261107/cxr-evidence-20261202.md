# CXR synthetic adapter implementation and verification

## Ownership and scope

The owner's 2 December 2026 request authorises a CXR evidence adapter, an ADR
before implementation, generated phantoms and strict local validation.
Track 12 retains scientific component ownership; Track 13 supplies engineering
assurance and Track 14 remains a future consumer. No clinical model is qualified.

Base: `eec2e8c88e421b1845e16a10e9fc1b66c964a176` on `master`.
ADR-first commit: `e7e1ead` (`docs: record CXR evidence adapter decision before implementation`).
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
disclosure. These require explicit retained regressions before acceptance.
Earlier test failures from an overly narrow DICOM transform schema and absent
account chronology observations were repaired without weakening rejection rules.

## Validation state

Integrated validation is pending on the final repaired implementation. Required
commands are `uv run python -m tools.validate_repository` and
`uv run python -m tools.full_validation` after locked dependency synchronisation.
Focused receipts do not establish repository-wide acceptance.

## Remaining scope and rollback

Real-image admission, privacy approval, model/task-head qualification, target-device
measurement, enforced model-process egress, clinical validation and deployment
remain unperformed. RAD-DINO is a future backbone candidate with missing task
heads; CheXagent-8b exact-weight rights remain unresolved. No model weights were
downloaded and no real inference was run.

Revert this adapter and its corresponding dependency, test, documentation and
quality-scope changes to roll back the increment. No public push, PR, merge,
release or external message is part of this local implementation receipt.
