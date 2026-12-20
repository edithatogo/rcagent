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
evidence integrity and safety/privacy/accessibility. All three inspected the
repair a08afa9e7feb7fd3a0dd1d4be3e7c84e56fdfe6f. This is separate-role agent
review, not a claim of independent model families or independent human review.

| Finding | Disposition in this candidate |
| --- | --- |
| Statement withdrawal hidden beside reviewed provenance | Explicit visible withdrawal/late states; regression and fixture |
| Incomplete canonical typed and provenance references | Reused REFERENCE_TARGETS plus provenance source/author/reviewer roles |
| Graph, source, reading and final-envelope limits inconsistent | Shared 160-node/256-edge, source and envelope limits |
| Empty graphs admitted only by Python | Both producer and consumer reject empty graphs |
| Per-container cardinality admitted only by Python | Matching 32768-array-entry/16384-object-key bounds |
| Numeric spelling and JavaScript fidelity | Preserved reading_json; reject unsafe magnitude and negative zero |
| Checksum-only semantic acceptance | Source replay and exact canonical-byte comparison |
| Boolean/numeric equality accepted by Python dictionary equality | Exact JSON-type regression and canonical-byte replay |
| Caller-owned object changes during async validation | Detached snapshot before awaiting digest |
| Missing fixtures silently remove browser coverage | Required committed Python-produced fixture |
| Export lacks complete accessible reading | Referenced description, source metadata and reading panel |

The bounded Python projection was executed against pinned-base
evidence-core/interface/schema files. It preserved input immutability,
deterministic replay, implementation/effectiveness separation, withdrawal,
contradictory relationships and balancing harm; four modified-envelope probes
were rejected. That execution produced the committed browser fixture.

The subsequent focused execution completed **21 pytest cases** (one upstream
AnyIO pytest deprecation warning), Ruff checks and formatting, and ty checks
for both changed Python files. Repeated execution of the same cases is not
counted as additional coverage. Actual interpreter: Python 3.12.16; pytest
9.2.0, Ruff 0.17.4, jsonschema 4.26.0 and ty 0.0.108. These were scoped temporary
dependencies, not the complete repository's locked validation environment.

Executed Python source SHA-256:
- tools/investigation_representations.py:
  963ab563c7ecef4e08c731cd9c530a843226eec8556d3b8d54555e574abeebfe
- tests/test_investigation_representations.py:
  6a5b8da952af4c37271190c638dcd73571fc43ae6ca85448e38fa794328116d6

The persistent workspace filled and temporary workspaces repeatedly reset.
The latest npm installation and basedpyright process were interrupted by an
execution-service disconnect (exit 137 and 247 respectively); neither is a
passing result. Actual Node, browser and full-repository validation remain
unestablished for this candidate. Earlier hosted receipts do not qualify it.

The browser suite requires the Python-produced fixture to exist. Missing
fixtures fail rather than remove coverage. Prepared checks include three
viewport presentations (the enlarged presentation uses CSS zoom), both
themes, actual SVG geometry, contrast, visible withdrawal/effectiveness states,
keyboard access and same-host export reimport. These do not establish every
SVG viewer or actual assistive-technology use. Genuine hosted execution is
required and the original guard is intact. The earlier candidate's Quality
and Mermaid workflow runs remained queued when inspected.

A final targeted review must confirm the last admission corrections at the
published revision. Source review and scoped passing Python checks do not
replace current-head browser and full validation gates.

## Delivery boundary

This branch is for reviewed PR handoff only. Other agents own integration and
merging. No branch pruning, software release, privacy admission or clinical
qualification is authorised or claimed. IR03 acceptance is limited to the
actual passing source/fixture/configuration evidence; other IR leaves stay
open until their own canonical and rendering qualification is demonstrated.

## Subsequent Node execution and source-review closure

All three original review roles closed their residual Python source findings at 816292697327f6a2c497944eb08241744573383d. A later actual Node build found TS2352 in the canonical host's structural cast. The repair constructs the checked typed result from guarded fields, preserving the detached snapshot and exact reading semantics; no type suppression or dependency change was used.

