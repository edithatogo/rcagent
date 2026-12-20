# CAW13 implementation and receiving evidence

This PR implements exact, source-bound synthetic risk-framing preparation and supplied-output scoring. It is an implementation handoff for Track 12 / issue #116.

## Exact tested source

- Source commit: `c9c4944e808618b539457085d39500cff73a3fa9`.
- Production blob: `8f44693c3844186f32052db1f8d53f63dd8e9041`.
- Tests blob: `d058e5d818c5134771dfe58ec94a1fbf31688293`.
- Tests-first commit: `f4a2d320ed3ef1f030b36117d548ffd8320743c4`.
- Original base: `d67809c75f63098746b282b7cbc45c784ffc74ee`.

The final seeded run passed **36 tests in 2.56 seconds**, with **94.90445859872611% combined line-and-branch coverage**. Configured scoped basedpyright 1.40.2 analysed both files with **zero errors and zero warnings**. Ruff check/format, ty with the explicit tested Python environment, Bandit and Vulture passed. `validation-strict-20261220.json` retains commands, source digests, strict red/green diagnostics, final test output and the exact scope; `coverage-final.json` retains coverage. The original `validation.json` remains unchanged historical evidence.

Four genuine strict typing findings were fixed using the shared JSON TypeGuards and an explicitly typed observation list. No type rules, debt baselines, coverage floor or exclusions changed.

## Review

`reviews/panel.json` links the three original reviewer-authored roles and their exact-source typing addenda: acceptance, evidence integrity, and safety/privacy. No source-level finding remains. These are attributed agent reviews, not independent human or clinical validation.

## Behaviour observed by tests

The four encodings preserve the exact stipulated risk, population, horizon, denominator and uncertainty. Fraction arithmetic handles nonterminating percentages without rounding. The source must exactly match the admitted D3 evidence and frozen reference. Producer inputs exclude controller reference/family/source identity fields.

All four planned attempts and all six planned pairs remain visible. Consistently wrong responses can be invariant but receive no correctness credit. Missing and failed attempts retain their state and reduce useful coverage. One declared synthetic family receives no confidence interval.

These are software observations on authored synthetic fixtures. **No model was executed.** No clinical probability, treatment choice, framing effect or patient benefit is qualified.

## Receiving and scientific prerequisites

The local environment was sufficient for focused checks but was not a fully locked repository installation. The complete repository suite and full current-head hosted receiving gates are still outstanding. Local Gitleaks 8.30.1 subsequently returned exit 0 for the recorded PR #304 introduced-commit range through e526385d9e416055bebb41b78f93ffce74c27a59; a later documentation head requires its own receiving scan. The observed source-head Quality and Privacy jobs were pending; the bounded structured study was skipped. No workflow was manually rerun.

A genuine framing study still needs an admitted family-level corpus, frozen field-level rubric and contrast, a qualified model/runtime tuple, randomized isolated executions and complete observations. Choice optimality additionally needs explicit options and utilities. The arithmetic task does not supply those prerequisites.

## Related implementation PRs

- [#292](https://github.com/edithatogo/rcagent/pull/292): CAW09 support assessment and bound supplied-model probabilities.
- [#293](https://github.com/edithatogo/rcagent/pull/293): CAW20–22 concern/omission and verifier scoring, paired family analysis.
- [#300](https://github.com/edithatogo/rcagent/pull/300): exact MEDEC ingestion audit and candidate-dataset/HDC prerequisite record.
- [#302](https://github.com/edithatogo/rcagent/pull/302): CAW12 retrospective compartments, explicitly stacked on preserved #291.
- [#306](https://github.com/edithatogo/rcagent/pull/306): CAW16 trace projection and CAW18 reviewed-interface capability limits.

These branches are separate reviewable handoffs. This work did not merge, integrate or prune them. Protected PRs #289–291 and their frozen studies were not changed or re-executed.

## Consolidated Track 12 handoff

[track12-implementation-handoff.md](track12-implementation-handoff.md) and [track12-implementation-handoff.json](track12-implementation-handoff.json) record all twelve implementation/audit PRs, exact published/source/test identities, 337 distinct focused tests, the three-role review scope, actual complete-file observations and remaining scientific/receiving prerequisites. Seven implementation modules account for 270 tests; five audit scripts add 67 tests and 4 subtests. No aggregate full-repository pass is inferred.

Additional reviewable PRs are [#309](https://github.com/edithatogo/rcagent/pull/309) (CAW11 preparation-attempt ledger, explicitly stacked on preserved #291), [#310](https://github.com/edithatogo/rcagent/pull/310) (complete MedEinst components), [#311](https://github.com/edithatogo/rcagent/pull/311) (separate corrected MEDEC-MS training condition), and [#313](https://github.com/edithatogo/rcagent/pull/313) (public BioScope abstract-training structural audit).

The unchanged [FOLIO provenance receipt](folio-provenance-blocker.json) and sanitised [HDC prerequisite review](hdc-prerequisite-review.json) preserve exact intake blockers. The handoff explicitly records the unavailable executed initial-red evidence for CAW09; it does not substitute later repair failures for that missing history. All source-level panels retain the original reviewers' artifacts. Current-head hosted receiving and scientific admission remain separate.

The original [documentation consistency review](handoff-consistency-review.json) binds the historical v1 handoff, records two resolved CAW09 wording overclaims and preserves its initial artifact identity. The separate [v2 consistency review](handoff-v2-consistency-review.json) binds the revised handoff. Both are separate from the source acceptance panels.


## Version 2 additions

[#316](https://github.com/edithatogo/rcagent/pull/316), explicitly stacked on #306, supplies the bounded optional r4pm 0.7.1 native consumer and six synthetic controls: five eligible slots, four actual native calls, three successful alignments with costs 0/1/1, plus retained resource-limit, unresolved-order and unavailable-runtime outcomes. This qualifies one fixed synthetic profile, not uncertain conformance or clinical process modelling.

[#317](https://github.com/edithatogo/rcagent/pull/317) audits 1,004 records of the separately pinned CC-BY-SA-4.0 FOLIO author v0.0 training release. It preserves all labels/formulas/anomalies, including 1,004 absent conclusion formulas, and does not resolve the HF-mirror or corrected-v2 holds. No new collection/evaluation admission was enabled.

[scoped-secret-scan-validation.json](scoped-secret-scan-validation.json) records twelve local introduced-range scans: eleven exit 0, one #317 exit 1. [gitleaks-public-identifier-triage.json](gitleaks-public-identifier-triage.json) independently verifies the single flagged public source Git blob. The original flag, exit and receipt remain unchanged; no suppression or baseline was added.

[remaining-dataset-provenance-reassessment.json](remaining-dataset-provenance-reassessment.json) preserves the bounded NLI4CT/ProofWriter primary-source review and the disclosed ProofWriter transport scope error: two capped archive-prefix reads totaling 3,500,002 bytes before stopping. No complete archive was saved/decompressed, no records were parsed and no model ran. The handoff distinguishes unimplemented CAW14–15/CAW19 design work from actual access or empirical prerequisites.
