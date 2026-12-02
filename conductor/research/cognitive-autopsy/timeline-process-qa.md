# Clinical incident timeline: questions and answers

## Record and scope

- Conversation date: 2 December 2026, Australia/Brisbane.
- Purpose: preserve the user's first question and the complete answer, then prepare the next question about variation in timeline construction.
- Attribution: user question; assistant-authored methodological synthesis. This is a discussion record, not an adopted organisational policy or a validated research instrument.
- Preservation: the first answer's substantive text is retained. Heading levels are nested under this document and chat citation markers are replaced by numbered links to the same public sources.
- Related work: [incident timeline study](./timeline-study.md), [Track 12](../../tracks/cognitive-autopsy_20261107/index.md), and [Track 20](../../tracks/timeline-comparison_20261202/index.md). Existing study, implementation and qualification ownership is unchanged.
- Examples: invented, with no real case or patient material.
- Delivery and review: [documentation receipt](../../reconciliation/20261202-timeline-process-qa.md).

## Question 1

> When investigating a critical clinical incident and creating a timeline, what are the conceptual steps to the timeline creation?

## Answer 1 — preserved from the conversation

Conceptually, creating a clinical incident timeline means **reconstructing a changing clinical situation from incomplete evidence**. The timeline should show what happened, the order and duration of events, the evidence supporting that account, and what information was available to the people involved.

I would divide the work into **ten linked steps**, with revision as new evidence emerges. This is my synthesis of the investigation process: the Australian Commission's guidance similarly distinguishes establishing the chronology from identifying care delivery problems, contributing factors and recommendations.[^1]

### 1. Define the question and the boundaries

Start by deciding **what episode you are trying to reconstruct and what the timeline needs to help explain**.

For example, the question might concern the recognition of deterioration, the administration of a medicine, a transfer between services, or a sequence of diagnostic decisions. That determines which events and contextual information matter.

Establish:

- **The starting point:** sufficiently early to include relevant baseline conditions, prior decisions and preparations.
- **The endpoint:** sufficiently late to include recognition, response, recovery and the observed outcome.
- **The services and participants:** including activity across organisational boundaries.
- **The required resolution:** some periods need minute-by-minute reconstruction; others need only dates or broad phases.

Keep these boundaries revisable. If the review identifies an earlier decision that shaped the episode, extend the timeline.

The updated London Protocol explicitly gives greater attention to longer periods of care and to identifying good care alongside problems. That supports looking beyond the immediate crisis and including actions that helped prevent or limit harm.[^2]

### 2. Identify and characterise the evidence

Build an inventory of the sources that could tell you what happened.

These may include clinical records, observation charts, prescribing and administration records, laboratory and imaging systems, device logs, communications, staffing records, and accounts from the patient, family and staff. HSSIB's investigation approach combines records and interviews with observations of how work is performed and relevant specialist expertise.[^3]

For each source, establish:

- Who or what created it.
- When it was created and subsequently amended.
- Whether it is contemporaneous, retrospective, copied or derived.
- Which part of the episode it can illuminate.
- What its limitations are.

A roster, for example, can establish planned staffing. Establishing who was actually available during a particular interval may require additional evidence.

**The output is a source inventory with provenance:** you can trace an eventual timeline statement back to the material supporting it.

### 3. Extract individual claims from the sources

Read each source for the specific observations, actions, communications, decisions and conditions it describes.

This is where it helps to distinguish three concepts:

| Concept | What it means | Example |
|---|---|---|
| **Source** | The material examined | A progress note entered at 15:30 |
| **Claim** | What that source says | “Reviewed at approximately 14:00” |
| **Event** | The occurrence being reconstructed | A clinical review |

A single note can contain several claims about different times. It may describe an earlier observation, a subsequent conversation, a current assessment and a future plan.

Break these apart while preserving the original meaning and qualifications. “Approximately”, “reportedly”, “planned” and “unable to recall” all matter.

Also distinguish the status of an action. These represent different events:

- Treatment was considered.
- Treatment was ordered.
- Administration was attempted.
- Treatment was administered.
- A response was observed.

**The conceptual task is to identify what each source supports before combining the accounts.**

### 4. Establish which claims concern the same event

Next, determine how the extracted claims relate to one another.

