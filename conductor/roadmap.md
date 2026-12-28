# Safety Systems Workbench Roadmap

## Portfolio

- **GitHub roadmap:** [#1](https://github.com/edithatogo/rcagent/issues/1)
- **Workstream A:** [#2 Foundation and Governance](https://github.com/edithatogo/rcagent/issues/2)
- **Workstream B:** [#3 Data, Models and Evaluation](https://github.com/edithatogo/rcagent/issues/3)
- **Workstream C:** [#4 Product, Interfaces and Distribution](https://github.com/edithatogo/rcagent/issues/4)
- **Execution model:** one integration lane plus at most two independent implementation lanes
- **Autonomy:** [continuous across tasks, phases, review, rework, and tracks](./autonomy.md); owner decisions use the contract in [workflow.md](./workflow.md)
- **Machine contract:** [autonomy.json](./autonomy.json)
- **Integration policy:** [integrate, configure, profile, extend, or contribute before building](./integration-strategy.md)
- **Capability policy:** keep the portable core minimal and make advanced
  capabilities independently installable through
  [governed profiles](./capability-profiles.md), idempotent scripts, and an
  agent-assisted runtime setup path that invokes the same scripts
- **System/dependency map:** [integration-map.json](./integration-map.json)

GitHub uses native nested subissues for portfolio ownership and native issue dependencies for hard-start blockers. Conductor distinguishes those hard blockers from later phase dependencies so useful foundation work can begin without over-serialising the programme.

## Remaining-track completion plan — 20 December 2026

The [completion plan and separate Ponytail prompts](./reconciliation/20261220-remaining-track-plan.md)
coordinate remaining work in Tracks 12–20, with an optional legacy evaluation
reconciliation within Tracks 05/12/20. They identify per-track work packages,
shared artefact dependencies and evidence needed for closure. The existing
integrator retains receiving and merge ownership; at most two non-overlapping
implementation lanes may be active, including incumbent agents. This is a
planning handoff, not evidence that any additional track has completed.

## Current portfolio reconciliation — 2 December 2026

[The current receipt](./reconciliation/20261202-document-timeline.md) supersedes
pending-registration observations below. Tracks 15–18 and R01 are received in
their bounded scopes; #225 supplies the timeline baseline and study. New
[Track 19](./tracks/document-evidence_20261202/index.md), #226, owns document
mapping/qualification; [Track 20](./tracks/timeline-comparison_20261202/index.md),
#227, owns comparison delivery under Tracks 12/13. The two first synthetic seams
were received through PR #228 after required hosted checks; their empirical
phases can proceed independently where their inputs are admitted. Actual
data/model/device qualification remains open.

The [execution follow-up](./reconciliation/20261202-execution-followup.md) received
through PR #235: actual rules/control timelines, native extraction on two invented
pages, and one pinned Docling 500M CPU feasibility attempt. DE03 and TC04 remain
partial; this does not complete dataset, device or model qualification.

## Historical portfolio reconciliation — 30 November 2026

The [complete issue map](./reconciliation/20261130-issues.md) reconciles the open
issue set with current master, incumbent PRs and accepted receipts. Its
[machine-readable snapshot](./reconciliation/20261130-issues.json) records
observed state separately from planned work and native GitHub hierarchy.

| Track | Issue | Current state |
|---|---|---|
| 15 AcciMap, number reserved | #139 | Existing PR #141 contains the track; do not duplicate it before receipt |
| 16 Queensland HEAPS | #140 | H4 received; H5 in #154 and H6 conditional |
| 17 Decision models | #207 | DM01 received; DM02 in #153; no model qualification |
| 18 Investigation representations | #162 | Catalogue with 28 leaves; reuse #191/#192/#201 and specialist owners |

Sequence the first new production increment as Track 13 R01 canonical renderer
admission. Preserve all active repair lanes, particularly #200 OpenGrep. Follow
with dependency-ready existing qualification work and bounded catalogue leaves.
This is an execution order, not a claim that all earlier stages passed.

## Continuous Portfolio Execution

An instruction to implement, proceed, continue, resume, or finish is standing
authorisation for all reversible work inside the approved roadmap. The runner
does not stop at phase or track boundaries. It verifies, reviews, applies
bounded rework, synchronizes evidence-backed documentation, reconciles state,
selects the next ready track, and continues.

Only the affected lane pauses for an owner decision or external wait. Its WIP
slot is released and independent work continues. The portfolio stops only
when all authorised work is complete, every remaining path needs owner input
or unavailable external action, a safety circuit breaker trips, or the owner
changes the objective.

## Integration-First Portfolio Rule

The workbench fills demonstrated gaps around existing systems; it does not
replace them by default.

| Capability | Existing system remains authoritative | Project-owned gap |
|---|---|---|
| Incident notification and required incident record | ims+ or another approved incident system | Bounded ingest/export, evidence analysis, provenance, and reconciliation |
| Enterprise records, content, identity, and collaboration | Approved organisational platforms | Local privacy-preserving processing and thin connectors |
| Adaptive and predictable workflow | Existing workflow platform; CMMN/BPMN/DMN standards | Safety-specific profiles, validation, and interoperability |
| Clinical exchange | Source clinical system and supported HL7 FHIR profile | Investigation mapping and evidence boundaries |
| Provenance and packaging | W3C PROV and evaluated packaging standards | Healthcare investigation semantics and safety constraints |
| Evaluation | Inspect AI as primary candidate plus specialist adapters | Clinical cases, rubrics, privacy and safety hard gates |
| Retrieval | Existing lexical, vector, and orchestration frameworks | Authority, rights, compartments, citations, drift, and abstention |
| Model inference and training | Maintained runtimes and training frameworks | Device profiles, routing, benchmarks, governance, and domain adapters |
| User surface and reporting | Existing enterprise surfaces and maintained document tools | Only demonstrated privacy, analysis, and evidence-review gaps |

Every track starts with a fit-gap phase. New project capability requires
evidence that configuration, standards mapping, a dependency, an adapter, and
an upstream contribution are inadequate. Generic gaps should be addressed
upstream; local shims must be temporary and replaceable.

## Dependency Graph

```mermaid
flowchart TD
    T00["00 Living Agent Skills conformance<br/>#5"] --> T01["01 Foundation and solo-dev harness<br/>#6"]
    T01 --> T02["02 Evidence workflow core<br/>#7"]
    T01 --> T03["03 Privacy, security and assurance<br/>#8"]
    T01 --> T04["04 NSW Health jurisdiction pack<br/>#9"]
    T02 --> T05["05 Benchmark and evaluation harness<br/>#10"]
    T03 --> T05
    T02 --> T06["06 Multimodal capability fabric<br/>#11"]
    T03 --> T06
    T02 --> T07["07 Retrieval and knowledge system<br/>#12"]
    T03 --> T07
    T04 --> T07
    T05 --> T08["08 Local runtime and model lab<br/>#13"]
    T06 --> T08
    T02 --> T09["09 Interfaces, templates and action loop<br/>#14"]
    T03 --> T09
    T04 --> T09
    T05 --> T10["10 Domain adaptation and fine-tuning<br/>#15"]
    T06 --> T10
    T07 --> T10
    T08 --> T10
    T00 --> T11["11 Distribution, registries and plugins<br/>#16"]
```

Later phase gates not drawn as hard-start arrows:

- Track 04 integrates against the Track 02 evidence and Track 03 privacy contracts.
- Track 05 consumes jurisdiction scenarios from Track 04.
- Track 06 consumes benchmark contracts from Track 05.
- Track 07 earns vector, hybrid, and reranking stages through Tracks 05 and 06.
- Track 08 consumes retrieval scenarios from Track 07.
- Track 09 consumes multimodal and retrieval capabilities from Tracks 06 and 07.
- Track 10 also consumes applicable Track 03 and Track 04 governance.
- Track 11 packaged portable skills after Track 00 and reconciled Tracks 01, 03, 05, and 09 before its supported release; directory submission remains a separate external action.

## Track Portfolio

| Track | GitHub | Workstream | Hard start blockers | Primary outcome |
|---|---:|---|---|---|
| [00 Agent Skills living conformance](./archive/agent-skills-living-conformance_20260731/index.md) | [#5](https://github.com/edithatogo/rcagent/issues/5) | A | None | Archived portable core and contract tooling; bounded Codex and AGY observations pass, with unavailable clients explicitly unverified |
| [01 Safety systems foundation](./archive/safety-systems-foundation_20260731/index.md) | [#6](https://github.com/edithatogo/rcagent/issues/6) | A | None; 00 gates licence/release-dependent phases | Product architecture, maximal harness, context system, and autonomous queue |
| [02 Evidence workflow core](./archive/evidence-workflow-core_20260731/index.md) | [#7](https://github.com/edithatogo/rcagent/issues/7) | A | 01 | Canonical evidence, claim, workflow, provenance, audit, and interchange contracts |
| [03 Privacy, security and assurance](./archive/privacy-security-assurance_20260731/index.md) | [#8](https://github.com/edithatogo/rcagent/issues/8) | A | 01 | Remote, hybrid, local, and air-gapped safeguards and assurance |
| [04 NSW Health jurisdiction pack](./archive/nsw-health-jurisdiction-pack_20260731/index.md) | [#9](https://github.com/edithatogo/rcagent/issues/9) | A | 01 | Authoritative policy registry, workflow mapping, templates, and drift |
| [05 Benchmark and evaluation harness](./archive/benchmark-evaluation-harness_20260731/index.md) | [#10](https://github.com/edithatogo/rcagent/issues/10) | B | 02, 03 | Benchmark-first quality, safety, privacy, retrieval, and device assurance |
| [06 Multimodal capability fabric](./archive/multimodal-capability-fabric_20260731/index.md) | [#11](https://github.com/edithatogo/rcagent/issues/11) | B | 02, 03 | Completed contract fabric; unsupported runtime combinations remain disabled |
| [07 Retrieval and knowledge system](./archive/retrieval-knowledge-system_20260731/index.md) | [#12](https://github.com/edithatogo/rcagent/issues/12) | B | 02, 03, 04 | Archived deterministic lexical retrieval; vector, hybrid, reranking and external-provider profiles explicitly unsupported |
| [08 Local runtime and model lab](./archive/local-runtime-model-lab_20260731/index.md) | [#13](https://github.com/edithatogo/rcagent/issues/13) | B | 05, 06 | Archived negative-result runtime/model readiness contract; no supported tuple |
| [09 Interfaces, templates and action loop](./archive/interfaces-templates-action-loop_20260731/index.md) | [#14](https://github.com/edithatogo/rcagent/issues/14) | C | 02, 03, 04 | Archived generated-synthetic contract surface; operational gates retained |
| [10 Domain adaptation and fine-tuning](./archive/domain-adaptation-finetuning_20260731/index.md) | [#15](https://github.com/edithatogo/rcagent/issues/15) | B | 05, 06, 07, 08 | Archived negative adaptation disposition; no model, data, training, artefact, or release |
| [11 Distribution, registries and plugins](./archive/distribution-registries-plugins_20260731/index.md) | [#16](https://github.com/edithatogo/rcagent/issues/16) | C | 00 | Archived after hosted integration; supported v0.1.1 release and unsubmitted Claude/OpenAI packets |
| [12 Cognitive autopsy](./tracks/cognitive-autopsy_20261107/index.md) | [#116](https://github.com/edithatogo/rcagent/issues/116) | B | None for planning/synthetic work | Canonical component studies, HDC evaluation and conditional adaptation; no qualified model yet |
| [13 Frontier assurance](./tracks/frontier-assurance_20261113/index.md) | [#125](https://github.com/edithatogo/rcagent/issues/125) | A | None for repairs and planning | Strict engineering, repaired evidence/export/template boundaries, D0–D8 capability demonstrations and comparisons |
| [14 Death reviews](./tracks/death-review_20261113/index.md) | [#126](https://github.com/edithatogo/rcagent/issues/126) | B | None for public-source/synthetic work | NSW/Queensland mortality-learning profile; clinical/model qualification remains prospective |
| [15 AcciMap](./tracks/accimap-workflow_20261116/index.md) | [#139](https://github.com/edithatogo/rcagent/issues/139) | C | Consumed evidence contracts | Received bounded workflow; later profile and clinical qualification open |
| [16 Queensland HEAPS](./tracks/qld-heaps-review_20261116/index.md) | [#140](https://github.com/edithatogo/rcagent/issues/140) | C | Consumed evidence contracts | H4/H5 received; H6 local instruments and practice evaluation conditional |
| [17 Decision models](./tracks/decision-models_20261116/index.md) | [#207](https://github.com/edithatogo/rcagent/issues/207) | B | Consumed companion contracts | Isolated DM02 received; shared production mapping and models open |
| [18 Investigation representations](./tracks/investigation-representations_20261130/index.md) | [#162](https://github.com/edithatogo/rcagent/issues/162) | C | Consumed method/evidence contracts | IR03–IR12 canonical views merged (PRs #299–#332); clinical/operational qualification open |
| [19 Document evidence](./tracks/document-evidence_20261202/index.md) | [#226](https://github.com/edithatogo/rcagent/issues/226) | B | None for the synthetic mapping seam | Source/page/text mappings and later document-model qualification |
| [20 Timeline comparison](./tracks/timeline-comparison_20261202/index.md) | [#227](https://github.com/edithatogo/rcagent/issues/227) | B | None for synthetic scoring; consumed artefacts gate empirical arms | Complete paired comparison accounting under the existing study |

Tracks 19/20 are delivery work packages under the existing scientific and assurance
programme. A text-only comparison does not wait for all document-model phases.

Tracks 12–14 share [one staged programme](./research/frontier-assurance/research-programme.md). Track 12 owns scientific components, Track 13 their assurance and demonstrations, and Track 14 the death-review application. Policy-source gaps pause only the affected rule; empirical and hardware gates do not prevent deterministic development. The first useful product is a source-linked chronology with uncertainty, followed by a decision-time evidence packet.

Cross-cutting repository hardening is coordinated by
[#18](https://github.com/edithatogo/rcagent/issues/18), with
[#17](https://github.com/edithatogo/rcagent/issues/17) incorporated into
Tracks 01 and 03. These issues refine existing acceptance criteria rather than
creating parallel tracks.

Track 00's [2026-09-01 final review](./archive/agent-skills-living-conformance_20260731/evidence/final-review-20260901.md)
records passing bounded Codex and AGY actual-client observations plus the full
integrated gate. Installer contracts and agent agreement still cannot certify
unobserved clients: OpenCode, Kilo, Cursor, Cline and Claude remain explicitly
unverified for actual execution. Existing downstream implementation and dated
release evidence remain retained; archival neither revokes their recorded
events nor expands compatibility or external-authority claims.

## Delivery Waves

These waves describe the recommended order, not a promise to keep every listed track active simultaneously.

## Clinical Governance Capability Architecture

The portfolio is nested around the
[clinical-governance system-of-systems map](./clinical-governance-architecture.md):

1. **Incident lifecycle:** submission, huddle, provisional risk and harm
   assessment, review path and team, evidence acquisition, chronology and
   problem lists, interviews and analysis, related-policy pathways, findings,
   literature-informed recommendations, actions, effectiveness and closure.
2. **Shared services:** evidence and provenance, policy authority, privacy and
   safety, literature and retrieval, SourceRight citation integrity, data
   analysis, multimodal processing, documents, diagrams, and evaluation.
3. **Specialist domains:** enterprise and clinical risk, lookback, cluster
   review, quality measures, individual clinician or worker review, Just
   Culture, cultural assessment, quality improvement and redesign,
   medicolegal/regulatory review, and proactive safety.
4. **Organisational learning:** governed federated access to incident history,
   prior serious-adverse-event reviews, findings, recommendations, action
   effectiveness, comparative benchmarking, operational data, and
   quality-and-safety measures.

Tracks 02, 04, 07, and 09 deliver the first end-to-end vertical slice. A
specialist capability becomes a separate track, skill, agent, workflow,
domain pack, or plugin only when the map's extraction criteria are evidenced;
otherwise it remains an integrated module using the shared contracts.

### Wave 0: Standards Gate

- Integration lane: Track 00
- Exit: living conformance, portable-core contract, adapters, validator/eval baseline, and upstream-drift receipt

### Wave 1: Product and Harness Foundation

- Integration lane: Track 01
- Exit: product boundary, architecture, dependency graph, existing-system inventory, fit-gap register, bounded context system, definitions of ready/done, command contracts, and decision governance

### Wave 2: Three Foundation Lanes

- Integration lane: Track 02 evidence and workflow contracts
- Independent lane: Track 03 privacy, security, and assurance
- Independent lane: Track 04 source registry and policy mapping
- Integration point: NSW workflow mappings bind to the evidence and privacy contracts

### Wave 3: Capability and Product Fan-Out

- Integration lane: Track 05 benchmark harness
- Independent lane: Track 06 multimodal adapters
- Independent lane: Track 09 user journeys and deterministic workflow templates
- Track 07 begins its lexical and corpus foundation when Tracks 02–04 pass
- Track 11 published the approved supported portable-skill release `v0.1.1` after exact-candidate admission

### Wave 4: Measured Intelligence

- Integration lane: Track 07 hybrid retrieval convergence
- Independent lane: Track 08 device and model lab
- Independent lane: Track 09 interface and action-loop integration
- Track 11 completed client packages and current not-submitted directory evidence

### Wave 5: Adaptation and Distribution Decisions

- Track 10 evaluates domain models and fine-tuning only if benchmark evidence identifies a justified gap
- Track 11 used the recorded owner decision for GitHub publication; any directory submission remains a separate external mutation
- Portfolio closeout verifies privacy modes, policy drift, device profiles, maintenance, and reproducibility

## Maximal Harness and Context Strategy

### 16 November refinement: product first, comparative evidence next

The [repository recommendation map](./tracks/frontier-assurance_20261113/recommendations-20261116.md)
and [machine-readable planning view](./tracks/frontier-assurance_20261113/execution-order-20261116.json)
recorded the then-current Tracks 12–14 sequence: finish the owned D0 increment,
repair the renderer admission follow-up, deliver D1 extraction → D2 uncertain
chronology → D3 decision-time evidence/concerns, qualify included components and
final output, compose selected D6 profiles, then run D7 comparisons and selected
D8 research. D6 preparation can start after D3; acceptance consumes only its
included qualified components, not every optional model, OCR or process study.

Source/rights, corpus splits, dependency fit-gap, death-review applicability and
the existing AcciMap #139 / HEAPS #140 owner work may prepare in bounded parallel
scopes. Maintain one shared integrator and at most two active implementation
lanes. No new top-level track or package counter is created by this refinement;
parallel-profile numbering and merge acceptance remain with the coordinator.

### Shared harness contract

Track 01 creates the shared delivery harness. Every later track must consume it rather than inventing a private workflow.

The target command surface is:

| Command contract | Purpose |
|---|---|
| `doctor` | Verify environment, device, dependencies, sources, models, network, privacy mode, and freshness |
| `context` | Assemble a bounded, source-linked context pack for one ready task |
| `queue` | Select the highest-value unblocked task under WIP and decision constraints |
| `validate` | Run skills, schemas, links, fixtures, contracts, privacy, safety, policy, and adapter checks |
| `eval` | Run reproducible deterministic and model-assisted benchmark suites |
| `receipts` | Record exact revisions, commands, environments, results, limitations, risks, and decisions |
| `reconcile` | Compare Conductor, Git, GitHub, CI, sources, benchmarks, releases, and external state |

Context is layered: repository navigation, product constraints, track scope, bounded task pack, exact sources and fixtures, then client-specific instructions only when needed. Freshness and provenance are mandatory; token volume is not a substitute for context quality.

## Model and Multimodal Strategy

1. Establish deterministic and generic-model baselines.
2. Add full-text retrieval before vectors.
3. Evaluate encoders, hybrid retrieval, and reranking separately.
4. Establish multimodal contracts and safety-disabled clinical interpretation.
5. Measure exact model revisions on explicit device profiles.
6. Prefer the smallest configuration that passes quality, privacy, safety, latency, memory, and maintenance gates.
7. Evaluate medical/domain models against generic baselines.
8. Fine-tune only after a readiness decision shows a material remaining gap.

Candidate names are hypotheses. Track 08 must verify availability, licence, revision, format, context, device fit, and actual performance at the time of evaluation.

## Horizon: Aggregate Quality and Safety Analytics

Post-Wave-5 analytical capabilities for portfolio consideration. None are
delivery dependencies today; each requires an owner decision gate before any
private, identifiable, or hosted data flows, and each stays deterministic and
no-model-download until Tracks 05–08 produce passing receipts.

| Candidate | Purpose | Primary tooling | Gate notes |
|---|---|---|---|
| FHIR-based quality exchange | Share AdverseEvent/Provenance records between systems | HL7 FHIR R5 (already an interchange option in `integration-strategy.md`) | Interchange only; never the internal investigation ontology |
| OMOP CDM mapping | Aggregate de-identified outcomes across sites for research queries | OHDSI OMOP CDM v5.x + common data model vocabulary | De-identification assurance from Track 03 first; mapping is one-way export |
| Process mining | Discover conformance/deviation between documented and actual care/investigation pathways | Python: pm4py; R alternatives: bupaR family (`pm4rs` naming unverified — treat as candidate name only) | Event logs derived only from evidence-ledger-backed datasets |
| Statistical process control | Detect drift in incident rates, recommendation closure times | Deterministic SPC chart libraries | Cheap, privacy-safe, likely first horizon item worth a spike |
| Incident-text NLP | Theme extraction across large incident corpora | Local encoders via Track 06/07 contracts | Human-reviewable output only; no autonomous classification of severity |

Sequence these behind the Delivery Waves above; propose concrete tracks only
after Wave 4 evidence exists, so they enter as measured extensions rather than
speculative subsystems.

## Registry and Marketplace Funnel

Track 11 uses a governed funnel:

1. **Canonical GitHub package:** versioned, self-contained portable skills with checksums, licences, provenance, compatibility, clean-install tests, rollback, and no public release without approval.
2. **Agent Skills discovery:** track the official standard and examples; assess GitHub installation, skills.sh or current equivalents, and community catalogues without assuming an official universal registry.
3. **Claude Code:** test a self-hosted GitHub marketplace and plugin, then prepare an optional official marketplace submission.
4. **Codex and OpenAI:** test the current plugin manifest, `agents/openai.yaml`, and any justified app or MCP declarations, then prepare an optional universal plugin-directory submission.
5. **Other clients:** use the same adapter, compatibility, privacy, maintenance, deprecation, and rollback profile.

The supported GitHub release is `v0.1.1`. OpenAI and Claude directory submission, screening, approval, and directory publication were not performed; packaging readiness does not imply those states.

## Portfolio Decision Gates

Owner decisions are required for:

- clinical, legal, policy, privilege, regulatory, employment, or records interpretation;
- real private data, new network egress, credentials, paid compute, or external services;
- licences, restricted templates, model/data distribution, and support commitments;
- residual privacy, security, cultural-safety, or clinical-safety risk;
- public releases, registry or marketplace submissions, and publisher verification; and
- destructive migration or irreversible product and architecture choices.

All other reversible work inside an approved track proceeds autonomously when
its evidence gates pass. A decision request presents a recommended option
first, its rationale and evidence, viable alternatives, trade-offs,
reversibility, safe default, paused scope, continuing work, and dependency or
schedule impact.

## Track 12: Cognitive autopsy research

[Track 12](./tracks/cognitive-autopsy_20261107/index.md), [issue #116](https://github.com/edithatogo/rcagent/issues/116), is the next prospective component-evaluation programme. Planning is ready; execution consumes exact source, runtime and benchmark receipts rather than relying on archived-track checkboxes. [Delivery estimates and publication options](./research/cognitive-autopsy/programme.md) use coding-agent work packages, with human observations only where the intended scientific claim requires them.
