# Creation and extension workflow

## Fit the existing system

Read `packages/mermaid-investigation-diagrams/docs/native-reuse-audit.md` and the
current lockfile. Define one concrete diagram request and a positive example,
negative example, information-loss test and alternative native/profile design.
Existing `flowchart`, `sequenceDiagram`, `timeline`, `swimlane-beta`, `mindmap`,
`ishikawa-beta`, `requirementDiagram` and measurement types often meet the layout
need. Verify the exact keyword/version through real parsing.

Use a new external type only when the contract needs unsupported grammar,
semantics or geometry. Do not confuse a method guide, clinical taxonomy,
workshop process or canonical evidence adapter with a new diagram engine.
Reuse the owning Track 18 leaf and specialist owners; do not start duplicate
AcciMap, timeline, HEAPS or decision-model implementations.

## Freeze the smallest contract

Every existing or new type must use the [standards-backed diagram contract](standards-contracts.md).
Start from the pinned published standard or original authoritative method (where
no formal standard exists); record clause-level applicable semantics, independent
case identities, unsupported scope and actual executed outcomes. A generic
renderer pass or source-only catalogue does not establish conformance.

Clinical and anatomical candidates first select an entry in
[the planned domain registry](domain-profiles.json) and follow
[its contract](domain-profile-contract.md). Keep an exact source edition and
correction chain, a supported-feature matrix, original/licensed asset provenance
and independently authored semantic expectations. The current CM01 source bundle
includes the NSGC 2025 correction. Neither a model validator nor a familiar-looking
symbol establishes nomenclature conformance.

Declare runtime selection explicitly: existing rcagent v12 external extensions,
a separately qualified v13 plugin, and the new pedigree model foundation have
different integration evidence. Do not add a planned profile to the implemented
catalogue or borrow another runtime's browser result. Complete the highest-priority
pedigree subset end to end before starting another new diagram engine.

Record supported node/edge kinds, IDs, direction, topology, references, optional
metadata and input/resource limits. State which missing values remain unknown
and which malformed inputs fail. Explicitly list unsupported features and the
claims the diagram cannot make. Keep the system of record and interpretation
outside the drawing package.

For quantitative types, freeze independent arithmetic fixtures and assumptions
before implementation. For method profiles, identify the primary source, edition,
jurisdiction/applicability and rights; a visual resemblance is not conformance.
Use synthetic examples and neutral placeholder labels.

## Implement and qualify

1. Inspect `src/model.ts`, `parser.ts`, `integration.ts`, `standalone.ts` and one
   suitable existing type. Match the actual public contract, not a remembered
   upstream API. Keep parser state independent between definitions and renders.
2. Add the type and renderer in the package; expose the actual registration from
   `src/index.ts`. Reuse the shared parser and SVG primitives where appropriate.
   Add a dedicated parser only when the supplied grammar requires it.
3. Add a `.mmd` example, method documentation and positive/adversarial tests.
   Test through `mermaid.parse()` and `mermaid.render()` as well as validators.
   Update the audit catalogue and its independently enforced registry contract
   together when intentionally adding a new type; do not bypass a drift finding.
4. Test identifiers, references, unknown attributes, exact method relationships,
   empty and limiting cases, Unicode/escaped text, malicious markup, resource
   bounds, accessible metadata, `clear()` and interleaved definitions. Expected
   models/numbers must not be calculated by the same implementation under test.
5. Render examples using the supplied standalone wrapper. Inspect real attachment
   points and labels; run browser checks for default/dark, wide/narrow and the
   declared CSS presentation mode. A jsdom SVG or screenshot is insufficient for
   a claim of measured browser geometry.
6. Run the exact source-bound audit with browser execution when available, plus
   the existing repository gates. Capture logs, source/output hashes, versions,
   failures, skips and unexecuted checks. Do not weaken thresholds or replace
   actual tests with discovery.
7. Obtain acceptance, evidence-integrity and safety/privacy agent review against
   the same candidate. Fix hard findings and record limitations/correlated-error
   risks. Check current receiving head and normal hosted gates before integration.

## Acceptance layers

| Layer | Evidence and permitted claim |
| --- | --- |
| Source | Required artifacts and registry agree; code exists. |
| Engineering | Executed positive/negative tests pass for the exact implementation. |
| Rendering | Measured output passes for named source, runtime and configuration. |
| Receiving | Actual PR merge and ancestry establish inclusion in the receiving branch. |
| Canonical/domain | Owning schema/profile accepts evidence bindings and method semantics. |
| Operational | Separate authority, data, deployment and applicability decisions pass. |

No lower layer implies a later one. Update issues with the completed bounded
layer and concrete remaining criteria. Roll back by removing the optional type
or adapter while preserving case records, historical evidence and existing
template admission. A generic upstream contribution remains a separate action.

