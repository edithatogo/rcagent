# Functional Resonance Analysis Method

Register `registerInvestigationDiagrams(mermaid)` from this package and render the `fram-beta` source in [the executable example](../examples/fram.mmd). The package uses Mermaid's public external-diagram API.

## Implemented behaviour

Functions have six explicit aspects: input, output, precondition, resource, control and time. Use unknown or not_applicable where appropriate. Couplings connect Output to I, P, R, C or T on another function; cycles are valid. Optional background_source and background_sink roles restrict their ports and connections.

Function variability is attached to the function. Couplings represent functional dependencies and do not establish a linear causal failure chain or quantify resonance. This renderer does not simulate FRAM.

## Source format

```mermaid
fram-beta
title "Synthetic functional couplings"
accDescr "Functional dependencies, including a feedback cycle. Variability belongs to functions, not causal fault arrows."
node prepare function "Prepare notification" input="Request" output="Notification" precondition="Address available" resource="Staff time" control="Local procedure" time="During shift" variability="Timing unknown"
node send function "Send notification" input="Notification" output="Receipt status" precondition="Network available" resource="Messaging tool" control="Routing rule" time="Before handover"
edge notification prepare -> send "notification supplied" fromAspect=O toAspect=I status=unconfirmed
edge receipt send -> prepare "receipt constrains next preparation" fromAspect=O toAspect=C status=unconfirmed
```

The shared bounded grammar uses `node ID TYPE "label" key=value`, `edge ID FROM -> TO "label" key=value`, `option key=value`, and JSON-quoted strings/arrays. Metadata such as evidence, counterevidence, source, status and uncertainty is preserved as text. Unsupported attributes and duplicate identifiers fail explicitly.

## Verification and references

The semantic and dedicated renderer tests are in `test/fram.test.mjs` and `test/render-fram.test.mjs`. The example is also parsed and rendered by the actual pinned Mermaid runtime in `test/examples.test.mjs`; `npm run render:examples` produces reproducible SVGs and hashes. Browser geometry qualification is a separate check.

Method/design reference: https://functionalresonance.com/. This is a local extension, not an assertion of upstream Mermaid adoption.
