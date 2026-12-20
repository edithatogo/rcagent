# Legacy evaluation reconciliation

- **Scope:** Historical evaluation programme into canonical Tracks 05, 12 and 20.
- **Issues:** #10 (received benchmark), #116 (science), #227 (comparison).
- **Base:** `d67809c75f63098746b282b7cbc45c784ffc74ee` (`master`).
- **Date:** 20 December 2026, Australia/Brisbane.
- **Freshness:** Recheck if inventoried sources, canonical contracts or competing PRs change.
- **Privacy:** Existing public repository evidence; publish provenance metadata and hashes only.
- **Context budget:** Named historical tracks, manifests, receipts and relevant canonical contracts.
- **Owned files:** New context, reconciliation report, `tools/legacy_evaluation.py`,
  its test module and `evaluation/results/legacy-evaluation-reconciliation-20261220/`.

## Objective and fit

Separate observed bytes, historical receipt assertions, plans, templates and
negative execution. Preserve the 225-slot design, all H0/H1 CSV rows, unmatched
identities, alternate harnesses and H8/H8P separation. Recommend dispositions
without archiving, merging or taking over another integration lane.

Track 05 already owns benchmark contracts and its registry is bound by retained
result hashes. Track 12 owns scientific protocols, source admission and
decision-time evidence; Track 20 owns frozen temporal references and complete
attempt scoring. Legacy CSV rows cannot supply missing source spans, rights,
recipient/cutoff bindings or independently authored reference labels.

The remaining project-specific gap is a bounded read-only CSV crosswalk and
inventory. Reuse the existing artifact reader. Add no runner, custody service,
scoring framework, dependency or execution authorization. This adapter can be
retired after the historical formats are preserved and their disposition is
received; canonical producers remain authoritative.

## Authority and dependencies

Read `AGENTS.md`, `CONSTRAINTS.md`, product guidelines and workflow, the named
historical tracks, Track 05's received completion, Track 12's current contracts
and Track 20's comparison specification. Approved decisions
`20260830-001-legacy-agent-review` and
`20260830-002-prospective-agent-study` govern agent review and preservation of
the consumed negative study.

Open PRs #289 (`9fa08e1`), #290 (`5cf6374`) and #291 (`083a7b0`) retain
their existing owners. Their frozen plans, model authorization and shared-track
files are outside this change.

## Acceptance and evidence

Require deterministic regeneration, complete planned denominators, explicit
unmatched records, current byte/hash availability separate from reported claims,
malformed/duplicate/path rejection, and no admission from file presence.
Verify original hashes, focused canonical regressions, strict lint/types and
a three-role agent panel. Reviewers disclose their initial audit contributions;
agent review cannot authenticate an unobserved historical run or qualify care.

## Execution and handoff

Direct Git cloning and the full locked dependency sync encountered TLS
verification failures. A local clone was pinned to connector-observed master;
certificate verification and permissions were unchanged. The workspace volume
was full. Temporary execution also encountered a full volume and environment
restarts. Task files were retained in orchestration state and rematerialised in
a task-owned directory. Record actual test results separately from these failures.

No new model comparison is justified by the missing historical provenance.
Publication of a separate PR is authorized. Receiving agents own formal
historical disposition, shared-track reconciliation, protected merging and
integration. Rollback removes only this additive PR.
