# Clinical incident timeline: questions and answers

## Record and scope

- Conversation date: 2 December 2026, Australia/Brisbane.
- Purpose: preserve the first two user questions and their complete substantive answers, then prepare the next question about data sources for timeline construction.
- Attribution: user question; assistant-authored methodological synthesis. This is a discussion record, not an adopted organisational policy or a validated research instrument.
- Preservation: the first two answers' substantive text is retained. Heading levels are nested under this document and chat citation markers are replaced by numbered links to the same public sources. Operational repository-status preambles are recorded separately in the delivery receipt.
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

## Question 2

User wording: “wha warranted and unwarranted variations are there in that process?”

Normalised question: **What warranted and unwarranted variations are there in the process of creating a clinical incident timeline?**

## Answer 2 — preserved from the conversation

The central distinction I would use is:

**Warranted variation adapts the investigation to the question, circumstances, evidence and people involved while preserving the credibility of the reconstruction. Unwarranted variation changes what is included, accepted or implied without an adequate reason.**

There are also **immaterial differences** between equally adequate approaches, and **unresolved differences** that the available evidence cannot yet settle. Those categories matter because uniformity is not, by itself, evidence of quality.

### What can vary, and what should remain consistent?

The **scope, depth, sequence of work, tools, participation arrangements and presentation** can legitimately vary.

The underlying commitments should remain consistent: traceable evidence, faithful representation of source claims, appropriate temporal precision, explicit uncertainty, fair consideration of perspectives, and separation of chronology from causal conclusions.

NHS England's proportional-response guidance supports adapting methods and allocating effort according to learning and improvement needs, within applicable response requirements. That is useful methodological support; it does not determine Queensland's requirements.[^8]

### Variation across the ten steps

| Step | Warranted variation | Unwarranted variation |
|---|---|---|
| **1. Define the question and boundaries** | Examining seconds around a sudden deterioration, or months across a diagnostic pathway; extending the period when earlier decisions become relevant. | Choosing the starting point to exclude inconvenient antecedents; defining the question around an assumed culprit. |
| **2. Identify the evidence** | Using different combinations of records, logs and accounts according to the setting; prioritising evidence that may disappear. | Treating the accessible electronic record as the complete evidence base; dismissing an account because its author is a patient, family member or junior staff member. |
| **3. Extract claims** | More detailed extraction where distinctions between planning, ordering, attempting and completing an action affect the investigation. | Losing negation, uncertainty or attribution; converting an intended action into a completed event. |
| **4. Identify events and participants** | Reconciling local terminology and aliases; combining accounts when they demonstrably concern the same occurrence. | Guessing which person or event a reference concerns; counting copied accounts as independent corroboration. |
| **5. Establish time and order** | Using exact times, approximate times, intervals or relative order according to the evidence; applying a verified clock correction. | Inventing precision; silently substituting documentation time for event time; choosing a clock correction because it produces a preferred sequence. |
| **6. Reconcile accounts** | Assessing each source's strengths for the particular claim; retaining competing accounts when necessary. | Automatically preferring seniority, written records, device logs or majority agreement; suppressing material disagreement. |
| **7. Reconstruct parallel activity** | Adding separate streams for teams, transfers, communications or operational conditions where they matter. | Omitting concurrent activity while drawing conclusions about workload or responsiveness; inferring a continuous clinical state from sparse observations. |
| **8. Reconstruct knowledge at decisions** | Creating different information views for different participants and moments. | Importing the eventual diagnosis into earlier decisions; treating result availability as evidence that someone recognised its significance. |
| **9. Validate and investigate gaps** | Directing additional effort towards uncertainty that could alter a consequential finding; revising the account as evidence emerges. | Investigating only preferred explanations; demanding exhaustive proof for one account while accepting another uncritically. |
| **10. Present the timeline** | Producing a detailed evidence table, accessible narrative or diagram with parallel lanes from the same underlying reconstruction. | Removing uncertainty to make the diagram cleaner; giving different audiences materially incompatible factual accounts. |

This table is a proposed analytical framework, rather than a validated assessment instrument.

### Three distinctions deserve particular attention

**1. Proportionality changes effort and coverage, while evidential standards remain intact**

A focused review may reasonably produce a narrower chronology than a comprehensive investigation.

It should accurately state what that narrower chronology establishes. Resource constraints may explain why a question remains unanswered; they cannot justify presenting the answer as known.

Likewise, extensive investigation is warranted when it resolves consequential uncertainty. Additional detail that cannot affect understanding, learning or a decision may add burden without improving the reconstruction.

**2. Different reconstructions can both be defensible**

Suppose the evidence places:

- A clinical review between **10:20 and 10:35**.
- An escalation call between **10:25 and 10:30**.

Either event could have occurred first. Retaining both possibilities is warranted. Selecting one simply because the diagram needs a single sequence would add unsupported certainty.

