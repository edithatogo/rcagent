# Executable Mermaid implementation increment

## Receiving update — 2 December 2026

The optional diagram stack #211–224 was received through
[PR #211](https://github.com/edithatogo/rcagent/pull/211), merge
[`b941289b0e9f291f16676f1cae2754565a513f6c`](https://github.com/edithatogo/rcagent/commit/b941289b0e9f291f16676f1cae2754565a513f6c).
The open PRs and active increment described below are historical states.
Current work integrates the existing creation skill and audits the received
implementations; see [the current context](skill-audit-context.md) and
[integration evidence](skill-integration-20261202.md). The original method and
canonical integration criteria remain open under their existing owners.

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
STAMP, Domain Storytelling, SEIPS, Swiss Cheese and a bounded BPMN collaboration renderer. Existing Mermaid types
(including Ishikawa, Event Modeling, swimlane and Cynefin) reuse the upstream
implementation. Formal BPMN is separate from swimlane. Its implementation retains a pinned MIT-licensed upstream parser and supplies an independent validator/renderer; it does not claim an execution engine or upstream acceptance.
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

All twelve extension types have executable code and separate open PRs. The
[qualification receipt](../../../packages/mermaid-investigation-diagrams/docs/qualification-results.md)
records exact source, tests, hosted checks, review closure and remaining gates.
Receiving merge and clinical/domain integration remain separate from this
drawing-code increment.

## Recovery and current delivery

The twelve type implementations are delivered as separate stacked PRs, beginning
with foundation #211. The authoring executor became unavailable after #222 and
before the SEIPS PR was saved. Remaining patches were recovered from in-session
source/patch content through the GitHub connector. Hosted CI validates the new
remote candidate; pre-outage local test results are not substituted for tests of
that restored candidate. No local browser restriction was bypassed.

Public-validator resource bounds, marked structured SVG metadata, decoded
frontmatter validation and the final Domain Storytelling reverse-actor rule are
covered by new regressions in the qualification increment. The associated review
receipts distinguish executed checks, exact-source inspections and pending gates.
