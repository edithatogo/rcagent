# Independent pedigree runtime and interchange review

## Status

Review completed against the file snapshots and exact identities in `manifest.json`.
The reviewed base snapshot was restored from rcagent commit
`8d0af5f510376e99183b9f4a7f4f26e8b071bd13`; the reviewed implementation is an
uncommitted working candidate, so the file identities are authoritative. Root
reported initial published candidate `b64c72a4d5da214ef3c58774b4703e5a68865b7e`;
this review does not independently assert that every reviewed file equals that
Git tree. Root is correcting the findings before its final candidate publication.

**Disposition: changes required for the parental-role export conflict.** The
remaining wording and loss-report issues below should also be reconciled.
This is software review evidence, not clinical qualification, hosted browser
evidence, merge evidence or permission to use clinical data.

## Findings

### R1 — conflicting parental roles can be exported without a loss entry

`src/interchange.mjs`, `exportPedigree`: an explicit `parentSlots` entry can select
a reported genetic relation whose supplied `role` contradicts the selected
slot. The implementation then marks the role field as consumed. Ordinary
synthetic input with `A -> B, role: paternal` and
`parentSlots.B = { paternal: null, maternal: 'A' }` exports A in B's maternal
column and produces no diagnostic for `/parentages/0/role`.

The exact output and source hash are recorded in `probe-results.json`.
Root accepted the finding and chose to reject mappings that contradict a
supplied explicit paternal/maternal role. That correction was not part of the
initial snapshot and must be verified before this finding is closed.

### R2 — remapped identifiers and an unspecified role need loss entries

`src/interchange.mjs` unconditionally marks canonical person IDs and selected
parent/child IDs as consumed even when `externalIds` substitutes different
values. The reduced return value contains no reverse mapping. Those original
canonical values are therefore absent from that output and should retain
field-loss entries or receive precise remapping diagnostics. A supplied
`role: unspecified` likewise does not survive conversion to a concrete parental
slot and must not be silently marked consumed. Root independently raised this
adjacent issue; the reviewer agrees with its proposed correction.

### R3 — legacy legend text contradicts expanded rendering

`src/layout.mjs`: the legacy `shadingFinding` fallback says no finding is selected
even when `shadingConditions` selects explicit conditions. The statement that
solid parentage lines show genetic links also needs to acknowledge gestational
links, which use solid lines and explicit typed descriptions. The full source
model and typed relationship text are preserved, but the legend is misleading.

### R4 — accessible person text mislabels a computed shape as supplied

`src/renderer.mjs`, `person`: its description uses `supplied ${node.symbol}`.
For pregnancy outcomes, `node.symbol` can be a computed triangle while the
supplied `displaySymbol` remains a square, circle or diamond. The accessible
description should identify the supplied symbol accurately and distinguish the
rendered outcome glyph. Canonical source metadata already preserves the original.

### R5 — callback-validation guarantee differs for direct rendering

`src/renderer.mjs`, `renderPedigree`, calls `assertPedigreeAdmission` before
`layoutPedigree` performs schema/domain validation. Consequently its initial
render-policy callback can receive a structurally invalid source, whereas the
admission documentation promises a validated source copy. Invalid output is
still prevented by subsequent layout validation. Align the callback order or
narrow the documented guarantee; do not claim that every callback has already
received a validated document unless the entry points enforce that order.

## Checks that passed

- Canonical JSON serialisation/deserialisation retained all source fields and
  values for every one of the 12 checked-in examples.
- A six-column synthetic PLINK fixture round-tripped through import and export
  with the returned explicit ID, family, sex and parental-slot mappings.
- A policy-bound native Mermaid instance rendered an artificial clinical-labelled
  fixture while the same fixture was rejected by the default parser. The policy
  received frozen document/array snapshots, and an operation-specific export
  denial remained effective. No real clinical information was used.
- The admission module requires a synchronous literal `true`, catches policy
  failures without exposing exception text, and retains no global admission state.
- The native plugin factory binds policy per instance and returns a new parsed
  model. Layout and rendering continue to apply the host policy. The default
  supplied CLI and browser host have no clinical opt-in.
- Reduced exports default to refusing reported losses. Unknown external sex is
  not derived from display/gender, missing or uncertain observations do not
  become unaffected, and only reported non-hypothesis genetic relationships
  can populate external parent slots.
- Output retains the complete canonical source in SVG metadata. This is an
  explicit disclosure property, not de-identification; the documentation assigns
  access, logging, retention and disclosure decisions to the host.

The functional probe source is `probes.mjs`; its output and hashes are in
`probe-results.json`. These probes exercise normal synthetic interoperability
and admission behavior, not exploitation or vulnerability reproduction.

## Workflow and evidence compatibility

The native GitHub workflow still runs coverage, the strict public TypeScript
consumer, source-bound example rendering and hosted Chromium qualification.
Its evidence upload steps retain actual log/output artifacts even after failures.
The render-evidence script discovers `.mmd` examples dynamically, checks the exact
runtime peer versions, hashes source before and after rendering, binds each SVG
to its input, and refuses to reuse an output directory.

The updated inventory test requires 12 named examples and 24 actual theme renders,
including all new source modules in the source identity. The browser host discovers
the same examples. `playwright test --list` enumerated **135 cases in two files**
across the three declared projects; this is inventory evidence only. The new
browser cases check multiple-birth geometry, adoption placement, ART roles,
pregnancy markings, condition partitions, relationship history, hypothesis
labels and default clinical refusal. The strict 0.3 TypeScript consumer expansion
belongs to the independent harness agent.

No old fixed 0.2 test/render count blocks these package-level workflow paths.
The separate investigation package's `domain-profile-inventory.test.mjs` was not
present in the restored local scope, so its actual execution remains a hosted
gate, not a locally verified result. No hosted browser run, GitHub mutation or
active-repository edit was performed by this review.

## Scope and identity

Reviewed runtime modules: admission, interchange, native integration, standalone
host, layout, renderer, annotations and geometric glyphs. Their complete initial
snapshots and SHA-256/Git-blob identities are recorded under `snapshot/` and in
`manifest.json`, alongside the inspected workflow/harness files. The review did
not independently approve the reviewer's own parser/model implementation.

At the last identity comparison, `src/layout.mjs` had changed after the snapshot
as root began the corrections. The initial snapshot is intentionally retained;
any final acceptance must bind the corrected source identities separately.
