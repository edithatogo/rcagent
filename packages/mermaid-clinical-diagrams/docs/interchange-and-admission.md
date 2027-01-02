# Pedigree interchange and host admission

## Lossless canonical JSON

`serializePedigree(document, { admission })` validates the source and returns
indented JSON. `deserializePedigree(json, { admission })` returns the validated
model without migration or inferred fields. All accepted source fields are
preserved. The emitted and accepted JSON limit is **1,048,576 UTF-8 bytes**;
serialisation fails before returning oversized output. Rendering has its separate
decoded UTF-16 bound. External JSON decoding cannot recover duplicate property
names that its decoder has discarded.

## Legacy reduced formats and explicit mappings

The existing `format` interface remains categorical. Its reduced formats are:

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
phenotypes fail explicitly in this legacy categorical interface. No union is
inferred from two parental references.

An import is not a lossless conversion into the richer canonical model: source
information that the external format never carried cannot be reconstructed.
The returned `losses` explain placeholder/missing-parent transformations. The
returned model, mappings and loss report form the import receipt.

## Named interchange profiles, revision 1

Supplying `profile` to the existing `exportPedigree` or `importPedigree` entry
selects an exact capability. The source implementation also provides
`getPedigreeInterchangeProfile` and `reconstructPedigreeFromReceipt`.
Root exports and declaration overloads are supplied as an integration patch for
the programme's single receiving writer; they are not yet claimed as received.

The candidate public API includes these named-profile operations and explicit
declarations. Their qualification is bound to the actual installed-consumer and
receiving receipts; the historical lane package is a separate artifact.

| Profile ID | Capability and boundary |
| --- | --- |
| `plink-fam-categorical-v1` | Six columns and one categorical finding; checked canonical sidecar |
| `plink-fam-quantitative-v1` | Six columns with finite numeric values or explicit missingness; trait metadata stays in a sidecar |
| `phenopackets-v2-pedigree-json-v1` | Pedigree component with string enums only; a deliberately narrow project JSON profile |
| `phenopackets-v2-pedigree-compatible-v1` | Existing component import including its numeric enum compatibility |
| `plink-ped-map-v1` | Unsupported: genotype-bearing PED/MAP is a separate capability |
| `phenopackets-v2-full-v1` | Unsupported: a component is not a validated full Phenopacket or Family |
| `gedcom7-full-v1` | Unsupported: no full GEDCOM parser or importer |
| `fhir-r5-family-history-v1` | Unsupported: FHIR R5 5.0.0 FamilyMemberHistory mapping |
| `ga4gh-fhir-pedigree-0.1-v1` | Unsupported: experimental 0.1.0 draft on FHIR 4.0.1, not universal normative conformance |

An unknown profile, revision or contradictory `format` fails before a conversion
is returned. Named profiles abstain on reported mitochondrial-only and embryo
contributions: neither may become an ordinary nuclear parental slot. This
stricter boundary does not silently change historical legacy format behavior.
Uncertain, hypothetical, social and gestational assertions remain unprojected
and appear in field-specific losses. Source assertions are never rewritten.

