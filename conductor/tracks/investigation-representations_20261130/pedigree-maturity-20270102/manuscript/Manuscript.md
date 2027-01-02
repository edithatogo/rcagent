# Standards-traceable pedigree diagrams in Mermaid: specification, interoperability and computational interpretation

**Author-review manuscript, 2 January 2027.** One consolidated report of E1–E5. Target journal: BMC Bioinformatics, subject to author approval and editorial assessment. Proposed author: Dylan A. Mordaunt, ORCID 0000-0002-9775-0603. Final affiliations, corresponding address, funding, competing-interest statement and authorship contributions require author confirmation. No journal submission has been made.

**Receiving reconciliation:** Historical experiments below remain bound to their
recorded inputs. The candidate receiving design selects the 14-rule
`nsgc-2025corr-source-assertions` revision 1 contract and keeps two explicitly
different analytical profiles. A separate standards/interchange development
cohort is reported alongside the original E1–E5 programme. These revisions do
not turn predecessor tests, a local draft or planned experiments into
combined-source qualification. The final receiving commit, hosted outcomes and
public release must be inserted from verified receipts before submission.

## Abstract

**Background:** Clinical pedigrees combine family relationships, clinical observations and a visual notation that changes over time. A diagram can preserve its supplied data while conflicting with a notation convention, and a visually plausible pedigree can lose meaning during exchange. We developed and evaluated an optional Mermaid clinical pedigree plugin that separates these concerns.

**Methods:** A versioned application profile distinguishes semantics, notation, syntax, layout and presentation, retaining canonical schema 0.3.0. Five linked synthetic experiments examined bounded standards assertions, generated and mutation testing, software comparison, analytical/interchange fidelity and blinded machine interpretation. Protocols, case assignments, literal answers and analysis methods were frozen before their corresponding evaluations; amendments and unsuccessful attempts were retained. A 12-family comparison used pinned pypedigree and ped_draw implementations. Analytical projections were checked against hand-derived expectations using actual pinned kinship2 functions in R. Three fresh sessions from the same exposed model family read eight newly authored families in counterbalanced image-only, image-plus-reading and canonical-text conditions.

**Results:** The historical integrated scientific input passed 625 Node tests, with 99.82% line, 97.61% branch and 99.17% function coverage. All 14 selected production mutations were detected after passing unmodified baselines. The plugin and pypedigree passed their declared checks for all 12 comparison families; ped_draw passed eight, with three check failures and one timeout case. A rendered-edge endpoint was available only for ped_draw, limiting graphical comparison. The historical integrated scientific input passed 86 projection/identity checks and 48 numerical checks across five supported analytical cases; an unknown-sex monozygotic case remained unsupported. A separate complete-parent development profile matched 221 kinship cells across seven synthetic families using an unchanged installed CRAN reference and 1,189 enumerated transmission configurations. Each interpretation condition returned 26/26 correct choices and zero critical misreads among 17 critical exposures. These dependent, ceiling-limited machine observations do not establish equivalence or human usability.

**Conclusions:** Versioned, nondestructive conformance diagnostics and explicit loss accounting can make a pedigree renderer's guarantees reviewable. The resulting software and evidence support a bounded research beta, not complete NSGC certification or clinical validation. Remaining limitations include legal/guardian semantics, large-diagram readability, broader host and assistive-technology assessment, and owner clinical assessment.

**Keywords:** pedigree; clinical genetics; Mermaid; interoperability; software verification; synthetic evaluation; family history; reproducibility

## Background

Family history is represented through several overlapping systems: clinical pedigree notation, patient-relative health histories, genealogical records and computational genetics tables. Their shared use of people and relationships does not make their meanings interchangeable. A partnership does not itself establish genetic parentage; gestation and gamete contribution can involve different people; an unknown observation differs from an absent observation. Reducing these distinctions to a two-parent table can be useful, but it is a transformation that requires a declared purpose and an explicit account of information loss.

The National Society of Genetic Counselors' nomenclature provides a major reference for human pedigree diagrams. Its 2008 revision was followed by a focused 2022 resource addressing sex and gender representation and a 2025 correction concerning reproductive notation and the ectopic-pregnancy symbol [1–3]. These are practice resources, not executable software schemas or certification programmes. A renderer therefore needs an explicit interpretation of the applicable editions, and its implementation should distinguish a supported assertion from a complete claim of standards conformance.

The interoperability landscape presents a different set of contracts. GA4GH's pedigree conceptual model, the reduced Pedigree component in Phenopackets, HL7 FHIR FamilyMemberHistory, GEDCOM and PLINK's family formats serve different purposes [4–8]. The numerical interpretation of a pedigree additionally requires assumptions about inheritance, founders, missing parents and special relationships. Neither a drawing nor a reduced relationship matrix uniquely recovers all of the original clinical assertions.

