# Mermaid investigation diagram extensions

This package implements executable diagram support through Mermaid's external
diagram API. Each delivered type supplies a parser, semantic validator, database
and SVG layout. It is not a collection of hand-drawn SVGs or an upstream Mermaid
release. GitHub Markdown and other hosts must load this package to recognise its
new keywords; installing Mermaid alone does not install these extensions.

The shared integration is pinned and tested against **Mermaid 12.4.0**. TypeScript
uses strict checking, including unchecked-index and optional-property checks.
The package is private and has not been published to npm. New types are delivered
in separate pull requests. The existing Python safety-work and AcciMap contracts
remain the authority for rcagent case validation; a general-purpose Mermaid
parser does not certify evidence, clinical findings or barrier effectiveness.

## Development

Use Node 24.22.3 (or a compatible runtime meeting the lockfile's requirements):

```sh
cd packages/mermaid-investigation-diagrams
npm ci --ignore-scripts
npm test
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

## Verification boundaries

Tests call the real `mermaid.parse()` and `mermaid.render()` APIs. jsdom provides
the DOM; geometry APIs are not mocked. Calculated SVG layouts are separate from
measured font/browser layout, which needs rendering evidence. A valid source,
generated SVG, inspected raster and browser accessibility result are different
observations. No evidence or status is inferred from drawing an edge.

Primary integration references:

- [Mermaid new-diagram guide](https://mermaid.js.org/community/new-diagram.html)
- [Mermaid 12.4.0 diagram lifecycle](https://github.com/mermaid-js/mermaid/blob/9f93a44a36e46a36b1379f9de72fb1ee5684ee3f/packages/mermaid/src/Diagram.ts)
- [Mermaid accessibility](https://mermaid.js.org/config/accessibility.html)

Rollback is removal of the optional package/registration. No canonical data
migration, engine fork, release, external action or operational admission is
introduced.
