# Pedigree diagrams in Mermaid: standards tracing, interoperability and synthetic large language model evaluation

**Author-review draft.** Proposed author: Dylan A. Mordaunt (ORCID 0000-0002-9775-0603). Provisional target: BMC Bioinformatics. Scientific evidence cut-off: 2 January 2027, 09:49 UTC. Author details and declarations await confirmation; the manuscript has not been submitted.

## Abstract

**Background:** A pedigree can look plausible while misrepresenting a supplied relationship or losing information during export. We developed a Mermaid plugin that keeps the family record separate from its notation, layout and analytical uses.

**Methods:** Five linked experiments used synthetic families to assess notation rules, software behaviour, comparison with other tools, data exchange and model interpretation. Each result was tied to the software revision tested. We compared 12 designed families across three drawing tools. Numerical projections were checked with independent oracles and kinship2 in R. Three fresh GPT-6 Astra Pro-labelled sessions answered fixed-choice questions about eight families. The model conditions were annotated image only, image with reading text, and canonical JSON. Failures, unsupported cases and later corrections were retained.

**Results:** Seventeen authored cases passed checks of a 12-rule notation subset, and all 14 selected production mutations were detected. The plugin and pypedigree passed their declared checks for all 12 comparison families; ped_draw passed eight. One graphical endpoint was assessed only for ped_draw, which limits comparison. Five supported analytical cases passed 48 numerical checks; one unknown-sex monozygotic case remained unsupported. A separate development implementation matched all 221 kinship-matrix cells across seven families. Each model condition scored 26/26 correct answers, with no critical misreads among 17 critical exposures. The scores were dependent and ceiling-limited, and the adjudicator's identity could not be established. A later browser run passed 189 of 225 tests and failed 36 font-size assertions, despite passing local tests.

**Conclusions:** The plugin provides testable guarantees for a defined subset of pedigree notation and data exchange. The evidence also identifies gaps in browser presentation, evaluation coverage and model-study provenance. The historical 0.3.2 beta has passed public-download and installation checks; the later 0.4 candidate remains under qualification. These synthetic studies do not establish complete notation conformance, clinical validity or human usability.

**Keywords:** pedigree; clinical genetics; Mermaid; interoperability; software testing; synthetic evaluation; large language models; reproducibility

## Background

A family history can be recorded as a clinical pedigree, a patient-relative history, a genealogy or a table for genetic analysis. These representations share people and relationships, but their meanings differ. A partnership does not establish genetic parentage. Gestation and gamete contribution may involve different people. An unknown finding differs from an absent finding. A two-parent table can support a useful calculation, provided the reduction and its losses are explicit.

The National Society of Genetic Counselors (NSGC) nomenclature is a major reference for human pedigree diagrams. The 2008 revision was followed by a 2022 resource on sex and gender representation and a 2025 correction concerning reproductive notation [1–3]. These practice resources require interpretation when implemented in software. A program that checks selected assertions should identify that subset and distinguish it from complete conformance.

Data exchange raises related problems. The Global Alliance for Genomics and Health (GA4GH) pedigree model, the Phenopackets Pedigree component, FHIR FamilyMemberHistory, GEDCOM and PLINK family tables have different purposes and information models [4–8]. Numerical analysis adds assumptions about founders, inheritance and missing parents. Even a correct relationship matrix cannot recover every assertion in the original family history.

Mermaid provides a text-to-diagram platform with a public extension interface [9]. We developed an optional pedigree plugin for this platform and asked how faithfully it preserves supplied meaning across source records, drawings and analytical exports. The evaluation addresses five questions: which notation rules are checked; which software faults and presentation failures are detected; how selected tools handle the same families; whether reduced exports and numerical projections preserve their declared meaning; and how a model reads different representations of the same artificial families. The study is a software and synthetic benchmark evaluation. It does not evaluate patients or clinical decisions.

## Implementation

### Source records, notation and display

The plugin stores people, unions, typed parentage, observations, reproductive events, sources and uncertainty in a versioned canonical record. It accepts schema versions 0.1.0–0.3.0; the evaluated candidate uses schema 0.3.0 and software version 0.4.0. Its application-profile version is a separate identifier and does not indicate a stable 1.0 software release.

Five contracts govern the output. Semantics records the supplied assertions. Notation defines expectations drawn from identified sources. Syntax controls accepted JSON and text statements. Layout places people and relationships. Presentation controls host measurement, identifiers, fonts, colours and exports. Keeping these contracts separate allows a valid source record to receive a notation warning without being rewritten.

