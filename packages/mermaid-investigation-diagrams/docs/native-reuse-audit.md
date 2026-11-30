# Native Mermaid reuse and catalogue coverage audit

The [qualification receipt](qualification-results.md) records the later fresh
hosted executions, including all 17 native parser checks before and after
extension registration. Historical parser evidence below remains labelled.

## Evidence boundary

This audit maps all 28 children of [catalogue #162](https://github.com/edithatogo/rcagent/issues/162), #163–190, plus the existing AcciMap owner #139. It records diagram-code coverage separately from canonical-record integration, method qualification and operational acceptance.

The installed dependency inspected and exercised was **Mermaid 12.4.0**. Its official source is commit [9f93a44a36e46a36b1379f9de72fb1ee5684ee3f](https://github.com/mermaid-js/mermaid/tree/9f93a44a36e46a36b1379f9de72fb1ee5684ee3f), referenced by annotated tag `mermaid@12.4.0` (`36d2f322483700dfd060c02f3c73a7f68c1435dc`).

The pinned [diagram orchestration](https://github.com/mermaid-js/mermaid/blob/9f93a44a36e46a36b1379f9de72fb1ee5684ee3f/packages/mermaid/src/diagram-api/diagram-orchestration.ts), Git blob `0425f00517f8d7ebd01e86c2e137e25b19e33589`, registers Ishikawa, Event Modeling, Swimlane and Cynefin. These do not require replacement extension parsers.

Before the executor became unavailable, an independent local run initialized the installed dependency with strict security, registered **no external definitions**, and called `mermaid.parse` on minimal synthetic sources for each of the 17 native types below. All 17 passed with the reported native type IDs. This proves parser availability on that local run. The restored fixture files in this candidate require a fresh CI run; no browser, accessibility, hosted-CI or receiving-branch acceptance is inferred from the parser run.

## Complete issue mapping

Native means executable code supplied by the pinned Mermaid dependency. Extension means this package's registered parser/validator/SVG implementation. Several methods can use the same native engine without duplicating it. The original twelve skill templates retain their separate admission status.

| Issue | Subject | Diagram implementation to consume | Boundary outside the drawing engine |
| --- | --- | --- | --- |
| [#163](https://github.com/edithatogo/rcagent/issues/163) | RCA² | Native `flowchart`, `requirementDiagram`, `kanban`; `xychart-beta` or XmR for measurements | Recommendation, implementation and demonstrated effectiveness remain different states. |
| [#164](https://github.com/edithatogo/rcagent/issues/164) | Five Whys | Native `flowchart` | Preserve competing branches and insufficient-evidence stops; questions do not prove a unique cause. |
| [#165](https://github.com/edithatogo/rcagent/issues/165) | Fishbone / Ishikawa | Native `ishikawa-beta`; existing `mindmap` fallback | Factor taxonomy and assertion status are supplied. |
| [#166](https://github.com/edithatogo/rcagent/issues/166) | Yorkshire factors | Native `mindmap`, optionally Ishikawa | Source edition, applicability and factor identity are not inferred. |
| [#167](https://github.com/edithatogo/rcagent/issues/167) | SEIPS | Extension `seips-beta`; existing native `flowchart` fallback | Work-system interaction is not a proven causal or numerical effect. |
| [#168](https://github.com/edithatogo/rcagent/issues/168) | Swiss Cheese | Extension `swisscheese-beta` | Visible holes and alignment do not establish actual defence failure. |
| [#169](https://github.com/edithatogo/rcagent/issues/169) | Bow-Tie and barrier analysis | Extension `bowtie-beta`; native `flowchart` for a separate barrier worksheet | The methods share identities but remain distinct; barrier state is declared. |
| [#170](https://github.com/edithatogo/rcagent/issues/170) | FMEA | Native `quadrantChart`, associated tables and optional `xychart-beta` | A quadrant is not a complete FMEA worksheet or justification for ordinal arithmetic. |
| [#171](https://github.com/edithatogo/rcagent/issues/171) | Timeline / handovers | Native `timeline`, `gantt`, `sequenceDiagram`, `stateDiagram-v2`; `flowchart` for partial order | Preserve occurrence, recording and availability times; do not totalise uncertain order. |
| [#172](https://github.com/edithatogo/rcagent/issues/172) | HFACS | Native `flowchart` or `mindmap` | Taxonomy assignment and edition remain supplied assertions. |
| [#173](https://github.com/edithatogo/rcagent/issues/173) | London Protocol | Native `mindmap`, `flowchart` and chronology views | The method does not require a separate graph engine. |
| [#174](https://github.com/edithatogo/rcagent/issues/174) | STAMP / CAST / STPA | Extension `stamp-beta` for control structures | A control structure is not complete CAST/STPA or hazard/constraint validation. |
| [#175](https://github.com/edithatogo/rcagent/issues/175) | Fault tree | Extension `faulttree-beta` | Do not infer independence or unsupported probabilities. |
| [#176](https://github.com/edithatogo/rcagent/issues/176) | Event tree | Extension `eventtree-beta` | Branch order and conditional scenario assumptions remain explicit. |
| [#177](https://github.com/edithatogo/rcagent/issues/177) | Causal loop | Extension `causalloop-beta` | Loop classification is conditional on supplied signs, not causal proof. |
| [#178](https://github.com/edithatogo/rcagent/issues/178) | XmR / SPC | Extension `xmrchart-beta`; native `xychart-beta` for general plotting | Baseline, missingness, denominator, scale and interpretation have separate contracts. |
| [#179](https://github.com/edithatogo/rcagent/issues/179) | FRAM | Extension `fram-beta` | Six-aspect couplings are not substituted with causal claims or simulated resonance. |
| [#180](https://github.com/edithatogo/rcagent/issues/180) | Domain Storytelling | Extension `domainstorytelling-beta` | Preserve shared actors, sentence-specific objects, concurrent numbers and exact annotation targets. |
| [#181](https://github.com/edithatogo/rcagent/issues/181) | Event Modeling / Eventstorming | Native `eventmodeling`; optional `timeline` / `flowchart` | Eventstorming remains a distinct workshop practice, not an additional native keyword. |
| [#182](https://github.com/edithatogo/rcagent/issues/182) | Swimlane / optional BPMN | Native `swimlane-beta`; extension `bpmn-beta` for its documented subset | Swimlanes do not imply BPMN conformance; the extension is not a process execution engine. |
| [#183](https://github.com/edithatogo/rcagent/issues/183) | Compatibility registry | All 17 native engines below and specialist extension registration | Existing inventory PR #192 remains its owner; do not duplicate source-template admission. |
| [#184](https://github.com/edithatogo/rcagent/issues/184) | Cynefin | Native `cynefin-beta` | Domain placement is supplied sensemaking, not automated severity classification. |
| [#185](https://github.com/edithatogo/rcagent/issues/185) | Action / CAPA traceability | Native `requirementDiagram`, `kanban`, `flowchart`, `xychart-beta`; XmR where applicable | Completion, effectiveness, balancing outcomes and causal benefit remain separate. |
| [#186](https://github.com/edithatogo/rcagent/issues/186) | Review pathways | Native `flowchart`, `swimlane-beta`, `stateDiagram-v2`, `sequenceDiagram` | HEAPS #140, death review #126 and jurisdictional authority retain specialist ownership. |
| [#187](https://github.com/edithatogo/rcagent/issues/187) | Participation / Just Culture / disclosure | Native `journey`, `sequenceDiagram`, `flowchart` | Account, participation, consent, agreement and accepted finding remain distinct. |
| [#188](https://github.com/edithatogo/rcagent/issues/188) | Lookback / clusters / organisational learning | Native `flowchart`, `timeline`, `xychart-beta`, `sankey-beta`, `block-beta` for suitable supplied aggregates | Cross-case authority, duplicates, denominators and causal-cluster claims are not established by layout. |
| [#189](https://github.com/edithatogo/rcagent/issues/189) | Provenance / privacy / assurance | Cross-cutting source, SVG and rendering checks; no new keyword | PR #191 / #201 asset assurance and canonical privacy/admission controls remain separate. |
| [#190](https://github.com/edithatogo/rcagent/issues/190) | Decision-time / model assistance | Native `flowchart`, `timeline`, `sequenceDiagram`, `stateDiagram-v2`, justified `xychart-beta` views | Track 12/13/17 retain model qualification, calibration, availability and authority; abstention remains explicit. |

[AcciMap #139](https://github.com/edithatogo/rcagent/issues/139) consumes extension `accimap-beta`. Canonical analysis remains owned by Track 15 / PR #141; the registered drawing type is not a competing canonical AcciMap implementation.

## Native parser receipts

The exact headers below passed the installed 12.4.0 parser. In particular, `xychart-beta` is the tested spelling for the catalogue's informal “xyChart”, and `block-beta` is the tested block header. This audit makes no untested alias or older-version claim.

| Source header | Returned diagramType |
| --- | --- |
| `flowchart TD` | `flowchart-v2` |
| `mindmap` | `mindmap` |
| `ishikawa-beta` | `ishikawa` |
| `timeline` | `timeline` |
| `gantt` | `gantt` |
| `sequenceDiagram` | `sequence` |
| `stateDiagram-v2` | `stateDiagram` |
| `block-beta` | `block` |
| `journey` | `journey` |
| `sankey-beta` | `sankey` |
| `quadrantChart` | `quadrantChart` |
| `xychart-beta` | `xychart` |
| `requirementDiagram` | `requirement` |
| `kanban` | `kanban` |
| `cynefin-beta` | `cynefin` |
| `eventmodeling` | `eventmodeling` |
| `swimlane-beta LR` | `swimlane` |

## Four native capabilities requiring no new extension

All links below pin the release commit rather than a moving documentation branch.

| Capability | Official source evidence | Consumer limitation |
| --- | --- | --- |
| Ishikawa | [Syntax](https://github.com/mermaid-js/mermaid/blob/9f93a44a36e46a36b1379f9de72fb1ee5684ee3f/packages/mermaid/src/docs/syntax/ishikawa.md), documented from 11.12.3; blob `3da62bfb74ef31fd8be96e1cbfb92570c95eb480` | Indentation supplies the problem/category/factor hierarchy. Candidate factors must retain their uncertain status. |
| Event Modeling | [Syntax](https://github.com/mermaid-js/mermaid/blob/9f93a44a36e46a36b1379f9de72fb1ee5684ee3f/packages/mermaid/src/docs/syntax/eventmodeling.md), from 11.15.0; blob `0edc18110d8c1ed1fde098fbabd2d2a97f3e62d5` | `tf` frames infer relations. Use `rf` and explicit `->>` references where inference would invent a link. Frame numbers must be unique. |
| Swimlane | [Syntax](https://github.com/mermaid-js/mermaid/blob/9f93a44a36e46a36b1379f9de72fb1ee5684ee3f/packages/mermaid/src/docs/syntax/swimlanes.md), from 11.16.0; blob `ef0ac04cdef7ea403104cfadf74225782e7e71d2` | Top-level subgraphs become lanes. Duplicate node membership stays in the first lane; nested subgraphs are ordinary boxes. Theme/look defaults changed in 12.0.0 and must be pinned for visual receipts. |
| Cynefin | [Syntax](https://github.com/mermaid-js/mermaid/blob/9f93a44a36e46a36b1379f9de72fb1ee5684ee3f/packages/mermaid/src/docs/syntax/cynefin.md), from 11.16.0; blob `7f7f3c1c56dc276504a1e3e8952d524c22d92e99` | Confusion displays three items and an overflow count; long quadrant lists can overflow. Self-transitions are ignored. A nonzero application-level `cynefin.seed` is required for reproducible boundary geometry. |

## Restored native fixtures

The four new files contain the same synthetic examples used in the prior parser run, with normal final newlines. They are candidates for renewed CI and browser qualification:

- [Ishikawa](../examples/native/ishikawa.mmd): one synthetic incident, a work-conditions category and one candidate factor.
- [Event Modeling](../examples/native/eventmodeling.mmd): explicit reset frames, with only a declared `02 -> 03` information relationship. Frame 02 does not infer a relation from frame 01.
- [Swimlane](../examples/native/swimlane.mmd): two named responsibility lanes with one explicitly labelled handoff.
- [Cynefin](../examples/native/cynefin.mmd): one supplied complex-domain question and one unresolved item.

For native execution, initialize Mermaid with the pinned application configuration, call `await mermaid.parse(source)` and check the expected native type, then call `await mermaid.render(id, source)` in a real DOM. Keep the exact source, version, configuration and SVG together with the receipt. No replacement parser or renderer is needed.

Canonical-record-to-source conversion remains separate: identities, typed relations, missingness, contradictory evidence, record/availability times and viewpoint must survive it. This audit does not close every clinical integration leaf or assert a current release/merge.
