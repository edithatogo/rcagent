# SEIPS work-system views

`seips-beta` is an optional external Mermaid diagram. Register the exported
`seips` definition with `mermaid.registerExternalDiagrams([seips])` before using
it. It displays supplied work-system descriptions and their explicit relations.

## Supported grammar

```text
seips-beta
option mode=as_done
node p person "Participant"
node t task "Review notifications"
node q process "Notification review"
node o outcome "Review state not yet established" status=unknown
edge pt p -> t "Performs task" kind=interaction
edge tq t -> q "Task is part of process" kind=process
edge qo q -> o "Recorded process-outcome relation" kind=outcome status=unknown
```

The five work-system node types are `person`, `task`, `tool`, `organisation` and
`environment`. `process` and `outcome` have separate regions. A person can
represent a staff member, patient, family member or team; the grammar does not
infer their role from a label. Categories may have multiple nodes or be absent.
A partial inventory is allowed and does not establish a complete assessment.

Specify `mode=as_done`, `mode=as_imagined` or `mode=comparison`. In a single-view
diagram, a node or edge may repeat `view=as_done` or `view=as_imagined`, but it
must match the mode. In comparison mode **each node requires its own view**, and
both views must occur. Shared `canonicalId` metadata can identify an author's
intended correspondence, without merging the two declarations.

| Edge kind | Supported relationship |
| --- | --- |
| `interaction` | Any explicitly described relation between distinct nodes in one view. |
| `process` | Work-system component or process to a process. |
| `outcome` | Process or outcome to an outcome. |
| `feedback` | Process or outcome to a work-system component or process. |
| `comparison` | Same node category across opposing views, in comparison mode only. |

Ordinary edges cannot cross between observed and planned descriptions. A
`comparison` edge is an author's comparison statement, not an activity or causal
path. It cannot have a single `view` annotation. Same-view cycles and parallel
relations are allowed; self edges are not supported. No relation is generated
from category membership, proximity or a shared canonical ID.

Common titles, accessibility descriptions and metadata are supported, including
`status`, `evidence`, `counterevidence`, `uncertainty`, `source`, `recordedAt`,
`availableAt`, `canonicalId` and `review`. Metadata is retained as supplied and
does not establish the truth of a claim or verify a source.

## Method boundary

[Carayon and colleagues (2006), *Work system design for patient safety: the SEIPS
model*](https://pmc.ncbi.nlm.nih.gov/articles/PMC2464868/) describe five interacting
work-system components, processes and patient, employee and organisational
outcomes. The framework is descriptive: it does not determine a specific effect
from changing a component. This implementation likewise does not calculate
causal contribution, scores, outcome probabilities or comparative superiority.

The three view modes, edge keywords and comparison constraints are this package's
representation choices. They are not a complete encoding of every SEIPS variant
or an assertion of conformance to a SEIPS version. An `as_done` label records the
author's claimed perspective; the renderer does not verify observation quality.

## Example and verification

[The synthetic example](../examples/seips.mmd) compares a queue-review description
with a written plan while retaining unknown outcome status. After `npm run build`,
run `node --test test/seips.test.mjs`. Tests cover mode consistency, typed
relationships, forbidden cross-view activity links, immutability and actual
Mermaid detection/SVG rendering. They do not establish browser geometry,
accessibility conformance or the validity of an investigation. Use a scrollable
host for wide diagrams; complete declarations and descriptions are also present
in the SVG.