The first evaluated notation profile contains 12 rules and seven result states: conformant, partial, unsupported, ambiguous, inapplicable, violation and not-assessed. Each diagnostic includes a rule identifier, source locator, record path, expected and observed values, and an explanation. The source-only check reports rendered geometry as unassessed. A second development profile contains 14 rules and uses a different report contract. These overlapping rule sets are reported separately. Their names, revisions and compatibility decision are listed in the supplement.

The terminology dictionary defines the meanings implemented by the plugin. It is not a formal ontology or an endorsement by a standards body. The source inventory also records genealogical, relationship and provenance specifications (Supplement S8). Inclusion in that inventory does not imply an implemented adapter or adoption of every assertion in a source.

### Identity, relationships and loss

Supplied identity, assigned-sex observations, display symbols and genetic contributions remain distinct. When a symbol conflicts with the selected notation profile, the program retains it and reports the conflict. It does not infer identity from age, pregnancy status or another relative's record. Free-text values outside the assessed vocabulary remain preserved and unassessed.

Proband and consultand are separate roles. A proband check requires an explicitly selected condition; missing information cannot imply that a person is unaffected. Carrier status is separate from manifestation. Donor and gestational-carrier markings require explicit assertions [3]. Social, foster, adoptive and gestational relationships do not become genetic edges. Alternative parentage remains a set of source-linked hypotheses until the caller selects a scenario for analysis.

The schema does not yet admit distinct legal or guardian parentage. Such input is rejected rather than mapped to a different relationship. Other limits include an unimplemented frozen-embryo-storage glyph and unassessed arbitrary identity text. Project extensions, such as differentiated missingness and alternative relationships, are identified as project choices.

Reduced exports carry a field-level loss record and, where required, an explicit canonical sidecar. A sidecar allows restoration of the supplied record; it does not authenticate that record. GEDCOM BIRTH, partnership labels and family membership are insufficient to infer genetic parentage. A drawing, genotype matrix or relatedness matrix is not a substitute for the full source pedigree.

### Host integration and disclosure

The plugin uses Mermaid 13's public parse, layout and rendering path [9]. Its tests distinguish standalone rendering from native host behaviour, including text measurement, child identifiers, admitted frontmatter, themes and fonts. Strict TypeScript checks cover the production JavaScript and public declarations. Runtime validation remains necessary for unknown input.

SVG exports may contain visible labels, a reading alternative, titles, descriptions, accessible-label text and canonical metadata. The disclosure policy covers all these channels. Hiding a glyph or text block does not remove the underlying information. The standalone tools admit declared synthetic input; a clinical embedding application would need its own governed admission policy.

## Methods

### Design, data and version control

This study used authored artificial families and public fixtures with documented synthetic provenance and reuse rights. No patient records, specimens, real-family datasets or recruited human readers were included. Human author review is distinct from the computational observations reported here.

The five experiment streams belong to one programme in Conductor Track 18. The versioned protocol, 30 project requirements, amendments, source versions, expected answers and original outputs are retained. Software development continued during the programme, so each result is tied to its tested revision. The historical beta, integrated scientific candidate, later native candidate and combined compatibility candidate are separate objects (Table 1 and Supplement S1). Test counts are not pooled across them.

The case sets were selected to exercise specified features, not sampled from a clinical population. No power calculation was found in the retained design records, and no population sample-size claim is made. Family templates are the relevant unit for related variants and paired model conditions. A record created after an execution does not establish prospective registration. The supplement distinguishes preparation freezes, response freezes, corrections and later audits, including requirements that remain unmet.

### E1: notation and source inventory

We compared a defined inventory of 18 standards, terminology and reference families and 13 software entries. The inventory records purpose, source version, licence, code lineage, fixture provenance and execution status. It is a structured source comparison, not an exhaustive systematic review.

The 12-rule profile contains eight NSGC-linked rules and four project rules. Seventeen authored cases cover positive, negative, missing and conflicting assertions. Their expected outcomes were written separately from the machine-readable rule list. The 14-rule development profile contains ten NSGC-linked rules, one GA4GH-linked rule and three project rules. Neither count represents complete NSGC coverage. The dedicated E1 execution was a confirmatory run of existing development tests. Earlier red/green development runs were unblinded; separately written expectations do not constitute an independent clinical reference standard.

