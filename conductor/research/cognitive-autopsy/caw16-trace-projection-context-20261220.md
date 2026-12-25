# CAW16–18 trace projection context — 20 December 2026

Base: `d67809c75f63098746b282b7cbc45c784ffc74ee`; Track12 issue #116.
Scope: one pure synthetic D3 consumer, its tests and review/evidence records.

The current specification, work packages, evaluation/process/reuse protocols and D2/D3 public contracts were inspected. D2 already provides source-bound three-clock uncertainty, complete pair relations and deterministic graph checks. D3 already reconstructs recipient/cutoff scope and suppresses unentitled future evidence. `timeline_linkage` supplies the existing bounded synthetic narrative-to-D2 path. D5's structured-log field is a simulated representation, not an XES/OCEL runtime. Rebuilding those contracts or algorithms is unjustified.

The measured remaining gap is the boundary between that canonical permitted packet and an ordinary ordered activity API. This increment will preserve the exact D3 packet, admit frozen event-bound activity/occurrence declarations, and prepare a sequence only when every visible event has one declared activity and occurrence and every visible pair has a consistent strict order. It must reject empty, tied, ambiguous or inconsistent traces for this projection. Unknown absolute times may remain unknown when source-supported strict order suffices; no timestamp is invented.

The maintained upstream Rust4PM documentation currently identifies v0.7.1. Its `align_trace` interface accepts a Petri net and an activity sequence; `align_variants` consumes an activity projection. This establishes an ordinary sequence interface, not uncertain time/activity/case/existence conformance bounds. The reviewed documents are:
- https://rust4pm.aarkue.eu/docs/process_mining/conformance/case_centric/alignments/
- https://rust4pm.aarkue.eu/docs/how-to/check-conformance/
- https://rust4pm.aarkue.eu/docs/concepts/event-data/
- https://rust4pm.aarkue.eu/docs/how-to/convert-formats/

Documentation is capability evidence, not a pinned runtime qualification. Upstream import/export must be reused after exact artifact/licence and round-trip admission; no local XES/OCEL serializer is added. Empty-log fitness and failed-variant aggregation need explicit future receiving controls. No engine, reference process, alignment result, model or clinical inference runs in this increment.

Ponytail full: reuse D3 admission/pair tables and evidence fingerprints; standard Python validation only; no new dependency, sorting/graph algorithm, runner or inference engine. Tests precede production. Only new files are owned. PRs289–291 and their frozen experiments, shared track plans/metadata and protections remain unchanged.