The next question is whether the proposed finding holds under **each credible ordering**. If it changes, that uncertainty belongs in the finding.

**3. Comparable participation may require different methods**

An interview, written account, interpreter-assisted discussion or accessible visual narrative may be appropriate ways to obtain a person's perspective. Timing, language, disability, distress and preferred involvement can justify different arrangements.

NHS England's engagement guidance explicitly supports individualised involvement and adaptations for communication and language needs. These adaptations should preserve the meaning and uncertainty of the account.[^9]

### A practical test for whether variation is warranted

For any proposed difference in the process, I would ask:

1. **What relevant difference justifies it?** Identify the feature of the question, evidence, setting or participants.
2. **What does the adaptation improve?** Explain its contribution to accuracy, understanding, participation or proportionate effort.
3. **What information or certainty might be lost?** Make the consequences visible.
4. **Would we apply the same reasoning fairly elsewhere?** Test whether status, institutional interests or the eventual outcome are influencing the choice.
5. **Can another reviewer inspect and challenge it?** Preserve the evidence and the reason for the decision.
6. **Would another credible choice change the conclusion?** Where it would, retain that sensitivity in the analysis.

For `rcagent`, this suggests evaluating **consistent evidence handling across several faithful forms of presentation**. Two timelines can differ substantially in wording or layout and still be equally defensible. A small difference that silently changes event identity, timing, uncertainty or who knew what may be far more consequential.

## Question 3 — prepared for the next discussion

> What data sources should typically be sought?

### Scope and organising principle

This question concerns source acquisition for a critical clinical incident timeline. The preparation below is a methodological synthesis and a menu for targeted collection, not a requirement to obtain every source for every case. No actual clinical records are sought, accessed or added to this repository.

Seek sources capable of establishing: the patient's course; the care delivered; communications and decisions; information available to each participant; relevant working conditions; and the applicable expectations. Start with the relevant episode record and the perspectives of those involved, then pursue specific gaps. HSSIB's published approach combines patient/family and staff accounts, records, incident reports, observation, policies, literature and specialist advice.[^3]

Queensland's *Best practice guide to clinical incident management*, second edition (January 2023), describes gathering the health record, interviewing involved people including patient/family/carer, visiting the location, examining equipment and reviewing relevant policies and standards. It treats the incident report as an initial account to be developed through further evidence, and includes care after discovery where relevant to mitigation.[^10]

### Sources usually worth considering early

| Source family | What to seek within the relevant episode | What it can help establish, and its limits |
|---|---|---|
| **1. Clinical records across the care pathway** | Medical, nursing, midwifery and allied-health notes; observation charts; assessments and care plans; resuscitation, anaesthetic and procedure records; referrals, handovers and discharge documents. Include relevant ambulance, primary/community care, sending and receiving service records. | Documented condition, assessments, actions and transitions. A later summary may omit detail; a signed or entered time need not be the occurrence time. Retrospective and copied entries remain identifiable. |
| **2. Patient, family, carer and other witness accounts** | The person's observations, symptom sequence, concerns, requests for help, information received and experience across services; relevant contemporaneous notes or messages they choose to provide through the authorised process. | Events and interactions absent from clinical records, including continuity across services. Distinguish personal observation from later information and inference. Adapt participation to the person's needs and preferences. |
| **3. Staff accounts from all relevant roles** | Supported individual accounts from direct participants and relevant staff in laboratories, pharmacy, transport, coordination, administration and technical services; contemporaneous notes and later interviews or statements. | What people saw, did, were told and understood, and what constrained their work. Label when an account was obtained and distinguish first-hand evidence from shared debrief narratives. Seniority does not determine credibility. |
| **4. Incident, complaint and initial response records** | Incident reports and amendments, consumer feedback, complaints, initial review notes, escalation records, relevant debrief material and open-disclosure questions or accounts. | Initial concerns, reported sequence, missing perspectives and leads to other evidence. These records can contain early hypotheses, second-hand accounts and later interpretations; they do not establish the whole chronology. |
| **5. Diagnostic records and result histories** | Relevant requests; specimen collection/receipt; laboratory accession and analysis; preliminary, verified and amended results; imaging requests, acquisition and reports; critical-result notifications and acknowledgement records. Preserve original tracings/images where material. | Separate the specimen, measurement, report, release and communication stages. A result existing in one system does not establish its availability to a treating clinician. Later diagnostic interpretation is a separate layer from what was reported at the time. |
| **6. Medicines, blood products and treatment records** | Prescribing, verification, dispensing, preparation and administration records; barcode transactions where used; infusion changes/interruption; transfusion issue and checking records; relevant batch/label information. | Distinguish intended treatment, supply, administration and recorded response. Dispensing or device activation alone does not establish that the intended product reached the intended patient at the intended dose. |
| **7. Communications and handovers** | Referral and escalation messages, secure clinical messaging, paging/switchboard and telephone records, clinical email where relevant, handover records and retained recordings where they exist and are authorised for review. | Who contacted whom, when, and sometimes what was communicated. Sent, delivered, received, opened, reviewed, understood and acted upon are different claims. A call connection or read indicator may establish only a narrower system event. |