Public examples were admitted only when asset-level provenance and rights were established. The pypedigree repository identifies its fixtures as synthetic [10]. Fictional Pedixplorer examples, constructed pedMermaid examples and fictional pedtricks examples were assessed separately. Real pedigrees, uncertain-provenance fixtures and restricted datasets were excluded. Software licences were not assumed to cover every bundled image or dataset.

### E2: generated tests, selected faults and presentation

Six authored topology groups each contain 16 people: deep, wide, paired, consanguineous, multiple-union and alternative-parentage families. Eight fixed seeds per group vary labels and declaration order, yielding 48 related variants. The suite contains 48 generated/metamorphic groups, 48 grammar groups and six native rendering groups. It includes 384 malformed grammar perturbations and 288 invalid canonical perturbations.

Checks cover round trips, line endings, declaration order, identity-preserving renaming, relation endpoints, finite geometry, source immutability and explicit rejection. Independent review found two weak oracles: one trusted the renderer's returned child identifier, and another did not compare normalised renamed output. The corrected checks bind edges to the canonical relation and compare inverse-normalised rows and geometry. Canvas-size equivalence is outside that comparison. Both the weaker pass and the discriminating counterexamples are retained.

The mutation experiment specified 14 production-code substitutions, including two controls for the revised oracles. Each mutation was tested in an isolated source copy after the selected test passed on unmodified code. A detected fault required valid syntax and the specified assertion or domain failure. Survivors, invalid substitutions, timeouts and setup failures remained reportable categories. This measures sensitivity to selected faults, not all possible mutations.

Coverage floors were fixed at 90% for lines, 85% for branches and 95% for functions. Browser tests used the recorded hosted Chromium environment and were designed to assess the declared font, theme, viewport, CSS-zoom, identifier, contrast and print-media scope. Results distinguish completed checks from assertions not reached after the font-size failures. CSS zoom and print-media checks do not reproduce native zoom, physical printing or screen-reader use. An exploratory standalone scalability series used wide and deep families of 10, 25, 50, 100 and 200 people, with three fresh-process repetitions per topology–size combination and two 201-person rejection controls. Host details and resource definitions are in Supplement S2.

### E3: software comparison

Twelve authored families, containing 5–13 people, were split into six common and six boundary cases. The comparison used the plugin's recorded 0.3.2 source, pypedigree 1.0.1 and a pinned ped_draw revision [10,11]. Each of 36 case-by-tool slots had three cold-process attempts, with a 30-second command limit.

Common checks assessed parsed people, relationships and findings, positive finite SVG dimensions, expected glyphs and coincident person centres. Explicit layout aliases could not create additional people. An additional rendered-genetic-edge check was available only for ped_draw. The overall declared-check totals therefore include an asymmetric endpoint and cannot support a general graphical ranking. Runtime includes startup and adapter work. Process memory is the largest observed individual-process resident set size, not a sum across the Python and Graphviz subprocesses used by ped_draw.

A scoring adapter initially miscounted pypedigree's explicit aliases. After independent review, the scorer was corrected and all 12 pypedigree cases were rerun without changing the comparator. The initial scores remain recorded as scorer errors. The integrated 0.4 candidate later repeated its own 12 cases and 36 invocations; those results do not replace the original comparative timing cohort.

Preparation for a broader comparison prioritises pedMermaid, pypedigree, pedigreejs and Pedixplorer. It includes family-topology deduplication and planned common-task and full-capability comparisons. No new holdout had been admitted and no expanded comparison had executed by the evidence cut-off. Preparation counts are reported separately in Supplement S3.

### E4: data exchange and numerical checks

The first analytical route requires explicit diploid-autosomal inheritance, unrelated non-inbred founders, unrelated unobserved missing parents and acknowledgement of reduction. It constructs a genetic directed acyclic graph from admitted explicit relationships and selected hypotheses. Parental roles use supplied assertions or checked external mappings; unmapped sex remains unknown and is reported as a loss. Social and gestational edges are excluded with source-linked reasons.

Six small canonical fixtures were assessed. Five supported projections were passed to unchanged pinned kinship2 functions in R 4.5.0 [12], using absolute tolerance 1e-12. The unknown-sex monozygotic case was retained as unsupported. Expectations covered 19 kinship entries, 14 inbreeding values and 15 structural properties. These quantities describe pedigree-expected relatedness, not relatedness estimated from genotypes.

