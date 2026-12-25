# Foundational representation sources and contracts

## Scope and evidence identity

Client date: **20 December 2026, Australia/Brisbane**. Repository base inspected:
`d67809c75f63098746b282b7cbc45c784ffc74ee` (`master`). This note supports Track 18
IR03–IR07 and issues #163–169, #171–173 and #185. It is a source and contract
review, not an implementation, clinical-validity or operational-admission receipt.
FMEA and the systems-analysis/statistical families have separate reviews.

The reviewer read the current track specification, plan, metadata, skill-audit
context, owning issues, canonical schema/validation, action interface, D2 timeline
contracts and relevant Mermaid implementations. External sources below were
retrieved through web search/open on the client date. Retrieval modes and access
failures are recorded separately; no original external file byte hashes were
computed in this review. A URL upload date is not a document version.

Use the [track specification](./spec.md) and the current instruction to implement
each method in sequence. Historical proposal-only issue text does not revoke
that instruction. This note does not alter the portable investigation skill,
canonical schema, shared registries, specialist ownership or accepted source data.

## Shared consuming contract

1. Validate the complete canonical safety-work input with
   `tools.evidence_core.validate_record` before projection. Bind the exact input
   using the existing canonical fingerprint function. Reject mismatched identity,
   invalid typed references and unsupported versions before rendering.
2. Reuse canonical source, evidence, statement, factor, action, review and outcome
   identifiers. Preserve statement kind, supplied review state, uncertainty,
   withdrawal, contradictions, recording time and applicable availability time.
3. Keep method-specific display annotations in a small overlay. A category
   membership, questioning link, barrier path or visually adjacent item is not a
   new factual or causal finding. Do not create another investigation record.
4. Canonical relationship types are support, contradiction, derivation,
   supersession, relevance, implementation and evaluation. Do not relabel them
   as demonstrated causation. Rendering must not promote a supplied state.
5. Canonical safety-work 1.1 has factors with `kind="barrier"`, but no separate
   barrier entity. Method-scoped barrier identifiers must map to existing
   factor/action records. A shared schema extension needs receiving coordination.
6. Reuse `tools.interface_actions` semantics for implementation, effectiveness,
   owners and accountable decisions. Source-declared effectiveness remains a
   declaration unless its separate applicable assessment is verified.
7. Preserve the complete reading alternative and exact source binding alongside
   diagram output. A generated-synthetic declaration alone proves neither privacy
   nor synthetic provenance. Admit only the bounded synthetic fixtures permitted
   by the consuming implementation.

## IR03: investigation and corrective-action traceability

**Issues:** #163 and #185. **Profile:** RCA2 representation principles from the
National Patient Safety Foundation, *RCA2: Improving Root Cause Analyses and
Actions to Prevent Harm*, **Version 2, January 2016**, copyright 2015. The IHI
catalogue cites the original 2015 report; the retrieved PDF explicitly identifies
the later version.

