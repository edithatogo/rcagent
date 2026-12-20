# Remaining-track completion plan and Ponytail prompts

## Purpose and evidence boundary

This records the owner's requested separate completion prompts for rcagent and
the subsequent instruction to save that plan in the repository. It is an
implementation handoff plan, dated **20 December 2026 (Australia/Brisbane)**.
Saving this document does not dispatch workers or execute studies.

The source baseline is [master at d67809c75f63098746b282b7cbc45c784ffc74ee](https://github.com/edithatogo/rcagent/commit/d67809c75f63098746b282b7cbc45c784ffc74ee).
The [track registry](../tracks.md), [roadmap](../roadmap.md), individual track
specifications, plans and metadata remain the canonical scope/task records.
At this checkpoint, numbered Tracks 00–11 are archived/completed within their
recorded limits, and all nine metadata records for Tracks 12–20 say
`in_progress`. This plan does not imply all tasks have started, qualify any
model or convert a partial package into a completed one.

The registry's older not-started markers for Tracks 12 and 14 are reconciled
to their existing `in_progress` metadata in this documentation update. Existing
accepted receipts and negative results are retained. Refresh source and PR
state before executing a prompt; dated observations are not live authority.

## Common execution contract

Every prompt below incorporates these instructions:

1. **Use $ponytail full.** Read `AGENTS.md`, the Conductor index, the selected
   track's specification, plan, metadata, dependencies and bounded context pack,
   plus [product guidelines](../product-guidelines.md),
   [workflow](../workflow.md) and [CONSTRAINTS.md](../../CONSTRAINTS.md).
   Read current issues, PRs and acceptance receipts before changing files.
   Use existing code, native capabilities and maintained dependencies first;
   add only the demonstrated missing implementation.
2. **Implementation ownership is separate from integration.** The owner has
   assigned merging and integration to other agents. Use an isolated branch,
   record the base and owned files, inspect incumbent work, and deliver a
   reviewable PR/handoff. Do not merge, perform shared integration, change an
   incumbent study's receiving authorisation, prune another branch, archive a
   track or release an artefact. Continue ready work within the assigned track;
   record cross-track requests for their owners.
3. **Respect the existing work-in-progress limit.** The repository allows at
   most two independent implementation lanes and one existing integration lane.
   These nine prompts are a queue of scopes, not permission to launch nine
   simultaneous implementations or appoint another integrator. Account for
   already active lanes. Shared schema, workflow and generated-file changes
   require the existing owning lane; independent documentation/review may
   proceed without duplicating implementation.
4. **Gate the consuming phase, not every upstream track.** Honour recorded
   hard dependencies and phase dependencies. Start independent synthetic,
   source-mapping or deterministic work where ready. For each consumed
   artefact, record its exact revision, contract and acceptance evidence;
   do not wait for an entire upstream programme when the required component
   is already accepted.
5. **Preserve authority and resources.** Reuse existing exact-scope approvals.
   No new spend, accounts, credentials, permissions, paid runners, external
   messages, data publication or releases. Research execution from these
   prompts uses only authorised resources and free public runners, with
   admitted synthetic/public inputs; private clinical data must not enter
   those runners or public logs. An already authorised private-data study
   retains its own approved environment and gate; this document does not
   admit or move its data. Local model-free engineering checks are permitted.
   The named Mammoth/Elephant/Nemotron trials remain free-public-only with no
   local or paid fallback. An existing frozen protocol's stricter resource
   and attempt limits always apply.
6. **Preserve research integrity.** Admit exact dataset/model/runtime versions,
   provenance, rights, licences and split/group boundaries before execution.
   Freeze protocols and references prospectively. Retain all planned,
   attempted, failed, invalid, withheld and unattempted slots and every
   negative result. Do not silently retry, reprepare a consumed study, tune
   against evaluation labels or substitute a new runtime for a frozen one.
   A bounded new comparison must answer an unresolved question and have
   its own admitted protocol; it cannot erase an earlier failure.
7. **Keep evidence and interpretation distinct.** Maintain source-linked
   assertions, uncertainty, competing accounts, supported/contradicted/
   insufficient evidence, decision-time availability, source withdrawal and
   provenance. Separate implementation, synthetic checks, actual model/device
   execution, held-out science and clinical/operational qualification.
   No clinical, legal, policy, cultural or organisational authority is
   conferred by an agent vote or a green test.
8. **Validate and review proportionately.** Use meaningful checks for the
   changed boundaries and the full applicable gates in `CONSTRAINTS.md`;
   preserve strict typing and existing quality thresholds. Do not add
   implementation-mirroring tests for documentation-only changes. Use the
   [standing three-role agent panel](../decisions/20260830-001-legacy-agent-review.md)
   for acceptance, evidence integrity and safety/privacy. Record exact
   inputs, instructions, findings, disagreement, abstention and disposition;
   disclose unavailable model revisions and correlated-agent limitations.
   Agent review cannot attest to an unobserved run or replace required
   practice observations.
9. **Finish the handoff accurately.** Update the owning plan, metadata and
   context using direct evidence. Provide the revision, changed files,
   validation commands/results, source/model/data identities, preserved
   failures, remaining blockers and rollback path. Report source readiness,
   hosted checks and empirical acceptance separately. Leave unresolved
   gates open and complete all other independent ready work without
   repeatedly asking for the same permission.

## Track and package map

| Track | Canonical scope | Issue | Remaining focus | Separate prompt |
|---|---|---|---|---|
| 12 Cognitive autopsy | [cognitive-autopsy_20261107](../tracks/cognitive-autopsy_20261107/index.md) | [#116](https://github.com/edithatogo/rcagent/issues/116) | CAW09, CAW11–CAW22 and conditional CAW23, optional CAW24 and CAW25 reporting; reconcile CAW01–CAW10 first | [Prompt](#track-12-cognitive-autopsy) |
| 13 Frontier assurance | [frontier-assurance_20261113](../tracks/frontier-assurance_20261113/index.md) | [#125](https://github.com/edithatogo/rcagent/issues/125) | Checkpoint B; empirical D4/D5; FAW13–FAW24 / D6–D8 | [Prompt](#track-13-frontier-assurance) |
| 14 Death reviews | [death-review_20261113](../tracks/death-review_20261113/index.md) | [#126](https://github.com/edithatogo/rcagent/issues/126) | DR-01–DR-23; preserve governed authority and observation gates | [Prompt](#track-14-death-reviews) |
| 15 AcciMap | [accimap-workflow_20261116](../tracks/accimap-workflow_20261116/index.md) | [#139](https://github.com/edithatogo/rcagent/issues/139) | AM04/AM06 qualification and downstream use; AM05 receiving belongs to the integrator | [Prompt](#track-15-accimap) |
| 16 Queensland HEAPS | [qld-heaps-review_20261116](../tracks/qld-heaps-review_20261116/index.md) | [#140](https://github.com/edithatogo/rcagent/issues/140) | H5 evidence reconciliation; H6 local instruments and practice evaluation | [Prompt](#track-16-queensland-heaps) |
| 17 Decision models | [decision-models_20261116](../tracks/decision-models_20261116/index.md) | [#207](https://github.com/edithatogo/rcagent/issues/207) | DM02 reconciliation; DM03–DM11, with optional scopes conditional | [Prompt](#track-17-decision-models) |
| 18 Investigation representations | [investigation-representations_20261130](../tracks/investigation-representations_20261130/index.md) | [#162](https://github.com/edithatogo/rcagent/issues/162) | IR03–IR12; associated issues #163–190 | [Prompt](#track-18-investigation-representations) |
| 19 Document evidence | [document-evidence_20261202](../tracks/document-evidence_20261202/index.md) | [#226](https://github.com/edithatogo/rcagent/issues/226) | DE03–DE06; DE05 only for measured residual deficiencies | [Prompt](#track-19-document-evidence) |
| 20 Timeline comparison | [timeline-comparison_20261202](../tracks/timeline-comparison_20261202/index.md) | [#227](https://github.com/edithatogo/rcagent/issues/227) | TC03–TC06; preserve consumed experiments and frozen receiving work | [Prompt](#track-20-timeline-comparison) |

The package ranges are an implementation checklist to reconcile, not a claim
that every listed package is wholly unstarted or unconditional. Existing
specification acceptance criteria take precedence over this summary.

## Existing work to consume

At this documentation checkpoint, these implementation PRs remain open.
Their exact receiving state must be refreshed by the assigned owners:

| PR | Observed head | Boundary |
|---|---|---|
| [#289](https://github.com/edithatogo/rcagent/pull/289) | `9fa08e1d630ca2c4b2ac3aabd482d07c02ec1a02` | Draft frozen 28-slot structured-decoding receiving/execution path; preserve its single standard free public CPU execution and exact authorisation transition |
| [#290](https://github.com/edithatogo/rcagent/pull/290) | `5cf637410cb8d9472d7f4075f3686ca180e93ed6` | Concern tracing and declared response links; material omission/adequacy scoring remains distinct |
| [#291](https://github.com/edithatogo/rcagent/pull/291) | `083a7b0e5df88a1dd81c5fecd00c245f72770f41` | Model-free controlled outcome/availability preparation; no model experiment or causal finding implied |

These are dependency handoffs, not invitations to modify their authorisation
or integration lanes. Previously consumed experiments and historical receipts
remain immutable evidence.

## Sequencing and shared ownership

Choose at most two currently ready, non-overlapping implementation scopes,
accounting for incumbent agents. The following are **artefact/phase**
relationships, not new hard-start dependencies:

| Producer or owner | Consuming work | Handoff required |
|---|---|---|
| Track 19 | Tracks 20, 12 and 13 | Admitted text, page/coordinate/source mappings and paired ingestion-error receipts |
| Track 17 | Tracks 12 and 13 | Shared decision/model interfaces, policy-gate parity and actual admitted runtime receipts |
| Track 12 | Tracks 13 and 20 | Scientific protocol, labels, compartments, scoring and complete attempt accounting |
| Track 20 | Tracks 12–16 as applicable | Qualified temporal contracts and measured comparison/error evidence |
| Track 13 | Tracks 14–16 and 18 as applicable | Current component acceptance and assurance boundaries |
| Track 18 | Track 15 and other representation consumers | Shared rendering/diagram contracts; method-specific qualification stays with its owner |
| Tracks 14 and 16 | Their governed application phases | Current jurisdiction/local instrument mappings, authority and actual practice observations |

Track 05's canonical harness, Track 09's action register and accepted D0–D3
components are reused throughout. No second benchmark, action system,
evidence core, diagram engine or integration coordinator is proposed.

## Copyable prompts

Each block is a separate assignment. Keep the common execution contract in
scope when copying one into another agent session.

### Track 12: Cognitive autopsy

```text
Use $ponytail full.

Repository: https://github.com/edithatogo/rcagent
Conductor track: cognitive-autopsy_20261107
GitHub issue: #116

Read and follow the common execution contract in conductor/reconciliation/20261220-remaining-track-plan.md. Apply $ponytail full throughout. Work only in this assigned scope; other agents own merging and integration.

Continue Track 12 towards scientific and engineering completion. Read the current specification, work packages, implementation plan, metadata, research protocols, receipts and open PRs before modifying anything.

Priorities:
1. Reconcile CAW01–CAW10 against actual accepted components. Complete CAW09 semantic support verification, distinguishing supported, contradicted and insufficient evidence. Evaluate appropriate neuro-symbolic approaches against deterministic, classical NLP and compact encoder baselines. Reuse the existing evidence, temporal and decision-model contracts.
2. Identify and admit relevant Hugging Face datasets, including NLI4CT, ProofWriter, FOLIO, BioScope, MedEinst and MEDEC. Verify exact repository identities, revisions, provenance, access, licences, tasks, splits and duplicate families. Candidate names do not establish admission. Distinguish formal reasoning benchmarks from clinical validation.
3. Complete CAW11–CAW13 controlled mutations, outcome-by-availability and equivalent risk-framing experiments. Preserve decision-time and retrospective compartments, complete attempt denominators, scoring rubrics and paired family structure. Inspect PR #291 before creating another condition-preparation implementation.
4. Complete CAW20–CAW22 concern and omission scoring, generator-plus-verifier evaluation, paired analysis and case-family-clustered uncertainty. Inspect PR #290 before duplicating concern tracing. A source-linked declared response does not prove adequacy or absence of omitted care.
5. Progress CAW14–CAW19 synthetic worlds, renderer round trips, source-to-trace mapping, upstream process-engine reuse, uncertain conformance and extraction-to-judgment propagation. Keep gold structure separate from generator inputs.
6. Progress optional CAW24 value-of-evidence work only where admitted inputs support it. Preserve the conditional nature of CAW23 adaptation and complete CAW25 reporting with negative and unsupported results.
7. Reconcile HDC case-text and annotation availability from source evidence. Preserve the existing ethics authority within its actual scope; synthetic fixtures and historical completeness claims do not substitute for admitted case data.

PR #289 owns the frozen 28-slot structured-decoding receiving/execution path. Its receiving agent owns the exact authorisation transition. Do not reprepare, rearm, rerun, change its protocol or launch a duplicate experiment from this prompt. Preserve prior negative runs and PRs #278–279/#288. Implement independent ready work and hand off consuming dependencies.

Deliver source, meaningful checks, exact data/model admission records, complete attempt accounting, agent-panel review, an evidence-backed package-state update and a scientific limitations report. A working adapter or synthetic result does not qualify a clinical model.

Continue all ready implementation, validation and review fixes within this track without routine approval pauses. Update its plan/metadata/context only from direct evidence. Publish a reviewable implementation branch/PR and handoff; do not merge, integrate, archive, release or take over another agent's work. If an external gate blocks a package, name the exact missing evidence and finish other independent ready work.
```

### Track 13: Frontier assurance

```text
Use $ponytail full.

Repository: https://github.com/edithatogo/rcagent
Conductor track: frontier-assurance_20261113
GitHub issue: #125

Read and follow the common execution contract in conductor/reconciliation/20261220-remaining-track-plan.md. Apply $ponytail full throughout. Work only in this assigned scope; other agents own merging and integration.

Complete the outstanding Frontier Assurance work, progressing from accepted D0–D3 capabilities and bounded D4–D5 implementations towards D6–D8. Read current capability contracts, acceptance receipts, open issues and active PRs. Reconcile actual implementation against the plan before adding anything.

Priorities:
1. Complete Checkpoint B: independent component examples, property and metamorphic checks, error accounting, precision, recall and useful abstention. Keep historical accepted scope distinct from later execution and broader qualification.
2. Qualify D4/D5 extraction, document and multimodal boundaries using existing Tracks 19/20 implementations and retained negative evidence.
3. Complete FAW13 matched comparisons of single-model, same-model critic, diverse verifier and deterministic/NLP checking under admitted protocols and resources.
4. Complete FAW14 claim admission, opposing-evidence retrieval, critical omission checking, bounded correction and propagation when a source is withdrawn.
5. Complete FAW15 defensive privacy/isolation qualification with authorised synthetic canaries and existing containment controls. Test the intended controls and observable boundaries; do not treat software checks as proof of clinical or operational safety.
6. Progress FAW16–FAW19: D6 composed workflows, D7 held-out evaluation, metrics/capability cards and reproducible workflow evidence. FAW19 requires actual appropriate-user observations for claims that depend on them; prepare the protocol without inventing observations. Preserve component-level and end-to-end error attribution.
7. Complete FAW20 measurement-led Rust assessment only where profiling demonstrates a material bottleneck. Reuse existing shared libraries and measure parity, memory, p95 latency and maintenance burden.
8. Progress FAW21–FAW24: D8 uncertain process conformance and evidence acquisition; actual action effects rather than text quality; source/jurisdiction/hardware replication and drift; and adaptation only for a justified residual gap. Preserve their source, protocol, authority and actual-observation gates.

Track 13 owns shared assurance and capability acceptance. Track 12 owns the cognitive-autopsy science, Track 17 shared decision adapters, Track 19 document extraction and Track 20 temporal comparison. Request or consume their exact artefacts; do not start competing implementations or repeat their experiments.

Deliver the smallest necessary assurance changes, applicable verification, three-role review, updated capability cards and a precise map of passed, partial, unsupported and externally blocked acceptance criteria.

Continue all ready implementation, validation and review fixes within this track without routine approval pauses. Update its plan/metadata/context only from direct evidence. Publish a reviewable implementation branch/PR and handoff; do not merge, integrate, archive, release or take over another agent's work. If an external gate blocks a package, name the exact missing evidence and finish other independent ready work.
```

### Track 14: Death reviews

```text
Use $ponytail full.

Repository: https://github.com/edithatogo/rcagent
Conductor track: death-review_20261113
GitHub issue: #126

Read and follow the common execution contract in conductor/reconciliation/20261220-remaining-track-plan.md. Apply $ponytail full throughout. Work only in this assigned scope; other agents own merging and integration.

Continue the NSW and Queensland death-review and mortality-learning profiles. Read all DR-01–DR-23 work packages, jurisdiction sources, existing synthetic packet implementation, source-transition safeguards and prior review findings.

Priorities:
1. Reconcile current NSW and Queensland mortality-review policies, effective dates, replacements, screening instruments and specialty referral pathways (DR-01–DR-03). Use authoritative sources, exact versions and applicability records. Preserve unresolved authority questions without inventing obligations, deadlines or local requirements.
2. Complete the minimal death-review evidence packet (DR-04) using existing D0–D3 contracts.
3. Complete DR-05–DR-12 extraction, chronology, synthetic controls, packet composition, support verification, concurrent-route safeguards, M&M discussion and corrective-action links. Represent care trajectories, deterioration and escalation, transfers, resuscitation and goals of care, symptom management, family concerns, cultural/access factors, missing evidence and competing explanations.
4. Keep mortality screening, care-quality concerns, causal hypotheses, preventability assessments and statutory decisions distinct. Reuse the existing action register and incident/review systems.
5. Progress DR-13–DR-16 dataset admission, frozen evaluation protocols, component comparison and severe-error assessment. Complete deterministic/synthetic preparation independently where possible.
6. Progress DR-17–DR-19 optional modalities, verifier comparisons and robustness only when their earlier gates and demonstrated needs are met.
7. DR-20 requires actual local authority and applicability evidence. Prepare the exact evidence request and implementation mapping; agent agreement cannot grant that authority.
8. DR-21 requires bounded shadow-practice observations before assisted use, including omissions, corrections, workload, escalation and accountable decision-making.
9. DR-22 requires observed action effects, balancing harms and patient/family relevance over follow-up. DR-23 covers later evidence-graph, evidence-acquisition and prospective-learning hypotheses after preceding gates. Prepare the required interfaces/protocols without fabricating practice observations or declaring these packages passed.

Deliver reviewed code, source/applicability mappings, synthetic cases, reproducible validation and a DR-01–DR-23 acceptance matrix. Record exactly which governed inputs or observations remain outstanding.

Continue all ready implementation, validation and review fixes within this track without routine approval pauses. Update its plan/metadata/context only from direct evidence. Publish a reviewable implementation branch/PR and handoff; do not merge, integrate, archive, release or take over another agent's work. If an external gate blocks a package, name the exact missing evidence and finish other independent ready work.
```

### Track 15: AcciMap

```text
Use $ponytail full.

Repository: https://github.com/edithatogo/rcagent
Conductor track: accimap-workflow_20261116
GitHub issue: #139

Read and follow the common execution contract in conductor/reconciliation/20261220-remaining-track-plan.md. Apply $ponytail full throughout. Work only in this assigned scope; other agents own merging and integration.

Complete the outstanding AcciMap implementation and qualification following received PR #141. Read the existing workflow, graph schema, renderer, tests, facilitation guidance and AM04–AM06 acceptance requirements.

Priorities:
1. Verify the existing graph and guided investigation workflow against the original requirements and later received drawing work. Identify genuine gaps before changing it.
2. Complete actual browser SVG/layout/DOM qualification, including accessibility, legibility, long labels, graph complexity and export fidelity. Retain reproducible visual evidence; parsing success alone is insufficient.
3. Qualify additional system hierarchy profiles or custom hierarchies only for concrete use cases. Preserve their method semantics and source/version records.
4. Implement the smallest source-linked connector to existing admitted extraction and chronology outputs. Preserve uncertainty, competing explanations, cross-level factors and the distinction between asserted and inferred relationships.
5. Connect findings to the existing action register, including ownership and effectiveness measures, without duplicating action-management infrastructure.
6. Develop bounded synthetic facilitation scenarios and reproducible analyst-agreement and correction-burden evaluation interfaces. Actual analyst observations must be recorded as such; synthetic or agent reviews cannot manufacture human usability evidence.
7. Prepare portable packaging and client-conformance evidence using the established skill/admission contracts. Publication or release is a separate reserved action.

Track 18 owns the common representation catalogue and shared Mermaid extension framework. Reuse its received artefacts and existing renderers; AcciMap retains its own method-specific semantics and qualification.

AM05 coordinator registration, final receiving checks and merging belong to the existing integrator. Record their dependency without taking over that work; portable release rebuild/verification follows receiving under its own authority.

Deliver remaining worker-owned AM04/AM06 evidence, targeted fixes, three-role review and a handoff that distinguishes software, browser/client, facilitation and clinical/operational acceptance.

Continue all ready implementation, validation and review fixes within this track without routine approval pauses. Update its plan/metadata/context only from direct evidence. Publish a reviewable implementation branch/PR and handoff; do not merge, integrate, archive, release or take over another agent's work. If an external gate blocks a package, name the exact missing evidence and finish other independent ready work.
```

### Track 16: Queensland HEAPS

```text
Use $ponytail full.

Repository: https://github.com/edithatogo/rcagent
Conductor track: qld-heaps-review_20261116
GitHub issue: #140

Read and follow the common execution contract in conductor/reconciliation/20261220-remaining-track-plan.md. Apply $ponytail full throughout. Work only in this assigned scope; other agents own merging and integration.

Complete the Queensland HEAPS profile after accepted H4 implementation and bounded H5 public-interface qualification. Read the delivery plan, source inventory, workflow, synthetic fixtures and actual acceptance evidence.

Priorities:
1. Reconcile H5 against merged source and its public-interface qualification, including PR #154. Older pending plan wording must not cause repetition of accepted checks.
2. Progress H6 by identifying current authorised Queensland and CHHHS HEAPS instruments and local procedures. Verify versions, effective dates, roles, applicability, rights and access.
3. Map required fields and procedural steps to the existing implementation. Implement only demonstrated gaps; preserve missing information, unresolved authority and unsupported findings.
4. Complete evidence-linked findings, participation records, patient/family concerns, review approvals, action ownership and effectiveness monitoring through existing contracts and the action register.
5. Reuse qualified D1–D4 extraction, chronology, decision-time and suggestion components only when they demonstrate value and their consuming dependencies are admitted.
6. Prepare bounded synthetic facilitation/conformance cases and the shadow-practice evaluation protocol. Separate synthetic functionality, actual instrument conformity, observed practice and organisational approval.

Do not infer official instrument fidelity or local authority from a generic HEAPS template, a green test or an agent review. If the actual instrument is unavailable, record the precise missing source/access and continue independent preparation.

Deliver targeted implementation, source mappings, discriminating checks, three-role review and an H5/H6 evidence matrix with the remaining external gates visible.

Continue all ready implementation, validation and review fixes within this track without routine approval pauses. Update its plan/metadata/context only from direct evidence. Publish a reviewable implementation branch/PR and handoff; do not merge, integrate, archive, release or take over another agent's work. If an external gate blocks a package, name the exact missing evidence and finish other independent ready work.
```

### Track 17: Decision models

```text
Use $ponytail full.

Repository: https://github.com/edithatogo/rcagent
Conductor track: decision-models_20261116
GitHub issue: #207

Read and follow the common execution contract in conductor/reconciliation/20261220-remaining-track-plan.md. Apply $ponytail full throughout. Work only in this assigned scope; other agents own merging and integration.

Complete outstanding decision-model work after DM01, bounded DM02 contracts and received native Rust policy-gate/explanation work in PRs #275–276. Read current contracts, candidate registers, comparative methods, neuro-symbolic reconciliation and shared-library interfaces.

Priorities:
1. Reconcile DM02 partial tasks against accepted request/output contracts and native parity evidence.
2. Complete DM03 by selecting one minimal compatible execution path, implementing the thin model adapter and qualifying it on bounded synthetic tasks under the current admitted resource restrictions.
3. Assess current Hugging Face decision candidates and small classification, routing, extraction and reranking models. Verify exact identity, revision, licence, runtime compatibility and resource requirements before admission.
4. Complete DM04 source-bound references, deterministic/classical baselines, calibration, missing-value controls and canonical benchmark integration.
5. Complete DM05 evidence-grounded routing, extraction, decision comparison, abstention and bounded QA.
6. Progress DM06 terminology linking and DM07 optional modalities only for concrete admitted needs, reusing existing lexical/terminology and modality interfaces.
7. Complete DM08 maintained probability/calibration metrics with independent numerical controls, fitting calibration and thresholds only on reserved data. Complete DM09 frozen matched comparisons, paired family/severe-error/calibration/resource analysis, a cost ledger, held-out replication and an explicit qualification/rejection/inconclusive card. Keep DM10 service work conditional on a demonstrated requirement; enterprise consumer dry runs require the existing requested scope. Complete DM11 exact receipts, schema proposals, review and handoff with unsupported combinations explicit.
8. Reuse the existing policy seam, shared Rust library and source-provenance/retraction controls. Preserve unknown and contradictory results. Evaluate a new symbolic engine only against a demonstrated missing requirement and retained comparator evidence; do not reopen a rejected default merely because it is labelled neuro-symbolic.

The named Mammoth 27B, Elephant 9B and Nemotron 3.5 Decision 8B trials are free-public-runner-only and US$0. Do not substitute local compute, paid hardware, new credentials or an endpoint. Failure to fit is an unsupported result. Their names are candidate labels, not verified model admission.

Track 17 owns generic decision primitives/adapters; Track 12 owns the scientific experiments. Deliver reviewed interfaces, bounded empirical receipts where admitted, full failure denominators and an updated DM02–DM11 acceptance matrix.

Continue all ready implementation, validation and review fixes within this track without routine approval pauses. Update its plan/metadata/context only from direct evidence. Publish a reviewable implementation branch/PR and handoff; do not merge, integrate, archive, release or take over another agent's work. If an external gate blocks a package, name the exact missing evidence and finish other independent ready work.
```

### Track 18: Investigation representations

```text
Use $ponytail full.

Repository: https://github.com/edithatogo/rcagent
Conductor track: investigation-representations_20261130
GitHub issue: #162

Read and follow the common execution contract in conductor/reconciliation/20261220-remaining-track-plan.md. Apply $ponytail full throughout. Work only in this assigned scope; other agents own merging and integration.

Complete the investigation representations programme, including IR03–IR12 and associated issues #163–190. Read the catalogue, existing Mermaid extensions and diagram contracts, validators, actual visual-review evidence and Track 15 AcciMap overlap.

Implement and qualify the remaining representations sequentially within this track:
1. IR03 investigation and corrective-action traceability.
2. IR04 Five Whys with branching and variable depth.
3. IR05 Ishikawa, Yorkshire contributory factors, SEIPS and other registered contributory-factor profiles.
4. IR06 Swiss-cheese defence layers, Bow-Tie and barrier analysis.
5. IR07 source-linked timelines and uncertain partial orders using existing D2/D3 contracts.
6. IR08 STAMP, CAST, STPA, FRAM and other registered systems-analysis methods.
7. IR09 FMEA and statistical process-control views, with independently checked XmR calculations and method assumptions.
8. IR10 narrative, event, process and causal representations.
9. IR11 review-route, participation and organisational-learning views.
10. IR12 decision-time, uncertainty, contradiction and abstention views.

Reuse native Mermaid where it preserves the method. Reuse existing extensions before adding one. Preserve asserted versus inferred links, provenance, missingness, competing explanations and method-specific semantics. An attractive drawing or inventory entry is not a qualified analytical method.

For each representation, provide source/method mapping, schema/semantic checks, bounded examples, actual browser SVG/layout/accessibility/export evidence where required, and numerical tests where applicable. Keep Track 15's AcciMap-specific workflow and qualification with its owner.

Deliver method-by-method acceptance evidence, targeted fixes, three-role review and a clear record of qualified, partial and unsupported representations.

Continue all ready implementation, validation and review fixes within this track without routine approval pauses. Update its plan/metadata/context only from direct evidence. Publish a reviewable implementation branch/PR and handoff; do not merge, integrate, archive, release or take over another agent's work. If an external gate blocks a package, name the exact missing evidence and finish other independent ready work.
```

### Track 19: Document evidence

```text
Use $ponytail full.

Repository: https://github.com/edithatogo/rcagent
Conductor track: document-evidence_20261202
GitHub issue: #226

Read and follow the common execution contract in conductor/reconciliation/20261220-remaining-track-plan.md. Apply $ponytail full throughout. Work only in this assigned scope; other agents own merging and integration.

Complete the remaining document-evidence work packages DE03–DE06, building on received native-PDF, Docling, DocLang, layout and document-to-timeline experiments. Read existing receipts, adapters, model/data registers and retained negative results.

Priorities:
1. Complete DE03 qualification of the pinned Docling runtime and actual extraction behaviour against native text and synthetic/public reference pages.
2. Complete DE04 admission/evaluation of suitable public layout, table, OCR and document-retrieval datasets. Search Hugging Face, verify exact versions and licences, and prevent training/evaluation overlap or shared-source leakage.
3. Complete DE05 targeted model comparisons only where current extraction has demonstrated material deficiencies. Assess compact OCR, layout or visual-retrieval candidates against those deficiencies; do not add a larger model merely to complete a candidate list.
4. Complete DE06 extraction-induced downstream error measurement, including dates, values, units, negation, attribution and chronology. Keep paired native and extracted inputs and distinguish oracle-input from end-to-end performance.
5. Preserve original document/page bytes, derived text, coordinate mappings, transforms and source references. Qualify geometry, long/complex pages and export/replay where those boundaries are consumed.
6. Measure actual resource/device behaviour within admitted resources. Keep development/training slices distinct from held-out or clinical evidence.

Reuse the current parser/runtime adapters. The inspected DocLayNet training slice and easy synthetic page family cannot establish held-out generalisation. Preserve all attempted calls and failures.

Track 19 owns document extraction and its source-coordinate contract; Track 20 consumes that contract for temporal comparisons. Deliver reviewed changes, dataset admissions, paired error receipts and an evidence-backed DE03–DE06 status update.

Continue all ready implementation, validation and review fixes within this track without routine approval pauses. Update its plan/metadata/context only from direct evidence. Publish a reviewable implementation branch/PR and handoff; do not merge, integrate, archive, release or take over another agent's work. If an external gate blocks a package, name the exact missing evidence and finish other independent ready work.
```

### Track 20: Timeline comparison

```text
Use $ponytail full.

Repository: https://github.com/edithatogo/rcagent
Conductor track: timeline-comparison_20261202
GitHub issue: #227

Read and follow the common execution contract in conductor/reconciliation/20261220-remaining-track-plan.md. Apply $ponytail full throughout. Work only in this assigned scope; other agents own merging and integration.

Complete remaining timeline-comparison work packages TC03–TC06 using existing D2/D3 temporal contracts, the frozen comparison harness and already executed classical, GLiNER, compact-generator and MAVEN-ERE experiments.

Priorities:
1. Complete TC03 admission of suitable public or already authorised clinical temporal datasets. Search Hugging Face for event extraction, temporal relations, interval reasoning and information-availability annotations. Verify exact sources, licences, access and usable labels.
2. Preserve patient, case, source and template-family grouping. Check duplicate/shared-source leakage before splitting or interpreting confidence intervals.
3. Complete TC04 matched deterministic, classical statistical, compact encoder and generative comparisons only under admitted protocols/resources.
4. Evaluate oracle-input temporal reasoning, narrative extraction/linkage and end-to-end reconstruction separately. Preserve ambiguous, unknown and inconsistent temporal states.
5. Complete TC05 matched frontier substitutions and bounded whole-system ablations only where existing authorised endpoints/resources permit. Missing access is a precise blocker, not permission for a new account, credential or spend.
6. Complete TC06 temporal accuracy, false ordering, unjustified certainty, contradictions, revision/retraction, material errors, calibration, useful coverage, correction burden and resource measurements. Use paired analysis and case-family-clustered uncertainty.
7. Preserve complete denominators, invalid outputs and process failures. Invalid output cannot be counted as a correct abstention. Keep negative MAVEN-ERE and generator findings visible.

Track 19 owns extraction; consume its admitted output and paired-error receipts. Track 12 owns the scientific question and Track 13 assurance. PR #289's frozen structured-decoding path remains with its receiving/execution owner: do not duplicate, reprepare, rearm or rerun it.

Deliver reproducible comparisons where admitted, reviewed implementation, complete result/attempt accounting, an updated TC03–TC06 matrix and a clear distinction between development, held-out, device and clinical qualification.

Continue all ready implementation, validation and review fixes within this track without routine approval pauses. Update its plan/metadata/context only from direct evidence. Publish a reviewable implementation branch/PR and handoff; do not merge, integrate, archive, release or take over another agent's work. If an external gate blocks a package, name the exact missing evidence and finish other independent ready work.
```

## Optional legacy evaluation reconciliation

This is a reconciliation task within existing Tracks 05, 12 and 20, not a new
numbered track or a requirement to restart all historical conditions.
References are the [legacy registry](../tracks.md#legacy-evaluation-study) and
the [canonical benchmark harness](../archive/benchmark-evaluation-harness_20260731/index.md).

```text
Use $ponytail full.

Repository: https://github.com/edithatogo/rcagent
Scope: existing legacy evaluation records mapped to canonical Tracks 05, 12 and 20

Read and follow the common execution contract in conductor/reconciliation/20261220-remaining-track-plan.md. Apply $ponytail full throughout. Work only in this assigned scope; other agents own merging and integration.

Reconcile evaluation case collection, pilot calibration, H0–H8 historical runs, scoring, analysis/reporting, blocker remediation and superseded data collection into current canonical evaluation contracts.

For each historical track:
1. Inventory actual source data, code, run receipts, outputs, incomplete attempts and unresolved blockers.
2. Distinguish observed results from plans, fixtures, synthetic substitutions and unsupported completion claims.
3. Identify reusable schemas, datasets, scoring functions, methods and reference cases.
4. Map reusable work into the canonical benchmark, cognitive-autopsy and temporal contracts with source/revision lineage.
5. Preserve missing or inadmissible data, original evidence and negative results. H8 human outputs require genuine provenance; agent scores are not historical human data.
6. Implement only necessary migration adapters, validation and reproducibility improvements.
7. Recommend which records can be archived, superseded or retained as outstanding research, with reasons and evidence. Archive/closure actions remain with the existing receiving owner.

Do not restart all nine historical conditions by default. A new comparison must answer an unresolved scientific question, have a frozen protocol and use admitted resources. Do not rewrite original histories or declare archived negative-result capabilities supported.

Deliver a source-to-contract mapping, bounded reviewed migration changes where needed, validation evidence, an unresolved-data register and proposed dispositions. Publish a reviewable branch/PR and handoff; do not merge, integrate or archive records.
```

## Completion and maintenance

A prompt is ready to close only when the owning specification's acceptance
criteria have direct evidence and the responsible receiving lane has reconciled
the hosted state. Implementation agents provide the complete reviewable result;
they do not take over that receiving decision.

This documentation change itself is complete when the prompts, links, coverage
and ownership/resource constraints have been checked and the repository branch
and PR are available. It does not complete any scientific track. The rollback is
to revert this documentation commit through the normal receiving process; no
runtime, schema, dependency, study or authorisation file is changed.