A second route requires complete two-parent-or-founder records and explicit founder, inheritance, monozygotic-sharing and scenario assumptions. Its independent oracle enumerates founder-allele transmissions instead of reproducing the production recurrence. Seven development families contain 1, 3, 4, 5, 9, 5 and 8 people: 221 ordered matrix cells and 1,189 transmission configurations. Results were compared with an unchanged CRAN kinship2 1.9.6.2 installation [15]. Replaying these families on a later source tests applicability to that source; it does not create a new cohort.

Two distinct synthetic genomic examples tested subject, sample, genotype, phenotype, assembly and provenance links. The first contains five people, five samples, two artificial variants and ten unphased genotypes. The second contains three people, three samples and one variant. Categorical FAM and the Phenopackets Pedigree component were tested only for their declared subsets, with explicit losses and restoration sidecars. Whole Phenopackets, genotype-bearing PED/MAP, FHIR and GEDCOM support cannot be inferred from these tests.

### E5: model interpretation

Eight connected artificial families contain 8–9 people and 26 fixed multiple-choice questions, including 17 prespecified critical items. The smaller exposed interpretation pack and trio pilot were development material. The eight new graphs cannot be isomorphic relabellings of those smaller graphs, although their pedigree concepts may occur in model training. Separation from every E3 and generated-test topology has not been established.

Three fresh agent sessions with no inherited conversation received each family once. Assignment rotated annotated-image-only, image-plus-reading-text and canonical-JSON conditions across readers and families. Each condition and each reader had 26 question exposures. Seed 20270102 permuted written choices and case order; it did not select cases after observing performance.

Both image conditions used identical 1,800-pixel-wide PNGs. The preparation removed designated reading and nonvisual metadata from native SVGs, cropped at the recorded reading-group boundary and removed PNG text/EXIF metadata. Ordinary labels and legends remained visible. The reading condition added text extracted from the actual production reading alternative. A preparation defect was corrected before the final freeze, and two successful preparations yielded identical final stimuli. The freeze covers 111 files, prompts, allocation and method.

Readers were instructed to use only assigned files, view assigned images, and avoid answer keys, peer responses, repository browsing and internet sources. Each question allowed one of three choices or abstention. No retries or consensus were permitted before the three original responses were frozen. Instructions and fresh-session configuration document intended blinding; a complete access trace was unavailable, so adherence was not independently established.

The exposed model label was GPT-6 Astra Pro. Backend provider, immutable revision, sampling and reasoning settings were not exposed; confidence fields were null. No training or fine-tuning was performed for this experiment. Sixteen image-case exposures have matching reader and session-final viewing attestations, but no independently exported image-tool transcript. Tokens, model-inference latency and attributable per-response cost were not recorded. The exact prompts, response schema, assignments and unavailable fields are listed in Supplement S4.

### Scoring, statistical analysis and review

The unchanged scorer classifies every planned E5 slot as correct, incorrect, abstained, missing, invalid or unsupported input. A critical misread is an incorrect, non-abstaining choice on a critical item. Missing answers stay in the planned denominator. We report counts, family-level scores and within-family paired differences. The purposively authored cases and correlated model sessions do not support population confidence intervals or a clinical superiority or equivalence test. No confidence calibration was attempted because no confidence values were supplied.

Original submissions were frozen before scoring. A later review and adjudication record could identify defects but could not replace the original answers or denominator. A distinct adjudicator session or model was not identified, and the records do not establish the programme's separate three-blinded-scoring-submission requirement. Accepted dependency receipts and an execution-slot allocation were also missing. These gaps are explicit protocol-acceptance limits.

Agent panels reviewed engineering, evidence integrity and claim scope. They are not human clinical reviewers. ChatGPT agents also assisted with code, testing, source research and writing; their use is declared separately from their role as experimental readers. For E5 reporting, we used the evaluation and categorical-output modules of TRIPOD-LLM [16], with adapted transparency checks from CHART [17] and MI-CLAIM-GEN [18]. Supplement S7 maps the applicable items, complementary computational and statistical guidance, exclusions and unresolved evidence. The pedigree software is intended for research inspection by developers and domain researchers. No model-based clinical decision service or autonomous care pathway was evaluated.

## Results

### E1–E2: conformance and software behaviour

All 17 authored cases passed for the 12-rule profile, and all seven diagnostic states were expressible. Source-only assessment did not inspect rendered geometry or establish complete notation conformance. Legal/guardian parentage remained unsupported, leaving the corresponding programme requirement incomplete.