Mermaid provides a useful text-to-diagram environment, but a clinical pedigree extension must do more than translate family records into a generic graph. It must preserve supplied meaning, reject malformed records, place typed relationships consistently, provide accessible alternatives, and disclose source data retained in exports. We report one integrated specification and evaluation programme for an optional clinical pedigree plugin. The contribution is a traceable connection between these contracts and executed evidence. It is not a claim that a large test count, an agent consensus or a successful render establishes clinical safety.

## Implementation and specification

### Separate contracts for meaning and appearance

The implementation retains a versioned canonical record for people, unions, typed parentage, observations, reproductive events, sources and uncertainty. It supports the existing schema versions 0.1.0–0.3.0; the evaluated candidate uses implementation version 0.4.0. The original application-profile version 1.0.0 and the selected receiving source-assertion profile revision 1 are separate identifiers; neither designates a 1.0 software release.

The specification separates five layers. Clinical semantics records what was supplied, without asserting its truth. Notation describes source-derived symbol expectations. Syntax controls admitted JSON and `pedigree-beta` statements. Layout governs deterministic generation, ordering and routed relationships. Presentation covers native host measurement, identifiers, fonts, themes, exports and accessibility. A result at one layer cannot certify the others.

The original scientific input exposed `source-preserving-canonical-v1` and `nsgc-2025corr-assertions-v1`. The receiving candidate deliberately supersedes those unreleased conformance identifiers with one source-assertion profile, `nsgc-2025corr-source-assertions` revision 1; structural validity remains available through the canonical validator. Current diagnostics require export admission because they disclose source values. Invalid canonical input is rejected before notation assessment. Rendered geometry and clinical truth remain unassessed by this operation. Historical report identities are preserved rather than relabelled as the new profile.

The original machine-readable profile defines 12 rules and a small terminology dictionary; the selected receiving contract defines 14 rules: ten NSGC-linked, one draft GA4GH-linked and three project rules. Both distinguish conformant, partial, unsupported, ambiguous, inapplicable, violation and not-assessed. The current report separates rule and programme requirement identifiers and binds each diagnostic to profile revision, exact source locator, record path, expected and observed values, severity, reason and preservation action. Diagnostic counts can repeat a rule across records and are not nomenclature-coverage denominators. The terminology documents bounded implemented meanings and is not a new formal ontology. External ontological axioms are not silently imported as closed-record validation rules.

### Preserving distinctions and declaring deviations

Supplied identity information, assigned sex, display symbols and genetic contribution remain separate. A symbol conflicting with the selected notation profile is retained and diagnosed, rather than overwritten. The project intentionally does not infer sex/gender alignment from the contextual assumptions discussed for some children, pregnancies or relatives in the 2022 resource. Free-text values outside the assessor's bounded identity vocabulary remain preserved; the current assertion profile marks them ambiguous. Special pregnancy-outcome glyphs are assessed separately from the ordinary-symbol gender comparison.

Proband and consultand are independent roles. A proband-premise check requires an explicitly selected clinical condition; missing or uncertain information cannot be treated as global unaffectedness. Carrier status remains distinct from manifestation. Gestational-carrier and donor markings require explicit assertions, reflecting the 2025 correction [3]. Typed social, foster and adoptive relations do not silently become genetic edges. Alternative parentage remains represented as uncertain, source-linked hypotheses until a caller explicitly selects or excludes a hypothesis for analysis.

The canonical schema does not currently admit distinct legal or guardian parentage. Such input is rejected rather than aliased to adoption or a general social relation. This is an implementation gap against the original programme requirement that included legal assertions. Other declared limits include a frozen-embryo-storage glyph, arbitrary identity-text translation, complete nomenclature certification and clinical inference. Project extensions, including differentiated missingness and temporal or alternative relationships, are identified as extensions rather than attributed to NSGC.

### Native rendering, typing and disclosure

The native integration uses Mermaid 13's public rendering path and supplied context. Repairs address host text measurement, exact child-identifier prefixes, admitted frontmatter, font and palette settings, and literal whitespace. Tests use the public seam where applicable and retain independent controls for behavior that a custom pedigree implementation could otherwise ignore. The standalone command's admission policy remains separate from the host's admitted preprocessing behavior.

Production JavaScript is checked using strict TypeScript `checkJs`, including unchecked-index and exact-optional-property checks. Public declarations and an installed consumer have separate checks. Implementation checking does not substitute for runtime validation of unknown input; boundary records are validated before they receive canonical types. No new runtime dependency, type suppression or reduced coverage floor was introduced for these repairs.

Exports can contain more information than the visible glyphs. Native SVGs retain a reading alternative and canonical source metadata. Hiding these elements is not de-identification. The disclosure policy covers visible labels, reading text, metadata, filenames and provenance, and requires host admission for the operation actually performed. A `synthetic` declaration is not treated as verified anonymisation. All evaluation examples in this programme are deliberately artificial.

