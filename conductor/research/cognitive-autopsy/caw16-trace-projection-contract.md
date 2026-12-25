# CAW16 trace projection and CAW18 capability ceiling

## Input and reuse

`prepare_trace_projection(case, manifest, *, expected_fingerprint)` is a pure, synthetic-only consumer of the existing public D3 assembler. It accepts one existing D3 case and a frozen manifest with exact schema/data class, declared root family, D3 view fingerprint and one annotation per visible event. Every annotation binds the exact event ID and binding digest, an occurrence declaration, and zero to four distinct bounded candidate activity names.

Annotations use `asserted_occurrence`, `asserted_nonoccurrence` or `uncertain`. They are caller declarations bound to source evidence, not independent semantic verification, clinical truth or proof of an action. Missing, duplicate, extra, stale or misbound annotations fail closed. The annotation envelope is bounded before fingerprinting; D3 retains its existing full source/clock/resource validation.

D2/D3 remain the canonical chronology; their graph checks, uncertainty summaries and pair table are reused. The existing narrative-to-D2 adapter remains the extraction path. No new parsing, chronology, graph, process discovery, conformance or inference algorithm is implemented.

## Eligibility and retained uncertainty

The receipt preserves the exact canonical D3 packet, every annotation and a complete event ledger. One planned trace remains present even for an empty visible packet. Source, singly declared activity and projected-event denominators are distinct; an unsupported projection has zero projected events without deleting its source events.

A sequence is prepared only when the visible packet is nonempty and consistent, each event has exactly one activity with asserted occurrence, and **every** D3 pair has a strict supported before/after relation. Only then may the existing topological display order supply the sequence. Tied, unknown, ambiguous and inconsistent ordering is unsupported; no one arbitrary ordering is presented as the observed history. The ordering basis is null unless a projection was prepared.

Unknown absolute event times may remain unknown when explicit source-supported precedence already determines the complete order. The activity-sequence interface does not require point timestamps, and this adapter never assigns one. All three D3 clocks, uncertainty, source spans, recipient/cutoff and partial-order support remain in the canonical packet.

The sequence loses source/clock/availability/assertion/partial-order-support information as an engine argument. The explicit loss list records those exclusions; canonical packet and annotations remain available as controller evidence. No lossy export replaces the source record. A future XES/OCEL adapter must use qualified upstream serialization and demonstrate round-trip retention or explicit loss rather than adding another local serializer.

## Upstream capability finding

The official Rust4PM site observed on 20 December 2026 identifies v0.7.1. Its [alignment API](https://rust4pm.aarkue.eu/docs/process_mining/conformance/case_centric/alignments/) describes `align_trace` as a Petri net plus `Vec<String>` activity sequence, and `align_variants` as an activity projection consumer. This reviewed interface has no input fields for time intervals, unresolved partial order, uncertain activities/case membership or uncertain event existence; its ordinary alignments do not establish uncertain-conformance bounds.

The [event-data model](https://rust4pm.aarkue.eu/docs/concepts/event-data/) and [format conversion](https://rust4pm.aarkue.eu/docs/how-to/convert-formats/) support event logs and OCEL interchange. Storing extra attributes does not prove that a conformance algorithm uses them as uncertainty. This is an explicit capability limit for the reviewed interface, not a claim that every upstream component lacks uncertainty functionality.

The [conformance guide](https://rust4pm.aarkue.eu/docs/how-to/check-conformance/) exposes search-state/memory limits and failed variants. Future consumers must set explicit small budgets and retain failed-variant denominators rather than treating a filtered aggregate as full coverage. The API documents perfect fitness for no traces; an empty or unsupported projection must never become a successful empirical alignment observation.

No package was installed or executed for this increment. Exact engine artifact and transitive licence admission, a provenance-bound reference process, resource controls, consumer fixtures and round-trip tests remain prerequisites for CAW17 runtime qualification. A pinned compatible published uncertainty comparator or clearly bounded supported interface is still needed for an actual CAW18 uncertain-conformance experiment.

## Claim and delivery limits

The receipt always records zero engine attempts, no execution, no conformance assessment, no runtime qualification, no admitted normative model and no clinical qualification. Process deviation would not itself establish unsafe care, cognition, causation or blame. The single declared family does not supply population inference.

This branch adds only the consumer, synthetic tests and context/contract/evidence files from base d67809c. Protected PRs #289–291, their frozen studies, shared plans and dependency/protection settings remain unchanged. Three attributed agent roles, strict typing and current-head receiving gates remain required.

