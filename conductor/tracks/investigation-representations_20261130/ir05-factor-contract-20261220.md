# IR05a: canonical Ishikawa factor placement

Date: 20 December 2026 (Australia/Brisbane).
Scope: Ishikawa only, under Track 18's factor-method work package.
This contract does not implement or qualify Yorkshire or SEIPS.

## Method and source profile

[ASQ, Fishbone](https://asq.org/quality-resources/fishbone), reviewed October
2024 and checked 20 December 2026, describes a problem statement, useful
categories chosen for the situation, repeated placement when an idea concerns
several categories, and deeper branches generated through further enquiry.
Its complex example calls for further information and data. The adapter
therefore preserves a supplied classification of possible contributory ideas;
drawing a branch does not independently demonstrate a cause. It does not
impose the generic manufacturing categories on every investigation.

ASQ's page is copyrighted and points to a reprint-permission process. No ASQ
illustration, template or worksheet is copied. The compact examples are
original generated synthetic content.

The existing dependency is Mermaid **12.4.0**. Pinned primary implementation
sources are:

- [Package/version](https://github.com/mermaid-js/mermaid/blob/mermaid@12.4.0/packages/mermaid/package.json).
- [Ishikawa grammar](https://github.com/mermaid-js/mermaid/blob/mermaid@12.4.0/packages/mermaid/src/diagrams/ishikawa/parser/ishikawa.jison).
- [Ishikawa database](https://github.com/mermaid-js/mermaid/blob/mermaid@12.4.0/packages/mermaid/src/diagrams/ishikawa/ishikawaDb.ts).
- [Ishikawa renderer](https://github.com/mermaid-js/mermaid/blob/mermaid@12.4.0/packages/mermaid/src/diagrams/ishikawa/ishikawaRenderer.ts).
- [MIT licence](https://github.com/mermaid-js/mermaid/blob/mermaid@12.4.0/LICENSE).

The pinned renderer uses a fixed base spine length, wraps factor labels at
15 characters and bases vertical spacing on descendant counts rather than
multiline label height. Native support therefore does not establish visual
fidelity for long source-bound labels. The current Mermaid website describes
a newer release; the pinned source above controls this implementation.

No new diagram engine, dependency or custom extension is justified.
The implementation serializes the native Ishikawa hierarchy and uses the
existing native Mermaid flowchart for its default presentation.

## Canonical overlay

The public entry point is:

~~~python
project_ishikawa(
    record,
    method_spec,
    expected_fingerprint=record_fingerprint,
    data_class="generated_synthetic",
    presentation="flowchart",  # or an explicit "native"
)
~~~

It consumes the existing safety-work 1.1 record and the IR03 admission,
canonical fingerprint, literal-label, flowchart and view-envelope helpers.
The record must pass existing schema, typed-reference and lifecycle validation
and match the caller's exact expected fingerprint. The data class and origin
must be generated synthetic, with fully-local privacy mode.

The overlay has exactly these top-level fields:

~~~json
{
  "schema_version": "ishikawa-1",
  "problem_statement_id": "p00",
  "factor_ids": ["f00"],
  "categories": [
    {"id": "c", "label": "Methods"}
  ],
  "memberships": [
    {
      "factor_id": "f00",
      "category_id": "c",
      "parent_factor_id": null,
      "basis_statement_ids": []
    }
  ]
}
~~~

| Field | Meaning and validation |
| --- | --- |
| problem_statement_id | An existing canonical statement. Its supplied kind and review state remain unchanged, even when it is a hypothesis or reported account. |
| factor_ids | Distinct selected canonical factor IDs. The selection can be empty. A factor's existing statement_id supplies its text and provenance. |
| categories | A nonempty ordered array of author-supplied IDs and labels. IDs are distinct within this overlay; names do not imply a standard taxonomy. |
| memberships.factor_id | A selected canonical factor. The pair of category_id and factor_id is unique. |
| memberships.category_id | A category declared in this overlay. |
| parent_factor_id | Optional, or explicitly null. Otherwise names a placement in the same category. It denotes a supplied subfactor grouping. |
| basis_statement_ids | Optional distinct canonical statement references; omission means no basis supplied. A basis reference is not an approval, finding or proof of the placement. |

Extra fields, wrong shapes, blank text, duplicate selections and placements,
unknown or wrong-type canonical IDs, foreign categories, absent or
cross-category parents, self-parenting and longer cycles fail explicitly.
Python's standard-library graphlib.TopologicalSorter checks cycles. One
factor may appear in several categories; a child can have a different
parent in each category.

The original supplied overlay is retained exactly, including whether optional
fields were omitted or explicitly empty. Those forms have the same placement
semantics, but different input fingerprints. Category IDs have their own
namespace and can equal canonical IDs without aliasing the corresponding
rendered nodes.

## Reading, identity and counts

The reading contains the complete canonical_record, the supplied method_spec,
the ordered binding list, counts and explicit non-promotion flags. It preserves
unselected and unlinked canonical context in the reading without presenting
it as a selected factor.

| Derived field | Definition |
| --- | --- |
| unique_factor_count | Number of distinct selected canonical factors. |
| placement_count | Number of supplied category memberships, including repeated appearances of one factor across categories. |
| classified_factor_count | Number of selected factors having at least one membership. |
| unclassified_factor_ids | Selected factors with no membership, in selection order. |
| findings_promoted | Always false. |
| causal_effect_estimated | Always false. |
| categories_are_author_declarations | Always true; this describes the supplied overlay, not authenticated authorship or independent endorsement. |

An unclassified factor appears under a generated group whose label says no
author category placement was supplied. That group is not added to the
author's categories. Its flowchart links say no supplied category placement;
they do not invent an author-declared category relationship.

Each binding has exactly seven fields:

~~~json
{
  "id": "n2",
  "kind": "placement",
  "canonical_id": "f00",
  "category_id": "c",
  "parent_id": "n1",
  "depth": 2,
  "display_label": "complete generated label"
}
~~~

Kinds are problem, category, placement, unclassified_group and
unclassified_factor. Only bindings to real canonical entities have a
canonical_id. Category bindings retain category_id; the generated unclassified
group has neither identity. parent_id refers to the generated binding ID.

Bindings are emitted in preorder: problem, author categories in supplied
order, and membership siblings in supplied order. The optional unclassified
group follows author categories. The problem has depth 0, categories depth 1
and first-level placements depth 2; subfactor depth increases by one.

Display labels reuse the existing entity_label text. A factor includes its
canonical statement text, kind, status, uncertainty, supplied withdrawal flag,
review state and source reference. Supplied source screening and late states
remain explicit. Incident canonical relationships retain their declared
relation and endpoints; related entity state, including withdrawn contrary
evidence, remains visible. Supplied placement-basis statements also retain
their own identity and state. Complete original rows, evidence content,
relationship rationales, timestamps and provenance remain in canonical_record.

Missing states are not filled with a favourable default. A rejected or
withdrawn factor or statement remains a supplied rejected or withdrawn
entity. Repeated appearances do not create or accept a new finding.

record_fingerprint binds the unchanged canonical record. input_fingerprint
binds both that record and the exact supplied overlay. The same record and
overlay yield identical method, profile, record/input fingerprints, bindings
and reading_json for both presentations. Presentation source and limitations
are outside the analytical reading, so the complete view fingerprint changes
when the presentation changes.

verify_ishikawa_view replays the method from the bound record and overlay,
selects only the stated source grammar, and compares complete canonical JSON
bytes. Rehashing an altered envelope, label, count, state flag, source or
extra field is insufficient. This is reproducibility and integrity checking;
it is not a signature or proof that a supplied source assertion is true.

## Native and fallback presentation

The shared method/profile pair is ishikawa / ishikawa-exploratory-1.

Flowchart is the default for every admitted input. It preserves the same
complete labels, placement topology and reading as native Ishikawa. Grouping
arrows are dashed and labelled as supplied grouping without causal inference.
The fallback is a different visual presentation and is not advertised as a
fishbone silhouette.

Explicit presentation="native" is allowed only within this initial candidate
admission profile:

- At most two author categories.
- Exactly one placement per author category.
- No nested placements.
- No unclassified factors.
- Every complete display label is at most 160 Unicode codepoints.

These are bounded candidate admission rules, not measured layout capacity.
A request outside the profile fails with concrete reasons; it is not silently
redirected. Native views carry the limitation:

> Native Ishikawa presentation is a bounded candidate; browser visual qualification is pending.

Default flowchart views record their route and the pending qualification.
When native candidate conditions fail, the flowchart limitations list those
reasons as well. There is no automatic switch to native based on label length.

The generated native source is exactly:

~~~text
ishikawa-beta
  Problem literal-label
  Category literal-label
    Factor literal-label
~~~

The generator emits LF line endings, two spaces for the problem and each
category, and two additional spaces per placement depth. Every line starts
with a fixed generated prefix before source text, so leading source whitespace
cannot alter hierarchy. Labels are not quoted, shortened, replaced by summaries
or stripped of uncertain or contrary material.

The shared mermaid_label escaping supplies decimal entities. Native
serialization additionally encodes every colon as #58;. The actual pinned
Mermaid parser revealed that its entity preprocessor interprets style: text
specially; encoding the colon preserves a benign label such as
workstyle:plan&review. The shared flowchart helper's corresponding repair
belongs to the IR03 core owner. Binding display_label always retains the
original complete Unicode text.

The host owns parsing admission, fixed renderer configuration, sanitization,
accessible reading/export and browser checks. The adapter supplies no
per-diagram configuration, directives, markup, links or executable content.
No shared host, extension registry, dependency manifest or lifecycle contract
is edited by this leaf.

## Resource limits

The shared JSON boundary retains its finite interoperable-number checks,
XML/UTF-8 text checks, depth/container limits, 1,000,000-byte record/reading
limits, 262,144-byte Mermaid source limit and 2 MiB final envelope limit.

Display labels are bounded at 4,096 Unicode codepoints, including generated
context; native candidate labels have the stricter 160-codepoint limit.
The displayed node count is:

~~~text
1 problem
+ author categories
+ supplied placements
+ unclassified factors
+ 1 group when any unclassified factor exists
~~~

The total cannot exceed 160. The derived hierarchy has one edge per non-root
node and therefore remains within the shared 256-edge limit. Crossing a
bound fails explicitly; it never drops a factor, truncates a label or hides
an unresolved classification to fit the page.

## Qualification cases and current evidence status

The leaf provides meaningful Python regressions for:

- A three-level category branch, one factor in several categories, distinct
  factor/placement counts, and retention of an unclassified factor.
- Withdrawn statements and contrary evidence, source screening/late states,
  supplied uncertainty, and no promotion of canonical states.
- Typed references, duplicates, missing/cross-category parents and cycles.
- Exact overlay shapes, optional-field identity and category/canonical
  namespace separation.
- Explicit native admission, the 160-codepoint boundary including supplementary
  Unicode characters, exact indentation and literal style/entity text.
- The exact displayed-node boundary, full-label and encoded-source limits.
- Record revision/data admission, deterministic replay, changed typed values,
  altered labels/counts and rehashed envelope tampering.
- Mandatory readback of the actual Python-generated browser fixtures.

Reusable positive fixture helpers live in tests/test_investigation_factors.py:

- compact_fixture() supplies the same original short record/overlay for
  ishikawa.json and ishikawa_flowchart.json.
- record() and specification() supply the deeper, repeated, uncertain,
  contradictory and unclassified case for ishikawa_flowchart_complex.json.

Fixtures are generated by executing the Python adapter, not hand-writing an
equivalent JSON envelope. Both routes must replay. Browser tests must parse
and render the pinned Mermaid version, compare every complete binding label,
retain source/reading identity, and check geometry, contrast, keyboard access,
accessible alternatives and standalone export across the maintained browser
projects and themes. Large flowchart checks must retain every supplied factor
and the unclassified group.

This note records the intended contract and regression cases. Source inspection
and parser observations do not claim a Python suite, browser gate, visual
review, three-role review or complete Track 18 qualification has passed.
The root owner records actual execution evidence and review dispositions
against the frozen publication candidate.

## Owning-agent executed producer checks

The initial scoped run exposed an invalid compact fixture: one-character canonical identities did not meet the existing safety-work minimum length. The canonical validator correctly rejected them; it was not relaxed. Fixture identities were corrected to valid three-character identifiers, including the extra factor in boundary cases. The adapter itself required no semantic repair from this first execution.

The three browser fixtures were then generated by the actual Python adapter and each replayed successfully. The compact native/fallback pair preserves identical analytical readings and input identity, with complete label lengths of 100, 19 and 159 codepoints. The complex fallback has repeated category placement, depth 4, unclassified context, withdrawal and contrary evidence; its longest complete label is 931 codepoints.

All 45 focused Ishikawa pytest cases pass (the documented upstream AnyIO warning remains), with Ruff formatting/lint and ty passing. Basedpyright also passes for the adapter and its focused tests. This is scoped Python execution, not actual browser geometry or complete locked repository validation.

Source and fixture SHA-256:
- tools/investigation_factors.py: 9c0056dbfe89c5206d135082dc0309fe99c6d5eb97310e70518858ea4621ea33
- tests/test_investigation_factors.py: 5f238fcea4a828cbaad4fe50423579bfd76a0cd32c8635393942bb6b20dc1925
- packages/mermaid-investigation-diagrams/examples/canonical/ishikawa_flowchart_complex.json: 124e39e3bb78848f7d78c67b1197db391ea833e2cb903a9090c164f789bed91d
- packages/mermaid-investigation-diagrams/examples/canonical/ishikawa_flowchart.json: e7da25ab24b9e3c974432b770bb6f496285002769f58689ea69d51af400b8e96
- packages/mermaid-investigation-diagrams/examples/canonical/ishikawa.json: df8a053dacf423066048e3e257d0b1f3544778ee8a6ba97beeb4917ef0ed71d7

Independent three-role source review, actual consumer/parser tests and genuine hosted visual qualification are still required for the delivered family. Native admission bounds remain candidate bounds, not a measured claim of readable native layout. No shared schema or registry was changed.

## Consumer execution and source-review follow-through

The existing canonical host now admits the generated native Ishikawa grammar and uses Mermaid 12.4.0's own parser and renderer. Fixed configuration preserves classic styling, 16 px Arial text, intrinsic SVG dimensions, 24 px diagram padding and explicit light/dark colours. The producer's narrow native candidate profile is a separate semantic admission boundary: the host's 160-node / 4,096-codepoint grammar/resource limits do not qualify larger native diagrams or independently replay Python semantics.

Executed package build, strict browser-entry typing and the full unchanged Node coverage gate pass: 544 cases, 0 failed/skipped/cancelled; 99.10% line, 91.99% branch and 99.81% function coverage against 90/85/95 thresholds. Canonical host coverage is 99.28% / 94.39% / 100%. Runtime: Node 24.24.0, npm 11.21.3, TypeScript 7.0.2, Mermaid 12.4.0. The existing engine-version warning remains; no dependency or engine-policy change was made. All three actual Python-produced fixture hashes matched, and the native parser retained every supplied label and depth. This is Node/JSDOM/parser evidence, not browser geometry.

Three separate agent roles reviewed producer candidate bf6f98d38d866355583441ba8979c48199cbe84c and host tree c13e621fea91f9e927a80c703dbe1c304c2dd2dd. The invalid one-character canonical documentation examples were corrected without relaxing canonical validation. Review also found that shared text-contrast measurement did not resolve the native head/category local filled shapes. The new method browser spec now measures head text against path.ishikawa-head and category text against rect.ishikawa-label-box at 4.5:1, retains graphical 3:1 checks, and includes a benign low-contrast mutation with guaranteed restoration. This repairs a test-coverage gap, not an observed palette failure. The browser-only correction passes node--check; the unchanged 544-case Node suite was not needlessly rerun.

Current host SHA-256: 33e2d8223de48f7aa39d867edca7cf8847b9bab8b90ae4c06baa27d863c1119c; canonical Node tests: 83b43d23948eb93e7e16d80137987aadc534c1f40297a5785f4cf9f35c965b83; repaired new browser spec: 1f8eb450f3ead66b9f8ed57db03bdf108b7b9f530bbc8915576674a58c5e6d2e.

Genuine hosted browser geometry, complete visible labels, local-fill contrast, keyboard access and exported SVG reimport remain acceptance gates. The hosted-only guard was not bypassed. No prior browser receipt is reused as a pass for this source. Source review is by separate agent roles, not different model families or human review.

This is the independently reviewable Ishikawa increment for #162/#165; Yorkshire, SEIPS, HFACS and London remain separate subsequent IR05 leaves. No shared registry or canonical schema is modified. Other agents own integration and merging; this task does not merge, prune or release.
