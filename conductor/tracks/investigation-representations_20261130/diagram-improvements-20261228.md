# Investigation diagram improvements and additional views

Assessment date: **28 December 2026, Australia/Brisbane client date**.

The [29 December continuation](./receiving-20261229.md) updates implementation
and receiving status. The assessment and its earlier failed-check evidence below
remain dated records; the subsequent receipt identifies which blockers were
resolved and which acceptance decisions remain open.

Prioritise semantic correctness and the retained dense-label legibility holds,
then add small views over the existing source contracts. Barrier assurance,
explicit change comparison and the remaining HFMEA decision-tree profile offer
the clearest next increments. The assessment does not identify a need for
another standalone Mermaid grammar at this stage.

## Source, status and ownership

The inspected rcagent baseline is
[`1d5ae969b39bbcce4831017b4251bc48814a74e2`](https://github.com/edithatogo/rcagent/commit/1d5ae969b39bbcce4831017b4251bc48814a74e2),
the receiving commit for [PR #332](https://github.com/edithatogo/rcagent/pull/332).
Current upstream architecture was inspected at Mermaid develop
[`ef22d26f0e006097633e95145c004f625708b6da`](https://github.com/mermaid-js/mermaid/commit/ef22d26f0e006097633e95145c004f625708b6da).
This is a source-bound assessment, not a claim that either moving branch remains
at that revision.

The owner authorised proceeding with recommendations and submitting completed
work upstream. Submission, maintainer acceptance, receiving merge and release
must still be recorded as separate observed events. A community listing can
identify all twelve completed external implementations; it does not constitute
twelve native implementation PRs or complete their Mermaid 13 ports.

Track 18 / [#162](https://github.com/edithatogo/rcagent/issues/162) owns this note.
Existing method, source-contract and assurance owners retain their scopes.
[PR #333](https://github.com/edithatogo/rcagent/pull/333) was open at this
assessment and owns the remaining canonical browser fixtures and current
metadata/navigation reconciliation. This note does not edit those files or
replace that receiving work.

## What is implemented and what remains proposed

The [package manifest][R1] pins Mermaid **12.4.1**, Node **26.15.1** and
Chevrotain **13.6.0**. It declares version `0.1.0`, `private: true` and
Apache-2.0. The source repository is public; `private: true` prevents npm
publication. The companion documentation change reconciles present-tense README
and BPMN compatibility text with those pins. Historical qualification records
retain their original versions and results.

| Layer | Implemented scope at the inspected baseline | Boundary |
| --- | --- | --- |
| Existing native Mermaid types | Flowchart, timeline, sequence, state, Ishikawa, Event Modeling, Swimlane, Cynefin and other types identified in the native reuse audit | Reuse the installed engine; parser availability does not qualify every generated visual |
| Optional external drawing package | Bowtie, fault tree, event tree, causal loop, XmR, FRAM, AcciMap, STAMP, Domain Storytelling, BPMN collaboration subset, Swiss Cheese and SEIPS | Explicit package registration is required; these are not automatically available in GitHub Markdown or Mermaid 13 |
| Canonical investigation adapters | Source-bound generated-synthetic projections received through the IR03–IR12 implementation leaves, including PR #332 | Canonical validation, supplied assertions, numerical checks and qualified rendering remain distinct |
| Further views in this note | Ranked below, with existing owners and bounded acceptance criteria | Proposals until their own implementation and receiving evidence exists |

The [native reuse audit][R2] records the historical native parser checks. Check
the actual receiving runtime before using its syntax or treating an older
receipt as current evidence.

Several entries in the [2 December candidate note](./additional-diagrams-20261202.md)
now overlap delivered work:

| Earlier candidate | Existing implementation | Remaining useful question |
| --- | --- | --- |
| Evidence, findings, actions and effectiveness | [Action projection][R3] | Add measure/review definitions only when their source contract exists; implementation alone must not imply effectiveness |
| Events-and-conditions chronology | [D2 partial-order and D3 decision-time projection][R4] | A clearer conditions/gaps presentation, without replacing temporal admission |
| HFMEA process/failure view | [Scale-separated FMEA/HFMEA worksheet][R5] | The versioned decision-tree profile and its recorded rationale |
| Work-as-done comparison | [Versioned SEIPS profiles][R6] | Explicit prior/typical/designed baseline comparison where the existing viewpoint semantics do not fit |

The canonical and drawing layers also have different method coverage.
[Canonical Bowtie][R7] includes escalation factors, escalation-factor controls
and shared barrier bindings. It deliberately uses native flowchart because the
six-type `bowtie-beta` extension cannot represent those escalation roles.
[Canonical STAMP][R8] already retains losses, hazards, scenarios, actual contexts
and separate controller beliefs. Do not propose these as missing from the
canonical work merely because its standalone drawing grammar is narrower.

## Ranked improvements to existing diagrams

### I0. Correct unsupported decision-display semantics

**Owner:** IR12 / [#190](https://github.com/edithatogo/rcagent/issues/190),
consuming the existing Track 12/13/17 boundaries.

Source inspection found that `project_decision_display` sorted decision points
by identifier and connected adjacent points with edges labelled `declared
sequence`. Its input has no precedence relationship field. The same inventory
set `retrospective_leakage_prevented_by_compartment=true` from supplied compartment
labels, without performing D3 recipient/cutoff admission.

The correction is submitted in [PR #336](https://github.com/edithatogo/rcagent/pull/336),
head `d8601908edce737414f0dba5fbfcdd3ad18dffcc`, against PR #333's branch. It changes
[`tools/investigation_decision_display.py`](https://github.com/edithatogo/rcagent/blob/d8601908edce737414f0dba5fbfcdd3ad18dffcc/tools/investigation_decision_display.py)
with focused regressions in
[`tests/test_investigation_decision_display.py`](https://github.com/edithatogo/rcagent/blob/d8601908edce737414f0dba5fbfcdd3ad18dffcc/tests/test_investigation_decision_display.py).
It emits an unordered inventory, labels compartments as declared, preserves the
supplied fields, and records:

```text
chronology_inferred = false
decision_time_admission_performed = false
retrospective_leakage_prevented_by_compartment = false
```

The existing hindsight-prevention key is retained with its corrected false
value. D3 admission and its semantics are unchanged. The inventory's limitations
direct consumers needing verified recipient/cutoff availability to that existing
path.

**Observed local verification:** three pytest-discoverable functions were run
through standard-library `unittest.FunctionTestCase`, using actual canonical
admission and projection, without mocks. Python was **3.12.16** and jsonschema
**4.26.0**. Before production edits, two semantic regressions failed and the
preservation check passed. After correction all three passed. The cases cover
six identifier permutations, all three supplied compartments, authority
references, uncertainty, counterevidence, unchanged input and projection replay.
Python AST parsing and `git diff --check` also passed.

An initial fixture omitted the required `uncertainty` field and failed admission;
the fixture was corrected before reproducing the production defects. That
fixture-authoring error is separate from the two semantic failures.

| Corrected file | SHA-256 at local handoff |
| --- | --- |
| `tools/investigation_decision_display.py` | `c8a5aa10e2d546a7cda56228bb3902474b305a97ea4e19d79367432d91b57db8` |
| `tests/test_investigation_decision_display.py` | `747204bd7e79a0148c5e9148ae9fa0b2d6867383c272922f6f8fc0976b0cf652` |

The before/after execution logs have SHA-256
`fc292726175930def65115392e6b1be68eadd8963fac4482814d7e88a1eb29cb`
and `24ec286bf9dbb70e221b7894a2e4aaa75d9b5513938c7d2e4539efe2cd596a8c`.
Locked pytest, Ruff, ty, basedpyright, full repository validation and hosted
Mermaid qualification were not executed in this local environment. These local
results do not establish receiving or visual acceptance.

**Integration evidence:** PR #336 also regenerates PR #333's `decision_display.json`
through the corrected producer. Replay verification passed; the canonical record
and worksheet were unchanged. The source fingerprint remains
`sha256:1eb3d081a7363f4fabaf9f4d11d8473b499628dfa2cb378852f2c3b3707de781`;
the corrected view fingerprint is
`sha256:0d3803f1dbea8a7a55c4c3e51f21c6154b228b43cee51219668677768d5f44e8`.
Independent agent review found no blocking semantic finding. Receiving checks
are recorded separately in the [submission ledger](./upstream-submissions-20261228.md).
Hosted Python 3.11/3.15.2, Linux/macOS/Windows validation, complete matrix
branch coverage and parser/render checks subsequently passed at #336's head.
The overall browser gate remains failed on the six unchanged Causal Loop
collision cases recorded below; all nine decision-display cases passed.

PR #333's original fixture must not be received independently of this correction.
If #333 merges first, retarget #336 to master and repeat applicable receiving
checks. Neither correction nor fixture is described as merged by this note.

### I1. Resolve the dense-label legibility holds

**Owners:** IR05 / #165, IR08 / #175 and the existing shared visual-assurance
lane #189.

The [canonical native-label receipt][R9] retains two holds. Native Ishikawa wraps
provenance-heavy labels into narrow columns despite geometry passing; its
explicit flowchart fallback remains necessary. Fault-tree screenshot inspection
also retained a dense-provenance legibility hold after its new browser cases
passed. The [FTA contract][R10] preserves complete labels and rejects oversized
input; it does not permit silent truncation.

The later [#336 hosted browser run](https://github.com/edithatogo/rcagent/actions/runs/52300383510/job/161746228246)
adds a concrete Causal Loop layout hold: 513 cases passed and six
`causalloop_hypothesis.json` cases failed the actual text-collision assertion,
covering both themes and wide, narrow and 200% CSS zoom presentations. All nine
decision-display cases passed. The CLD fixture and renderer were unchanged by
#336. The [receiving note on #333](https://github.com/edithatogo/rcagent/pull/333#issuecomment-8151578176)
preserves that result and the failure-log identity; this is an unresolved layout
failure, distinct from the earlier screenshot-only legibility holds.

**Smallest deliverable:** one layered presentation profile. Keep the substantive
claim, supplied status, uncertainty and stable reference in the drawing. Place
complete provenance in a nearby indexed reading table. Move repeated view-wide
scope text to a heading or legend. This is a presentation change over the same
source, not automatic summarisation or a weaker admission contract.

**Acceptance:** full claims and counterevidence survive export; shared identities
remain shared; no field disappears because a graph is dense. Inspect actual
dense screenshots at the existing wide, narrow and magnified settings in
addition to geometry, contrast and keyboard checks. Full detail must be
available without hover. Keep the explicit fallback where the native shape
still cannot present the content legibly.

### I2. Make coverage and interpretation visible

**Owners:** #183 inventory, #189 assurance, each consuming method leaf.

Maintain separate coverage for extension grammar, canonical profile, test
fixtures, actual rendered qualification and upstream receiving. A valid
extension drawing is not proof that the richer canonical profile survived.
Unsupported fields must select an explicit supported presentation or fail;
they must not silently disappear.

Use a compact legend for supplied relationship meanings and status. Preserve
text or shape distinctions so colour is not the only cue. Keep observed account,
hypothesis, contested assertion, missing assessment and accepted finding
distinguishable. Do not apply one global status vocabulary where method
semantics differ.

**Acceptance:** a change in identifiers, declaration order, category membership
or layout does not introduce chronology, causal contribution, consent,
effectiveness or authority. Add discriminating checks where an adapter actually
derives relationships; another generic testing framework is unnecessary.

### I3. Extend the bounded Bowtie drawing only after its first port

**Owner:** IR06 / #169, with upstream #8841 and #8839 retained.

The existing canonical escalation model is a useful candidate for a subsequent
extension increment. Reuse its distinctions between the shared barrier and a
particular control placement. An escalation factor must target the intended
placement; degradation must not propagate automatically to every placement
sharing the barrier ID.

**Acceptance:** positive and negative examples preserve preventive/recovery
roles, target identity and uncertainty. Current six-role upstream scope remains
a separately reviewable first increment. No probabilities, independent barrier
effects or new canonical barrier entity are inferred from drawing the extension.

## Ranked additional views

### A1. Barrier assurance matrix

**Owners:** IR06, [#168](https://github.com/edithatogo/rcagent/issues/168) and
[#169](https://github.com/edithatogo/rcagent/issues/169).

Start with a table over existing method-scoped barrier bindings, linked to the
Bowtie and defence-layer views. Show intended function, supplied assessment,
support and counterevidence, assessment date and responsible role when present.
DOE distinguishes a barrier's presence, use and performance and does not treat
every failed barrier as a causal factor [M1].

**Acceptance:** shared barriers are not counted as independent defences. Supplied
absent, unused, degraded, failed and unknown assessments must not be collapsed
into one failure flag. Where the existing four-state layer profile cannot
express a distinction, retain its supporting statement in the table rather than
mislabel it in the layer diagram. Action implementation, inspection and measured
effectiveness remain separate. Reuse existing factor/action identities; add no
canonical barrier schema in the renderer.

### A2. Explicit change-analysis comparison

**Owner:** IR05 / [#167](https://github.com/edithatogo/rcagent/issues/167),
retaining IR07 ownership of consumed temporal facts.

Provide a paired table of the incident description and an explicitly identified
baseline. Link to SEIPS or process drawings where their declared semantics fit.
DOE's change-analysis method compares the incident with a prior or designed
situation and evaluates the differences separately [M1].

**Acceptance:** distinguish prior, typical and designed baselines; retain each
side's sources and observation dates. Missing information is not a difference,
and a difference is not automatically causal. Preserve attributed disagreement
and multiple baselines where they are supplied. Do not silently redefine
`as_done` or `as_imagined` to mean before/after.

### A3. HFMEA decision-tree profile

**Owner:** IR09 / [#170](https://github.com/edithatogo/rcagent/issues/170).

Extend the existing scale-separated worksheet with an explicitly versioned
decision-path record and action/outcome references, using native flowchart and
tables. The VA's January 2021 guide treats its decision tree as a step after
hazard scoring, considering single-point weakness, existing controls and
detectability, with stop/proceed rationale recorded [M2].

**Acceptance:** exercise every branch; a low hazard score alone must not create
an automatic stop. Unknown responses remain unresolved. Preserve the supplied
assessment and rationale at each branch. Generic FMEA RPN and HFMEA scoring
remain separate, and the displayed path does not become an autonomous clinical
or organisational decision. Do not build another scoring engine merely to draw
the existing worksheet.

### A4. Events-and-conditions presentation

**Owner:** IR07 / [#171](https://github.com/edithatogo/rcagent/issues/171).

Add an optional conditions/gaps view over the existing D2 partial order. Use
native flowchart, sequence or swimlane only where the supplied relations fit.
A new temporal renderer requires a demonstrated need for interval geometry or
concurrency that the existing routes cannot meet.

**Acceptance:** preserve unknown ordering, equal times, inconsistent clocks,
missing evidence and concurrent activity. Occurrence windows must not be
relabelled as activity duration. Recording and availability remain distinct.
Conditions, temporal precedence and proposed causal contribution use different
relationship meanings. A generic swimlane is not claimed to implement complete
STEP or another named methodology.

### A5. SRE dependency and incident-propagation snapshots

**Owner proposal:** #162 for routing to the existing IR08/IR10 views and IR07
temporal owner; no separate implementation lane is registered by this note.

Pair a declared service-dependency map with the supplied incident relationships
using native flowchart. Reuse CLD when the actual question concerns a signed
feedback hypothesis. Google's SRE account of cascading failures demonstrates
why topology and the feedback mechanism explaining an incident are related but
different views [M4].

**Acceptance:** static dependency is distinct from observed or hypothesised
propagation. Scope, source and observation time are explicit. Shared services
retain one identity. Retries, queue feedback, recovery and failed handoffs are
shown only when supplied. Use generated-synthetic service descriptions for the
initial profile; no discovery, incident execution or automated action is added.

### A6. Structured safety/change argument

**Owner proposal:** #162 with Track 13 assurance and existing action owners.

Assess a labelled claim–argument–evidence flowchart before proposing a dedicated
notation. Keep assumptions, unresolved claims, counterevidence and review
disposition explicit. The earlier candidate note records that complete GSN
conformance rules were not verified; do not turn that historical access limit
into a conformance claim.

**Acceptance:** connectivity is not approval or proof. Broken references fail;
undeveloped claims remain visible. Engineering tests cannot be relabelled as
clinical qualification. A requirement diagram is used only for genuine
requirement relationships. A formal GSN profile needs a fresh complete-standard
and rights review before that name is used as a conformance assertion.

### Extension of completed action traceability

The existing action projection explicitly reports that safety-work 1.1 does not
supply due dates or measure/review definitions. A later measure-and-review
worksheet is useful once its source contract is agreed. NHS England connects
areas for improvement, actions, measures and subsequent review [M3]. Preserve
implementation versus effectiveness, adverse balancing outcomes and contrary
evidence. Do not invent measure definitions or due dates in the renderer.

## Mermaid 13 port boundaries

The current upstream [contribution rules][U1] and [new-diagram guide][U2] require
a fresh architecture port. The old `registerExternalDiagrams` name alone is not
evidence of compatibility: rcagent's [v12 integration][R11] returns a mutable
database/parser/DOM-renderer definition, while the current upstream pipeline
uses pure plugin stages.

| Concern | Required port boundary |
| --- | --- |
| Package | One `packages/diagram-<type>` package and its manifest; use the current upstream registration/generation path |
| Parser | Handwritten tokenizer/parser, source-spanned diagnostics, AST/symbol information, documented grammar and editor facet |
| Model and state | Plain cloneable data; no retained mutable module configuration or cross-render state |
| Layout | Measure through the supplied render context; do not use browser geometry APIs |
| SVG rendering | DOM-free `SvgWriter` output, separated from measurement/layout |
| Theme and fonts | Read theme variables/context; replace the current fixed two-palette and monospace assumptions |
| Dependencies | Respect `core`/`shared`/diagram package boundaries; new published runtime dependencies require upstream agreement |
| Documentation and tests | Add the native syntax/examples, source mapping, applicable conformance, type, structural, performance and visual evidence for the new path |
| Provenance | Preserve actual Apache-2.0 source provenance and the BPMN parser's retained MIT notice; resolve source credit and licensing through the contribution process |

The generic diagram source closures can inform these ports. Keep Python
canonical adapters, case schemas, downstream canonical fixtures and
`canonical-view.ts` in rcagent. They are consuming application contracts,
not dependencies of a general Mermaid diagram type. A v12 browser receipt does
not qualify the port's new layout or theme path.

BPMN [#8166](https://github.com/mermaid-js/mermaid/pull/8166) and
[#8167](https://github.com/mermaid-js/mermaid/pull/8167), and Domain Storytelling
[#7943](https://github.com/mermaid-js/mermaid/pull/7943), remained existing
open implementation efforts when inspected. Their tracker/issue state must not
be substituted for native merge evidence. Contribute bounded conformance or
regression work to those owners rather than duplicate their full implementations.
The other specialist types need their own reviewed native port and verification
at the submitted revision before being described as upstream support.

The [submission ledger](./upstream-submissions-20261228.md) records the actual
contributions: Mermaid [#9576](https://github.com/mermaid-js/mermaid/pull/9576)
lists all twelve external extensions and has passed its applicable upstream
checks; [#9577](https://github.com/mermaid-js/mermaid/pull/9577) is the bounded
Bowtie v13 draft with native registry, editor and SVG/ASCII/Unicode integration. The focused author-branch follow-ups are
[bsydow/mermaid #2](https://github.com/bsydow/mermaid/pull/2) for Domain
Storytelling and [filipsajdak/mermaid #3](https://github.com/filipsajdak/mermaid/pull/3)
for BPMN. Their remaining qualification gates are explicit in those PRs.

## Delivery and acceptance sequence

1. Receive the submitted decision-inventory repair and its regenerated canonical
   fixture through #336, preserving the active #333 receiving lane.
2. Reconcile present-tense compatibility and coverage documents without
   rewriting historical receipts.
3. Complete the remaining qualification of the submitted upstream contributions and
   record actual receiving outcomes, distinguishing community discovery from
   native code ports.
4. Address dense-label readability through a small presentation profile and
   actual visual acceptance.
5. Start A1–A3 one bounded view at a time under their existing owners. Assess the
   later candidates when a consuming question demonstrates the need.

Each implementation should retain a synthetic positive/negative contract,
source identities, semantic checks and any separately required numerical and
rendering evidence. Agent review is repository engineering review; operational,
clinical, legal, organisational and cultural authority remains with its
accountable process. No new deployment or clinical qualification is asserted by
this assessment.

## Sources

Repository links below are pinned to the inspected baseline. Primary method
sources were opened on the assessment date. They inform method and software
design; they do not establish Australian jurisdictional applicability. No
branded template, source diagram or example asset is copied.

- **R1:** [Package manifest](https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/packages/mermaid-investigation-diagrams/package.json).
- **R2:** [Native reuse audit](https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/packages/mermaid-investigation-diagrams/docs/native-reuse-audit.md).
- **R3–R8:** Canonical source adapters linked at their first use above.
- **R9–R10:** Native-label and FTA qualification/contract records linked above.
- **R11:** [Existing external integration](https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/packages/mermaid-investigation-diagrams/src/integration.ts).
- **U1–U2:** Current upstream contribution and new-diagram guides linked above.
- **M1:** US Department of Energy, [DOE-HDBK-1208-2012, Volume I](https://www.energy.gov/documents/doe-hdbk-1208-2012vol1pdf), July 2012, sections 2.6.4 and 2.6.6. Method reference, not a claim of current mandatory policy.
- **M2:** VHA National Center for Patient Safety, [HFMEA Guidebook](https://www.patientsafety.va.gov/PATIENTSAFETY/docs/joe/HFMEA-Guidebook-January2021.pdf), January 2021, especially pages 19–22.
- **M3:** NHS England, [Safety action development guide](https://www.england.nhs.uk/wp-content/uploads/2022/08/B1465-Safety-action-development-v1.1.pdf), August 2022, process overview and measure/review sections.
- **M4:** Google, [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/), SRE book chapter 22; retrieved primary publisher text.

[R1]: https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/packages/mermaid-investigation-diagrams/package.json
[R2]: https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/packages/mermaid-investigation-diagrams/docs/native-reuse-audit.md
[R3]: https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/tools/investigation_representations.py
[R4]: https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/tools/investigation_timeline.py
[R5]: https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/tools/investigation_fmea.py
[R6]: https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/tools/investigation_seips.py
[R7]: https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/tools/investigation_bowtie.py
[R8]: https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/tools/investigation_stamp.py
[R9]: https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/conductor/tracks/investigation-representations_20261130/canonical-native-labels-qualification-20261221.md
[R10]: https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/conductor/tracks/investigation-representations_20261130/ir08-faulttree-contract-20261221.md
[R11]: https://github.com/edithatogo/rcagent/blob/1d5ae969b39bbcce4831017b4251bc48814a74e2/packages/mermaid-investigation-diagrams/src/integration.ts
[U1]: https://github.com/mermaid-js/mermaid/blob/ef22d26f0e006097633e95145c004f625708b6da/packages/docs/community/contributing.md
[U2]: https://github.com/mermaid-js/mermaid/blob/ef22d26f0e006097633e95145c004f625708b6da/packages/docs/community/new-diagram.md
[M1]: https://www.energy.gov/documents/doe-hdbk-1208-2012vol1pdf
[M2]: https://www.patientsafety.va.gov/PATIENTSAFETY/docs/joe/HFMEA-Guidebook-January2021.pdf
[M3]: https://www.england.nhs.uk/wp-content/uploads/2022/08/B1465-Safety-action-development-v1.1.pdf
[M4]: https://sre.google/sre-book/addressing-cascading-failures/