## Methods

### Programme, versions and evidence

The programme was registered in Conductor Track 18 as CM01.7–CM01.14, with 30 project requirements and one eventual publication. The previously qualified beta is implementation 0.3.2 at commit `4531d71676ba3725297b7332cdabbc31e09f7857`. Its historical 477 Node tests, 183 hosted browser cases, 116 contract checks and 24 native SVGs remain historical evidence; the counts are not pooled with later runs.

The main integrated scientific input is local commit `5b1849dd56059c9b2ac2d155174824d413445c43`, with amended generated-test oracles at `9c212b546e4b615f462122a3b1907069e2c39d0d`. The production source is identical between those revisions. Public connector commit `6801a37646df01a7be0ed1c3c1bf9652d2d407cc` supplies the corresponding candidate tree. A verified Git bundle preserves the exact local implementation objects because connector commits have different author/time identities. The supplementary manifests distinguish experimental input, method, public candidate and eventual receiving identities. Separately qualified lane B input `4f3fce928d781fa1d149ade8c2517d48353d1e0e` maps to public commit `e731a602942d7492257b2ba53e61a9fa41a38a8d` with identical tree `fdc58ed34cc439d7dc172a3f7f38d5f9948d6306`. Its results are reported as a distinct development cohort, not pooled with the original integrated tests. Rehashing retained files during receiving verifies integrity but is not an experimental rerun.

Frozen protocols specify cases, endpoints, expected answers, timing limits, sampling and classification before each relevant execution. Corrections after failed preparation or independent review are separate, versioned amendments; original evidence is retained. Automated verification, engineering review, machine-reader observations and any owner clinical assessment are distinct evidence classes. No recruited human cohort or patient dataset was used.

### E1: standards and software inventory

A structured inventory compared 18 standards, terminology and reference families, including a numerical reference explicitly identified as software rather than a standard. Thirteen software entries were examined for purpose, input/output, source pin, licence, lineage, fixture provenance, claimed capabilities and execution status. This is a reproducible, source-linked comparison of a defined inventory, not an exhaustive systematic literature review or a claim that every listed tool was executed.

The original E1 input's 12 bounded rules comprise eight NSGC-source rules (three bound to the 2022 resource and five to the 2025 correction) and four project-source rules for structure, finding states, extensions and unassessed geometry. Exact source locators remain in the profile; 12 is not a denominator for complete NSGC coverage. Seventeen authored test cases assess positive, negative, missing and conflicting assertions without deriving their expected outcomes from the machine-readable rule file. Review checks that all seven diagnostic states are expressible and that source structure, rendered notation and clinical truth remain separate. These are developer-authored technical cases, not independent clinical observations. The later 14-rule contract has a separate source identity and requires independent positive/rejection coverage on its receiving implementation. Its additional twin, adoption and clinical-truth assertions do not retrospectively increase the original E1 denominator.

Public reference resources were admitted only when their provenance and applicable rights could be established. The pypedigree repository explicitly identifies synthetic fixtures; 47 filename-matched PED/PNG pairs represent 45 unique input blobs, and its visual goldens remain comparator outputs rather than clinical truth. Fictional Pedixplorer examples, constructed pedMermaid examples and pedtricks' fictional gryphons are documented as separately qualified resources. Real-family candidates, uncertain-provenance fixtures and restricted genealogy performance datasets were excluded. Code licences were not assumed to grant rights over every bundled dataset or image.

### E2: robustness, geometry and selected-fault sensitivity

Six authored topological clusters—deep, wide, paired, consanguineous, multiple-union and alternative-parentage families—each contain 16 people. Eight frozen seeds per cluster vary literal/Unicode labels and declaration order, producing 48 correlated variants. The suite contains 48 generated/metamorphic groups, 48 grammar groups covering 384 malformed perturbations, and six native public-API rendering groups. Canonical invalid perturbations total 288. Assertions cover exact round trips, comments and line endings, declaration-order invariance, identity-renaming equivariance, canonical relation identity, endpoints, finite geometry, source immutability and rejection behavior.

Independent review found that an initial endpoint oracle trusted the output's own child identifier and that an initial renaming check lacked a normalized output comparison. The revised oracle binds edges to canonical relation IDs and compares inverse-normalized analytical rows and node/edge/union geometry. Canvas-size equivariance is outside that comparison. The original weaker-oracle pass and a discriminating wrong-child probe remain in the evidence.

A separate mutation experiment froze 14 literal production-code substitutions: the original 12 semantic/native targets plus two controls for the amended oracles. Every target runs a named test against an unmodified isolated package before its mutation. A kill requires passing syntax, the exact selected test and a prespecified assertion or pedigree-domain failure. Timeouts, unmatched targets, setup failures and survivors remain in the denominator. This experiment measures selected-fault sensitivity, not a population-wide mutation score.

