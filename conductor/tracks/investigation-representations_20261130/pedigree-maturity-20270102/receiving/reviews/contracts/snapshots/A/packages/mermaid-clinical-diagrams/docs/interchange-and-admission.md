# Pedigree interchange and host admission

## Lossless canonical JSON

`serializePedigree(document, { admission })` validates the source and returns
indented JSON. `deserializePedigree(json, { admission })` returns the validated
model without migration or inferred fields. All accepted source fields are
preserved. The emitted and accepted JSON limit is **1,048,576 UTF-8 bytes**;
serialisation fails before returning oversized output. Rendering has its separate
decoded UTF-16 bound. External JSON decoding cannot recover duplicate property
names that its decoder has discarded.

## Reduced formats and explicit mappings

Supported reduced formats are:

- [`plink-fam`](https://www.cog-genomics.org/plink/1.9/formats#fam): exactly six
  columns, including categorical phenotype. This does not implement genotype
  columns, `.map`, quantitative traits or PLINK's optional loading flags.
- [`phenopackets-v2`](https://phenopacket-schema.readthedocs.io/en/stable/pedigree.html):
  the `Pedigree` component with a `persons` array and its six declared fields,
  not a complete Phenopacket.

`exportPedigree(document, options)` accepts an explicit `sexByPerson` mapping
(`male`, `female`, `unknown`, `other`), optional checked `parentSlots`, external
ID/family mappings and one `conditionId` or exact `findingLabel`. A parental
slot must match an existing reported genetic relationship; alternative hypotheses,
uncertain links and social/gestational roles are not silently exported as genetic
parents. Explicit `role: paternal/maternal` may supply the mapping. A display
shape, gender observation, donor role or partner relationship never supplies it.
A caller mapping that contradicts an explicitly supplied paternal/maternal role
fails with `CONFLICTING_PARENT_ROLE`, even when loss is otherwise acknowledged.
An unspecified source role and canonical IDs changed by an external-ID mapping
remain identified as unretained fields in the loss report.

PLINK uses sex codes **1 male / 2 female / 0 unknown**. Phenopackets uses string
enumerations on output. Its internal numeric sex enumeration is reversed:
**1 FEMALE / 2 MALE**, with 0 UNKNOWN_SEX and 3 OTHER_SEX. Numeric-enum import is
an explicit convenience; normative output always uses the strings. See the
[official enumeration](https://phenopacket-schema.readthedocs.io/en/stable/sex.html).
PLINK cannot represent `other`, so reduction to unknown is reported.

Every canonical field absent from the reduced format has a JSON-pointer loss
entry. An explicitly supplied empty collection has an entry at its own path,
including nested collections such as `/unions/0/episodes`. An omitted optional
field has no invented loss entry. Additional entries identify unmapped sex and
coarsened observations.
`allowLoss` defaults to false: the call throws `PedigreeInterchangeError` with
its `diagnostics` loss report. A caller can review that report and repeat with
`allowLoss: true`. This is an explicit format-loss acknowledgement, not clinical
or disclosure authorisation. Preserve canonical JSON beside reduced exports.

`importPedigree(input, options)` requires a declared data classification. It
creates explicit canonical IDs and neutral diamond display placeholders and
returns `mappings` containing original IDs, family IDs, imported sex and parental
slots. It does not turn generic external sex into gender or assigned-sex data.
Keep these mappings with the model to preserve the external identifiers on a
later reduced export. External parent `0` creates no invented person or unknown
parent slot: the parent is simply unrepresented in that dataset. A nonzero parent
reference must resolve to a represented person in the same family. Duplicate
identities, ancestry cycles, unknown enum values, extra columns and quantitative
phenotypes fail explicitly. No union is inferred from two parental references.

An import is not a lossless conversion into the richer canonical model: source
information that the external format never carried cannot be reconstructed.
The returned `losses` explain placeholder/missing-parent transformations. The
returned model, mappings and loss report form the import receipt.

## Assessed targets and intentional limits

These capabilities have different meanings and MUST remain distinguishable.
The unsupported rows are evaluated interoperability targets, not claimed
adapters. A new adapter requires a receiving use case, an explicit source/target
profile and independent round-trip and loss tests before it becomes supported.

| Target | Implemented scope | Preserved boundary or reason for abstention |
| --- | --- | --- |
| Canonical JSON 0.1/0.2/0.3 | Exact accepted version, with all supported source fields | The same-version round trip preserves structure, provenance and supplied uncertainty. It does not migrate an old record. |
| PLINK 1.9 categorical FAM | Six columns and one categorical phenotype | Sex and parental slots require explicit mapping. Missing values never become unaffected. |
| Quantitative FAM and genotype-bearing PED/MAP | Unsupported | A six-column shape alone cannot identify phenotype meaning. This importer accepts only its declared categorical codes and rejects quantitative values and extra genotype columns. No genotype, assembly or marker information is inferred. |
| GA4GH Phenopackets v2 Pedigree component | Exact six-field persons records | Preserve enum distinctions and explicit mappings; a complete Phenopacket requires additional subject, biosample, phenotype, interpretation and provenance contracts. |
| HL7 FHIR R5 FamilyMemberHistory | Assessed; unsupported | It records a patient's family-history information. It does not alone provide this canonical graph's identity, parentage-hypothesis and layout contract. No receiving EHR workflow has been demonstrated. |
| GEDCOM 7 and GEDCOM X | Assessed; unsupported | Genealogy relations, uncertain dates, citations and family structures need an explicit profile. A GEDCOM BIRTH classification is not sufficient evidence of genetic parentage; HUSB/WIFE roles must not establish sex or gender. |
| GA4GH conceptual pedigree / KIN / FHIR implementation guide | Assessed; unsupported experimental targets | They are distinct artefacts with different version and maturity labels. Their conceptual or ontology assertions must not silently become canonical data or inferred clinical relationships. |

Primary target specifications are the
[PLINK formats](https://www.cog-genomics.org/plink/1.9/formats),
[Phenopackets component](https://phenopacket-schema.readthedocs.io/en/stable/pedigree.html),
[FHIR R5 resource](https://www.hl7.org/fhir/R5/familymemberhistory.html),
[GEDCOM 7 specification](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html)
(FAM role descriptions and enumset-PEDI),
[GEDCOM X specifications](https://gedcomx.org/Specifications.html),
[GA4GH conceptual model](https://pedigree.readthedocs.io/en/latest/pedigree-model.html),
[KIN repository](https://github.com/ga4gh/pedigree_family_history_terminology), and
[GA4GH FHIR guide](https://ga4gh.github.io/pedigree-fhir-ig/).
The programme's source registry pins the assessed artefacts. FHIR R5 marks this
resource maturity level 2 / Trial Use; the separate GA4GH FHIR guide identifies
itself as a draft 0.1.0 implementation guide. Neither label is evidence that an
adapter exists in this package. A future assessment MUST pin the then-current
version rather than infer support from a project name.

## Bounded autosomal analytical projection

`projectPedigreeAnalysis(document, options)` produces a source-traceable input
for an external numerical engine. It does not calculate relatedness, infer
inheritance or provide clinical risk estimates. Its profile is
`autosomal-dag-v1`, version `1.0.0`. The required explicit assumptions are:

```js
const projection = projectPedigreeAnalysis(document, {
  assumptions: {
    inheritance: 'diploid-autosomal',
    founders: 'unrelated-noninbred',
    missingParents: 'unrelated-unobserved',
  },
  allowLoss: true, // Only after reviewing the diagnostic loss report.
  // hypothesisId: null, // Required when the source declares hypotheses.
  // parentSlots: { CHILD: { paternal: 'PARENT_A', maternal: 'PARENT_B' } },
  // sexByPerson: { PARENT_A: 'unknown', PARENT_B: 'unknown' },
});
```

The result retains the full cloned `retainedSource`, assumptions, chosen
`scenarioId`, source schema/document IDs, field-level `losses`,
`excludedAssertions`, and `conditionalAssertions`. Each topologically ordered
row has `individualId`, `paternalId`, `maternalId`, `sex`, and
`sourceParentageIds`. Unrepresented parents remain `null`; the projection does
not create people or guess roles from a symbol, gender, gamete label or union.
Source edge IDs trace a row but are not a complete edge ledger; preserve the
canonical source to recover every exact assertion. Supplied missing-parent
records remain distinguishable in that source and the tracing IDs.

Only identified, reported genetic edges or an explicitly selected hypothesis
enter this DAG. A selection uses the shared base graph plus that hypothesis;
`null` selects the base graph. Selected uncertainty remains conditional and
unchanged in the retained source. Omission of a hypothesis selection fails.
Social, adoptive, foster, gestational and mitochondrial assertions are excluded
with their original paths and reasons. Embryo contributions, unresolved base
genetic parentage, more than two genetic slots and unmapped identified parents
fail. Any person with `groupCount`, including an unspecified count, also fails:
an aggregate sibling glyph cannot be treated as one identified individual or
expanded into invented people. `allowLoss` cannot override those failures.
Explicit consanguinity without
its connecting ancestry also fails under the unrelated-founder assumption.

Explicit monozygotic groups and disjoint monozygotic subgroups in mixed births
are passed to the engine separately, with identical mapped parent slots
required. Unknown zygosity fails; it cannot silently become ordinary siblings.
The projection preserves unknown/other external sex and never changes it to
satisfy an engine. An engine requiring additional sex/parent constraints MUST
reject incompatible inputs and retain that negative receipt. This bounded
projection supports at most the canonical 200-person limit; its simple repeated
topological scan introduces no new numerical library or runtime dependency.

The analysis output is always marked `lossless: false`: the numerical rows do
not carry the complete clinical record even though the sidecar does. A known
external sex and an absent mapping are distinct in the loss ledger. Caller
mapping does not erase a source role recorded as unspecified. Clinical sources
require host permission for `export`, including any checked conditional model.
The result contains full source metadata and inherits its disclosure obligations.

The programme qualifies numerical calculations separately against pinned,
unmodified external software and independent hand-derived cases. A relatedness
matrix or rendered image does not uniquely identify a pedigree: a non-inbred
parent-child pair and two full siblings can share the same two-person expected
kinship values under unrelated-founder assumptions. Exact source reconstruction
uses the retained canonical ledger, not an inverse guessed from those values.

## Clinical admission is an explicit host policy

Default operations admit declared synthetic data only. The declaration does not
verify that arbitrary text is synthetic, de-identified or anonymous. Schema 0.3
also defines `dataClassification: clinical`, paired with `supplied-record`
sources. Older versions cannot acquire these fields.

A clinical operation additionally requires:

```js
const admission = {
  authority: hostContext.authority,
  purpose: hostContext.purpose,
  authorize(document, context) {
    return hostPolicy.allows({
      recordId: document.id,
      operation: context.operation,
      authority: context.authority,
      purpose: context.purpose,
    });
  },
};
```

`hostContext` and `hostPolicy` are owned by the embedding application. The
package does not invent them or interpret an authority string as approval.
The callback must return literal `true` synchronously for each requested
operation. It receives a deeply frozen copy of the current validated source,
not a mutable reference. Missing policies, invalid authority/purpose, exceptions,
false/non-boolean results and promises are denied. Error messages do not echo
callback exceptions or source contents.

Operations are `validate`, `parse`, `layout`, `render`, `serialize`, `deserialize`,
`import` and `export`. Rendering includes validation/layout; its host policy must
permit the invoked stages. A host can allow local drawing and deny export.
There is no global admission flag or persistent cross-render clinical state.
Register a policy-bound native instance with
`registerClinicalDiagrams(mermaid, { admission })`, or create its plugin using
`createPedigreeDiagram({ admission })`. Pass the policy to each direct API as
`{ admission }`; standalone rendering accepts it in a fifth options argument.
The default CLI and checked-in browser host provide no clinical opt-in.

Every SVG includes the complete model in accessible source metadata and the
reading alternative. The host is responsible for authorised input, access,
logging, retention, disclosure and network behaviour. The package does not fetch
sources, contact an EHR, provide a de-identification service or confer clinical,
privacy, regulatory or deployment approval. Tests use synthetic placeholders,
including tests labelled clinical solely to exercise this admission boundary.
