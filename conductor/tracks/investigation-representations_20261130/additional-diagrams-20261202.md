# Additional investigation diagram candidates

Assessment date: **2 December 2026, Australia/Brisbane**. Source inspected:
`e7457040a0ad3bc63e7ee6fd16c07ceb856ad024`.

## Current follow-up — 28 December 2026

The original assessment below is retained as a dated record. Evidence-to-action,
partial-order/decision-time and scale-separated FMEA/HFMEA adapters are now
implemented in the bounded synthetic scope received through PRs #299, #319/#312
and #332. They are extension and qualification opportunities, not missing
replacement engines. See [the current improvement assessment](./diagram-improvements-20261228.md)
for the remaining gaps and [the upstream submission record](./upstream-submissions-20261228.md)
for the separate native-integration status. Historical runtime versions and
acceptance limits below remain unchanged.

## Status and recommendation

These are **ranked proposals**, not delivered capabilities or new implementation
lanes. The twelve optional drawing extensions received through
[PR #211](https://github.com/edithatogo/rcagent/pull/211) do not complete the
canonical representation leaves in [the plan](./plan.md). Existing issue and
specialist owners retain their contracts.

Prioritise action/evidence traceability, then events-and-conditions chronology.
Use profiles, tables and thin adapters before creating another Mermaid grammar.
Keep initial acceptance deterministic and generated-synthetic; this assessment
adds no model execution, dataset, private-data pathway, deployment or schema.

## Ranked candidates

### 1. Evidence, findings, actions and effectiveness

**Owners:** IR03, [#163](https://github.com/edithatogo/rcagent/issues/163) and
[#185](https://github.com/edithatogo/rcagent/issues/185); existing evidence and
interface-action contracts. This matches the already planned first projection.

NHS England connects learning-response findings with areas for improvement,
actions, measures and review [S1]. The useful gap is an inspectable account of
why an action exists and whether its effect has been evaluated.

**Minimum contract:** project existing validated IDs and fingerprints into a
source-only table first. Preserve support, contradiction, withdrawal, ownership,
implementation and effectiveness states. Add a flowchart only after visual
acceptance; use `requirementDiagram` solely for genuine requirement relationships.

**Negative tests:** reject cross-case/dangling references; retain adverse balancing
outcomes and conflicting evidence; show an implemented but ineffective action;
never promote coincident improvement or a supplied effectiveness label into
independent causal evidence. Preserve shared actions without duplicating evidence.

### 2. Events-and-conditions chronology

**Owner:** IR07, [#171](https://github.com/edithatogo/rcagent/issues/171), consuming
Track 12/13 D2/D3 and the existing timeline work.

DOE distinguishes event/condition charting from subsequent causal analysis [S2].
A useful view would expose concurrent activity, contextual conditions and gaps
without presenting every chronological connection as a causal conclusion.

**Minimum contract:** retain event, condition, hypothesis and source identities;
distinguish occurrence, recording and information-availability times. Start with
flowchart, sequence or swimlane syntax. A new renderer needs a demonstrated gap
in interval geometry, concurrency or gap notation against the locked runtime.

**Negative tests:** preserve unknown order, equal timestamps, conflicting clocks
and missing evidence; reject inverted intervals; never derive causation from
precedence. Mermaid timeline periods are text arranged in supplied order [S5],
so do not claim a quantitative time scale. Do not label a generic swimlane as
complete STEP methodology.

### 3. Barrier assurance matrix

**Owner:** IR06, [#169](https://github.com/edithatogo/rcagent/issues/169).

DOE barrier analysis records barrier purpose and performance; a failed barrier
is not automatically a causal factor [S2]. A matrix would complement the
existing Bowtie scenario renderer.

**Minimum contract:** map method-scoped barrier identities to accepted
factor/action records; retain intended function, supplied assessment, evidence,
assessment date and owner. Use a table with links to the existing Bowtie view.
The current canonical schema has no separate barrier entity: do not invent one.

**Negative tests:** keep absent, failed, degraded, effective and unknown distinct;
require assessment provenance; preserve shared identity; never infer independent
barriers, probability reduction or verified effectiveness from colour or layout.

### 4. Change analysis and work-as-done comparison

**Owner:** IR05, [#167](https://github.com/edithatogo/rcagent/issues/167), with
timeline ownership retained where times are consumed.

DOE change analysis compares an incident situation with an explicit baseline
and examines differences [S2]. The existing SEIPS comparison renderer offers a
starting point, but its as-done/as-imagined labels must not be silently redefined.

**Minimum contract:** a difference table identifying the baseline, its source,
observation dates and paired occurrences. Reuse SEIPS only where its declared
view semantics fit; otherwise use paired process diagrams or a table.

**Negative tests:** distinguish prior, typical and designed baselines; missing
information is not a difference; preserve incremental and combined changes;
never mark every difference as causal. Retain source identities on both sides.

### 5. HFMEA process and failure-mode view

**Owner:** IR09, [#170](https://github.com/edithatogo/rcagent/issues/170).

The VA's prospective HFMEA process combines a process map, hazard analysis,
a specific decision tree, actions and outcome measures [S3]. This could extend
the existing FMEA quadrant representation without conflating the two methods.

**Minimum contract:** numbered process/subprocess map, failure-mode table and
an explicitly versioned HFMEA decision-tree profile using flowchart/BPMN and
tables. Record declared scoring method, inputs, provenance and unknowns.

**Negative tests:** exercise every decision-tree branch; reject invalid scales;
do not convert generic FMEA risk-priority numbers into HFMEA hazard scores;
preserve missing assessments; distinguish potential failures from observed
events. Method-specific rights and applicability remain consuming-leaf checks.

### 6. Structured safety argument: later candidate

**Owner:** catalogue [#162](https://github.com/edithatogo/rcagent/issues/162) for
assessment, with Track 13 assurance and existing action owners consulted before
any new leaf is assigned. No new implementation is proposed here.

GSN explicitly represents claims, evidence, context and argument strategy [S4].
It could explain the evidence for a proposed safety change or software
qualification, but a graph is not proof or accountable approval.

**Minimum contract:** first assess a labelled claim–argument–evidence flowchart.
Inspect the complete standard before claiming GSN conformance or proposing a
dedicated parser. Generic requirements syntax does not supply GSN semantics.

**Negative tests:** retain undeveloped claims, assumptions and counter-evidence;
reject unsupported relationships and broken references; never infer acceptance
from connectivity or clinical validation from engineering evidence.

## Sources and access limits

All sources below were checked on the assessment date. They inform method and
software design; none establishes Australian organisational policy applicability.
No source text, branded template or example asset is incorporated.

| ID | Primary source and observed access |
|---|---|
| S1 | NHS England, [Safety action development guide](https://www.england.nhs.uk/wp-content/uploads/2022/08/B1465-Safety-action-development-v1.1.pdf), August 2022. Public PDF readable; sections on learning links, measures and review. Current toolkit listing was searchable; its HTML returned a bot challenge. |
| S2 | US DOE, [Accident and Operational Safety Analysis, Volume I](https://www.energy.gov/documents/doe-hdbk-1208-2012vol1pdf), DOE-HDBK-1208-2012, July 2012. Public PDF readable; ECF, barrier and change-analysis sections. Method reference, not a claim of current mandatory policy. |
| S3 | VA NCPS, [HFMEA Guidebook](https://www.patientsafety.va.gov/PATIENTSAFETY/docs/joe/HFMEA-Guidebook-January2021.pdf), January 2021. Public PDF readable; process mapping, hazard analysis, decision tree and outcome measures. |
| S4 | SCSC, [GSN standard landing page](https://www.scsc.uk/r142) and [introduction](https://mail.scsc.org.uk/in-a-nutshell). Indexed publisher text identifies version 3; direct access was challenged and the standard download redirected to login. Complete conformance rules remain unverified. |
| S5 | Mermaid, [syntax inventory](https://mermaid.js.org/intro/syntax-reference), [timeline](https://mermaid.js.org/syntax/timeline), [requirements](https://mermaid.js.org/syntax/requirementDiagram) and [sequence](https://mermaid.js.org/syntax/sequenceDiagram.html). Public documentation readable; site displayed 12.4.1, while this package pins 12.4.0. Verify proposed syntax on the repository lock before acceptance. |

Before implementation, recheck current ownership and sources, freeze synthetic
positive/negative fixtures, demonstrate the smallest adapter gap, and retain
separate semantic, numerical and actual rendered-accessibility evidence. This
assessment changes no leaf completion state.