The complete local suite retains coverage floors of 90% lines, 85% branches and 95% functions. Hosted browser qualification separately covers the declared Chromium viewport/CSS-zoom, font/theme, identifier, text-contrast, SVG and print-media scope. It does not establish other browser engines, native zoom, physical printing, screen-reader experience or human accessibility. A separately frozen scalability supplement measures standalone wide/deep families of 10, 25, 50, 100 and 200 people, three repetitions per stratum, and two 201-person rejection controls. Its pilot-derived time and process-memory budgets are exploratory and do not replace existing host gates.

### E3: paired software comparison

Twelve synthetic families of 5–13 people were divided before execution into six common and six boundary cases. The original plugin comparison used implementation 0.3.2 in tree `420e989666e28370d2a694aef4072bb82345a821`; pypedigree 1.0.1 and ped_draw also used pinned revisions. Three cold-process attempts were planned per slot, with a 30-second command ceiling. Common limited checks assessed parsed persons, edges and findings, finite positive SVG viewBox dimensions, source-glyph presence and coincident person centres. Duplicate visual instances could not create new people. Only ped_draw additionally had a Graphviz-derived rendered-genetic-edge check; this asymmetric endpoint detected its E3-09 failure although that case passed the common parsed-semantics and glyph checks. Generation constraints were tested in E2, not measured as a common E3 endpoint. The reported E3 totals therefore combine common checks with that explicitly tool-specific endpoint; they do not constitute a symmetric graphical-quality ranking or measure every intersection, clinical convention or aspect of readability.

An initial pypedigree adapter miscounted explicit layout aliases. Independent review identified a violation of the frozen identity rule; a versioned correction used the comparator's explicit duplicate metadata, without changing its implementation. All twelve pypedigree cases were rerun. The original misleading negatives are retained as a scoring failure, not reported as comparator defects. The integrated candidate subsequently repeated its own 12 cases and all 36 scheduled invocations; the original comparator observations were not relabelled as a fresh cohort.

### E4: semantic exchange and analytical projection

The analytical profile requires explicit diploid-autosomal inheritance, unrelated/non-inbred founders, unrelated-unobserved missing parents and acknowledgement of reduction. Parent slots use supplied parental roles or checked external mappings; an external sex mapping is optional, and unmapped sex remains unknown with a loss diagnostic. It constructs a genetic DAG only from admitted explicit relationships and selected hypotheses. Social and gestational edges remain excluded with source-linked ledgers; canonical records remain available for exact restoration.

Six canonical analytical fixtures were evaluated against independent small expectations. Five supported projections were passed through unmodified pinned kinship2 functions in R 4.5.0, with absolute tolerance `1e-12`. An unknown-sex monozygotic case was prospectively retained as unsupported. Checks cover identities, ordering, explicit twin groups, 19 phi entries, 14 inbreeding values and 15 structural properties. These are pedigree-expected relationships, not genotype-estimated relatedness or clinical risk estimates.

A separate five-subject synthetic fixture links five samples, two artificial variants, ten unphased genotypes, phenotype identifiers, an artificial assembly and provenance. The canonical record and explicit sidecar are tested for exact round trips. Six-column categorical FAM and the Phenopackets v2 Pedigree component are assessed only for their representable subset, with explicit loss reports. Full genotype-bearing PED/MAP, whole Phenopackets, FHIR and GEDCOM support are not inferred from those adapters. A numerical counterexample tests whether a pairwise relationship matrix uniquely determines a source relationship.

### E4 extension: distinct complete-parent development cohort

The separate `explicit-diploid-autosomal-v1` revision 1 profile requires diploid
autosomal inheritance and unrelated non-inbred founders, and abstains when a
nonfounder lacks two represented nuclear parents. It rejects MZ founders that
contradict the unrelated-founder assumption. The receiving candidate exposes
this model as `projectPedigreeForKinship2`, while `projectPedigreeAnalysis`
retains the different `autosomal-dag-v1` model above. Historical B code used
the former function name in its own tree; exact source identities resolve that
name overlap. No score or graph from the two assumption profiles is treated as
interchangeable.

Seven original synthetic development families were passed through the strict
production projection, a request-bound external R adapter and the returned
result validator. An independent exhaustive oracle enumerated inheritance
transmissions. The numerical engine was a fresh unchanged installation of CRAN
kinship2 1.9.6.2, archive SHA-256
`85b628c95b8b077e8ff329e5b84d7bc7ab48063f5f0f3da3300b886ab90aea4e`.
The loaded installation path and 40 installed-file hashes were recorded. The
unchanged development package at `4fd94a14fd334a375788974d8cee6e5b86c923fb`
failed installation; this does not contradict the original cohort's use of
selected sourced functions from that revision. Both outcomes remain retained.
The tolerance was fixed at `1e-12`.

