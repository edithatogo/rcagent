# Decision models: implementation and qualification

Status: **Track 17 in progress; DM01 and DM02 software contracts/shared mappings received; the DM03 offline replay consumer received; PR #297 implementation qualification pending.** The current dispatch authorises local compute and free public runners for admitted public/synthetic work, with PR publication for integration agents. Model inference and empirical task qualification remain outstanding.

- [Specification](./spec.md)
- [Proposed interface contracts](./contracts.md)
- [Implementation and verification plan](./plan.md)
- [Metadata](./metadata.json)
- [20 December implementation and review receipt](./implementation-review-20261220.md)
- [20 December implementation validation record](./implementation-validation-20261220.json)
- [20 December received-binary native execution](./native-diagnostic-20261220.json)
- [20 December exact candidate and formal-inference assessment](./candidate-review-20261220.md)
- [Primary-source register](./sources.md)
- [16 December prospective decision trial queue](./trial-candidates-20261216.json)
- [Planning evidence and integration handoff](./planning-evidence.md)
- [DM01 bounded context and receiving map](./dm01/context-pack.md)
- [DM01 source-admission receipt](./dm01/source-admission.md) and [candidate manifest](./dm01/candidate-admission.json)
- [DM01 frozen study protocol](./dm01/study-protocol.md) and [machine-readable protocol](./dm01/study-protocol.json)
- [DM01 decisions](./dm01/decisions.md) and [verification receipt](./dm01/verification.md)
- [DM02 source/port mapping and rollback](./dm02/contract-mapping.md), [JSON Schema](../../schemas/decision-models-0.1.schema.json), [Python boundary](../../../tools/decision_model_contracts.py) and [synthetic matrix](../../../tests/test_decision_model_contract_matrix.py)

Historical planning baseline: `edithatogo/rcagent` at `37ca41fa2e7eeee8cc79e24efd5d7c0f915269f3`.
The request's `edithagoto/recagent` returned 404; the accessible repository and the existing project context identify `edithatogo/rcagent`.

Track 17 owns primitives, contracts, execution adapters and generic decision
policy. Track 12 retains clinical cognitive-autopsy experiments and the
semantic-support study; Track 13 retains shared assurance and integration;
Track 14 retains death-review applicability. Existing AcciMap and HEAPS owners
retain their scopes. The original shared integrator remains the integration
owner; this implementation lane publishes PRs without merging, pruning or
changing protections.

The [current plan](./plan.md#current-dispatch--20-december-2026) and
[dated receipt](./implementation-review-20261220.md) reconcile PRs #153,
#275–277 and #283 against actual receiving evidence. Shared nonexecuting
operation/status mappings are received; runtime/model registration and
clinical authority remain separate. The stable track identifier is
`decision-models_20261116`, portfolio Track 17.
