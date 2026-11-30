# Investigation representation bounded context

## Task, base and authority

Reconcile catalogue #162 and proposal issues #163–190 as Track 18, then select
ready implementation leaves sequentially. The user requested reconciliation
and implementation on 30 November 2026 in the supplied Australia/Brisbane date
context. This directory contains planning only; no implementation or hosted
acceptance is claimed.

Inspected master: `f118562b0945b7691cce8130daadbebc2a22acc2`. Recheck receiving
master, issue comments, exact PR heads and owned files before implementation;
the integration owner is reconciling the shared records through PR #143.

## Authoritative inputs and reading budget

Read [AGENTS.md](../../../AGENTS.md), [workflow](../../workflow.md),
[product boundaries](../../product-guidelines.md) and
[engineering constraints](../../../CONSTRAINTS.md), then this track's
[specification](./spec.md), [plan](./plan.md), [metadata](./metadata.json) and
[fit-gap](./fit-gap.md). For a leaf, load only its issue, incumbent PR, relevant
contract/source/template and focused tests. Keep a leaf context within roughly
12,000 words; inspect additional sources on demand rather than loading all
historical studies or all method guides.

## Ownership and exclusions

This planning lane owns only `conductor/tracks/investigation-representations_20261130/`.
Shared registry/roadmap registration belongs to the coordinator. Track 15
AcciMap #139/PR #141, Track 16 HEAPS #140/PR #154, Track 17 decision models
#207/PR #153, FAW11 PR #160, visual PRs #191/#201, inventory PR #192, signal
properties PR #199 and security PR #200 retain their existing files.

Track 13 R01 renderer/domain integrity takes portfolio priority before any new
method rendering. Planning and later independently qualified source-only
projection do not require an entire scientific or visual track to finish.

Exclude patient/staff/consumer data, private source documents, credentials,
model execution, external messages, releases, deployments, shared schema
rewrites and claims of native Mermaid or clinical qualification.

## Freshness, evidence and assumptions

The issue/PR inventory is a dated observation, not a lock on future ownership.
PR #192's inventory remains unmerged; PR #191 remains returned for source and
rendered-evidence repairs; PR #201 carries independent review evidence only.
Their exact inspected heads are in metadata. Current templates are illustrative
and admitted only within their existing recorded scope. External terminology,
taxonomy, syntax availability and policy applicability are not freshly verified
by this registration.

## Checks and handoff

For planning, parse metadata and each JSONL event; verify that #163–190 are
covered exactly once, that local Markdown targets exist, and that status text
does not claim runtime acceptance. Run `python -m tools.validate_repository`
against the integrated tree and `git diff --check` once shared registration is
ready. Record actual outcomes separately; the command list is not a pass claim.

For implementation, run the smallest discriminating synthetic checks, then the
applicable locked strict gate from CONSTRAINTS.md. Request agent review against
exact bytes, observe required hosted checks, and verify receiving-master state.
Do not use cancelled or unavailable security jobs as successful evidence.

Continue automatically through ready work; do not ask for routine approval.
The recommendation is to preserve incumbent lanes and develop only the small
remaining adapter gap. The safe default is to leave an affected leaf pending
with its exact missing evidence while another ready leaf proceeds. Revert this
directory for planning rollback; preserve prior sources and receipts.