Named categorical/quantitative FAM and strict-string/compatible-enum
Phenopackets component profiles were assessed with canonical sidecars and
explicit losses. The qualified Phenopackets schema pin was 2.0.0 at
`dd70d53b2c1dfd5ab6ac25b1b4b422b7be90a6ae`; an unresolved registry entry for
2.0.2 was not treated as qualified. A separate artificial trio carried three
samples, one variant and three calls with an explicit artificial assembly.
The GEDCOM helper assessed an already-parsed synthetic assertion record; it
was not a general GEDCOM importer. All seven numerical families remain exposed
development material and are excluded from a subsequent held-out cohort.

### E5: blinded machine interpretation

Eight new, connected artificial families contain 8–9 people and 26 fixed multiple-choice questions, including 17 prespecified critical items. The smaller original interpretation pack and exposed trio pilot remain development material. The new cases cannot be isomorphic relabellings of those smaller graphs; this does not mean their general pedigree concepts are absent from model training.

Three fresh agent sessions with no inherited conversation received each family once, with counterbalanced annotated-image-only, image-plus-actual-reading-text and canonical-JSON conditions. Each condition has 26 planned question exposures. Choice and case order use frozen deterministic seeds. Image-only stimuli retain ordinary production labels and legends; the experiment therefore assesses complete annotated representations rather than isolated glyph recognition.

Native SVGs were preserved. The graphical stimulus removes specified reading/nonvisual metadata, crops using the actual native reading-group boundary, rasterises at 1,800-pixel width and strips PNG textual/EXIF metadata without changing image data. An initial crop-method defect was corrected before preparation. Two successful preparations produced byte-identical final PNGs, text and canonical records. The final freeze binds 111 prepared files, the exact source, prompts, allocation and method. A separate reviewer checked preparation and representative images before reader admission.

All three original responses were frozen before scoring. The unchanged scorer classifies every planned slot as correct, incorrect, abstained, missing, invalid or unsupported input. Critical misreads are submitted incorrect, non-abstaining choices on critical items. Primary outcomes are descriptive counts, family-level scores and paired differences; dependent questions and same-family model sessions are not treated as independent human observations. Separate adjudication follows the primary freeze and cannot overwrite the original denominator.

Readers reported the exposed model label GPT-6 Astra Pro. Provider, model revision, temperature and reasoning configuration were not exposed and remain unavailable/null; all confidence fields are null. Image use is supported by matching individual and session-final attestations for 16 image-case exposures. The coordinator could not export an independent raw image-tool call transcript. That provenance limitation is retained rather than filled with invented call identifiers. The retained adjudication artifact does not identify a distinct adjudicator model/session. Admission was not bound to a recovered full cross-corpus/template-lineage exclusion audit or to accepted combined CM01.9/CM01.10 receiving gates. These limitations prevent retrospective treatment as a new fully receiving-qualified held-out cohort, while leaving the actual recorded responses intact.

## Results

### Conformance and implementation qualification

The bounded profile supports all seven diagnostic states and distinguishes conflict from missing evidence. Its wider NSGC assertion result remains partial when rendering has not been assessed. Legal/guardian parentage remains unsupported, so the original PM-C05 requirement is only partially satisfied. The 17 authored conformance cases are technical checks of this declared subset, not a denominator for complete clinical-standard coverage.

The integrated local suite passed **625/625 tests**, with no skips, cancellations or failures. Coverage was **99.82% lines, 97.61% branches and 99.17% functions**, above the unchanged floors. All 17 test files ran serially to control shared-host contention; neither child deadlines nor case inventory changed. Strict production and public-declaration checks passed. Earlier runs retain an isolated CLI deadline outcome and interrupted workers; contextual resource contention is documented but not asserted as a proven cause where the original process evidence was insufficient.

All **102 amended E2 groups** passed. All **14 mutation baselines**, **14 syntax checks** and **14 selected-fault detections** passed. Thirteen detections were assertion failures; one permitted pedigree-domain failure occurred after a mutation incorrectly admitted non-genetic edges into the autosomal graph. The two oracle controls failed at the intended canonical-child and normalized-rank assertions. There were no survivors, timeouts, unmatched substitutions or setup failures. The 14 targets use 13 unique named tests.

The standalone scalability supplement passed 302 structural and 60 budget checks across 30 admitted samples, with two explicit over-limit rejections. Its original source is separately identified as `f8d92e36e86561f60a92813a9a1f56be09c1ee6f`. At 200 people, median measured pipeline times were approximately 1.09 seconds for the wide family and 0.41 seconds for the deep family; largest observed process RSS was 95,632 and 78,660 KiB, respectively. These shared-host measurements do not establish native-browser performance. More importantly, SVG extents reached 83,108 × 49,694 for the wide case and 680 × 110,593 for the deep case, including the visible reading alternative. Successful bounded execution therefore did not demonstrate a readable single-page export.

