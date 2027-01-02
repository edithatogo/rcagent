# Pedigree standards and interoperability programme

**Assessment date: 2 January 2027. Status: research proposal, not an implementation or certification report.**

The strongest immediate contribution is a **versioned interoperability application profile with an executable conformance suite**. A new ontology is justified only where a documented semantic gap cannot be addressed by an existing term or a carefully qualified mapping. The current evidence does not justify calling the project an international standard, an endorsed GA4GH/HL7 implementation, or compliant with every pedigree standard.

The accompanying `standards-registry.json` records 18 standards, terminology resources and numerical references; 15 proposed profiles; primary sources and version caveats; structured incompatibility reasons; and a single-publication study programme. Every proposed profile is explicitly labelled as proposed.

## 1. Preserve the implementation's existing scope

The inspected `src/interchange.mjs` and `docs/interchange-and-admission.md` already provide reduced categorical six-column **PLINK FAM** and **Phenopackets v2 Pedigree-component** adapters. They use explicit external-sex and genetic-parent-slot mappings, preserve import receipts and external IDs, report field-specific losses, and default to rejecting unacknowledged export loss. They do not claim genotype-bearing PED/MAP, quantitative traits, or a complete Phenopacket. New programme tasks should extend this boundary rather than describe existing support as absent.

The current notation profile also explicitly includes NSGC 2008, the 2022 focused revision and the 2025 correction. Proposed strict notation linting should be distinguished from the existing source-preservation contract. For example, preserving a supplied square alongside a woman gender observation is a different claim from certifying that the combination follows current drawing recommendations. Do not silently change supplied identity or phenotype data to produce a passing conformance result.

Root integration verified that all 81 materialised clinical-package files at `5acd825ce8f3bd702ac6377c339f01e5023e13fd` retain the audited blob identities from `4531d71676ba3725297b7332cdabbc31e09f7857`. This is source-identity evidence, not a rerun of the full qualification.

## 2. Which standards serve which purpose?

| Standard or model | Verified version/status | Appropriate role |
|---|---|---|
| NSGC pedigree nomenclature | 2008 + 2022 + 2025 correction; practice resources | Clinical notation requirements, with exact source/figure traceability |
| GA4GH Pedigree | Product says v1.0.0 “In Development”; docs say 0.1 | Experimental conceptual alignment, pinned to commit |
| GA4GH KIN | Pre-alpha; inspected ontology version IRI dated 2021-08-05 | Candidate relationship terms, after axiom-level mapping review |
| Phenopackets | Approved v2 model; repository project 2.0.2; latest release object 2.0.0 | Rich clinical observations; a separately bounded PED-like pedigree component |
| FHIR | R5 5.0.0 FamilyMemberHistory; separate draft pedigree profiles | Clinical exchange through explicitly published application profiles |
| GA4GH FHIR Pedigree IG | 0.1.0 draft CI build, FHIR 4.0.1 | Experimental adapter, kept separate from R5 |
| GEDCOM | 7.0.18, 17 February 2026 | Genealogy, source evidence and historical family structure |
| GEDCOM X | Conceptual Model / Relationship Types 1.0 | Directed relationship conclusions and typed parent-child facts |
| PLINK FAM/PED | Established PLINK 1.9 formats | Reduced genetic-analysis tables; explicit categorical/quantitative profiles |
| HPO | 2026-12-09 | Phenotype coding inside observations |
| VRS | 2.1.1; maturity varies by class | Molecular variation references, not family relationships |
| PROV-O / SHACL / JSON-LD | W3C Recommendations | Optional provenance, graph constraints and linked-data serialization |
| kinship2 | 1.9.6.2 | An independent numerical comparator, not a standard |

