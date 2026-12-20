# CAW12 condition-preparation implementation context

- Date: 20 December 2026, Australia/Brisbane.
- Track: cognitive-autopsy_20261107; CAW11/CAW12, CE01/CE02.
- Issue: https://github.com/edithatogo/rcagent/issues/116.
- Base: `d67809c75f63098746b282b7cbc45c784ffc74ee`.
- Implementation branch: `codex/cognitive-autopsy-conditions-20261220`.
- State: implementation, focused local checks and three-role engineering review
  complete. No experiment executed; receiving agents own CI and integration.
- Reviewed implementation: `fa3fe8b3f18bdb56f1967636b30409f468fe93c1`.
- [Validation and handoff](../../../evaluation/results/cognitive-autopsy-conditions-20261220/README.md)
  retain the exact source, original holds, fixes and final role dispositions.
- Owner direction: continue implementing; other agents own merging and integration.

## Goal and fit-gap decision

Prepare an inspectable, complete six-cell synthetic availability/outcome ledger
using the public existing D2/D3 APIs. D3 already controls the actor/time boundary;
the current temporal-pair comparator is a different, frozen study. A new small
adapter supplies the missing factorial preparation without changing either.
The [contract](./caw12-condition-preparation-contract.md) defines exact inputs,
mechanical controls and claims. No additional runtime or evaluation framework
is required.

## Authoritative inputs and boundaries

Read Track 12 spec/work packages, `controlled-experiments.md`,
`evaluation-design.md`, root `AGENTS.md`/`CONSTRAINTS.md`, product guidelines and
the standing three-role agent review decision. Public test data is wholly
synthetic. Existing HDC permissions are not reopened; no real case is admitted.

Do not alter D0/D2/D3, frozen comparison/generation code, previous observations,
PR #289 execution authorisation, PR #290 concern tracing, shared plan/metadata,
workflows, dependencies, quality thresholds or scanner controls. Related PRs
may be received by other agents while this separate branch is implemented.

## Owned files and validation

Own only `tools/cognitive_autopsy_conditions.py`, its matching test module and
synthetic fixture, these two CAW12 documents, and new CAW12 validation/review
evidence. Keep source/fixture changes within this bounded context. Use the
existing pinned Python test/lint environment without installing dependencies.
The initial source/fixture/document budget is 256 KiB. Runtime admission permits
at most eight six-cell development families and a 2 MB canonical manifest;
JSON depth, string, container and total-node bounds apply before assembly.

Run focused pytest including D2/D3 boundary regressions; retain branch coverage,
Ruff formatting/lint, ty, strict basedpyright, Bandit and Vulture results.
Meaningful fault/property tests must discriminate source rebinding and leakage.
Hosted full-matrix acceptance is separate and belongs to receiving agents.

## Handoff and rollback

Retain exact source/fixture identities, actual local validation and all three
review roles with their limitations. Publish the isolated implementation for
the receiving agents; do not merge, adopt shared scanner revisions, monitor CI
queues, or authorise/retry the separate model experiment. Rollback removes only
the new adapter and its references; earlier studies remain intact.
