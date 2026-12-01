# Individuals and moving-range charts

Register `registerInvestigationDiagrams(mermaid)` from this package and render the `xmrchart-beta` source in [the executable example](../examples/xmrchart.mmd). The package uses Mermaid's public external-diagram API.

## Implemented behaviour

Paired X and MR panels use a frozen initial baseline, d2=1.128 and D4=3.267 for successive pairs. The X centre is the baseline mean; limits are mean ± 3×mean(MR)/1.128. MR limits are zero and 3.267×mean(MR). Missing observations break both adjacent ranges and are never bridged or imputed.

The required individual measure, units, denominator declaration, baselineStable boolean and three_sigma rule make the calculation assumptions explicit. Baseline stability is supplied, not inferred. Varying exposure, incomplete baselines and nonfinite arithmetic are rejected. A constant baseline has no usable variation estimate and produces no signal claims. Baseline count 5 in the example demonstrates arithmetic, not adequate process qualification.

## Source format

```mermaid
xmrchart-beta
title "Synthetic individual processing times"
accDescr "Five-observation arithmetic example with a frozen baseline; exploratory, not an operational stability determination."
option measure=individual units="minutes" baselineStable=false denominator=none rule=three_sigma
series "Processing time" 10 12 11 13 12 20 null 14 13
baseline 5
```

The shared bounded grammar uses `node ID TYPE "label" key=value`, `edge ID FROM -> TO "label" key=value`, `option key=value`, and JSON-quoted strings/arrays. Metadata such as evidence, counterevidence, source, status and uncertainty is preserved as text. Unsupported attributes and duplicate identifiers fail explicitly.

## Verification and references

The semantic and dedicated renderer tests are in `test/xmrchart.test.mjs` and `test/render-xmrchart.test.mjs`. The example is also parsed and rendered by the actual pinned Mermaid runtime in `test/examples.test.mjs`; `npm run render:examples` produces reproducible SVGs and hashes. Browser geometry qualification is a separate check.

Method/design reference: https://itl.nist.gov/div898/handbook/pmc/section3/pmc322.htm. This is a local extension, not an assertion of upstream Mermaid adoption.
