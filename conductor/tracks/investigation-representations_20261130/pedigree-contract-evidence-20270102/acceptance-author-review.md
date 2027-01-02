# Pedigree contract acceptance author receipt

Date: 2027-01-02 (Australia/Brisbane).

Author: `/root/pedigree_contract_audit_20270102`.

Status: **Acceptance-suite author verification, not independent review.** The author initially wrote only `packages/mermaid-clinical-diagrams/test/contract.test.mjs`. Root owns contract metadata, package integration, implementation fixes and delivery records. Other review roles independently review the suite; this receipt does not claim their approval.

## Source identities

Workspace: `/workspace/scratch/32465a5b8472/rcagent-pedigree-contract-20270102`.

| Artifact | SHA-256 |
| --- | --- |
| Final `packages/mermaid-clinical-diagrams/contract.json` | `57a3fa71ec3cad3e1c42450c1084c2a33cdf8280687559e30ccf5b7c0d8fe18a` |
| Initial author-executed `packages/mermaid-clinical-diagrams/test/contract.test.mjs` | `43bb899cd048733601706cdb536dbb9c357c338b9c57d3e1f99121fba61255fe` |
| Final reviewed `packages/mermaid-clinical-diagrams/test/contract.test.mjs` | `5498fb68696c981c9cd3ccbbc1e92d5476af1045ea2616f3ff24428b6d5ebe4f` |

The final contract and test hashes were read directly from disk after root's refinement. Root added two assertion-only checks to `PED-SVG-001`, binding the rendered `clinicalQualification` and conformance metadata states. The initial author execution predates those two assertions. Their execution evidence belongs to root's final gate log, not the initial log retained here.

Canonical contract/schema version remains **0.3.0**, with **0.1.0** and **0.2.0** compatibility. Package implementation version is **0.3.1**, independently bound to both lockfile root version fields and rendered SVG implementation metadata.

## Original author-executed evidence

Command: `npm run test:contracts`.

Working directory: `/workspace/scratch/32465a5b8472/rcagent-pedigree-contract-20270102/packages/mermaid-clinical-diagrams`.

Observed result: exit code **0**; **60 tests passed**, **0 failed**, **0 cancelled**, **0 skipped**, **0 todo**; reported duration **9925.000218 ms**. This comprises **15 requirement handlers** and **45 targeted declaration-drift subtests**.

The original command output is retained at `/workspace/scratch/32465a5b8472/pedigree-contract-dedicated-20270102.log`. It was transcribed from the original tool-returned output chunks after execution; it is not a fresh run or an independently collected shell transcript. No command was rerun to produce these receipts.

## Acceptance scope

- Public self-import of `@rcagent/mermaid-clinical-diagrams` and existing independent synthetic fixture modules, with no imports of other test files.
- An independently authored 15-handler registry binds every requirement and assigns each of the 21 capability states exactly once. Missing, duplicate, unbound, noncallable and misassigned entries fail with specific reasons.
- Canonical and implementation versions, schema support, public exports, package entry paths, source-file existence, native runtime declarations, installed Mermaid 13 versions and required qualification gates are checked.
- Public behavior covers model validation, text parsing, finite layout, SVG metadata and readable observations, actual native Mermaid registration/rendering/state isolation/recovery, expanded pedigree notation, canonical interchange, reduced interchange and clinical-host admission.
- Temporal checks preserve unknown and not-recorded ordinary/gestational assessment dates and separate date provenance. Reduced-format checks require exact empty root/person collection loss paths and reject invented losses for absent fields.
- Clinical, release, actual-data authority, source-review and hosted-browser boundaries cannot be promoted by changing their capability or qualification declarations alone.

## Limits and handoff

The author ran only the dedicated contract command. Full coverage, type checking, example rendering, hosted browser evidence and independent review are root-owned integration evidence. No browser, source-review, clinical or deployment qualification is established by this Node suite. All fixtures are synthetic placeholders, including those labelled clinical solely to exercise host admission.

The initial suite passed its first execution and was handed to root for independent review and full-suite integration. Root subsequently adopted the two metadata assertions described above. The author made no implementation or test edits and performed no additional test execution while preparing this receipt.
