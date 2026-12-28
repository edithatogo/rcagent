# Upstream submission ledger — 28 December 2026

This ledger records actual contributions for the **twelve completed external Mermaid 12.4.1 diagram implementations** and the remaining native Mermaid 13 work. The companion [JSON ledger](upstream-submissions-20261228.json) retains the source-pinned syntax, support modules, tests, dependency manifest and per-type provenance from the preparation packet.

**Five PRs are confirmed in this snapshot:** one Mermaid directory contribution, two focused contributions to existing feature authors, one bounded native Bowtie draft, and one downstream semantics correction. The first submitted Bowtie head has a confirmed frozen-install CI failure. This is not a claim that all twelve native code ports have been submitted or accepted.

## Actual PR submissions

| Contribution | Destination and target | Inspected head | State |
| --- | --- | --- | --- |
| All-twelve community source listing | [mermaid-js/mermaid#9576](https://github.com/mermaid-js/mermaid/pull/9576), `develop` | `075d589df8ade82c2d1591198bf044a769e9ef9c` | Open, ready for review (`draft=false`), not merged |
| Domain Storytelling continuation coverage | [bsydow/mermaid#2](https://github.com/bsydow/mermaid/pull/2), `feature/7942_domainstorytelling-diagram` | `7987e4edac91d6d5f33a6080f9d17690159b7a2d` | Open draft, not merged |
| BPMN message-event endpoint validation | [filipsajdak/mermaid#3](https://github.com/filipsajdak/mermaid/pull/3), `bpmn/6-diagram` | `e73b6b9237784553d6dd6b712acf31858b147e6d` | Open draft, not merged |
| Decision inventory semantics and regenerated fixture | [edithatogo/rcagent#336](https://github.com/edithatogo/rcagent/pull/336), PR #333's `feat/track18-canonical-browser-and-reconcile` branch | `d8601908edce737414f0dba5fbfcdd3ad18dffcc` | Open draft, not merged |
| Bounded native Bowtie v13 port | [mermaid-js/mermaid#9577](https://github.com/mermaid-js/mermaid/pull/9577), `develop` | `c9ab0eede32a284985a6d80763325a3d70cdda03` | Open draft, not merged; frozen-install CI failed |

The Bowtie receipt is independently verified at its initial submitted head and base `ef22d26f0e006097633e95145c004f625708b6da`. Its forty-two-file manifest has SHA-256 `c8b449c3496bac785889b9b4437e798f886988a784a47d747d02bb0290f0be1d`; the JSON ledger embeds all file digests. The port requires explicit registration. Twenty actual Node checks, a focused production TypeScript 5.9.3 check and static Inkscape visual review passed; nineteen Vitest cases are authored but not run under the locked upstream toolchain.

Receiving CI failed in [run 52301474212](https://github.com/mermaid-js/mermaid/actions/runs/52301474212) and [documentation run 52301474216](https://github.com/mermaid-js/mermaid/actions/runs/52301474216). Inspection of the lint/build/typecheck/docs logs confirmed `ERR_PNPM_PACKAGE_MANAGER_NO_IMPORTER`: the frozen lockfile lacks the `packages/diagram-bowtie` importer. Installation stopped before those jobs reached their checks. Scope, dependency review and validate-lockfile passed, but these do not clear the frozen-install failure. A proper lockfile regeneration is in progress; this snapshot records no correction head or successful rerun.

## What the directory PR establishes

[PR #9576](https://github.com/mermaid-js/mermaid/pull/9576) lists the public source package at immutable rcagent commit [`1d5ae969b39bbcce4831017b4251bc48814a74e2`](https://github.com/edithatogo/rcagent/tree/1d5ae969b39bbcce4831017b4251bc48814a74e2/packages/mermaid-investigation-diagrams). It names all twelve extensions, requires a local build and explicit registration, states the Mermaid **12.4.1** compatibility boundary, and makes no npm-publication or native-platform-support claim.

The [lint/static job](https://github.com/mermaid-js/mermaid/actions/runs/52299516730/job/161742612989), [Check and build job](https://github.com/mermaid-js/mermaid/actions/runs/52299516730/job/161743099271), [documentation build](https://github.com/mermaid-js/mermaid/actions/runs/52299516705/job/161742612751) and documentation-scoped visual gate passed at its inspected head. Runtime test, browser, platform, typecheck and standalone Build jobs were scoped out/skipped. Those documentation results do not qualify a new diagram renderer.

The PR is ready for maintainer review. It has not been merged, accepted as native functionality or released.

## Twelve completed source extensions and their routes

Every row is implemented in the pinned external v12 package and is covered by the directory contribution. The third column records an additional concrete contribution where one exists.

| Completed external type | Keyword | Additional contribution | Native v13 position |
| --- | --- | --- | --- |
| Bowtie | `bowtie-beta` | [native draft #9577](https://github.com/mermaid-js/mermaid/pull/9577) | Bounded explicit-registration port submitted; frozen-install CI failed; full integration unqualified |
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

The [BPMN parent-PR comment](https://github.com/mermaid-js/mermaid/pull/8166#issuecomment-8151230608), also fetched and verified, records author follow-up PR #3 and the event-role-only scope. It states the twelve executed Node helper checks and the pending locked parser/Vitest/build/browser checks.

## Verification boundaries

| Work | Executed or verified | Pending |
| --- | --- | --- |
| Pinned external v12 package | [Workflow 52280987249](https://github.com/edithatogo/rcagent/actions/runs/52280987249) succeeded for parser/render and hosted browser jobs at `8c8f33db60c4af73520360531988fd625fbd097e`. Package tree `9433aa2f157795b7f111e460d6659c8d173425e1` is identical at that head and receiving commit `1d5ae969b39bbcce4831017b4251bc48814a74e2`. | No native-v13, blanket readability, clinical or operational acceptance follows. |
| Directory PR #9576 | Applicable documentation lint/build/checks passed; moved out of draft. | Maintainer review/merge. |
| Domain Storytelling author PR #2 | Original test blob `43dcc09246af42fe11de05e4d5ff8af20f96868e` verified; grammar and neighbouring specs reviewed; TypeScript 5.9.3 syntax transpilation had no syntactic diagnostics. | Pinned parser/Vitest execution, author integration and native-v13 migration. |
| BPMN author PR #3 | Twelve actual plain-Node helper cases passed on Node 24.24.0; four-file syntax/transpile diagnostics were clean; diff check and independent source/scope review passed. | Twelve authored Vitest cases and two BpmnDb integration cases under the locked branch toolchain; semantic typecheck, lint/format, build, browser and author integration. |
| rcagent PR #336 | Three local semantic regression tests passed using actual admission/projector/replay; original source/spec retained; regenerated fixture replay verified. Hosted [Mermaid parser/render job](https://github.com/edithatogo/rcagent/actions/runs/52300383510/job/161745514891) passed. | Hosted browser and Python/platform jobs were still running at observation; receiving gates and merge remain open. |
| Native Bowtie PR #9577 | Actual draft receipt and frozen forty-two-file manifest verified; submitting coordinator reran twenty Node checks, all passed. Focused production TypeScript 5.9.3 and static Inkscape review passed. Receiving CI has a confirmed missing-importer frozen-install failure before lint/type/build/tests execution. | Lockfile correction and receiving reruns; nineteen authored Vitest cases under the locked toolchain; full registry integration, browser/accessibility qualification, attribution decision and maintainer acceptance. |

The BPMN plain-Node harness invokes the actual new helper with model-level fixtures; it does not execute the BPMN parser, BpmnDb or Vitest. Syntax transpilation is not semantic type checking. Independent agent review is not human review or hosted acceptance.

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

## Ledger scope and next update

This change adds only this ledger and its JSON companion. It does not edit #333's metadata/index/roadmap/plan, close issues, merge a receiving branch, or promote a qualification status.

The planned ledger contribution starts from rcagent master `f2e3e30dd283dd39cdf7ff5ead8438a4757d0378`, which advanced through unrelated PR #334. The source inventory remains pinned to `1d5ae969b39bbcce4831017b4251bc48814a74e2`; PR #333 remains the receiving owner for its existing files.

The next ledger update must bind any Bowtie lockfile correction to its new head and actual rerun results, refresh completed or failed checks on #336 and the author branches, and record any maintainer attribution decision. An open PR, a passing test or a complete external source implementation must retain its own meaning.