Table 1 separates local suites by source. The later native candidate passed its local suite and installed-consumer checks, but its hosted browser run passed 189 of 225 cases and failed 36 font-size assertions. The first failure found both 12px and 14px labels where 12px was expected. Later assertions and attachments were not reached in those cases. Source inspection suggests that a fixed-size proband marker was included with theme-sized person labels; confirmation and a targeted repair remain required.

**Table 1. Source-specific local qualification.** Coverage is line/branch/function percentage. These rows are separate executions and are not pooled. Full commit identities and unsuccessful attempts are in Supplement S1.

| Source | Node tests passed | Coverage (%) | Public / production types | Scope |
| --- | ---: | --- | --- | --- |
| Integrated scientific candidate, `5b1849dd` / oracle `9c212b54` | 625/625 | 99.82 / 97.61 / 99.17 | Pass / pass | Original integrated E1–E5 applicability source |
| Later native candidate A, `74956721` | 631/631 | 99.82 / 97.61 / 99.17 | Pass / pass | Includes six release-automation tests; separate browser result: 189 passed, 36 failed |
| Standards/interchange candidate B, `e731a602` | 521/521 | 99.80 / 97.33 / 98.50 | Pass / 685 diagnostics in the full production check | Three new modules had zero diagnostics; the older full-production baseline remained failed |
| Combined compatibility candidate, `c1293567` | 664/664 | 99.84 / 96.95 / 98.86 | Pass / pass | Nine installed-consumer outcomes; current receiving remains separate |

All 102 amended generated/native groups passed. All 14 selected mutations had passing unmodified baselines, valid syntax and detected faults. Thirteen detections were assertion failures and one was the permitted domain failure after a mutation admitted a non-genetic edge. There were no survivors, timeouts, invalid substitutions or setup failures. The 14 mutations used 13 unique named tests.

The generator did not cover the full required feature/stress matrix. The standalone resource study completed 30 measurements and rejected both over-limit controls. At 200 people, output extents reached 83,108 × 49,694 SVG coordinate units for the wide family and 680 × 110,593 for the deep family, including the reading alternative. Finite output did not establish readable single-page presentation. Complete runtime and memory results are in Supplement S2.

### E3: comparison with two drawing tools

The plugin and pypedigree passed the declared checks for all 12 family templates after correction of the pypedigree alias-scoring error. ped_draw passed eight (Table 2). Three slots failed checks and one case timed out in all three attempts. Its first-cousin case exceeded the command limit; another case passed common semantic/glyph checks but failed the additional rendered-edge check. A successful limited check did not establish the absence of every visual overlap.

**Table 2. Original comparison of 12 designed family templates.** The templates contain 13 family-ID instances. Totals include a rendered-edge endpoint available only for ped_draw and therefore do not rank graphical quality on identical endpoints.

| Tool | Common family templates | Boundary family templates | Case templates passing declared checks |
| --- | ---: | ---: | ---: |
| Clinical pedigree plugin | 6/6 | 6/6 | 12/12 |
| pypedigree | 6/6 | 6/6 | 12/12 |
| ped_draw | 6/6 | 2/6 | 8/12 |

The original design scheduled 108 attempts across 36 slots. It retained 105 completed attempts and three timeouts. The initial pypedigree alias-scoring errors are reported as evaluation defects, not comparator defects. Timing and process-memory measurements describe the tested pipelines and do not establish general speed or memory superiority. The broader four-priority-comparator programme remained unexecuted.

### E4: preservation and numerical agreement

The integrated candidate passed 86 projection/identity checks: 54 original projection checks, two aggregate-identity rejections and 30 sidecar/interchange checks. Five supported cases passed all 48 R numerical/structural checks; the sixth remained unsupported. Review had found that an earlier candidate treated an aggregate sibling glyph as one analytical person. The repaired implementation rejected that projection. The first attempted regression fixture failed at an earlier canonical boundary and is retained separately from the corrected test.

The second analytical route matched all seven families and 221 matrix cells, with maximum absolute error zero at tolerance 1e-12. Additive-relationship and inbreeding checks also matched. Re-execution on the combined candidate gave the same result. Its earlier 192 MiB heap-limit failure remains recorded; the complete suite passed with 512 MiB and one worker. The original B production-type failure is retained against its older source.

The five-person genomic example preserved the supplied sample, genotype and provenance links and matched four specified allele-compatibility facts without inferring phase or pathogenicity. The separate trio example correctly rejected four linkage counterexamples and matched two segregation cases. Both are development fixtures and remain excluded from future holdout scoring.