Primary status sources: [NSGC 2022](https://onlinelibrary.wiley.com/doi/full/10.1002/jgc4.1621), [2025 correction](https://onlinelibrary.wiley.com/doi/10.1002/jgc4.2020), [GA4GH product](https://www.ga4gh.org/product/pedigree/), [GA4GH use guidance](https://pedigree.readthedocs.io/en/latest/using-the-pedigree-model.html), [KIN repository](https://github.com/ga4gh/pedigree_family_history_terminology), [Phenopackets repository](https://github.com/ga4gh/phenopacket-schema), [FHIR R5](https://www.hl7.org/fhir/R5/familymemberhistory.html), [GA4GH FHIR IG](https://ga4gh.github.io/pedigree-fhir-ig/), [GEDCOM](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html), [GEDCOM X](https://gedcomx.org/Specifications.html), [PLINK](https://www.cog-genomics.org/plink/1.9/formats), [HPO release](https://github.com/obophenotype/human-phenotype-ontology/releases/tag/v2026-12-09), [VRS release notes](https://vrs.ga4gh.org/en/stable/releases/2.1.html), and [kinship2 manual](https://cran.r-project.org/web/packages/kinship2/kinship2.pdf).

The HL7 V3 Family History/Pedigree Interoperability Release 1 guide is informative. The newer Universal Family Health History IG project is a standards-watch item: an active project record is not evidence of a completed normative release. The registry records these separately. A verified THO 7.4.0 FamilyMember terminology snapshot is recorded without claiming it is the newest packaging. See [HL7 V3 product](https://dev3.hl7.org/implement/standards/product_brief.cfm?product_id=301), [HL7 project 1886](https://dev3.hl7.org/special/Committees/projman/projectForm.cfm?ProjectNumber=1886&action=view), and [terminology snapshot](https://terminology.hl7.org/7.4.0/ValueSet-v3-FamilyMember.html).

## 3. A shared semantic model must preserve different meanings

Use a source assertion ledger and derive separate views:

1. Original supplied records and display choices.
2. Genealogy, social/legal relationships and reproductive events.
3. A selected nuclear-genetic inheritance graph.
4. Clinical observations and their time, evidence and uncertainty.
5. A notation-specific diagram.
6. Quantitative outputs with explicit modelling assumptions.

An assertion should identify its subject, precise predicate, object/value, source, certainty, validity period, recorded time and alternative scenario. “Parent” cannot serve as an unqualified universal predicate. Egg contribution, sperm contribution, mitochondrial contribution, gestation, intended parenthood, adoption, legal guardianship and household membership need separate meanings. Shared contributors must not automatically produce a partnership; a social relation must not automatically enter the inheritance graph.

**A concrete standard-defined ambiguity is GEDCOM `PEDI=BIRTH`.** The specification explicitly warns that users mean genetic parenthood or social parenthood at birth, and importers should not assert either interpretation. HUSB/WIFE family slots also do not determine gender. Preserve the ambiguity and require further supplied evidence before a genetic projection. This is a decisive interoperability test, not merely a rare display edge case. [GEDCOM pedigree enumeration](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html#enumset-PEDI)

GEDCOM X provides stronger typed parent-child facts, but a generic ParentChild relationship still needs its accompanying fact. Its SurrogateParent concept does not fully distinguish gestation from gamete contribution. [GEDCOM X fact types](https://github.com/FamilySearch/gedcomx/blob/ab9004050704c5eed5a79dabf298f5edc09f98d8/specifications/fact-types-specification.md)

KIN should be evaluated as a useful, experimental term source. Inspect definitions **and axioms** before mapping equivalence. In the pinned source, biologicalMother and biologicalFather have Woman/Man domain axioms. The gestational-carrier property also has a Woman range despite the definition's carrier-to-child direction. The latter is an axiom-level mismatch that needs confirmation before reasoning-based use; it is not a runtime reasoner test result. Importing every axiom could add conclusions the source data did not assert. [Pinned KIN OWL](https://github.com/ga4gh/pedigree_family_history_terminology/blob/71616eacc61b02e342f34818fb61408d8a134eca/src/main/resources/kin.owl)

HPO belongs in a phenotype observation, including presence/absence, onset and evidence. VRS belongs in molecular-variation representation; observed genotype and clinical interpretation remain separate. Neither creates kinship semantics. PROV-O can describe provenance; SHACL can validate explicit graph constraints. Those checks cannot establish whether a patient's supplied history is true. [PROV-O](https://www.w3.org/TR/prov-o/), [SHACL](https://www.w3.org/TR/shacl/)

## 4. Conformance and incompatibility must be explicit outputs

Each converter should identify source and target schema versions, profile, selected scenario, mappings, assumptions, implementation version and the tested equality relation.

Use four declared results:

- **Exact semantic conversion:** the specified meaning is retained within the named representable domain.
- **Lossless with sidecar:** native output is accompanied by the retained information needed to reconstruct that domain.
- **Lossy projection:** explicit selected information is discarded or coarsened and every change is reported.
- **Unsupported:** a faithful permitted transformation is not defined.

A sidecar does not make the native target format capable of expressing its contents. Likewise, the inability to reconstruct detail absent from an imported source should not be confused with a bug that discards detail actually present.

The registry supplies 24 proposed reason codes and a full diagnostic example. Diagnostic payloads include source path/assertion, target profile, affected semantics, disposition and a retained-source reference. Distinguish unsupported relation, ambiguous biological role, missing gamete mapping, sex-semantic mismatch, date precision, unsupported calendar, missingness collapse, uncertainty collapse, alternative-scenario collapse, provenance loss, ontology-axiom mismatch and non-identifiable inverse. These extend the current loss-reporting approach; they do not establish that these fields already exist in the package.

The PLINK/Phenopackets enum mismatch deserves a permanent regression fixture: PLINK uses male=1 and female=2, whereas Phenopackets uses FEMALE=1 and MALE=2 internally. Official Phenopackets JSON guidance uses enum strings. Existing string output should remain. [Phenopackets pedigree documentation](https://phenopacket-schema.readthedocs.io/en/latest/pedigree.html)

## 5. Quantitative transformations and their limits

For an explicit diploid autosomal inheritance DAG, expected kinship can be computed recursively. With genetic parents p and q, for previously ordered individual j:

- phi(i,j) = [phi(p,j) + phi(q,j)] / 2.
- F(i) = phi(p,q).
- phi(i,i) = [1 + F(i)] / 2.
- The additive relationship matrix A = 2 phi.

These equations are a proposed bounded numerical profile. Unrelated, noninbred founders are assumptions; missing ancestry does not establish them. Preserve founder priors or a supplied founder matrix, unknown-parent handling, row IDs and selected alternatives. Known monozygotic twins require a suitable model. X, Y and mitochondrial inheritance require different profiles. The kinship2 manual documents founder independence and notes that its flat ID/parent interface loses twin information; comparison should preserve special relationships through its pedigree object. [Numerical reference](https://cran.r-project.org/web/packages/kinship2/kinship2.pdf)

The inverse is not unique. For two noninbred people, both an ordinary parent-child pair and two full siblings from unrelated parents can yield:

```json
{"phi": [[0.5, 0.25], [0.25, 0.5]]}
```

That matrix does not identify relationship direction, missing ancestors, gender, gestation or adoption. Return `NON_IDENTIFIABLE_INVERSE`; do not invent a pedigree. This is a mathematical counterexample, not an empirical test result.

Exact reverse transformation is possible from complete canonical relational tables or a preserved source ledger. Reduced FAM, diagrams and aggregated features usually support only conditional reconstruction. Genotype-estimated genomic relatedness and pedigree-expected A are different estimands; retain their assumptions and do not substitute them silently.

## 6. One publication, with an honest evidence boundary

All proposed studies can form one reproducible methods paper:

1. A standards crosswalk, with each source requirement linked to a profile and executable test.
2. A synthetic corpus covering supported, ambiguous and intentionally unsupported family structures.
3. Round-trip studies with semantic equality and complete loss diagnostics.
4. Metamorphic and mutation studies on invariants, conversion mappings and notation contracts.
5. Numerical validation against hand-derived cases and pinned independent implementations.
6. Ontology competency questions, unintended-entailment checks and closed constraint validation.
7. Deterministic accessible alternatives and rendering checks.
8. Dylan's clinical adjudication plus explicitly disclosed agent reviews.

Agent reviews should record model/version, prompts, source access and adjudication. They are neither independent human raters nor evidence of clinical consensus. Freeze a held-out corpus before final assessment and keep generated expectations separate from implementation-derived snapshots.

With only Dylan and agents, synthetic data, and no new participant study, the defensible claim is **technical and semantic validity within stated profiles**. The programme cannot establish real-world usability, clinical effectiveness, patient safety or population generalisability. Avoiding new participants is a scope choice, not an ethics-committee exemption declaration. If a future publication requires evidence outside this boundary, report the limitation instead of presenting a synthetic result as a clinical trial.

## 7. When could this become a new standard or ontology?

First publish a candidate application profile, its open specification, machine-readable schemas, mappings, fixtures, exclusions and evidence. For each proposed new predicate, show an unmet competency question and why existing terms cannot express it without ambiguity or unwanted entailments. Use a project-controlled namespace, precise definitions and a migration/deprecation policy. Do not reuse another standards organisation's reserved namespace.

A stronger standards claim would need independently implemented interoperability, durable governance and external adoption or standards-body engagement. That lies beyond the current closed review scope. Novelty can still reside in the combination of explicit source preservation, corrected clinical notation, typed reproductive semantics, quantified conversion loss and reproducible graph-to-analysis projections. The publication should demonstrate those contributions against prior tools and standards rather than claim novelty merely because the renderer uses Mermaid.

