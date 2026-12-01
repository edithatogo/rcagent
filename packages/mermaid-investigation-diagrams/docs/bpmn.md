# BPMN collaboration diagrams

This package registers an actual Mermaid external diagram with the keyword
`bpmn-beta`. The parser reads the pinned upstream BPMN beta grammar; an independent
SVG renderer draws events, tasks, gateways, participant pools, lanes, sequence
flows and message flows. It does not convert BPMN into a flowchart.

The registered type is `rcagent-bpmn`. Mermaid 12.4.0 must load this extension
before it can parse the keyword:

```js
import mermaid from 'mermaid';
import { bpmn, registerDiagrams } from '@rcagent/mermaid-investigation-diagrams';

await registerDiagrams(mermaid, [bpmn]);
mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
const result = await mermaid.render('order-process', source);
```

## Syntax

```mermaid
bpmn-beta LR
title Synthetic order review
accTitle: Order review example
accDescr: Synthetic supplied process design; no observed outcome is asserted.
pool supplier "Supplier"
  lane sales "Sales"
    start message received "Order received"
    user task review "Review order"
      boundary timer overdue "Review deadline"
    xor decision "Accept order?"
    end declined "Order declined"
  lane warehouse "Warehouse"
    service task prepare "Prepare shipment"
    end complete "Prepared"
received --> review --> decision
decision -- yes --> prepare --> complete
decision -- no --> declined
overdue --> prepare
```

The complete two-participant example is `examples/bpmn.mmd`.

Indentation determines containment. A lane is directly inside a pool. A boundary
event is indented under its task and is drawn attached to the task boundary.
Process elements can be written without pools; when pools are declared, every
process element must belong to one. Empty pools represent black-box participants.
Nodes directly in a pool and nodes in its lanes can coexist.

Declarations use `keyword [qualifier] [id] ["label"]`, with the upstream task
exception `qualifier task [id] ["label"]`. IDs and labels are optional; missing
IDs receive collision-free generated identifiers. IDs use ASCII letters or an
underscore followed by word characters and optional hyphen-separated parts. An
identifier must not be a reserved grammar keyword. This adapter bounds IDs to
128 characters. Labels without an explicit ID retain their generated ID in the
accessible source record. IDs, labels, containment and flow kinds are preserved.

Quoted labels follow the upstream grammar: they cannot contain an embedded quote
or a line break, and backslashes are ordinary characters, not JSON escapes.
`%%` comments, an unquoted `title`, `accTitle:`, `accDescr:` and a multiline
`accDescr { ... }` are supported. Directions are `LR` (default), `RL`, `TB`, `TD`
and `BT`; reverse and vertical directions change the geometry.

| Element | Supported notation and rendering |
| --- | --- |
| Pools and lanes | `pool`, `lane`; labelled enclosing frames |
| Tasks | `task`, or `user`, `service`, `receive`, `send`, `manual`, `script`, `rule` followed by `task`; rounded task shapes with the exact task type written in the shape |
| Gateways | `xor`, `and`, `or`, `event-gateway`, `complex`; distinct diamond symbols |
| Start events | `start` with no trigger, or `message`, `timer`, `signal`; a single event ring |
| Intermediate catch events | `intermediate message`, `intermediate timer`, `intermediate signal`; a double event ring |
| Intermediate throw events | `throw` with no trigger, or `message`, `signal`; a double ring with filled trigger symbols where appropriate |
| Boundary events | `boundary message`, `boundary timer`, `boundary signal`; an interrupting double ring attached to a task |
| End events | `end` with no trigger, or `message`, `signal`; a thick event ring |
| Sequence flows | `a --> b`, `a -- condition --> b`; solid paths with filled arrowheads |
| Message flows | `a -.-> b`; dashed paths, a source circle and an open arrowhead, between different pools |

