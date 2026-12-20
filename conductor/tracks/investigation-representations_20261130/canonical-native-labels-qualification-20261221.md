# Native SVG label configuration — second hosted qualification repair

Date: 21 December 2026 (Australia/Brisbane). Source owner: investigation
representations coordinator. This is the sole active source unit before ETA.
The preceding FTA source leaf is reviewed and published in PR #320 at
2f2d9603b1533cd21991e020bc05dd865b69c4e9. No shared registry is changed.

## Observed hosted evidence

The first shared repair retained the exact supported native text styles and
fixed the complete-reading JSON key-order oracle. The subsequent genuine
hosted runs provide new evidence:

| Family/head | Run | Artifact | Passed | Failed | Skipped/flaky |
| --- | --- | --- | ---: | ---: | --- |
| IR03, 94ade6ae7695c689968533d966b9322764aa471e | 50648240815 | 17375393475 | 84 | 12 | 0 / 0 |
| IR05, 5dea4290c667636d63848c8b97b09ae8bb37ab17 | 50648253124 | 17375727595 | 102 | 90 | 0 / 0 |

Both report native flowchart admission failures: an unsupported or executable
element is present before the view is mounted. The rejected element name was
not recorded. This evidence does not prove which tag was rejected. No native
flowchart geometry pass is inferred from it.

IR05's native Ishikawa and SEIPS 2006 common canonical cases passed in both
themes and all three configured presentations, including actual text bounds,
clipping, collisions, contrast and exact export/re-import. The dedicated SEIPS
2006 consumer also passed. Those finite cases do not qualify the remaining
methods or complete the family. Root inspected the retained wide screenshots:
native Ishikawa's provenance-heavy labels still wrap into narrow columns and
retain a legibility hold; the explicit flowchart fallback remains necessary
for dense labels. The SEIPS screenshot has readable text but covers only the
visible portion of an intrinsically 1970 by 4600 diagram with keyboard scrolling.

Raw browser reports, audit logs, SVGs and selected actual screenshots are
retained with the earlier failed attempts in the Library evidence pack.

## Primary implementation evidence and bounded repair

The installed, locked Mermaid 12.4.0 config.type.d.ts specifies root-level
htmlLabels and deprecates the diagram-specific setting. The root setting takes
precedence. Its chunk-QDWOWVBQ.mjs getEffectiveHtmlLabels resolves root, then
flowchart, then its default. Some shape utilities in chunk-GZTWQ64R.mjs read
the root property directly. An actual configuration-only query of the current
initialization returned an undefined root property and false nested property;
pinning both returned false for both. This was not a rendering or browser run.

The canonical native host now supplies htmlLabels=false at the root, while
retaining its existing nested false value for the pinned compatibility path.
This explicitly requests inert native SVG text at every relevant seam. It
does not admit HTML or change source contracts, payloads, method validators,
canonical fixtures, themes, graph geometry algorithms, canonical payload,
source bindings or complete reading meaning. The native label configuration can
change generated SVG markup and layout; their equivalence and geometry require
genuine hosted verification.

The standalone boundary now identifies an unsupported element's local tag name
in its error. It does not include element text, attributes or input contents.
All existing element, namespace, active-content and resource checks are
unchanged. No tag or attribute is added to an allowlist by this repair.

The host discrepancy is a source-supported diagnosis. Only the next genuine
hosted attempt can show whether this corrects the observed admission failure
or exposes another incompatible generated element.

## Executed validation and review boundary

The existing native-configuration test gained an assertion for the root
property. On the previous compiled source it failed with undefined versus
false; that raw log is retained. This is a configuration/plumbing test, not
mocked geometry or a claim that native SVG rendering ran in JSDOM.

A new benign unsupported-metadata case requires the diagnostic to name the tag
without returning the supplied content. The full package suite subsequently
passed **641 Node cases**, with zero failures, skips or cancellations, in
57.426328702 seconds. Coverage remained **99.16% lines, 92.22% branches and
99.81% functions**, above the unchanged 90/85/95 gates. Strict TypeScript build
and browser-entry typing passed. The suite includes the existing actual
Mermaid extension SVG consumers and all canonical source/model tests.

No local browser, geometry mock, screenshot generator, hosted-only guard bypass,
workflow spoof, fixture removal or lowered acceptance threshold was used.
Genuine hosted reruns, full-repository receiving and visual acceptance remain
open. Exact-source three-role review is recorded before branch publication.

## Publication ownership

The source patch is four files: canonical-view.ts, standalone.ts and their two
existing Node test files. Each family branch receives only the corresponding
literal edits plus this receipt, after verifying its current head and source
preimage. Existing later method admission branches and Five Whys browser
assertions are preserved. Updates use an expected-head lease and ordinary
descendant commits. Other agents own integration and merging. There is no
registry edit, branch pruning, issue closure or release.

The independent maintenance-test correction is now present on master
b77bb209a45f3bd68eded04f0633f1a1cbbcb1b3. Recorded stacked-head quality runs
still show those two stale assertions; the receiving owners must consume the
base correction. This patch does not change their workflows or tests.

## Raw local log identities

| Log | Bytes | SHA-256 |
| --- | ---: | --- |
| native-host-config-first.log | 951 | 3b63d78bacf32c1855dcb2ec1378ba28792c78a073a3f32624f1673f24fb3b96 |
| native-host-full-node.log | 50597 | bee5064ba832fc69b93ea84ac4be887798b1579f9fbff07b48111ffa7fc6721e |

## Exact-source review closure

All three separate same-model-family roles approved corrected immutable
candidate ea3253999981168e9b013b3bf2bf5c563be66536, tree
634f3803f9c866a0b85e2e6b5f4286bb36b6897a. The method and safety roles independently
identified the original export-content overstatement; their findings are closed
by the receipt-only correction. The four production/test files are unchanged.
This publication adds this closure only to the reviewed receipt.

| Role | Review SHA-256 |
| --- | --- |
| Method/evidence | e08ad3152a252f96476a7a59ebbfe04233fdf35fd9183028c0ea791f2e14991a |
| Acceptance/maintainability | 983cac854f23b735bc5e211cfcdeb298f6858dea950cebf78f9f2a37cbc1fc9b |
| Safety/engineering | 62603857ddad570f6f96568267e9b224f9d0a0740b313f04b2b354ffc0a092fd |

These are separate review roles, not independent-model or human qualification.
The acceptance role also compared all 24 prepared branch-specific code/test
outputs with their exact remote preimages. Current branch leases are checked
at publication. Genuine hosted outcome and receiving acceptance remain open.

Subsequent retained evidence identifies separate Swiss-cheese trajectory/layer
text collisions and CAST/STPA/context-state relationship-label collisions.
The FTA leaf at 2f2d9603 passed all 24 new common/dedicated browser cases, but
root retained a dense-provenance legibility hold after screenshot inspection.
Neither outcome is changed or qualified by this narrow native host repair.
