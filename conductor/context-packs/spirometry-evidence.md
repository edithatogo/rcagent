# Spirometry evidence context pack

## Purpose and authority

The owner requested exploration and implementation on 2 December 2026
(Australia/Brisbane): a two-stage spirometry/flow-volume adapter, ADR first,
typed receipts, invented PDF/PNG fixtures and complete repository validation.
This bounded Track 12 component extension is authorised; Track 13 supplies
assurance and Track 14 remains a future consumer. Continue automatically through
implementation, agent review and necessary fixes. Do not ask for routine
approval. The recommendation and safe default are synthetic-only operation,
explicit unknown evidence and no automated clinician interpretation.

## Base and authoritative inputs

- Original implementation base `eec2e8c88e421b1845e16a10e9fc1b66c964a176`, verified `master` at that delivery.
- Branch `feat/spirometry-evidence-20261202` in an isolated checkout.
- `AGENTS.md`, `CONSTRAINTS.md`, `PRIVACY.md`, Conductor index/workflow,
  product guidelines, Track 12 specification/plan/metadata and bounded context.
- [ADR](../../docs/adr/spirometry-adapter.md), committed before implementation
  locally as `687c0e9`, published with the identical tree as `713a0117`;
  ATS/ERS 2019 and 2022, official GLI licensing and SpiroLLM
  author repository are its primary source anchors.

## Owned files and dependencies

The integration lane owns the receipt, pipeline, CLI, model port, docs,
dependency lock and narrowly expanded quality gates. During this continuation,
agent lanes review the integration and evidence without editing shared files.
The published extraction, fixtures and technical/reference checks are retained.
All changes are confined to
`adapters/spirometry_evidence`, its tests/fixtures and required documentation,
packaging/validation integration. Existing client adapters and portable skill
content are outside this scope.

Pillow 13.0.0 and pypdfium2 5.13.0 are optional runtime dependencies and normal
test dependencies. OCR requires an explicitly selected local backend; no model,
coefficient table, clinical dataset, remote API or new network path is admitted.

## Acceptance and exclusions

Use actual synthetic PNG/PDF input, independent oracle coordinates, calibrated
axes, phase/manoeuvre identities, finite typed boundaries, source/render/config
hashes and separate extracted/derived/reported values. Test meaningful positive
and adversarial behaviour, unknown evidence, metric-specific acceptability,
repeatability, supplied-reference arithmetic and model/clinician separation.

Run the owner's `uv run python -m tools.validate_repository` and
`uv run python -m tools.full_validation` after locked environment setup. Strict
typing has zero debt; the 90% branch floor and existing security baselines stay
unchanged. Agent review and synthetic software evidence are not clinical or
general vendor-layout qualification. Human clinical and organisational authority
remains external to the implementation.

## Rollback and handoff

Remove the optional adapter/extra and its bounded gate additions to roll back.
Historical D0–D5 evidence and existing release packages stay authoritative.
Record exact tests, any failures, support limits and remaining qualification in
the [bounded delivery receipt](../tracks/cognitive-autopsy_20261107/spirometry-evidence-20261202.md).
No model inference, real patient input or operational deployment is needed to
complete this engineering task. Context budget: this pack plus the ADR and
directly edited modules, rather than the full repository.

## Historical 2 December continuation

That continuation reconciled final `3c9eb72` hosted evidence, fixed the PR
review's compact-row precision defect in adapter `0.1.1`, and refreshed the
review branch from master `341b357`. It did not merge the PR into master or
alter the separate offline-security runner. Review dispositions, the corrected
287-test snapshot and remaining receiving conditions are in the delivery receipt.

## Current integration continuation — 13 December 2026

The owner's instruction to proceed covers the remaining conflict resolution,
validation, ordinary PR integration and receiving-branch verification. It
authorises this concrete continuation without another routine confirmation.
The independently verified receiving ref is
`a9a322a0938d5f2f84b132163681f1fb37efecaa`; PR #231's earlier base metadata
was stale. Reconcile the published spirometry head
`a984afc00d8d05ee30468b4108b08d605ce40bde` against that actual ref, preserving
the CXR, observation-chart and spirometry packages and every existing gate.

Adapter `0.1.2` and its 349-case source/test snapshot remain unchanged. The
[13 December integration receipt](../tracks/cognitive-autopsy_20261107/spirometry-integration-20261213.md)
records the current source identities, review, local validation and receiving
conditions. The PR's exact-head checks and merge metadata, followed by the
receiving commit's push checks, establish the eventual integration outcome.
The owner's existing squash auto-merge setting is retained; no protection,
workflow route or runner label is changed.

The existing [offline-security owner #180](https://github.com/edithatogo/repository-standards/issues/180)
remains responsible for isolated host/image qualification and actual execution.
A queued job is unexecuted, and source integration does not close that dependency
or qualify patient use, models, clinical interpretation or the parent study.
