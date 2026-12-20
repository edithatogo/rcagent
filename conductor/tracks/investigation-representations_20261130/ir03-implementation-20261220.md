# IR03 source-bound action representation

## Scope and ownership

Client date: 20 December 2026, Australia/Brisbane. Base master:
d67809c75f63098746b282b7cbc45c784ffc74ee.

This family implements the synthetic action/evidence projection for #163/#185
and a reusable native Mermaid presentation adapter. Track 18 owns these new
adapter/test files and the narrow existing browser-host wiring. The shared
canonical schema, public registries, Track 15 AcciMap and other specialist
implementations remain owned by their existing agents.

The source profile is RCA2 version 2, January 2016. See
[the method-source review](./method-sources-20261220.md). This is a source-state
projection, not a complete RCA2 investigation or an operational approval.

## Contract

Call tools.investigation_representations.project_actions with a validated
safety-work 1.1 record, its expected canonical fingerprint, fully_local privacy
mode and an explicit generated-synthetic system of record. A synthetic label
does not establish actual synthetic provenance or de-identification.

The adapter reuses evidence_core validation, collection identities and typed
reference targets, and interface_actions.render_view. It preserves the whole
canonical record; visible labels preserve assertion kind, review state,
withdrawal, uncertainty, source screening/late states and separate action
implementation/effectiveness declarations. Explicit relationships and stored
typed references have different labels. Supersession does not erase history.
An implemented action may remain ineffective or associated with balancing harm.

The view neither changes the record nor approves, sends, closes, publishes or
updates an external action. It does not estimate causal effectiveness.
Canonical 1.1 does not supply due dates, measure definitions or effectiveness
review dates; those remain explicitly unavailable. Existing action-management
contracts retain authority over richer action records.

The generated Mermaid uses native flowchart syntax, synthetic generated node
IDs and literal encoded labels. The new host delegates existing extension
syntax to the existing standalone wrapper. No new diagram engine is added.
The native host accepts only the generated node/relationship statement subset,
at most 160 nodes, 256 edges, 262144 source bytes and a 2 MiB view. Python also
bounds the input/reading separately at 1000000 bytes, validates its final
envelope and rejects numbers outside the JSON safe-integer range or negative
zero. These conservative representation limits do not change canonical schemas.

reading_json preserves the producer's exact numeric JSON spelling. The digest
covers all envelope fields except the parsed reading and digest itself; the
host compares parsed reading with the preserved bytes. Checksums bind content,
not authorship or truth. Python verify_view replays IR03 from the bound source.
The host snapshots input before asynchronous digest validation.

The exported SVG includes its accessible title, complete explicitly referenced
reading description, declarations and source metadata. The host supplies a
focusable scroll viewport and the complete reading panel. Actual assistive
technology use is not established by source inspection.

## Review and execution evidence

Three separate agent roles reviewed source commit
9936b22121a47d47ef56a398eb77cd16c9aa81b1: acceptance/method semantics,
evidence integrity and safety/privacy/accessibility. The reviewers returned
concrete findings. The subsequent repair addresses visible statement
withdrawal, missing typed references, inconsistent budgets, numeric fidelity,
semantic replay, caller-owned mutation across digest validation, missing
browser-fixture gates and exported reading accessibility.

The bounded actual Python projection was executed from exact prepared source
and pinned-base evidence-core/interface/schema files in an isolated temporary
directory. It passed deterministic replay, no-input-mutation, preservation of
implemented/ineffective/withdrawn/contradictory/balancing-harm states, and four
modified-envelope rejection probes. That run produced the committed browser
fixture. This is a smoke check, not the pytest, strict-type or browser suite.

The persistent workspace filled and temporary workspaces repeatedly reset.
Locked npm and focused Python dependency installation completed in earlier
temporary checkouts, but those installations were lost. A later scoped pytest
attempt could not start because the execution server returned HTTP 502.
Do not count tool installation, prepared tests or earlier hosted receipts as
current execution evidence.

The browser suite requires the Python-produced fixture to exist. Missing
fixtures fail rather than remove coverage. Its intended checks include the
existing three viewport presentations, both themes, actual SVG geometry,
contrast, visible withdrawal/effectiveness states, keyboard access and export
reimport. Genuine hosted execution is required; the original guard is intact.
Current-head CI and a second review of the repairs are still pending at this
preparation stage.

## Delivery boundary

This branch is for reviewed PR handoff only. Other agents own integration and
merging. No branch pruning, software release, privacy admission or clinical
qualification is authorised or claimed. IR03 acceptance is limited to the
actual passing source/fixture/configuration evidence; other IR leaves stay
open until their own canonical and rendering qualification is demonstrated.