A nursing note, a medical note and a telephone record might all refer to the same escalation call. Alternatively, they might describe three separate calls. Resolving that distinction changes both the sequence and the apparent response time.

This step includes identifying:

- Which person, team, location or device each reference concerns.
- Whether two accounts describe the same occurrence.
- Whether a later account repeats an earlier source.
- Whether apparently similar actions were repeated attempts.

Repeated documentation does not necessarily provide independent corroboration. Several notes may all derive from one original account.

The result is a set of identifiable events, each linked to its supporting and, where relevant, conflicting claims.

### 5. Establish time, order and duration

For each event, ask **what can actually be established about when it occurred**.

I would distinguish at least four kinds of time:

| Time dimension | Question it answers |
|---|---|
| **Occurrence time** | When did the clinical event or action happen? |
| **Documentation time** | When was the record created, signed or amended? |
| **Availability time** | When did information become accessible in the relevant system or workflow? |
| **Receipt or awareness time** | When is there evidence that a particular person received or recognised the information? |

These times may differ substantially.

Then determine the appropriate temporal representation:

- **A time point:** “The call log records a call at 14:06.”
- **An approximate time:** “The review occurred at about 14:00.”
- **A bounded interval:** “The review occurred between 14:00 and 14:20.”
- **A relative relationship:** “The review followed the call and preceded transfer.”
- **An unknown time:** the event is supported, but its timing cannot be established.

Reconcile clock differences, date conventions, time zones and late entries where relevant. Preserve original timestamps and explain any correction.

Two principles are particularly useful:

**Precision and accuracy are separate.** A device timestamp can display seconds while its clock is several minutes wrong.

**Some events cannot be placed in a unique order.** If two possible time intervals overlap, the evidence may support either sequence. The timeline should retain that uncertainty.

### 6. Reconcile accounts and make uncertainty explicit

Compare sources and identify where they agree, complement one another or conflict.

For each material discrepancy, ask:

- Are the sources describing the same event?
- Could the difference arise from documentation timing or clock differences?
- Is one account copied from another?
- What did the source actually observe?
- Is there further evidence that could resolve the discrepancy?

Assess the support for **the occurrence** separately from the support for **its timing**. You may be confident that a review occurred while remaining uncertain whether it happened before or after a particular result became available.

Use explicit descriptions such as:

- Supported by contemporaneous records.
- Corroborated by an independent source.
- Recalled retrospectively.
- Inferred from other events.
- Disputed between accounts.
- Unknown.

Healthcare Excellence Canada's toolkit recommends building the detailed timeline from multiple sources, revisiting earlier work as new information emerges, and documenting discrepancies between conflicting sources.[^4]

A particularly important distinction is between **an action not being documented** and **evidence that the action did not occur**. An empty section of a record leaves a question; the answer depends on the completeness of the sources and what other evidence is available.

### 7. Reconstruct parallel activity and changing conditions

Clinical care involves several processes unfolding at once. A useful reconstruction follows those processes together.

I would usually consider these parallel streams:

| Stream | What to reconstruct |
|---|---|
| **Patient condition** | Symptoms, observations, physiological changes, deterioration and recovery |
| **Care delivery** | Assessment, treatment, monitoring, procedures and transfer |
| **Communication and decisions** | Requests, handovers, escalation, advice, decisions and acknowledgements |
| **Operational conditions** | Availability of staff and equipment, competing demands, interruptions and service constraints |

HSSIB has used Sequential Timed Event Plotting to represent tasks, communications and interactions among staff, records and systems. Its investigation of the recognition of critically unwell patients demonstrates why these parallel information flows matter.[^5]

Include **states and intervals** as well as discrete events. “Awaiting review”, “infusion running” and “registrar attending another emergency” may be important periods.

Be precise about what those intervals mean. Two abnormal observations establish two measurements; establishing the patient's condition throughout the intervening period requires further evidence or an explicitly labelled clinical inference. Similarly, the first recorded abnormal observation may occur after the underlying deterioration began.

### 8. Reconstruct what people knew and understood at decision points

At each important decision, reconstruct the information available to the relevant participants.

Ask:

