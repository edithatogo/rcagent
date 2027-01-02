# Independent clinical-preparation and browser cross-review

Date: 2 January 2027 (Australia/Brisbane). Reviewer: distribution-lane engineering agent, independent of the preparation, interpretation-contract/tests and new browser-spec authors. Read-only review; no repository edits or extra full suites.

Checkout: `/workspace/scratch/32465a5b8472/rcagent-pedigree-followthrough-20270102`.
Package: `packages/mermaid-clinical-diagrams` 0.3.2, canonical schema 0.3.0.

## Result

No blocking preparation or browser-geometry defect was found. The prepared artifact preserves blank observation semantics and explicitly unqualified authority states. One small declaration-test gap was found: the companion contract's schema version is not independently asserted. Root acknowledged it and is retaining changed/missing-version negatives before adding the assertion and rerunning full coverage; that repair was not executed by this reviewer.

## Actionable finding

**Low severity: interpretation-contract schema version can drift without failing its declaration guard.**

`test/interpretation-review.test.mjs` function `checkContract` binds the contract and instrument IDs, implementation/test/data paths, fixed requirement inventory, handler registry and exact evidence states. It does not assert `value.schemaVersion === 1`, although `qualification/interpretation-contract.json` declares that version. The negative mutation cases likewise omit a changed or removed schema version. This is a code-inspection finding; no repository mutation was performed by this reviewer.

Smallest repair: add the independent schema-version assertion and negative copies with changed and omitted `schemaVersion`. This does not change the prepared cases, production renderer or tarball content. It completes the format-version binding rather than introducing another qualification gate.

## Evidence checked

I independently inspected the already executed installed-package preparation at:

`/workspace/scratch/32465a5b8472/pedigree-distribution-repair-20270102/packed-artifact-first/interpretation-preparation/`

- Receipt status is `prepared`: eight cases, 26 questions, sixteen native SVGs and zero warnings.
- All **29** artifact byte counts and SHA-256 values match their actual files.
- Every preparation source identity still matches the current reviewed package files; no source mismatch was observed.
- All 26 response `choiceId` values are null and comments are empty.
- Reviewer identifier, declared role and reviewed-at fields are null.
- All eight case-context theme, host, browser and reading-mode fields are null.
- Questions and key contain matching 26-item inventories; participant questions are emitted without the expected-reading key.
- Receipt states remain `readerObservations: none_collected`, `clinicalQualification: not_established`, `deploymentApproval: not_granted`, and `patientDataAuthority: not_granted`.

The source identity includes production modules, schema, all qualification files, package/main contract, declarations, symbol-profile/protocol documentation and the preparation script. It avoids source-only test and lockfile dependencies, consistent with the independently successful installed-package execution. Actual Node/Mermaid/core versions and separately labelled GitHub execution identity are recorded. Source comparison happens before the completion receipt is written; output uses fresh-directory creation and exclusive file writes.

## Contract and rejection review

The four `PED-REVIEW` handlers form a fixed registry independent of the editable manifest. Tests run from that registry; dropping a manifest requirement cannot remove its test. A separate fixed eight-case/26-answer inventory and source-semantic assertions cover the supplied relationships and observations. Missing/duplicate/unbound requirements, missing handlers, invalid handlers and promotion of reader/clinical/deployment states are rejected. The schema-version omission above is the only actionable gap identified in these bindings.

The producer validates case/question/choice/key structure, rejects clinical input, and rejects mismatched Mermaid/core peers. Tests exercise missing and duplicate bindings, an inline answer field, incomplete keys, runtime mismatch and source-identity changes. Existing output is refused without changing its receipt; unsupported CLI arguments produce no completion receipt. The CLI tests use real child statuses, so a timeout's null status cannot satisfy expected exit 1.

The protocol accurately explains that production SVGs contain canonical metadata and a complete reading alternative. It does not misrepresent the exercise as blind or unaided visual-symbol comprehension. It preserves first responses and later discrepancies separately, supplies no automatic clinical pass threshold, and distinguishes agent engineering observations from human responses.

## New browser geometry spec

`test/browser/interpretation-review.spec.mjs` independently pins the eight case IDs and defines both themes under the existing wide, narrow and CSS-zoom projects: **48 browser cases when executed**. I reviewed its source; I did not claim a new browser execution result.

The spec measures real SVG geometry and compares it with its viewBox; checks page width containment, positive glyph dimensions, complete person identity inventory and pairwise glyph separation; verifies the image role/title, retained canonical document, accessible reading record and explicit unqualified metadata; and attaches measured observations. The current renderer uses the same SVG user coordinate system without nested placement transforms, so the bounding-box comparisons are appropriate for the reviewed implementation. The existing configuration explicitly calls the 200% condition CSS zoom rather than native browser zoom.

These checks complement the existing domain-specific browser relationships and source-semantic tests. They remain engineering geometry observations and do not create reader responses or establish clinical interpretation validity.

## Reviewed identities

| Package-relative file | SHA-256 at review |
| --- | --- |
| `scripts/prepare-interpretation-review.mjs` | `d91026b9dd659708ba11bc6a28cc695a38bd17c23225b6a89075dcbf97dec27e` |
| `qualification/interpretation-contract.json` | `e166288d02a8511860f5101b97dec211bf6df1c9c0bce7a1c253900d91535e13` |
| `qualification/interpretation-cases.json` | `515d514de80e8b8e5ed33b455c24e533518b4b5c643cb9cd03dbfb745f553955` |
| `qualification/expected-readings.json` | `f74c25300e3fe048693ec7e2e28665c77a634019805d0f10c2ad875f48d40e25` |
| `test/interpretation-review.test.mjs` | `8ee2928ba410ba6b2b591c13ac2fff045a030bc578b04ce2ac07800b1e97b00c` |
| `test/browser/interpretation-review.spec.mjs` | `2a0180c27086e444e1a80628f599cb2cefe77b993ceeef4470584475de9b146c` |
| `docs/clinical-interpretation-exercise.md` | `090906f1ea4f16d2d55f346713ee72ab9c90e63ffb6d165b7ab6ffea1ef4eb4d` |
| `playwright.config.mjs` | `5a8eeb436064ed9a0544d57d46bda00644d4f435f2c7d939a877c2711cf849ae` |

The review is an engineering assessment of these bytes and the inspected installed artifact. It is not independent clinical validation, deployment approval, publisher verification or evidence of upstream acceptance.
