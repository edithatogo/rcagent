# Context Pack: Document Evidence Qualification

- Track: 19, `document-evidence_20261202`; issue [#226](https://github.com/edithatogo/rcagent/issues/226).
- Base: `eec2e8c88e421b1845e16a10e9fc1b66c964a176`; created 2 December 2026, Australia/Brisbane.
- Fresh until: a change to consumed evidence contracts, source pins or ownership.
- Current follow-up base: `341b35780e42bfa109346b0164b3c643bc86b42b`.
- Privacy: invented fixtures; public metadata and pinned public model artifacts
  for the separately frozen CPU experiment. No real or restricted corpus data.
- Context budget: AGENTS, CONSTRAINTS, this track, existing timeline study and
  directly consumed D0/D2/D3/D5/benchmark helpers; load no clinical records.
- Owned files: the track and context pack; `tools/document_grounding.py`,
  its focused test and optional invented fixture; `tools/native_document_probe.py`,
  its focused tests and `tests/fixtures/native-document`. Integration owns shared navigation.

## Objective and acceptance

Original document and page bytes, derived text and declared source-coordinate mappings; optional document-model qualification. Run discriminating synthetic tests, strict typing, repository contracts
and the complete required hosted checks. An independent agent panel reviews
correctness, evidence integrity and safety. No model or clinical qualification
follows from these checks.

## Dependencies and boundaries

Reuse [the timeline study](../research/cognitive-autopsy/timeline-study.md),
[Track 13](../tracks/frontier-assurance_20261113/index.md), existing D0/D2/D3/D5
source, and the archived benchmark/multimodal/runtime contracts. Consume only
accepted artifact-level interfaces. Do not edit canonical schemas, dependency
locks, policy mappings, CI or another delivery lane's code.

## Commands and handoff

Use the locked environment from CONSTRAINTS, focused pytest/Ruff/type checks,
`python -m tools.validate_repository`, then `python -m tools.full_validation`.
The first adapter is received through PR #228, merge
`08a8c2666fec85ad160daa01c1586afa8f38737e`. The
[receiving receipt](../reconciliation/20261202-document-timeline.md) binds exact
source/fixture identities, review and hosted checks. Continue only the later
ready work packages; actual dataset/model/device admission remains open. Revert
the adapter and registration independently of previous study receipts. The
[execution follow-up](../reconciliation/20261202-execution-followup.md) records
the later native-PDF and single-page 500M experiments. Their source, reference,
runtime and model artifacts have separate identities. Preserve original frozen
scripts/receipts; they are not a supported cross-platform model runner.

The execution increment received through PR #235, merge `745cae447512b3121cbe7c66b181d6f03ac19b75`.
Final source `5d5beaeb4d30a2db96350ac20dd4e71c84a7a081` passed its required hosted checks
and 95.71% Codecov patch coverage. The [execution receiving record](../reconciliation/20261202-execution-followup.md)
preserves the tested tree, intermediate failures and remaining scientific scope.
The received implementation worktrees and feature branch have been pruned.
