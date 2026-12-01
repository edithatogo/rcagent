# STAMP control structures

Register the exported `stamp` definition with
`mermaid.registerExternalDiagrams([stamp])` to use `stamp-beta`. This optional
external type renders a supplied control-structure view for `mode=STAMP`,
`mode=CAST` or `mode=STPA`. The mode labels the intended analytical context; it
does not certify that the analysis is complete.

## Supported grammar

```text
stamp-beta
option mode=STPA
node c controller "Routing controller"
node p process "Route notification"
node u unsafe_action "Confirmation not issued" UCAcategory=not_provided context="When the alternate route is needed"
edge control c -> p "Route notification" kind=control
edge feedback p -> c "Receipt feedback absent" kind=feedback status=absent
edge owner c -> u "Source controller" kind=unsafe_action
edge target u -> p "Controlled process" kind=unsafe_action
```

At least one `controller` and one controlled `process` are required. The other
node types are `constraint` and `unsafe_action`. Relations use these explicit
types and directions:

| Edge kind | Source | Target |
| --- | --- | --- |
| `control` | controller | controller or process |
| `feedback` | process or controller | controller |
| `constraint` | constraint | controller, process or unsafe_action |
| `unsafe_action` | controller | unsafe_action |
| `unsafe_action` | unsafe_action | controller or process |

Every constraint has at least one declared target. Every unsafe-action occurrence
has exactly one distinct source controller and at least one controlled target.
Separate edges from the same controller may retain different accounts. Split an
action into distinct occurrences when its source controller differs. Controller
hierarchies and feedback cycles are allowed; self edges are not supported.

In STPA mode each unsafe action requires a non-empty `context` and one
`UCAcategory`:

| Value | Meaning |
| --- | --- |
| `not_provided` | An action is withheld when it is needed for safety. |
| `provided` | An action is supplied in an unsafe context. |
| `timing_order` | Timing or ordering makes the action unsafe. |
| `duration` | A continuous action ends too soon or lasts too long. |

Those fields are optional for unsafe-action annotations in STAMP/CAST views, but
their types are checked whenever present. They are not allowed on other node
types. The action label should identify the action and relevant hazard reference;
the context should describe conditions, not merely restate an adverse outcome.

Common titles, accessibility descriptions and evidence metadata are supported.
Use `status=absent` on a feedback edge to record its declared absence. An omitted
edge means undeclared, not absent. No inverse feedback path, control action or
constraint is generated. Partial controller/process inventories without edges
are accepted, with no claim that they form a complete control structure.

## Method and scope

The [MIT STPA Handbook, Leveson and Thomas (2018), pages 35–40](https://psas.mit.edu/get_file1.php?name=STPA_handbook.pdf)
distinguishes the four unsafe-control-action categories and requires an explicit
context. It also requires tracing unsafe actions to hazards. This diagram grammar
checks categories, context and typed attachments; it does not define or verify a
hazard register, loss scenarios or the completeness of that traceability.
`duration` is intended for continuous actions; the validator cannot establish
from free text whether a real action is continuous. [MIT's method
handbooks](https://psas.mit.edu/handbooks) distinguish prospective STPA from
retrospective CAST.

This representation does not execute a safety analysis, infer causal scenarios,
prove feedback effectiveness or calculate risk. Constraint text and status are
supplied assertions. The edge directions and attachment checks are the package's
bounded exchange grammar, not a complete STAMP, CAST or STPA schema.

## Verification

[The synthetic example](../examples/stamp.mmd) includes an explicit missing
feedback path and a hypothetical UCA. After `npm run build`, run
`node --test test/stamp.test.mjs` for semantic rejections, source immutability and
actual Mermaid detection/rendering. SVG serialization tests do not establish
browser layout or accessibility conformance. Use a scrollable host for large
control structures; complete supplied declarations also appear in the SVG.
