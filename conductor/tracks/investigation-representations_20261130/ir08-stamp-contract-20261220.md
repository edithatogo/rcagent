# IR08a — source-linked STAMP, CAST and STPA worksheets

Track: `investigation-representations_20261130`; issue
[#174](https://github.com/edithatogo/rcagent/issues/174); catalogue
[#162](https://github.com/edithatogo/rcagent/issues/162).
The filename retains the programme task's 20261220 suffix.

This is an evidence-bound partial worksheet over safety-work 1.1 and the
existing `stamp-beta` extension. It reuses shared canonical admission,
factor references, defence source/assessment labels, extension quoting and view
fingerprints. It adds no graph engine, specialist validator port, risk model,
clinical decision, control-system execution or action workflow.

## Primary methodology and rights

The methodological preparation and this leaf inspected the primary handbooks
served by MIT's Partnership for Systems Approaches to Safety:

| Primary source | Requirement used |
| --- | --- |
| [Leveson and Thomas, STPA Handbook, March 2018](https://psas.mit.edu/get_file.php?name=STPA_Handbook.pdf), printed pp. 36–37 | UCA records retain controller, category, action, context and hazard linkage. |
| Same handbook, printed pp. 40–41 | Actual-context assertions and controller beliefs are distinct; future effects cannot replace context. Continuous-action assumptions require substantive review. |
| Same handbook, printed pp. 42–43, 50 | Loss scenarios include control-action execution problems and need not all contain a UCA. |
| [Leveson, CAST Handbook, 2019](https://psas.mit.edu/get_file4.php?name=CAST_Handbook.pdf), printed p. 56, footnote 16 | Retrospective control contributions use descriptive wording that avoids assigning blame. |
| Same handbook, printed pp. 55–57 | Responsibilities, contributing control behaviour, context and process-model explanations remain distinct. |

The handbooks carry author copyright notices and limited permission for
unaltered noncommercial use; an open licence is not inferred. This increment
uses links and short methodological paraphrases, with original synthetic
declarations. No handbook figure, template, substantial passage or case study
is copied. No MIT certification, endorsement or complete-method conformance
is claimed.

STAMP provides the underlying control perspective. This profile keeps the
neutral STAMP inventory, retrospective CAST and prospective STPA modes distinct.
A shared drawing grammar does not make those analytical methods equivalent.
The source-linked worksheet can expose unanswered questions and competing
accounts without choosing a preferred explanation or declaring a causal finding.

## Public API and two-stage admission

```python
project_stamp(
    record, method_spec, *,
    expected_fingerprint,
    data_class="generated_synthetic",
)
verify_stamp_view(view)
```

The envelope is `investigation-view-1`, method `stamp`, profile
`mit-control-worksheet-1`. The explicit mode is `STAMP`, `CAST` or
`STPA` in both `reading.mode` and the rendered option.

There are two different checks:

1. **Python canonical/reference admission and projection replay.**
   `admit_record` requires the expected fingerprint and a fully-local,
   generated-synthetic safety-work 1.1 record. The adapter checks exact worksheet
   fields, typed canonical references, method-scoped occurrence references,
   supplied mode-specific content and budgets. Replay rebuilds the entire view
   from its bound record/specification and compares canonical bytes.
2. **Existing TypeScript specialist structural validation.**
   The public consumer must bind envelope method/profile, source kind and mode,
   parse the extension, compare it with the serialization manifest, and invoke
   public `analyseStamp`. That existing implementation owns controller/process
   requirements, endpoint-role rules, constraint targets and UCA attachment
   semantics. Python neither ports those checks nor invokes Node.

A successful Python replay does not establish specialist graph validity.
Conversely, a self-consistent replacement drawing that passes TypeScript
structural checks does not prove that Python canonical admission ran. Envelope
fingerprints are consistency metadata, not signatures, access credentials or
proof of the source account's truth.

`reading.specialist_structural_validation_performed=false` describes the
Python stage, and its required consumer stage is explicit. All supplied views
remain partial; `complete_analysis_established`, `causation_established`,
`method_approval_inferred`, `feedback_presence_inferred`,
`action_mutation_performed` and `control_links_inferred` remain false.

## Smallest canonical worksheet overlay

The specification has exactly:

```text
schema_version = "stamp-1"
mode
scope_statement_id
losses
hazards
nodes
links
scenarios
review_ids
decision_statement_ids
action_ids
```

The scope is a typed canonical statement reference. Reviews and actions are
typed existing-register references. Selected decisions must retain canonical
statement kind `decision`.

Every analytical row has `id`, a typed canonical `statement_id`,
`author_role_id`, `basis_statement_ids` and
`counterevidence_statement_ids`, with optional nonblank `uncertainty`.
The shared defence assessment helper retains supplied authorship and contrary
evidence. Empty basis/counterevidence selections do not establish that evidence
is absent. Canonical statement kinds, review states, source screening,
late/withdrawn state and complete provenance remain unchanged.

Method IDs identify occurrences in this bound worksheet; they are not new
canonical records or global cross-case identifiers. IDs are unique within
their typed collection. Canonical and method namespaces are separate.

| Collection or node role | Additional fields |
| --- | --- |
| Loss | No additional fields. The statement is a supplied loss definition/account. |
| Hazard | `loss_ids` names selected loss occurrences. Empty linkage remains explicit. |
| Controller node | `kind=controller`; `responsibility_statement_ids` retains supplied responsibility assertions. |
| Process node | `kind=process`. |
| Constraint node | `kind=constraint`; `hazard_ids`. No constraint is synthesized from a UCA. |
| Control annotation node | `kind=unsafe_action`; nullable `control_action_statement_id`, `actual_context_statement_ids`, `hazard_ids`, optional `UCAcategory`. |
| Link | `from_id`, `to_id`, `kind`, `status`; endpoints reference selected nodes. |
| Scenario | `hazard_ids`, `unsafe_action_ids`, `control_link_ids`, `actual_context_statement_ids`, `controller_beliefs`. |

A belief group contains one selected `controller_id` and its
`statement_ids`; competing statements can coexist in that group.
A scenario's control-link references must name supplied `control` links,
and its annotation references must name the corresponding declared node role.

Link kinds remain `control`, `feedback`, `constraint` and
`unsafe_action`. Status is a supplied `observed`, `hypothesis`,
`unknown`, `unassessed`, `contested` or `absent` assertion.
Explicit absent feedback is preserved; omitted feedback does not become an
absent feedback edge. Parallel accounts retain separate occurrence IDs,
statement bindings and assessments.

## Mode-specific fidelity

**STAMP:** a supplied partial controller/process inventory may have no selected
links, annotations or scenarios. Missing selections do not demonstrate missing
real-world controls, responsibilities, losses or hazards.

**STPA:** every selected control annotation requires a non-null action
statement, at least one actual-context statement, at least one selected hazard
and an explicit supported category. Categories preserve the existing values
`not_provided`, `provided`, `timing_order` and `duration`.
The source controller is represented by supplied incoming attachment links,
without a redundant owner field; its structural validity is established only
by `analyseStamp`. This combination retains all five UCA parts across the
worksheet and existing diagram grammar.

Actual-context attributes are built from the explicitly selected statements.
Their complete shared source labels preserve canonical kind, withdrawal and
review state, source screening/late state and provenance. The shared labels
also retain declared canonical associations and mark any related account as a
related entity; that account does not become an actual-context selection.
The selection does not depend on whether a scenario references that context.
Controller-belief statements are kept in a separate scenario field and cannot
fill a missing context selection. These are supplied assertions about actual
conditions, not independently verified facts. Their canonical kinds are not
changed. The adapter does not infer from prose whether an action is continuous
or whether a supplied category is substantively correct.

Loss scenarios can retain an empty UCA list and explicit ordinary control links
when describing control-action execution. The adapter does not invent an
unsafe action to make such a scenario fit the diagram.

**CAST:** annotations are labelled as supplied retrospective control
contributions. The established transport node name `unsafe_action` is reused
without changing the method's human-facing interpretation. Its attachment
labels use `Supplied control-contribution relationship`. The limitation
explicitly explains that raw node and edge kinds are transport identifiers;
the display aliases preserve those kinds and IDs and do not assign blame.
No STPA category is
added when none was supplied. Action/context/hazard selections may remain
explicitly incomplete. The mode-aware renderer heading is supplied by the
root-owned consumer change. The diagram does not infer culpability,
reasonableness, fault or a consensus account.

A completed canonical review is copied with its actual reviewer roles and
linked statements. It does not produce an approval flag. Decision statements
are selected separately and retain their kind and provenance. Canonical
action identities retain recommendation, owner, implementation evidence,
status, effectiveness state and residual-risk presence/value. An existing
implemented action does not automatically become a control, UCA, effective
barrier or approved method conclusion.

## Native extension, manifest and reading interface

The existing `stamp-beta` extension already supplies the four node roles,
typed control/feedback/constraint/annotation links, analytical modes,
source metadata and layout. It is reused instead of introducing another
engine or disguising unsupported register entries as diagram nodes.
Loss/hazard/scenario/review material belongs in the reading worksheet.

The source contains a generated header, title/accessibility text, explicit
mode, generated `n`/`e` identities and literal JSON-quoted labels/attributes.
No user configuration, style, external resource or callback is introduced.

`reading.render_model` is the exact existing `DiagramModel` DTO used to
serialize the source: kind, title, description, accessibilityTitle, nodes,
edges, options, empty loops, null series and null baseline. It is a serialization
manifest, not a Python parser or second specialist engine. The root-owned
consumer compares the actual parsed model with this manifest before invoking
`analyseStamp`.

The reading also retains:

- `mode`, full `canonical_record` and exact supplied `method_spec`;
- `bindings`: generated ID, transport kind, declaration ID, canonical
  statement ID, complete display label and exact attributes;
- `relationships`: generated/declared endpoints, original link ID,
  canonical statement, status, complete meaning, assessment and attributes;
- `worksheet`: selected scope, assessed losses/hazards, control annotations
  and attachment IDs, scenarios, actual context, controller beliefs, review
  records, decision statements and action records with linked material;
- explicit missing-selection indicators and the bounded stage/claim flags.

Rendered labels use the existing complete source/provenance and assessment
helpers, including full selected counterevidence. The reading retains the
complete source records even when a register does not have a graphical node.
Sorting generated display IDs does not establish chronology, order of control
execution or causal precedence.

## Bounds and failure behavior

The extension has a maximum of 128 nodes and 256 edges. Other worksheet
collections and reference lists are bounded at 128. Complete labels/attributes are limited
to 2,000 UTF-16 code units and quoted tokens to 8,000 UTF-16 code units through
the shared `extension_quote` helper. Source remains bounded at 262,144 bytes,
with the common finite-JSON and 2 MiB envelope limits. Literal hash characters
use the established escape handling, preserving source text through Mermaid
preprocessing.

Overflow rejects the projection. No label truncation, counterevidence removal,
shortened source quote or arbitrary removal of a mode field is permitted.
The larger structural limits do not themselves qualify browser readability.

The Python layer can emit a canonically bound drawing whose graph is rejected
by the specialist consumer. That is an explicit stage boundary; it is not
permission to display an unvalidated graph. Existing controller hierarchies
and feedback cycles remain governed by the received specialist implementation.

## Original fixtures and independent expected cases

The new test module exposes `canonical_fixture(mode)` returning
`(record, specification)`, and `fixture(name)` returning the actual projected
view. The required committed JSON files are:

| Fixture | Discriminating content |
| --- | --- |
| `stamp_structure.json` | STAMP partial controller/process inventory, no invented edges or control annotation. |
| `stamp_cast.json` | CAST retrospective contribution, no fabricated UCA category, separate parallel accounts from one supplied controller. |
| `stamp_stpa.json` | STPA UCA with explicit action/context/category/hazard fields, conflicting controller belief, absent feedback, and a separate execution scenario with no UCA. |
| `stamp_context_states.json` | STPA with no selected scenarios; the selected context is withdrawn and its source excluded and late, with an explicit contrary canonical association. |

All four preserve an implemented but ineffective existing action and a complete
review without a selected method-approval decision. They are generated synthetic
cases, not clinical, industrial or operational validation.

Independent literal expectations were specified before projection: the STPA
actual context reports unavailable laboratory confirmation, whereas the
controller-belief statement reports that confirmation was received; the CAST
annotation reports continuation while acknowledgment was absent; the execution
scenario concerns a requested stop command that is not executed. These
declarations retain their original canonical kinds and are not conclusions
deduced by the adapter.

Tests cover the four exact fixture files, mode and canonical immutability,
five-part traceability, all four supplied categories, actual-context/belief
separation, execution scenarios without UCAs, explicit versus omitted feedback,
full withdrawn/excluded/late counterevidence, existing action/review states,
empty selections, typed references and wrong roles, duplicate occurrences,
unsupported fields, stage-two-only graph constraints, forged/rehashed reading
and drawings, exact element bounds, and distinct UTF-16/quoted-token bounds.
Missing or drifted committed fixtures fail rather than skip.

## Execution and handoff evidence

The author ran Ruff formatting/checking, ty and strict basedpyright over the
two owned Python files. One variable redeclaration was corrected; the final
checks reported no diagnostics. The author did not execute producer tests,
Node consumers or browsers.

The representation coordinator reports the following results against the frozen producer
and tests. These are coordinator execution results, not browser observations by
the author:

| Gate | Reported result |
| --- | --- |
| Python producer/fixture regression | 65 passed in 5.42 seconds; inherited AnyIO warning. |
| Focused actual Mermaid consumer | Four tests passed in 4.220 seconds: all three required fixtures rendered in both light and dark SVG themes, plus the independent text-retention oracle. |
| Full Node suite and coverage | 604 tests, zero failures, skips or cancellations, in 56.576 seconds; line/branch/function coverage 99.15% / 92.18% / 99.81%, with unchanged 90/85/95 gates. |
| Root static rechecks | Ruff/check/format, ty and strict basedpyright passed; basedpyright reported zero errors and warnings. Build, browser-entry strict typing and consumer JavaScript syntax checks passed. |

The focused consumers compare actual parsed source with the serialization
manifest and reading, and check complete SVG text, ARIA labels and exported
metadata. Their text-retention oracle accounts for real renderer line breaks,
including breaks inside provenance tokens, while requiring the entire expected
label. They do not mock geometry and do not establish browser layout or
accessibility qualification. The full Node log is
`/tmp/ir-node-evidence-25744/stamp-full-node-coverage.log`.

The representation coordinator generated these committed-consumer candidates from the
frozen factory; runtime generation did not change the producer:

| Fixture | Bytes | SHA-256 |
| --- | ---: | --- |
| `stamp_structure.json` | 64,941 | `570e6f646ddd6eb73eac3494f9cb7744413b5c946eb1a89de0d23606c2a46217` |
| `stamp_cast.json` | 132,436 | `9edd8810acba09f3b2a5a65da03f457ffe9ccec7f8a93ddec614e681e8680a67` |
| `stamp_stpa.json` | 125,661 | `9dd728f17d30a4e293b312c0be134a77f8d0104a9ddf8e0d1777cc094b31dd7b` |

The representation coordinator owns runtime execution, generated fixture publication,
the public TypeScript composition/validation entrypoint, the CAST heading,
Node/browser consumers, PRs and source handoff. Exact commands, raw-log hashes,
source hashes and final qualification gates must be attached to the immutable
candidate before handoff. No actual hosted browser result is asserted here.

This authoring leaf changes only its new producer, tests and contract.
D2/D3, shared registries, schemas, portable guides, dependencies, existing
specialist validators and hosted-only browser guard are unchanged by the
author. No local browser, merge, branch pruning or release is performed.

Three-role exact-source review, hosted layout/accessibility and applicable
full-repository gates remain separate requirements. This increment does not
close #174, complete a full STAMP/CAST/STPA analysis, establish operational
suitability or complete the representations programme. Accountable clinical,
engineering, organisational and legal decisions remain outside diagram
projection.


## Coordinator execution record

Execution used Python 3.12.16, Node 24.24.0, Mermaid 12.4.0 and TypeScript
7.0.2 in the existing focused environment. The package's Node 26.15.0 engine
declaration and the hosted workflow's 24.23.0 pin were not changed. This is
not a claim that the complete locked repository environment was reproduced.

The discriminating runtime commands were:

```sh
PYTHONPATH=test-dependencies python -m pytest -q --tb=short tests/test_investigation_stamp.py
node --test test/wrapped-text.test.mjs test/stamp-canonical.test.mjs
NODE_OPTIONS=--max-old-space-size=768 node --experimental-test-coverage --test-concurrency=2 --test-coverage-include='dist/**/*.js' --test-coverage-lines=90 --test-coverage-branches=85 --test-coverage-functions=95 --test test/*.test.mjs
```

Ruff, format checking, ty, basedpyright, TypeScript build, browser-entry strict
typing and consumer syntax checks also passed. The 604-case full Node run
includes the focused cases; counts must not be added across overlapping runs.

The initial three SVG consumer cases failed because their test helper inserted
a space between every SVG text span, including hard wraps within provenance
tokens. The repaired independent oracle matches successive real text-span
strings against the complete expected label, permitting a line break to replace
existing whitespace or split a long token, and requires the entire label to be
consumed. It also requires exact original text in the accessible label. Its
negative controls reject dropped, reordered or added characters and missing
within-line word boundaries. It does not use the renderer's wrapping function,
mock geometry, or alter production/fixture bytes.

Provisional independent acceptance review found and closed two consumer gaps:
the registered STAMP profile now triggers the method/profile/source agreement
guard even when method/source are changed, and complete reading bindings and
relationships must agree with the parsed source, including duplicate identity,
kind and status fields. The final 33 composition cases cover these conditions.

The package source inventory was compared with parent tree
`23db90d93c9d9e6e49261097d216946ca0ce049f`: all 162 unchanged package files match their Git
blob identities. Only the three declared TypeScript files differ, and only
the eight declared package test/helper/fixture files are added. No missing or
unrelated additional package source file was found.

| Raw log | Bytes | SHA-256 |
| --- | ---: | --- |
| `stamp-pytest-first.log` | 798 | `305b7d380a28b5cfa017f96a8105d14c9d477781e6a640e144a926c5f1301fcd` |
| `stamp-composition-first.log` | 4128 | `43f4c8e063b617c813ee7342f3d9cca505d3fc048a1bd8ea183584c6cc462802` |
| `stamp-composition-parity.log` | 1989 | `996745caf7f31df9897b04e470253c804000e1ff4c496cce483ed2dfb565c19a` |
| `stamp-composition-reading-parity.log` | 3053 | `afd91f8b0fc9417611650601efed8773907bc413822016914e9d91eca69300fd` |
| `stamp-consumer-first.log` | 2713 | `bb1af5d3ff885b3082bff0f1b553ab7d76e94c810ac7e1e990fd26148e6ef051` |
| `stamp-consumer-repaired.log` | 548 | `49f9f26e72fda75b0b9848a36cce6e374e66f6b1c0ff959c0a24d3ef1ca33345` |
| `stamp-full-node-coverage.log` | 47043 | `809e34502f71ad255fefa08a242a50abf7ae37ce6875948694a0815cc64958b1` |

Producer SHA-256: `db02cdbf28f60775df5f8b05cfaa5b66ad7d49dc6d1775e6076eb079ad8b8fc2`
(27,927 bytes). Python test SHA-256:
`34e8ee23b956dd6da33fb0bcdebe6e0b5655baf251fed4fd9867ce878a4fea37`
(33,756 bytes). Logs are retained in the Library qualification evidence pack.
Exact-candidate three-role approval and genuine hosted browser execution remain
pending at this candidate. Integration, merging, branch pruning and release
remain with their existing owners.

## Review findings and bounded repair after the initial candidate

The execution record above applies to the initial reviewed attempt
`066c7569`. It is not final method approval and does not qualify the repaired
source. Two confirmed source findings are addressed in this revision:

1. CAST attachment labels still used the generated phrase
   `Supplied unsafe_action relationship`, despite the retrospective node
   wording. The producer now uses `Supplied control-contribution relationship`
   in CAST mode and explains the display alias in its limitations. Raw
   `unsafe_action` kinds, occurrence IDs, endpoints, source bindings and
   assessments remain unchanged. A literal regression checks all three CAST
   attachments, their exact transport identities and manifest parity; the
   STPA expectation retains its established wording.
2. Actual-context attributes contained only selected ID/kind/text, omitting
   review, withdrawal and source states. Each selected context now uses the
   existing complete `stored()`/`defence_entity_label` path under the same
   actual-context heading. A literal regression supplies a withdrawn context
   from an excluded, late source with no scenarios, and requires the complete
   original text, all states and provenance in the attribute. Context is not
   derived from scenarios or controller beliefs. Existing strict quoted
   attribute bounds remain effective; nothing is truncated.

The no-scenario regression and the required fourth consumer fixture
`stamp_context_states` share one factory construction. It retains an explicitly
supplied `contradicts` association to the existing contrary account; the shared
label marks that account as related and preserves its states. No additional
actual-context selection or control node is inferred from the association.

The representation coordinator separately owns the renderer's presentation
aliases for captions, titles and ARIA, and visible context/category text blocks.
Those changes preserve the original machine metadata and are outside this
producer's three-file scope. Fixtures have not been edited by the author.
Regeneration, Python and actual consumer re-execution, exact-source review and
hosted browser qualification are pending for this repaired source. Earlier
passing counts must not be reported as validation of the repair.

The author reran formatting, Ruff, ty and strict basedpyright on the repaired
producer and test files using the existing `test-dependencies` environment.
All checks passed; basedpyright reported zero errors, warnings and notes.
The author did not execute the revised fixture factory, pytest, Node consumers
or browsers, and did not change generated fixture JSON.

## Repaired-source execution and review closure — 21 December 2026 (Brisbane)

This receipt supersedes the repaired-source pending execution/review statements
above. It does not erase the initial attempt, its failed test-oracle run or the
two substantive review findings. The reviewed repair is
`dd99a91674475c64e917e625cec23ffad58b33ac`, tree `9b45ae16aad237f47e43f28effbebef5821f616d`,
with parent `066c7569d8e904c962155b806fbcce601b920c7a`. At the time of exact-source review, all fifteen cumulative leaf files
matched that immutable candidate. This publication adds only this receipt to
the contract. The package inventory contains 174 files and
matches the candidate, including all unchanged shared files and the hosted-only
browser guard.

| Repaired-source check | Observed result |
| --- | --- |
| Python canonical producer, literal method expectations and committed fixtures | 68 passed; 7.11 seconds; one inherited AnyIO deprecation warning |
| Actual Mermaid SVG consumers and independent text oracle | 5 passed; 3.402398736 seconds; four fixtures rendered in both themes |
| Complete Node package suite | 605 passed; zero failures, skips or cancellations; 57.931153725 seconds |
| Coverage, with unchanged 90/85/95 gates | 99.15% lines, 92.22% branches, 99.81% functions |
| Strict TypeScript build and browser-entry typing | Passed |
| Node/browser consumer syntax | Passed |
| Python formatting, Ruff, ty and strict basedpyright | Author's repeated checks passed; zero basedpyright diagnostics |

The five focused Node cases are included in the full 605-case run and must not
be added to it. This execution used the focused runtime described above, not a
claim of complete repository-environment reproduction.

Producer SHA-256: `4de1504c0a2ba78652aac29eccc75763d8673333a2805d5aa1e1140047152568`
(28,175 bytes). Python test SHA-256:
`7fdaf84b0ede4d758f950177e02d845beea1709e83b4ed74ed95d9ec2025654e`
(38,312 bytes).

| Repaired execution log | Bytes | SHA-256 |
| --- | ---: | --- |
| `stamp-pytest-repaired.log` | 798 | `be9087a47234e77715973437b97c8c822e4b25e8f7d74a4745527230cc3fe4ec` |
| `stamp-consumer-final-repair.log` | 667 | `5021dad7caa5faa507ac645da25d108548ef6db068503c68fd5da0bb2b4e6485` |
| `stamp-full-node-final-repair.log` | 47178 | `c996e33979b86e81364dfcf4ebca69405f2b273bd6bc51ccc570c48678175661` |

Three separate source-review roles approved this exact repaired candidate:
method/evidence, safety/evidence/privacy, and acceptance/maintainability. The
method reviewer closed CAST's generated-wording finding; the safety reviewer
closed the omitted actual-context states. Acceptance independently checked the
174-file package inventory and retained runtime logs. Reviewers did not execute
the producer or browser and did not author this repair. These are same-model-
family reviews, not independent-model or human qualification.

The repaired source is ready for a coherent systems-method family PR. This
receipt-only publication does not change any tested producer, renderer, consumer
or fixture bytes. Genuine hosted browser geometry, contrast, clipping, collision,
keyboard, narrow-viewport, CSS-zoom and export/re-import checks remain open.
The earlier families' hosted failures are being diagnosed separately; their
results do not qualify this repair. Applicable full-repository gates also remain
open. No method issue is closed on this source review alone. Integration,
merging, shared-registry ownership, pruning and releases remain with the
established owners.
