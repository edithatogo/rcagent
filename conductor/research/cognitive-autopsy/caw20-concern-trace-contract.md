# CAW20: deterministic caller-declared concern trace

This implements the first inspectable concern-to-response trace in CAW20. It
accepts only the existing **synthetic D3 decision view**. It does not extract
concerns, infer preferences, classify a response's meaning, score material
omission or judge care. The follow-on comparative CAW20 study remains open.

## Python boundary

```python
from tools.cognitive_autopsy_concerns import trace_concern_responses
from tools.faw10_d3_decision_view import assemble_decision_packet

packet = assemble_decision_packet(synthetic_case)
trace = trace_concern_responses(synthetic_case, packet, supplied_inventory)
```

The raw case is necessary for D3's existing replay/admission contract. The trace
reassembles it and requires exact canonical equality with the supplied packet;
a caller-created packet fingerprint is insufficient. Thereafter all lookups
use the admitted packet alone. D3 supplies exact D0 source-byte verification,
recipient availability, source-version entitlement and the cutoff projection.
Existing D0, D2 and D3 source files are unchanged.

## Inventory version 1

The complete authored input is in
`tests/fixtures/cognitive-autopsy-concerns.json`. It contains fictional meeting
accounts and no clinical records. The fixture is implementation test material,
not an independent performance reference.

The inventory object has exactly these fields:

| Field | Contract |
|---|---|
| `schema_version` | `caw20-concern-inventory-1.0` |
| `inventory_id` | Opaque caller-supplied identifier |
| `inventory_version` | Positive integer; booleans are invalid |
| `provenance` | Creator class, reviewer class or `null`, adjudication status and uncertainty declaration |
| `scope` | Exact D3 `case_id`, `permitted_view`, `recipient_id`, `cutoff_utc` and `view_fingerprint` |
| `concerns` | At most 64 objects with `concern_id` and `reference` |
| `responses` | At most 128 objects with `response_id`, `concern_id` and `reference` |

Opaque slot/inventory identifiers and creator/reviewer class names have 1–64
ASCII letters, digits, underscores, periods, colons or hyphens, beginning with
a letter or digit. They are identifiers, not narrative or evidence fields.
Provenance requires `creator_class`, `reviewer_class`, `adjudication_status`
(`not_adjudicated`, `caller_adjudicated` or `disputed`) and `uncertainty`
(`not_assessed`, `declared_uncertain` or `none_declared`). These are caller
declarations; this code neither verifies the review nor grants it authority.

A reference is `null`, or an object with exactly `event_id` and `evidence`.
For admission, `evidence` must exactly equal the named D3 event's complete
`SpanObservation`: case ID, evidence ID, source ID/version/hash, UTF-8 byte
coordinates, quote and verified flag. Canonical-byte comparison distinguishes
booleans from integers. It does not retokenise, repair coordinates or accept an
equivalent quote from a different version. A concern must name an event carrying
D3's caller-declared `patient_family_concern` label.

Each response must name an existing supplied concern slot. A response reference
may name **any other visible D3 event**; visibility does not establish that its
content answers the concern. A self-link cannot count as a response. Duplicate
concern IDs, duplicate response IDs, repeated admitted concern events and
repeated admitted event links to the same concern reject the inventory.
Distinct competing accounts are retained without choosing between them.

## Results and denominators

Malformed inventory structure, duplicate identities, dangling concern links
and mismatched scope raise fixed, input-independent `ValueError` messages.
Bad or unknown evidence references retain opaque slots with
`unknown_or_inadmissible_evidence`. No rejected quote, span, source identity or
exclusion reason appears in the trace or its fingerprint.

Every supplied concern remains in `concerns`. Its status is one of:

| Status | Meaning within the admitted view |
|---|---|
| `visible_caller_declared_response` | Admitted concern with at least one admitted caller-declared link |
| `no_visible_linked_response` | Admitted concern with no admitted link; supplied response slots may be unresolved |
| `unknown_or_inadmissible_evidence` | Supplied concern reference is unresolved; a visible response cannot resolve it |

At report level, `no_documented_concern_in_permitted_view` requires both an
empty supplied concern inventory and zero visible D3 concern events. An empty
inventory with visible D3 concerns instead reports
`documented_concerns_outside_inventory`. An empty D3 view with a supplied unknown
concern retains a `concern_trace` and its unresolved denominator.

`counts` separately reports supplied concerns, admitted concerns, supplied
response links, admitted caller-declared response links, concerns with at least
one such link, total visible D3 concerns and represented visible D3 concerns.
The represented and unlisted visible event IDs are explicit. For example, one
linked concern in a one-item inventory may coexist with two visible D3 concerns;
the other visible concern stays listed. The result supplies no percentage that
could obscure that distinction. Multiple responses count once in the
response-linked **concern** numerator.

Arrays retain caller inventory order. That order is not temporal evidence.
`output_fingerprint` binds the report excluding its own fingerprint field. This
includes the admitted D3 view and the public inventory projection, never raw
excluded case material or rejected reference contents. Inventory ID/version
identify the caller's inventory; the output is not an attestation of its
unreleased contents.

## Interpretation and validation limits

Absent, later and unavailable response references have the same unresolved
result. The trace cannot tell whether a response occurred, was delivered, was
understood or was adequate. No visible link does not establish omitted care.
Unlisted visible concerns show inventory selection relative to D3; they do not
establish that D3 labels capture all real concerns or patient/family voice.
Candidate-generated inventories require independent adjudication before they
can serve as comparative performance references.

Focused tests include exact source/version/byte boundaries, wrong actor/view/
cutoff, forged packets, unknown slots, visible inventory omissions, duplicates,
competing accounts and hidden-source noninterference. A valid mutation of an
excluded source that leaves D3 unchanged leaves the whole trace unchanged.
These are engineering checks of the synthetic contract, not clinical validation.
