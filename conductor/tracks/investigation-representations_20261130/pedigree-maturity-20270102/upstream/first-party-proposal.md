# First-party clinical pedigree proposal for Mermaid #1589

Prepared on 2 January 2027 for maintainer discussion. This is an internal,
reviewable proposal, not a submitted PR, an assigned upstream task or maintainer
approval. The existing [package proposal](https://github.com/edithatogo/rcagent/blob/4531d71676ba3725297b7332cdabbc31e09f7857/packages/mermaid-clinical-diagrams/docs/upstream-proposal.md)
remains the historical implementation description.

## Problem and bounded contribution

[Mermaid #1589](https://github.com/mermaid-js/mermaid/issues/1589) requests family
trees. Clinical pedigrees add typed genetic and non-genetic relationships,
condition-specific observations, multiple births and reproductive events. A
generic family-tree layout cannot establish those meanings from names, symbol
shapes or partnership edges. The optional clinical plugin already supplies a
versioned canonical record, explicit source references, validation, a text syntax,
SVG output and a reading alternative. Its standalone beta can be distributed
independently of any first-party decision.

The first proposed upstream step is agreement on a narrow clinical pedigree
profile and its v13 interface. The existing external implementation and its
qualification are evidence for discussion; they are not upstream acceptance.
The community-integration documentation contribution is a separate, smaller
change preserved at fork commit
`680d5514ce73bba29f6350348bb4cb5e1df375ab`.

## Decisions requested from maintainers

| Decision | Proposed starting point | Required clarification |
| --- | --- | --- |
| Product boundary | Keep the clinical pedigree implementation optional while its beta evidence matures | Whether a first-party clinical type is wanted within #1589, alongside broader genealogy use cases |
| Stable syntax | Retain `pedigree-beta` for the external beta until syntax agreement | Reserved upstream identifier, header, statement vocabulary and editor language facet |
| Semantic scope | Explicit source-preserving people, unions, typed parentage and condition-specific observations | Smallest first-party subset; explicit rejection or loss reporting for omitted constructs |
| Standards profile | Separate canonical structure, a bounded NSGC assertions profile, rendered notation and clinical truth | Accepted edition/correction references and documented intentional deviations |
| Native integration | Stateless v13 plugin with supplied measurement, context-prefixed identifiers, supported themes and native preprocessing | Required public APIs, browser environments, performance budgets and generated registry entries |
| Accessibility and metadata | Visible symbols plus a complete reading alternative and disclosed embedded source metadata | Core host policy for literal labels, source disclosure, export and clinical admission |
| Ownership | Existing rcagent owner maintains the optional implementation and compatibility evidence | Upstream maintainer sponsorship and long-term ownership if accepted first-party |

No ontology, inference engine, risk calculator, clinical decision support,
patient-data service or general genealogy importer is proposed for Mermaid core.
Those capabilities have separate semantics and authorization boundaries. A
clinical label or shape never supplies a missing genetic relationship, diagnosis,
sex observation or identity.

## Proposed contribution sequence

1. Obtain assignment and maintainer agreement on scope and syntax in #1589.
2. Submit the already prepared community-integration documentation contribution
   when the author's two-open-PR capacity permits. Do not close unrelated work
   to create capacity.
3. After scope agreement, make a small v13-native first-party candidate with a
   typed AST, parser/language facet, pure layout and renderer, the accepted profile
   and focused public-API tests. Keep independent clinical diagram work outside
   this PR.
4. Run Mermaid's own generated-registry, parser, semantic, geometry, browser,
   accessibility and resource gates against the candidate. Retain unsuccessful
   attempts. An external beta's test counts do not transfer to different code.
5. Leave upstream review and merging to maintainers. Preserve the standalone
   package and its compatibility boundary regardless of the upstream decision.

The exact first-party file inventory and acceptance cases should be frozen after
the initial decisions, against the then-current `develop` revision. This avoids
implementing a speculative port while syntax and scope remain unaccepted.

## Current external gates

The author's two observed open PRs are #9576 and #9577. The latter has a
`vetting: needs human` restriction and was not taken over for this programme.
The broader #8839 discussion also remains under its needs-human restriction.
No label was removed and no unrelated PR was closed.

Mermaid's agent instructions require assignment before upstream writes. An
attempt to assign the authenticated owner to #1589 returned HTTP 403, `Resource
not accessible by integration`. No assignment or proposal comment was recorded.
The next permitted upstream action requires an authorized assignment or a
maintainer's explicit instruction. This document is ready for that discussion;
it does not infer clearance from an open issue or from the owner's fork rights.

## Evidence supplied with any eventual submission

Supply immutable package/release identities, source and correction mapping,
supported/unsupported capability profiles, actual public-API and browser receipts,
loss-aware interoperability results, reproducible synthetic comparison inputs,
known limitations and the single-paper study evidence. Clearly distinguish
automated verification, machine-reader observations and any separately recorded
owner assessment. None establishes human clinical validation or institutional
deployment approval.