- What had they observed directly?
- What had been communicated to them?
- Which results could they access?
- What is the evidence that they had received or reviewed those results?
- What assessment or working diagnosis did they express?
- What competing tasks and constraints were present?
- What happened next that changed their understanding?

This is central to limiting hindsight bias. HSSIB's work on delayed recognition of aortic dissection emphasises understanding how decisions made sense to participants at the time, using the information then at hand. It also recognises the limits of records and interviews in reconstructing events accurately.[^6]

For example, “the result was available in the electronic record” and “the treating clinician knew the result” require different evidence.

Keep a later expert interpretation identifiable as such. A retrospective conclusion that earlier observations were consistent with a particular diagnosis should remain distinguishable from the diagnosis clinicians were considering at that moment.

### 9. Test the reconstruction and pursue consequential gaps

Review the emerging timeline for missing events, unsupported transitions and contradictions.

Useful questions include:

- Does every material statement have a source?
- Have all relevant perspectives been considered?
- Are there unexplained changes in patient condition, location, treatment or responsibility?
- Have we mistaken a planned action for a completed action?
- Have we assumed receipt of a communication?
- Have we included effective actions and recovery?
- Could an unresolved uncertainty materially alter the subsequent analysis?

Invite those involved to check factual accuracy and supply missing context. Include the patient and family's perspective. Queensland Health's clinical incident management guideline explicitly calls for their perspective to be included in incident analysis.[^7]

Factual checking can reveal new evidence, but agreement alone does not establish truth. Preserve unresolved differences with an explanation of their significance.

This creates an iterative process: **a gap in the timeline generates a focused evidence question; the answer changes the reconstruction.**

### 10. Produce a readable timeline with a retained evidence trail

Finally, turn the reconstruction into a form that people can understand and use.

I would retain two connected outputs:

1. **A detailed working chronology**, containing source references, timing qualifications, conflicting accounts and unresolved questions.
2. **A concise presentation**, containing the events and context needed to understand the episode.

The presentation might be a table, narrative, time–person grid or diagram with parallel lanes. Choose the form according to what matters: sequence, elapsed time, interaction between teams, or movement between services.

For each substantive entry, a useful minimum is:

> **Time or interval; event or condition; participant and location; supporting source; uncertainty.**

Keep evaluative statements identifiable. An elapsed interval can be reported directly; describing that interval as an unacceptable delay requires a further judgment supported by the circumstances and applicable expectations.

That separation also appears in Queensland Health's reporting requirements, which distinguish the factual description, contributing factors and recommendations.[^7]

### A worked example

Consider this **invented laboratory-result episode**:

| Time | Evidence-supported entry | What remains uncertain |
|---|---|---|
| 10:05 | Specimen collection recorded | Whether this accurately represents collection time |
| 10:31 | Result released to the clinical system | Whether a particular clinician saw it then |
| 10:36 | Notification transmitted | Whether it was received or read |
| 10:42–10:48 | Clinician recalls reviewing the result during this interval | Exact review time |
| 11:10 | Progress note entered describing the review and treatment plan | The entry time alone does not establish when treatment began |

If 11:10 were treated as the review time, the chronology would imply a **39-minute interval** from result release to review.

The available account instead places review **11–17 minutes after release**, based on retrospective recollection. The time of actual awareness and the start of treatment still require clarification.

Those differences change the questions the investigation should ask. They also show why a timeline needs to retain the meaning of each timestamp and the strength of the evidence behind it.

### Where timeline construction ends and explanation begins

A completed timeline provides the foundation for asking:

- Which changes or decisions were consequential?
- Which barriers worked, failed or were absent?
- How did information, resources and competing demands influence care?
- Which mechanisms plausibly connected events to the outcome?
- What changes could reduce the risk of recurrence?

The chronology constrains those explanations, but temporal sequence alone cannot establish them. An event preceding harm does not establish that it contributed to the harm, and an interval between two actions does not by itself establish a harmful delay.

**The conceptual progression is from sources, to claims, to reconstructed events and conditions, to a validated chronology, and then to an explicitly reasoned explanation.** Keeping those stages traceable makes it possible to challenge an interpretation without losing the underlying evidence.

## Question 2 — prepared for the next discussion

User wording: “wha warranted and unwarranted variations are there in that process?”

Normalised question: **What warranted and unwarranted variations are there in the process of creating a clinical incident timeline?**

