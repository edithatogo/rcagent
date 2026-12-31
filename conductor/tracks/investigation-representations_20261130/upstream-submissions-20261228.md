# Upstream submission ledger — 28 December 2026

Current upstream observations, published refinements and the BPMN v13 handoff are recorded in the
[31 December continuation](./upstream-receiving-20261231.md).

This is a historical receiving receipt. The
[29 December continuation](./receiving-20261229.md) records the received Causal
Loop repair, the reconciled decision-display branch, Bowtie's contributor visual
review and its transition to ready for review. Pending states below retain their
original observation dates.

This ledger records actual contributions for the **twelve completed external Mermaid 12.4.1 diagram implementations** and the remaining native Mermaid 13 work. The companion [JSON ledger](upstream-submissions-20261228.json) retains the source-pinned syntax, support modules, tests, dependency manifest and per-type provenance from the preparation packet.

**Six PRs are confirmed:** one Mermaid directory contribution, two focused contributions to existing feature authors, one bounded native Bowtie draft, one downstream semantics correction, and [this Conductor contribution #337](https://github.com/edithatogo/rcagent/pull/337). The directory and both author follow-ups are ready for review. Bowtie and the decision correction retain their receiving gates. This is not a claim that all twelve native code ports have been submitted or accepted.

## Actual PR submissions

| Contribution | Destination and target | Inspected head | State |
| --- | --- | --- | --- |
| All-twelve community source listing | [mermaid-js/mermaid#9576](https://github.com/mermaid-js/mermaid/pull/9576), `develop` | `075d589df8ade82c2d1591198bf044a769e9ef9c` | Open, ready for review (`draft=false`), not merged |
| Domain Storytelling continuation coverage | [bsydow/mermaid#2](https://github.com/bsydow/mermaid/pull/2), `feature/7942_domainstorytelling-diagram` | `7987e4edac91d6d5f33a6080f9d17690159b7a2d` | Open, ready for author review, not merged |
| BPMN message-event endpoint validation | [filipsajdak/mermaid#3](https://github.com/filipsajdak/mermaid/pull/3), `bpmn/6-diagram` | `e73b6b9237784553d6dd6b712acf31858b147e6d` | Open, ready for author review, not merged |
| Decision inventory semantics and regenerated fixture | [edithatogo/rcagent#336](https://github.com/edithatogo/rcagent/pull/336), PR #333's `feat/track18-canonical-browser-and-reconcile` branch | `d8601908edce737414f0dba5fbfcdd3ad18dffcc` | Open draft, not merged |
| Bounded native Bowtie v13 port | [mermaid-js/mermaid#9577](https://github.com/mermaid-js/mermaid/pull/9577), `develop` | `78ec258df5e6ba323a45c84e532cd20f3903edcc` | Open draft, not merged; receiving repair published and major runtime/docs checks passed; remaining checks and visual/maintainer review open |

## Native Bowtie history and receiving

The original submitted head `c9ab0eede32a284985a6d80763325a3d70cdda03` and base
`ef22d26f0e006097633e95145c004f625708b6da` remain preserved. Its forty-two-file
manifest has SHA-256 `c8b449c3496bac785889b9b4437e798f886988a784a47d747d02bb0290f0be1d`.
The first [receiving run 52301474212](https://github.com/mermaid-js/mermaid/actions/runs/52301474212)
and [docs run 52301474216](https://github.com/mermaid-js/mermaid/actions/runs/52301474216)
stopped at `ERR_PNPM_PACKAGE_MANAGER_NO_IMPORTER`: the frozen lockfile lacked
`packages/diagram-bowtie`. Lint, typecheck, build and tests did not execute after
that installation failure. The original twenty Node checks and static visual
review remain historical evidence, separate from later locked-toolchain runs.

Published follow-up `0ca91f1f26af55c3217eef8e8636b8148f4bd5c1` regenerated the
lockfile and added native registry/detectors, language-service coverage and
CodeMirror/Monaco integration. Explicit registration is now optional. Its
seventy-nine-path manifest has SHA-256
`ba83e0fa943f4e141c61ab7ea441fb94e6e4837fae80c7f2aa2a53f80349c188`; every uploaded
Git blob was independently matched before the branch advanced. The bounded
v12 detector capture used the real pinned oracle and normal two-zone/clock guard,
while preserving all 5,297 earlier records byte for byte.

Forty-six targeted tests passed with pnpm 12.26.0, Vitest 4.1.12 and TypeScript
6.0.3. Frozen installation, package typecheck/build, bounded lint/format and
generator freshness also passed. [Receiving run 52304977259](https://github.com/mermaid-js/mermaid/actions/runs/52304977259)
then passed full Build, Typecheck, Lint/static, benchmark gates, both smoke
renders, DOM adapter and platform checks. Unit integration expectations,
fixture-folder discovery, structural metrics and docs text-output coverage
failed. The browser and visual jobs stopped at fixture discovery, before any
successful screenshot/Argos result; they were not merely waiting for visual
approval.

Published receiving repair `78ec258df5e6ba323a45c84e532cd20f3903edcc` changes forty-nine paths relative to
`0ca91f1f26af55c3217eef8e8636b8148f4bd5c1` (ten additions, thirty-nine updates). Its manifest has SHA-256
`f7a094db1a54bdae347537caa9c2df1d02c17a270d49f174163148f0fc84d231`. The complete PR contains 122 changed files;
all remote blob identities match the union of the three preserved manifests.
The repair adds native ASCII/Unicode output and corrects fixture discovery,
editor completions, shared labels, examples, package exports and structural
contracts without changing gates or the bounded independent-path semantics.

Final local validation passed **78 tests across eight files** with coverage and
zero health findings across nineteen files and ninety-two functions. The
overlapping completion/facet suite passed **343 cases**. Scoped lint/format,
generator, dependency/licence and package-inclusion checks passed. These test
counts overlap and must not be summed. The local docs Vitest startup and earlier
heap/style failures remain recorded, separately from successful follow-ups.

At **29 December 2026 at 00:02 AEST**, [receiving run 52309646485](https://github.com/mermaid-js/mermaid/actions/runs/52309646485)
passed full Build, Typecheck, Lint/static, all six unit shards, structural audit,
browser/dev explorer, both smoke renders, DOM adapter, platform, Check and build,
and the Visual baseline job. The [docs build](https://github.com/mermaid-js/mermaid/actions/runs/52309646451)
also passed. Remaining running checks: Bench gates, Analyze (javascript). There were no
check-run failures in this observation. The separate `argos/mermaid` commit
status is **failure**, reporting “1 added, waiting for your decision” at
[Argos build 11385](https://app.argos-ci.com/mermaid/mermaid/builds/11385).
Successful screenshot execution/upload is not image approval. The draft still
requires remaining receiving checks, added-image approval and maintainer
scope/Apache-attribution decisions.

The preceding failures remain preserved in the JSON history. No overall native
acceptance or release is claimed.

## What the directory PR establishes

[PR #9576](https://github.com/mermaid-js/mermaid/pull/9576) lists the public source package at immutable rcagent commit [`1d5ae969b39bbcce4831017b4251bc48814a74e2`](https://github.com/edithatogo/rcagent/tree/1d5ae969b39bbcce4831017b4251bc48814a74e2/packages/mermaid-investigation-diagrams). It names all twelve extensions, requires a local build and explicit registration, states the Mermaid **12.4.1** compatibility boundary, and makes no npm-publication or native-platform-support claim.

The [lint/static job](https://github.com/mermaid-js/mermaid/actions/runs/52299516730/job/161742612989), [Check and build job](https://github.com/mermaid-js/mermaid/actions/runs/52299516730/job/161743099271), [documentation build](https://github.com/mermaid-js/mermaid/actions/runs/52299516705/job/161742612751) and documentation-scoped visual gate passed at its inspected head. Runtime test, browser, platform, typecheck and standalone Build jobs were scoped out/skipped. Those documentation results do not qualify a new diagram renderer.

The PR is ready for maintainer review. It has not been merged, accepted as native functionality or released.

## Twelve completed source extensions and their routes

Every row is implemented in the pinned external v12 package and is covered by the directory contribution. The third column records an additional concrete contribution where one exists.

| Completed external type | Keyword | Additional contribution | Native v13 position |
| --- | --- | --- | --- |
| Bowtie | `bowtie-beta` | [native draft #9577](https://github.com/mermaid-js/mermaid/pull/9577) | Native integration and receiving repair submitted; major hosted runtime/docs checks passed; remaining receiving and maintainer acceptance pending |
| Fault tree | `faulttree-beta` | [posted evidence](https://github.com/mermaid-js/mermaid/issues/4422#issuecomment-8151087894) | No native port submission recorded |
| Event tree | `eventtree-beta` | Directory listing | No native port submission recorded |
| Causal loop | `causalloop-beta` | [posted evidence](https://github.com/mermaid-js/mermaid/issues/4453#issuecomment-8151088283) | No native port submission recorded |
| Individuals / moving range | `xmrchart-beta` | [posted evidence](https://github.com/mermaid-js/mermaid/issues/7851#issuecomment-8151088750) | No native port submission recorded |
| FRAM | `fram-beta` | Directory listing | No native port submission recorded |
| AcciMap | `accimap-beta` | Directory listing | No native port submission recorded |
| STAMP / CAST / STPA structure | `stamp-beta` | Directory listing | No native port submission recorded |
| Domain Storytelling | `domainstorytelling-beta` | [author PR2](https://github.com/bsydow/mermaid/pull/2) | Existing feature owner's migration remains pending |
| BPMN collaboration subset | `bpmn-beta` | [author PR3](https://github.com/filipsajdak/mermaid/pull/3) | Existing feature owner's migration remains pending |
| Swiss Cheese | `swisscheese-beta` | Directory listing | No native port submission recorded |
| SEIPS | `seips-beta` | Directory listing | No native port submission recorded |

A syntax proposal, posted evidence comment or directory listing is not a native implementation PR. Current v13 integration requires the per-type package/parser/layout/SvgWriter/editor/configuration pipeline and upstream review. Source extraction and testing against v12 do not establish that integration.

## Posted evidence on existing proposals

These comments were fetched and their URLs verified:

- [Fault tree #4422 comment](https://github.com/mermaid-js/mermaid/issues/4422#issuecomment-8151087894): links the structural AND/OR implementation and shared event identities, while retaining the exclusions for probabilities/cut sets/independence and the dense-label legibility hold.
- [Causal loop #4453 comment](https://github.com/mermaid-js/mermaid/issues/4453#issuecomment-8151088283): links explicit signs, declared loops and polarity validation without claiming inferred causality or dynamic simulation.
- [XmR #7851 comment](https://github.com/mermaid-js/mermaid/issues/7851#issuecomment-8151088750): links the bounded frozen-baseline implementation and missing-observation handling. It explicitly does not resolve the full requested recalculating-divider/signal-rule scope.

The FTA, CLD and XmR proposal comments distinguish the successful downstream v12 evidence from native v13 execution or acceptance, link directory PR #9576, and retain Apache-2.0 attribution.

The [BPMN parent-PR comment](https://github.com/mermaid-js/mermaid/pull/8166#issuecomment-8151230608), also fetched and verified, records author follow-up PR #3 and the event-role-only scope. It now records the 146 executed locked Vitest/helper/parser/database cases and the passing changed-file format/lint checks. Full build/typecheck/browser qualification remains separate.

## Verification boundaries

| Work | Executed or verified | Pending |
| --- | --- | --- |
| Pinned external v12 package | [Workflow 52280987249](https://github.com/edithatogo/rcagent/actions/runs/52280987249) succeeded for parser/render and hosted browser jobs at `8c8f33db60c4af73520360531988fd625fbd097e`. Package tree `9433aa2f157795b7f111e460d6659c8d173425e1` is identical at that head and receiving commit `1d5ae969b39bbcce4831017b4251bc48814a74e2`. | No native-v13, blanket readability, clinical or operational acceptance follows. |
| Directory PR #9576 | Applicable documentation lint/build/checks passed; moved out of draft. | Maintainer review/merge. |
| Domain Storytelling author PR #2 | Original test blob verified; **39/39 actual parser tests passed** with Node 24.16.0 / pnpm 10.30.3 / Vitest 3.2.7. Prettier 3.6.2 passed. Exact submitted 22-line overlay and lockfile unchanged. | Full project build/typecheck, author integration and native-v13 migration. Ready for author review. |
| BPMN author PR #3 | **146/146 actual locked Vitest cases passed**: helper 12, BpmnDb 87 and parser 47, including both new integration cases. Node 24.16.0 / pnpm 10.30.3 / Vitest 4.1.12. Prettier five files and ESLint four files passed; submitted source and lockfile unchanged. | Full project build/typecheck, whole-repository suite, browser and author integration. Ready for author review. |
| rcagent PR #336 | Three local semantic regression tests passed using actual admission/projector/replay; original source/spec retained; regenerated fixture replay verified. Hosted [Mermaid parser/render job](https://github.com/edithatogo/rcagent/actions/runs/52300383510/job/161745514891) passed. Browser run: 513 passed / 6 failed; all nine decision-display cases passed. | Six actual text-collision failures in the unchanged canonical Causal Loop fixture, both themes at wide/narrow/200% zoom. Python 3.11/3.15.2, Linux/macOS/Windows validation and complete matrix branch coverage passed. Overall browser acceptance and receiving integration/merge remain open. |
| Native Bowtie PR #9577 | Initial and integration manifests/failures retained. Repair `78ec258` has 78 scoped passing tests and overlapping 343 completion/facet cases. Hosted full build/type/lint, all unit shards, structural, browser/dev, visual-baseline job and docs passed. | Remaining checks listed above; maintainer visual review, attribution decision and scope acceptance. |

The earlier BPMN plain-Node harness remains historical model-level evidence. Actual pinned Vitest now exercises the helper, BpmnDb and parser. Both author checkouts linked their complete frozen dependencies, but normal prepare then failed at the local tsx IPC `listen EPERM`; the install receipts remain exit 1. Domain Storytelling generated only its necessary parser prerequisite through existing production functions. Existing TS5055 JavaScript-input warnings are retained. Neither focused pass establishes a full project build or semantic typecheck. Independent agent review is not human review or hosted acceptance.

## Existing author branches remain the integration owners

**Domain Storytelling:** the follow-up targets `bsydow/mermaid` at base `9cedf49c0ff9e778bffa3feda326a7b3be688556`, supporting [Mermaid #7943](https://github.com/mermaid-js/mermaid/pull/7943). Its two tests preserve latest-work-object anchoring and actor-only reverse continuations. The grammar already enforces the latter; the follow-up does not claim a newly reproduced production defect or replace the existing implementation.

**BPMN:** the follow-up targets `filipsajdak/mermaid` at base `32b3737dc59262dd166ab258c7dc8a2c28e6df4a`, supporting [Mermaid #8166](https://github.com/mermaid-js/mermaid/pull/8166) and the companion [docs #8167](https://github.com/mermaid-js/mermaid/pull/8167). Its pure guard covers only event roles on message flows. It preserves the existing ownership of trigger-position legality, other flow types, non-event endpoints, containment, pools and cardinality. These author-branch contributions can travel with their owners' v13 migrations; they are not competing full-feature ports against current develop.

## Source licensing and attribution still require care

The pinned rcagent package is **Apache-2.0**. Its BPMN compatibility parser retains its originating **MIT** notice, commit and exact original-source manifest; the local compatibility adapter and renderer remain Apache-2.0.

Native source ports still need an explicit destination source-credit/NOTICE treatment and maintainer decision. No relicensing or upstream acceptance is assumed. The two focused author-branch follow-ups are newly written tests/helper code with the downstream case source acknowledged; they do not wholesale-copy the compatibility implementation. The directory contribution copies no implementation code.

## Decision-display receiving coordination

[PR #336](https://github.com/edithatogo/rcagent/pull/336) targets [PR #333](https://github.com/edithatogo/rcagent/pull/333)'s branch because that branch introduces `examples/canonical/decision_display.json`. The original fixture had an ID-derived sequence and an unsupported claim that declared compartments prevented retrospective leakage.

At #336 head `d8601908edce737414f0dba5fbfcdd3ad18dffcc`, the regenerated fixture has Git blob `dc02f2e11d0ea764fdcecf73049c339bde441c20`. Independent comparison found zero generated relationship lines, all three chronology/admission/hindsight-prevention claims false, and unchanged canonical record, worksheet and record fingerprint:

`sha256:1eb3d081a7363f4fabaf9f4d11d8473b499628dfa2cb378852f2c3b3707de781`

Integrate the correction with that receiving lane, or retarget after #333 merges. Do not receive the stale fixture independently. PR #333 retains ownership of the track metadata, index, roadmap and plan.

The subsequent [hosted browser result](https://github.com/edithatogo/rcagent/actions/runs/52300383510/job/161746228246) completed with 513 passed and six Causal Loop text-collision failures; all nine decision-display cases passed. The CLD fixture and renderer are outside #336's three-file diff. The [#333 receiving comment](https://github.com/edithatogo/rcagent/pull/333#issuecomment-8151578176) records the remaining layout hold. Downloaded artifact `18053315684` contains `browser_execution.log`, 187,368 bytes, SHA-256 `8641c9096f9c2635fdbb083a32a62f492127e3fc84f2e9507b20bd21d2d456e6`. The overall browser gate remains failed.

## Ledger scope and next update

[PR #337](https://github.com/edithatogo/rcagent/pull/337) carries this ledger and its JSON companion, the improvement assessment and present-tense compatibility documentation. Its initial head `c8055b8160ec6203b4f8e9d4f14166d514c24e9d` passed applicable hosted Python/platform, coverage, parser/render, browser and prose checks. That historical pass is not a result for a later receipt-update commit. It does not edit #333's metadata/index/roadmap/plan, close issues or merge a receiving branch.

The submitted ledger contribution starts from rcagent master `f2e3e30dd283dd39cdf7ff5ead8438a4757d0378`, which advanced through unrelated PR #334. The source inventory remains pinned to `1d5ae969b39bbcce4831017b4251bc48814a74e2`; PR #333 remains the receiving owner for its existing files.

Later ledger updates must bind each Bowtie correction to its new head and actual rerun results, preserve #336's unresolved Causal Loop browser hold, and record any maintainer acceptance or attribution decision. An open PR, a passing test or a complete external source implementation must retain its own meaning.
