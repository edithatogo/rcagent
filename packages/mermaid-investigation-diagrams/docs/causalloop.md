# Signed causal-loop hypotheses

Register `registerInvestigationDiagrams(mermaid)` from this package and render the `causalloop-beta` source in [the executable example](../examples/causalloop.mmd). The package uses Mermaid's public external-diagram API.

## Implemented behaviour

Variables, signed directed links (+, - or ?), optional delays and explicit ordered closed loops are represented. A loop with an even number of negative links is reinforcing, an odd number is balancing, and any unknown sign gives an unknown classification. Repeated intermediate nodes and duplicate edges in a declared loop are rejected.

A delay does not change polarity. A signed model is a supplied hypothesis; it neither demonstrates causation nor estimates a dynamical system. Loop enumeration is explicit, so unlisted cycles are not silently classified.

## Source format

```mermaid
causalloop-beta
title "Synthetic workload feedback hypotheses"
accDescr "Signed hypotheses; polarity describes proposed response direction, not a causal estimate."
node workload variable "Workload" version="scenario 1"
node delay variable "Processing delay"
node followup variable "Follow-up requests"
edge wd workload -> delay "increases" sign=+ status=hypothesis
edge df delay -> followup "increases" sign=+ delay="response lag" status=hypothesis
edge fw followup -> workload "adds work" sign=+ status=hypothesis
loop reinforcing wd df fw
```

The shared bounded grammar uses `node ID TYPE "label" key=value`, `edge ID FROM -> TO "label" key=value`, `option key=value`, and JSON-quoted strings/arrays. Metadata such as evidence, counterevidence, source, status and uncertainty is preserved as text. Unsupported attributes and duplicate identifiers fail explicitly.

## Verification and references

The semantic and dedicated renderer tests are in `test/causalloop.test.mjs` and `test/render-causalloop.test.mjs`. The example is also parsed and rendered by the actual pinned Mermaid runtime in `test/examples.test.mjs`; `npm run render:examples` produces reproducible SVGs and hashes. Browser geometry qualification is a separate check.

Method/design reference: https://github.com/mermaid-js/mermaid/issues/4453. This is a local extension, not an assertion of upstream Mermaid adoption.