The supported exchange scope is explicit (Table 3). A numerical counterexample also showed the limit of inverse reconstruction: a parent–child pair and a full-sibling pair both gave the two-person kinship matrix `[[0.5, 0.25], [0.25, 0.5]]`. Their source relationships differ despite the identical reduced matrix.

**Table 3. Data-exchange scope at the evidence cut-off.** Candidate capabilities are not silently attached to an older public interface.

| Representation | Evaluated scope | Limit |
| --- | --- | --- |
| Canonical JSON and pedigree text | Exact round trips for represented assertions | Unsupported legal/guardian kinds remain rejected |
| Categorical FAM | Six-column family table with loss acknowledgement | No genotype-bearing PED/MAP claim |
| Quantitative FAM | Separate named-profile candidate with measurement, unit, missingness and provenance sidecars | Compatibility receiving remains open |
| Phenopackets Pedigree component | Explicit identity/enum mapping and losses; B pins component 2.0.0 | No whole-Phenopackets or executed 2.0.2 claim |
| FHIR FamilyMemberHistory / draft pedigree guide [6,14] | Source and mapping assessment | No qualified runtime adapter |
| GEDCOM / GEDCOM X [7,13] | Semantic assessment | BIRTH and family association do not prove genetic parentage |

### E5: model responses

Each representation condition scored 26/26 correct choices, with zero critical misreads among 17 critical exposures (Table 4). All 24 family-by-condition scores were all-correct. There were no incorrect, abstained, missing or invalid responses in the 78 planned exposures, and no post-submission answer changes. Paired observed differences were zero.

**Table 4. Descriptive model-interpretation results.** Three fresh sessions share one exposed model family. Questions, families and condition scores are dependent.

| Condition | Correct / planned | Critical misreads / critical exposures | Missing, invalid or abstained |
| --- | ---: | ---: | ---: |
| Annotated image only | 26/26 | 0/17 | 0 |
| Image plus actual reading text | 26/26 | 0/17 | 0 |
| Canonical JSON text | 26/26 | 0/17 | 0 |

A separate recount verified all 78 classifications, 51 critical exposures and 26 source/key meanings. Replaying the unchanged scorer reproduced all stable analysis fields; only replay timestamps and the timestamp/path-dependent freeze hash changed. Readers were not rerun. No material scoring finding changed the primary result, but this does not resolve the missing adjudicator identity, access trace or admission evidence.

### Evidence availability and distribution

The existing offline adapter connected the documentary claims to Align and repository-standards evidence without adding a renderer dependency. The retained producer/adapter checks passed within their declared contracts and created zero trusted reviewers and zero reviewed assertions. Digest agreement is evidence of byte correspondence, not scientific or clinical approval.

The historical 0.3.2 beta was published as a GitHub prerelease. Independent anonymous downloads of all three assets matched their recorded hashes, and the downloaded package passed all nine installed-consumer outcomes on the third attempt. Two earlier offline-cache failures remain in the record. This establishes distribution of that beta only. The later candidate still has open receiving and evaluation gates; npm publication, journal submission and clinical deployment have not occurred.

## Discussion

The plugin makes a useful distinction between preserving a family record and judging its notation. A supplied symbol may conflict with a selected convention while remaining a faithful record of what was entered. Reporting that conflict without changing the source allows a user to inspect it. Separate geometry checks are still needed to determine what was drawn.

Explicit reduction is equally important for analysis. A two-parent table can support a kinship calculation while losing social, gestational or uncertain relationships. The sidecar tests show how a reduced export can remain linked to its fuller source. The identical matrices for different relationship types explain why the source graph must be retained even when numerical agreement is exact.

Several failures arose in the evaluation itself. Alias accounting initially made pypedigree appear to fail. One regression fixture exercised the wrong boundary. A geometry oracle could accept a self-consistent but incorrect child identifier. The later browser failure may involve the roles of text elements selected by the test. These examples require different repairs, and retaining the unsuccessful attempts makes the resulting claims easier to assess.

The perfect model scores have limited reach. The cases were authored, the questions offered three choices, and the images retained labels and legends. All sessions used the same exposed model family. The result describes performance on this instrument and cannot estimate clinical error or establish equivalence between modalities. The reading-text condition also supplies additional information, so a future difference would concern the complete representation, not vision alone. Missing model settings and image traces further limit exact response reproduction.

Coverage remains incomplete. The generated tests do not span the full feature/stress matrix; only two drawing comparators were executed; broader source-locator reconciliation and some notation constructs remain open. The large output dimensions and failed font assertions show why passing local tests is insufficient for practical presentation. Human interpretation, assistive-technology use, physical printing and clinical workflows were not evaluated. No patient, equity or service-outcome benefit is inferred.