### Software comparison

| Tool | Common families | Boundary families | Total declared-check result | Observed qualification |
| --- | ---: | ---: | ---: | --- |
| Clinical pedigree plugin | 6/6 | 6/6 | 12/12 | Integrated candidate also repeated all 36 planned invocations |
| pypedigree | 6/6 | 6/6 | 12/12 | Corrected alias accounting; original scoring failure retained |
| ped_draw | 6/6 | 2/6 | 8/12 | Three limited-check failures and one timeout case retained |

The ped_draw result includes its additional rendered-genetic-edge check: E3-09 passed the common parsed-semantics and glyph checks but failed that tool-specific endpoint. The first-cousin ped_draw case exceeded the frozen ceiling in all three attempts. Its nine-child case passed the limited endpoints, which does not establish absence of visual overlap. The comparison supports precise case-specific observations, not a comprehensive ranking of clinical pedigree software.

For the original comparison's six common families, medians of family-median cold pipeline times were 0.268 seconds for the 0.3.2 plugin at `420e989666e28370d2a694aef4072bb82345a821`, 0.281 for pypedigree and 0.163 for ped_draw. The corresponding largest observed single-process RSS values were 55,236, 18,164 and 9,984 KiB. These include adapter/startup work; ped_draw invokes separate Python and Graphviz processes, and the recorded RSS is their largest individual value. The later 0.4.0 applicability rerun has its own retained timings and is not substituted into this original comparison. Cross-tool speed or total-memory superiority is not inferred.

### Original interoperability and numerical fidelity

The historical integrated scientific input passed **86 projection and identity checks**: 54 original projection checks, two aggregate-identity rejections and 30 sidecar/interchange checks. Five supported analytical cases passed **48/48 actual R checks**; the sixth remained unsupported. An earlier candidate admitted an aggregate sibling glyph as one analytical individual. Independent review found the defect, the implementation was repaired, and a corrected valid-canonical sibling fixture reached the intended analytical rejection. The first added fixture had been rejected earlier by a different canonical invariant; that failed experiment remains recorded.

| Representation | Implemented or evaluated scope | Preservation and limitation |
| --- | --- | --- |
| Canonical JSON and text syntax | Existing versioned clinical model | Exact representable source round trips; no unsupported legal-kind alias |
| Categorical FAM | Six-column reduced family table | Represented identities/fields round-trip; losses require acknowledgement |
| Genotype-bearing PED/MAP or quantitative FAM | Outside the original E4 adapter scope | PED/MAP remains unsupported; quantitative FAM is assessed separately in the later development cohort below |
| Phenopackets v2 Pedigree | Reduced Pedigree component only | Explicit enum/identity mappings and loss ledger; no whole-Phenopacket claim |
| FHIR FamilyMemberHistory / draft pedigree IG | Versioned mapping assessment | No runtime adapter without an agreed receiving use case/profile |
| GEDCOM / GEDCOM X | Semantic assessment | No genetic inference from BIRTH, HUSB/WIFE or a family association |

The synthetic genomic sidecar preserved subject/sample/genotype, phenotype, assembly and provenance links. Four prescribed allele-compatibility facts matched the artificial source without inferring phase or pathogenicity. Reduced exports did not absorb the sidecar silently.

Actual R output provided a non-identifiable inverse: the explicit parent-child and full-sibling pairs each yielded the two-person phi matrix `[[0.5, 0.25], [0.25, 0.5]]`. Their source relationships differ. This specific reduced matrix cannot uniquely reconstruct the relationship type, whereas the retained canonical graph preserves it.

### Complete-parent development and named-profile results

The separate strict-profile development cohort passed **7/7 families and all
221 kinship cells**, with maximum absolute error **0** at tolerance `1e-12`.
Additive relationship and inbreeding outputs also matched the independent
oracle; **1,189** inheritance transmission configurations were enumerated.
The artificial trio retained three subject/sample/call links, rejected four
prespecified identity-linkage counterexamples and matched two artificial
segregation cases. Both reduced component profiles restored the canonical
source through checked sidecars. Restoration from a sidecar does not make the
reduced target alone lossless.

That lane passed **521 Node tests** at unchanged coverage floors, with
99.80/97.33/98.50 percent line/branch/function coverage. Its three new modules
had zero strict diagnostics, but its complete production type gate still had
the same **685 baseline diagnostics**, explicitly failed and not waived.
The other lane's clean complete typing result belongs to a different tree.
Combined receiving must execute its own full type, contract, installed-consumer
and hosted checks. Its candidate package's nine expected command outcomes and
31-export inventory are historical package evidence, not the receiving export
count.

