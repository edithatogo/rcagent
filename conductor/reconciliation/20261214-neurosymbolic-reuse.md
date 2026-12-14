# 14 December 2026 — shared policy reuse and neurosymbolic boundaries

## Scope and source

The owner authorised implementation across active repositories, modular reuse,
minimal custom code and Rust first with Python where necessary. rcagent was
verified unarchived at master
`379669bbe71495bae9542cd4afa04dbd3edf7afc`. Open PRs #270–273 touched dependency
or unrelated workflow files; this increment does not change them. The portfolio
coordination record is
[repository-standards #448](https://github.com/edithatogo/repository-standards/issues/448).

Track 13 owns assurance; Track 17 owns DM02 policy integration; Track 12 owns
scientific evaluation and Track 20 owns timeline comparisons. Existing holds,
authority limits and historical receipts remain in force. This increment
changes no archived repository and admits no model or clinical deployment.

## Implemented boundary

[`crates/rcagent-decision-gate`](../../crates/rcagent-decision-gate/README.md)
is a thin Rust CLI over the shared, dependency-free `evidence-gate` crate at
repository-standards revision `690b81aabd23c0cfd99ef2b3a230807ac207e5e7`
([provider PR #449](https://github.com/edithatogo/repository-standards/pull/449)).
The existing DM02 validator optionally uses it through trusted broker-owned
`ContractContext.rust_gate`. Python remains necessary for the existing evidence,
JSON Schema and model integration. No duplicate validator or rule framework is
introduced; no Python dependency or learned component changes.

The shared policy preserves veto, escalation, invalid/uncalibrated/uncertain
abstention and bounded-continuation priority. Only eight checked Boolean facts
cross the process boundary. Missing or mismatched binaries, malformed output,
timeouts, execution failure and oracle disagreement invalidate the result.
An executable digest establishes configured identity, not source truth,
sandboxing or protection against concurrent filesystem tampering.

The original Python function is unchanged and frozen by its source SHA-256.
The new native lane checks all 256 Boolean combinations and retains compiler,
binary, provider and oracle identities. This is an optional parity guard;
default deployments still use the established Python path until their target
environment qualifies the native binary. No code-reduction, speed or accuracy
gain is claimed by sharing this small policy.

## Reuse decisions and remaining capability work

| Boundary | Current decision | Qualification before wider use |
| --- | --- | --- |
| DM02 disposition | One canonical Rust policy, tiny local protocol; retain Python oracle during qualification | Exact-head native parity, Python Quality, trusted binary provisioning and target-platform evidence |
| Source and evidence admission | Reuse the existing schema, source-byte, case/view, request and capability checks | Preserve supporting/refuting/unknown evidence and provenance when mapping additional producers |
| Temporal constraints | Keep `graphlib` and bounded domain rules | Use a maintained solver only for a demonstrated expressiveness gap; consistency, entailment, contradiction and `unknown` require separate outcomes |
| Learned timeline and extraction | Retain existing model-specific Python integrations and independent references | Preserve unavailable versus negative findings; source-bound matched arms and unknown-overclaim metrics precede promotion |
| Domain calculations | Keep auditable clinical/manufacturer-specific invariants | Replace generic machinery only when an existing upstream has matching units, rounding, missingness and failure semantics |
| New reusable deterministic work | Rust first, thin adapters into current owners | Freeze backend/source/rule versions, contract tests and removal path; no unqualified generic inference engine |

The small policy is not an entailment checker. A future solver's SAT result
only establishes consistency of its encoded premises; entailment requires a
separate query and explicit handling of inconsistent premises and `unknown`.
Models propose candidates; validation must retain the original claim and
evidence so contradiction is not flattened into a confident Boolean answer.
No backend is selected because it is installed or labelled neurosymbolic.

## Verification receipt

During authoring, Python 3.12.16 executed seven focused process-stub tests for
the adapter. They test fixed Boolean-only arguments, exact output, identity,
failure and disagreement semantics; they do not execute Rust. New DM02 matrix
tests exercise the real optional seam. Rust compilation, its parser tests,
the 256-case native comparison and full locked Python Quality were unavailable
in the authoring environment and must be established by exact-head hosted runs.
The [machine receipt](./20261214-neurosymbolic-reuse.json) retains this distinction.

The native lane targets Rust 1.100.1/Linux x64. Rust 1.74 is a source MSRV
declaration, not a measured compatibility result. Other native platforms,
resource/latency effects, operational deployment and clinical qualification
remain open. Withdraw the experiment by removing the broker's opt-in native
configuration; never suppress a selected backend failure or rewrite receipts.
