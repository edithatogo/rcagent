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
