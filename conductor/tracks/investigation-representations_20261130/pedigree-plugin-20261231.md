# Pedigree plugin implementation and qualification receipt

**Client date:** 31 December 2026, Australia/Brisbane.  
**Owning leaf:** CM01 in Track 18.  
**Canonical issue:** [rcagent #162](https://github.com/edithatogo/rcagent/issues/162).  
**Starting source:** [`2d15f86719b2380e748a62875e752c988450f5bf`](https://github.com/edithatogo/rcagent/commit/2d15f86719b2380e748a62875e752c988450f5bf), received through [foundation PR #352](https://github.com/edithatogo/rcagent/pull/352).  
**Candidate branch:** `feat/mermaid-pedigree-plugin-20261231`, [PR #355](https://github.com/edithatogo/rcagent/pull/355).  
**Current state:** the documented bounded plugin is qualified and received at `f23e79cf4125299d46cc20ca82b006f78dcf1f0c`. The preparation checkpoint and earlier native attempts below retain their original evidence states.

## Final software qualification and receiving

[PR #355](https://github.com/edithatogo/rcagent/pull/355) received the documented
bounded pedigree plugin at
[`f23e79cf4125299d46cc20ca82b006f78dcf1f0c`](https://github.com/edithatogo/rcagent/commit/f23e79cf4125299d46cc20ca82b006f78dcf1f0c).
CM01.1–CM01.4 are complete for this software subset. The final clinical run
[52986114417](https://github.com/edithatogo/rcagent/actions/runs/52986114417)
passed **171 Node tests, 48 browser cases and ten native SVG renders**.

| Identity or gate | Observed final record |
| --- | --- |
| Software head | `9d95a69dbf6b3896d8e0c25177c76b413969cde5` |
| Software tree | `bae3c8d467153f1967b96a0327a77b29ee44814e` |
| Native hosted checkout | `6bafa9740e0616e25e86ee1abf59786714f97b80` |
| Render source SHA-256 | `c7c3a57d4d4858684b0b5b4f8ea420deda14668a38a23f9cff6f91c8166df58b` |
| Receiving merge | `f23e79cf4125299d46cc20ca82b006f78dcf1f0c` |
| Final required-check summary | 27 completed checks: 25 successful and 2 conditional skips; none failed or pending |
| Quality run | [52986114295](https://github.com/edithatogo/rcagent/actions/runs/52986114295) |
| Pinned workspace installation | [52986114214](https://github.com/edithatogo/rcagent/actions/runs/52986114214): installed doctor and T01-01–04 passed |
| Existing v12 browser result | 519 passed; zero skipped, unexpected or flaky cases |

The receiving record is admitted only after native merge/check verification and
comparison of the received production bytes with the qualified software source.
The branch incorporated the Python-policy PR #354 and workspace PR #353. All
4,257 leaves of the combined candidate tree were verified against current master
and the 53 delivery files. The four overlapping planning/skill files received a
three-way merge and independent preservation review. The workspace Gitlink
remains `59baaad3910778091ea6f05c932940df7a129e67`; its nested Conductor pin
remains `6e8f9a860bcdd6a2c423473c12e745200688c633`.
The following Conductor reconciliation is documentation-only; it does not claim
that the received tree has the same hash after these record changes. Local and
hosted test counts describe overlapping suites and must not be added together.

The preceding integrated head `c0b20fcf9210a863b160c83746290682362ab3a6`
passed all 27 checks (25 successful and two conditional skips), including native
run [52983233267](https://github.com/edithatogo/rcagent/actions/runs/52983233267).
PR #356 advanced master before receiving. The final head integrates its upstream
receipts through a clean merge of two Conductor files; the clinical package and
workspace metadata are unchanged. That earlier qualification is retained
separately from the final exact-head run above.

The first failed identifier assertion, its subsequent successful repair and the
later word-boundary visual refinement remain recorded below. Earlier successful
runs do not substitute for this final source. The existing v12 investigation
runtime and PR #353's Conductor/submodule lane retain their separate source and
receiving identities. CM01.5 advanced nomenclature remains deferred, with no
clinical qualification, full NSGC conformance, npm release or upstream acceptance
implied by this software receiving.

## Authority and ownership

The owner requested: **Complete implementation of the pedigrees plugin.** This
continues CM01.2–CM01.4 from the received foundation. The active scope is the
complete documented pedigree subset, native Mermaid 13 integration, its
examples, qualification and normal reviewed repository receiving. It does not
activate another medical diagram leaf, admit clinical records, publish an npm
release or establish native upstream inclusion.

The concurrent [PR #353](https://github.com/edithatogo/rcagent/pull/353) owns the
pinned Mermaid Conductor workspace/submodule lane. Its files and receiving
remain separate. The existing twelve investigation types retain their Mermaid
12.4.1 package, catalogue, locks, tests and historical receipts. Original
foundation and earlier safety evidence remain unchanged; this receipt adds a
new current implementation checkpoint.

## Delivered software scope

The optional [clinical package](../../../packages/mermaid-clinical-diagrams/README.md)
now supplies `pedigree-beta` through the actual native **Mermaid 13.0.0** diagram
plugin interface and the exact **@mermaid-js/core 13.0.0** checked SVG writer.
The API separates parse, layout and render without a shared mutable database.
Retained prepared models and interleaved renders require their own runtime
checks; the former v12 database pattern is not used as v13 compatibility proof.

The [0.2.0 grammar and model contract](../../../packages/mermaid-clinical-diagrams/docs/pedigree-v0.md)
includes strict legacy 0.1.0 support. New display fields require 0.2.0.
Text input explicitly declares `data synthetic`; identifiers, sources,
relationship certainty and observations remain supplied. Parsing is bounded,
line-oriented and deterministic, with JSON-quoted text, interleaved references,
unsupported-feature diagnostics and no inferred family members.

The implemented representation covers:

- Explicit square, circle and diamond display choices, with separate supplied
  gender and sex-assigned-at-birth observations.
- Proband and consultand roles, including a person holding both roles; deceased
  marking and original generated legends.
- Explicit genetic parentage, partial parentage, multiple unions, half siblings,
  separate unknown-parent slots and reported consanguinity.
- Directed ancestry validation, generation layout, supplied birth-order
  constraints within complete identified parent sets, and disconnected people.
- Selected-condition shading with distinct present, absent, uncertain, unknown
  and not-recorded states. Another condition cannot determine selected-condition
  fill, and open symbols do not establish unaffected status.
- Complete source declarations and relationships in an accessible textual view
  and SVG metadata, with default/dark rendering and a DOM-free export CLI.

A shared family descent junction requires both explicit parents and their
matching union association. A single parent associated with a union does not
make the other member a parent. Different union associations are not combined
into an invented partnership. Uncertain genetic parentage does not use an
unlabelled adoptive-line convention.

The [symbol profile](../../../packages/mermaid-clinical-diagrams/docs/symbol-profile.md)
references NSGC 2008, its 2022 focused resource and the 2025 correction. Its
original geometry and project-specific uncertainty/display conventions are
explicit. This is a documented subset, not full NSGC conformance, source
verification or clinical qualification.

## Examples and source-bound render evidence

The package supplies five original synthetic sources:

| Example | Principal acceptance case |
| --- | --- |
| [basic.mmd](../../../packages/mermaid-clinical-diagrams/examples/basic.mmd) | Explicit observations, two parents, birth order, selected finding and distinct roles |
| [multiple-unions.mmd](../../../packages/mermaid-clinical-diagrams/examples/multiple-unions.mmd) | Multiple unions and half siblings without duplicated person identity |
| [consanguinity.mmd](../../../packages/mermaid-clinical-diagrams/examples/consanguinity.mmd) | Reconnecting cousin ancestry with an acyclic directed parentage graph |
| [unknown-parent.mmd](../../../packages/mermaid-clinical-diagrams/examples/unknown-parent.mmd) | Uncertain identified parentage and two distinct unidentified slots |
| [long-labels.mmd](../../../packages/mermaid-clinical-diagrams/examples/long-labels.mmd) | Unicode, literal punctuation, wrapped labels and disconnected people |

Each was exercised locally through actual `createMermaid`,
`registerClinicalDiagrams` and `renderStandalonePedigree` during development.
Those runs establish observed development behaviour, not final-source hosted
qualification.

The [render evidence runner](../../../packages/mermaid-clinical-diagrams/scripts/render-examples.mjs)
now renders the declared example inventory in default and dark themes, retaining
input and SVG SHA-256 hashes, exact installed runtime versions, counts, warnings
and execution identity. It hashes source before and after rendering and writes
an acceptance manifest only when the source remains unchanged. It requires a
new output directory and never overwrites earlier evidence. A local run is
labelled local; native GitHub Actions identity must be complete for hosted
receipts. Rendering evidence does not replace browser geometry qualification.

## Commands and acceptance gates

Run from `packages/mermaid-clinical-diagrams` after installing its committed lock:

```sh
npm ci --ignore-scripts
npm test
npm run test:coverage
npm run check:types
npm run render:examples -- artifacts/rendered-examples
```

The strict coverage gate preserves minimums of 90% lines, 85% branches and 95%
functions for the clinical source. Type checking uses the public consumer
contract with strict and exact optional-property checks. There is no threshold
reduction, baseline allowance or disabled check in this increment.

Inside the repository's hosted GitHub Actions browser environment:

```sh
npm run test:browser
```

The configured Chromium projects cover 1440-pixel wide, 320-pixel narrow and
200% CSS zoom presentations, in default and dark themes. CSS zoom is identified
as CSS presentation scaling, not native browser zoom. The host remains
hosted-only; local CI environment spoofing is not acceptance evidence.

Independent acceptance cases check actual glyphs and role markers, deceased
slash orientation, consanguinity double lines, selected-condition positive and
negative contrasts, complete source metadata, identity preservation and exact
parentage origins. Geometry checks cover supplied birth order, disjoint person
boxes, finite in-canvas coordinates, glyph-boundary attachments, unrelated
node/label crossings and wrapped text. Regressions also cover incomplete union
parentage and parents with different union associations.

The direct API and supplied host have separate input/output policies. The
source validator rejects unsupported fields and XML-invalid text. The supplied
host rejects source configuration and external resources. The direct-render SVG-ID consistency issue identified in cross-review is repaired
and covered by a regression; both public paths enforce the same bounded ID rule.

## Review and evidence state

| Role | Contribution and boundary |
| --- | --- |
| Grammar/domain implementation | Separate parser owner implemented the DSL, strict model evolution, limits and deterministic diagnostics |
| Runtime/integration implementation | Separate runtime owner inspected the exact v13 interface, implemented native registration, host/CLI and typed consumer tests |
| Independent domain and semantic review | Reviewer authored source-linked symbol rules and fixed relationship/geometry cases independently of parser/layout output, and reran parser checks |
| Engineering cross-review and receiving | Parser owner reviewed layout/renderer read-only; root integrates repairs, checks evidence identity and owns Conductor, GitHub and receiving |

These are agent engineering reviews. They do not substitute for clinical
qualification or an accountable clinical interpretation. Shared context and
related implementation assumptions remain limitations of the review process.

| Evidence layer | State at this receipt's preparation |
| --- | --- |
| Starting source | Foundation receiving commit and PR identified above |
| Development execution | Parser/domain tests and all five native-rendered example sources exercised locally |
| Local environment | Node v24.24.0; npm 11.21.3 observed |
| Final combined Node/coverage/type run | 171 passed; zero failures/skips; 99.90% lines, 98.08% branches, 100% functions; strict consumer passed; browser build separately exercised |
| Source-bound example manifest | 10 actual SVGs from five examples in two themes passed locally; final source digest is retained in generated evidence and the candidate Actions artifact |
| Hosted browser qualification | Pending actual exact-source workflow result |
| Required repository checks | Pending actual candidate PR checks |
| Receiving | Pending normal reviewed merge and verification of the received tree |
| Clinical validation / real records | Not performed / none admitted |
| npm release / upstream acceptance | Not performed / not established |

Final PR, run, artifact, source-digest and merge identities must be added from
actual GitHub results. An implemented file, successful inventory or locally
rendered SVG cannot populate those fields by inference. Earlier receipts keep
their original source, command and result identities.

## First native hosted attempt

[Run 52975667031](https://github.com/edithatogo/rcagent/actions/runs/52975667031)
tested candidate `ec0a9aef75e2dfc7766217e4009652d088297854` through native
PR merge `c90f8d3b9ef4bcc8324b4471b4eed84bf30d54a2`. Both commits have tree
`8a54bfd1e38c57e6563c7d069b42efa911bfb227`. The hosted Node job passed
167 tests and produced all ten native SVGs without warnings; the manifest
source digest is `8d7d81f706d33112bb1966d869664e97af3630e9829673dccfeb97316fa121b2`.

The first browser attempt passed 42 of 48 cases. Six failures were the same
maximum-length-identifier assertion across themes and viewport projects: the
test expected one text element although the implementation deliberately wraps
the identifier into three lines. The correction verifies every character in
source order across those lines, while preserving each actual browser text
bounding-box assertion. This failed attempt remains evidence; a subsequent
successful exact-source hosted run is required before acceptance.

The assertion correction was then exercised in [run 52976489160](https://github.com/edithatogo/rcagent/actions/runs/52976489160)
on candidate `4aedfa43589d120b0c94887f323613a9e7859c49`: **48 browser cases
passed**, alongside 167 Node tests and ten warning-free native SVGs. Its native
PR merge `a3e475c62fe53aa1301324764820046f2b34bde1` has the same candidate tree
`67c99281b54322ec20be2434e681a6e8ae3858f8`. A subsequent visual review identified
mid-word wrapping in ordinary legend prose; the minimal word-boundary refinement
retains hard wrapping for unbroken identifiers and requires its own final-source
hosted results. Four focused wrapping regressions were added, including three
that failed before the repair. The final local full suite passed 171 tests;
strict public-consumer types and all ten native SVG examples also passed.

## Remaining programme scope

CM01.2 and CM01.3 supply the production grammar and rendered software subset.
CM01.4 is complete under the final qualification and receiving record above.
**CM01.5 is a separate extension programme** for
twins/zygosity, adoption/fostering, carrier/presymptomatic notation, assisted
reproduction, pregnancy/loss and explicit-loss interchange. Those unsupported
constructs do not prevent completion of the documented bounded plugin, and
must not be silently represented as ordinary genetic parentage.

Roll back by reverting the isolated clinical plugin increment and its current
navigation links, preserving foundation source, original receipts and the
other investigation types. Do not alter family source records or historical
GitHub issue content as part of software rollback.

## Catalogue receiving

Existing [rcagent #162](https://github.com/edithatogo/rcagent/issues/162) and
[Mermaid #8839](https://github.com/mermaid-js/mermaid/issues/8839) were expanded
with the implemented subset, final native results and protected receiving. Both
exact issue-body readbacks were verified; preceding content and open umbrella
states are preserved. The machine programme records the observed update times
and body SHA-256 values. Upstream pedigree #1589 remains linked, with no duplicate
issue or acceptance claim.
