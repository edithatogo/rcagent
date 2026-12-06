# Mermaid creation skill and implementation audit

## Scope and source

This increment adapts the recovered `mermaid-diagram-synthesizer` repository
skill for rcagent and adds an executable audit of the existing twelve external
diagram types. The original bundle commit and SHA-256 values are recorded in
the [skill provenance](../../../skills/mermaid-diagram-synthesizer/references/provenance.md).
The [bounded context](skill-audit-context.md) records authority, ownership, fit,
exclusions and rollback.

The current source package at base `e7457040a0ad3bc63e7ee6fd16c07ceb856ad024`
matched the original receiving package/workflow bytes. All fourteen original
PRs #211–224 independently reported `merged: true` through
`b941289b0e9f291f16676f1cae2754565a513f6c` in the fresh GitHub readback.
Those are delivery observations, not a new execution of the old checks.

## Evidence chain

1. [Earlier implementation qualification](../../../packages/mermaid-investigation-diagrams/docs/qualification-results.md)
   preserves its original source and results.
2. [Standalone resource repair](../../../packages/mermaid-investigation-diagrams/docs/external-resource-repair-20261201.md)
   preserves the reproduced defect and bounded repair evidence.
3. [Final drawing-code receiving record](mermaid-receiving-20261201.md) and
   [PR #211](https://github.com/edithatogo/rcagent/pull/211) record final source
   `5c8a47f3dd7490549318c7235982cf47eba958fb`, 471 Node tests, 84 browser cases
   and the original receiving merge.
4. [Initial audit evidence](skill-audit-initial-evidence-20261202.json) preserves
   this increment's first execution and limitations, without relabelling old counts.
5. [Agent review rounds](skill-audit-review-20261202.json) retain the original
   negative findings, exact instructions and sources, and subsequent dispositions.

## Implementation and review

The skill has creation, audit, repair and delivery-reconciliation modes; the
external-diagram profile is explicit. Its original monorepo-only fuzz,
theme/look, grammar-error and bundle-budget gates remain separately described,
without claiming they have been executed by rcagent's different profile.

The initial clean local candidate `160d36413c092ae145011a897aa1660a59d863a8`
passed inventory, 499 Node tests, strict browser-host typing and 24 example
renders. The connector published the identical Git tree
`8baa15cd0117355986f00185ed4834c6880c5a23` as
`214f388d60380c9aaa43897160de537637cab3d8` in
[PR #238](https://github.com/edithatogo/rcagent/pull/238).
The initial hosted [Mermaid run](https://github.com/edithatogo/rcagent/actions/runs/46864836115)
passed 84 actual browser cases; its decoded job log was read back.

These passes did not override the review findings. The evidence reviewer
reproduced stale compiled-output attribution. The safety reviewer reproduced
writes through generated-output symlinks and detached processes surviving a
timeout. Root accepted these as blocking and assigned repairs with counterexample
regressions. Actual-auditor identity, installation-directory instructions and the
existing hosted-only browser boundary also received corrections. Original negative
results remain in the review record.

The hosted browser job invokes the audit's existing build, coverage, typing,
example and browser commands and uploads its report/logs with the existing
browser artifact. This exercises the audit on the actual hosted runtime while
preserving the underlying tests and thresholds. Source-only inventory, actual
execution, historical evidence and GitHub receiving remain distinct.

## Repaired candidate validation

The final local qualification candidate is
`3b192b8c76c56f41ead0cc75a8e4712c43dadef6`. Its clean, unchanged audited scope
has SHA-256 `0de36bdd0a2d01b0bca16b9a280d26d7ff7a8d0c2fe329590c065937267c3b72`.
The [local evidence](skill-audit-local-evidence-20261202.json) preserves both
repaired runs and the exact command/log identities.

| Local check | Observed result |
| --- | --- |
| Twelve-type inventory and actual auditor identity | Passed; 135 source files, running auditor matches target |
| Fresh build | Passed; 42 TypeScript sources and 84 emitted files, unchanged through execution |
| Node tests and package coverage | 517 passed, zero failed/skipped/cancelled/todo; 99.08% lines, 91.77% branches, 99.80% functions |
| Strict browser-host typing | Passed |
| Actual default/dark example rendering | 24 SVGs passed |
| Observed command cleanup and pipe drainage | Passed for every requested command; no remaining observed processes |
| Browser execution in the local run | Not requested; hosted-only harness retained |
| Skill-creator, project skill and repository validators | Passed |
| Acceptance, evidence-integrity and safety/privacy source reviews | All three passed; original findings and focused counterexample results retained |

The first repaired hosted attempt ran 84 browser cases successfully but the
overall audit rejected the 11,807,304-byte report under its former source-file
bound. The [failed attempt](skill-audit-hosted-attempt-20261202.json) remains
failed. The final repair gives only the exact generated browser-report path a
32 MiB limit; source files and other evidence keep their 8 MiB bound. Four new
synthetic reader regressions passed, and an independent reviewer validated,
retained and preserved the actual downloaded report byte-for-byte. That reader
check is not a new browser execution. Use PR #238's final receipt for the fresh
hosted audit and receiving evidence.

The same attempt's Agent Skill Conformance job passed the pinned official
validator and project profile but could not establish live upstream drift due
to HTTP 403 rate limiting. Its negative receipt is retained; no offline result
or weakened conformance rule substitutes for the live check.

The full local repository gate reached pytest after passing lint, formatting,
strict typing, security/dead-code checks, governance and regression benchmarks.
It ended with **4,543 passed, 12 skipped and 52 failed**; the failures show Unix
socket creation rejected with `PermissionError: [Errno 1] Operation not permitted`.
The failed local result is retained. Chromium provisioning was also denied by the
local network policy. Actual browser execution belongs to the existing hosted
Actions harness; no local CI variables were spoofed to bypass that boundary.

## Issue reconciliation and further diagrams

All **30 issues**, #139 and #162–190, received a uniquely marked dated section
linking type PR/head/receiving commits, or native-reuse/assurance PRs where no
specialist implementation is appropriate, plus PR #238. Each was fetched
immediately before its body-only update and read back afterwards. All 30 bodies
matched exactly; all original histories and issue states were preserved.
The [crosswalk](issue-pr-crosswalk-20261202.json) records the individual observations.
The canonical IR03–12 criteria remain open under their existing owners.

The [candidate assessment](additional-diagrams-20261202.md) prioritises action
traceability and events-and-conditions chronology, followed by barrier assurance,
explicit change analysis and HFMEA profiles. Structured safety arguments remain
a later candidate with source-access/conformance work open. This assessment
implements no additional engine and closes no method leaf.

## Receiving evidence

[PR #238](https://github.com/edithatogo/rcagent/pull/238) is the authoritative
native GitHub receiving record for this increment. Its final receipt must identify
the expected source head, applicable required checks and actual merge/ancestry.
Final Track 18 receipt-only updates preserve the audited package, skill and
Mermaid workflow bytes; the scoped digest above is the comparison boundary.
This static engineering receipt does not independently assert a merge, release,
personal-plugin installation, canonical acceptance or clinical qualification.
