# AcciMap synthetic workflow qualification inputs

These four authored scenarios are related variants in **one development case
family**. They contain no real clinical records, observed human judgements or
facilitator qualification evidence.

| Scenario | Discussion task | State that must remain visible |
| --- | --- | --- |
| conflicting-accounts | Compare the simulated availability accounts and direct-path hypothesis | Contrary evidence, unresolved placement, unsupported hypothesis |
| management-versus-operations | Separate organisation-wide policy from local shift procedure under the original named hierarchy | Distinct placement rationale; candidate factor without an outcome connection |
| implemented-but-ineffective | Review the existing fallback action | Implemented status, ineffective result and residual risk |
| late-and-conflicting-clocks | Compare event, recording and recipient availability | Late recording, disagreeing availability assertions, unknown reviewer availability, asserted versus interval order |

`fixtures.json` freezes graph/record pairs, admitted D1/D2 input/output pairs,
explicit context links and the two named-profile rendering inputs.
`connected-packet.json` is the exact read-only connector result.
`healthcare.mmd` and `original.mmd` are generated Track 18 projections.

The baseline conflicting-account graph keeps its unassigned factor. The
separate healthcare drawing fixture makes an explicit authored placement
decision. That drawing does not claim that the baseline's placement question
has been resolved. The chronology scenario adds a separate source and evidence;
it preserves the original outcome statement and supporting source unchanged.

## Rebuild

From the repository root, with locked dependencies installed:

```sh
python evaluation/accimap/workflow-20261220/prepare.py
```

The generator invokes existing validation, extraction, chronology and conversion
APIs. Review changes to generated files as fixture changes; regeneration alone
does not validate their methodology. The focused tests compare actual API output
to frozen examples and separately check invariants and rejection cases.

## Bounded facilitation exercise

Use the existing [portable AcciMap method](../../../skills/rca-investigation/references/methods/accimap.md).
Give each analyst the same frozen scenario and record the graph fingerprint,
participant class, attempt status, all node placements and all edge statuses.
Ask each analyst to explain conflicting evidence, unresolved links, hierarchy
placement and the action's implementation/effectiveness distinction before
discussion. Retain initial sheets before showing another analyst's answers.

The evaluation interface currently scores **placement and declared edge-status
agreement**. Discussion quality, retained concern relevance, causal correctness,
cultural safety and effectiveness require their own rubric and authority; they
are not inferred from these two scores.

Every sheet contains exactly:

```json
{
  "analyst_id": "synthetic-analyst-a",
  "analyst_class": "authored-synthetic",
  "graph_fingerprint": "the exact graph_fingerprint(graph)",
  "status": "completed",
  "nodes": {"node-context": null},
  "edges": {"edge-policy-outcome": "hypothesis"}
}
```

Use the exact fingerprint returned by the API, not the explanatory placeholder
above. Missing keys are missing responses. Null node placement is explicitly
unassigned; `"abstain"` is an abstention. Invalid categories remain in the
denominator. Supply the complete expected analyst list even if an analyst gives
no response. Unknown or duplicate analyst/item identities reject.

```python
from tools.accimap_evaluation import evaluate_analyst_agreement, compare_corrections

agreement = evaluate_analyst_agreement(graph, record, expected_analyst_ids, sheets)
changes = compare_corrections(graph, record, initial_sheet, final_sheet)
```

Record independently measured elapsed time only when such a measurement
actually exists. The optional `measured_seconds` argument is a declaration, not
an observation made by the library. Keep initial/final sheets and their returned
fingerprints. Changed annotations need not be corrections.

## Browser and export scope

The new package tests consume these exact generated sources alongside two
rendering-only stress fixtures: long prose/unbroken labels and a 128-node,
256-edge graph. The stress cases do not claim canonical or facilitator validity.

The existing hosted browser harness measures actual SVG text bounds, overlap,
focus/scroll behaviour, accessible names, reading alternatives, both themes,
narrow viewport and 200% CSS zoom. It exports and reimports the SVG in the same
Chromium/font environment. That is a bounded export-fidelity check, not
cross-client qualification. Node/JSDOM checks cannot establish real geometry.

The complete graph and canonical record remain the evidence and action record.
Layout, a source-bound export and agreement scores do not establish causation,
preventability, action effectiveness or clinical qualification.
