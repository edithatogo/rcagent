# Mermaid investigation diagram extensions

This package implements executable diagram support through Mermaid's external
diagram API. Each delivered type supplies a parser, semantic validator, database
and SVG layout. It is not a collection of hand-drawn SVGs or an upstream Mermaid
release. GitHub Markdown and other hosts must load this package to recognise its
new keywords; installing Mermaid alone does not install these extensions.

The shared integration is pinned and tested against **Mermaid 12.4.1**. TypeScript
uses strict checking, including unchecked-index and optional-property checks.
The package is private and has not been published to npm. New types are delivered
in separate pull requests. The existing Python safety-work and AcciMap contracts
remain the authority for rcagent case validation; a general-purpose Mermaid
parser does not certify evidence, clinical findings or barrier effectiveness.

## Implemented diagram types

| Diagram | Source keyword | Implementation and example |
|---|---|---|
| Bowtie | `bowtie-beta` | [Grammar, barriers and paths](docs/bowtie.md) |
| Fault tree | `faulttree-beta` | [Events and AND/OR gates](docs/faulttree.md) |
| Event tree | `eventtree-beta` | [Conditional histories and probabilities](docs/eventtree.md) |
| Causal loop | `causalloop-beta` | [Signs, loop polarity and delays](docs/causalloop.md) |
| Individuals / moving range | `xmrchart-beta` | [Frozen baseline and paired charts](docs/xmrchart.md) |
| FRAM | `fram-beta` | [Six aspects and exact couplings](docs/fram.md) |
| AcciMap | `accimap-beta` | [Explicit levels and assertions](docs/accimap.md) |
| STAMP / CAST / STPA structure | `stamp-beta` | [Control, feedback and constraints](docs/stamp.md) |
| Domain Storytelling | `domainstorytelling-beta` | [Numbered activities and object instances](docs/domainstorytelling.md) |
| BPMN collaboration subset | `bpmn-beta` | [Events, tasks, gateways, pools and lanes](docs/bpmn.md) |
| SEIPS | `seips-beta` | [Work-system views and comparisons](docs/seips.md) |
| Swiss Cheese | `swisscheese-beta` | [Declared layers, gaps and trajectories](docs/swisscheese.md) |

Each row has executable parser/validator/renderer code and an editable source example.
Existing upstream types continue to use Mermaid's own implementations; see the
[native reuse audit](docs/native-reuse-audit.md) for the representation catalogue.

## Use in a browser application

Build the package and import its public entry point through your application's bundler:

```js
import mermaid from 'mermaid';
import { registerInvestigationDiagrams, renderStandaloneInvestigationDiagram } from './packages/mermaid-investigation-diagrams/dist/index.js';

await registerInvestigationDiagrams(mermaid);
const source = await fetch('/diagrams/bowtie.mmd').then(response => response.text());
const { svg } = await renderStandaloneInvestigationDiagram(mermaid, 'my-investigation', source, 'default');
```

Mount the returned SVG in a focusable scroll region so intrinsic text remains
readable on narrow screens. Provide the source or complete diagram metadata as a
reading alternative. The browser host in `scripts/browser-entry.ts` demonstrates
this integration.

### Standalone resource policy

The supplied CLI, example renderer and browser host use
`renderStandaloneInvestigationDiagram`. The host owns the Mermaid instance and
selects a fixed light or dark theme. The wrapper rejects Mermaid configuration
directives and all YAML frontmatter before parsing; use the extension's `title`,
`accTitle` and `accDescr` statements instead. Ordinary comments remain supported.

Before saving or mounting SVG, the wrapper checks an allowlist of generated SVG
elements and attributes. It rejects executable/embedded content, `href`, base
URL overrides, external CSS URLs, imports, font faces and image-set resources.
CSS escapes and comments are rejected rather than interpreted by a second CSS
parser. Internal fragment references used by markers remain supported. The
checks are for this package's generated output, not a general SVG sanitiser.

The lower-level `registerInvestigationDiagrams` API remains available for other
Mermaid hosts. Registration alone does not enforce the wrapper's resource
policy: Mermaid's `strict` setting can still accept source-supplied CSS in those
hosts. Third-party hosts must apply their own source/configuration, mounting and
network policy. The hosted test page also retains its restrictive Content
Security Policy. No packet-capture or general network-isolation claim follows
from the source and SVG checks.

SVG metadata and reading alternatives retain complete supplied declarations,
evidence references and uncertainty. They are not de-identified or approved for
public disclosure by rendering; preserve the source's applicable data boundary.

## Render your own source to SVG

From this package directory after installing dependencies:

```sh
npm run render -- examples/bowtie.mmd /tmp/bowtie.svg dark
npm run render:examples
```

The first command accepts any of the twelve extension types, parses and validates
the input, and calls actual Mermaid rendering. Validation failure leaves an
existing output file unchanged. The second renders every checked-in example in
both themes and records source/SVG SHA-256 hashes in
`artifacts/render-manifest.json`. These commands use jsdom for SVG DOM operations
and do not measure browser font geometry.

## Development

