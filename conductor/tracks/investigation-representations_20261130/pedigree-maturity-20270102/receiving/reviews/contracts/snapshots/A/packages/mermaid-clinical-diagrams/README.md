# Mermaid clinical pedigree diagrams

`@rcagent/mermaid-clinical-diagrams` 0.4.0 supplies `pedigree-beta` through the
native **Mermaid/core 13.0.0 stateless plugin interface**. Text and canonical JSON
feed the same validator, relationship layout, original SVG geometry and complete
textual reading alternative. Existing 0.1/0.2 JSON remains supported under its
original versioned field contracts. The current canonical data schema is 0.3.0;
package 0.4.0 adds versioned conformance diagnostics, explicit analytical
projection and native context repairs. This source is an implementation candidate;
its version does not establish release qualification. The exact historical 0.3.2
distribution assets remain frozen. The earlier installed-artifact checks,
interpretation preparation, loss-receipt and age-annotation repairs remain included.

The source baseline is NSGC pedigree nomenclature **2008**, its **2022 revision**
and **2025 correction**. The [symbol profile](docs/symbol-profile.md) distinguishes
source-defined notation from explicit project extensions. This is a drawing and
data-preservation package; it performs no inheritance, kinship or risk calculation.

## Features

- Explicit symbols, proband/consultand, deceased and evaluated markings,
  supplied sibling order, aggregate counts, multiple unions and consanguinity.
- Twins and multiple births with supplied zygosity and monozygotic subgroups.
- Independent genetic, adoptive, foster, social and gestational relationships;
  donor contributions, assisted-reproduction events and alternative hypotheses.
- Pregnancy, spontaneous loss, termination, ectopic pregnancy and stillbirth.
- Up to four selected condition partitions, separate carrier and clinical
  observations, presymptomatic markings and literal molecular-result annotations.
- Supplied dates/ages, ended relationships, relationship episodes, no-children
  and infertility annotations. Dates and biological roles are never calculated.
- Canonical JSON round trips, PLINK `.fam` and Phenopackets v2 Pedigree exchange
  with explicit mappings and field-specific loss reports.
- Bounded source conformance and separately assumed autosomal parent-row projection,
  preserving unsupported, uncertain and lost information explicitly.
- Default/dark rendering, Unicode labels, accessible descriptions and complete
  canonical-source metadata. No external artwork or network retrieval is used.

## Install or render an example

The [distribution guide](docs/distribution.md) covers installing a verified
package tarball into a host project. The package remains guarded against npm
registry publication; a passing package test is not a public release.

From a source checkout, in `packages/mermaid-clinical-diagrams`:

```sh
npm ci --ignore-scripts
npm run render -- examples/basic.mmd /tmp/pedigree.svg
npm run render -- examples/consanguinity.mmd /tmp/pedigree-dark.svg dark
```

The CLI accepts synthetic-declared `.mmd` input and refuses to overwrite files.
The checked-in examples are original synthetic families. A declaration does not
detect or anonymise patient information.

```text
pedigree-beta
 data synthetic
 id FAMILY
 title "[Synthetic multiple-birth example]"
 source S "[Synthetic family report]"
 person A "[Person A]" symbol=square source=S
 person B "[Person B]" symbol=circle source=S
 person C "[Person C]" symbol=diamond birthOrder=1 source=S
 person D "[Person D]" symbol=diamond birthOrder=2 source=S
 union U A B certainty=reported source=S
 parent AC A -> C certainty=reported union=U source=S
 parent BC B -> C certainty=reported union=U source=S
 parent AD A -> D certainty=reported union=U source=S
 parent BD B -> D certainty=reported union=U source=S
 multipleBirth T C,D zygosity=monozygotic source=S
 proband C
```

See the [grammar and model contract](docs/pedigree-v0.md) for all declarations,
required source references, validation, compatibility and resource bounds.
The [normative application profile](docs/normative-profile-v1.md) distinguishes
clinical semantics, notation, syntax, layout and presentation. Its specification
version 1.0.0 is separate from the software beta and canonical schema 0.3.0.

## Native Mermaid and direct APIs

