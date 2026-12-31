# Clinical diagram contract foundations

This directory contains **CM01's pedigree domain contract and deterministic
validator**, version 0.1.0. It is a foundation for a future Mermaid 13 diagram
plugin. It does not contain a diagram renderer or make a new keyword available
in Mermaid, GitHub Markdown or another host.

## Current capability

| Layer | Status |
| --- | --- |
| Versioned JSON structure and domain validation | Implemented for the documented synthetic scope |
| Independent positive and negative synthetic fixtures | Included |
| Mermaid text grammar, layout, SVG rendering and registration | Not implemented |
| Standards-qualified symbol mapping and accessible legends | Not implemented |
| Clinical calculations, clinical-data admission and operational qualification | Not implemented or qualified |
| Package publication and native upstream inclusion | Not released or accepted |

The [contract metadata](contract.json) records these states separately. This
work does not change the twelve existing investigation diagram renderers or
extend their Mermaid 12.4.1 compatibility claims.

## Use and verification

From the repository root, run the dependency-free Node tests:

```sh
node --test packages/mermaid-clinical-diagrams/test/pedigree.test.mjs
```

The implementation uses Node's native JSON module import and `node:test`; no
package installation or dependency lock change is needed. The initial local
execution used Node 24.24.0. Hosted qualification and execution on the
repository's pinned Node version remain separate receiving evidence.

The public function accepts an already decoded JSON value:

```js
import { validatePedigree } from './src/pedigree.mjs';

const result = validatePedigree(document);
// { valid: boolean, diagnostics: [{ code, path, message }] }
```

The function does not modify its input or return an inferred or normalised
clinical model. Diagnostic paths are JSON pointers. It runs structural checks,
then global ID uniqueness, then typed references and relationships, and finally
directed ancestry validation. A failing earlier stage stops later stages.

The input must be JSON data. This function is not a text parser and does not
check duplicate member names in a JSON source string; a later text-ingestion
adapter must reject those before object decoding. It reads no source data,
network service, model or private file.

## Sources and boundaries

The project-owned profile identifier `nsgc-pedigree-2008-2022-2025corr` binds the
2008 NSGC nomenclature resource, the 2022 update and the 2025 correction as the
source baseline for later symbol work. It is **not** an identifier issued by
NSGC or a claim that this JSON format is an official standard. Source URLs and
the exact supported/deferred scope are in [the domain contract](docs/pedigree-v0.md).

Every included fixture is original and synthetic. No source figure or adapted
source figure is included. A supplied `dataClassification: "synthetic"` label
is an admission declaration, not proof that arbitrary content is anonymous or
synthetic. Real clinical-data use needs a separate governed admission path.
