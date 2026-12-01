# Swiss Cheese defence layers

`swisscheese-beta` is an optional external Mermaid type. Register the exported
`swisscheese` definition with
`mermaid.registerExternalDiagrams([swisscheese])` before parsing or rendering.
The diagram displays declared defence layers; it does not assess their strength.

## Supported grammar

```text
swisscheese-beta
node a layer "Route check" order=1 gap=0.2 status=failed
node b layer "Receipt check" order=2 gap=0.7 status=failed
node c layer "Review check" order=3 status=unknown
edge s1 a -> b "Declared sequence" kind=sequence
edge s2 b -> c "Declared sequence" kind=sequence
edge t1 a -> b "Supplied failure trajectory" kind=trajectory status=observed
edge t2 b -> c "Possible continuation" kind=trajectory status=hypothesis
```

Every node has type `layer`, a positive unique safe-integer `order` and an explicit
`status=unknown`, `failed`, `effective` or `unassessed`. Orders need not be
consecutive. Their sorted values determine the display order; the source model
is not reordered or rewritten.

The optional `gap` is a display position from 0 to 1, inclusive. It is **not** a
probability, failure fraction, weakness score or measure of barrier effectiveness.
Omit it or set `gap=null` if the position is unknown. The renderer then displays
the uncertainty without making a hole. A supplied gap is a declared weakness
position, not proof that this layer failed in the scenario.

| Edge kind | Meaning and checks |
| --- | --- |
| `sequence` | An explicit ordering relationship. It may include effective layers and never implies failure. |
| `trajectory` | A supplied assertion or hypothesis about failure progression between adjacent declared layers. |

Both edge types move forward in the declared layer order. A trajectory cannot
skip a declared layer: skipping could hide an effective defence. A trajectory
cannot touch a layer marked `effective`, including when the trajectory is
hypothetical. Resolve a conflicting assessment in the source or represent a
different scoped scenario; do not silently replace an effective status.

If either endpoint is `unknown` or `unassessed`, the trajectory must explicitly
carry `status=hypothesis`, `unknown`, `unassessed` or `contested`. An asserted
failure trajectory requires both endpoint layers to be marked `failed`. Gap
positions do not relax this check. Known failure status may coexist with unknown
gap geometry; an unlocated connection stays outside the plates and is labelled
with unknown alignment. Only two explicitly supplied gap positions receive a
gap-to-gap route. Sequence arrows occupy separate lanes above the plates.

Parallel assertions, disconnected layers and partial inventories are permitted.
No sequence or failure path is automatically created from layer order. The
standard titles, accessibility descriptions and supplied evidence metadata are
supported. The `status` annotation on layers is restricted as above; other
metadata is retained without verification.

## Method boundary

[Reason (2000), *Human error: models and management*](https://pmc.ncbi.nlm.nih.gov/articles/PMC1117770/)
describes defensive layers with changing weaknesses and a possible accident
trajectory through multiple layers. A weakness in one defence does not by itself
establish an adverse outcome. This diagram's status vocabulary, numeric gap
positions and adjacency rule are package representation choices, not a numeric
model supplied by Reason. They prevent the layout from silently upgrading an
unknown or effective defence into a proven failure.

This implementation does not infer latent conditions, active failures, a complete
accident pathway, causal independence or quantitative risk. Its synthetic example
does not establish real barrier performance. One scoped layer state per node is
supported; multidimensional or time-varying performance needs an external model
or explicitly separated scenario views.

## Example and verification

[The synthetic example](../examples/swisscheese.mmd) contains two declared failed
layers, an unknown layer and an effective layer outside the failure trajectory.
After `npm run build`, run `node --test test/swisscheese.test.mjs`. Tests cover
status/geometry distinctions, inconsistent trajectories, source immutability,
actual Mermaid detection and SVG structure. They do not establish browser
geometry, accessibility conformance or the validity of a causal investigation.
Use a scrollable host rather than scaling wide plate arrangements into unreadable
text. Complete declarations and descriptions remain in the SVG.