The first strict-profile R harness passed sex codes as strings instead of
numbers and failed all seven cases; this was a harness failure. A later fresh
installation attempt timed out at the unchanged 60-second limit before any
case completed. Subsequent clean-source runs passed. A source-integrity check
failed when an output log was written inside the hashed source directory, and
an incomplete coverage run recorded 471 passes with three failed test-file
processes. These unsuccessful attempts remain in the same evidence collection.
No failed attempt is reclassified as a pass by the successful replay.

### Machine interpretation and review

| Condition | Correct / planned | Critical misreads / critical exposures | Missing, invalid or abstained |
| --- | ---: | ---: | ---: |
| Annotated image only | 26/26 | 0/17 | 0 |
| Image plus actual reading text | 26/26 | 0/17 | 0 |
| Canonical JSON text | 26/26 | 0/17 | 0 |

All three readers scored 26/26, and all 24 family-by-condition scores (eight families × three conditions) were all-correct. Every original response and prompt remained unchanged. A separate recount verified all 78 classifications, all 51 critical exposures and all 26 source/key meanings. No response disagreements or material scoring/instrument findings warranted an adjudication change. Observed paired differences were zero; the small ceiling-limited instrument does not establish equivalence or general superiority.

The interpretation result is conditional on the admitted image-use attestations. It is not an independently exported tool-trace result, evidence of general visual understanding, a clinician observation or a human accessibility evaluation. The reading condition supplies additional textual information, so even a future difference would concern the complete information condition rather than a pure vision effect.

### Evidence integration and distribution boundary

An offline adapter executed the existing Align and canonical research-evidence APIs without adding them to the renderer's runtime. Eleven pinned Rust contracts and 18 current producer checks passed. The original consumer's refusal of a different producer pin was retained and resolved through an explicitly compatible adapter, rather than weakening the old pin. Actual requirement/assertion documents preserved zero trusted reviewers and zero reviewed assertions. Documentary integrity was not relabelled as scientific or clinical acceptance.

Release automation binds the exact 0.3.2 source, protected receiving workflow, three recorded artifact digests, tag identity, immutable asset checks and installed-consumer tests. The 0.3.2 distribution and the evaluated 0.4.0 candidate are different artifacts. The first integrated hosted candidate passed all 625 tests and both type gates but failed the installed consumer: its source-only fixture still expected the old 16-export inventory. The retained correction checks the 18-export inventory and exercises both new public profiles through the installed package; the full local installed-consumer sequence then passed. Publication, receiving and hosted runs are recorded in the companion release/readiness report; a draft, upload or local rehearsal is not counted as a public download. The release record must be checked before submission of this manuscript. Npm publication additionally requires established namespace authority; none is inferred from a package name.

## Discussion

This programme demonstrates how a pedigree renderer can state and test narrower guarantees than a general claim of standards compliance. Nondestructive conformance reporting is useful because a source record can be structurally valid while its supplied notation conflicts with a chosen edition. Preserving that source and returning an explicit diagnostic makes the disagreement inspectable. Treating geometry as a separate result prevents source validation from certifying an image that was never assessed.

Interoperability is similarly strongest when its losses are explicit. The reduced FAM and Phenopackets component adapters support a demonstrated analytical use case without claiming that a two-parent representation preserves every clinical relation. The genomic sidecar shows how identities and provenance can remain linked without extending the renderer into a genomic analysis system. The matrix counterexample illustrates why keeping the source graph matters even when a numerical calculation is correct.

The failed experiments were informative. Alias scoring initially made a comparator appear to fail cases it actually represented. A poorly placed aggregate fixture tested a different boundary from the intended one. Self-consistent geometry could have escaped an oracle that trusted the renderer's own returned identity. These are failures of evaluation design or integration, not interchangeable evidence of production defects. Their retained corrections make the final results more interpretable than an unqualified all-green count.

The machine-reading result has a strong ceiling effect. The annotated diagrams and multiple-choice alternatives provided substantial information, the families were deliberately authored, and all readers used the same exposed model family. Correct answers across 78 dependent exposures therefore do not support a human error rate or a confidence interval for clinical use. Future computational work could test prespecified harder or less text-rich conditions, genuinely different exposed model families and independently retained image-call traces. Such changes would constitute a new experiment with a new freeze, rather than post hoc expansion of this cohort.

Clinical applicability remains conditional. The software can support explicit, source-linked clinical pedigree representations, but it does not establish the truth of the supplied relationships, diagnoses or identities. Large pedigrees expose a practical gap between finite output and readable presentation. Human assistive-technology use, clinician interpretation, physical print workflows, clinical deployment governance and owner assessment were not evaluated. No benefit to patients, equity, clinical decisions or service outcomes is inferred.

