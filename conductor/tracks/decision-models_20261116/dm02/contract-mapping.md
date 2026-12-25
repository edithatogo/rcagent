# DM02 contract boundary, receiving allocation and rollback

Date: 17 November 2026, Australia/Brisbane.


## Receiving reconciliation — 20 December 2026

The bounded shared mapping and package implementation is received through
[PR #277](https://github.com/edithatogo/rcagent/pull/277), source
`a29904c02900ca8257103df0c0ef902b8b83c28b`, receiving commit
`ab23efb92ca988519341071470bd84dbf8fecaf0`.
The [receiving native run](https://github.com/edithatogo/rcagent/actions/runs/49475209902)
passed Linux, macOS and Windows, including extraction and repeated binary
parity. The [receiving Quality run](https://github.com/edithatogo/rcagent/actions/runs/49475209824)
passed all nine jobs. Current master at the inspected base retains the same
mapping implementation and this contract's accepted semantics.

This closes the pending model-free mapping/package receiving statement below.
The existing nine-way statuses, copied canonical payload, request binding,
non-retryable mapping and descriptive registry semantics remain the accepted
boundary. Provider execution, runtime registration and model qualification
retain their own admission evidence. The original scanner failures and optional
scanner's incomplete outcome remain in their historical receipts.

The [20 December receipt](../implementation-review-20261220.md) records this
reconciliation and the separate advisory composition continuation in PR #297.

## Historical allocation — 15 December 2026

The user's current instruction, **“Complete any remaining work”**, authorises
this reversible continuation. The current portfolio integrator has allocated
the following package to the existing Track 13 integration and Track 17 DM02
lane, based on received PR #276 at
`36a0a47c6e89b30abd884eb75d412acc0d6ae0b0`. This is a new allocation;
the November receiving request below remains historical and is not backdated.
Portfolio receiving evidence is tracked in
[central continuation #460](https://github.com/edithatogo/repository-standards/issues/460),
alongside the existing rcagent Track 13/17 issues #125 and #207.

- Implement pure shared-operation/result mappings in
  `tools/decision_model_contracts.py` with independent cases in the existing
  contract matrix. Reuse `Operation`, `OperationResult`, `validate_request`,
  `validate_result`, `registry_compatibility` and `idempotency_identity`.
- Include only the canonical DM02 and safety-work schemas in the existing
  Hatch wheel; add an installed-wheel regression. Dependency PRs #271/#273
  retain their version and lock changes; this package owns only the resource
  stanza in `pyproject.toml`.
- Retain the tested native executable and matching evidence through the
  existing three-platform workflow, then extract it and repeat the existing
  parity check. This is CI artifact qualification, not an installer or release.
- Maintain this mapping, the current plan/metadata and the DM02 context receipt.
  The integrator owns remote publication and receiving reconciliation. Shared
  ports, runtime registry/admission, canonical schemas and security workflows
  remain outside this implementation allocation.

The integrator accepted the following model-free mapping semantics on this
date; the dated receiving reconciliation above now records completion of this
bounded model-free package.
`runtime_route_eligible` remains false; no provider dispatch, model execution,
clinical authority, device deployment or production-registry promotion follows
from this allocation. Reverting these opt-in additions leaves existing callers
and the default Python policy path unchanged.

### Accepted operation and status semantics

`validate_operation_request` first consumes the existing `validate_request`
checks, including trusted context, capability identity and deadline. It then
requires exact shared/wire operation ID, idempotency key, finite numeric timeout
and privacy-mode agreement. It does not extend a deadline or infer permission.

`map_operation_result` consumes that binding and the existing result-inspection
path before any optional native check. A rejected request returns an empty
payload with `decision_model.invalid_request`; an invalid result or failed
configured native check returns an empty payload with
`decision_model.invalid_result`. Diagnostics do not echo provider values.

| Canonical DM02 status | Shared `OperationResult.status` |
| --- | --- |
| `ok` | `succeeded` |
| `abstained` | `rejected` |
| `unsupported` | `unavailable` |
| `invalid_input` | `rejected` |
| `invalid_output` | `failed` |
| `timeout` | `timeout` |
| `cancelled` | `rejected` |
| `unavailable` | `unavailable` |
| `error` | `failed` |

Every valid mapping retains a copied canonical result in `payload`, including
the original nine-way status, `advisory_candidate` authority and policy
disposition. The non-`ok` diagnostic is `decision_model.<original-status>`.
Thus `abstained` and `cancelled` remain distinguishable and do not assert a new
policy rejection; `succeeded` can carry `escalate` or `abstain` and never means
an action was approved. All mappings set `retryable=false`: this package owns
neither transport nor a retry budget. `DecisionModelPort` still has no provider
implementation or registration.

The existing `registry_compatibility` table below is the accepted descriptive
mapping. The existing `idempotency_identity` binds the key to task, case, view,
sources, privacy, capability and questions; there is no new cache or registry.
Changed bindings require fresh validation and identity. Existing runtime
registry/discovery validators and `route_request` retain their own nonexecuting
eligibility boundary. No model capability is promoted by this mapping.

The installed-wheel regression uses the existing Hatch build backend and uv
to build/install outside the checkout, then runs isolated Python against the
installed modules. Only the exact canonical DM02 and safety-work schema bytes
are added to the wheel. This establishes those validation-resource paths,
not packaging qualification for every other tool in the repository.

The following sections retain the original 17 November contract baseline.
The new dated allocation above supersedes only its pending model-free shared
mapping portion; production registry/runtime admission remains separate.

## Authority and exact scope

The user authorised DM02 implementation, PR checks and merge. DM01's
[receiving map](../dm01/context-pack.md), [synthetic study](../dm01/study-protocol.md),
[contract proposal](../contracts.md) and current Track 13 interfaces were
reconciled before implementation. DM02 adds an **opt-in research companion**:
one [JSON Schema 2020-12](../../../schemas/decision-models-0.1.schema.json),
a checked [Python boundary](../../../../tools/decision_model_contracts.py)
and synthetic [tests](../../../../tests/test_decision_model_contract_matrix.py).

There is no import into the workbench, clinical application, registry or
routing engine. This is not model admission, a generation API or an approval
record. Source, access, jurisdiction, effective policy and review decisions
continue to originate with existing owners. The trusted source context is
separate from provider wire objects; provider instructions cannot create it.

### Proposed exclusive file allocation

| Owner | Exact path/scope | Disposition |
|---|---|---|
| DM02 isolated source | \`tools/decision_model_contracts.py\` | No upstream port modification |
| DM02 JSON authority | \`conductor/schemas/decision-models-0.1.schema.json\` | Version \`decision-models/0.1\` only |
| DM02 assurance | \`tests/test_decision_model_contracts*.py\` | Synthetic fixtures and Hypothesis |
| DM02 Conductor | \`conductor/tracks/decision-models_20261116/dm02/**\`, this track's local plan/index/metadata | No portfolio number allocation |
| Track 13 coordinator | \`tools/evidence_ports.py\`, \`tools/runtime_lab.py\`, \`conductor/schemas/safety-work.schema.json\`, runtime registry and shared CI | **Unchanged; receiving acknowledgment required** |
| Track 12 | Scientific datasets, references, estimates, groupings | Unchanged |
| Track 14 | Statutory applicability and death-review profile | Unchanged |

The [receiving handoff](https://github.com/edithatogo/rcagent/issues/125#issuecomment-6943868352)
requests the existing sole shared integrator's explicit agreement. The
standalone contract may be code-reviewed and merged as a nonoperational,
unconsumed research artefact; neither a green workflow nor the merge
substitutes for shared receiving acceptance.

## Wire and semantic mapping

- **Canonical schemas:** JSON Schema 2020-12 is normative for three discriminated
  messages (\`request\`, \`result\`, \`capability\`), each closed to unknown fields.
  All have an explicit \`decision-models/0.1\` version. The module uses
  \`Draft202012Validator\` with \`FormatChecker\`; wire parsing rejects oversize
  payloads, duplicate keys, non-finite constants/overflows and scalar roots.
  Strict JSON typing does not coerce booleans or numeric strings into numbers.
- **Identity and source domain:** request/result bind request, task-spec, case,
  view, source-manifest and capability hashes. The view hash is SHA-256 over
  *exact UTF-8 view bytes* provided by the trusted broker, not a stripped or
  re-encoded renderer digest. The capability and ordered candidate-set hashes
  use the existing \`tools.evidence_core.fingerprint\` canonical-JSON domain.
  They are deliberately distinct hash domains. Trusted anchors must remain in
  the same case/view and permitted source window, have matching source-byte
  digests and exclusive UTF-8 byte offsets; extracted strings require exact
  decoded span equality. No original source bytes are included in the wire
  result.
- **Existing ports:** \`Operation\` remains the owner of timeout, idempotency
  and privacy concepts. \`DecisionModelPort\` is a Protocol companion whose
  \`evaluate\` method has no implementation or registration. A future owned
  adapter maps \`result.status\` to existing \`OperationResult\` statuses,
  diagnostics and bounded retry rules; it must not treat a schema-valid answer
  as an accepted safety-work finding or a completed action.
- **States and runtime registry:** \`candidate\` and \`contract_tested\` map
  descriptively to \`interface_contract\`; \`measured_research\` and
  \`task_qualified\` to \`experimental\`; \`unavailable\` and \`withdrawn\` to
  \`unavailable\`. Those are **not writes or promotions**.
  \`runtime_route_eligible\` always returns false in this model-free package.
  Existing \`allow_remote_code=false\`, \`allow_external=false\`, no-model
  registry and prohibited governed-private routing remain unchanged.
- **Primitive semantics:** Noul is a bounded yes-probability; exclusive
  Choice/Score distributions have exact labels and sum to one within 1e-6;
  independent multi-label Choice need not sum to one. Candidate ordering and
  ontology identity remain bound. Ordinal summaries preserve original native
  semantics and direction. \`found<0.5\` forces null/missing, while equality is
  eligible under the frozen task rule; non-null values require source anchors.
  Typed number/date/image results cannot assume units, calendar precision,
  media coordinates or transforms. Box coordinates are normalized [0,1] with
  strict positive width and height; count and duplicate constraints apply.
- **Calibration and policy:** \`calibrated_probabilities=null\` is not zero;
  a populated calibration must name a matching trusted calibrator. An
  unmeasured or changed tuple cannot inherit another result's calibration.
  A deterministic broker policy, not model text, determines
  \`candidate_for_review\`, \`continue_bounded_step\`, \`escalate\`, \`abstain\`.
  Privacy/authority vetoes abstain; applicable hard-review/source-conflict
  signals escalate; invalid, unavailable, uncalibrated or uncertain inputs
  cannot become low-risk passes. No model can set \`approved\`, \`clinically_safe\`,
  \`action_effective\` or a statutory classification.
- **Error precedence:** bound parsing/size/version, schema/type,
  request/capability, identity/privacy/view, primitive semantics, calibration/
  policy, candidate mapping. Model-free validators return safe stable diagnostic
  classes and do not echo private source text. A later transport adapter must
  preserve attempt-level timings, retry budgets and the original deadline.

## Matrix, independent tests and limits

The independent synthetic C01–C42 test cases cover malformed JSON,
probability and label invariants, ontology/category identity, changed source
bytes and Unicode offsets, typed extraction, dates/units/regions, explicit
non-success statuses, capability denial, source and permission vetoes,
idempotency drift, calibration invalidation and forbidden approval/action
transitions. Hypothesis exercises Noul floating point and box geometry.
The [design matrix](../contracts.md#7-concrete-acceptance-fixture-matrix) is
broader than the DM02 software contract: e.g. correlated models, actual
prompt-injection resilience, candidate-retrieval recall, clinical review and
cross-model variation require later DM03–DM09 empirical packages. A model-free
negative test does **not** discharge those scientific controls.

JSON Schema checks shape; Python semantic checks depend on a
broker-provided \`ContractContext\`, not a caller-provided authorisation.
The current controls deliberately cannot show a valid model execution or
operational view: no inference, provenance of real cases, runtime isolation,
terminology rights or calibrated operating point is claimed.

## Backwards compatibility, invalidation and rollback

The new contracts are opt-in and have no production consumers. Existing
safety-work v1.1, record fingerprints, workflow status, runtime registry,
historical receipts and output renders are byte-unchanged. Unknown
\`schema_version\`, unsupported primitives, runtime changes, mismatched
task/rubric/source/capability/ontology/candidate hashes and stale source
anchors fail closed. Reusing an idempotency key with a changed bound view
computes a different identity; future caches must reject the collision
rather than reuse a prior answer. No automatic version migration is provided.

Rollback is **non-activating**: leave the companion unimported, remove any
future adapter registration through its owner, and revert the DM02 companion
files if necessary. No data migration, source rewrite, previous runtime
promotion or irreversible action is required. A future DM03 adapter must
supply its own compatibility tests and expiry/removal test; a model-free
pass cannot enable it.

## Historical receiving checkpoint — 17 November 2026

The current shared coordinator remains the sole owner of shared interface
allocation and production mapping. The DM02 proposal asks that owner to
accept or return the isolated paths and mapping before DM03/DM04 consume
them. Without an explicit receiving acknowledgment, **Checkpoint A2 is
engineering-qualified only; shared production integration remains held**.

## Review clarification — 30 November 2026

For the unpublished decision-models/0.1 companion, `rubric_hash` binds the
canonical fingerprint of the object containing `rubric_id`, `ordered_levels`
(including descriptions and explicit severity order) and `severe_level_ids`.
The independently supplied broker `trusted_rubrics` map must contain that
same digest. No wire-supplied assertion can substitute changed rubric contents.
This is a pre-integration definition; no runtime registry is modified.

Schema diagnostics use trusted schema paths, never instance values, instance
paths or upstream error messages. Schema-valid finite integral JSON floats
are accepted for integer counts, severity order and deadline comparisons;
raw identity hashes still bind exact representations. Successful exclusive
Choice requires one selection; an empty prediction uses explicit abstention.
Calibrated exclusive Choice/Score distributions must also sum to one within
the existing tolerance; independent multi-label probabilities remain independent.