Explicit `none` is equivalent to omitting the trigger where that event position
allows no trigger. Flow chains such as `a --> b --> c` are retained as separate
connections. Message and sequence flows keep their distinct visual meaning.
Labels and connectors are SVG DOM elements with accessible descriptions. Literal
HTML remains text. Both the default and dark themes use the shared safe SVG
primitives; the extension does not weaken Mermaid's security configuration.

## Supported scope and validation

This is a diagram representation, not a BPMN execution engine or a claim of full
BPMN 2.0 interchange/conformance. Event-gateway and complex-gateway symbols do not
calculate activation rules. Task types are written explicitly; this renderer
does not claim to implement the complete BPMN task pictogram set.

The adapter validates declared endpoints, unique IDs, trigger/position
compatibility, containment, terminal event sequence rules, and participant
boundaries. Sequence flows cannot cross pools or attach to a pool. Message flows
must cross between different pools and cannot attach to lanes or gateways.
Start and boundary events cannot receive sequence flows; end events cannot send
them. An event at a message-flow endpoint must have a message trigger: only
throw/end events send messages, and only start/intermediate-catch/boundary
events receive them. Intermediate message events accept one message-flow
connection in their declared direction. These checks implement the relevant
endpoint rules in [OMG BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/PDF),
sections 7.6.2 and 10.5.2–10.5.4. General activities and pool boundaries can
send and receive message flows. It does not validate every BPMN behavioural rule or infer a missing event,
connection, process outcome, evidence record or execution condition.

Subprocesses, call activities, nested lanes, groups, data objects/stores,
annotations, associations and advanced triggers (`error`, `escalation`, `cancel`,
`compensation`, `conditional`, `link`, `terminate`, `multiple`,
`parallel-multiple`) fail with an explicit unsupported-feature or placement error.
They are not silently drawn as basic tasks or plain arrows. The vendor parser
still recognizes their original grammar, making future support additive.
Non-interrupting boundaries, transaction semantics, compensation semantics, XML
import/export and runtime execution are outside this implementation.

Source input is limited to 262,144 UTF-8 bytes before lexing. Parsed models are
limited to 128 elements, 256 flows and 2,000 characters per label or metadata
field. The lexer also counts elements and flows before entering the upstream
visitor. XML-invalid Unicode and control characters are rejected in source and
model text. Unknown attributes and incompatible analysis fields are rejected.

The layout ranks acyclic process elements by sequence flow. Cycles retain stable
declaration order and remain visible. Pools and lanes retain their nesting in
horizontal and vertical layouts. Orthogonal connectors avoid node shapes and
text; message routing penalizes overlap with sequence paths. A bounded routing
grid handles cases requiring additional bends. The renderer does not promise
crossing-free graph layouts or optimize the process design. If a connection
cannot be routed without crossing an element or its label, rendering fails
explicitly. Every original node and connection remains in the SVG's accessible
source details.

## Provenance and verification

The grammar is extracted from the MIT-licensed implementation in Mermaid
[PR #8166](https://github.com/mermaid-js/mermaid/pull/8166), pinned to
[`32b3737dc59262dd166ab258c7dc8a2c28e6df4a`](https://github.com/filipsajdak/mermaid/tree/32b3737dc59262dd166ab258c7dc8a2c28e6df4a).
This extension reuses the parser only. It does not import Mermaid private modules
or duplicate the pending upstream renderer/layout fork. The source manifest,
unmodified originals, licence and exact adaptation notes are in
`src/bpmn/vendor/`. Remove this registration when a released native Mermaid
implementation covers the required notation; do not shadow a future upstream
registration without a migration review.

Run `npm run build` and `node --test test/bpmn.test.mjs`. Tests exercise original
source blob identities, valid and invalid grammar, unsupported features,
semantic boundaries, input limits, all supported shapes and directions,
connector routing, literal markup, independent parses, and actual Mermaid 12.4
parser/render integration. A synthetic example has also been inspected as a PNG
produced by Inkscape from the generated SVG; this is separate from browser layout
verification.