The normative Phenopackets source pin is
[`dd70d53b2c1dfd5ab6ac25b1b4b422b7be90a6ae`](https://github.com/ga4gh/phenopacket-schema/tree/dd70d53b2c1dfd5ab6ac25b1b4b422b7be90a6ae)
(v2.0.0). The stable pedigree prose incorrectly describes the PLINK sex-code
ordering; this adapter follows PLINK's own format definition and Phenopackets'
separate Sex enumeration. The discrepancy is retained, not resolved by changing
source identity or inferring sex from a symbol.

### Quantitative FAM is a separate measurement profile

Export requires `quantitative: { traitId, unit, missingValue, valuesByPerson,
sourceRefs }`. Every person has exactly one finite number or `null`. **Zero is
an observed value**. The missing sentinel must be a negative safe integer and
must not collide with an observed value. References must identify 1–16 unique
declared sources. Import requires the same trait, unit and missing sentinel;
it returns numbers in a separate quantitative sidecar and creates no condition
finding from them. This metadata is supplied by the caller, not inferred from
the values.

PLINK's [`--missing-phenotype`](https://www.cog-genomics.org/plink/1.9/input#pheno)
policy must match the declared integer. PLINK can automatically classify a
0/1/2-only column as categorical. Preserve the quantitative profile and use a
loader whose interpretation is explicitly controlled; a six-column file alone
cannot encode trait type, units, provenance or missingness policy. This work
qualifies adapter values and receipts, not an executed PLINK association study
or every PLINK loading mode.

### What conversion receipts preserve

A named export contains `profile`, `profileRevision`, every native-target loss,
the exact validated canonical JSON value, explicit mappings and any quantitative
supplement. The canonical source remains bounded by 1,048,576 UTF-8 bytes; the
complete conversion receipt is limited to 4,194,304 bytes. `allowLoss: true`
acknowledges all losses, including sidecar-only trait metadata. It does not make
the target format lossless.

`reconstructPedigreeFromReceipt(data, receipt, { admission })` validates the
canonical source and repeats the named projection. It requires target/receipt
consistency before returning a separate source copy. JSON object property order
is immaterial, while array order and values are significant; FAM text is compared
exactly. This is **replay consistency, not authentication**. A jointly altered
source, target and receipt are not independently verified historical evidence.
Imports retain the original supplied reduced input in `sourcePreserved`.

Without a retained canonical sidecar, reduced input cannot recover omitted
identity observations, uncertainty, condition states, sources, reproductive or
social relationships. The synthetic genomic example retains sample, variant,
assembly and phenotype linkages in a separate explicit supplement with a loss
entry for each supplemental field; it is not a full Phenopackets or PED/MAP
adapter.

### Genealogical assertions

`assessGedcomParentageAssertion` reviews a small, already-parsed synthetic
`gedcom7-relationship-assertions-v1` record. It preserves `BIRTH`, `HUSB` and
`WIFE` exactly and returns **no genetic edges or inferred sex**. GEDCOM 7.0.18's
[`PEDI` definition](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html#enumset-PEDI)
does not resolve genetic versus social parentage at birth. Other accepted
genealogical enumerations remain unsupported as genetic assertions. This
reviewer is not a file parser; it accepts only its bounded synthetic record.

## Explicit analytical projection

The source module `analysis.mjs` implements the versioned
`explicit-diploid-autosomal-v1` projection. It requires explicit diploid-autosomal

## Two explicit analytical profiles

The candidate exposes two different models. Their names, assumptions and
source-bound numerical results MUST remain distinct.

| API and module | Profile identity | Missing-parent policy |
| --- | --- | --- |
| `projectPedigreeAnalysisDag` in `analysis-dag.mjs` | `autosomal-dag-v1`, version 1.0.0 | Explicitly assumes unrelated unobserved parents. |
| `projectPedigreeForKinship2` in `analysis-kinship2.mjs` | `explicit-diploid-autosomal-v1`, revision 1 | Abstains on missing represented nuclear parents. |

### Assumed unobserved-parent projection

`projectPedigreeAnalysis` requires `assumptions` with exactly
`inheritance: 'diploid-autosomal'`, `founders: 'unrelated-noninbred'` and
`missingParents: 'unrelated-unobserved'`, plus `allowLoss: true` after the caller
has reviewed losses. These are explicit modelling choices. They do not add an
observed person, parentage assertion or sex value to canonical source.

Reported one-parent and unknown-parent cases may be admitted under this model.
Monozygotic subgroups additionally require both common genetic parents to be
represented: equal missing slots do not establish shared parent identity, and
monozygotic founders contradict the unrelated-founder assumption. This extra
restriction does not remove the ordinary unrelated-unobserved parent model.
Parent slots use supplied roles or checked `parentSlots` mappings; optional
`sexByPerson` mapping leaves unmapped sex unknown with a loss diagnostic.
When alternatives exist, `hypothesisId` must explicitly select a declared
hypothesis or `null` for the base graph. The output retains original source,
scenario identity, conditional/excluded assertions and field-specific losses.
The historical generated/mutation and five-supported-case E4 evidence uses
this profile. It cannot qualify a different missing-parent assumption.

### Complete-parent kinship2 projection

`projectPedigreeForKinship2` in `analysis-kinship2.mjs` implements
`explicit-diploid-autosomal-v1` revision 1. It requires explicit diploid-autosomal
inheritance and unrelated, noninbred founder assumptions. These assumptions are
model choices, not observed facts. Only supported explicit nuclear genetic
assertions and one explicitly selected scenario enter the DAG. Unselected
scenarios and non-genetic assertions remain in the source and exclusion receipt.
Unknown genetic parents, incomplete one-parent records, aggregate persons,
unresolved base uncertainty and embryo contributions cause abstention.
Mitochondrial contribution is excluded from this autosomal projection.

Directed genetic cycles fail; consanguineous reconnection is admissible.

Directed genetic cycles fail; consanguineous reconnection is admissible when
connecting ancestry is represented in the selected scenario. An assertion of
consanguinity without that connection is rejected as
`UNRESOLVED_CONSANGUINITY`; the unrelated-founder model cannot erase it.
Monozygotic sharing requires explicit matching genetic parents; MZ founders
would conflict with the unrelated-founder assumption and are rejected. Unknown
zygosity is not silently interpreted as independent meioses.

`createKinship2Request` is a thin external-engine adapter. It requires explicit

`createKinship2Request` uses the complete-parent projection above; it does not
accept the assumed-unobserved-parent result as an interchangeable request.
It is a thin external-engine adapter and requires explicit
sex mappings and compatible paternal/maternal slots; it neither infers these
from glyphs nor invents missing parents. Supplied slot maps must contain both
nonempty IDs. The engine's required male-father/female-mother mapping is an
external-interface restriction; incompatible source data remains intact and
the request is rejected. No GPL algorithm is copied into the Apache package.

`acceptKinship2Result` requires the exact request identity to be echoed. That
identity binds the selected graph, assumptions, scenario, MZ relations, IDs and
engine mappings. It validates identity, finite square matrix shape, symmetry and
kinship conventions, then reports kinship `phi`, additive relationship `A = 2phi`
and inbreeding `F = 2 diag(phi) - 1`. This consistency check is not numerical
proof or source authentication; qualification requires the separate execution
receipt and independent oracle.

`pedigreeInverseLimit` explicitly rejects inverse reconstruction from a kinship
matrix, genotype matrix or image. A parent–child pair and a full-sibling pair
can have the same observed two-person kinship submatrix when ancestors are
unrepresented. That is a counterexample to unique inversion, not a claim that
their complete pedigree matrices are identical. The implementation estimates
neither genotype-based relatedness nor clinical relationships.

Source-only E1/E4 development evidence, exact numerical oracles, failed attempts
and the synthetic genomic demonstration are retained in the programme's
`evidence/cm01-b-standards-interchange` directory. They are not distributed with

`evidence/cm01-b-standards-interchange` directory. That historical B lane used
the function name `projectPedigreeAnalysis` in its own source tree. The
receiving candidate names that strict model `projectPedigreeForKinship2` to
avoid silently replacing the different A model. Historical runners and their
source hashes are retained unchanged; a combined-source replay must bind the
new public function and its exact source explicitly. They are not distributed with
the runtime package and do not establish held-out scientific performance,
human comprehension, clinical validity or 1.0 readiness.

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

Notation diagnostics and analytical projection use the existing `export`
admission operation because they disclose source-valued results. Receipt
reconstruction requires both `import` and `export`. The callback receives the
canonical document, not quantitative supplements or an entire raw external
input. Host policy must govern **all** supplied input and retained sidecars;
canonical admission alone does not assess or authorise those supplemental
fields. Policies and callbacks are not embedded in exported receipts.

Every SVG includes the complete model in accessible source metadata and the
reading alternative. The host is responsible for authorised input, access,
logging, retention, disclosure and network behaviour. The package does not fetch
sources, contact an EHR, provide a de-identification service or confer clinical,
privacy, regulatory or deployment approval. Tests use synthetic placeholders,
including tests labelled clinical solely to exercise this admission boundary.
