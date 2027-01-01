# Track 18: Investigation methods and evidence representations

**State:** bounded inventory, synthetic visuals and optional Mermaid drawing code
received; canonical method/view integration and operational qualification remain open.
**Catalogue:** [#162](https://github.com/edithatogo/rcagent/issues/162).
**Workstream:** Product, Interfaces and Distribution [#4](https://github.com/edithatogo/rcagent/issues/4).

This programme gives issues #163–190 one delivery plan. It composes existing
evidence, interface and specialist contracts; each issue remains a bounded leaf,
not a competing implementation track. Tracks 15 (AcciMap), 16 (HEAPS) and 17
(decision models) retain their specialist ownership. Historical accepted tracks
and their receipts are not reopened by this registration.

- [Specification and issue ownership](./spec.md)
- [Sequential delivery plan](./plan.md)
- [Metadata and applicability dependencies](./metadata.json)
- [Bounded execution context](./context-pack.md)
- [Existing-system fit and remaining gaps](./fit-gap.md)
- [Planning evidence ledger](./evidence.jsonl)
- [Executable Mermaid implementation increment](./native-mermaid-implementation.md)
- [Diagram code and qualification receipt](../../../packages/mermaid-investigation-diagrams/docs/qualification-results.md)
- [Published upstream refinements and current receiving — 31 December](./upstream-receiving-20261231.md)
- [BPMN successor membership refinement — 1 January](./bpmn-successor-refinement-20270101.md)
- [Creation skill and implementation-audit context](./skill-audit-context.md)
- [Skill integration and current audit evidence](./skill-integration-20261202.md)
- [Skill audit review rounds and findings](./skill-audit-review-20261202.json)
- [Additional diagram candidates and native/profile fit](./additional-diagrams-20261202.md)
- [Original Mermaid Conductor plan and submodule workspace](./mermaid-conductor-workspace-20261231.md)
- [Current Conductor shared tooling and receiving — 1 January](./mermaid-conductor-continuation-20270101.md)
- [Clinical and medical programme: pedigree first](./clinical-medical-programme-20261231.md)
- [Clinical programme state and next milestone](./clinical-medical-programme.json)
- [Clinical foundation verification and review receipt](./clinical-medical-receipt-20261231.md)
- [Original native pedigree plugin qualification and receiving](./pedigree-plugin-20261231.md)
- [Pedigree 0.3 completion, expanded contracts and current qualification](./pedigree-expansion-20270101.md)

## Original Conductor workspace

The pinned Mermaid monorepo source `fbf5bb7e94403a41544007d426d05703c801f4db` qualifies **36 of 39 installed-profile tasks** in the original 42-task plan. The four requested implementation tasks (T02-09, T02-10, T02-11 and T03-09) and their grammar/rendering qualification tasks (T02-12 and T03-10) pass. The [source-bound hosted evidence](./mermaid-conductor-hosted-20270101/53169959784/README.md) records 163 harness tests with actual Chromium, 294 Carepath tests, 82 Python tests and 9 Node provenance tests, plus successful build/types, lint and upstream units. Production grammar and rendering are qualified within the documented manual Carepath scope. Provider invocation and provider-driven production-diagram acceptance remain false: T04-07–09 remain open, and T04-10–12 apply only to the overlay.

The [production checkpoint](./mermaid-conductor-production-20270101.md) records the current instruction and exact evidence. Fresh local installation and current-head hosted receiving remain pending. Earlier workspace checkpoints and the separate BPMN, pedigree and provider lanes are preserved.

## Clinical expansion — 31 December 2026

The owner prioritised **CM01 pedigree** and authorised the medical plan, engineering
skill/harness refinement and expansion of existing catalogue #162.
[PR #355](https://github.com/edithatogo/rcagent/pull/355) received the documented
pedigree subset at `f23e79cf4125299d46cc20ca82b006f78dcf1f0c`, with optional `pedigree-beta` registration
through native Mermaid 13.0.0, production grammar, original symbols/layout,
CLI and accessible reading output. The [plugin receipt](./pedigree-plugin-20261231.md)
records 171 hosted Node tests, 48 browser cases, ten native SVG renders and the
verified source/runtime/receiving identities. The source baseline combines NSGC
2008, 2022 and its 2025 correction; full nomenclature conformance and clinical
qualification remain unestablished. This 0.2 checkpoint is historical.

The [1 January completion](./pedigree-expansion-20270101.md) receives CM01.5
through [PR #371](https://github.com/edithatogo/rcagent/pull/371) at
`98ae29d3aba2283d9e872581bedda91be09643d5`. Schema/package 0.3 adds the declared
advanced notation, bounded interchange and host admission interface; 345 hosted
Node tests, 135 browser cases and 24 SVG renders pass on the exact source.

CM02 cohort flows reuse native flowchart; CM03 clinical-course work first proves
the Gantt/timeline gap while preserving D2/D3 semantics. Coronary arteries, AHA
LV polar maps, body regions and cortical homunculus remain separate anatomy
feasibility/exploration leaves. Their additional diagram keywords remain
unimplemented; the received pedigree keyword belongs to its optional plugin.
The [programme](./clinical-medical-programme-20261231.md) defines all eleven
medical candidates, standards, supported boundaries and acceptance gates.

## Current receiving lanes

All canonical Track 18 representation leaves (`IR03`–`IR12`, issues `#163`–`#190`)
are now implemented and merged on `master` within generated-synthetic software scope:
- `IR03` (`#163`, `#185`): [PR #299](https://github.com/edithatogo/rcagent/pull/299) (`45cdab2`)
- `IR04` (`#164`): [PR #305](https://github.com/edithatogo/rcagent/pull/305) (`8cc90f0`)
- `IR05` (`#165`–`#167`, `#172`, `#173`): [PR #312](https://github.com/edithatogo/rcagent/pull/312) (`5ae48ed`)
- `IR06` (`#168`, `#169`): [PR #318](https://github.com/edithatogo/rcagent/pull/318) via `#312`
- `IR07` (`#171`): [PR #319](https://github.com/edithatogo/rcagent/pull/319) via `#312`
- `IR08` (`#174`, `#175` STAMP/FTA): [PR #320](https://github.com/edithatogo/rcagent/pull/320) via `#312`
- `IR08` (`#176`, `#177`, `#179` ETA/CLD/FRAM), `IR09` (`#170`, `#178` FMEA/XmR),
  `IR10` (`#180`–`#182`, `#184` DST/EventModel/BPMN/Cynefin),
  `IR11` (`#186`–`#188`), and `IR12` (`#190`):
  [PR #332](https://github.com/edithatogo/rcagent/pull/332) (`1d5ae96`), with
  all 39 canonical fixtures qualified via Playwright (`canonical-views.spec.mjs`
  and `remaining-canonical.spec.mjs`).
- Browser qualification log separation and native label/overlap repairs:
  [PR #328](https://github.com/edithatogo/rcagent/pull/328) (`a500f3c`).

Earlier receiving records remain preserved: inventory [PR #192](https://github.com/edithatogo/rcagent/pull/192),
visual-assurance [PR #191](https://github.com/edithatogo/rcagent/pull/191),
independent evidence [PR #201](https://github.com/edithatogo/rcagent/pull/201),
Track 13 R01 [PR #208](https://github.com/edithatogo/rcagent/pull/208), and
the standalone fourteen-PR Mermaid extension stack [PR #211](https://github.com/edithatogo/rcagent/pull/211)
(`b941289b0e9f291f16676f1cae2754565a513f6c`). Clinical/operational qualification,
dense-label legibility holds (native Ishikawa/FTA) and upstream Mermaid acceptance
remain separate open gates. See the
[receiving record](./mermaid-receiving-20261201.md) and
[timeline study](../../research/cognitive-autopsy/timeline-study.md).

Continue automatically through ready leaves and bounded rework; do not ask for
routine approval. The recommendation is to receive existing work before adding
a thin source-only action projection. The safe default is an inspectable
synthetic record with unresolved evidence and unsupported representations
visible. Clinical decisions, private records, model execution and releases are
outside this planning increment.