### Additional sources selected by the unresolved question

| Source family | Typical examples | When it matters and what remains uncertain |
|---|---|---|
| **8. Native electronic records and audit trails** | Entry/version history, result-release and amendment logs, access events, routing/interface queues, downtime records and relevant application configuration. | When documentation timing, information availability or system behaviour is material. Identify the exact semantics of each event, including service accounts and automatic/background activity. Access alone cannot establish comprehension. |
| **9. Devices, monitors and physiological traces** | Relevant monitor trends and waveforms, ECG or CTG recordings, point-of-care analyser output, ventilator/infusion/defibrillator records, alarms, settings, calibration and maintenance records. | When physiological sequence, treatment delivery, alarms or device performance is in question. Verify device/patient linkage, clock behaviour and gaps. Preserve the original material; extraction or OCR is a derived representation. |
| **10. Operational and flow records** | Actual staffing/attendance/allocation and cover, workload and competing demands, bed management, transfer and transport tracking, theatre or procedure lists, queue states, retrieval coordination, service outages and equipment availability. | When examining opportunity, availability, transfer or competing work. Planned rosters are not actual availability; administrative timestamps may not mark physical movement or transfer of clinical responsibility. Seek only the contextual detail needed. |
| **11. Physical artefacts and environment** | Relevant equipment, labels, medicine containers, tubing, packaging and printed slips; contemporaneous photographs; layout and environmental information; relevant retained video where authorised. | When the physical arrangement or item identity could explain the episode. Preserve original items where possible. A later site visit or similar replacement item can aid understanding but is not direct evidence of the original conditions. |
| **12. Policies, technical instructions and specialist/contextual evidence** | Applicable incident-time policies, pathways, escalation arrangements, local order sets, equipment instructions and service agreements; relevant prior incidents/audits; biomedical or other expert examination; specialist or post-mortem findings where pertinent and available. | Policies and instructions provide expectations; prior incidents and audits provide context; later expert findings may explain mechanisms. Keep these uses distinct from direct evidence of the episode and from what participants knew then. |

### Preserve early; analyse proportionately

Prioritise preservation of evidence that could be lost or altered: device buffers, short-retention logs and recordings, message histories, original paper/thermal slips, relevant physical items, and the historical versions of amended records. Ask the responsible custodians about actual retention and overwrite behaviour rather than assuming a uniform retention period. Patient care and support remain the immediate priority.

Healthcare Excellence Canada recommends securing potentially relevant equipment, medicines/solutions, packaging, technology and recordings, and photographing items or the area where appropriate.[^4] Preservation should occur through authorised organisational processes, retain item identity and handling history, and keep continued patient care safe. Preserving material does not mean every preserved item needs exhaustive analysis.

### Request provenance and metadata with the content

For each obtained source, record:

- Source identifier, custodian, originating service/system and how it relates to the episode.
- Original/native artefact where available, plus the exported or derived version used for review.
- Author, observer or relevant account/device identity, distinguishing these roles.
- Meaning of each timestamp, timezone/offset, known clock corrections and precision.
- Relevant creation, signing, amendment, release, notification and access history.
- Scope and completeness of the extract, including filters, missing intervals and known retention losses.
- Date and method of collection, version/hash where practical, and transformations such as redaction, OCR or transcription.
- Links between copied/derived materials, so repeated records are not counted as independent observations.

Maintain a source register with a requested/received/unavailable/not-held/not-sought-with-reason state, the question each source could resolve, and consequential limitations. "No record located" is not automatically evidence that no action occurred.

### Questions to carry into the answer

- What is the core set for this particular episode, and which sources become relevant only after a gap is identified?
- Which evidence must be preserved now even if its later analysis is uncertain?
- What does each source directly record, and what inference would remain necessary?
- Does a source describe occurrence, documentation, system availability, communication, receipt, review, recognition or action?
- Are apparently corroborating sources independent, or copies of the same underlying observation?
- Which material describes events, which describes working conditions, and which provides a comparator or retrospective interpretation?
- What unavailable evidence prevents a stronger conclusion, and how will that limitation be shown?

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
[^10]: Queensland Health, [Best practice guide to clinical incident management](https://clinicalexcellence.qld.gov.au/sites/default/files/docs/resourses/clinicalincidentguide.pdf), second edition, January 2023, printed page 44, gathering information and creating a detailed sequence of events. The indexed primary-source excerpt was inspected on 2 December 2026; direct full-PDF retrieval failed. The excerpt supports the stated method only; full-document inspection or current local adoption is not claimed.
