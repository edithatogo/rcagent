# IR05c: versioned SEIPS work-system and journey projections

Date: 20 December 2026 (Australia/Brisbane).
Track 18; catalogue [#162](https://github.com/edithatogo/rcagent/issues/162);
method [#167](https://github.com/edithatogo/rcagent/issues/167);
upstream inventory [Mermaid #8839](https://github.com/mermaid-js/mermaid/issues/8839).

This leaf adds three versioned, generated-synthetic projections over the existing
canonical evidence/factor/action contracts. It reuses the existing seips-beta
extension for its declared 2006 subset, native Mermaid flowchart for the newer
profiles, and the public D2 timeline assembler for retrospective journeys.
It adds no renderer, graph or time engine, registry entry, dependency or clinical rule.

## Sources, versions and rights

Primary-method retrieval date: 20 December 2026.

| Profile | Primary source | Scope |
| --- | --- | --- |
| seips-2006-subset-1 | Carayon et al. Work system design for patient safety: the SEIPS model. Quality and Safety in Health Care, 2006;15(Suppl 1):i50-i58. DOI [10.1136/qshc.2005.015842](https://doi.org/10.1136/qshc.2005.015842); [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC2464868/); [primary-paper PDF mirror at Health Education and Improvement Wales](https://heiw.nhs.wales/files/programmes-resources/work-system-design-for-patient-safety-the-seips-model-pdf/). | The five-component work system, process/outcome and feedback subset supported by the received rcagent extension. |
| seips-2.0-2013-1 | Holden et al. SEIPS 2.0: a human factors framework for studying and improving the work of healthcare professionals and patients. Ergonomics, 2013;56(11):1669-1686; online 3 October 2013. DOI [10.1080/00140139.2013.838643](https://doi.org/10.1080/00140139.2013.838643); [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3835697/). | Six components; supplied configurations, process-scoped engagement and adaptation. |
| seips-3.0-2020-1 | Carayon et al. SEIPS 3.0: Human-centered design of the patient journey for patient safety. Applied Ergonomics, 2020;84:103033; online 10 January 2020. DOI [10.1016/j.apergo.2019.103033](https://doi.org/10.1016/j.apergo.2019.103033); [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC7152782/); [publisher PDF hosted by ISQua](https://isqua.org/wp-content/uploads/2021/05/SEIPS3_Carayon2020-9b2.pdf). | Repeated local work-system snapshots, their socio-organisational contexts, external environment, interfaces and patient journey over space/time. |

The 2013 paper was also read in the
[author-hosted publisher PDF](https://www.researchgate.net/profile/Plt-Hoonakker/publication/257309224_SEIPS_20_A_Human_Factors_Framework_for_Studying_and_Improving_the_Work_of_Healthcare_Professionals_and_Patients/links/00b7d5284497210f18000000/SEIPS-20-A-Human-Factors-Framework-for-Studying-and-Improving-the-Work-of-Healthcare-Professionals-and-Patients.pdf).
That copy states copyright 2013 Taylor & Francis; the inspected 2020 publisher
PDF states copyright 2019 Elsevier Ltd, all rights reserved. No open licence
variant is inferred. The DOI's 2019 component and the 2021 PMC availability
date do not change the 3.0 publication year. The 2006 mirror is a copy of the
primary paper, not an independent methodological revision; no open licence
is asserted for it.

This adapter cites/paraphrases the models and uses original synthetic cases.
It reproduces no published figure, worksheet, instrument or paper example.
The suffix -1 versions the adapter contract. It does not assert certification
or full analytical conformity merely because a profile name appears.

## Selection, contribution and stopping

Use these views for an explicit question about described work systems,
interactions, work engagement, redesign proposals or a source-linked journey.
Choose the version that matches that question and its available inputs.
The 2006 subset is not silently promoted to the full 2013 or 2020 model.

The 2013 distinction between internal physical environment and external
macro-level context is explicit. A second clinical site or a patient's home
is not automatically an external-environment factor. A process is not a task.
A supplied joint interaction is one claim about several components, not a
set of inferred pairwise effects. Work engagement is scoped to a process,
and the professional/patient/collaborative labels remain supplied ideal-type
classifications; the code does not infer them from role names.

For 2020, a return to the same work system is another snapshot. Work between
encounters, local context and interfaces can be represented. Local components
are person, task, tool, organisation and internal_environment; the broader
external environment has its own journey-context binding. This is a scoped
representation of the primary model, not a new taxonomy.

Stop adding classifications or links when the supplied question is answered
or evidence cannot support another declaration. Preserve missing component
kinds, unassessed processes, unknown context, differing accounts and unresolved
order. An unsupported declaration remains visibly unsupported. Reject unknown
references, unsupported profile shapes or an over-budget complete view instead
of guessing, truncating or dropping contrary material.

Patient or workforce presence, source contribution and work engagement do not
establish consent, genuine participation in redesign, cultural safety or approval.
Canonical role references identify supplied attribution; they do not authenticate
an author. This module makes no clinical, employment, legal or organisational
decision and no entitlement-based disclosure.

## Public producer and replay API

~~~python
project_seips(
    record,
    method_spec,
    *,
    expected_fingerprint,
    timeline_case=None,
    data_class="generated_synthetic",
    presentation="flowchart",
)
verify_seips_view(view)
~~~

The shared admit_record contract requires safety-work 1.1, fully_local,
generated-synthetic origin, valid typed references and the expected canonical
fingerprint. It does not prove de-identification or the truth of declarations.

presentation is flowchart or seips_beta. The default is the existing bounded
native Mermaid flowchart. The alternate route reuses the existing registered
rcagent external extension; it is not upstream Mermaid syntax or ordinary
GitHub Markdown support.

## Exact overlay

Top-level fields are exactly:

~~~json
{
  "schema_version": "seips-1",
  "profile": "seips-2.0-2013-1",
  "snapshots": [],
  "placements": [],
  "relations": [],
  "engagement": [],
  "adaptations": [],
  "journey": null
}
~~~

This skeleton shows the field shape, not an admissible complete example:
at least one snapshot is required. The executable fixture factories provide
complete original synthetic inputs.

Every attributed row has author_role_id and basis_statement_ids.
The author is a canonical roles ID; basis IDs are unique canonical statements
IDs. Optional uncertainty is nonblank bounded text. Missing basis is allowed
and visibly labelled as an unsupported declaration. Basis statement kinds,
withdrawal, source state, contrary material and review state remain unchanged.

| Row | Additional fields and exact meaning |
| --- | --- |
| Snapshot | id, work_system_statement_id, view. The work-system reference is a canonical statement. view is as_done or as_imagined. Snapshot IDs are unique; work-system identities may repeat. |
| Placement | id, snapshot_id, kind, canonical_id. Work-component kinds bind canonical factors; person may instead bind roles. process binds statements. outcome binds statements or outcomes. The kind is an attributed classification, not a change to the canonical entity. |
| Binary relation | id, kind, from_id, to_id. kind is interaction, process, outcome, feedback or comparison. Endpoints must exist and be distinct. |
| Joint interaction | id, kind=joint_interaction, participant_ids, process_id. At least three distinct same-snapshot work-component placements, plus a process in that snapshot. It renders one claim node with membership links, not a clique. |
| Engagement | process_id, work_type, agent_role_ids, co_agent_role_ids. work_type is professional, patient, collaborative or unassessed. The two role lists are typed, unique and disjoint within that declaration. One row per process/author; different authors remain separate. Role names never determine the type. |
| Adaptation | relation_id, adaptation, action_id. It binds a supplied feedback relation. adaptation is planned, unplanned or unknown; action_id is a canonical action or null. One row per feedback relation/author. Canonical status, effectiveness, residual risk and stored action references remain visible. |

The 2006 kinds are person, task, tool, organisation, environment, process and
outcome. The 2013 profile replaces environment with separate internal_environment
and external_environment kinds. The 2020 local kinds are person, task, tool,
organisation, internal_environment, process and outcome; broader contexts are
explicit journey rows below.

Ordinary interaction/process/outcome relations stay within one snapshot.
A process relation runs from a component/process to a process; outcome runs
from process/outcome to outcome. Feedback starts at process/outcome and
targets a component/process or, in 2020, a supplied context binding. It may
connect same-view snapshots but does not establish their temporal order.
Comparison links the same placement kind in opposite views. Context comparison
is not included in this minimal profile. Feedback cycles are allowed.

A 2006 input cannot carry joint-interaction, engagement, adaptation or journey
records and claim those newer distinctions were depicted by the subset.

## 2020 journey and the existing D2 boundary

For profile seips-3.0-2020-1, journey is an attributed object with these fields:

| Field | Content |
| --- | --- |
| focus_role_ids | Nonempty unique canonical role IDs selected as the journey focus. This declares focus, not consent or verified role characteristics. |
| perspective_statement_ids | Unique canonical statement IDs; an empty list is visibly unassessed rather than inferred participation. |
| snapshot_contexts | Attributed rows with id, snapshot_id, kind and statement_id. kind is socio_organisational or external_environment. The statement is canonical. IDs cannot collide with placement IDs, so feedback endpoints are unambiguous. Missing kinds are shown separately per snapshot. |
| steps | Rows with id, snapshot_id and timeline_event_id. Every snapshot and every admitted D2 event has exactly one step binding in this minimal contract. Repeated work systems have distinct snapshots; repeating the same D2 event binding is rejected rather than counted twice. Multiple work-system perspectives of one event are outside this bounded step contract; callers must not invent duplicate event identities to satisfy it. |
| interfaces | Attributed rows with id, from_step_id and to_step_id. Distinct known endpoints. These are supplied interface claims, never temporal edges. |

timeline_case must be the existing public D2 input with exactly its documented
case_id, permitted_view, sources, recipients, events, clocks, relations and
amendments. Its case ID must match the canonical record. The permitted view is
synthetic-d2-timeline-only. The producer calls public assemble_timeline and
verify_timeline; it does not call private demonstrations, interpret dates itself
or infer a crosswalk to canonical workflow-event IDs.

D2 verifies full-source witnesses and byte-linked spans; it does not establish
event truth, actor identity or polarity. Occurrence, recording and
recipient-specific availability remain separate. Every event summary, clock
assertion, source-bound before assertion and amendment is retained visibly,
including old/inactive assertions and source versions. Consistency and its
cycle/infeasibility state remain visible. The complete pair results, input and
output are retained in the reading.

Only D2's asserted/interval edges create temporal display edges. Interface
links, the step array, recording times and availability times do not create
additional chronological edges. An absent edge supplies no new ordering fact.
Direct edges do not enumerate every pair result: retained D2 pairs can identify
transitive order or the same reported time without a direct edge. The visible
summary directs readers to those pair results rather than calling every missing
edge unknown.

D2 display_order is retained as presentation data, not evidence; the adapter
does not resolve competing clocks or select one chronology.

D2's own limits still apply, including 16 events, 32 clocks, 32 relations,
16 amendments, 16 recipients, 32 source records and 64 domain spans, in addition
to the final representation limits.

D3 and actor/cutoff projections are outside this profile. A D3 packet is not
accepted as a D2 case. Full canonical or timeline inputs must never be copied
into an actor-cutoff export under this adapter's retrospective semantics.

## Renderer fit and complete visibility

The seips_beta route admits only the 2006 subset with one nonempty snapshot
per represented WAD/WAI view. It emits existing JSON-quoted node/edge declarations,
option mode, view, canonicalId and the supported relation kind values.
Literal hashes use standard JSON Unicode escapes before Mermaid's global
entity preprocessing; the existing JSON parser restores the original text.
The host distinguishes complete JSON-quoted label strings from directive
statements while retaining its structural, configuration and SVG restrictions.
Two views use comparison mode. It does not create another parser or renderer.

That extension has no snapshot/claim/context node types. The route therefore
puts the complete snapshot declaration and attribution in every placement
label, and every binary relation's attribution and basis in its edge label.
reading.bindings contains only actual drawn placement nodes for this route;
there are no hidden synthetic context bindings masquerading as SVG nodes.
Inputs that cannot fit the existing grammar/limits fail; no state is stripped
to obtain an extension rendering.

The native flowchart route shows actual snapshot nodes, placement nodes, supplied
context and claim nodes, adaptations and the D2 records where applicable.
A shared canonical entity can have several placements; the sidecar keeps its
one canonical ID and separate placement IDs. Diagram relationships are separate
from canonical evidence relationships.

Existing factor_identifiers, factor_typed_id and factor_display_label supply
typed references and complete source-state labels. Canonical action/outcome
fields and their existing REFERENCE_TARGETS supply stored references without
creating a second evidence engine. Shared flowchart and make_view supply the
bounded graph syntax and source-bound envelope.

## Reading, bounds and replay

The envelope method is seips and profile is the exact chosen version.
The reading retains canonical_record, exact method_spec, presentation,
timeline_case and replayed timeline (both null outside 2020), source_profile,
bindings, relationships, counts and explicit missingness/no-inference flags.

Each actual drawn binding has exactly id, kind, canonical_id, declaration_id,
snapshot_id, component_kind, view and display_label. Generated IDs are n0, n1,
and so on. Only genuine canonical references populate canonical_id.

Each final display relationship has from_id, to_id, meaning, kind,
declaration_id and basis_statement_ids. meaning is the complete emitted edge
label. For seips_beta, emitted edge IDs are e0, e1, and so on in that same order.

Identity/count fields are unique_canonical_entity_ids,
unique_canonical_entity_count, placement_count and snapshot_count.
The unique entity count describes selected placements, not independent findings.
Missingness fields are missing_component_kinds, missing_engagement_process_ids,
differing_engagement_process_ids, missing_context_snapshot_ids and
missing_context_kinds. Differing engagement remains a neutral marker, not a vote.

findings_promoted, causal_effect_estimated,
effectiveness_inferred_from_completion, consent_inferred,
step_order_is_temporal_evidence and interface_is_temporal_evidence are false.

Shared admission/JSON/text and envelope limits apply. The final graph counts
every drawn scope, claim, action/context and D2 node/edge: at most 160 nodes,
256 relationships, 262,144 UTF-8 source bytes and a 2 MiB view envelope.
Full labels are bounded at 4,096 Unicode codepoints. The extension route
additionally enforces its 128-node ceiling and complete JSON label/token
ceilings of 2,000/8,000 UTF-16 units. Limits reject complete oversize views;
they never justify removing contrary evidence or shortening source text.
The existing host retains its independent source/SVG admission policy.

The input fingerprint binds the original canonical record, exact overlay and
optional D2 input. verify_seips_view reconstructs the chosen profile/route from
those inputs and compares canonical JSON bytes for the entire envelope.
A recomputed transport fingerprint alone does not validate altered interpretation.
Replay is functional identity, not authentication or a truth guarantee.

## Fixtures and qualification

tests/test_investigation_seips.py defines fixture_2006(), fixture_2_0() and
fixture_3_0(), each returning (canonical_record, method_spec, timeline_case).
The root owner executes the production adapter to create required envelopes:

| Factory | Presentation | Required file under examples/canonical |
| --- | --- | --- |
| fixture_2006 | seips_beta | seips_2006.json |
| fixture_2_0 | flowchart | seips_2_0.json |
| fixture_3_0 | flowchart | seips_3_0.json |

No envelope is hand-written. The committed-fixture tests require exact producer
replay; missing fixtures fail. The original synthetic fixtures include withdrawn
hypothesis/counterevidence, excluded late source, incomplete inventory, repeated
identities, WAD/WAI comparison, a joint claim, conflicting engagement accounts,
an implemented ineffective action and a retrospective journey with a return
event whose occurrence remains unknown despite later recording/availability.

Tests retain invalid profile/typed/reference cases, duplicate mappings,
unsupported cross-view/snapshot relationships, missing/duplicate D2 bindings,
D3 rejection, context ambiguity, UTF-16 and combined graph boundaries, input
immutability, exact replay and semantic changes with consistent transport
checksums. Separate oracles reorder journey/interface arrays without changing
D2 temporal assertions, preserve inconsistent temporal accounts and retain
superseded source-bound clocks.

Consumer qualification must parse the actual produced source, compare every
complete binding and edge label, and verify typed endpoints. The 2006 path must
also run the existing public parseDiagram/analyseSeips and actual registered
Mermaid parser. Hosted browser tests must inspect actual SVG labels and geometry,
local contrast, focus/keyboard access, reading alternatives and standalone export
across maintained themes/projects. JSDOM parser evidence is not browser geometry.

This file is a contract, not an execution receipt. Root records exact source
identities, actual successful/failed/unexecuted checks and three-role review.
Hosted/operational qualification and issue closure remain separate.

## Owner-reported execution checkpoint

The root owner reported the following executed results on 20 December 2026
after materialising the unreferenced source tree
a580e9bb6fa4bf9d773d4f5f8cc2763687f9af13, applying Ruff formatting and two
test-only lint repairs (a literal 3.0 regex and a split compound assertion):

- 63 focused SEIPS Python cases passed. An inherited anyio
  PytestRemovedIn10Warning remains recorded as a warning, not a new SEIPS failure.
- Ruff, ty and basedpyright passed on the scoped files.
- All three envelopes were generated by Python and replayed.
- Five actual Node consumer checks passed: three actual Mermaid/parser checks
  with complete node/edge labels and endpoints, plus two functional 2006 SVG
  render checks in default/dark themes under JSDOM. Embedded view metadata matched.
- Hosted browser geometry, viewport, zoom, contrast and keyboard qualification
  remain pending. Functional JSDOM SVG evidence does not establish those gates.

The owner supplied these SHA-256 identities for the formatted Python files:

| File | SHA-256 |
| --- | --- |
| tools/investigation_seips.py | 40a79d92f2d4a070ed29faa4cede35d11adca189eb581311b3c88581f9109dc3 |
| tests/test_investigation_seips.py | 40022faf3e441a9a32c0e860eef90182d368955cf6750c32700361369ad897cf |

This is an attributed execution checkpoint. The root's frozen candidate and
review receipt own final Git identities and subsequent changes. The method
author did not independently execute these checks.

## Portable-guide provenance and ownership boundary

The inspected portable guide is skills/rca-investigation/references/methods/seips.md,
blob 52880e0d84f4e922b8e87791c7e462ad720c0434 at the received base. It calls 3.0
current/most SOTA while describing a five-component inventory. It must not be
used to relabel the extension or replace the primary-method sources above.

The bounded Git history query for that path at the received base identifies
[commit c02351c2a60b7e2e771eae41d70ccfe47df66354](https://github.com/edithatogo/rcagent/commit/c02351c2a60b7e2e771eae41d70ccfe47df66354)
(24 February 2026, add systems-thinking methods), attributed by GitHub to
account 60217257. This is introduction provenance, not proof of current exclusive
ownership or authority to edit the portable package.

Track 18 owns this adapter leaf; AGENTS.md and the Mermaid engineering skill
keep the portable investigation package separate. No portable guide, template,
registry or schema is changed here. Root should coordinate a narrowly scoped
source/version correction with that package's actual owner/provenance, retaining
the distinction between received drawing code and full methodological analysis.

## Review repairs and current execution

The initial candidate `1945c1c9272a81684851f0325e07f9d7ac90c26d` received
three independent agent-role reviews. They identified three bounded defects:

1. The visible D2 explanation incorrectly equated absence of a direct edge with
   unknown pairwise order. The explanation now distinguishes direct edges from
   retained pair results. Two existing independent D2 oracle cases exercise
   transitive A/B/C order and equal reported seconds; genuine unknown-order
   tests remain. No extra temporal edges or time parser were added.
2. Ordinary `notes; style observations` prose in an extension JSON label was
   rejected by the host's directive-word scan. The owned canonical host now
   recognises complete quoted JSON strings for that check. Actual styling
   statements outside the label remain rejected, including trailing statements.
3. Mermaid's global entity preprocessing changed literal `#65;` into `A` in
   actual SVG output. Standard JSON escaping of the hash preserves the literal
   through that preprocessing stage; the existing JSON parser restores it.
   The required fixture includes numeric/named entity-looking text, quoted
   prose and the directive word. Actual light/dark SVG consumers compare the
   complete original labels and embedded view.

The root executed 65 focused Python cases successfully after the repairs,
with Ruff, ty and basedpyright. One intermediate Python assertion assumed a
particular lexical JSON spelling; it was repaired to check the standard JSON
decoder's complete value instead. The failed attempt remains in the evidence
archive. The inherited anyio deprecation warning remains unsuppressed.

The rebuilt package and strict browser-entry type check pass. Its full Node
coverage gate passes 551 cases, with zero failures, skips or cancellations:
99.10% lines, 92.10% branches and 99.81% functions. Existing 90/85/95 thresholds
are unchanged. This includes all five current SEIPS consumer checks and the
shared-host literal-label regression. No browser ran locally and no geometry
was mocked. Actual current-source hosted browser and full repository gates
remain open. Targeted independent closure of these repairs is recorded by the
receiving owner before publication.

## Three-role source-review closure

The method, safety/evidence and independent engineering/acceptance roles all
closed their findings against repaired candidate
`f82da5fc1a76948cdcb8074cafbc2d2b6c500221`, tree
`3f128b1f73c0e16adbc739b33f561d301c45b39a`. No residual source finding was reported.
The engineering reviewer independently reproduced the two original harmless
literal-text failures; final suite execution was performed by root. These are
separate agent roles, not a claim of independent model families or human
clinical validation.

Current reviewed producer SHA-256:
`8a35a7ceb94ebf26e701b8620d1c9d1d6eed6800e11e982a2d16ba2fa07c4509`.
Current reviewed Python-test SHA-256:
`9f175e52e676301d1fdd843fc7ef5f84b35900d6c5f3f3522be5c5c5b679da3f`.
The published increment includes this receipt only after closure. Actual
current-source hosted browser and full repository qualification remain open;
no issue/track completion, merge, branch pruning or release is inferred.
