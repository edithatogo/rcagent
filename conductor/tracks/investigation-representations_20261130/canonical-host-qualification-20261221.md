# Canonical host qualification repair — 21 December 2026

Track: investigation-representations_20261130; issue #162.
Scope: the shared standalone SVG boundary and complete-reading browser oracles
used by the already published method-family PRs. This is a qualification repair,
not an additional systems method or a change to the canonical data contract.

## Observed hosted attempts

| Family / PR | Head | Workflow run | Browser job | Artifact |
| --- | --- | ---: | ---: | ---: |
| IR03 / #299 | f73554a86f9967543e2e035705f0e3fa59c3b713 | 50625720970 | 156229645271 | 17369709117 |
| IR04 / #305 | 716f89ee376f7164302d3cd372bfe23964a058b8 | 50625771638 | 156228449549 | 17370481351 |
| IR05 / #312 | 524caebff160b55c274434f41318498edca177d5 | 50634082189 | 156256402371 | 17374260075 |

The downloaded ZIPs match the GitHub artifact digests:

- 17369709117: `123d8e8fb1f466f47fb4dacddd1da47101b6819aec45e9d645ec9f5bead742af`.
- 17370481351: `4d1e4e85afe7a35670d605f4938af2ff34beee3d550433c8cedd2a053a66ef04`.
- 17374260075: `3558d067ee64750cbc99b29ef8c5494e7e77d412fd3cc8e9dd8644ca48792905`.

Each run passed all 84 existing registered-diagram cases across the wide,
narrow and CSS-zoom projects. The canonical failures were 12 SVG-admission
failures in IR03, 18 in IR04, and 84 admission plus 24 reading-text failures
in IR05. These artifacts show no canonical geometry failure: the common
canonical cases stopped before the measurement function. The Ishikawa leaf
also stopped before its local-fill contrast assertions. Those checks were
unreached, not passed.

The audit revisions are the corresponding GitHub PR test-merge commits, with
the listed family heads as their second parents. No local browser or mocked
geometry was used to diagnose these reports.

## SVG compatibility defect and bounded repair

The repeated hosted exception was
`Standalone SVG contains an unsupported attribute`, raised before mounting.
The old error did not name the rejected attribute, and the selected trace
did not retain the detached rejected SVG.

Pinned Mermaid 12.4.0 source provides a concrete compatibility defect:
`createText(useHtmlLabels=false)` calls `createFormattedText`, whose
`updateTextContentAndStyles` emits `font-style="normal"` or
`font-style="italic"` on inner text spans. The installed source is
`dist/chunks/mermaid.core/chunk-ND7LMLKX.mjs` (around line 775).
The matching host's attribute allowlist did not admit `font-style`.
This is source-supported diagnosis, not a runtime capture of the rejected
attribute name.

The repair admits only those two exact values on SVG `text` and `tspan`
elements. It retains namespace, element, active-attribute and resource
validation, including the local CSS check. It does not allow arbitrary
attributes, remove admission, strip unknown markup or change Mermaid's
security level. Unsupported-attribute errors now name the attribute, never
its value, so any subsequent compatibility defect is diagnosable.

Literal inert-markup regressions require the normal/italic text to survive
unchanged, including complete serialization and text content. They reject
unsupported benign style values and use on a nontext element. The existing
boundary cases and actual extension SVG checks remain in the same suite.

## Complete reading oracle

The host displays its checked reading reconstructed from `reading_json`.
The old browser expectation stringified `fixture.reading`, whose insertion
order could differ despite equal content.

The reviewer parsed actual hosted reading snapshots: native Ishikawa's
3,273-character text and SEIPS 2006's 29,552-character text were each
semantically equal to the complete fixture reading and parsed
`reading_json`. The mismatch was object-key order, not observed evidence loss.

Exactly one expected-text expression changes in each of ten specs:
common canonical, Ishikawa, Yorkshire, London, HFACS, SEIPS, Swiss-cheese,
Bow-Tie, timeline and STAMP. The new expectation is:

```js
JSON.stringify(JSON.parse(view.reading_json), null, 2)
```