On the base commit plus repaired host blob 48a74625e70f9575df0be2f9cd5132e0ce3f881c (tree b25770f98016c780516198045e8e81a3c71b0c39), the package build, strict browser-entry type check and Node coverage gate passed: 538 cases, zero failures/skips; 99.09% line, 91.92% branch and 99.81% function coverage. The existing thresholds remained unchanged. The repaired host itself measured 99.17% / 93.85% / 100%. These are Node/JSDOM and parser checks, not actual browser geometry.

Runtime: Node24.24.0, npm11.21.3, locked TypeScript7.0.2 and Mermaid12.4.0. Locked npm installation used --ignore-scripts and a task-local cache. The package engine requests Node26.15.0, while the existing hosted workflow uses24.23.0; npm emitted an engine warning. This difference remains an explicit limitation and no engine/dependency policy was changed. Genuine hosted execution and full repository validation remain pending; the host guard was not bypassed.

## Strict Python follow-through

The scoped basedpyright1.40.2 run found one strict-type comparison diagnostic: the negative-zero branch compared an explicitly narrowed float with integer literal0. The comparison now uses float literal0.0, preserving the finite-number/negative-zero rule. Basedpyright then reported0errors,0warnings; ty and Ruff passed for all four IR03/IR04 Python files. Final IR03 adapter SHA-256 is02146c78690c6bfff06dd7b96d985ce812df57f0533c1b3cfba2920cb5bf5347; the earlier adapter hash above identifies the previous executed revision. No validator suppression or baseline change was introduced. A first scoped basedpyright invocation failed because its packaged Node dependency was absent; installing that declared dependency resolved the environment issue.

## Literal-label fidelity follow-through

Actual pinned Mermaid parsing exposed a text-fidelity defect in the harmless source phrase `factor: workstyle:plan&review`: its entity preprocessing changed the ampersand representation after a raw `style:` substring. The shared literal encoder now encodes colons numerically. The source text, canonical identity, withdrawal, uncertainty and review states are unchanged. The action fixture contains the original generated-synthetic literal phrase so the actual Mermaid parser regression checks the complete canonical statement.

That correction also revealed that the host's directive scan mistook a semicolon within a quoted label for a statement boundary. The scan now masks quoted spans for admitted generated native flowcharts before inspecting directive words. The exact line grammar still validates the original source, and configuration, raw-markup, external-resource and SVG restrictions remain in force. Actual parser regressions preserve both encoded-colon prose and benign literal semicolon prose.

The repaired scoped Python run passes 22 IR03 and 30 IR04 cases (52 distinct cases total), Ruff lint/format, ty and basedpyright. Both fixtures were regenerated and replayed through the actual adapters. One first rerun failed an obsolete raw-colon source assertion; correcting it to assert the literal encoding resolved that test without changing the canonical data. Current core-only host source separately passes its build, strict browser-entry typing and 23 selected Node cases (21 canonical plus two literal regressions), with no failures or skips. This focused current-source result is distinct from the previously recorded full 538-case package gate. It is not genuine browser evidence.

Current executed SHA-256:
- tools/investigation_representations.py: ad03de5702c11304573e44f4e009f7ea7bba7a9c4a3f4a8515e89d7d0955f253
- tests/test_investigation_representations.py: 20efbaf14bdd8e6283ea8981723eb14ed39b5bf6369a212db13d9c16405d9fdc
- src/canonical-view.ts: 79cf086d5d53e8d817a4b8a1a8d3064b2303baff5162510a4bf9566108da81a8
- test/literal-labels.test.mjs: b6bfa8abce809f3724b770814518a429280c7b99c37c03f719e39201f9e10e7d
- examples/canonical/action_traceability.json: c34cdfdab1b53a254d09c504a1f7704f5ea990ce43aa64a06598b8c4ad24212a

Package paths in this list are relative to packages/mermaid-investigation-diagrams. The existing genuine-hosted-browser guard is unchanged. Current-head browser and full repository acceptance remain open.

Three separate source-review roles (methodology, safety/evidence and independent acceptance) closed the literal repair at core tree7c8d93441c3565504451205aa0c36d995b5b0942. They confirmed preservation of the original quoted-line grammar and the complete canonical statement; no blocking source finding remained. These are separate agent roles, not different model families or independent human review.