- [Official IHI catalogue](https://www.ihi.org/library/tools/rca2-improving-root-cause-analyses-and-actions-prevent-harm)
- [Official versioned PDF](https://www.ihi.org/sites/default/files/RCA2_ImprovingRootCauseAnalysesandActionstoPreventHarm.pdf)

**Verified requirements:** printed pages 18–19 distinguish implementation/process
measurement from outcome effectiveness and identify responsibility and assessment
timing. Task closure or coincident improvement does not establish prevention.

**Minimum contract:** project canonical recommendations/actions and their existing
support, contradiction, implementation, evaluation and outcome references. Show
declared implementation and effectiveness states separately; retain supplied owner
and authority references. Missing measure definitions, dates or approvals remain
unresolved. Native flowchart plus an accessible table is sufficient. A requirement
diagram's `satisfies` or `verifies` edge is a supplied declaration.

**Negative controls:** implemented but ineffective; improvement without causal
evidence; adverse balancing outcome; contradictory outcomes; withdrawn support;
invalid fingerprint; broken recommendation/owner reference; source mutation.

**Rights:** individual printing and organisational training distribution are
permitted. Alteration/commercial use requires written permission. Cite and
paraphrase principles; do not bundle or adapt the instrument under an assumed
unrestricted licence.

## IR04: Five Whys

**Issue:** #164. **Profile:** exploratory questioning with variable depth and
multiple lines of enquiry. These official pages declare no formal edition:

- American Society for Quality, [*Five Whys and Five Hows*](https://asq.org/quality-resources/five-whys).
- NHS Education for Scotland, [*5 Whys*](https://learn.nes.nhs.scot/4791/quality-improvement-zone/qi-tools/5-whys).

Both permit fewer or more than five questions. NHS guidance recognises multiple
causes, grouping related questions and avoiding assumptions. Evidence preservation
and explicit abstention are rcagent safeguards, not a universal Five Whys DSL.

**Minimum contract:** question IDs, explicit questioning links, canonical
answer/hypothesis references, alternatives, stop reason and reviewer-controlled
finding references. Use native flowchart. Depth is bounded by overall graph limits,
not by five.

**Negative controls:** branches with different depths; competing answers; contrary
evidence; an insufficient-information stop; a fifth answer remaining a hypothesis;
no automatic blame/root-cause promotion. Reject cycles where the declared question
structure is acyclic.

**Rights:** no permissive instrument licence was established. Cite the method and
author original synthetic examples; do not copy worksheets or illustrations.

## IR05: factor and work-system methods

### Ishikawa

**Issue:** #165. **Source/profile:** American Society for Quality,
[*Fishbone*](https://asq.org/quality-resources/fishbone), live guidance without a
declared edition, read in full.

The source organises possible causes into useful categories; one idea can occur
in several categories. Categories may suit the context. Assignment is an
investigation aid, not confirmation of contribution.

**Minimum contract:** canonical problem statement, category labels/IDs and
factor-to-category memberships. Use native `ishikawa-beta` when label/status
fidelity suffices, otherwise a labelled mindmap/flowchart fallback retaining the
same identities and complete sidecar.

**Negative controls:** multi-category display remains one factor; brainstormed
hypotheses remain hypotheses; disagreement/uncertainty survive; absent evidence
does not become confirmed contribution; long labels remain accessible.

**Rights:** cite/paraphrase; no licence for copied illustrations or worksheets was
established.

### Yorkshire Contributory Factors Framework

**Issue:** #166. Distinguish the original research and pragmatic clinical
checklist as separate profiles.

- Lawton et al., *Development of an evidence-based framework of factors
  contributing to patient safety incidents in hospital settings: a systematic
  review*, **BMJ Quality & Safety 2012;21:369–380**, DOI
  [10.1136/bmjqs-2011-000443](https://doi.org/10.1136/bmjqs-2011-000443).
  [Author/institutional record](https://pure.york.ac.uk/portal/en/publications/development-of-an-evidence-based-framework-of-factors-contributin/)
  verifies the original **20-domain** framework. Full publisher retrieval was
  unavailable in this review.
- [Official Improvement Academy source hub](https://improvementacademy.org/resource/yorkshire-contributory-factors-framework/).
- [Official pragmatic checklist, two pages](https://improvementacademy.org/wp-content/uploads/2022/02/Yorkshire-Contributory-Factors-Framework-Checklist.pdf),
  read in full: **five domains, 15 categories**, Yes/Maybe/No assessment.
  No edition/date is printed; `2022/02` is an upload path, not a verified version.

The pragmatic categories are situational (team, individual staff, task, patient);
local working (workload/staffing, leadership/supervision/roles,
drugs/equipment/supplies); organisational (physical environment, other-department
support, scheduling/bed management, training/education); external
(equipment/supplies/drug design, national policy); and communication/culture
(safety culture, verbal/written communication).

**Minimum contract:** exact selected profile/source; canonical factor/category
memberships; ambiguous/unclassified/unassessed states. Use native mindmap or
flowchart; count each canonical factor once.

**Negative controls:** unassessed is not No; repeated display is not independent
findings; disputed classifications survive; unknown categories fail; no silent
conversion between profiles.

**Source discrepancy:** the portable guide's unversioned 16-category simplification
and SAC-specific recommendation do not establish an authoritative profile or local
applicability. Record this discrepancy without editing the portable package.

**Rights:** the checklist permits adaptation/sharing with acknowledgement and
identifies Creative Commons/Bradford Teaching Hospitals NHS Foundation Trust,
without specifying a precise CC variant. Do not infer broader distribution rights.

### SEIPS

**Issue:** #167. Two distinct primary profiles were examined:

- Carayon et al., [*Work system design for patient safety: the SEIPS model*](https://pmc.ncbi.nlm.nih.gov/articles/PMC2464868/),
  **2006**, DOI [10.1136/qshc.2005.015842](https://doi.org/10.1136/qshc.2005.015842).
  Primary bibliographic/search text was retrieved; a later direct PMC open
  returned a browser challenge. Full-file acquisition is not claimed.
- Holden et al., [*SEIPS 2.0: A human factors framework for studying and improving
  the work of healthcare professionals and patients*](https://pmc.ncbi.nlm.nih.gov/articles/PMC3835697/),
  **2013**, DOI [10.1080/00140139.2013.838643](https://doi.org/10.1080/00140139.2013.838643);
  primary full text read.

The 2006 model has five work-system components. SEIPS 2.0 has six, separating
internal/external environment, and addresses patient/family work, configurations
and feedback.

**Minimum contract:** exact edition/subset; component bindings to canonical
factors/statements; declared interaction type; as-done/as-imagined/comparison
perspective; distinct processes/outcomes. Reuse current `seips-beta` for its
**2006 five-component subset**. A deliberate six-component 2.0 profile can use
native flowchart. Supplied interactions remain assertions.

**Negative controls:** person/tool link is not causal proof; comparison preserves
distinct views; unknown stays unknown; feedback differs from activity/outcome;
beneficial/adverse outcomes remain distinguishable.

**Source discrepancy:** the portable guide calls a five-component account
“SEIPS 3.0/current”. The renderer cites 2006 and disclaims complete edition
conformance. Preserve that narrower claim. No figure-reproduction or general
redistribution right was established.

### HFACS

**Issue:** #172. **Exact profile:** Shappell and Wiegmann, *The Human Factors
Analysis and Classification System—HFACS*, **DOT/FAA/AM-00/7, February 2000**.

- [FAA issuing-body record](https://www.faa.gov/data_research/research/med_humanfacs/oamtechreports/2000s/2000/0007).
- [US Department of Transportation full report](https://rosap.ntl.bts.gov/view/dot/21482/dot_21482_DS1.pdf),
  retrieved and read.

The principal levels are organisational influences, unsafe supervision,
preconditions for unsafe acts and unsafe acts. This aviation-derived framework's
healthcare applicability is a declared profile choice, not established by drawing.

**Minimum contract:** exact taxonomy/profile, canonical factor/category,
assessment/ambiguity/not-classifiable status, alternatives and reviewer attribution.
Native flowchart/mindmap suffices.

**Negative controls:** observed act is not automatically a violation; no culpability
decision; repeated memberships do not multiply findings; unknown categories fail;
category placement does not require inferred causal arrows.

**Rights:** the original report is publicly distributed. This does not establish
rights to later commercial HFACS instruments or branding. Use original examples
and cite the exact public report.

### London Protocol

**Issue:** #173. The repository guide describes **2004**, seven categories.
The later **September 2024** protocol must be distinguished.

- [Author-owned OxSTaR release page](https://www.oxstar.ox.ac.uk/the-london-protocol-1):
  indexed text retrieved; direct open failed. It identifies the authors/current
  document and permits adaptation under Creative Commons.
- Vincent et al., [*Systems analysis of clinical incidents: development of a new
  edition of the London Protocol*](https://doi.org/10.1136/bmjqs-2024-017987),
  **BMJ Quality & Safety 2025;34:413–420**, accepted 22 January 2025;
  primary indexed full text/abstract retrieved.
- [Author supplement, The London Protocol 2024](https://qualitysafety.bmj.com/content/qhc/34/6/413/DC1/embed/inline-supplementary-material-1.pdf?download=true):
  primary indexed passages retrieved, direct PDF open failed. Complete bytes and
  licence text were not verified.

The revision gives more attention to patient/family engagement, support, good
care, extended journeys, work observation and recommendations. Its eight-category
framework separates task from information systems/technology.

**Minimum contract:** selected edition, care management problem/strength IDs,
attributed accounts/interviews, questions, candidate factors and alternatives.
Reuse factor maps/chronology; preserve participant wording and disagreement.

**Negative controls:** conflicting interviews stay distinct; recollection is not
promoted to observed fact; good care can appear; participation/authority unknowns
remain unresolved; categories match the selected edition.

**Open source gate:** acquire the full 2024 instrument and precise rights before
claiming complete current-instrument conformance. An explicitly historical 2004
profile is distinct, not evidence of current-profile qualification.

## IR06: defence layers, Bow-Tie and barriers

### Swiss Cheese

**Issue:** #168. **Primary source:** Reason, *Human error: models and management*,
**BMJ 2000;320:768–770**, DOI
[10.1136/bmj.320.7237.768](https://doi.org/10.1136/bmj.320.7237.768).
[Publisher page](https://www.bmj.com/content/320/7237/768) and
[accessible republication](https://pmc.ncbi.nlm.nih.gov/articles/PMC1070929/)
were retrieved.

Defences can be engineered, human or procedural. Weaknesses change over time;
one gap does not establish an adverse outcome. The metaphor assigns no empirical
failure probability to hole geometry.

**Minimum contract:** method-scoped layer/barrier IDs mapped to canonical
factor/action IDs; explicit order and assessed/unknown/unassessed state; optional
illustrative gap position; separate trajectory assertion status. Reuse
`swisscheese-beta` and its adjacency/state validation.

**Negative controls:** uncertain layer; no trajectory through an effective layer;
no skipped defence; gap position is not probability; visual alignment alone is not
observed failure evidence.

**Rights:** no copied source illustrations. Reuse rights beyond reading were not
verified.

### Bow-Tie and generic barrier analysis

**Issue:** #169. **Profile:** UK Civil Aviation Authority live public guidance;
the retrieved pages declare no formal edition/date.

- [How does bowtie work](https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/about-bowtie/how-does-bowtie-work/).
- [Step 3: Identify Threats](https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/bowtie-elements/threats/).
- [Step 7: Identify Escalation Factors](https://www.caa.co.uk/safety-initiatives/working-with-industry/bowtie/bowtie-elements/escalation-factors/).

Hazard differs from top event (loss of control). Preventive barriers precede
the top event; recovery/mitigative barriers follow. Control failure is not
automatically a threat. Escalation factors degrade controls and differ from direct
threats. These distinctions do not establish a case interpretation's truth.

**Minimum contract:** one hazard/top event; threat/consequence references; shared
preventive/mitigative barrier IDs; declared paths/assessments; source and contrary
evidence. Reuse `bowtie-beta`; the generic barrier assessment is a separate
table/view over the same identities. Qualify escalation-factor support explicitly
or leave it unsupported.

**Negative controls:** wrong-side barrier; failure relabelled as threat; shared
control counted as independent; contradictory status; synthetic clinical and
service-engineering examples. Do not infer probabilities or effectiveness.

**Rights:** no copied source figures or proprietary tools. Broader redistribution
rights were not verified.

## IR07: source-linked chronology and partial order

**Issue:** #171. Consume accepted D2/D3 contracts rather than another sorting
algorithm. See `tools/faw09_d2_timeline.py`, its clock module and Track 13 receipts.
RCA2 supports chronology as an investigation aid; it does not establish D2/D3
temporal semantics or clinical validity.

**Minimum contract:** validated source-bound D2/D3 output; event, recording and
recipient-specific availability clocks; intervals; assertion IDs; asserted versus
interval-derived edges; disagreement and consistency state. Preserve
`display_order_is_temporal_evidence=False`. Use native flowchart for uncertain
partial order. Use native timeline only where it does not imply unsupported order.

**Negative controls:** later result unavailable at an earlier decision; overlapping
or touching intervals; unknown event clock with known recording clock; conflicting
accounts not collapsed into a point timestamp; display order not temporal proof;
inconsistent cycles surfaced or withheld rather than sorted away.

## Visual and engineering acceptance

Received drawing implementations do not establish canonical integration.
The native reuse test establishes parser coexistence only. Test each adapter's
actual generated source and exact bindings.

Applicable checks include dark/default themes, 320px/desktop widths, long labels,
repeat rendering, keyboard scrolling, complete text alternatives, visible
uncertainty/withdrawal/contradiction, SVG/source export fidelity and node/edge
identity. Describe 200% CSS presentation accurately; it is not proof of native
browser zoom. Keep intrinsic text readable rather than shrinking to fit a phone.

The standalone wrapper permits investigation-extension keywords only. A native
Mermaid path needs its own source/output policy and measured qualification;
do not silently weaken the shared wrapper. The current Mermaid skill's browser
harness is hosted-only and prohibits spoofed CI environment variables.

Three-role agent review must retain exact inputs, instructions, findings,
disagreement, abstention and dispositions. This note contains no executed browser,
numerical or new implementation test results. Source availability, rights,
applicability, engineering behaviour and operational authority are separate claims.