The next computational work is defined: resolve the native presentation failure, complete source-specific host and resource qualification, admit family-template-separated holdouts, execute the expanded comparisons, and establish the remaining model-study roles and provenance. Those results can extend this single publication programme. They require new, dated evaluation records and cannot be retroactively supplied by editorial changes.

## Conclusions

The plugin preserves a versioned family record, reports bounded notation conflicts and records losses during analytical export. Synthetic tests support these specific functions and expose unresolved presentation and evaluation problems. The historical beta is available for research review; broader conformance, clinical validity and human usability remain unestablished.

## Availability and requirements

| Item | Description |
| --- | --- |
| Project | rcagent Mermaid clinical pedigree diagrams |
| Home page | https://github.com/edithatogo/rcagent/tree/a5a25bfcbaf8baeefa067979de33f6b45d623039/packages/mermaid-clinical-diagrams |
| Published artifact | https://github.com/edithatogo/rcagent/releases/tag/mermaid-clinical-diagrams-v0.3.2 |
| Evaluated candidate | Version 0.4.0; exact experimental revisions in Supplement S1 |
| Language | JavaScript, with TypeScript declarations and implementation checks |
| Runtime | Candidate package declares Node.js ≥24.24.0 and Mermaid/core 13.0.0; use each source's lockfile |
| Operating environment | Node.js and the recorded hosted Chromium environment; qualification is source- and environment-specific |
| Research dependencies | Python and R/comparator runtimes are separately pinned in the experiment manifests |
| Licence | Apache-2.0 for the project; third-party comparators and assets retain their own terms |
| Non-academic use | No additional project restriction beyond the applicable licences |

## Abbreviations

API, application programming interface; DAG, directed acyclic graph; FAM, PLINK family-information file; FHIR, Fast Healthcare Interoperability Resources; GA4GH, Global Alliance for Genomics and Health; JSON, JavaScript Object Notation; NSGC, National Society of Genetic Counselors; PNG, Portable Network Graphics; RSS, resident set size; SVG, Scalable Vector Graphics.

## Declarations

### Ethics approval and consent to participate

All study families were artificial. No human participants were recruited, and no patient records or real-family datasets were analysed. Agent sessions are computational observations. No ethics approval or waiver is claimed. If an institution or journal requires a formal determination for this design, it remains a submission requirement; no approval identifier has been invented.

### Consent for publication

The study contains no real-person case details or patient images requiring consent for publication. Human authorship and approval of the final manuscript remain separate requirements.

### Availability of data and materials

