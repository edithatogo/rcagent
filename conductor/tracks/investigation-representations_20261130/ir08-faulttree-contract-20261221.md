# IR08 — source-linked structural fault trees

Track: `investigation-representations_20261130`; issue
[#175](https://github.com/edithatogo/rcagent/issues/175); programme
[#162](https://github.com/edithatogo/rcagent/issues/162).

This increment admits an evidence-bound, partial AND/OR fault-tree worksheet
over safety-work 1.1 and projects it into the existing `faulttree-beta`
extension. It reuses the common evidence, reference, assessment, quoting and
view contracts. It adds no graph engine, Boolean evaluator, probability model,
cut-set algorithm, clinical recommendation or action workflow.

## Methodological basis, rights and scope

Primary source:
[NASA, Fault Tree Handbook with Aerospace Applications, version 1.1, August 2002](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/Fault%20Tree%20Handbook_NASA.pdf),
retrieved 21 December 2026, Australia/Brisbane. The programme's methodological
preparation and this leaf checked the primary document.

| Source section | Requirement relevant to this bounded profile |
| --- | --- |
| 3.3–3.4 | Analysis boundaries, assumptions and the top-event definition need explicit attention. |
| 4.1 | Preserve distinct event and gate roles, including basic versus undeveloped events and AND versus inclusive OR. |
| 5.2 | Shared/common contributors must not be treated as independent merely because they occur in different branches. |
| 6.1 and Appendix B | Logical combination and probabilistic independence are separate concepts. |

The profile implements supplied structural declarations only. It does not
claim the handbook's full analysis, validation or quantitative capabilities.
Basic means no further development at the selected resolution. An undeveloped
declaration does not establish occurrence, absence, completeness of
investigation or likelihood. Deliberate non-development and missing information
are not automatically distinguished by the diagram type.

The implementation uses short paraphrases and a primary-source link. Fixtures
are original synthetic declarations; no source diagram, template or case study
is copied. No NASA endorsement, certification, complete-method conformance or
blanket licence for third-party material is claimed.

## Why the existing extension is used

Native Mermaid flowcharts can draw connected boxes, but they do not carry this
profile's typed event/gate semantics or enforce shared-event and gate-ownership
rules without an additional convention. The existing registered
`faulttree-beta` extension already supplies those roles, gate shapes,
non-causal decomposition lines, shared identities, a specialist validator and
a renderer. This leaf composes that implementation rather than creating a
second engine or adding another extension.

The source direction is owning event to gate to input event. It is a supplied
logical decomposition. Display order and line direction do not establish
physical chronology, realised occurrence or independently demonstrated
causation.

## Public API and distinct admission stages

~~~python
project_faulttree(
    record, spec, *,
    expected_fingerprint,
    data_class="generated_synthetic",
)
verify_faulttree_view(view)
~~~

The envelope is `investigation-view-1`, method `faulttree`, profile
`nasa-faulttree-structure-1`.

**Python canonical admission and projection replay:** the shared
`admit_record` requires a matching fingerprint and a fully local,
generated-synthetic safety-work 1.1 record. The adapter validates exact
worksheet fields, typed canonical references, method occurrence references,
supplied roles/statuses and budgets. Replay rebuilds the whole view from its
bound record and specification, then compares canonical bytes.

**Public TypeScript specialist admission:** the receiving consumer must bind
method/profile/source kind, parse the extension, compare the entire parsed
`DiagramModel` with the serialization manifest and verify ordered
bindings/relationships. The existing public `validateFaulttree` then owns
one-top-event, event/gate ownership, distinct gate inputs, leaf constraints,
reachability and acyclicity. Those rules are not reimplemented in Python.
The producer does not fill or repair a missing gate, top event or relationship.

A canonically bound projection can therefore still fail specialist structural
admission. Its reading explicitly records
`specialist_structural_validation_performed=false` and names the required
consumer validator. It is not eligible for qualified display merely because
Python replay succeeds. Conversely, valid extension structure plus a
recomputed envelope hash is not proof that canonical admission occurred.
Fingerprints are consistency metadata, not signatures or proof of the source
account's truth.

### Narrower quantitative-field admission

This canonical profile accepts no probability field in the specification,
nodes or links, including `0`, `null`, false or an unknown-value string.
Such fields are rejected, not silently dropped. No numeric or probability
attribute is emitted. The profile also has no options, chart data, loop
declarations or cut-set fields.

The broader existing public extension accepts `probability=null` as an
unknown attribute while rejecting non-null quantification. That incumbent
behaviour is unchanged. The root-owned canonical consumer adds an explicit
profile guard against any declared probability attribute before calling the
unchanged specialist validator. This is profile admission, not a duplicated
quantitative engine.

No probability, risk estimate, minimal cut set, Boolean result, truth
assignment, independence assessment or common-cause explanation is computed.

## Minimal worksheet contract

The top-level specification has exactly these keys:

~~~text
schema_version = "faulttree-1"
scope_statement_id
assumption_statement_ids
nodes
links
review_ids
decision_statement_ids
action_ids
~~~

`scope_statement_id` is required and either a typed canonical statement
reference or explicit null. `assumption_statement_ids` is a required array
of typed statement references and may be empty. Null scope and empty
assumptions remain unselected; they are not filled from unrelated records.
Their absence makes the analytical boundary incomplete even when the supplied
drawing is structurally valid.

Every node and link requires:

~~~text
id
statement_id
author_role_id
basis_statement_ids
counterevidence_statement_ids
~~~

The optional `uncertainty` field is supplied, nonblank bounded text when
present. The shared defence assessment preserves its absence separately.
Basis and counterevidence arrays can be empty without establishing that
supporting or contrary evidence does not exist.

Nodes additionally require `kind`, restricted to `top`,
`intermediate`, `basic`, `undeveloped`, `and` or `or`.
Each node is an explicit method occurrence with a typed canonical statement
binding. IDs are unique within their collection. Text equality does not merge
nodes, and the adapter does not duplicate a node to make a shared reference
look like a tree.

Links additionally require `from_id`, `to_id`,
`kind="decomposition"` and supplied `status`. Endpoints must refer to
declared method nodes. Status uses the existing values `observed`,
`hypothesis`, `unknown`, `unassessed` or `contested`.
These values preserve an author's assessment of a supplied relation; they do
not evaluate the logic or establish factual occurrence.

`review_ids` and `action_ids` name existing canonical register records.
Selected `decision_statement_ids` must retain canonical kind
`decision`. No review completion, action implementation or selected
decision automatically grants method approval.

## Evidence and state preservation

Node and relationship labels use the existing complete defence entity and
assessment labels. They retain canonical statement kinds, review and
withdrawal states, source screening and late state, source references,
provenance, assessment authorship, basis, counterevidence and uncertainty.
They do not replace a withdrawn or contrary account with a preferred account.

The complete reading contains the admitted canonical record and exact supplied
specification. Scope and assumptions retain full selected records and source
labels. Reviews include their actual reviewer roles and linked statements.
Actions retain identity, recommendation, owner, implementation evidence, status,
effectiveness state and residual-risk presence/value. Existing action records
do not become fault events or effective controls by implication.

Generated diagram identities are deterministic display identifiers. They do not
replace canonical IDs or method occurrence IDs. A shared event has one
declared node and multiple explicit relationships pointing to that same node.
Neither shared use nor repeated labels establishes independence or a causal
explanation.

## Serialization manifest and consumer parity

`reading.render_model` is the exact existing `DiagramModel` DTO used to
serialize the source. It contains kind, title, description, emitted
accessibilityTitle, ordered nodes/edges, `options={}`, empty loops and null
series/baseline. It is a manifest, not a Python parser or new graph contract.

The reading retains:

- `bindings`: generated ID, transport kind, method declaration ID, canonical
  statement ID, full display label and exact attributes;
- `relationships`: generated and declared endpoints, original link ID,
  canonical statement ID, supplied status, complete assessed meaning,
  assessment and exact attributes;
- `worksheet`: scope, assumptions, existing reviews, selected decisions and
  existing actions with linked material;
- explicit missing-selection and partial-analysis flags.

Node attributes contain `canonicalId`. Edge attributes contain only
`canonicalId` and `status`: the existing fault-tree extension does not
admit a `kind` edge attribute. Reading relationships explicitly retain
`kind="decomposition"`. The root-owned consumer supplies this fixed
implicit relationship kind to its common parity check and must reject a
different reading kind. It still compares the exact source endpoints, labels,
attributes, duplicate status and canonical binding. Existing STAMP behaviour
is unchanged.

Literal labels and attributes use the shared `extension_quote` path.
No caller configuration, styles, resources or callbacks are emitted.

## Bounds and failure behaviour

The received extension has at most 128 nodes and 256 edges, 2,000 UTF-16 units
per complete label/attribute, 8,000 UTF-16 units per quoted token and 262,144
UTF-8 source bytes. Reference lists are bounded at 128. Shared finite-JSON,
record/reading admission and the 2 MiB final-envelope bounds also apply.

A complete label that exceeds a bound is rejected. The adapter does not
truncate source text, remove counterevidence, shorten provenance, substitute a
different statement or discard a supplied relation. Structural limits do not
by themselves qualify text readability or browser layout.

The authored element-boundary tests use otherwise valid fault-tree structures:

- The 128-node positive case has one top event, one OR gate and 126 basic
  inputs, with 127 relationships. The 129-node negative adds one complete
  input and its relationship.
- The 256-edge positive case has 47 nodes: a top event/OR gate, 15 intermediate
  events with their AND gates, and 15 explicitly shared basic inputs. The
  257-edge negative adds one further basic input to one gate while remaining
  below the node bound.

Separate tests target 2,000/2,001 decoded UTF-16 units, 8,000/8,001 quoted-token
units and exactly 262,144 UTF-8 bytes followed by one additional byte. They
use complete original synthetic text, including multibyte text, and require a
positive control before rejection. Runtime results must establish these
authored expectations; source inspection alone is not a test pass.

## Original fixtures and independent expected cases

The test module exposes:

~~~python
FIXTURE_NAMES = ("faulttree_shared", "faulttree_partial")
canonical_fixture("shared" or "partial")  # record, specification
fixture(name)                           # actual projected view
~~~

| Required fixture | Literal distinction |
| --- | --- |
| `faulttree_shared.json` | Nine nodes/nine explicit relationships: one top, one OR, two intermediate events, two AND gates, two basic events and one undeveloped event. Basic A is a single identity referenced by both AND subtrees. |
| `faulttree_partial.json` | Four nodes/three explicit relationships: top, OR, basic A and undeveloped U; scope is null and assumptions are empty. |

The shared fixture declares a top-to-OR structure with A-and-B and A-and-U
branches. Tests compare the literal supplied endpoints and kinds; they do not
evaluate an expression or derive cut sets. U remains undeveloped. A retains a
withdrawn contrary account from an excluded, late source. Both cases preserve
an implemented but ineffective action and a completed review without a
selected method-approval decision.

Mandatory committed-file equality compares the whole generated view with each
JSON fixture. Missing or drifted files fail; there are no qualification skips.
Other cases cover canonical/specification immutability, exact typed references,
duplicate identities, equal-label non-merging, scope/assumption source states,
unsupported quantitative fields including zero/null, stage-two-only structural
checks, rehashed tampering, a self-consistent replacement drawing, complete
literal text and inherited canonical admission.

## Root-owned shared-event renderer repair

During actual Mermaid SVG inspection, the representation coordinator found
that two supplied references into the same basic event A emitted identical
edge-label rectangles: x=105, y=721, width=180, height=48. The independent short-
and long-label cases both failed before repair; the coordinator retains
`faulttree-layout-first.log`.

The root-owned existing renderer now allocates distinct incoming-reference
label slots per destination, expands columns as needed and routes each supplied
edge through its own slot. It preserves one shared event identity and does not
add arrowheads. This is a bounded repair to the existing renderer.

The coordinator reports 85 focused tests passing after that repair: 29 new FTA
composition cases, 33 existing STAMP cases, 21 existing FTA cases and two new
layout cases. Build and browser-entry typing passed. The new layout regressions
inspect actual emitted SVG attributes; they do not measure browser font
geometry, mock geometry or qualify accessibility by themselves. The genuine
hosted lane remains responsible for actual text geometry and visual checks.

These coordinator results precede the canonical fixture/producer run and must
not be presented as execution of the new Python cases or complete method
qualification.

## Author checks and pending qualification

The author ran these checks over only the two owned Python files:

~~~sh
PYTHONPATH=/tmp/ir-python-25744/test-dependencies python -m ruff format tools/investigation_faulttree.py tests/test_investigation_faulttree.py
PYTHONPATH=/tmp/ir-python-25744/test-dependencies python -m ruff check tools/investigation_faulttree.py tests/test_investigation_faulttree.py
PYTHONPATH=/tmp/ir-python-25744/test-dependencies python -m ty check tools/investigation_faulttree.py tests/test_investigation_faulttree.py
PYTHONPATH=/tmp/ir-python-25744/test-dependencies python -m basedpyright tools/investigation_faulttree.py tests/test_investigation_faulttree.py
~~~

Ruff and ty passed. Strict basedpyright reported zero errors, warnings and
notes. The producer/tests were frozen for coordinator execution. The author
did not execute the producer, generate fixture JSON, run pytest/Node consumers
or use a browser.

### Coordinator status at the author freeze

The coordinator reported 74 Python cases and two actual Mermaid SVG consumer
cases passing on the initial producer. A subsequent primary-source wording
check clarified that an undeveloped event is not necessarily uninvestigated.
Root changed only that limitation to state that the kind does not establish
absence, occurrence, investigation completeness or likelihood. The producer is
now 17,359 bytes with SHA-256
`d6e0c29d0b9fbb82837fae40149dd7295f74322d266b75102daf32ac56c9d956`.
The test file remains unchanged from the author freeze.

Root regenerated both required fixtures from that corrected source:

| Fixture | Bytes | SHA-256 |
| --- | ---: | --- |
| `faulttree_shared.json` | 157,770 | `e07b0bcac062e2606ec62f58ddade3244a9e886cd747460ad34c855047c0ebae` |
| `faulttree_partial.json` | 75,055 | `2f56084d42ffbb0d418ab54f8e4cd5d2c0f936b5feef9623c8e8eb6b59a3528f` |

The exact corrected-source replay suite and full Node/coverage run were still
in progress when this section was written. Earlier passing counts qualify the
initial attempt only; the coordinator will attach fresh results and raw-log
hashes to the final candidate. No hosted browser result is asserted here.

At this author handoff, actual canonical fixture execution, final source
hashes, exact-source three-role review and genuine hosted qualification remain
pending. The representation coordinator records their commands, counts, raw
logs and immutable candidate references. No inherited passing count should be
used to qualify a changed candidate.

The author changes only the new producer, tests and this contract. Shared
registries, schemas, other producers, dependencies and the hosted-only guard
remain outside this leaf's edit ownership. Root owns TypeScript composition,
consumer guards, renderer repair, Node/browser consumers, fixture publication
and source handoff. Integration, merging, branch pruning and release remain
with their existing owners.

This increment does not close #175, establish operational fitness, complete a
full FTA or complete the representations programme. Source-bound structural
hypotheses remain subject to substantive methodological review and accountable
decisions outside diagram projection.

## Corrected-source coordinator execution

The corrected source and the two final committed fixtures were executed together.
All **74 Python cases passed in 9.13 seconds**. The inherited AnyIO pytest
deprecation warning remains recorded. The complete package suite passed **640
Node cases**, with zero failed, skipped or cancelled cases in 61.895274193 seconds.
Coverage was 99.16% lines, 92.22% branches and 99.81% functions against the unchanged
90/85/95 gates. These full-suite counts include the focused cases above.

Build, browser-entry typing, new consumer JavaScript syntax, Ruff check and
format-check, ty, and strict basedpyright passed. The final strict check returned
zero errors, warnings and notes. This qualifies deterministic local execution
and actual Mermaid/JSDOM SVG emission, not browser font geometry or accessibility.

The package parent contains 174 tracked files. Before candidate creation the
coordinator compared their Git blob identities: 172 remained byte-identical;
only canonical-view.ts and renderers/faulttree.ts changed, and no parent file
was missing. Six new package files supply the required canonical fixtures and
composition/layout/actual SVG/hosted browser cases. No registry was modified.

### Raw execution log identities

| Log | Bytes | SHA-256 |
| --- | ---: | --- |
| faulttree-composition-first.log | 5812 | 6c37a367d9fcb95b66bdc62be81907f05294958d84dcb445fb532164a05d6fae |
| faulttree-consumer-first.log | 328 | 7cd813ff3e899ccc9d3cf157e15ba402b30aab4013595f426a3953f7ade7af3e |
| faulttree-full-node.log | 50494 | c11abe7e7ec72989c892167aa0e91c169c53edd7be11eb8dc5fe29fdbfee8440 |
| faulttree-layout-first.log | 1794 | 1b334dfeec3f500ce0ec02ef03fb2f2b636cb2df600da5346f618d5aa091fde2 |
| faulttree-layout-repaired.log | 7088 | cc7b55a5952b4c1fd1f1ada1751967d40ce657073bab379c4464bb40d131a28a |
| faulttree-pytest-final.log | 878 | acf3ac775a326f2c653bfc973dc00f7617aa4a88256640bd441fd98a443eaf66 |
| faulttree-pytest-first.log | 878 | 98e814e44fb162414743ff53d7613c1b3b3d8c8e8ec4ad7d5e2e534b554f6416 |
| faulttree-shared-label-first.json | 228 | 389f3b01c5c0f2f32e36155626cb6a2882f09bb0a38f9444ee7da5520b164cec |

The initial failed shared-label layout cases and earlier producer attempt remain in the evidence archive. No result is silently replaced. Exact immutable source review, genuine hosted-browser qualification and receiving remain distinct gates.

## Acceptance-review correction: actual gate-surface contrast

The acceptance reviewer found that the common canonical contrast resolver checks
rectangles, polygons, ellipses and circles, whereas FTA AND/OR gate surfaces are
paths. Its existing background check alone therefore did not qualify text
against the actual gate fill. The dedicated hosted browser consumer now measures
computed text and gate-path fill for every gate in both themes, requires at least
one text result, enforces contrast of at least 4.5 and checks the literal three-
gate/one-gate fixture denominators. The per-gate measurements are retained in the
source receipt attachment.

The corrected browser source passed JavaScript syntax checking. Production
source, fixtures, Node and Python tests remain byte-identical to the 74/640
execution candidate. These additional browser assertions are authored and
reviewed separately; they have not been executed locally and remain part of the
genuine hosted gate.

## Exact-source three-role review and handoff

METHOD (systems_contract_review), ACCEPTANCE (hfacs_acceptance_review) and
SAFETY/ENGINEERING (independent_safety_review) each approved immutable source
`a10fe239962202ef2a2adae41f78c4e65944ddae`, tree
`803742cdedffe7f4a01a750a0c1db8a604774d20`. The original source candidate was
`b7e823dc3338154186e474dbe792352d029a991a`. The acceptance gate-fill finding
was repaired in the approved descendant; no source finding remains. These are
separate same-model-family reviews, not independent-model or human qualification.

This handoff adds only this receipt to the approved candidate. Production,
fixtures and executable tests remain unchanged. The source leaf is ready for
publication in the systems-method family PR while genuine hosted geometry,
accessibility, visual scope and receiving gates remain explicitly held.
The Library evidence retains the complete role reports and all successful and
failed execution attempts. No issue closure, merge, registry edit, pruning
or release is performed by this implementation owner.
