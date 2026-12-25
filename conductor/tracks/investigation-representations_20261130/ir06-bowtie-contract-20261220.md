# IR06b — source-linked Bow-Tie and escalation

Source/qualification date: **21 December 2026, Australia/Brisbane**. The filename
retains the programme task's 20261220 suffix. Track:
`investigation-representations_20261130`; issue
[#169](https://github.com/edithatogo/rcagent/issues/169); catalogue
[#162](https://github.com/edithatogo/rcagent/issues/162).

This increment composes existing canonical statements, factors, actions,
roles and evidence. Its project profile is `caa-bowtie-elements-1`. It
reuses shared defence helpers and native Mermaid flowchart, with no new graph
engine, canonical schema, risk calculator or assessment/action workflow.

## Primary source and selection boundary

The current UK Civil Aviation Authority guidance inspected was:

| Primary source | Requirement used |
| --- | --- |
| [How does bowtie work](https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/about-bowtie/how-does-bowtie-work/) | Distinct hazard, loss-of-control top event, threat and consequence roles. |
| [Preventive Controls](https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/bowtie-elements/prevention-controls/) | Threat elimination and prevention differ; poor performance does not erase a control's role. |
| [Recovery Controls](https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/bowtie-elements/recovery-controls/) | Recovery addresses consequence likelihood or severity; placement and counts do not establish sequence, independence or adequate protection. |
| [Escalation Factors](https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/bowtie-elements/escalation-factors/) | Degradation concerns a specified control; the classification does not make the factor a direct threat. |
| [Escalation Factor Controls](https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/bowtie-elements/escalation-factor-controls/) | These controls act on their factors; one escalation level is a normal bounded choice. |

Retrieval is 21 December 2026 in Australia/Brisbane. Publication, edition and
effective dates were not established and remain null in the source profile.
The project profile is not a dated CAA edition or CAA approval. The guidance
is copyrighted CAA material; no diagram, model, template or substantial
passage is copied, and no open licence is asserted.

Select this view to examine supplied threat/control/consequence associations
around a loss of control and conditions that may degrade particular controls.
Swiss-cheese answers the separate defence-layer question. Its barrier
definitions are reused without converting layer order or trajectories into
Bow-Tie paths.

Stop or retain unknown/unassessed declarations when interpretation is
insufficient. Type checks do not establish plausibility, occurrence, truth
or adequate protection. Accountable method and clinical/SRE domain review
remain local project gates. The synthetic clinical fixture is not clinical
validation or treatment advice; the SRE fixture is not operational assurance.

## API and minimal overlay

```python
project_bowtie(
    record, method_spec, *,
    expected_fingerprint,
    data_class="generated_synthetic",
)
verify_bowtie_view(view)
```

Output method: `bowtie`; presentation: `flowchart`. Existing admission
requires generated-synthetic, fully-local safety-work 1.1 and the expected
canonical fingerprint. The overlay has exactly `schema_version`,
`barriers`, `elements`, `controls` and `links`; the version is `bowtie-1`.

Every element, control and link requires typed `author_role_id`,
`basis_statement_ids` and `counterevidence_statement_ids`, with optional
nonblank `uncertainty`. Empty lists mean no basis was selected, not that no
evidence exists.

| Declaration | Other required fields |
| --- | --- |
| Barrier | Unchanged Swiss definition: `barrier_id`, `label`, `factor_ids`, `action_ids`; at least one typed factor/action reference. |
| Element | `id`, `kind`, `statement_id`; kind: `hazard`, `top_event`, `threat`, `consequence`, `escalation_factor`. |
| Control placement | `id`, `kind`, `barrier_id`, `functions`, `status`; kind: `preventive_control`, `recovery_control`, `escalation_factor_control`. |
| Link | `id`, `from_id`, `to_id`, `kind`, `status`; endpoints are explicit method declarations. |

Exactly one hazard and top event, and at least one threat and consequence,
are required. Zero controls and zero barriers are valid with explicit direct
scenario associations. Missing selected controls do not prove absent real
controls or an uncontrolled bypass. Direct and controlled associations may
coexist.

Control status is `unknown`, `failed`, `effective` or `unassessed`.
Link status is `observed`, `hypothesis`, `unknown`, `unassessed` or
`contested`. Both remain attributed supplied assessments. Failed controls
retain their role; an observed edge is not proof.

Intended functions are `elimination`/`prevention` for preventive controls,
`reduction` of consequence likelihood/`mitigation` of severity for recovery
controls, and `manage_escalation` for escalation-factor controls. Lists can
contain both compatible functions or remain empty. Empty means unspecified;
no function or quantitative effect is inferred.

## Explicit associations and bounded escalation

| Link kind | Admitted role pairs |
| --- | --- |
| `context` | Hazard → top event |
| `threat_path` | Threat → preventive placement; preventive placement → top event; threat → top event |
| `consequence_path` | Top event → recovery placement; recovery placement → consequence; top event → consequence |
| `degrades` | Escalation factor → specific preventive/recovery placement |
| `manages_escalation` | Escalation-factor control → escalation factor |

Every edge is supplied. A preventive placement needs explicit threat and
top-event membership; recovery needs top-event and consequence membership.
Selected elements require their corresponding associations. Each escalation
factor needs a degradation target; each escalation-factor control needs its
factor. Unused barriers and orphan declarations are rejected, not omitted.

An escalation factor may lack a selected escalation-factor control, with that
gap visible. Degradation does not propagate to placements sharing a barrier.
A second escalation level is outside this profile.

There are no inferred serial links, AND/OR gates, chronology, independence or
sufficiency. Control-to-control serial links are not admitted, and actual
parallel operation is not inferred. A material inter-control mechanism may
require another appropriate representation; this view must not be presented
as its complete account. Existing canonical relationship context remains
literal. Effective controls remain valid Bow-Tie path members: Swiss
trajectory restrictions are not imported.

## Shared identity, complete context and replay

Public defence admission, assessment, entity-label and barrier-label helpers
are reused. Definitions receive the same `binding_fingerprint` as
Swiss-cheese. A regression projects both methods from the **same canonical
record and exact definitions**, comparing `barrier_bindings` byte for byte.

Barrier IDs and fingerprints are scoped to their bound canonical case, not
global cross-case identifiers. This adapter performs no joining. Clinical
and SRE fixtures have distinct barrier IDs and record fingerprints.

Repeated placements and shared factor/action references do not become
independent protection or evidence. Repeated statements are labelled as the
same canonical identity. Method declaration and canonical IDs have separate
namespaces.

Complete labels preserve original wording/kind, provenance, review,
exclusion, late/withdrawal context, basis, counterevidence and uncertainty.
Actions retain implementation state, separate effectiveness state,
recommendation, owner, implementation evidence and present literal residual
risk. Empty or whitespace-only risk strings remain distinct from absence.
Canonical review does not approve a method interpretation; no consensus
assessment or preferred account is selected.

The full record and exact specification remain in the reading. Stable
role/ID rendering order does not create chronology; original arrays remain
fingerprint-bound. Replay reconstructs the complete view and compares
canonical JSON bytes, including labels, endpoints, counts and source claims.
Fingerprints establish consistency, not authenticity or truth.

## Pinned renderer capability and consumer interface

The received package was inspected at IR06 base
`25c5ce3c44aa24716a3199fdb4bf57f3067601b4`.

| Available route in that package | Scope for this increment |
| --- | --- |
| Existing external `bowtie-beta` | Six main element types and ordered paths; no escalation-factor or escalation-factor-control types. |
| Existing native Mermaid flowchart | Supports this full explicit source profile, including targeted escalation. The common helper now accepts LR while retaining its earlier TB default. |

This producer uses `flowchart LR`; no new extension is needed. Escalation is
not coerced into ordinary paths. [Mermaid #8841](https://github.com/mermaid-js/mermaid/issues/8841)
and [#8839](https://github.com/mermaid-js/mermaid/issues/8839) are upstream
references, not assertions about their current global acceptance state.

`reading.bindings` lists actual nodes: `id`, `kind`, `declaration_id`,
`canonical_id`, complete `display_label`. Elements bind a statement;
placements have null canonical ID plus barrier/factor/action references,
functions and status. A placement is not a new canonical factor.

`reading.relationships` lists actual edges: generated ID,
`source_link_id`, kind, generated/declared endpoints, complete `meaning`,
status, author, basis, counterevidence and uncertainty. Consumers compare
every node and relationship directly with Mermaid.

Counts distinguish unique barriers, placements, element statements and bound
factors/actions. Repeated/shared ID lists and missing control/escalation/basis
association lists preserve those distinctions. Promotion, causation,
chronology, sequence, AND/OR, probability, effectiveness, independence and
action-mutation flags remain false.

Combined limits are 160 nodes, 256 edges, 4,096 code points per complete label,
262,144 source bytes, bounded JSON and a 2 MiB envelope. Shared barrier and
reference lists remain bounded at 128. Overflow fails without truncation or
hidden counterevidence.

## Actual fixtures and execution receipt

Required Python-generated fixtures under
`packages/mermaid-investigation-diagrams/examples/canonical/`:

| Fixture | Bytes | SHA-256 |
| --- | ---: | --- |
| `bowtie_clinical.json` | 142773 | `f95ea5b1a1632d817b75065e77b779d632c45ec4c5ff8b62b17b13a1d5594cc8` |
| `bowtie_sre.json` | 141497 | `154e292eb00ef8b5a861665133ee5acc864d2678427bbc62b6ff72e904f838b1` |

Each has 13 nodes/13 explicit edges, three barriers, five placements, two
factors and one shared action. Both retain contradictory control-state
evidence, withdrawn material, differing scoped assessments, recovery-function
distinctions and placement-specific escalation. Both include an escalation
factor without a selected control and a direct consequence association
without a selected recovery placement. Synthetic clocks remain 20 December;
they are fixture data, not execution timestamps.

The implementation owner reported actual results on 21 December:

| Executed scope | Result |
| --- | --- |
| Final focused Bow-Tie Python regressions | 58 passed in 7.21 seconds; inherited AnyIO warning |
| Shared helper/LR extraction regressions | 140 passed in 15.94 seconds; existing common/Swiss/SEIPS fixtures unchanged |
| Actual native Mermaid consumers | 3 passed in 1.844 seconds: complete LR labels, endpoints, role/escalation distinctions and separate case scope |
| Static checks | Ruff, ty and basedpyright passed |

The final producer SHA-256 is
`88b6c7569258414f86756b5e9dc57996e0921519434be49bb575ddf81c5b8315`
(26,532 bytes). The owner applied formatting, an equivalent branch
simplification, correct retrieval-date/timezone metadata and two test regex
literal clarifications; fixture semantics and identities above are unchanged.

Tests cover same-input Swiss reuse, zero controls, direct and controlled
associations, effective/observed claims, literal residual risk, array-order
invariance, namespaces, 29 typed/profile negative cases,
graph/source/full-label bounds, immutability and rehashed replay mutations.
Both required fixtures are compared with actual producer output.

Browser assertions are authored and syntax-checked, **not executed**. Native
parser evidence is not hosted browser layout or accessibility qualification.

## Review and handoff gates

The first exact source candidate was
`5fba63b8fe91848bf3743d2cc22704fc10e69813`, tree
`42daa7e0cb42465110d92f9e03b2110213a54eaa`. Method and independent
safety/evidence review approved that candidate. Acceptance review found one
P2 qualification gap: the original combined-node negative test exceeded the
elements-array limit first and did not exercise the combined limit.

The repair changes only that test and this receipt. Its compact synthetic
input has 159 elements, one control and 159 edges. Projection succeeds at
160 nodes within the unchanged source budget, and semantic replay succeeds.
Adding one fully connected control yields 161 combined nodes while both
individual arrays remain within their limits; rejection must match
`combined node limit`. No production limit, serializer or fixture changed.

The repaired case passed in 0.94 seconds, with the inherited AnyIO warning.
It replaces one case in the existing 58-case suite and is not an additional
distinct test. Ruff, formatting, ty and basedpyright checks passed. The
repaired test SHA-256 is
`ceebcb8801934965613e42c3909ec39243f3d40855522c4f2bb9f3a6bf86afb8`
(41,313 bytes). The exact repair candidate
`46cb59be8dddd1d9ae7a089e2bf357d65b79917e`, tree
`fecd8ed3276c09de20a66a354bfbba02be4b45c4`, was approved by three
separate source-review roles: method/evidence fidelity
(`views_assurance_requirements`, carrying forward the prior methodological
review), independent safety/evidence (`independent_safety_review`) and
acceptance/maintainability (`hfacs_acceptance_review`). The P2 finding is
closed; no source finding remains from those reviews.

Reviewers inspected exact source and fixture identities without executing
tests or browsers. These are separate agent roles, not independent model
families or human clinical validation. This publication adds only the review
receipt to the approved repair candidate.

Hosted visual/accessibility execution and applicable full-repository gates
remain open. This note does
not close #169, establish deployment/operational suitability or complete the
programme. Accountable clinical/SRE, jurisdictional, legal, cultural and
audience review remain separate; consent, privilege or access approval is
not inferred.

The sequential source slot is released to IR07 under the track's
work-in-progress policy. The missing hosted browser and full-repository
receipts remain explicit receiving gates for this exact family branch;
integration and qualification owners must resolve them before completion. Integration and merging remain with their owners.
This authoring leaf owns only its new producer, tests and contract; it does
not publish refs, alter shared registries/schemas/portable guides or release
software.