The protocols, synthetic inputs, exact model responses, analysis code, failed attempts, source-object bundle, rights records and artifact manifests are available in the [versioned programme repository](https://github.com/edithatogo/rcagent/tree/a5a25bfcbaf8baeefa067979de33f6b45d623039/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102). Supplementary materials identify each experiment's source and rerun procedure. The public release provides the historical beta and its distribution/review manifests. No permanent archival DOI or accepted later-candidate release is claimed. Protected publisher figure plates and real-family datasets are not redistributed.

### Competing interests

The proposed author owns the software project being evaluated. A complete financial and non-financial competing-interest declaration awaits author confirmation; no absence-of-interests declaration is inferred.

### Funding

No new paid model provider or registry expenditure was authorised for this programme. The final funding statement and any funder's role await author confirmation.

### Authors' contributions

The final human author list, affiliations, corresponding address and contributor roles await confirmation. AI systems are not listed as authors, and no unobserved human review or approval is attributed.

### Patient and public involvement

No patient or public participants were recruited. Any informal involvement in design, interpretation or dissemination is not established by the retained records and requires author confirmation. Absence of recruitment is not evidence that no informal involvement occurred.

### Acknowledgements

Any named human acknowledgement and permission to name that person will be confirmed before submission. The software and standards sources used in the evaluation are cited below and in the supplement.

### Artificial-intelligence use

ChatGPT agents assisted with implementation, testing, source inventory, analysis checking, writing and editorial review. Three fresh GPT-6 Astra Pro-labelled sessions also supplied the E5 responses described in Methods. The editorial revision used the same exposed assistant family and textstat 0.7.13 for descriptive readability checks. No new model-reading experiment was performed during editing. Exact backend revisions and some settings were unavailable and have not been reconstructed. Pedigree stimuli were rendered by the software from artificial records; they were not generated as photorealistic images. Human verification of the manuscript, references, interpretation and final submission remains required.

## References

1. Bennett RL, French KS, Resta RG, Doyle DL. Standardized human pedigree nomenclature: update and assessment of the recommendations of the National Society of Genetic Counselors. J Genet Couns. 2008;17(5):424–433. https://doi.org/10.1007/s10897-008-9169-9
2. Bennett RL, French KS, Resta RG, Austin J. Practice resource-focused revision: Standardized pedigree nomenclature update centered on sex and gender inclusivity: A practice resource of the National Society of Genetic Counselors. J Genet Couns. 2022;31(6):1238–1248. https://doi.org/10.1002/jgc4.1621
3. Steinhaus French K, Bennett R, Resta R. Correction to: Practice resource-focused revision: Standardized pedigree nomenclature update centered on sex and gender inclusivity: A practice resource of the National Society of Genetic Counselors. J Genet Couns. 2025;34(2):e2020. https://doi.org/10.1002/jgc4.2020
4. Global Alliance for Genomics and Health. Pedigree conceptual model and documentation. Pinned source and version-label distinctions are retained in the standards registry. https://www.ga4gh.org/product/pedigree/ ; https://pedigree.readthedocs.io/en/latest/pedigree-model.html
5. Global Alliance for Genomics and Health. Phenopackets v2: Pedigree component. https://phenopacket-schema.readthedocs.io/en/latest/pedigree.html
6. HL7 International. FHIR R5 FamilyMemberHistory, version 5.0.0. https://www.hl7.org/fhir/R5/familymemberhistory.html
7. FamilySearch. FamilySearch GEDCOM 7 specification, inspected version 7.0.18. https://gedcom.io/specifications/FamilySearchGEDCOMv7.html
8. PLINK. PLINK 1.9 file-format reference: FAM and PED. https://www.cog-genomics.org/plink/1.9/formats
9. Mermaid contributors. Mermaid 13 architecture and public pipeline contract. https://github.com/mermaid-js/mermaid/tree/mermaid%4013.0.0
10. Bourgeron laboratory contributors. pypedigree 1.0.1, pinned revision 3254662e3a0e8b05751e736911ad50a76d54848c. https://github.com/bourgeron-lab/pypedigree/tree/3254662e3a0e8b05751e736911ad50a76d54848c
11. Velinder M and contributors. ped_draw, pinned revision ebd8bee87f5228452c541d50162741f7d71abde3. https://github.com/mvelinder/ped_draw/tree/ebd8bee87f5228452c541d50162741f7d71abde3
12. kinship2 contributors. kinship2 development source, pinned revision 4fd94a14fd334a375788974d8cee6e5b86c923fb. https://github.com/mayoverse/kinship2/tree/4fd94a14fd334a375788974d8cee6e5b86c923fb
13. FamilySearch. GEDCOM X specification set, pinned revision ab9004050704c5eed5a79dabf298f5edc09f98d8. https://github.com/FamilySearch/gedcomx/tree/ab9004050704c5eed5a79dabf298f5edc09f98d8
14. Global Alliance for Genomics and Health. Draft FHIR pedigree implementation guide, inspected version 0.1.0 on FHIR 4.0.1. https://ga4gh.github.io/pedigree-fhir-ig/
15. kinship2 contributors. kinship2, version 1.9.6.2. CRAN source archive; exact tarball identity and executed R environment in Supplement S5. https://cran.r-project.org/src/contrib/Archive/kinship2/kinship2_1.9.6.2.tar.gz
16. Gallifant J et al. The TRIPOD-LLM reporting guideline for studies using large language models. Nature Medicine. 2025. https://doi.org/10.1038/s41591-024-03425-5. Official checklist: https://www.tripod-statement.org/wp-content/uploads/2025/01/TRIPOD-LLM-Checklist.pdf
17. The CHART Collaborative. Reporting guideline for chatbot health advice studies: the Chatbot Assessment Reporting Tool (CHART) statement. BMJ Medicine. 2025;4:e001632. https://doi.org/10.1136/bmjmed-2025-001632
18. Miao BY et al. The MI-CLAIM-GEN checklist for generative artificial intelligence in health. Nature Medicine. 2025;31:1394–1398. https://doi.org/10.1038/s41591-024-03470-0

The supplementary source inventory retains the full inspected standards, software and dataset records, version pins, licence evidence and exclusions. The claim map links experimental results to their supporting artifacts.
