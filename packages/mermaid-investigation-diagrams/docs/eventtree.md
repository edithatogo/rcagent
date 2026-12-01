# Conditional event trees

Register `registerInvestigationDiagrams(mermaid)` from this package and render the `eventtree-beta` source in [the executable example](../examples/eventtree.mmd). The package uses Mermaid's public external-diagram API.

## Implemented behaviour

An initiating root leads to the first branch with probability 1. Ordered named stages, separate nodes for each conditional history, explicit exhaustiveness and stage skips are validated. Supplied conditional probabilities are multiplied along each path; unknown values remain unknown. Count numerators and denominators must agree with supplied probabilities.

All-known outcomes must be exhaustive and sum to one within 1e-9; known partial probabilities cannot exceed one. Histories cannot merge. Results are conditional on the initiating event, not unconditional event frequencies. Numerical underflow is rejected.

## Source format

```mermaid
eventtree-beta
title "Synthetic notification event tree"
accDescr "Conditional hypothetical proportions, not empirical failure rates. Each branch retains its complete history."
option stages=["Detection","Recovery"]
node start initiating "Notification initiated"
node detect branch "Detection" stage=1 exhaustive=true
node recover_yes branch "Recovery after detection" stage=2 exhaustive=true
node recover_no branch "Recovery without detection" stage=2 exhaustive=true
node yy outcome "Detected and recovered"
node yn outcome "Detected and not recovered"
node ny outcome "Recovered by another route"
node nn outcome "Not recovered"
edge begin start -> detect "initiating condition" probability=1
edge detected detect -> recover_yes "detected" probability=0.8 numerator=8 denominator=10
edge missed detect -> recover_no "not detected" probability=0.2
edge recovered_yes recover_yes -> yy "recovered" probability=0.9
edge failed_yes recover_yes -> yn "not recovered" probability=0.1
edge recovered_no recover_no -> ny "recovered" probability=0.4
edge failed_no recover_no -> nn "not recovered" probability=0.6
```

The shared bounded grammar uses `node ID TYPE "label" key=value`, `edge ID FROM -> TO "label" key=value`, `option key=value`, and JSON-quoted strings/arrays. Metadata such as evidence, counterevidence, source, status and uncertainty is preserved as text. Unsupported attributes and duplicate identifiers fail explicitly.

## Verification and references

The semantic and dedicated renderer tests are in `test/eventtree.test.mjs` and `test/render-eventtree.test.mjs`. The example is also parsed and rendered by the actual pinned Mermaid runtime in `test/examples.test.mjs`; `npm run render:examples` produces reproducible SVGs and hashes. Browser geometry qualification is a separate check.

Method/design reference: https://github.com/edithatogo/rcagent/issues/176. This is a local extension, not an assertion of upstream Mermaid adoption.