```js
import { createMermaid } from 'mermaid';
import {
  registerClinicalDiagrams, renderStandalonePedigree,
  parsePedigree, validatePedigree, layoutPedigree, renderPedigree,
  serializePedigree, deserializePedigree,
} from '@rcagent/mermaid-clinical-diagrams';

const mermaid = createMermaid();
await registerClinicalDiagrams(mermaid);
const { svg, document, warnings } = await renderStandalonePedigree(
  mermaid, 'family-example', source, 'default',
);
const model = parsePedigree(source);
const validation = validatePedigree(model);
const geometry = layoutPedigree(model);
const directSvg = renderPedigree(model, { theme: 'dark', id: 'family-json' });
const restored = deserializePedigree(serializePedigree(model));
```

The `private: true` package setting prevents registry publication and permits
installation from a verified tarball. The import above is checked from an isolated
installed package by `npm run test:package`. There is no mutable shared
diagram database. Native parse/prepare/render and lazy plugin registration retain
the independent Mermaid 13 contract; the separate Mermaid 12 investigation
package has its own registry and qualification.

## Interchange

```js
import { importPedigree, exportPedigree } from '@rcagent/mermaid-clinical-diagrams';

const imported = importPedigree(famText, {
  format: 'plink-fam', dataClassification: 'synthetic',
  conditionLabel: '[Supplied categorical phenotype]',
});
const exported = exportPedigree(imported.document, {
  ...imported.mappings, format: 'phenopackets-v2', allowLoss: true,
});
// Preserve the canonical document, mappings and exported.losses together.
```

Reduced export fails with a `PedigreeInterchangeError` containing the loss report
unless `allowLoss: true` is explicit. These formats cannot preserve the complete
clinical graph, symbols, source references or multiple findings. `.fam` is the
six-field sample/pedigree format, not genotype-bearing `.ped`. The Phenopackets
adapter handles its Pedigree component, not an entire Phenopacket. Imported sex
codes remain explicit interchange mappings and do not choose a display symbol
or assert gender. See [interchange and admission](docs/interchange-and-admission.md).

## Host-controlled clinical input

All default APIs, native registration, example hosts and the CLI reject
`data clinical`. A host can opt in to schema 0.3 clinical records through an
explicit policy containing an authority, purpose and synchronous authorisation
callback. The callback receives a deeply frozen source copy and the requested
operation, and must return literal `true`. A missing, denied, throwing or
asynchronous decision produces no admitted output.

Use the same policy with `registerClinicalDiagrams(mermaid, { admission })` and
the relevant direct/standalone call. The host remains responsible for the actual
decision and permitted storage/disclosure. This interface does not verify
consent, anonymise records, approve clinical use or send records anywhere.
SVG contains the complete source, including metadata and accessibility text.

## Source-checkout verification

Run these commands from the repository package with its lockfile and development
dependencies installed. Tests, browser tooling and `render:examples` are source
qualification commands; their implementations are not shipped in the tarball.

```sh
npm run test:contracts
npm test
npm run test:coverage
npm run check:types
npm run test:package -- /tmp/new-pedigree-package-evidence
npm run render:examples -- /tmp/new-pedigree-evidence
```

The machine-readable [contract](contract.json) assigns stable requirement IDs to
all 21 declared capabilities. The dedicated [contract suite](https://github.com/edithatogo/rcagent/blob/master/packages/mermaid-clinical-diagrams/test/contract.test.mjs)
binds those declarations to independent public-API checks and rejects missing,
duplicate or misassigned requirements, capability drift and unsupported authority
claims. It is included in the existing full test and coverage commands. See
[contract testing](docs/contract-testing.md) for the requirement map and the
distinction between Node checks, hosted browser evidence and clinical validation.
The separate [distribution contract](distribution-contract.json) verifies the
actual tarball, offline installation from the locked dependency cache, public
imports and types, native lazy registration, CLI operation and shipped links.
Its artifact and content-hash receipt are written to a fresh output directory.

The existing hosted GitHub Actions boundary runs Chromium with zero retries
across themes, wide/narrow viewports and 200% CSS zoom. It measures actual SVG
bounds and checks independently specified relationships and symbols. See the
[received contract increment](https://github.com/edithatogo/rcagent/blob/a3a3da25ccfc9b2c3b10b8c3e7d925d1856e795a/conductor/tracks/investigation-representations_20261130/pedigree-contract-completion-20270102.md)
for exact implementation, review, execution and receiving state. Engineering
qualification and clinical validation remain separate.
