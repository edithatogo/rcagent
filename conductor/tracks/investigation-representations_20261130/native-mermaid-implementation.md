# Executable Mermaid implementation increment

## Authority and receiving state

On 1 December 2026 (Australia/Brisbane), the owner explicitly requested completion
of all diagrams, clarified that executable Mermaid code is required, and requested
one implementation PR per image type as work proceeds. This is new native-extension
scope beyond the earlier source-only adapter candidate. It does not close the
existing clinical/domain integration leaves or assert upstream acceptance.

Inspected receiving master: `e5ae99055b65306a4e5e6056be350597cab0164c`.
R01 (#208), inventory (#192) and reference illustrations (#191) are present.
Open PRs #210 (dependency cache) and #200 (OpenGrep) own separate files. Historical
visual receipts and their browser/method limitations remain unchanged.

## Fit, ownership and delivery

Use the public `registerExternalDiagrams` API in Mermaid 12.4.0. This avoids a
permanent Mermaid fork and provides real parser/database/validator/renderer code.
The optional package owns `packages/mermaid-investigation-diagrams/` and its new
CI workflow. No canonical Python schema, research component, privacy policy or
existing template-admission manifest is rewritten.

The shared integration PR contains the bounded grammar, strict dependency lock,
database lifecycle and safe SVG primitives. Separate type PRs own their actual
semantic validation, layout, regression tests and executable examples. Type PRs
are stacked in dependency order so each diff is reviewable; a passing focused
test does not imply that the PR is merged or operationally admitted.

New type queue: Bowtie, fault tree, event tree, causal loop, XmR, FRAM, AcciMap,
STAMP, Domain Storytelling, SEIPS and Swiss Cheese. Existing Mermaid types
(including Ishikawa, Event Modeling, swimlane and Cynefin) reuse the upstream
implementation. Formal BPMN is separate from swimlane and is not claimed by it.
The native-extension increment is the active integration leaf. Independent
implementation work owns distinct semantic and layout files; the integrator owns
registration, shared contracts, staged commits and PR order.

## Validation and limits

- Parse source and render SVG through actual Mermaid, not only a keyword check.
- Validate method-specific structure, unknowns and numerical assumptions using
  discriminating positive/negative fixtures and independent arithmetic oracles.
- Compile under strict TypeScript; retain all existing repository quality gates.
- Exercise Unicode, hostile markup, long labels, malformed syntax, repeated
  rendering, light/dark themes, complete descriptions and resource bounds.
- Obtain actual SVG/raster and hosted-browser evidence separately. The local
  browser's administrator prohibition on file navigation is not bypassed.
- Record the three-role agent review, exact sources, actual outcomes, unresolved
  limitations and each PR URL. The model build revision is not available.

All fixtures are generated synthetic. Drawing a supplied statement, causal
hypothesis, probability, status or scale is not independent verification of it.
Clinical use, numerical calibration, policy applicability, real data, publication
and upstream maintainer acceptance retain their respective authority boundaries.
Reverting a type PR removes only that optional renderer; reverting the foundation
removes the optional package without altering case data or accepted contracts.

## Evidence status

Implementation and review are in progress. Hosted checks, per-type acceptance and
receiving merge are recorded as observed; this document is not a completion claim.
