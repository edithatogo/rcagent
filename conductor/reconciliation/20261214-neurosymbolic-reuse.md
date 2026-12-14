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
repository-standards revision `45a7726d06d90de487e44ddbb58e6aaf170e8928`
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

## Prospective capability follow-up

The expanded owner request also asks what these libraries could enable beyond
code replacement. Three useful, conditional extensions fit the existing owners:

- **Source-bound relational derivation and retraction:** maintain conclusions
  with two independent supports; retract one support without losing the other,
  then retract both without retaining a stale conclusion. Test changes to an
  existing fact's source or confidence and a new negative match after derivation.
- **Known-at and effective-time constraints:** distinguish event time from
  evidence availability. A late correction may change a retrospective timeline
  but must not leak into a decision packet frozen before that evidence arrived.
  Include uncertain intervals, expiration, reinsertion and conflicting clocks.
- **Proof receipts and multi-source contradiction:** preserve complete source,
  view, rule and time bindings, together with supporting and refuting facts.
  A bounded or incomplete proof must be labelled as such; no confidence score
  establishes truth or authorises a continuation.

Keep the current `graphlib` and domain validators as the baseline. For a real
relational-memory gap, **Lemmalog at
`9cc2cf1bc050ddd67cc1c6b644953377b0b9ef9d`** is a Boolean challenger only.
Its [evaluator](https://github.com/JordyZomer/lemmalog/blob/9cc2cf1bc050ddd67cc1c6b644953377b0b9ef9d/src/eval.rs)
merges an existing fact's annotations without necessarily propagating a new
delta, uses unit aggregate annotations and caps stored witnesses. Default
negation-as-absence cannot represent clinical missingness. Those are decisive
conformance cases, not facts to hide with a confidence threshold.

For an actual RDF/stream-window requirement, select **Kolibrie core at
`3b3c0aff51ca0f8dd93b732d3e5d250f4f39c902`** as the alternative challenger.
Its [feature manifest](https://github.com/StreamIntelligenceLab/Kolibrie/blob/3b3c0aff51ca0f8dd93b732d3e5d250f4f39c902/kolibrie/Cargo.toml)
has empty defaults, while `ml` enables PyO3; keep that feature disabled for the
deterministic experiment. Its
[stream engine](https://github.com/StreamIntelligenceLab/Kolibrie/blob/3b3c0aff51ca0f8dd93b732d3e5d250f4f39c902/kolibrie/src/rsp_engine/mod.rs)
rejects DRed for cross-window SPARQL 1.2 RL with proofs; that proof mode derives
from scratch. No library supplies the application's source/time contract merely
by supporting windows or provenance.

Both candidates are **source-inspected only**: no build, benchmark, semantic
qualification or dependency adoption occurred. Freeze the precise requirement
and fixtures first; choose one challenger, require exact derivation/retraction
and receipt behavior, then measure realistic cold/warm cost and stale/unsupported
claim rates. Reject a backend that loses missingness, required provenance or
retraction correctness even if its feature list is broader. Track 17 owns the
relational/receipt contract and Track 20 owns bitemporal comparisons under the
existing Track 12/13 science and assurance owners.

## Verification receipt

During initial authoring, Python 3.12.16 executed seven focused process-stub
tests for the adapter at source `a2b45cd29f06eb9dff4be67f837da29c53229a0d`.
They test fixed Boolean-only arguments, exact output, identity,
failure and disagreement semantics; they do not execute Rust. A later isolated
Python 3.14.5 environment, using the repository's declared top-level validation,
test and lint pins, passed all 136 focused DM02/adapter tests and the changed
Python files' Ruff, ty and strict basedpyright checks. These tests exercise the
real optional seam. The first local type-check invocation resolved the wrong
Python environment; supplying the isolated interpreter fixed that configuration
error without changing code or typing allowances. This selected-dependency
environment is not the full project lock or complete repository gate. Rust
execution and full locked Python Quality require exact-head hosted evidence.
The [machine receipt](./20261214-neurosymbolic-reuse.json) retains this distinction.

The first hosted source failed native formatting and Python test-style checks;
those failures were retained and corrected. At source
`39d03700ce4c70a48174980f0bb1c177e7513528`,
[native run 49298491849](https://github.com/edithatogo/rcagent/actions/runs/49298491849)
passed formatting, clippy with warnings denied, both parser tests, compilation
and all 256 actual native comparisons against the frozen Python oracle. Its
provider was `690b81aabd23c0cfd99ef2b3a230807ac207e5e7`; the current source pins
the subsequently qualified provider `45a7726d06d90de487e44ddbb58e6aaf170e8928`
and must receive its own exact-head result. Python Quality at that checkpoint
still found a test-regex style issue; it was corrected without weakening the gate.

The successful Cargo run also fetched the provider repository's pinned Git
submodules. The policy crate has no Rust dependencies, but Git source retrieval
is not a minimal offline distribution. Packaging, rebuild and offline admission
remain separate from this source/behavior comparison.

The native lane targets Rust 1.100.1/Linux x64. Rust 1.74 is a source MSRV
declaration, not a measured compatibility result. Other native platforms,
resource/latency effects, operational deployment and clinical qualification
remain open. Withdraw the experiment by removing the broker's opt-in native
configuration; never suppress a selected backend failure or rewrite receipts.
