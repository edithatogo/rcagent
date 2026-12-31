# Clinical pedigree plugin for Mermaid 13

This optional package implements `pedigree-beta` using the **native Mermaid
13.0.0 plugin interface**. It parses an explicit family description, validates
its relationships, lays out generations and renders SVG with a complete reading
alternative. It also accepts the canonical JSON model through a direct API.

The implementation follows a documented subset referenced to the NSGC
2008/2022 pedigree nomenclature and its 2025 correction. Display shapes are
explicit supplied choices; the package does not infer gender, parentage,
findings or inheritance. See the [symbol profile](docs/symbol-profile.md) and
[domain and grammar contract](docs/pedigree-v0.md) for the exact boundaries.

## Run an example

From this directory, install the committed dependency lock and render an original
synthetic example:

```sh
npm ci --ignore-scripts
npm run render -- examples/basic.mmd /tmp/pedigree.svg
npm run render -- examples/consanguinity.mmd /tmp/pedigree-dark.svg dark
```

The CLI refuses to overwrite an existing output file. It uses the same native
Mermaid parser, layout and checked SVG writer as the browser integration. Node
24.24.0 or later is required; the qualified runtime is recorded with each test
receipt. This package is private and is consumed from the repository or a local
package build; these instructions do not imply an npm publication.

| Example | Demonstrated behaviour |
| --- | --- |
| [basic.mmd](examples/basic.mmd) | Supplied identity observations, explicit genetic parents, birth order, selected finding and distinct proband/consultand |
| [multiple-unions.mmd](examples/multiple-unions.mmd) | One person in two unions and explicitly supplied half-sibling relationships |
| [consanguinity.mmd](examples/consanguinity.mmd) | Reconnecting ancestry without duplicate people or a directed ancestry cycle |
| [unknown-parent.mmd](examples/unknown-parent.mmd) | Uncertain identified parentage and distinct unidentified parent slots |
| [long-labels.mmd](examples/long-labels.mmd) | Unicode, literal punctuation, wrapped labels and disconnected people |

## Write a pedigree

```text
pedigree-beta
 data synthetic
 id FAMILY_EXAMPLE
 title "[Synthetic family]"
 source S1 "[Synthetic family report]"
 person A "[Person A]" symbol=square source=S1
 person B "[Person B]" symbol=circle source=S1
 person C "[Person C]" symbol=diamond source=S1 birthOrder=1
 union U1 A B certainty=reported source=S1
 parent R1 A -> C certainty=reported source=S1 union=U1
 parent R2 B -> C certainty=reported source=S1 union=U1
 shade "[Condition A]"
 finding F1 C "[Condition A]" status=present source=S1
 proband C
 consultand B
```

Indentation is optional. Text uses JSON-quoted strings; comments start with `%%`
outside a quoted string. Sources, people and observations can be declared in
any order. `source=S1,S2` attaches multiple source references. Every source must
explicitly declare `data synthetic`; the declaration does not verify that
arbitrary content is synthetic or anonymous.

A union does not create parentage. Both parent records must be supplied before
the renderer can use a shared family descent junction. An unknown parent is
written `parent R3 ? -> C certainty=unknown source=S1` and retains its own
relationship identity. Omitted relationships remain omitted.

`shade` selects one exact finding label. Only that finding's `present` state
fills a symbol. Absent, uncertain, unknown and not-recorded states remain
separate in the legend and reading output. The default open symbol does not
establish unaffected status. Proband, consultand and deceased markings remain
independent of shading.

## Integrate with Mermaid

Run this from the package, or adapt the import to the package location in your
application:

```js
import { createMermaid } from 'mermaid';
import {
  registerClinicalDiagrams,
  renderStandalonePedigree,
} from './src/index.mjs';

const mermaid = createMermaid();
await registerClinicalDiagrams(mermaid);

const { svg, document } = await renderStandalonePedigree(
  mermaid, 'family-example', source, 'default',
);
```

`renderStandalonePedigree` applies the supplied host's fixed configuration and
resource policy, then calls the actual Mermaid parser and renderer. Its theme
is `default` or `dark`. Source configuration directives and YAML frontmatter are
unsupported. The output contains no external artwork or fetched resources.

Hosts that own their Mermaid configuration can register `pedigreeDiagram`
through `registerClinicalDiagrams` and call `mermaid.parse(source)` and
`mermaid.render(id, source)` directly. That lower-level route retains the
host's configuration responsibilities. The plugin is stateless: independent
parse/prepare/render calls do not share a mutable diagram database.

Registration adds an optional type to that Mermaid instance. It does not add a
native keyword to GitHub Markdown, the public Mermaid Live Editor, or hosts
that have not installed the plugin. The existing investigation package remains
on its separately qualified Mermaid 12.4.1 runtime.

## Use canonical JSON directly

```js
import {
  parsePedigree, validatePedigree, layoutPedigree, renderPedigree,
} from './src/index.mjs';

const document = parsePedigree(source);
const validation = validatePedigree(document);
const geometry = layoutPedigree(document);
const svg = renderPedigree(document, { theme: 'dark', id: 'family-json' });
```

`validatePedigree` accepts an unknown JSON-decoded value and returns deterministic
`{ valid, diagnostics }` with JSON-pointer paths. `parsePedigree` returns schema
0.2.0 and throws `PedigreeSyntaxError` for unsupported or invalid source. The
original 0.1.0 JSON documents remain supported; new display fields require 0.2.0.
No function infers or alters the supplied observations.

## Supported scope

The bounded implementation includes square/circle/diamond glyphs, deceased
marking, separate proband and consultand roles, original generated legends,
explicit genetic relationships, multiple unions, partial parentage, unknown
slots, reported consanguinity, supplied birth order, long labels, default/dark
themes and a complete textual reading alternative. The SVG includes the source
model and profile identity, so synthetic input restrictions also apply to
metadata and exported SVG.

Twins, adoption/fostering, reproductive/ART events, pregnancy/loss, specialised
carrier or molecular symbols and clinical calculations are unsupported.
Unknown fields and unsupported declarations fail explicitly. The contract
limits records to 200 people, 200 unions, 400 parentages and 200 sources. The
full text, label and rendering bounds are documented in the domain contract.

This is engineering implementation of a documented nomenclature subset. It is
not full NSGC conformance, clinical qualification, source verification,
clinical-data admission, an inheritance calculator or an upstream acceptance
claim. References and original geometry are recorded separately from the
Apache-2.0 software licence.

## Verify

```sh
npm test
npm run test:coverage
npm run check:types
```

The browser matrix runs in the repository's hosted GitHub Actions environment:

```sh
npm run test:browser
```

It measures actual browser geometry across default/dark, wide/narrow and zoomed
views. Do not set CI variables locally to bypass its hosted boundary. Local,
hosted, source and receiving evidence are recorded separately in the owning
Conductor track and [contract metadata](contract.json). A passing inventory or
model test cannot substitute for runtime and rendered acceptance.
