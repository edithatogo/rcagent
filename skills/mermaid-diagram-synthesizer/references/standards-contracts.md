# Standards-backed diagram contract acceptance

The [standards-contract registry](standards-contracts.json) extends the existing
[implementation catalogue](implementation-catalogue.json), rather than replacing
it. Track 18 owns standards qualification; the clinical programme and active
pedigree implementation retain their existing owners. The registry covers the
twelve registered investigation types and the separately delivered clinical
pedigree. Planned medical/anatomical profiles remain in the existing domain
registry until their implementation scope is selected.

## Authority and proof

For each type, pin the formal standard or, if none exists, the authoritative
original method or professional guidance and its edition/corrections. A public
catalogue abstract is not access to normative clauses. An original method is not
an ISO/IEC certification. Project-specific extensions and limitations are stated
separately. Obtain authorised access to standards whose full text is not available;
no edition upgrade or claim should be approved merely from a search result.

Every requirement has a stable ID, source reference, precise known anchor or an
explicit pending clause review, and a synthetic expected requirement. Bind to an
actual test by exact owning file and case name. Requirements with no test are
unqualified, not skipped passes. New tests need independently specified semantic
and numerical expectations, positive, negative and information-preservation
cases, actual rendering, and applicable geometry/accessibility/print checks.
No test may infer its expected answer from the renderer. Add combinations of
variants and preserve the unsupported boundaries, especially for clinical data.

The registry's current scope is **not full standards conformance**. The initial
37 case bindings are existing executable engineering evidence, including cases
whose formal-standard clauses still need review. Subset test success does not
qualify any of the 13 profiles. The corrected NSGC figures and 2022 instructions
are decomposed into individually identified pedigree requirements, including
nested variations; all remain open here until the incumbent clinical plugin
qualifies them using the native v13 profile. Use original synthetic pedigrees;
no copyrighted source figure plates or clinical case data.

## Executable gate

From repository root, after installing and building the existing locked package:

```sh
npm --prefix packages/mermaid-investigation-diagrams ci --ignore-scripts
npm --prefix packages/mermaid-investigation-diagrams run build
node skills/mermaid-diagram-synthesizer/scripts/standards-contracts.mjs
node skills/mermaid-diagram-synthesizer/scripts/standards-contracts.mjs --require-full-conformance
```

The default command invokes the existing Node test runner for every bound case,
requires an observed single passing result at the exact path and name, and
reports all unbound requirements. Missing, duplicate, failed, skipped or TODO
results are not evidence. The existing full-suite test includes this gate; no
separate CI workflow or testing framework is needed. The strict full-conformance
command intentionally fails while the reviewed qualification schema and complete
source-to-case matrix remain outstanding. A zero exit from the default bounded
gate is not a full-conformance result.

To admit a conformance claim, the owning leaf must freeze the complete applicable
clause and variation inventory, explain any exclusions, bind every requirement
to independently reviewed cases, execute the applicable parser/semantic/rendered
checks, preserve exact source/runtime/artifact provenance and obtain its existing
receiving reviews. The current registry version permits only `unqualified`;
introduce a reviewed acceptance/receipt schema before allowing a stronger state.
Do not weaken existing engineering/clinical/privacy or acceptance gates.

Review when a new standard edition/correction, diagram grammar or runtime is
adopted. Use separate Mermaid 12 external, monorepo, and native v13 evidence; the
facts of one profile do not qualify another. Preserve source rights and do not
reproduce normative text or source artwork in this repository.
