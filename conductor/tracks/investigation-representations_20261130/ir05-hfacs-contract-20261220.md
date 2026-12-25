# IR05d: original FAA 2000 HFACS classification overlay

Date: 20 December 2026 (Australia/Brisbane).
Scope: HFACS / issue #172, under Track 18 and catalogue #162.
This leaf adds an attributed fixed-taxonomy projection over the existing
canonical factors. It adds no renderer, extension, registry, canonical schema,
dependency, assessment workflow or automatic classification.

## Exact primary-source profile

The source is Scott A. Shappell and Douglas A. Wiegmann,
[The Human Factors Analysis and Classification System—HFACS](https://rosap.ntl.bts.gov/view/dot/21482/dot_21482_DS1.pdf),
FAA Office of Aviation Medicine report DOT/FAA/AM-00/7, February 2000.
The [FAA issuing-body record](https://www.faa.gov/data_research/research/med_humanfacs/oamtechreports/2000s/2000/0007)
independently identifies the report number, title and month/year. The PDF
title page supplies the authors' spelling used here. Another official copy
is [ROSAP record 15397](https://rosap.ntl.bts.gov/view/dot/15397/dot_15397_DS1.pdf).
All were retrieved or rechecked on 20 December 2026.

The frozen internal profile is hfacs-faa-2000-taxonomy-1. Its suffix versions
this adapter, not a new publisher edition. Figures 2–5 are the classification
source: four levels, four intermediate groups and 17 leaf categories.
The four levels are all retained; none is reduced to a single frontline
error category. Later physical-environment and technological-environment
leaves are not part of this source profile and are rejected.

The source's category names and hierarchy are fixed as follows. The labels
retain the source's US spelling. A dash in the group column means that the
leaf is directly under its level.

| Level ID and label | Group ID and label | Leaf ID | Source leaf label |
| --- | --- | --- | --- |
| unsafe_acts — Unsafe Acts | errors — Errors | decision_errors | Decision Errors |
| unsafe_acts — Unsafe Acts | errors — Errors | skill_based_errors | Skill-Based Errors |
| unsafe_acts — Unsafe Acts | errors — Errors | perceptual_errors | Perceptual Errors |
| unsafe_acts — Unsafe Acts | violations — Violations | routine | Routine |
| unsafe_acts — Unsafe Acts | violations — Violations | exceptional | Exceptional |
| preconditions_for_unsafe_acts — Preconditions for Unsafe Acts | substandard_conditions_of_operators — Substandard Conditions of Operators | adverse_mental_states | Adverse Mental States |
| preconditions_for_unsafe_acts — Preconditions for Unsafe Acts | substandard_conditions_of_operators — Substandard Conditions of Operators | adverse_physiological_states | Adverse Physiological States |
| preconditions_for_unsafe_acts — Preconditions for Unsafe Acts | substandard_conditions_of_operators — Substandard Conditions of Operators | physical_mental_limitations | Physical/Mental Limitations |
| preconditions_for_unsafe_acts — Preconditions for Unsafe Acts | substandard_practices_of_operators — Substandard Practices of Operators | crew_resource_mismanagement | Crew Resource Mismanagement |
| preconditions_for_unsafe_acts — Preconditions for Unsafe Acts | substandard_practices_of_operators — Substandard Practices of Operators | personal_readiness | Personal Readiness |
| unsafe_supervision — Unsafe Supervision | — | inadequate_supervision | Inadequate Supervision |
| unsafe_supervision — Unsafe Supervision | — | planned_inappropriate_operations | Planned Inappropriate Operations |
| unsafe_supervision — Unsafe Supervision | — | failed_to_correct_problem | Failed to Correct Problem |
| unsafe_supervision — Unsafe Supervision | — | supervisory_violations | Supervisory Violations |
| organizational_influences — Organizational Influences | — | resource_management | Resource Management |
| organizational_influences — Organizational Influences | — | organizational_climate | Organizational Climate |
| organizational_influences — Organizational Influences | — | organizational_process | Organizational Process |

The short Figure 4 label Failed to Correct Problem is retained; the report's
body expands that concept to a known problem. The organizational-process
figure label is also retained rather than replacing it with the body's
operational-process heading. This adapter does not reproduce the report's
figures, examples, coding instruments or narrative definitions.

The report is publicly distributed and marked unclassified. That status is
not a blanket licence for later commercial HFACS taxonomies, instruments or
branding. The adapter cites the original report and uses its category names
and containment mapping only. No particular open-content licence, permission
for proprietary adaptations or established clinical applicability is inferred.

## Selection, question and stopping rule

This view answers which selected canonical factors were explicitly mapped
by which author roles to which categories of the original taxonomy, and
where a mapping, supporting statement or category choice remains absent
or unresolved. It represents supplied classification work; it does not
perform an accident investigation, decide causation or score a person.

Select it only when this original classification profile answers an
outstanding investigation question. Existing SEIPS work-system analysis or
AcciMap analysis can remain sufficient. There is no automatic crosswalk
from either method, no requirement to duplicate an existing analysis and no
independent sequence of action or assessment approvals.

Stop adding mappings when the question is answered, when another method is
adequate, or when the supplied material does not justify a category choice.
Retain an unmapped factor or an attributed not_classifiable declaration
instead of filling every category. Empty categories do not prove absence
of a contribution. These are bounded representation rules, not a claim of
method training, clinical qualification or operational acceptance.

The source distinguishes errors from violations; an observed act alone
does not establish deliberate disregard of a rule. This overlay never
creates a violation mapping from the wording or kind of a canonical
statement. Even an explicitly supplied violation-category mapping remains
a named author's candidate or ambiguous classification, with its basis
and limitations visible. It is not a culpability, diagnosis, employment,
responsibility or sign-off decision.

## Minimal canonical overlay

The public API is:

~~~python
project_hfacs(
    record,
    method_spec,
    expected_fingerprint=fingerprint(record),
    data_class="generated_synthetic",
)
verify_hfacs_view(view)
~~~

Admission reuses the safety-work 1.1 canonical validator and expected record
fingerprint. Only generated-synthetic, fully-local records are accepted.
The synthetic-data declaration is not proof of de-identification.

The overlay contains exactly schema_version, problem_statement_id,
factor_ids and mappings. The version is hfacs-faa-2000-1. The problem must
reference a canonical statement; selected distinct factor IDs must
reference canonical factors. Neither reference changes the source kind.

~~~json
{
  "schema_version": "hfacs-faa-2000-1",
  "problem_statement_id": "statement-problem",
  "factor_ids": ["factor-example"],
  "mappings": [
    {
      "factor_id": "factor-example",
      "category_id": "resource_management",
      "author_role_id": "role-reviewer",
      "disposition": "ambiguous",
      "basis_statement_ids": ["statement-basis"],
      "uncertainty": "The supplied accounts do not establish the relevant level."
    },
    {
      "factor_id": "factor-example",
      "category_id": null,
      "author_role_id": "role-facilitator",
      "disposition": "not_classifiable",
      "basis_statement_ids": [],
      "uncertainty": "This author cannot support a category choice from the supplied account."
    }
  ]
}
~~~

Every mapping requires factor_id, category_id, author_role_id, disposition
and basis_statement_ids. Only uncertainty is optional. A factor must be
selected; the author must be a canonical role; basis IDs must be distinct
canonical statements. Unknown or wrong-type references fail.

The permitted dispositions are candidate, ambiguous and not_classifiable.
They are adapter declarations supplied by an author, not response codes
claimed to come from the FAA report. They are separate from canonical
factor status, review state, action lifecycle and any method sign-off.

A candidate or ambiguous mapping requires one exact fixed leaf ID.
category_id is null if and only if disposition is not_classifiable.
That disposition also requires a nonblank uncertainty string as its
supplied reason. An ambiguous mapping without explanatory uncertainty
remains explicitly labelled as supplied ambiguity with no explanation.
A basis list may be empty, but then the display explicitly marks the
declaration as unsupported. Supplied uncertainty must be nonblank bounded
text; absent and null are not interchangeable.

The triple factor_id/category_id/author_role_id is unique within this
snapshot. A duplicate fails without overwriting an earlier declaration.
Different authors may give different dispositions for the same factor and
category. One factor may have several category placements, or have a
placement from one author and a not_classifiable declaration from another.
All such declarations remain separate. The overlay adds no same-author
revision history; the canonical source and input revisions retain history.

An absent mapping is labelled no mapping supplied. It is not an attributed
not_classifiable declaration, an assessment of No, or proof that the factor
is irrelevant. Multiple mappings alone never imply ambiguity; only an
explicit ambiguous disposition creates that marker. Neither multiple rows
nor distinct authors multiply the number of canonical factors or findings.

Unknown fields fail, including caller-supplied taxonomy, categories, parent
edges, culpability, diagnosis, automatic-violation, responsible-actor,
method-approval and sign-off fields. There is no caller graph language,
arbitrary taxonomy engine or London Protocol implementation in this leaf.

## Renderer reuse and visible semantics

The producer reuses factor_identifiers, factor_typed_id and
factor_display_label, plus admit_record, entity_index, flowchart, make_view,
json_object, text and canonical_bytes. It has no new evidence traversal,
layout engine, graph parser or schema. The new module name leaves room for
a later independently reviewed fixed adapter; this implementation contains
HFACS only.

Native Mermaid flowchart supports the needed fixed hierarchy, many-to-many
category placements and complete attribution labels. No custom extension
is necessary. The existing flowchart helper supplies generated node IDs,
literal encoding, accessibility title/description and labelled dotted
arrows. A taxonomy edge means fixed containment. A factor-to-category edge
means a supplied classification. Neither edge asserts a causal influence,
and the four levels are not connected into a new causal chain.

The display retains the problem, all four levels, all four groups and
all 17 leaves even when no factor is selected. Every selected canonical
factor has exactly one node. Its complete label contains the original
statement, kind, uncertainty, state, relevant source context and incident
declared relationships through the shared helper. Withdrawal, excluded or
late sources, rejected factors and contrary evidence are not removed.

Taxonomy nodes are labelled as source labels, not findings. A leaf without
a supplied placement is explicitly marked as having no supplied mapping,
without implying absence of a contribution. Factor labels distinguish
canonical review from HFACS approval. Each mapping edge keeps its
disposition, author role, complete basis-state labels and supplied
uncertainty or abstention reason together. No title or shortened category
label substitutes for that context.

A generated unclassified group appears when any factor has no mapping row
or any author explicitly declares not_classifiable. It is not a fifth
HFACS level. Each missing-mapping edge and explicit abstention edge retains
its own meaning. A mapped factor with another author's abstention still
has one canonical node and displays both positions.

Bindings enumerate only actual drawn nodes:

~~~text
{id, kind, canonical_id, taxonomy_id, parent_id, display_label}
~~~

Kinds are problem, level, group, category, factor and unclassified_group.
The fixed source hierarchy has four level, four group and 17 category
bindings. Only problem and factor nodes have canonical_id. Fixed nodes
carry taxonomy_id; their parent_id is the displayed parent node ID.
A factor has no single taxonomy_id or parent_id because its mappings may
be many-to-many. Generated IDs n0, n1 and so on are separate from all
canonical and taxonomy ID namespaces.

Relationships contain every final displayed edge:

~~~text
{from_id, to_id, meaning, kind,
 factor_id, category_id, author_role_id, disposition, basis_statement_ids}
~~~

meaning is the complete emitted edge label. Kinds are fixed_hierarchy,
mapping, missing_mapping and unclassified_scope. Mapping metadata stays
with its exact edge; non-mapping fields are null or empty except the
factor_id on a missing_mapping edge. These are display relationships,
distinct from canonical relationships retained in the source record.

## Reading, counts and replay

The reading retains the entire admitted canonical_record and the exact
supplied method_spec, including optional-field omission. source_profile
records the original report, authors, edition date, Figures 2–5, official
URL, retrieval date and scoped rights statement. Unselected canonical
entities and original provenance remain in the full reading.

| Reading field | Meaning |
| --- | --- |
| bindings / relationships | Ordered actual display nodes and edges with complete labels and identities. |
| unique_factor_count | Distinct selected canonical factors. |
| mapping_count | All supplied mapping rows, including explicit not_classifiable. |
| placement_count | Rows with a nonnull category, including distinct author placements. |
| mapped_factor_count | Distinct factors with at least one nonnull category row. |
| not_classifiable_mapping_count | Rows explicitly declaring not_classifiable. |
| ambiguous_mapping_count | Rows explicitly declaring ambiguous. |
| unmapped_factor_ids | Selected factors with no mapping row at all. |
| unclassified_factor_ids | Selected factors with no nonnull category row. |
| not_classifiable_factor_ids | Factors with at least one explicit not_classifiable declaration, including a factor another author mapped. |
| ambiguous_factor_ids | Factors with at least one explicit ambiguous declaration; never inferred from row count. |
| unmapped_category_ids | Fixed leaves with no supplied category placement. |

Factor-ID arrays preserve selected-factor order; category-ID arrays preserve
fixed taxonomy order. Count differences describe declarations and
placements, not independent findings or evidence strength.

findings_promoted, causal_effect_estimated, violation_inferred,
responsibility_inferred, diagnosis_inferred, method_approval_inferred and
ambiguity_inferred_from_multiple_mappings are all false.

The envelope method is hfacs and the profile is
hfacs-faa-2000-taxonomy-1. Both full inputs bind its input fingerprint.
verify_hfacs_view reconstructs the complete projection and compares
canonical JSON bytes, including source metadata, graph labels, attributed
relationships, counts and typed state flags. Rehashing an altered envelope
does not make a changed interpretation replay correctly. Replay verifies
consistency with supplied inputs; it does not authenticate an author or
establish that a source assertion is true.

## Bounds and failure behavior

The adapter applies the shared JSON and text limits: ordinary finite
interoperable JSON, valid XML/UTF-8 strings, existing depth/container limits,
1,000,000-byte input/reading limits, 4,096-codepoint complete labels,
160 displayed nodes, 256 displayed edges, 262,144 Mermaid source bytes
and a 2 MiB complete view envelope. Mapping arrays are additionally bounded
by the edge budget before label construction.

There are 26 fixed nodes: one problem and the 25 taxonomy nodes. Each
selected factor adds one node; a generated unclassified group adds one
when needed. There are 25 fixed containment edges. Each supplied mapping
adds one edge, each factor lacking any mapping adds one retention edge,
and the generated group adds one scope edge. All of these count together
toward the shared bounds. Oversized complete labels or graphs fail without
truncating or dropping source context.

The parent structure is trusted fixed data and category endpoints are
validated against its exact leaves. Arbitrary edges and parent references
are rejected, so no separate graph topology engine is introduced.

## Required synthetic fixture and qualification

tests/test_investigation_taxonomies.py provides fixture(), returning the
canonical synthetic record and overlay. The owning agent executes the
producer to generate the required
packages/mermaid-investigation-diagrams/examples/canonical/hfacs_2000.json.
The required-fixture test fails if the committed envelope is absent or
differs from the actual Python projection. It is not hand-written.

The positive fixture has four factors, six attributed mapping rows, five
placements and two mapped factors. It includes an explicit ambiguous
mapping, two authors mapping the same factor/category, an unsupported
empty-basis candidate, two candidate placements without inferred ambiguity,
an explicit not_classifiable reason and an unmapped observed act.
Withdrawn hypothesis and evidence, a late/excluded source, contradictory
context, canonical acceptance/review and a rejected factor remain visible.
The fixture has 31 nodes, 33 edges and 13 unused categories.

Focused cases check the exact 4/4/17 source hierarchy, one canonical node
per factor, full taxonomy retention, duplicate and typed foreign references,
later taxonomy rejection, null/disposition/reason consistency, unsupported
automatic-judgement fields, literal label fidelity, full graph/label/source
bounds, immutable inputs, admission/fingerprint guards and replay of
consistently rehashed semantic mutations. The source hierarchy test uses
an independent fixed transcription rather than importing the producer's
taxonomy constant.

The Node consumer must parse the actual generated source through pinned
native Mermaid and compare every binding label and every edge endpoint
and meaning. It also checks the original category counts and fixture's
identity/missingness/abstention cases. Hosted browser qualification must
inspect actual rendered text, accessible reading/export, keyboard access,
geometry and contrast across maintained themes/projects. Syntax checks
or non-browser parsing do not establish browser geometry.

## Owning-agent execution checkpoint

The owning agent reports 49 focused HFACS pytest cases passed in 5.11
seconds, with the inherited upstream AnyIO pytest deprecation warning.
Ruff formatting was applied, including one import-block spacing repair;
Ruff lint/format, ty and strict basedpyright then passed. No producer
behavior or API change was needed.

The actual Python producer generated and replayed hfacs_2000.json:
31 bindings, 33 relationships, 87,659 bytes. One actual pinned Mermaid
consumer case passed, comparing all complete node labels and edge labels
and endpoints, as well as the fixed hierarchy/count invariants.

Executed SHA-256 identities for the frozen formatted producer, focused
tests and actual generated envelope are:

| Path | SHA-256 |
| --- | --- |
| tools/investigation_taxonomies.py | 8b7a0beeeb664190332e51f7ed964ea1bf71b447308f50714473d9f33bc2f6c1 |
| tests/test_investigation_taxonomies.py | 31df65cddf26879159712baa80dac82250ec31c62545fa414108ef77b0cf1f14 |
| packages/mermaid-investigation-diagrams/examples/canonical/hfacs_2000.json | 8da6edf313ecf72ed9e9028dbe612f9df333b5c38a22253d7033e417573eb753 |

These are the owning agent's scoped source execution results before final
candidate assembly. The root owner will attach exact source identities
and the three-role review disposition to the combined candidate. The
browser spec is authored; genuine hosted browser execution and full
repository gates remain pending. No local browser execution, full-method
acceptance, operational use, issue closure or complete catalogue acceptance
is claimed by this checkpoint. Integration and merging remain with their
existing owners.

## Exact-candidate three-role source review

The assembled candidate `ade8bd76d2a0ada7a870d10591e823edc3fc28b4`
(tree `b1f21cfa8d9364ffb866a5ed773f630bce25e38a`, parent
`bc03c8cb73a02e4ca746cffb28e01caf32cd5646`) received three separate
agent-role approvals: methodological fidelity, safety/evidence boundaries,
and acceptance/maintainability. All six added files, including the required
actual fixture and Node/browser consumers, were reviewed. No concrete
finding remained. These roles are not different model families or human
clinical reviewers; they did not execute the owner-reported tests or a browser.

The source increment is ready for receiving review. Actual current-source
hosted browser and full repository gates remain open, so the method and
catalogue checkboxes remain incomplete. That bounded qualification releases
the single source-implementation slot for the subsequent London Protocol
leaf; it does not authorise operational use, merging, pruning or release.
