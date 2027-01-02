# Pedigree contract completion — 2 January 2027

## Scope and authority

The owner requested completion of the pedigree implementation with a contract
and corresponding contract tests. This is a follow-through on received CM01.5,
not a new diagram programme. The [1 January expansion and receiving record](./pedigree-expansion-20270101.md)
remains historical evidence for package 0.3.0. This patch makes the implementation
version 0.3.1; the canonical schema and contract version remain 0.3.0, with
versioned 0.1 and 0.2 input compatibility.

Initial baseline: `ce1c1f6e7f7c3ff3c26301bcce5c21041876d7a4`. The bounded local
snapshot was checked against Git blob identities before execution. It passed
all 345 existing package tests. During implementation, master advanced to
`a49aca64f97c639313ad68c79591d4c7685ef445` through unrelated coronary validator
PR #379; its plan changes and all other files are preserved.

## Contract and implementation

The [machine contract](../../../packages/mermaid-clinical-diagrams/contract.json)
now defines 15 stable requirement IDs covering all 21 capability keys exactly
once. Each has positive and negative acceptance criteria. The independent fixed
registry in [the contract suite](../../../packages/mermaid-clinical-diagrams/test/contract.test.mjs)
binds these requirements to public package imports and rejects missing,
duplicate, unknown or misassigned declarations. Package/lock/schema versions,
exports, runtime, file paths and authority states are checked independently.
See the [requirement map](../../../packages/mermaid-clinical-diagrams/docs/contract-testing.md).

Two functional gaps found during review are repaired:

1. Reduced exports now retain a `FIELD_NOT_REPRESENTED` receipt for explicitly
   supplied empty canonical collections, including nested episodes. Omitted
   optionals acquire no invented loss. Default refusal and acknowledged export
   return the same loss accounting.
2. Ordinary and gestational age captions/readings retain a supplied assessment
   date even when the age is unknown or not recorded. Gestational reading rows
   associate that assessment date with its distinct source references.

The independent regression author added 16 cases to the existing suites. The
pre-repair run had **114 tests: 100 passed and 14 failed**. The same command
after the minimal source repairs passed **114/114**, with no skipped cases.
The retained failing and passing logs distinguish a reproduced defect from an
untested observation. No supplied age, date, parent role or clinical inference
is calculated by these repairs.

Boundary review also identified stale renderer implementation metadata after
the package patch increment. SVG metadata now reports implementation 0.3.1,
independently of the source document's schema version. The contract suite binds
that rendered identity to the package version.

## Harness and agentic workflow

`npm run test:contracts` runs the dedicated suite. Existing `npm test` and
`npm run test:coverage` already discover it; the GitHub workflow and dependency
versions do not change. Original coverage floors, strict public TypeScript
checks, source-bound native examples and hosted Chromium qualification remain
required. The Mermaid skill now requires an independent requirement-to-handler
map and deliberate binding-drift tests for future changes.

The root integrator owns runtime, contract, documentation and publication. One
agent owns the new acceptance suite; a second owns the two existing regression
files. Separate acceptance, evidence-integrity and boundary reviews assess the
result. There is one publisher and no overlapping implementation ownership.

## Evidence and receiving

The [local qualification receipt](./pedigree-contract-evidence-20270102/local-qualification.json)
records commands, results and source/log identities. The pull request that
introduces this record supplies the separately executed hosted checks and
actual receiving state; the existing catalogue issue [#162](https://github.com/edithatogo/rcagent/issues/162)
records the final PR, run and merge identities after receiving. Historical
browser or receiving results are not substituted for this patch's execution.

The software tests bind the declared NSGC 2008/2022/2025-correction source
profile. They do not repeat its independent source review or establish clinical
validation, patient-data authorisation, deployment, registry release or upstream
Mermaid acceptance. Those states remain explicit in the contract.
