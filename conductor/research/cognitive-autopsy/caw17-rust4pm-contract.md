# CAW17 fixed synthetic Rust4PM consumer contract

## Scope and reuse

Issue #116; CAW17 depends on unchanged CAW16 PR #306 at
b149f0273379852c51336615592400a3e4a2b2bf. The new
tools/cognitive_autopsy_rust4pm.py calls prepare_trace_projection, which replays
the existing D3 source, recipient, cutoff, availability and partial-order rules.
No existing implementation, frozen protocol, project dependency or shared
contract is modified.

This qualification permits exactly one synthetic reference topology adapted
from upstream test_conformance.handmade_net at aarkue/r4pm
c9a2b9c611f9062c2bdffbbf505189924b1a7146 (Git blob
db0e41dfe49482a0d94390facf699f0497a48360). The adaptation changes only its
construction from PM4Py objects to the published native JSON shape. It preserves
all five places, eight transitions, labels, arcs, silent loop, initial marking
and final marking. The complete upstream MIT notice is retained.

There is no arbitrary-model or clinical-pathway admission API. A normative
model and a larger synthetic reference suite would require separate contracts
and evidence. The reference is independent of the trace: no discovery algorithm
is fitted on the control traces.

## Attempt interface

align_synthetic_trace(case, manifest, expected_fingerprint=..., attempt_id=...,
max_states=10000) returns one complete attempted-slot receipt. The manifest
remains a caller-declared synthetic activity/occurrence mapping, not a semantic
or human reference judgment.

Attempt identifiers must be nonempty strings of at most 128 characters, and
max_states must be an exact integer from 1 through 10000. A malformed attempt
identity or resource profile rejects the invocation before execution. A caller
must retain that invalid planned slot in its outer ledger. Once this envelope
is valid, invalid source/manifest binding returns an opaque invalid_input
receipt with planned_trace_count=1 and no source metadata. Fully valid but
unsupported projections retain the complete D3 evidence and reason codes.

Only a nonempty projection whose entire visible event set has one asserted
activity and complete strict D3 pair ordering reaches the native binding.
Unknown/tied/inconsistent order is not sorted into observed sequence. Absolute
times can remain unknown when the evidence establishes strict order. The
unchanged canonical packet and annotations retain every loss listed by CAW16.

The native request contains only the activity sequence, fixed synthetic net and
options. It does not contain source text, recipient, cutoff, source fingerprints,
expected cost, expected status or reference judgment labels. Reference/model
fingerprints and the original source-projection receipt remain controller data.

## Runtime boundary

The optional native package is r4pm 0.7.1, default variant, obtained as the
hash-verified CPython ABI3 manylinux_2_28 x86-64 wheel. Its native binary is
62,344,344 bytes with SHA256
ca124645209d54f75218b29e23da9a20e0b77bc1290dd93273ce70aadfc4cfae.
The adapter checks the native module's version, variant, file size and complete
binary digest before invoking its existing call_binding entry point. The
acquisition profile separately binds the complete wheel and licence texts.

This is a bounded optional-library consumer, not a tamper-proof import loader,
sandbox or build attestation. Python package initialization occurs during
import. The wheel was verified before the local installation; source-to-wheel
reproducibility, the realized binary dependency closure and a full transitive
licence audit remain unverified. The declared 492-entry source Cargo.lock
inventory is explicitly not that closure. No binary or wheel is published.

The one native function is process_mining::align_trace. It receives one thread,
16 MiB of upstream alignment-search memory, at most 10000 search states, unit
visible log/model costs, zero synchronous/silent costs and no automatic retry.
The memory value bounds the upstream search budget; it is not a cap on total
Python/process memory or native-library import. No hard wall-clock deadline or
process-isolation guarantee is supplied by this adapter. The frozen external
attempt list survives any process interruption; unfinished slots cannot count
as successes.

## Results and denominators

Every returned receipt contains planned_trace_count, eligible_trace_count,
engine_attempt_count and aligned_trace_count. Statuses distinguish invalid
input, unsupported projection, missing runtime, mismatched runtime, engine
error, resource limit, invalid engine result and aligned observation. Native
exceptions are reported through opaque reason categories; private exception
messages and paths are not copied.

Native output is bounded to 65536 string characters and at most 128 moves. The
adapter checks native output fields and integer ranges, binds every consumed
trace position in order, checks transition/activity labels and recomputes unit
log/model move cost. This validates the returned witness shape and source-index
mapping. It does not reimplement Petri-net token replay, alignment search or an
independent proof of optimality. The exact native response hash and normalized
result fingerprint are retained.

A positive cost is deviation from this explicit synthetic model. It is not
clinical error, causal truth, poor care, action optimality or general uncertainty
conformance. No empty or failed trace becomes a perfectly fitting observation.
No success-only fitness aggregate is computed.

## Frozen controls and evidence

The tests-first commit b62fb6e6d5eb09376ba34e26b6e5bf84318b7b4d freezes the
six controls and retains the actual missing-module pytest red (exit2). The
complete control fixture SHA256 is
cebf20da8170c7afe3a21316b2bfefaf9898775dd146d101ad59161b042b9863.

The actual local receipt retains all six slots: three aligned traces with
costs 0,1,1; one native state-limit failure; one unsupported projection; and one
separate interpreter where the optional wheel is unavailable. Four native
binding calls occurred. All six planned expectations held. The unit suite uses
explicit doubles and is separate from these native observations. Neither count
is a clinical benchmark, calibrated performance estimate or independent
upstream algorithm replication.

All outputs contain synthetic/public information only. No source corpus,
model inference, hosted workload or frozen PR #289–291 experiment is run.
Full repository/receiving CI and the remaining scientific prerequisites retain
their own gates. Agent acceptance, evidence-integrity and safety/privacy
reviews are attributed separately and do not imply independent human review.
