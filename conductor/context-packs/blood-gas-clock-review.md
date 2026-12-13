# Bounded context: blood-gas clock review

- Purpose: implement the separately versioned synthetic clock-review envelope
  under the [ADR](../../docs/adr/blood-gas-clock-review.md), within Track 13
  FAW08–10 / FAW12 and Track 12 CAW02/04/08/10.
- Base: received `master` `937e721ea13be4d77ba112c282bc98548feec79d`, tree
  `e7e1f3cc94d1c8263da0c1611275be01186acb23`. [PR #267](https://github.com/edithatogo/rcagent/pull/267)
  records its normal merge, 22 successful PR checks and 19 successful executed
  postmerge checks. [Postmerge Quality](https://github.com/edithatogo/rcagent/actions/runs/49060764376)
  passed all nine jobs on attempt 1. Its queued, non-required Offline AI job is
  not a completed scan; repository-standards#180 remains separate.
- Authority: the user's continuing implementation instruction and existing
  explicit merge authority cover this reversible synthetic increment, agent
  review, routine rework, PR checks and normal merge. No new patient data,
  external model, paid resource, clinical authority or deployment is requested.
- Navigation: AGENTS.md, CONSTRAINTS.md, product guidelines, workflow, Track 13
  spec/plan/metadata, this context and the exact source/fixtures needed. Prefer
  20,000 context tokens per bounded lane; do not load unrelated tracks.
- Integration lane: root, on `feat/blood-gas-clock-review-20261213`, owns shared
  schemas, study runner/execution, Conductor reconciliation and merge. The
  independent input-authoring lane completed the controls and paired manifest
  before taking the CLI and study-test lane. A separate implementation lane
  owns the new clock-review module and its tests; a read-only reviewer checks
  the contracts and actual outputs. Other modality/PR owners are unchanged.
- Existing system boundary: the clinical record and laboratory system remain
  authoritative. Reuse `parse_lines`, existing receipt replay, the D2 clock
  interpreter, `clock_check`, canonical hashing and physical bundle verification.
- Compatibility: preserve all `blood-gas-1.0` definitions and semantics, the
  document contract, original OCR confidence and contexts, and every historical
  `thermal-development-v1` byte. Add `blood-gas-clock-review-1.0` definitions and
  explicit commands; original extraction remains the default.
- Profile: `iso-t-ascii-space-1.0`; remove U+0020 only when the complete resulting
  expression retains its literal `T`, fixed-width ASCII fields and punctuation.
  Never repair a label, glyph, sign, missing digit, unknown offset or note clock.
  Invalid calendar/offset values remain invalid through the reused interpreter.
- Observation: eight native retained cases have split month `0 1` and scores
  below 80. Their lexical candidates may resolve, but comparisons and timelines
  must remain withheld. Existing left-skew binding stays the only native binding.
- Inputs: new literal 43-case controlled fixtures and a 14-case paired retained
  replay manifest are committed before implementation/execution. These are
  post-observation development inputs, not independent accuracy qualification.
  No OCR is rerun and the blank case remains explicitly unavailable.
- Tests: controlled expectations, property/conservation checks, parent replay,
  spans and deletion traces, forged/rehashed outputs, resource limits, physical
  verification, CLI, legacy replay and installed-package use. Keep all original
  confidence, calibration, role, note-comparison and D3 gates.
- Validation: locked runtime, focused tests first, repository governance and
  full validation; preserve local socket-permission failures separately from
  current-head hosted results. Complete source review and exact receiving CI,
  then merge with the expected head and inspect actual postmerge workflows.
- Evidence: retain source/input/lock/runtime/output identities and every declared
  case. Separate original, reviewed, native, injected and unavailable outcomes.
  Record current CI and merge observations in the receiving PR rather than
  continually rewriting frozen study outputs.
- Rollback: remove only the new envelope, commands and study tooling; retain
  original receipts, frozen artifacts and this increment's historical evidence.
- Current state: implementation `72d14a0` and serialization correction `6ed0b00`
  each preceded their retained replay. Both runs match all 14 expectations;
  all 41 per-case outputs are identical and all 95 historical files unchanged.
  Independent source/output review and 537 focused tests pass. The full local
  gate passes static stages and 6,093 tests, with the same 52 existing socket
  permission failures and 11 skips. The [delivery record](../tracks/frontier-assurance_20261113/blood-gas-clock-review-20261213.md)
  binds evidence; [PR #268](https://github.com/edithatogo/rcagent/pull/268) owns
  actual final-head hosted checks, normal merge and observed postmerge status.
