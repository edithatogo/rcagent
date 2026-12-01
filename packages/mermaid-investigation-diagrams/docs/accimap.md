# AcciMap

`accimap-beta` is an external Mermaid type implemented by this package. Register
the exported `accimap` definition with `mermaid.registerExternalDiagrams([accimap])`
before parsing or rendering. It is not an upstream Mermaid built-in.

## Supported grammar

```text
accimap-beta
title "Synthetic notification context"
option levels=["Policy context","Local work","Equipment and setting"]
node policy factor "Declared policy context" level=1
node route factor "Routing arrangement" level=2 status=contested
node event event "Notification unavailable" level=2
edge dependency policy -> route "Declared dependency" kind=dependency
edge contribution route -> event "Proposed contribution" kind=causal status=hypothesis
```

Declare two to twelve unique, non-empty level names in display order. Each
`factor` or `event` has an explicit integer `level` from 1 to the number of names.
An omitted or unknown placement fails validation; the implementation does not
assign a factor to a plausible level. Resolve the placement in the source model
or retain that question outside this bounded diagram grammar.

Every edge has `kind=causal`, `kind=context` or `kind=dependency`. These are distinct
supplied relationship meanings. A context or dependency edge is never promoted
to a causal claim. Same-level, upward, skipped-level, cyclic and parallel links
between distinct nodes are allowed. Disconnected factors and empty levels remain
visible; neither missing factors nor extra links are manufactured.

Common `title`, `accTitle`, `accDescr`, quoted labels and metadata work as described
in the package README. Supported metadata includes `status`, `evidence`,
`counterevidence`, `uncertainty`, `source`, `recordedAt`, `availableAt`,
`canonicalId` and `review`. Evidence and counterevidence may be strings or arrays
of strings. They are annotations supplied by the author, not verified citations.
The diagram does not require a causal edge or an event to display a partial map.

## Method boundary

Rasmussen and Svedung describe an AcciMap as a multilevel representation of
conditions, decisions and an accident course, with an emphasis on understanding
system interactions. See [*Proactive Risk Management in a Dynamic Society*
(2000), chapter 3](https://rib.msb.se/filer/pdf/16252.pdf). This implementation
accepts a named profile rather than presenting a particular number of levels as
universal. The level bounds, two node types and edge keywords above are package
representation choices, not a claim of a standardized AcciMap exchange format.

No likelihoods, control effects, responsibility findings or causal conclusions
are calculated. A `causal` arrow remains the author's assertion with its supplied
status. The native diagram does not replace the repository's canonical
safety-work source validation or its separate source-binding workflow.

## Example and verification

[The synthetic example](../examples/accimap.mmd) includes an empty level, a
disconnected question, a contested factor and a hypothetical causal link.
`node --test test/accimap.test.mjs` after `npm run build` checks method-specific
rejections, source immutability and actual Mermaid detection and SVG rendering.
It does not establish browser geometry, accessibility conformance or scientific
validity. Wide diagrams should be placed in a scrollable container at their
intrinsic size; the SVG includes complete declaration text and descriptions.
