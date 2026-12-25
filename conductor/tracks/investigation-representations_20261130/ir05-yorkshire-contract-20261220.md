# IR05b: Yorkshire practical-checklist mapping

Date: 20 December 2026 (Australia/Brisbane).
Scope: Yorkshire / issue #166, under Track 18 and catalogue #162.
This leaf adds a source-bound projection and tests, with no new renderer,
extension registry, dependency, clinical rule or workflow requirement.

## Exact source profile

The source is the Improvement Academy's two-page
[Yorkshire Contributory Factors Framework practical checklist](https://improvementacademy.org/wp-content/uploads/2022/02/Yorkshire-Contributory-Factors-Framework-Checklist.pdf),
read as text and visually checked on 20 December 2026. It has five groups
and 15 categories, with Yes / Maybe / No responses and room for notes.
No publisher edition or publication date is stated. The URL's 2022/02
directory is not treated as an edition or publication date.

The footer permits adaptation and sharing with acknowledgement to the
Yorkshire and Humber Improvement Academy. It also names Bradford Teaching
Hospitals NHS Foundation Trust and Creative Commons without specifying a
licence variant. Attribution is retained; no particular CC licence is invented.

The internal profile ID is ycff-improvement-academy-checklist-1. The suffix
versions this adapter's source mapping, not the publisher's document.
The original research framework's 19-category figure and the portable
guide's four-level/16-category adaptation are different profiles.
They are not silently relabelled as this checklist.

The practical checklist's category mapping is fixed:

| Group | Stable category ID | Source category label |
| --- | --- | --- |
| Situational Factors | team_factors | Team factors |
| Situational Factors | individual_staff_factors | Individual staff factors |
| Situational Factors | task_characteristics | Task characteristics |
| Situational Factors | patient_factors | Patient factors |
| Local Working Conditions | workload_staffing | Workload and staffing issues |
| Local Working Conditions | leadership_supervision_roles | Leadership, Supervision and Roles |
| Local Working Conditions | drugs_equipment_supplies | Drugs, Equipment and Supplies |
| Organisational Factors | physical_environment | Physical environment |
| Organisational Factors | support_other_departments | Support from other departments |
| Organisational Factors | scheduling_bed_management | Scheduling and Bed Management |
| Organisational Factors | staff_training_education | Staff training and Education |
| External Factors | equipment_supplies_drugs_design | Design of Equipment, Supplies and Drugs |
| External Factors | national_policies | National policies |
| Communication and Culture | safety_culture | Safety culture |
| Communication and Culture | verbal_written_communication | Verbal and Written communication |

Only the category labels and group mapping are used. The worksheet,
examples and clinical prompts are not reproduced.

## Question, selection and stopping

This view answers which selected canonical factors an author mapped to this
checklist's categories, which category responses were supplied, and where
responses, evidence or mappings remain missing or disputed. It neither
classifies factors automatically nor estimates their causal contribution.

Select it when that checklist answers an outstanding investigation question.
Existing London Protocol analysis can remain sufficient. No second
classification, SAC threshold or jurisdiction-specific recommendation is
imposed. Reusing an existing factor requires an explicit supplied mapping;
the renderer does not infer a crosswalk from words or from another taxonomy.

Stop adding mappings when the stated classification question has been
answered or the supplied evidence does not support a further classification.
Retain unclassified factors, unassessed categories and differing accounts.
A No response is an attributed response, not proof that the category played
no role. These are representation/selection rules, not an independent
clinical qualification of either method.

## Canonical overlay and attribution

project_yorkshire(record, method_spec, expected_fingerprint=..., data_class=...)
uses the existing safety-work 1.1 admission and fingerprint contract.
Only generated-synthetic, fully-local records are admitted. Canonical schema,
lifecycle, global identity and typed-reference checks remain shared.

The overlay requires schema_version, problem_statement_id, factor_ids and
memberships; assessments is optional. No other top-level field is admitted.

~~~json
{
  "schema_version": "yorkshire-checklist-1",
  "problem_statement_id": "statement-problem",
  "factor_ids": ["factor-example"],
  "memberships": [
    {
      "factor_id": "factor-example",
      "category_id": "team_factors",
      "basis_statement_ids": ["statement-basis"]
    }
  ],
  "assessments": [
    {
      "category_id": "team_factors",
      "author_role_id": "role-reviewer",
      "state": "maybe",
      "basis_statement_ids": ["statement-basis"],
      "uncertainty": "The supplied accounts remain unresolved."
    }
  ]
}
~~~

The problem references a canonical statement without changing its kind.
Selected factor IDs are distinct canonical factors. Memberships reference a
selected factor and one fixed checklist category; the pair is unique.
Their optional basis_statement_ids contain distinct canonical statement IDs.

Assessment rows require category_id, author_role_id, state and
basis_statement_ids. The author must be a canonical role. State is exactly
yes, maybe, no or unassessed. A supplied uncertainty is nonblank bounded text.
Basis IDs must be canonical statements; an empty list is allowed and is
visibly labelled as no assessment basis supplied.

One response per author role/category is accepted in this snapshot.
A duplicate pair fails rather than overwrite an earlier response. Responses
from different roles coexist, including direct disagreement. This overlay
does not model a same-author response history; dated source records and
separate input revisions retain that context.

Unassessed is an adapter representation of missing assessment, not an
additional checkbox claimed to be on the source worksheet. Explicit
unassessed responses retain their author and any supplied basis. A category
with no response is labelled unassessed: no assessment supplied. Neither
absence nor an empty category becomes No. A factor mapping never creates
a Yes response.

The exact supplied overlay is retained, including optional-field omission.
For example, absent assessments and an explicit empty list have equivalent
display semantics but different input identities.

## Reuse, visible meaning and reading

This module consumes factor_identifiers, factor_typed_id and
factor_display_label, the behavior-preserving public aliases of the existing
factor helpers. It also reuses admit_record, entity_index, flowchart,
make_view and canonical_bytes. It has no layout engine, generic graph parser
or independently implemented evidence traversal.

The sole presentation is the existing native Mermaid flowchart. It shows all
five groups and all 15 categories, even when no factors or responses are
supplied. Each selected canonical factor has one node. Multiple membership
edges connect that node to the supplied categories. Taxonomy edges and
mapping edges are labelled; none establishes causation.

Each factor label includes its canonical statement, state, uncertainty,
source context and incident declared relationships through the existing
helper. Membership-basis context is displayed once per distinct supplied
basis on that factor, while each mapping edge identifies its own basis IDs.
The exact per-category membership remains in the overlay and the graph's
relationship record.

Each category label retains every supplied assessment, author role, complete
basis-state label and uncertainty. Distinct non-unassessed responses produce
the neutral marker different supplied assessments; no combined judgement.
All individual responses remain visible; there is no vote, score or
preferred account. An explicit No with no basis remains an unsupported
attributed No, with its lack of basis visible.

Unclassified factors retain their original factor node and connect to a
generated group labelled as lacking a supplied checklist mapping. That
group is not part of the fixed taxonomy. Withdrawn, rejected, uncertain and
contradictory material is retained; no statement or factor is promoted.

The reading contains:

| Field | Meaning |
| --- | --- |
| canonical_record | The complete admitted record, including unselected entities, original evidence content, timestamps, rationales and provenance. |
| method_spec | The exact supplied overlay. |
| source_profile | Fixed source URL, internal profile ID, unknown publisher version/date, snapshot date, acknowledgement and scoped rights notice. |
| bindings | Ordered entries for every displayed node, including all fixed categories. |
| relationships | Display-graph edges, each with from_id, to_id, meaning and basis_statement_ids. These are distinct from canonical evidence relationships in the record. |
| unique_factor_count | Number of selected distinct canonical factors. |
| placement_count | Number of supplied memberships; a repeated factor remains one factor. |
| classified_factor_count | Number of selected factors with at least one membership. |
| unclassified_factor_ids | Selected factors with no membership, in supplied order. |
| assessment_count | Number of supplied attributed assessment rows. |
| missing_assessment_category_ids | Categories with no assessment row; explicit unassessed responses are distinguishable. |
| differing_assessment_category_ids | Categories with more than one distinct yes/maybe/no response. This flags different supplied responses without declaring a causal contradiction or resolving them. |
| findings_promoted / causal_effect_estimated | Both false. |

Every binding has id, kind, canonical_id, group_id, category_id and
display_label. Kinds are problem, group, category, factor and
unclassified_group. Generated IDs are n0, n1 and so on, in display order;
source IDs never become Mermaid node syntax. Only real canonical entities
have canonical_id. Fixed group/category nodes carry their profile IDs.
A factor has no single category_id because its memberships are many-to-many.

The shared literal encoder preserves complete Unicode labels and encodes
control syntax, including the colon case measured in the pinned Mermaid
entity preprocessor. Text is not shortened to fit a picture. The shared
host supplies accessible reading/export and renderer configuration.

## Bounds and exact replay

Shared limits apply: valid finite/interoperable JSON, XML/UTF-8 strings,
the existing depth/container and byte limits, 4,096-codepoint full labels,
160 displayed nodes, 256 graph edges, 262,144 source bytes, and the 2 MiB
view envelope. Membership arrays are additionally bounded by the shared
edge budget and assessment arrays by the shared node budget before label
construction. An oversize complete label or graph fails without dropping
material.

The displayed graph has 21 fixed nodes (problem, five groups and 15
categories), plus each selected factor and one generated group when any
factor is unclassified. Its edges are the 20 fixed taxonomy links, supplied
memberships and explicit unclassified-retention links. There is no user
parent/edge topology: unsupported parent or arbitrary-edge fields fail,
so a separate graph-cycle engine is unnecessary.

The view's method is yorkshire and its profile is
ycff-improvement-academy-checklist-1. The input fingerprint binds the full
record and exact overlay. verify_yorkshire_view reconstructs the complete
view and compares canonical JSON bytes, including source-profile metadata,
labels, counts, graph relations and typed state flags. Merely recomputing
transport checksums does not validate a changed interpretation. This does
not authenticate an author or prove that a supplied assertion is true.

## Required qualification evidence

tests/test_investigation_yorkshire.py supplies fixture(), returning the
original synthetic record and overlay for the required
examples/canonical/yorkshire.json envelope. The root owner generates that
envelope by executing the adapter. The committed-fixture regression fails
if it is absent or does not replay; an envelope is not hand-written.

The positive fixture includes one factor mapped to two categories, yes/no
responses from different roles, a maybe response linked to a withdrawn
hypothesis, an explicit unassessed response, missing assessments, withdrawn
contrary evidence, a late/excluded source and a rejected unclassified
factor. It preserves one factor node per canonical identity.

Focused regressions cover typed and foreign references; exact profile and
row shapes; incomplete and duplicate assessments; non-enum/boolean/missing
response values; unsupported parent/self-edge input; duplicate mappings and
basis references; missing versus explicit unassessed/No; full category
retention; exact node/edge boundaries; literal/source/label bounds; record
admission and detachment; and checksum-consistent semantic tampering.

The common consumer tests must inspect every complete binding label,
five groups, 15 categories, many-to-many identity, disagreement and missing
assessment markers. Browser qualification must render the actual pinned
Mermaid output and check geometry, text fidelity, contrast, keyboard access,
accessible alternatives and standalone export across maintained projects
and themes.

This contract is not an execution receipt. Focused/full Python checks,
Node/browser qualification and the three-role disposition are recorded by
the root owner against the frozen combined candidate. No source-only result
closes #166, the full factor family, or the catalogue.

## Owning-agent execution receipt

The actual Python adapter generated and replayed yorkshire.json: 24 displayed bindings, with a maximum complete label of 1,218 codepoints. It retains five groups, fifteen categories, two distinct factors, two placements of one classified factor, one rejected unclassified factor, five attributed assessments, eleven categories without an assessment and a direct team-category disagreement.

Focused execution passes 44 Yorkshire pytest cases and 45 existing Ishikawa cases after exposing the three behavior-preserving shared helper aliases (89 distinct cases in this run). Ruff lint/format and ty pass. Strict basedpyright initially found an untyped empty-list literal in a test mutation table; the table now has an explicit JsonObject type, with no changed mutation values or weakened diagnostics. Basedpyright then passes with zero errors or warnings; the repaired mutation test was rerun separately and is not counted as a new case. The documented upstream AnyIO pytest deprecation warning remains. This scoped temporary Python environment is not full locked repository validation.

The actual pinned Mermaid consumer validates the generated envelope and source admission, then parses the flowchart and compares every full node label against the Python reading. This new Node test passes, with no skips. It also independently requires all five groups/fifteen categories, one node per canonical factor and the expected disputed/missing/unclassified case. Existing host production code is unchanged; the previous 544-case host/extension coverage run remains historical evidence for its recorded source, not a fresh whole-package run of this increment.

The new hosted browser spec requires the generated fixture, compares every complete visible binding with whitespace-only layout normalization, retains source/metadata/reading equality and keyboard access. The existing common canonical suite discovers it for actual geometry, contrast, scrolling and standalone export/reimport checks. Browser-test syntax checks pass, but genuine hosted browser execution remains pending. No local browser was run or hosted guard bypassed.

Executed SHA-256:
- tools/investigation_factors.py: cb3d220318acc9e5a394ca24b78409c7843f9f9d27d58394d5dcc3b09a3b98ca
- tools/investigation_yorkshire.py: e6e3d4c209ac2745858be3eda482363f465f47cd1b9e3d79425588e80f12f6cc
- tests/test_investigation_yorkshire.py: 3ed12e6476b3c47d83900fcd87ca7f9f3577ac1215e955dd7c92d49021cf19a6
- packages/mermaid-investigation-diagrams/examples/canonical/yorkshire.json: 52194dcbe14fe2be893c94ab8c610ae62108d6b96de7106df0b9e7be90463177

Separate method/source, safety/evidence and implementation/acceptance review roles approved candidate 1e7a9c88ed268033b03208b449f9abf05752555b with no remaining source findings. They also confirmed that the common factor change consists only of aliases to identical functions. These are separate agent reviews, not independent model families or human validation. This receipt does not assert browser, full-method or operational acceptance. No canonical schema or shared registry changes; integration and merging remain with their owners.
