# IR06a — source-linked Swiss-cheese defence layers

Started 20 December 2026; execution checkpoint 21 December 2026
(Australia/Brisbane). Track:
`investigation-representations_20261130`. Issue:
[#168](https://github.com/edithatogo/rcagent/issues/168).

This increment adds a bounded, replayable projection of supplied defence-layer
assessments. It reuses existing canonical factors, actions, statements, roles
and source context, and the existing Mermaid Swiss-cheese extension. It does
not introduce a graph engine, an action workflow, a probability model or a
canonical barrier schema.

## Method and source boundary

The primary methodological source is James Reason, **Human error: models and
management**, *BMJ* 2000;320(7237):768–770, published 18 March 2000,
[DOI 10.1136/bmj.320.7237.768](https://doi.org/10.1136/bmj.320.7237.768).
The [publisher page](https://www.bmj.com/content/320/7237/768) establishes the
article identity. The original article text was also inspected through the
[Cook County Health PDF mirror](https://cookcountyhealth.org/wp-content/uploads/8.-Articles-Reason-J-Human-Error-BMJ-2000.pdf),
particularly printed page 769, on 20 December 2026. This is a mirror of the
primary paper, not a new methodological version.

Reason describes multiple defences and changing weaknesses, with active
failures and latent conditions contributing in combination. The present
profile supports a declared static snapshot of those defences; it does not
derive active/latent classifications, rank barrier types, assign blame, assume
independent controls or estimate the likelihood of harm. The original article
is copyrighted BMJ material. No figure, assessment instrument or substantial
passage is reproduced, and no open licence or clinical validation is asserted.

Frozen producer profile: `reason-2000-defence-layers-1`. This is an explicit
bounded implementation profile, not a claim that Reason prescribed a formal
diagram grammar. In particular, the adjacent-forward trajectory and
no-effective-endpoint rules below are consistency rules of the existing
extension. A declaration that cannot satisfy them fails projection without
rewriting its source assessment.

Select this view when the unanswered question concerns supplied defence
placements, their assessed states, and separately declared paths through them.
Use a separately qualified Bow-Tie view when hazard, top event, threat,
consequence or escalation distinctions are needed. Barrier definitions are
prepared for identical reuse there; this increment does not claim to implement
that later leaf. Stop or retain explicit unknown/unassessed states when the
available supplied interpretation does not justify a stronger claim. Method
selection, canonical review state, operational approval and audience permission
remain separate decisions.

## Public API and shared admission

```python
project_swiss_cheese(
    record,
    method_spec,
    *,
    expected_fingerprint,
    data_class="generated_synthetic",
    presentation="swisscheese_beta",
)
verify_swiss_cheese_view(view)
```

The output method is `swiss_cheese`. The alternative presentation is the
explicit string `flowchart`. The producer uses the existing canonical
admission, fingerprint, factor reference/label, flowchart and view-envelope
helpers. Inputs must pass the existing generated-synthetic, fully-local
canonical gate. This is source implementation qualification, not permission
to import confidential operational material or release an audience view.

The input fingerprint covers the complete canonical record, the exact supplied
method specification and the selected presentation. The exported reading
retains those inputs. Replay reconstructs the entire output and compares
canonical JSON bytes, including labels, counts, limitations and bindings.
Hashes establish reproducibility and consistency, not source authenticity,
truth or evidential independence.

## Minimal method overlay

The top-level fields are exactly `schema_version`, `barriers`, `layers` and
`links`; `schema_version` is `swiss-cheese-1`. Unrecognised fields are rejected.

| Object | Required fields | Optional fields and rules |
| --- | --- | --- |
| Barrier definition | `barrier_id`, nonblank `label`, `factor_ids`, `action_ids` | IDs are method-scoped. Reference lists contain distinct, typed existing canonical IDs. At least one factor or action is required. |
| Layer placement | `id`, `barrier_id`, `order`, `status`, `author_role_id`, `basis_statement_ids`, `counterevidence_statement_ids` | Optional nonblank `uncertainty`; optional `gap` is null or a number from 0 through 1. |
| Supplied link | `id`, `from_layer_id`, `to_layer_id`, `kind`, `status`, `author_role_id`, `basis_statement_ids`, `counterevidence_statement_ids` | Optional nonblank `uncertainty`. Endpoints must be declared layer placements. |

Both barriers and layers must be nonempty. Barrier, layer and link IDs are
unique within their own method namespaces. Every selected barrier must have a
placement; unused definitions are rejected rather than silently omitted.
Canonical references are type-checked before rendering. Role references cannot
stand in for factors, actions or statement basis.

Layer `order` is a unique positive integer no larger than `2**53 - 1`;
booleans and integral-valued floats are rejected. Values need not be consecutive.
Sorting uses only these supplied values. Array position creates no chronology.
Layer status is exactly `unknown`, `failed`, `effective` or `unassessed`.

A layer status is an author's scoped assessment. It does not follow from factor
acceptance, action approval, implementation or source review. Different
placements of the same barrier can retain different authors and assessments;
the producer does not pick a consensus state. Empty basis lists visibly mean
no basis was selected in this declaration, not that no evidence exists.
Counterevidence, withdrawn/excluded source context and supplied uncertainty
remain visible.

A barrier definition separates stable identity from its placements. Its
normalised definition receives a `binding_fingerprint`. Repeated placements
reuse that definition; different barrier definitions may also reference the
same canonical factor/action. Those cases remain explicitly labelled as
shared identities and are counted separately from distinct canonical factors
and actions. Neither placement count nor mapping count measures independent
protection or independent evidence.

## Gap geometry and explicit links

A numeric gap is only an illustrative position within a drawn plate. It is not
a weakness size, probability, measured effectiveness or reliability estimate.
Null and omitted gaps both produce unknown geometry with no hole; their
original distinction remains in the supplied specification and
`gap_present`. Absence never means an intact defence. Booleans, out-of-range
values and numbers outside the shared interoperable JSON domain are rejected.

Link kinds are `sequence` and `trajectory`; statuses are `observed`,
`hypothesis`, `unknown`, `unassessed` and `contested`. Each link has its own
author, selected basis, counterevidence and optional uncertainty.

Every link must move forward in declared layer order. A sequence may skip
layers or touch a layer assessed effective. A trajectory must join adjacent
placements in sorted order and cannot touch an effective endpoint. If either
endpoint is not failed, a trajectory must have one of the four uncertain
statuses. Even `observed` between two failed endpoints is displayed as a
supplied claim; basis presence is not authentication or causal proof.

Both presentations enforce these same rules. Unsupported paths fail without
dropping contrary material, changing an assessment or inventing intermediate
layers. The producer never creates links from aligned gaps, order values,
failed states, an implemented action or a list of controls.

## Existing renderer reuse and complete labels

The existing external Mermaid extension is implemented in
`packages/mermaid-investigation-diagrams/src/swisscheese.ts` and
`src/renderers/swisscheese.ts`, with syntax illustrated by
`examples/swisscheese.mmd`. The implementation was inspected at London base
commit `524caebff160b55c274434f41318498edca177d5`.

Native flowchart syntax can show the same attributed relationships, but does
not provide this existing extension's defence plates, explicit unknown-gap
glyphs or distinct inside/outside trajectory geometry. Reusing that extension
satisfies the metaphor without creating another layout engine. The explicit
native-flowchart presentation preserves the same complete node and edge
labels and source semantics when that is the selected view; it does not claim
equivalent plate geometry.

The extension source has this form; these short labels illustrate grammar
only, not the actual source-complete regression fixture:

```text
swisscheese-beta
node n0 layer "Supplied first defence" order=10 status=failed gap=0
node n1 layer "Supplied second defence" order=30 status=unknown
edge e0 n0 -> n1 "Supplied uncertain trajectory" kind=trajectory status=hypothesis
```

Production labels include the layer and barrier IDs, all bound canonical IDs,
complete relevant stored context, assessment attribution, basis,
counterevidence, uncertainty and geometry qualification. Stored statement
provenance is retained visibly. Bound actions preserve implementation state
and separate effectiveness state, recommendation, owner and selected
implementation evidence. A present `residual_risk` is displayed literally, including empty and whitespace-only
strings permitted by the canonical schema. Presence remains visible through the field
label; absence is not converted to no risk. Implementation evidence is labelled
separately from effectiveness proof.

The shared `extension_quote(value, context="Swiss Cheese")` helper preserves
JSON string and Unicode semantics, including literal hash sequences through
Mermaid preprocessing. No separate per-method serializer is added. The
existing SEIPS wrapper uses the same helper.

Limits are enforced before output: 128 layer nodes, 256 links, at most 128
references per reference list, and the shared bounded JSON/envelope/source
limits. Complete display labels obey the shared 4,096-code-point text limit.
The extension additionally permits at most 2,000 UTF-16 label units and 8,000
quoted-token units. Mermaid source is bounded to 262,144 bytes; the shared
view envelope is bounded to 2 MiB. The native-flowchart route retains the same
128-node/256-link profile limits. Over-budget material is rejected, never
truncated. A caller may explicitly request flowchart when its complete labels
fit the shared bounds; there is no silent presentation fallback.

## Reading and consumer contract

`reading.bindings` enumerates only actual drawn layer nodes, each with
`id`, `kind="layer"`, `canonical_id=null`, `layer_id`, `barrier_id`,
`factor_ids`, `action_ids`, `order`, `status`, `gap_present`, `gap`
and complete `display_label`. Null canonical ID is intentional: a placement
is not a new canonical factor.

`reading.relationships` contains only actual emitted edges, including
`id`, `source_link_id`, `kind`, `from_id`, `to_id`, source layer IDs,
status, author/basis/counterevidence/uncertainty and complete `meaning`.
Consumers can compare every rendered endpoint and label without reconstructing
a second graph.

The reading also retains `canonical_record`, `method_spec`,
`presentation`, `source_profile` and `barrier_bindings`. Counts distinguish
`unique_barrier_count`, `placement_count`, `unique_factor_count`,
`unique_action_count`, `sequence_count` and `trajectory_count`.
`repeated_barrier_ids`, `shared_canonical_ids`, the unique canonical ID
lists, `gap_geometry_unknown_layer_ids`, `layers_without_selected_basis`
and `links_without_selected_basis` preserve the corresponding distinctions.
Promotion, chronology, probability, effectiveness and independence inference
flags remain false; action state is never changed.

## Regression and execution receipt

Required fixtures are produced by the Python test factory and exact-replayed:

- `examples/canonical/swiss_cheese.json`
- `examples/canonical/swiss_cheese_flowchart.json`

Both live under `packages/mermaid-investigation-diagrams/`. The original
synthetic scenario has five placements, three barrier definitions, two unique
factors, one shared action, five sequences and three trajectories. It includes
repeated barrier identity, contrary/withdrawn source material, a withdrawn
protective factor, implemented action with pending effectiveness evidence and
literal residual-risk qualification, conflicting scoped assessments, numeric
gap endpoints, omitted and null gaps, an allowed skipping sequence and
uncertain trajectories. No copied clinical case or source figure is used.

Discriminating regressions cover aligned gaps without links, input-array
reordering, action-state/effectiveness separation, shared identity, omitted
versus null geometry, wrong typed references, unsupported inferred fields,
trajectory consistency, graph/source/full-label bounds, immutable inputs and
exact replay including consistently rehashed mutations. Required fixtures
must be present and equal actual Python-produced views.

The implementation owner reported the following actual execution before
candidate assembly on 21 December 2026 (Australia/Brisbane):

| Scope | Result |
| --- | --- |
| Focused Swiss-cheese Python regressions | 53 passed in 6.11 seconds; one inherited AnyIO deprecation warning |
| Shared core/SEIPS extraction regressions | 87 passed in 10.09 seconds, including existing exact SEIPS fixtures |
| Focused JavaScript consumers | 5 passed in 2.996 seconds |
| Static checks | Ruff lint/format, ty and basedpyright passed; basedpyright reported zero errors and warnings |

JavaScript checks exercised actual Mermaid parsing, complete node/edge label
and endpoint fidelity, presentation parity, and functional SVG/ARIA output
with gap/alignment attributes in light and dark themes. The functional SVG
checks use JSDOM and do not establish browser layout or visual geometry.
Dedicated browser assertions include uncertain-gap glyph/plate contrast;
their authorship and inspection are not execution evidence.

The repaired/formatted producer SHA-256 reported by the owner is
`f4df6c749ca11d35623e5dcd62f2712938b02ad424785f48e7263e1a3933ffd7`
(25,229 bytes). It includes the independently identified residual-risk
visibility repair, preservation of schema-valid empty/whitespace values, and accurate
external-extension wording. The earlier 47-case run passed before the empty-value
compatibility finding; six added route-specific cases now distinguish absent, empty
and whitespace-only residual-risk fields. The final 53-case run includes the original
47 cases, and both required nonblank fixtures remain byte-identical. Exact assembled
candidate identities, independent three-role disposition and subsequent gate
results belong in the parent review receipt.

## Handoff and outstanding gates

This note records the bounded source implementation and the executed scopes
above. Exact-candidate three-role review, hosted browser visual/accessibility
execution and applicable full-repository gates remain to be recorded. No
claim of complete browser qualification, operational suitability, issue
closure or programme completion follows from these focused results.

The sequential source slot may advance only after the parent records the
required review disposition under the track's work-in-progress policy.
Integration and merging remain with their owners. No registry, canonical
schema, portable method guide, release or shared branch has been changed by
this authoring leaf.

## Exact source review and sequential handoff

The three separate agent roles approved repaired source candidate
`f214a8fbd35289d4098060994c350f69c48a2640` (tree
`6b181f8ab12efb890aea41a6575974e406180977`), following initial candidate
`902616d4c31f4c7909784714df5700e50cb9851b`.

| Role | Reviewer task | Final disposition |
| --- | --- | --- |
| Methodological fidelity | `seips_method_review` | Approved; no remaining source finding |
| Safety and evidence | `independent_safety_review` | Approved; residual-risk visibility and schema-compatibility P2 findings closed |
| Acceptance and maintainability | `hfacs_acceptance_review` | Approved after narrow empty-value repair review |

The roles inspected the source, required fixtures, actual consumers and contract.
Execution remains attributed to the root owner; reviewers did not rerun tests or
a browser. These roles are not independent model families or human clinical validation.
The publication commit adds this receipt only to the reviewed source.

The source increment may now be handed off independently. Actual current-source
hosted browser/font/layout/accessibility/export and full-repository gates remain
open, with receiving and integration held by their existing owners. This explicit
boundary releases the sequential source slot to IR06b Bow-Tie; it does not mark
IR06, #168 or the investigation-representations programme complete.