Use the [Mermaid diagram synthesizer skill](../../skills/mermaid-diagram-synthesizer/SKILL.md)
to create a type, audit these implementations or reconcile their issue/PR links.
From this package directory, `npm run audit:source` inventories the twelve
registrations without executing tests. For source-bound executed checks, run
the skill's audit command from the repository root with `--execute` and a fresh
output directory; add `--browser` for actual Playwright qualification. The
[audit contract](../../skills/mermaid-diagram-synthesizer/references/audit-contract.md)
separates inventory, execution, receiving and canonical acceptance.

Use Node 26.15.1, as required by the current package manifest:

```sh
cd packages/mermaid-investigation-diagrams
npm ci --ignore-scripts
npm test
npm run test:coverage
npm run check:browser
```

The lockfile pins Mermaid and test dependencies. `type-fest` supplies a declaration
dependency imported by Mermaid's public types but absent from its dependency
list. It is a development dependency; no type-check exclusions are used.

## Extension integration

`externalDiagram(kind, analyse, draw, parse?)` creates a lazy-load definition for
`mermaid.registerExternalDiagrams()`. Its database is cleared before each parse.
The optional parser allows a type to retain its own upstream-proposed notation.
`parseDiagram()` exposes the shared typed declaration grammar for tests and
programmatic authors. It parses syntax; a type's semantic validator must also run.

The common declaration forms are:

```text
<type>-beta
title "Visible title"
accTitle "Accessible title"
accDescr "Plain-language description"
node <id> <node-type> "Label" key=value
edge <id> <source-id> -> <target-id> "Relationship label" key=value
option key=value
```

Quoted values use JSON string escaping. Attributes are finite JSON scalars or
scalar arrays, or simple unquoted words. Unknown attributes, IDs, node types and
relationships are rejected by the consuming type. `loop`, `series` and `baseline`
are reserved for the corresponding analytical types and are validated there.
Source size, label length and graph sizes are bounded. Labels are SVG text, never
HTML, URLs, executable links or raw SVG. Metadata such as evidence, contrary
evidence, uncertainty and recorded/available times is retained as supplied.

## Upstream contribution status

The current upstream development branch uses the Mermaid 13 plugin architecture.
This package remains a Mermaid 12.4.1 external extension and is not a native
Mermaid 13 implementation. The [submission record](../../conductor/tracks/investigation-representations_20261130/upstream-submissions-20261228.md)
tracks the source listing, bounded port and focused contributions to existing
upstream work. The [diagram improvement assessment](../../conductor/tracks/investigation-representations_20261130/diagram-improvements-20261228.md)
separates extension syntax, richer canonical adapters and rendered qualification.
The [29 December receiving update](../../conductor/tracks/investigation-representations_20261130/receiving-20261229.md)
records subsequent integration, visual review and the barrier-assurance companion.
The [later merge and receiving record](../../conductor/tracks/investigation-representations_20261130/receiving-followthrough-20261229.md)
records the received rcagent changes and the next comparison checkpoint.

## Canonical source companions

Two Python formatters provide readable tables from existing replay-verified
canonical views. They complement the drawings and preserve their source context.

| Companion | Existing input | Example and contract |
| --- | --- | --- |
| Barrier assurance | Bowtie or Swiss Cheese view | [SRE example](examples/barrier-assurance-sre.md) · [IR06 contract](../../conductor/tracks/investigation-representations_20261130/ir06-barrier-assurance-20261229.md) |
| Explicit change analysis | SEIPS view plus attributed incident/baseline and placement selection | [Paired example](examples/change-analysis/seips_2_0_comparison.md) · [IR05 contract](../../conductor/tracks/investigation-representations_20261130/ir05-change-analysis-20261229.md) |

The first preserves shared barriers and separate supplied assessments. The
second preserves the original viewpoints while identifying declared prior,
typical or designed baselines. Missing information remains unresolved; neither
table infers causality, effectiveness or independent evidence. These are bounded
Markdown companions, with their publication and receiving recorded in Conductor.

## Verification boundaries

The [qualification receipt](docs/qualification-results.md) records exact tested
source revisions, hosted results, corrected findings and the individual PRs.
The [standalone resource repair](docs/external-resource-repair-20261201.md)
records the later source-configuration defect and its bounded revalidation.

Tests call the real `mermaid.parse()` and `mermaid.render()` APIs. jsdom provides
the DOM; geometry APIs are not mocked. Calculated SVG layouts are separate from
measured font/browser layout, which needs rendering evidence. A valid source,
generated SVG, inspected raster and browser accessibility result are different
observations. No evidence or status is inferred from drawing an edge.

The hosted Playwright job separately checks actual Chromium text bounds, label
collisions, contrast, 1440px/320px viewports, keyboard scrolling, complete reading
alternatives and 200% CSS presentation. CSS scaling is explicitly recorded and
does not claim native browser zoom testing. Geometry is not mocked. Exact-head
workflow outcomes are the browser qualification evidence.

Primary integration references:

- [Mermaid new-diagram guide](https://mermaid.js.org/community/new-diagram.html)
- [Mermaid 12.4.0 diagram lifecycle](https://github.com/mermaid-js/mermaid/blob/9f93a44a36e46a36b1379f9de72fb1ee5684ee3f/packages/mermaid/src/Diagram.ts)
- [Mermaid accessibility](https://mermaid.js.org/config/accessibility.html)

Rollback is removal of the optional package/registration. No canonical data
migration, engine fork, release, external action or operational admission is
introduced.