### Scope and working proposition

The object of comparison is the investigation process and its resulting chronology, rather than variation in the clinical care being investigated. The following is a preparatory synthesis, not an amendment to a frozen study protocol or a validated classification scheme.

**Warranted variation responds to a relevant difference in the question, setting, evidence, people or decision consequences, while preserving evidential integrity. Unwarranted variation changes the standard of evidence or the substantive account without an adequate reason. Some differences are immaterial choices between equally adequate methods; others remain unresolved because the evidence is insufficient to classify them.**

NHS England's September 2025 proportional-response guidance supports selecting methods around learning and improvement, using resources proportionately and meeting applicable response requirements. This is methodological support from England, not a substitute for Queensland requirements.[^8]

### Variation across the ten steps

| Step | Potentially warranted variation | Potentially unwarranted variation |
|---|---|---|
| 1. Question and boundaries | Seconds around a sudden event; months across a diagnostic pathway; extension when new evidence reveals relevant earlier decisions | Choosing a start or end point to exclude inconvenient context; defining the question around a presumed culprit |
| 2. Evidence sources | Different source mixes for paper records, electronic systems, community care or transfers; recording unavailable sources and their consequences | Treating the electronic record as exhaustive; discounting patient/family or junior staff accounts because of status; silent selective sourcing |
| 3. Claim extraction | Manual or qualified software-assisted extraction; different source languages and document structures; detail proportionate to the question | Dropping negation, uncertainty, planned status or provenance; allowing fluent summaries to replace source support |
| 4. Event identity | Combining repeated accounts of a single event, or retaining separate repeated attempts, when evidence supports that distinction | Counting copied notes as independent corroboration; merging conflicting accounts simply to obtain one narrative |
| 5. Time and order | Verified clock correction; approximate times, bounds and partial ordering; detail that changes across the episode | Fabricated precision; silent timezone assumptions; substituting documentation time for occurrence or access for awareness |
| 6. Reconciliation | Different degrees of support for occurrence and timing; retaining credible alternative sequences; uncertainty revised when new evidence arrives | Preferring seniority or institutional convenience over evidence; averaging incompatible timestamps without a defensible model; forcing consensus |
| 7. Parallel reconstruction | A single stream for a simple episode; parallel lanes for teams, sites and communications; contextual intervals where material | Omitting relevant concurrent activity; turning sparse observations into a continuous state; presenting one forced sequence as uniquely established |
| 8. Knowledge and decisions | Participant-specific views and incident-time expectations; separating later understanding from contemporaneous evidence | Importing the eventual diagnosis into earlier decisions; inferring private mental states; assigning awareness from system availability alone |
| 9. Validation and gaps | More scrutiny where an uncertain fact could alter a consequential finding; staged provisional and later accounts; proportionate factual checking | Checking only preferred hypotheses; excluding perspectives for convenience; stopping when the account supports a desired conclusion |
| 10. Presentation | Different levels of detail, plain-language versions, accessible formats, translation and different diagrams from the same traceable evidence | Removing material contradictions or uncertainty for readability; presenting materially incompatible accounts to different audiences |

### Proposed test for whether a variation is warranted

1. **Relevant difference:** identify the case, evidence, participation or purpose difference motivating the adaptation.
2. **Mechanism:** explain how the adaptation improves the fitness of the reconstruction for that purpose.
3. **Evidence integrity:** preserve source traceability, assertion status, temporal meaning, material disagreements and the distinction between chronology and causal analysis.
4. **Fair application:** apply comparable evidential rules across professions, services, institutions and outcomes.
5. **Transparency:** record the choice, its limitations and any later revision.
6. **Sensitivity:** check whether a material finding changes under other credible choices about boundaries, clock correction, event identity or unresolved order.

Resource limits can justify prioritisation and a narrower explicitly qualified account. They cannot make unavailable evidence available or justify overstating confidence. An unresolved limitation should remain visible.

### Issues to explore in the next answer

