# Structural fault trees

Register `registerInvestigationDiagrams(mermaid)` from this package and render the `faulttree-beta` source in [the executable example](../examples/faulttree.mmd). The package uses Mermaid's public external-diagram API.

## Implemented behaviour

Typed top, intermediate, basic and undeveloped events; distinct AND/OR gate shapes; top-down decomposition without causal arrowheads. A developed event owns exactly one gate, each gate needs at least two distinct event inputs, and all nodes must be reachable from the single top event. Shared basic-event identities are allowed in an acyclic graph.

This implementation does not calculate probabilities, minimal cut sets or independence. Numeric probability attributes are rejected; null means unknown.

## Source format

```mermaid
faulttree-beta
title "Synthetic notification fault tree"
accDescr "Structural hypotheses only; shared event IDs do not assert independent probabilities."
node top top "Notification unavailable" status=unconfirmed
node gate or "At least one condition"
node source basic "Source unavailable" status=unknown evidence=["SYN-FTA-01"]
node route undeveloped "Route condition not investigated" status=unknown
edge d1 top -> gate "decomposition"
edge d2 gate -> source "alternative input"
edge d3 gate -> route "alternative input"
```

The shared bounded grammar uses `node ID TYPE "label" key=value`, `edge ID FROM -> TO "label" key=value`, `option key=value`, and JSON-quoted strings/arrays. Metadata such as evidence, counterevidence, source, status and uncertainty is preserved as text. Unsupported attributes and duplicate identifiers fail explicitly.

## Verification and references

The semantic and dedicated renderer tests are in `test/faulttree.test.mjs` and `test/render-faulttree.test.mjs`. The example is also parsed and rendered by the actual pinned Mermaid runtime in `test/examples.test.mjs`; `npm run render:examples` produces reproducible SVGs and hashes. Browser geometry qualification is a separate check.

Method/design reference: https://github.com/mermaid-js/mermaid/issues/4422. This is a local extension, not an assertion of upstream Mermaid adoption.