The assertion still requires the complete reading. Fixture equality,
fingerprints, limitations, source metadata, visible method text, keyboard,
geometry, contrast, clipping, collisions and export/re-import checks remain
unchanged. No production helper creates the expected text. Noncanonical
diagram model/analysis tests remain unchanged. Later leaf specs share the
same old pattern, but these three hosted attempts do not establish that those
later leaves failed.

## Executed focused checks

- Strict TypeScript build and browser-entry typing passed.
- The standalone suite passed 36 cases with no failures or skips in
  3.129374424 seconds. It includes actual Mermaid SVG output for all twelve
  registered extensions in both themes; it does not provide live geometry.
- All ten edited browser specs passed Node syntax checking.
- Independent source/fixture checks covered all 23 locally available canonical
  fixtures: complete semantic equality, recursively sorted-object equality,
  full-text roundtrip and field-omission discrimination passed. Nineteen
  fixtures reproduce the original insertion-order mismatch; the four STAMP
  fixtures already had matching insertion order.

Focused log: `canonical-host-admission-repair.log`, 2,627 bytes, SHA-256
`49fdd27973d65c772881eead263f63aa687a31921cbd6cf2c2d2b6cb3c854bf2`.
The earlier 605-case STAMP run predates this shared change and is not described
as qualification of it. The normal hosted workflow will run the unchanged
full Node and browser gates.

## Review and receiving state

Exact-source three-role review and genuine hosted re-execution are pending
for this candidate. The repair will be applied only to the already owned
family branches, after checking each current head and each applicable
file's pre-repair contents. Shared registries, method producers, canonical
fixtures and method validators are unchanged. A receiving receipt will bind
the published heads and actual hosted results; no method is accepted merely
because a source repair was published.

Two separate full-repository failures are stale maintenance-workflow tests
after owner commit `436edb770a58b550e4a7a50a179a9ebb1adbed07` removed the
leading egress-audit step. The tests retain old step counts and all old
indices. The functional checkout, setup, verification, replay/planner and
artifact steps remain present. Their existing ownership is Track 13,
FA-MC01, issue #125. No maintenance workflow or test is changed here, and
the preserved authority/credential restrictions must remain when that lane
reconciles its tests. Integration and merging remain with their owners.

## Exact source review closure

The candidate-state pending-review statement above is superseded by this
receipt. Three separate source-review roles approved
`dcd1591e66232445fb2265944feb36cf3c8dc6a4`, tree
`80d8fadc455472853d99e8391f15bd1246e59e31`, parent
`b15db3472caacc689c0eb39184bc14a9061090ad`:

| Role | Disposition |
| --- | --- |
| Method and evidence | Approved; no remaining concrete finding |
| Safety, evidence and privacy | Approved; narrow admission and complete readings preserved |
| Acceptance and maintainability | Approved; exact files and focused log verified |

These are separate same-model-family source reviews, not human or
independent-model qualification. All thirteen leaf files matched the candidate
at review time. This publication adds only this closure receipt to the contract;
the reviewed implementation and tests are unchanged.

Pre-publication inspection bound all six existing family heads. The standalone
source/test preimages match the review parent on every branch. Each applicable
browser patch replaces exactly one expected-reading expression. IR04's
additional mandatory Five Whys fixture and complete visible question, depth,
stop, uncertainty and source-state assertions are preserved. Acceptance also
reviewed that precise variant: before blob
`b268d3143f90c7a20d760e39163ee3d0ae709673`, after blob
`2da7c4ec4360383c825d49d45dab9e911a7211e0`; after SHA-256
`cc6f60dd4c391aa9f4b0bba25c5a162ece58a167b3706bbbbdb365a069844ac3`.
Every other applicable repaired file is identical to the reviewed candidate.

Only existing applicable tests receive the patch: three code/test files for
IR03 and IR04, eight for IR05, ten for IR06, eleven for IR07 and twelve for
IR08, plus this shared receipt. Publication uses ordinary descendant commits
and expected-head checks, without force updates, merges or registry changes.
New full-Node and genuine hosted browser results remain pending. Original
failed artifacts remain in the Library evidence pack.