The software landscape also limits broad novelty or superiority claims. The inventory includes browser editors, R plotting/analysis systems, text converters and genealogy applications with overlapping features and different code lineages. Only two visual comparators and the separately identified bounded numerical reference executions were completed. Later PR #392 prepares four priority comparators, 30 common case/tool slots with 90 planned attempts and 260 capability cells; those new slots remain not run in this manuscript snapshot. Six new candidate families have zero admitted held-out status until their full template/lineage audit is complete. The preparation inventory's 54 fictional pypedigree PED files is a different subset from the original 47 paired resources and must not be pooled with them. Licences and fixture rights were treated separately; no copied GPL implementation was incorporated into the Apache-licensed production package. A future comparison should preserve those distinctions rather than treating every public screenshot as a licensed clinical gold standard.

The present release-readiness decision is to retain a bounded beta position. Internal work remains on the selected contract, receiving-source qualification, explicit legal/guardian scope disposition, current native resource/host/export evidence, comparative execution, E5 admission limitations and maintenance ownership. Owner clinical assessment remains separately uncompleted and cannot be supplied by agent reviews. These records do not require or authorize a new recruited human study. Upstream Mermaid acceptance is a separate product and maintainer decision. Standalone release evidence can progress while upstream capacity or human vetting remains unresolved.

## Conclusions

The plugin combines a versioned source-preserving model, bounded notation diagnostics, explicit analytical reductions and reproducible synthetic evaluation. The executed studies support technical claims about declared constructs and selected environments. They do not establish complete nomenclature coverage, clinical validity or human usability. Preserving unsupported cases, unsuccessful experiments and distinct evidence classes is part of the software's release argument, not an exception to it.

## Declarations

**Data and code availability:** Original synthetic inputs, protocols, source pins, exact response bytes, analysis code, negative results, source-object bundle and artifact manifests are retained in the rcagent Track 18 pedigree maturity programme and its supplementary pack. Production software is under the repository's Apache-2.0 licence; separately executed comparator/reference components retain their own licences. No publisher figure plates or real-family datasets are redistributed in the study pack.

**Ethics and participants:** No human participants were recruited and no patient records or real-family datasets were analysed. Agent sessions are computational observations. No ethics approval or waiver is claimed. Any later owner clinical review or human study requires its own actual record and applicable governance.

**Artificial-intelligence assistance:** ChatGPT agents assisted with implementation, testing, research inventory, document preparation and technical review. Fresh GPT-6 Astra Pro-labelled sessions also served as the explicitly reported E5 computational readers. Their role, unknown configuration fields, shared-family correlation and image-trace limitation are disclosed. Agents are not authors. The human author must verify the manuscript, references, interpretation and final submission.

**Funding, interests and contributions:** The programme incurred no newly authorised external model or registry expenditure. Formal funding and competing-interest statements require author confirmation. The proposed author is the software/project owner; that developer role must be disclosed. No unobserved clinical review, author approval or contribution is attributed.

## References

1. Bennett RL, French KS, Resta RG, Doyle DL. Standardized human pedigree nomenclature: update and assessment of the recommendations of the National Society of Genetic Counselors. *Journal of Genetic Counseling*. 2008;17:424–433. https://doi.org/10.1007/s10897-008-9169-9
2. Bennett RL, French KS, Resta RG, Austin J. Practice resource-focused revision: Standardized pedigree nomenclature update centered on sex and gender inclusivity: A practice resource of the National Society of Genetic Counselors. *Journal of Genetic Counseling*. 2022;31(6):1238–1248. https://doi.org/10.1002/jgc4.1621
3. Steinhaus French K, Bennett R, Resta R. Correction to: Practice resource-focused revision: Standardized pedigree nomenclature update centered on sex and gender inclusivity: A practice resource of the National Society of Genetic Counselors. *Journal of Genetic Counseling*. 2025;34(2):e2020. https://doi.org/10.1002/jgc4.2020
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
14. Global Alliance for Genomics and Health. KIN family relationship ontology, pinned revision 71616eacc61b02e342f34818fb61408d8a134eca. https://github.com/ga4gh/pedigree_family_history_terminology/tree/71616eacc61b02e342f34818fb61408d8a134eca
15. Global Alliance for Genomics and Health. Draft FHIR pedigree implementation guide, inspected version 0.1.0 on FHIR 4.0.1. https://ga4gh.github.io/pedigree-fhir-ig/
16. W3C. PROV-O: the PROV ontology. Recommendation, 30 April 2013. https://www.w3.org/TR/prov-o/
17. W3C. Shapes Constraint Language. Recommendation, 20 July 2017. https://www.w3.org/TR/shacl/
18. W3C. JSON-LD 1.1. Recommendation, 16 July 2020. https://www.w3.org/TR/json-ld11/

The machine-readable standards, software and dataset registries supply the full inspected inventory, permanent source links, licence evidence, version pins and exclusions. Research results are linked at claim level in the supplementary evidence map; historical and integrated observations remain separately identified.
