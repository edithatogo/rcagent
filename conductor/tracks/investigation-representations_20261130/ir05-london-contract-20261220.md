# IR05e: London Protocol 2024 accounts and factor projection

Date: 20 December 2026 (Australia/Brisbane).
Scope: London Protocol / issue #173, under Track 18 and catalogue #162.
Upstream representation discussion:
[Mermaid #8839](https://github.com/mermaid-js/mermaid/issues/8839).
This leaf adds a bounded source projection over canonical interview reviews,
statements, roles, factors and relationships. It adds no interview, action,
consent, access or approval workflow.

## Primary source, edition and rights

The profile uses Charles Vincent, Sally Adams, Tommaso Bellandi, Helen
Higham, Philippe Michel and Anthony Staines,
[Systems Analysis of Clinical Incidents: The London Protocol 2024](https://qualitysafety.bmj.com/content/qhc/34/6/413/DC1/embed/inline-supplementary-material-1.pdf?download=true).
This author supplement is attached to the 2025 article
[Systems analysis of clinical incidents: development of a new edition of
the London Protocol](https://doi.org/10.1136/bmjqs-2024-017987),
BMJ Quality & Safety 34:413–420. The supplement's edition is 2024;
the host article's publication year is not a different protocol edition.
Source content and metadata were checked on 20 December 2026.

The supplement's title page explicitly states CC BY-NC-SA 4.0, attribution
and no commercial re-use. That statement applies to the cited supplement;
it is not replaced with a host-article licence or extended to other material.
The implementation cites the category headings and expresses independently
written representation rules. It does not reproduce the figures, interview
instrument, examples or the full protocol. It makes no broader permission
or licence claim.

The frozen internal profile is london-protocol-2024-accounts-1. The suffix
versions this adapter, not the publisher's protocol. The category labels
come from Figure 2, printed page 13:

| Stable category ID | Exact Figure 2 heading |
| --- | --- |
| patient_factors | Patient Factors |
| individual_staff_factors | Individual (staff) Factors |
| task | Task |
| team_factors | Team Factors |
| work_environmental_factors | Work Environmental Factors |
| electronic_information_systems_technology | Electronic Information Systems and Technology |
| organisational_management_cultural_factors | Organisational, Management and Cultural Factors |
| institutional_context_factors | Institutional Context Factors |

Figure 2 says Task; it is not silently replaced with another figure's
Task Factors or the historical Task and technology category. The eight
headings are fixed in this profile. Their illustrative examples are not
a mandatory or exhaustive leaf taxonomy: section 4.3 allows additional
specific factors arising from a review. Those remain ordinary canonical
factors, not new registry entries.

The separately owned
skills/rca-investigation/references/methods/london-protocol.md explicitly
describes the 1998/2004 seven-category guide and includes causal-tree
wording. It remains untouched and is not relabelled as the 2024 source.
This adapter creates no asserted causal tree.

## Method question, selection and human boundaries

The source distinctions implemented here are account attribution, explicit
questions, retained disagreements, supplied factor classification and
recognition of good care, recovery and support context. The relevant
source sections are 4.1–4.3, 6, 7.2–7.5 and 8. They support retaining
different perspectives and both strengths and problems. A care-management
problem need not have affected this patient's eventual outcome, so this
profile does not require an outcome or causal edge before displaying a
supplied problem.

| Remaining investigation question | Bounded selection |
| --- | --- |
| Which participant account, question, care/recovery observation or conflicting perspective informs an analysis? | This London overlay can retain those references and classifications. |
| Is an existing category assessment or factor mapping already sufficient? | The existing Yorkshire practical-checklist view may suffice; London is not a required second analysis. |
| Is the question about work-system configuration, control structures or uncertain chronology? | Reuse the relevant SEIPS, AcciMap or timeline profile rather than infer those semantics from London links. |
| Is the question who may receive real source material, whether consent exists or whether a review is privileged or approved? | This synthetic local representation does not determine that; existing human and governance processes retain ownership. |

Choosing a diagram or analytical method does not approve a review process.
A completed canonical interview and an accepted canonical source do not
approve an account, participant association, mapping or method. A supplied
classification is not a clinical finding, diagnosis, responsibility,
culpability, employment or sign-off decision.

The source does not provide a universal stopping rule for the review
boundary. The human team must balance scope, unanswered questions and the
likely value of further information. This adapter does not invent a
required interview duration, number of interviewers, phase-completion
rule or mandatory duplicate review. Retain missing associations, unknown
support needs and unresolved alternatives instead of filling them.

Before real use, appropriate people must separately address access and
privilege, disclosure and review arrangements, participant wishes and
timing, support needs, cultural participation and human interpretation.
Those are documented boundaries, not new state fields that this renderer
can approve. A role label does not establish consent, cultural authority,
identity, permission to publish or a confidentiality guarantee. The
later participation/access work retains responsibility for audience
filtering; this leaf is not an audience-release projection.

## Public API and minimal overlay

~~~python
project_london(
    record,
    method_spec,
    expected_fingerprint=fingerprint(record),
    data_class="generated_synthetic",
)
verify_london_view(view)
~~~

The producer reuses canonical safety-work 1.1 admission and expected
fingerprint checks. Input must declare generated-synthetic origin and
fully_local privacy mode. The declaration is not proof of de-identification.
This profile does not support real clinical, employee or participant data.

The overlay contains exactly these nine fields:

~~~json
{
  "schema_version": "london-2024-1",
  "problem_statement_id": "statement-focus",
  "interview_review_ids": ["review-interview"],
  "accounts": [
    {
      "statement_id": "statement-account",
      "participant_role_id": null,
      "attribution_basis_statement_ids": []
    }
  ],
  "questions": [
    {
      "id": "question-example",
      "text": "What remains unclear in this synthetic account?",
      "interview_review_id": "review-interview",
      "author_role_id": "role-reviewer",
      "response_statement_ids": []
    }
  ],
  "context_statement_ids": ["statement-good-care", "statement-support"],
  "factor_ids": ["factor-example"],
  "memberships": [
    {
      "factor_id": "factor-example",
      "category_id": "team_factors",
      "author_role_id": "role-reviewer",
      "basis_statement_ids": ["statement-account"],
      "uncertainty": "The supplied accounts do not establish the interpretation."
    }
  ],
  "alternatives": []
}
~~~

The problem_statement_id is a focus reference to an existing statement;
its original kind is retained. Selected interview IDs must be canonical
reviews of review_type interview. Their original status, reviewer roles
and statement references remain unchanged. Planned, in-progress, complete
and withdrawn are source states, not gates that approve the interpretation.

### Accounts and source attribution

Each account requires statement_id, participant_role_id and
attribution_basis_statement_ids. The statement must retain canonical kind
reported_account. A recollection rewritten to observed_fact or finding
is rejected on this account path.

participant_role_id is either an explicit canonical role or null.
Null means that no participant association was supplied. The canonical
provenance.author_role_id is the stored record author and can be the
recorder; it is never substituted for the participant. Interview
reviewer_role_ids are not participant identities either. One supplied
participant association is supported per account in this bounded snapshot;
joint or unresolved attribution can remain null.

Attribution-basis IDs must be distinct canonical statements. An empty
basis is allowed and visibly labelled unsupported or unspecified. A
nonnull association with a basis still does not authenticate identity or
establish consent. The exact participant association and its basis are
retained in the bound overlay.

Written recollections and other reported accounts may be selected without
an interview. Such an account explicitly says No selected interview
association and is retained without creating a review, interview edge or
interview status. Its source need not have source_type account: a
canonical reported_account can originate in a record or transcript excerpt.
If several selected interviews reference the same statement, the graph
retains one account node with several canonical interview-reference edges.

Every selected account displays its exact stored text and complete
canonical provenance JSON, including source, author, recorded time,
review state and any reviewer, review time, transformation, model
involvement or provenance fingerprint. The separate supplied participant
association remains visible beside that stored provenance. Preserving
stored wording is not a claim that a transcript is authenticated or that
the account is true.

### Questions and supplied response associations

Each question requires a separate method-namespace id, literal text,
interview_review_id, author_role_id and response_statement_ids.
Question IDs are unique within the overlay and can coincide with a
canonical ID without sharing a display node. The question's author is an
explicit typed role; it is not inferred from review membership.

The referenced interview must be selected. Every supplied response ID
must be a selected reported account and a statement reference in that
exact canonical interview. An account in another interview, or an
unassociated written account, cannot be silently attached as its response.

A question with an empty response list remains visible even when the
interview is complete. Its label states that no response association was
supplied in this overlay and actual answer status is unknown. A nonempty
response list is an authored association, not proof that the question was
asked, an answer was accepted or the account resolves the issue.

### Context, factors and category membership

context_statement_ids selects existing non-account statements. It can
retain source strengths, care problems, recovery observations, support
needs or limitations without adding another clinical classification.
Reported accounts must use the explicit attribution path above.
Duplicate IDs, or overlap between context, account and primary focus
selections, fail instead of duplicating or shadowing a canonical statement.

factor_ids selects distinct canonical factors. All existing kinds remain
available, including protective and barrier factors; source statuses and
underlying statement kinds remain unchanged. A factor backed by a
strength does not become demonstrated protection or implemented support.

Each membership requires factor_id, category_id, author_role_id and
basis_statement_ids; only uncertainty is optional. The factor must be
selected, category must be an exact Figure 2 ID, author must be a canonical
role and basis IDs must be distinct canonical statements. Supplied
uncertainty must be nonblank bounded text. Empty basis is visibly an
unsupported declaration; absent uncertainty is not certainty.

The factor/category/author triple is unique in this snapshot. Different
authors' mappings coexist. One factor can have several category placements
while retaining one canonical factor node. There is no automatic crosswalk
from Yorkshire, SEIPS, HFACS or the historical London guide. Category
placement never approves the method or promotes the factor to a finding.

### Alternatives and canonical relationships

Each alternative requires from_id, to_id, author_role_id and
basis_statement_ids; uncertainty is optional. Both endpoints must be
distinct selected accounts together, or distinct selected factors together.
The unordered endpoint pair plus author is unique, so reversing a pair
does not evade duplicate detection. Different authors remain separate.

Alternative links mean a supplied comparison of accounts or explanations.
They add no canonical contradicts or supports relationship and establish
no preferred account, chronology, causal direction, consensus or source
independence. Their arrow orientation is presentation only.

Existing canonical relationships whose endpoints are drawn are displayed
with their original declared relation, endpoint IDs, complete supplied
rationale and original relationship-array index. Source context involving
other endpoints remains visible through the common factor/context helper
and complete canonical reading. No contrary or withdrawn declaration is
removed to make the analysis look consistent.

Unknown fields fail. There are no consent, identity-verification, privilege,
audience-release, causal-order, preferred-account, approval or resolution
commands in the overlay. The original canonical review and action
workflows remain the only source of those existing records.

## Shared renderer and display contract

This producer uses factor_identifiers, factor_typed_id,
factor_display_label, admit_record, entity_index, flowchart, make_view,
json_object, text and canonical_bytes. Its small adapter logic validates
the fixed source profile and binds the explicit overlay; it is not a
second graph, evidence, interview or time engine.

The existing native Mermaid flowchart can show all required categories,
many-to-many classifications, source accounts, review references, questions,
context and explicitly labelled alternatives. No custom extension is
necessary. Native mindmap is available generally but would lose the
shared-node and cross-reference structure needed here. No new parser,
shared registry, template registry or canonical schema is changed.

All eight categories remain visible, including those with no supplied
placement. An unused category is not a negative finding. A factor with no
membership links to a generated unclassified group, which is not a ninth
source category. Full labels use the existing literal encoder and are
not shortened to fit a diagram.

Every actual drawn node has a binding:

~~~text
{id, kind, canonical_id, taxonomy_id, question_id,
 participant_role_id, display_label}
~~~

Kinds are problem, category, interview, account, question, context, factor
and unclassified_group. Canonical IDs appear only on actual canonical
entities. Category nodes have taxonomy_id. Question nodes have question_id,
not canonical_id. participant_role_id is meaningful only on account
bindings and is null when unspecified. Generated n0, n1 and subsequent
IDs are separate from source and method namespaces.

Every actual displayed edge has:

~~~text
{from_id, to_id, meaning, kind,
 from_canonical_id, to_canonical_id, author_role_id,
 basis_statement_ids, category_id, question_id,
 canonical_relationship_index}
~~~

meaning is the complete emitted label. The edge kinds are:

| Kind | Declared meaning |
| --- | --- |
| category_scope | Fixed source-category scope; no causal relation. |
| interview_scope | Selection of an existing interview review. |
| source_account | The selected canonical interview references this statement. |
| question_scope | A supplied question associated with an interview. |
| question_response | A supplied account-response association. |
| context_scope | Selection of an existing contextual statement. |
| factor_statement | The canonical factor's existing statement reference, when that statement is also drawn. |
| candidate_factor_mapping | An author's supplied factor/category placement and complete basis. |
| candidate_factor_basis | A displayed statement selected as basis for that placement; no additional canonical support claim. |
| unclassified_scope / missing_mapping | A selected factor has no category membership supplied. |
| canonical_relationship | An unchanged original relationship declaration between displayed canonical endpoints. |
| alternative | An attributed comparison without preference, order or inferred contradiction. |

The common host supplies accessible reading, export and renderer
configuration. Source/graph labels and accessible alternatives must remain
consistent with the same generated envelope.

## Reading and exact replay

The reading includes the complete admitted canonical_record, exact
method_spec, source_profile, bindings and relationships. Original
unselected entities, provenance, source contents, lifecycle history and
declared relationships remain in the canonical record. This is a full
synthetic local reading, not an audience-filtered release.

| Reading field | Meaning |
| --- | --- |
| unique_factor_count | Distinct selected canonical factors. |
| placement_count | Supplied category membership rows. |
| classified_factor_count | Distinct factors with at least one membership. |
| unclassified_factor_ids | Selected factors without a membership, in selection order. |
| unmapped_category_ids | Fixed categories without a supplied placement. |
| interview_count / account_count / question_count / context_statement_count | Selected review, distinct account, supplied question and selected context counts. These are not independent witness counts. |
| alternative_count | Supplied alternative-pair/author rows. |
| canonical_relationship_count | Displayed original relationship rows, not independent proof or evidence weight. |
| questions_without_supplied_response_ids | Question IDs with no response association supplied; actual answer status remains unknown. |
| unattributed_account_statement_ids | Accounts with null participant association. |
| unassociated_account_statement_ids | Accounts absent from every selected interview's statement references. |
| unsupported_attribution_account_ids | Nonnull participant associations with no attribution basis supplied. |
| unsupported_membership_count / unsupported_alternative_count | Rows whose supplied basis list is empty. |

The non-promotion flags remain false: findings_promoted,
causal_effect_estimated, chronology_inferred, preferred_account_inferred,
participant_identity_verified, consent_inferred, access_permission_inferred,
privilege_inferred, cultural_approval_inferred, support_completion_inferred,
method_approval_inferred, process_approval_inferred and
audience_release_authorized. They state this projection's limits; they
do not implement a separate workflow.

The envelope method is london_protocol and its profile is
london-protocol-2024-accounts-1. Both complete inputs bind the input
fingerprint. verify_london_view reconstructs the whole projection and
compares canonical JSON bytes, including source metadata, exact text,
all graph relations, counts and typed flags. Recomputing transport
checksums cannot validate a changed interpretation. Replay verifies
consistency with supplied inputs, not the truth of an assertion or
authority of an author.

## Bounds and failure behavior

Shared admission preserves ordinary finite interoperable JSON, valid
XML/UTF-8 strings, existing depth/container bounds, 1,000,000-byte
input/reading limits, 4,096-codepoint complete labels, 160 nodes,
256 displayed edges, 262,144 Mermaid source bytes and a 2 MiB view envelope.
Reference/node arrays are bounded by the shared node budget; membership
and alternative arrays are bounded by the edge budget before construction.

There are nine fixed nodes: the focus and eight categories. Selected
interviews, accounts, questions, contexts and factors each add their own
node. A generated unclassified group adds one when needed. All interview
statement references, question-response associations, classification basis
links, existing canonical relationships, alternatives and retention links
count together toward the edge budget. The producer checks the combined
graph before full label construction and the shared renderer checks it
again.

A complete label, source or graph that exceeds a bound fails. The producer
does not shorten participant wording, omit provenance, delete contrary
material or invent an interview to make a view fit. The appropriate
response is an explicitly smaller source selection with unchanged claims.

## Required fixture and acceptance cases

tests/test_investigation_london.py supplies fixture(), which returns the
canonical synthetic record and exact overlay. The owning agent executes
project_london to generate the required
packages/mermaid-investigation-diagrams/examples/canonical/london_2024.json.
The committed-fixture test fails if the envelope is absent or does not
match actual Python output. An envelope is not hand-written.

The positive fixture contains three reported accounts: two conflicting
interview accounts and an independent written account without an interview.
One explicit participant differs from the canonical recorder. Two
participant associations remain null, including one whose stored author
role itself is named as a participant; that name does not fill the missing
association. One interview is complete yet has a question with no supplied
response association. A withdrawn interview/account, accepted source
review, excluded/late source and contrary evidence remain visible.

The fixture also includes a protective factor with a strength statement,
recovery context and explicit unknown support/access/cultural/privilege
wording. Four canonical factors have four placements, with one factor in
two categories and one unclassified factor. Two attributed alternatives
and four original displayed canonical relationships remain distinct.
It has 25 nodes, 36 edges and four unused categories.

Focused regressions cover the exact Figure 2 profile, preserved account
wording and every provenance field, separate recorder/participant
attribution, unassociated written accounts, a shared account in multiple
interviews, question-ID namespace separation, complete-review/missing-link
independence, different authors, neutral alternatives, protective/recovery
context and non-promotion. Negative cases cover typed and dangling
references, wrong source kinds, duplicates, selection overlap, incorrect
interview-response membership, historical taxonomy substitution and
unsupported permission or resolution fields.

Boundary cases exercise the combined 160-node and 256-edge limits,
including canonical and alternative edges, complete labels, source-byte
expansion, bounded arrays, immutable inputs and exact replay after
consistently rehashed semantic mutations. The required browser fixture is
compared with the actual producer, not a parallel handwritten description.

The native consumer must compare every actual node label and every
displayed edge label/endpoint with the generated reading. Hosted browser
qualification must inspect actual rendering, geometry, contrast,
keyboard access and the accessible reading/export across maintained
themes and projects. Parser and type-check passes do not establish
browser geometry or operational qualification.

## Execution checkpoint and ownership

The root owner generated and replayed the current london_2024.json from
the repaired producer: 25 nodes, 36 edges and 169,935 bytes. The repairs
retain written accounts independently of interviews and use a neutral
missing-response-association field and label. The fixture factory did
not change when the complete regression suite was added.

The complete focused Python run passed 85 London cases in 10.81 seconds,
with the inherited upstream AnyIO pytest deprecation warning. Ruff
lint/format and ty passed. Strict basedpyright then identified an untyped
empty-list literal in the combined graph-budget test; the root owner
supplied an explicit JsonObject annotation for that local test value,
without changing behavior or suppressing diagnostics. Basedpyright then
reported zero errors, warnings or notes; the affected budget case passed
again in 1.08 seconds and Ruff lint/format passed. That recheck is not
an additional distinct test case. The preceding ty pass predates this
test-only annotation repair.

The actual native Mermaid consumer passed complete label/edge and source
invariant checks. A fresh full Node package gate then passed 553 cases,
with zero failures, skips or cancellations, in 67,698.630699 ms. Reported
coverage was 99.10% lines, 92.10% branches and 99.81% functions, against
unchanged 90/85/95 thresholds. The fresh TypeScript build and strict
browser-entry typing passed.

Executed SHA-256 identities supplied by the root owner are:

| Path | SHA-256 |
| --- | --- |
| tools/investigation_london.py | f42893dc9646fc41a68e086629dbda1000c340fca602aca4c5255bf1ad84375c |
| tests/test_investigation_london.py | ae301ead5067a85cc06e1706d503b69d3b7fc799d037972cda0811fc9abaf3f7 |
| packages/mermaid-investigation-diagrams/examples/canonical/london_2024.json | ce1fb67020d7dbc1a2cc05ab217beb96dd1169015f9a5937956a2e55537622e9 |

Those are owning-agent execution reports for the recorded source state,
not test executions performed by this authoring agent. The independent
three-role disposition against the assembled exact candidate remains
pending and belongs to the root's frozen-candidate receipt.
The browser spec is authored; genuine hosted browser and full repository
gates remain pending. No local browser run, permission bypass, clinical
acceptance, operational release or closure of #173/#162 is claimed here.

Only the new London producer, focused tests and this contract are owned
by this leaf. The historical portable guide, shared registries and
canonical schemas remain with their existing owners. Integration,
merging and publication remain with the designated agents.

## Exact-candidate three-role source review

The assembled candidate `a663da5256512797fcfd978b67bea81b33fa6007`
(tree `fe9cc51f3ad5f9be8bcfa5046b609c8f0a9bf7f5`, parent
`cb0ca309dd61ae7ae3b3a1a19d698b2d0e85c546`) received three separate
agent-role approvals: methodological fidelity, safety/evidence boundaries,
and acceptance/maintainability. All six added files were reviewed, including
the actual generated fixture and both consumer specifications. Both P2
findings were closed: independent written accounts need no invented
interview, and missing response associations establish no answer status.
No residual concrete finding remained.

Reviewers inspected source and committed fixtures; they did not execute
the owner-reported tests or a browser. These roles are not independent
model families or human clinical validation. Actual current-source hosted
browser and full repository gates remain pending, so no complete-method
or catalogue acceptance is claimed. This bounded source checkpoint releases
the single implementation slot for IR06 defence-layer work. Integration,
merging, pruning and release remain outside this task's ownership.