- **Timing precision versus temporal scale:** the chosen unit of presentation can vary; the underlying supported precision must remain visible.
- **Different reconstructions versus different histories:** incomplete evidence can support more than one reconstruction. Competing accounts need not have equal support, and disagreement does not establish that both are true.
- **Adaptable workflow versus stable evidence rules:** stages may overlap or repeat; source provenance, explicit uncertainty and causal discipline remain essential.
- **Patient, family and staff participation:** adapt timing, format, language and support to individual needs, including an informed choice not to participate. Preserve the perspective as an attributed account and disclose the resulting information limits. NHS guidance supports individualised engagement and language/accessibility adaptations.[^9]
- **Proportionality versus systematic disadvantage:** less data or fewer resources may require a narrower reconstruction. Treating uncertainty as certainty or routinely excluding a service or population is a different issue.
- **Perspective versus contradiction:** a family narrative, technical chronology and executive view can differ in detail while remaining traceable to the same evidence. Scope and omitted detail should be explicit.
- **Rules before conclusions:** predefine important inclusion and normalisation rules where feasible; permit evidence-driven revisions with a recorded reason. The eventual outcome should not determine which evidential rules are applied.
- **Four useful classifications:** warranted adaptation; immaterial differences between equally adequate methods; unwarranted distortion or inconsistency; unresolved variation requiring further evidence. Avoid forcing every difference into a binary judgment.

## Source notes

Public sources were consulted for this conversation on 2 December 2026 (Australia/Brisbane). Links identify the source used; they do not certify future currency or local applicability. The canonical policy register remains [the existing source register](../death-review/sources.json). It already records the Queensland guideline's inconsistent header/footer effective dates; this discussion does not resolve that discrepancy or make a new applicability decision. No source text, branded template or patient data is reproduced in bulk.

[^1]: Australian Commission on Safety and Quality in Health Care, [Incident management](https://www.safetyandquality.gov.au/clinical-topics/incident-management), public national guidance, sections on investigation methodologies and the London Protocol.
[^2]: Vincent C and colleagues, [Systems analysis of clinical incidents: development of a new edition of the London Protocol](https://pubmed.ncbi.nlm.nih.gov/39986680/), *BMJ Quality & Safety*, 2025;34:413–420, DOI [10.1136/bmjqs-2024-017987](https://doi.org/10.1136/bmjqs-2024-017987). Author account of the revised method; not a Queensland policy instrument.
[^3]: Health Services Safety Investigations Body, [How we investigate](https://www.hssib.org.uk/investigation-process/how-we-investigate/), England, public methodology page, evidence collection and analysis.
[^4]: Healthcare Excellence Canada, [Patient Safety and Incident Management Toolkit](https://www.healthcareexcellence.ca/resources/patient-safety-and-incident-management-toolkit/), Canadian methodological guidance, preparation and analysis sections.
[^5]: Healthcare Safety Investigation Branch, [Recognising and responding to critically unwell patients: investigation report](https://www.hssib.org.uk/patient-safety-investigations/recognising-and-responding-to-critically-unwell-patients/investigation-report/), England; methodological example, particularly sections 3.2 and 4.12. Historical HSIB report hosted by HSSIB.
[^6]: Healthcare Safety Investigation Branch, [Delayed recognition of acute aortic dissection: investigation report](https://www.hssib.org.uk/patient-safety-investigations/delayed-recognition-of-acute-aortic-dissection/investigation-report/), England; methodological example, especially section 4 on reconstructing decision making. Historical HSIB report hosted by HSSIB.
[^7]: Queensland Health, [Clinical incident management guideline, QH-HSDGDL-032-2](https://www.health.qld.gov.au/system-governance/policies-standards/health-service-directives/patient-safety/clinical-incident-management), Queensland, sections 3.2.6 and 3.2.8. The public page has inconsistent effective-date metadata; retain the existing source-register limitation.
[^8]: NHS England, [Guide to responding proportionately to patient safety incidents](https://www.england.nhs.uk/wp-content/uploads/2022/08/b1465-3-guide-to-responding-proportionately-to-patient-safety-incidents-v1.3.pdf), version 1.3, September 2025, PSIRF supporting guidance for England.
[^9]: NHS England, [Engaging and involving patients, families and staff following a patient safety incident](https://www.england.nhs.uk/wp-content/uploads/2022/08/B1465-2.-Engaging-and-involving...-v1-FINAL.pdf), version 1, August 2022, PSIRF supporting guidance for England; individualised engagement and communication barriers/language services.
