# CAW17 bounded native consumer context — 2026-12-20

Track: cognitive-autopsy_20261107, issue #116. Ponytail full; engineering only.

## Readiness and reuse

Read AGENTS, CONSTRAINTS, conductor workflow and the selected specification,
plan, metadata, work packages, verification-and-reuse and process-mining protocol.
CAW17 depends on CAW16 and expressly permits a thin upstream consumer fixture.
The absence of an admitted clinical reference model does not prevent a synthetic
ordinary-alignment positive/negative control. CAW18 uncertainty capability,
CAW19 downstream empirical comparison and clinical interpretation remain separate.

This branch stacks on unchanged PR #306, exact
b149f0273379852c51336615592400a3e4a2b2bf. It consumes
prepare_trace_projection and the existing D3/source/time contracts. It adds no
inference engine, process algorithm, generic runner, experiment framework, new
project dependency, timestamp assignment or uncertain-order linearization.

## Qualified narrow route

Official r4pm 0.7.1 offers a CPython ABI3 Linux x86-64 manylinux_2_28 wheel:
16,438,555 compressed bytes; SHA256
e6608bfcf53cd266f2a2a8ad5f2a834280a233baa13ea8f0610580536d4123d1.
The inspected wheel has 135 entries, 63,761,016 uncompressed bytes and no
mandatory Python distribution dependencies. Optional Polars, PM4Py, tqdm and
test extras are not installed. Native import passed under Python 3.12.16,
x86-64/glibc 2.41. No Rust build toolchain is needed for this narrow route.

Binding source is aarkue/r4pm c9a2b9c611f9062c2bdffbbf505189924b1a7146.
Core v0.7.1 resolves to aarkue/rust4pm
450650ae612c0f1dd217db45b99249350c86d4b4.
The wheel contains the upstream MIT and Apache-2.0 texts; the fixture adaptation
uses MIT with the complete notice retained. A declared Cargo.lock inventory is
distinct from the realized binary dependency closure. No reproducible-build,
complete transitive licence audit or source-to-wheel attestation is claimed.

The authorized connector returns 404 for edithatogo/rust4pm. Fork divergence
therefore remains unverified; this consumer selects the independently pinned
maintained upstream, without claiming equivalence to the unavailable fork.

## Frozen reference and attempt design

The reference is the upstream test_conformance.handmade_net topology: a, optional
b/c, optional d, optional silent loop, e. No process discovery is performed.
Control expectations are fixed before the new module exists: a,b,e costs 0;
a,z,e costs 1; b,d,e costs 1 under unit visible log/model move costs and zero
synchronous/silent costs. These are expectations about this explicit synthetic
net, not clinical norms.

Six planned controls retain fitting, extra-event, missing-required, resource
limit, unresolved order and runtime-unavailable slots. The last runs in the
existing interpreter without the temporary optional-package path. Unit doubles
are identified as such and cannot count as native observations. The native
adapter replays the original source-bound projection, sends only activities and
this fixed net, pins the native binary identity, bounds states/memory/threads,
and keeps invalid/ineligible/unavailable/error attempts in its denominator.

Full canonical source evidence and annotation declarations remain controller
artifacts; they are not sent to the native engine. The activity sequence loses
the fields already identified by CAW16; those fields remain in the receipt.
A positive alignment cost means deviation from this reference model. It does
not establish clinical error, causal truth, action optimality or an uncertainty
bound. No clinical corpus, model inference, frozen study or held-out set is used.

## Delivery

Preserve PRs #289–291 and #306; no merge, integration, pruning or protection
change. Publish tests first and retain the actually executed missing-module red,
then implement, validate, obtain acceptance/evidence-integrity/safety-privacy
agent reviews and retain every correction and exact receipt. Agent reviews do
not become independent human or clinical validation.
