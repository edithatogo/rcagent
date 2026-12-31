# Upstream review and receiving — 31 December 2026

This dated continuation records the source state inspected for the Mermaid PR
refinements. It follows the [28 December submission ledger](./upstream-submissions-20261228.md)
and [29 December receiving follow-through](./receiving-followthrough-20261229.md).
Those receipts remain historical evidence; their then-open states are not current
receiving claims. The [JSON companion](./upstream-receiving-20261231.json) binds the
observations below to commits, source blobs and hosted jobs.

The rcagent source baseline inspected for this review is
`29c4ad9fc9bceddf047137f60a7f3b2ea0bd7068`. This documentation continuation
is based on master `54eec898f4be83e4c3ebd012445411f42481b932`, after
[PR #352](https://github.com/edithatogo/rcagent/pull/352) and
[runtime-policy PR #354](https://github.com/edithatogo/rcagent/pull/354), followed by
[Conductor workspace PR #353](https://github.com/edithatogo/rcagent/pull/353), merged.
Their clinical programme, navigation, runtime policy and pinned workspace are
preserved. The newly applicable workspace installation and T01-04 gate belongs
to the combined candidate's receiving requirements.
The previous documentation candidate `cefd9075292f6b4514637005bbcb6c127984c272`
passed its own Quality and Mermaid workflows on base
`2d15f86719b2380e748a62875e752c988450f5bf`; those successful results remain
bound to that earlier source. The subsequent candidate
`3d30c45868b56f52d7e0d207527c70afa427b40b` passed both workflows on runtime base
`7d2f68e162b38972aa862816eb709f7d34b00986`, with 22 successful checks and two
scope skips. Those results do not qualify the later workspace base or its new
gate. These receiving-base reconciliations were performed on 1 January 2027
in Brisbane.
This increment stays in Track 18's upstream documentation lane. It creates no
new method implementation, changes no submodule ownership and does not alter the
external Mermaid 12 package.

## Published refinements and current receiving

These publication observations supplement the original inspected heads below.
Published code and updated PR descriptions do not establish upstream acceptance.

| Contribution | Published head | Verification and remaining receiving |
| --- | --- | --- |
| [Community listing #9576](https://github.com/mermaid-js/mermaid/pull/9576) | `570ba1a86a5249e50c814fd42f3c467e1a1fb6b6` | The PR description is updated. [CI run 52967000356](https://github.com/mermaid-js/mermaid/actions/runs/52967000356) and [documentation run 52967000491](https://github.com/mermaid-js/mermaid/actions/runs/52967000491) completed successfully at this exact head. Maintainer acceptance remains pending. |
| [Domain Storytelling author #2](https://github.com/bsydow/mermaid/pull/2) | `d285304ac45287233b2a71c9c9626ce9289a1ccb` | The PR description is updated. All 39 local tests and normal commit hooks passed. No hosted check runs were observed at this head; author receiving remains pending. |
| [Native Bowtie #9577](https://github.com/mermaid-js/mermaid/pull/9577) | `978f6c2401bb301e2cda19236e816267cc137b8b` | The title-bounds follow-up and updated PR description are published. [CI run 52972635292](https://github.com/mermaid-js/mermaid/actions/runs/52972635292) and [documentation run 52972635351](https://github.com/mermaid-js/mermaid/actions/runs/52972635351) passed at this exact head. Ten separate interactive browser cases passed inspection. [Argos build 11489](https://app.argos-ci.com/mermaid/mermaid/builds/11489) awaits review; Argos approval and maintainer acceptance remain pending. |

The published listing tree is `1a4f59697ec5cb9771000d3b6fe89048308e389c`,
identical to locally checked commit `7739d1db4ff50dc23eb32872adcbf8f10c1f47f4`.
With Node 26.15.1 and pnpm 12.26.0, the explicit Prettier check and the branch's
documentation-only pre-push check passed. The normal commit hook also passed;
its lint-staged configuration has no Markdown task, so it is not additional
Markdown-formatting evidence. Those local checks are distinct from the new
hosted runs. The JSON retains the listing runs' earlier running-at-publication
observation separately from their subsequently verified successful completion.

### Bowtie: first refinement publication (historical)

The first Bowtie refinement was published at
`92630ec9b94f02687cec15b5aac69a94c2d0ca29`. Its PR description was updated.
The tree is `79e31c7f33a5dae0603302c47f6864163efa4bb3`,
with parent `2d84f795bc4790843e3116a7bb37a04bbee97822`. All eight changed
blobs and the resulting tree were verified before updating the branch from its
expected previous head. Local verification passed 70 combined tests and 14
independent parser probes; all eight compared complete pixel-unit layout
objects were identical. The full workspace typecheck passed **73/73 projects**,
and all ten underlying generated checks passed. Lint, formatting, spelling,
dependency and licence checks, structural checks and knip also passed.

The execution history retains the wrapper IPC failure, the first typecheck
worker's SIGKILL and the shared dependency metadata restoration; those attempts
are not relabelled as passes. There were no local browser captures: the executor
blocked development-server startup at the operating-system boundary. Three
verified bot review threads were resolved. Human vetting and Argos approval
were left unchanged, and local checks do not satisfy those receiving decisions.

The completed [CI run 52968241218](https://github.com/mermaid-js/mermaid/actions/runs/52968241218)
at this first publication records **19 successful jobs and two scope skips**.
Its six unit shards report **49,446 passed tests, 319 skipped tests,
four expected failures and four TODOs**, with 2,188 test files passed and 17
skipped. [Documentation run 52968241276](https://github.com/mermaid-js/mermaid/actions/runs/52968241276),
CodeQL, dependency review, lockfile validation and Labels also passed; Preview
packages was skipped. The bench job passed: core plus
flowchart measured 179,119/179,500 bytes, the dependency closure measured
108,634/117,465 bytes, and 158/158 cases rendered. Its separate Bowtie ASCII
size advisory reports 15.3 KB against 15 KB; whether that warning predates this
refinement remains unclassified.

[Argos build 11487](https://app.argos-ci.com/mermaid/mermaid/builds/11487)
compares this exact first-publication head with baseline
`7590e51a09320a718529030fb550567b50c61e85` (build 11279). All five upload parts
arrived: **1,371 images total, one added and 1,370 unchanged**. The added image is
`diagrams/bowtie/pr-check/notification.png`. An agent inspected its original
2760 × 606 image and observed clear labels and connectors with no visible
clipping or overlap. At that observation, Argos was waiting for review and its
GitHub status was a failure for the added image. This observation did not approve Argos
or change human vetting. The JSON retains the initial started-run observation
separately from these completed hosted results in its explicit first-publication
history. None of these run totals or image observations qualify the later head.

### Bowtie: title-bounds follow-up (current)

The follow-up is published at
`978f6c2401bb301e2cda19236e816267cc137b8b`, with parent
`92630ec9b94f02687cec15b5aac69a94c2d0ca29` and tree
`83e9416f371ecdc6f0e75575dc1a383997661eac`. The four changed blobs and tree
match locally checked commit `97cf30861bf3cc90f6ebc8626cf413436c5d33b3`;
the published branch and PR head were read back successfully.

The PR description was consolidated into the current template and read back.
The [upstream umbrella #8839](https://github.com/mermaid-js/mermaid/issues/8839)
now carries the current Bowtie row and receiving paragraph; its existing
clinical programme block was preserved byte for byte.

This fixes a verified title-sizing defect: an oversized indivisible inline image
could extend beyond the SVG canvas. The regression test failed before the fix
and passed afterwards. The follow-up adds a bounded title test and a nightly
source fixture; the four existing fixtures are unchanged. Local Node 26.15.1
verification passed **71 focused tests in eight files**, with all **eight complete
ordinary pixel-unit layout objects unchanged**. The full workspace typecheck
passed **73/73 TypeScript projects**, all ten underlying generated checks passed,
and lint, formatting, spelling, dependencies, licences, structural checks and
knip passed. The normal commit hook passed, and the source stayed unchanged
through final verification.

The first three pre-push groups initially fell back because the checkout has
only the author fork as `origin`, then encountered the known `tsx` IPC startup
failure. The successful retry used the documented `PRE_PUSH_BASE` option with
the verified upstream merge base `ef22d26f0e006097633e95145c004f625708b6da`.
The same repository entrypoints ran through the locked `node --import tsx`
loader; no check, threshold, script or dependency metadata was changed. The
failed attempts remain unsuccessful execution history in the JSON receipt.

The current head's CI completed with **19 successful jobs and two scope skips**.
Its six unit shards passed **49,447 tests in 2,189 files**, with 319 skipped tests,
four expected failures, four TODOs and 17 skipped files. Documentation, CodeQL,
dependency review, lockfile validation, Labels and the Netlify preview passed;
Preview packages was skipped. All five inline review threads are resolved, and
the current CodeRabbit summary reports no actionable code findings. These
automated review results do not establish human vetting or maintainer acceptance.

The current [bench job](https://github.com/mermaid-js/mermaid/actions/runs/52972635292/job/164012331589)
rendered **158/158** corpus diagrams. The loaded core plus flowchart measured
179,119/179,500 gzip bytes, the core static closure measured 108,634/117,465 gzip
bytes, and the maximum static closure measured 112,479/121,021 gzip bytes. The
nonblocking Bowtie ASCII advisory remains 15.3 KB against a 15 KB target, matching
both preceding heads at the displayed precision; byte-identical output is not
asserted.

The [visual job](https://github.com/mermaid-js/mermaid/actions/runs/52972635292/job/164012331632)
passed **1,371 captures** and uploaded all five parts. Its scope was the PR and
baseline tiers; the nightly title fixture was not included. The live Argos UI
for build 11489 confirms the exact current head against baseline build 11279,
commit `7590e51a09320a718529030fb550567b50c61e85`: **one added image and
1,370 unchanged**, with all five parts received. It is waiting for review, and
the GitHub Argos status remains a failure for the added image. No approval state
was changed.

Separately, an agent inspected the exact-head
[Netlify preview](https://deploy-preview-9577--mermaid-js.netlify.app) through its
interactive editor. The five input strings were verified against their exact
repository fixtures and hashes. **Ten cases** completed: the four existing
fixtures and the new wide-title fixture, each in default/light and dark themes.
Labels, paths and canvas alignment were inspected successfully. In both wide
cases, the SVG canvas measured **4,040 pixels**, the inline image measured
**4,000 pixels**, and its parent was translated by `(20,20)`, leaving 20 pixels
on each side.

The live editor required `imageLabels: true` in its Config tab for the wide
case and the actual host-theme toggle for dark rendering. Four setup/repaint
captures remain excluded from the successful count: the missing-image-setting
attempt, two config-only dark attempts that remained light, and one transient
repaint. The JSON binds the completed cases and exclusions to the separate
browser receipt and artifact hashes. This is agent browser inspection, separate
from hosted Argos capture and nightly execution; it does not establish human
accessibility qualification, Argos approval or upstream acceptance. The source
PR remains open.

## Community listing: corrected immutable onboarding

[Mermaid #9576](https://github.com/mermaid-js/mermaid/pull/9576) was open and ready
for review at the original inspected head
`075d589df8ade82c2d1591198bf044a769e9ef9c`. That head's listed destination
`1d5ae969b39bbcce4831017b4251bc48814a74e2` tells readers to use Mermaid
12.4.0 and Node 24.22.3, although the package manifest requires Mermaid 12.4.1
and Node 26.15.1.

The selected replacement is
[`28a710b21b0e7782e4d9eec4018178c931ff5ef0`](https://github.com/edithatogo/rcagent/tree/28a710b21b0e7782e4d9eec4018178c931ff5ef0/packages/mermaid-investigation-diagrams),
the first merged revision whose README corrects both onboarding versions.
At the inspected `29c4ad9` baseline, later changes to this package were the README
and two change-analysis example files; moving the listing to that full master
was unnecessary for this repair. The later PR #352, PR #354 and PR #353 merges
are included in this documentation's receiving base. They do not replace the
qualified listing pin.

The published one-line listing refinement retains all twelve diagram names,
the local build and explicit registration requirements, and the absence of an
npm release. It states the compatibility boundary of this specific v12 package:
it is not compatible with Mermaid 13. The separate native Bowtie contribution
does not convert the external package into a v13 plugin. Publication is recorded
above against the new head. Its exact-head CI and documentation runs passed;
maintainer receiving remains pending.

### Qualification of the replacement source

The corrected destination has package tree
`963302bb1e67cbdf1835fa7a1039e4f16629f8b8`, source tree
`4a4cea5ed1ee0f0253c7c7aa8970838db10666e4`, and test tree
`568e1696bf67c57d9e872d5d2e0928f5acde2db7`. All three differ from the old
listing pin. The historical whole-package identity with the original
`8c8f33db` qualification therefore does not establish qualification of this
replacement.

There is a direct hosted receipt for the replacement:
[Mermaid workflow 52438019013](https://github.com/edithatogo/rcagent/actions/runs/52438019013),
attempt 1, a push run at exactly `28a710b21b0e7782e4d9eec4018178c931ff5ef0`.

| Receiving job | Observed result |
| --- | --- |
| [Parsers and renderers, job 162216186252](https://github.com/edithatogo/rcagent/actions/runs/52438019013/job/162216186252) | Passed strict TypeScript build, 655 Node tests with zero failures, and browser-host typechecking. |
| [Hosted browser qualification, job 162216702945](https://github.com/edithatogo/rcagent/actions/runs/52438019013/job/162216702945) | Passed the actual rendering/keyboard audit and uploaded its browser qualification artifacts. A raw browser case total is not asserted from the outer job log. |

Both jobs actually used Node **24.24.0**, and both logs contain the package's
`EBADENGINE` warning for its declared Node **26.15.1** requirement. The workflow
pins 24.24.0 at the inspected `29c4ad9` baseline. This is evidence for that actual runtime,
not a hosted Node 26 qualification. No engine downgrade or workflow bypass is
part of this documentation change. The separate Agent Skill Conformance result
at the same commit is not represented as green; its earlier receiving record
retains the upstream rate-limit limitation.

The exact replacement was also qualified locally on **Node 26.15.1** on
31 December using a temporary npm runtime and the unchanged lockfile. The strict
build and all **655 tests** passed with zero failures or skipped cases; coverage
was **99.18% lines, 92.14% branches and 99.81% functions**. Browser-host
typechecking passed, and the detached source worktree remained clean. The JSON
receipt records the commands and log hashes. Browser execution remains the
separate hosted Node 24.24.0 result; the hosted-only browser harness was not run
locally.

## BPMN: closed contribution, live successor, unresolved membership

[filipsajdak/mermaid#3](https://github.com/filipsajdak/mermaid/pull/3) is **closed
without merge** at `e73b6b9237784553d6dd6b712acf31858b147e6d`; GitHub records
closure on 30 December 2026 at 08:29:58 UTC. Its
[owner disposition](https://github.com/filipsajdak/mermaid/pull/3#issuecomment-8215033495)
accepts the rule's intent but says the v12 branch will not receive it. The owner
will carry the rule to the v13 work and specifically asks for multiple-event
handling when a constituent trigger is a message. The historical PR is retained
as the source of the contribution and is not reopened.

The receiving path is now
[Mermaid spec issue #9252](https://github.com/mermaid-js/mermaid/issues/9252),
which is **open**. An issue/specification is not a submitted or accepted code
port. On 30 December the owner
[confirmed first-party implementation had not started](https://github.com/mermaid-js/mermaid/issues/9252#issuecomment-8220161836).
A collaborator has offered a concrete v13 implementation at
[`akdkara/mermaid-bpmn`, commit `68735c78030b67558df8571f0ee45d884a07be7c`](https://github.com/akdkara/mermaid-bpmn/tree/68735c78030b67558df8571f0ee45d884a07be7c/packages/diagram-bpmn).
Both authors have
[deferred splitting it into PRs](https://github.com/mermaid-js/mermaid/issues/9252#issuecomment-8220767398)
until the maintainer decides whether its package-owned layout or the proposed
shared swimlane engine is the receiving architecture.

Inspection of that exact candidate identifies a narrower unresolved contract:

- `src/model.ts` represents an event with one `trigger: Trigger`; it has no
  constituent-trigger membership field.
- `src/parser/rules.ts` accepts `message`, `multiple` and
  `parallel-multiple` through a shared set, without inspecting membership.
- `src/parser/parse.spec.ts` already expects bare multiple events to accept
  message flows. Replacing only the old helper with the same whitelist would
  not implement the owner's membership condition.

The candidate is useful code to review with the existing owners. It is not a
received first-party dependency, and a new competing port is unnecessary.
The pending refinement is an owner-agreed representation or documented profile
for message membership, followed by the smallest parser/model/rule change and
focused tests. Whether a bare multiple event implicitly declares message
membership is a grammar/profile decision; this receipt makes no such assumption.

### Acceptance cases for the owner-led continuation

| Event and message-flow direction | Required result after the membership contract is chosen |
| --- | --- |
| Explicit message end/throw event as source; explicit message start/catch event as target | Accept when all other existing placement and flow rules pass. |
| Multiple end/throw source with a declared message member | Accept. |
| Multiple or parallel-multiple start/catch target with a declared message member | Accept where the event position permits that trigger. |
| Multiple event with an explicitly complete trigger set containing no message | Reject the message-flow endpoint. |
| Bare multiple event with membership unavailable | Preserve that uncertainty; do not claim a membership check has passed. The owner must choose an explicit syntax/profile rule or diagnostic. |
| Catching event used to send, throwing event used to receive, or a plain none event used for a message | Continue to reject. |

The original role guard's ownership boundaries remain: pools, containment,
non-event endpoints, trigger-position legality, sequence flows and cardinality
stay with their existing validators. The continuation must test both allowed
and rejected multiple-event cases without weakening those rules.

## Scope and remaining receiving

The listing repair, Domain Storytelling refinement and native Bowtie refinements
are published through their existing owning branches. The listing's exact-head
CI and documentation runs passed. Bowtie's current title-bounds follow-up has
successful exact-head hosted checks, visual capture and ten separate interactive
browser observations; Argos review and maintainer acceptance remain pending.
Its first-publication results remain separate historical evidence. Domain
Storytelling has no observed hosted checks. All three source PRs remain open and
await maintainer or author acceptance. The corrected BPMN tracking
retains its owner's continuation path. Original source receipts, prior tests and
contribution authorship remain intact. Upstream
maintainer acceptance, the BPMN syntax/profile and layout decisions, hosted
Node 26 qualification, native-v13 package acceptance, and clinical or operational
qualification are separate remaining gates.
