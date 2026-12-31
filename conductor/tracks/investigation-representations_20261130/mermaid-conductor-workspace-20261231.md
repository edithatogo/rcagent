# Mermaid Conductor development workspace — 31 December 2026

This document retains the original integration and source-59 qualification
checkpoint. See the [1 January continuation](./mermaid-conductor-continuation-20270101.md)
and [current machine record](./mermaid-conductor-workspace-20261231.json) for
the subsequent shared-tooling implementation and current receiving pin.

## Authority and scope

The owner asked to incorporate the earlier Mermaid Conductor plan into rcagent
as a submodule, then implement as much as possible. This continuation belongs
to Track 18's existing repository engineering scope and catalogue
[#162](https://github.com/edithatogo/rcagent/issues/162). It carries the original
monorepo plan alongside the existing rcagent diagram profile.

The original inspected rcagent base was
`29c4ad9fc9bceddf047137f60a7f3b2ea0bd7068`. This integration also preserves
the clinical programme and pedigree foundation from master
`2d15f86719b2380e748a62875e752c988450f5bf` (PR #352), including the concurrent
PR-branch merge `482b5379bdad962cff042663ae71e5816865dbb9`.
While receiving checks were running, the owner merged PR #354 at
`7d2f68e162b38972aa862816eb709f7d34b00986`, adopting the Python 3.14/3.15
consumer runtime policy. This integration preserves that migration exactly
and requires fresh checks on the updated rcagent head. It does not change
the separately qualified Mermaid source pin.
The current authorisation covers
the requested submodule integration, implementation, verification and bounded
rework. Existing release, private-data, provider and accountable-authority
boundaries remain applicable. No model execution is required to install the
workspace or verify its deterministic infrastructure.

The [machine-readable record](./mermaid-conductor-workspace-20261231.json)
retains the source identities, four-track mapping and all 42 atomic task IDs.
It is an integration record; execution results require their own source-bound
receipts.

## Existing system and integration choice

The separately versioned workspace is a real Git submodule at
`.agents/workspaces/mermaid-conductor`, using the owner's existing
[`edithatogo/mermaid`](https://github.com/edithatogo/mermaid) fork. The published
workspace revision at the recorded receiving checkpoint is
[`59baaad3910778091ea6f05c932940df7a129e67`](https://github.com/edithatogo/mermaid/commit/59baaad3910778091ea6f05c932940df7a129e67)
on `conductor/mermaid-plan-20261231`. The Gitlink pins that revision. The
[receiving receipt](./mermaid-conductor-receiving-20261231/receipt.json) records a
clean rcagent submodule checkout, its installed doctor and fresh T01-01–04 passes.
The workspace contains the upstream
Mermaid source, the recovered Conductor plan and executable harness, and its
own nested `.agents/plugins/conductor` submodule.

This uses an existing upstream fork and installer. The small rcagent addition
is the pinned workspace and its navigation/evidence mapping. The original
source bundle remains identifiable at
`106c7227e9cec62bf9dd0b83e92bcfe063bc0a13`, with SHA-256
`9d978153da52f5203380eb13344de9c907266581685747c30f69d6864304ecf4`.
The source baseline is Mermaid
`7a027f757cbecf87d93cb7da591506b66f6f134d` (12.3.0); the nested Conductor pin is
`6e8f9a860bcdd6a2c423473c12e745200688c633`. Installation verifies genuine Git
objects and ancestry, rather than accepting a directory with matching names.

| Execution profile | Source and plan owner | Acceptance boundary |
| --- | --- | --- |
| rcagent external diagrams | `packages/mermaid-investigation-diagrams`, the local synthesizer skill and Track 18 IR leaves | Existing locked rcagent parser, renderer, method and hosted browser checks |
| Mermaid monorepo workspace | `.agents/workspaces/mermaid-conductor`, its `conductor/` context and task catalogue | Original pinned-source contracts, installed doctor, atomic task receipts and production acceptance gates |

The original four track identifiers are local to the nested workspace. They
do not replace rcagent Tracks 01–04 or turn a monorepo task result into an
IR03–IR12 acceptance result. The existing rcagent root Conductor installation,
adapted synthesizer skill and portable investigation package retain their own
roles. Neither profile establishes native upstream acceptance or a release.

## Complete original plan mapping

After initialising the submodule, begin with its `conductor/index.md`, then
load only the selected track's `index.md`, `spec.md`, `plan.md`, `metadata.json`
and atomic task page. The canonical execution contracts remain in the
workspace's `conductor/task-catalog.json`.

| Original track | Atomic tasks | Workspace plan | Purpose |
| --- | --- | --- | --- |
| `track_01_context_engine_ast` | T01-01–T01-08 (8) | `conductor/tracks/track_01_context_engine_ast/plan.md` | Pinned installation, live AST contracts, topology routing and context integrity |
| `track_02_formal_grammar_harness` | T02-01–T02-12 (12) | `conductor/tracks/track_02_formal_grammar_harness/plan.md` | Parser contracts, generated-input checks, bounded execution and database isolation |
| `track_03_geometry_visual_quality` | T03-01–T03-10 (10) | `conductor/tracks/track_03_geometry_visual_quality/plan.md` | SVG geometry, look/theme matrix, accessibility, security and real bundle qualification |
| `track_04_autonomous_mermaid_skill` | T04-01–T04-12 (12) | `conductor/tracks/track_04_autonomous_mermaid_skill/plan.md` | Task verification, constrained orchestration, resumption and acceptance evidence |

These are 42 task contracts, not 42 completion claims. Keep their dependency
graph and task-specific read/write scopes authoritative. The first installation
milestone, T01-04, passed in the authentic Mermaid implementation checkout.
A passing installed doctor and current T01-04 receipt establish that milestone;
fixture bootstrap tests or the rcagent root Conductor submodule do not.

## Qualified installed infrastructure

The final pinned workspace passed all three triggered workflows at
`59baaad3910778091ea6f05c932940df7a129e67`:

| Qualification | Observed result | Source-bound evidence |
| --- | --- | --- |
| Installed task contracts | All 30 infrastructure tasks passed, including the final receipt-freshness check | [Acceptance run 52976203004](https://github.com/edithatogo/mermaid/actions/runs/52976203004) |
| Full isolated harness with actual Chromium | 88 tests passed; zero failed, skipped or todo cases | [Actual harness report](./mermaid-conductor-hosted-20261231/52976203004/runner-evidence/harness-tests.json) |
| Installer and provenance regressions | 57 Python tests and 9 independent Node tests passed | [Retained runner evidence](./mermaid-conductor-hosted-20261231/52976203004/README.md) |
| Mermaid release build and built-package types | Passed | Acceptance run 52976203004 |
| Upstream unit suite, California-timezone Gantt and out-of-tree TypeScript build | All required test/build steps passed; the branch-conditioned Codecov upload was skipped | [Unit run 52976203017](https://github.com/edithatogo/mermaid/actions/runs/52976203017) |
| Full lint, schema synchronization, circular dependencies, docs and Docker lint | Passed | [Lint run 52976203007](https://github.com/edithatogo/mermaid/actions/runs/52976203007) |

The [archived acceptance record](./mermaid-conductor-hosted-20261231/52976203004/runner-evidence/acceptance.json)
and [workflow/job observations](./mermaid-conductor-hosted-20261231/52976203004/workflow-jobs.json)
identify this exact source commit. All 84 artifact members are retained, with
original member hashes and reversible log envelopes. The archive is recorded
in rcagent so retaining the final result does not change the qualified Mermaid
source. The current catalogue SHA-256 is
`0df67de80148ad60fdd06356995e462240cb12f8e7560d9b135c5b8e034dccb4`.

| Current installed profile | Task IDs | Count |
| --- | --- | --- |
| Qualified context and installation | T01-01–08 | 8 |
| Qualified grammar infrastructure | T02-01–08 | 8 |
| Qualified geometry and quality infrastructure | T03-01–08 | 8 |
| Qualified task and orchestration infrastructure | T04-01–06 | 6 |
| Production diagram implementation and qualification remain open | T02-09–12, T03-09–10 | 6 |
| Provider preflight, synthesis and archive sequence remain open | T04-07–09 | 3 |
| Portable-overlay-only contracts; not applicable to this installed checkout | T04-10–12 | 3 |

The original plan still contains 42 tasks: 39 apply to the installed profile,
30 are qualified and 9 remain open. These infrastructure and synthetic-fixture
passes do not establish production diagram acceptance or provider-backed
synthesis. The broader rcagent clinical/pedigree programme retains its own
owners, contracts and acceptance gates.

The production chain needs a concrete target language, semantic expectations
and independent examples. The workspace's `carepath` specification is an
example; its production directory, validation manifest and target build
snapshots do not exist at this pin. Begin the owning track and capture a
pristine baseline before production edits. T03-10's task paths and the
orchestrator's generated track paths must refer to that same real track.

The provider sequence additionally needs an explicitly selected worker or
provider/model configuration. Preflight checks configuration and a real
browser probe; it does not authenticate or call the provider. For this source
revision, preflight reads `CHROMIUM_EXECUTABLE_PATH`, while the browser gates
read `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH` or Playwright's managed browser.
Set both variables to the same compatible binary when configuring that run.
The production verifier inspects retained outputs; passing it alone is not
evidence that synthesis was executed. These next-run requirements leave the
current infrastructure qualification unchanged.

### Integration repairs included in the qualified source

The workspace validates authentic Git objects and pinned sources, binds context
and receipts to declared file content, and preserves task progress only when
the complete contract is unchanged. The browser runtime uses a native module
loader that cannot capture Vitest's private transform helpers. The isolated
Node/Chromium harness has a typed lint project and its own test environment;
the upstream JSDOM runner no longer rediscovers those seven harness files.
The dedicated acceptance workflow covers the same push, PR and merge-group
events as upstream unit testing.

The task-summary parser now ignores ANSI colour escapes only in its admission
view, preserves the raw process streams and requires positive test-level
counts. Failed, skipped, pending and todo cases still reject admission.
Regression tests cover these repairs. Test thresholds, assertions, case counts
and production acceptance gates were not relaxed.

### rcagent receiving

The [local receiving receipt](./mermaid-conductor-receiving-20261231/receipt.json)
passes the exact final Gitlink, nested official Conductor pin, clean workspace,
installed doctor and fresh T01-01–04 prerequisite chain. These are fresh runtime
receipts from the receiving checkout. The 30-task hosted result belongs to the
identified Mermaid CI checkout and is archived evidence.

The [actual hosted receiving run 52978215330](https://github.com/edithatogo/rcagent/actions/runs/52978215330)
also passed for Mermaid pin `59baaad3910778091ea6f05c932940df7a129e67` on the
prior rcagent PR head `59241d3a776f8f375141355671a1fd915a4f9272`. Its
[retained installation report](./mermaid-conductor-receiving-20261231/hosted/52978215330/installation.json)
identifies the tested PR merge revision and all four passing task receipts.
The subsequent master runtime-policy integration requires its own current-head
checks; this earlier pass remains attached to its actual source identities.

[PR #353](https://github.com/edithatogo/rcagent/pull/353) is the authority for the
published rcagent head and actual protected receiving. Its **Pinned workspace
installation and T01-04** check must pass on the current head, alongside the
repository's required checks, before merge. A prior rcagent receiving run is
not proof for the final head. Existing rcagent package code, the clinical
programme and the existing diagram workflow are preserved from the integrated
master revision.

## Historical local checkpoints and hosted attempts

The [workspace acceptance record](https://github.com/edithatogo/mermaid/blob/356c24b51a60ecf613c4005831618efa8d7b3bda/conductor/acceptance/20261231/README.md)
retains the recorded **25 passing local task receipts**. Its
[machine summary](https://github.com/edithatogo/mermaid/blob/356c24b51a60ecf613c4005831618efa8d7b3bda/conductor/acceptance/20261231/acceptance.json),
[freshness check](https://github.com/edithatogo/mermaid/blob/356c24b51a60ecf613c4005831618efa8d7b3bda/conductor/acceptance/20261231/task-status.json),
[installed doctor](https://github.com/edithatogo/mermaid/blob/356c24b51a60ecf613c4005831618efa8d7b3bda/conductor/acceptance/20261231/installed-doctor.json)
and individual `task-receipts/` belong to the genuine implementation checkout.
They are archived evidence; a receiving checkout must produce its own runtime
receipts. This table preserves the earlier local result and does not replace
the final 30-task hosted qualification above.

| Status at the recorded local checkpoint | Task IDs | Count |
| --- | --- | --- |
| Passed — context and installation | T01-01–08 | 8 |
| Passed — grammar infrastructure | T02-01–04, T02-07–08 | 6 |
| Passed — geometry/quality infrastructure | T03-01–05 | 5 |
| Passed — task/orchestration infrastructure | T04-01–06 | 6 |
| Failed latency criterion | T02-05 | 1 |
| Blocked by T02-05 | T02-06 | 1 |
| Actual browser execution pending | T03-06–08 | 3 |
| Production diagram implementation/qualification pending | T02-09–12, T03-09–10 | 6 |
| Provider/preflight/synthesis/archive sequence pending | T04-07–09 | 3 |
| Portable overlay profile; not applicable to the installed checkout | T04-10–12 | 3 |

T02-05 recorded a valid parse taking **25.153 ms** against the unchanged
exclusive **15 ms** limit. A separate successful diagnostic run does not replace
that failed receipt. T02-06 was blocked and three browser tasks were pending
at that checkpoint; the local harness's three skipped browser cases did not
count as passes. Later hosted runs passed those contracts without changing
the latency limit. The historical timing failure remains evidence of variation
in the local environment, not a universal latency guarantee. The recovered
bundle's older catalogue hash remains separately recorded.

The initial hosted attempt
[52967336400](https://github.com/edithatogo/mermaid/actions/runs/52967336400)
failed before any job ran. The published follow-up repairs the workflow's
environment initialisation without changing its acceptance gates. A repaired
workflow definition is not a hosted pass. See the workspace's
`conductor/acceptance/20261231/hosted-attempts.json` for the retained attempt.
The follow-up [hosted run 52967665733](https://github.com/edithatogo/mermaid/actions/runs/52967665733)
started a job but failed package-manager setup before tests: `pnpm/action-setup`
rejected an explicit version alongside the integrity-suffixed `packageManager`
pin. The current workspace removes the redundant input and asserts pnpm 10.30.3.
[Run 52968156448](https://github.com/edithatogo/mermaid/actions/runs/52968156448)
executed real Chromium and exposed the transformed-import defect: 80 of 83
harness tests passed. After repair,
[run 52972844172](https://github.com/edithatogo/mermaid/actions/runs/52972844172)
passed all 88 harness tests and 27 task contracts, but the ANSI-summary admission
defect rejected T03-06 and blocked its two dependants. After that repair,
[run 52974357258](https://github.com/edithatogo/mermaid/actions/runs/52974357258)
passed all 30 contracts; its separate upstream unit workflow exposed the
incorrect JSDOM discovery of the isolated harness. The final pinned source
fixes that environment boundary and passes all three workflows above.
Each failure remains in the workspace's
`conductor/acceptance/20261231/hosted-attempts.json` and retained evidence.

## Initialise and inspect

Run these commands from the rcagent repository root:

```sh
git submodule sync -- .agents/workspaces/mermaid-conductor
git submodule update --init --recursive -- .agents/workspaces/mermaid-conductor
git ls-files --stage -- .agents/workspaces/mermaid-conductor
git submodule status --recursive -- .agents/workspaces/mermaid-conductor
git -C .agents/workspaces/mermaid-conductor status --short
```

The index entry must have mode `160000`; the checked-out workspace HEAD must
match that entry, and its nested Conductor HEAD must match the pin above.
An uninitialised submodule, modified checkout or mismatched pin requires
reconciliation before claiming a clean installation.

Run workspace commands inside the nested repository:

```sh
cd .agents/workspaces/mermaid-conductor
python3 scripts/conductor-doctor.py --mode installed
python3 scripts/conductor-task.py --check
python3 scripts/conductor-task.py --list
python3 scripts/conductor-task.py --next
```

The installed doctor verifies the nested plugin, actual Gitlink, stored
upstream origin, complete six-command Gemini compatibility bridge and managed
instruction pointers. A bridge or relative link does not itself register an
extension globally with Gemini CLI.

For a fresh task-verification run, execute the prerequisite chain in order:

```sh
python3 scripts/conductor-task.py --verify T01-01
python3 scripts/conductor-task.py --verify T01-02
python3 scripts/conductor-task.py --verify T01-03
python3 scripts/conductor-task.py --verify T01-04
```

Receipts are written inside the workspace under
`conductor/.runtime/task-receipts/`. They bind declared inputs, output files,
commands and dependency receipts. Preserve a durable, reviewed copy of the
actual execution evidence in the integration receipt; ignored local receipts
are not distributed by a Gitlink. Reverify affected tasks after changing
their inputs instead of copying a previous pass to a different checkout.

## Implement and update a pin

Continue automatically through ready tasks and bounded rework; do not ask for
routine approval. Use `--next` and the selected atomic contract to identify
the next eligible task. Install developer dependencies from the workspace's
own exact lockfiles when the selected gate requires them. The recommendation
is to complete deterministic infrastructure before provider-dependent
synthesis. The safe default for an unavailable provider, browser or upstream
build is an explicit unexecuted or failed gate while independent work continues.

Develop changes on a named branch in the Mermaid fork. Review and commit the
workspace changes there, verify its required gates, and make the commit
available at its declared remote before advancing rcagent's Gitlink. Review
the exact submodule diff and update this record with the new pin and evidence.
Do not advance this workspace automatically to the fork's `develop` branch:
the current v13 work and this recovered v12.3.0 acceptance profile have distinct
interfaces, dependencies and existing contribution owners.

An ordinary `git submodule update --init --recursive` follows the commit
recorded by rcagent. Use that operation for reproduction; a remote-tracking
update can change the source being accepted. Publish and receiving status
must be recorded separately from local verification.

## Acceptance, limits and rollback

The integration receipt must identify the final Mermaid workspace commit,
rcagent Gitlink, nested Conductor pin, exact commands and results, retained
failures, agent review and actual hosted receiving state. Do not mark the
original tracks complete from the presence of this mapping. Do not claim a
production diagram, provider-backed synthesis, eight-cell browser matrix or
bundle budget until its declared gate has run and passed.

The existing rcagent package keeps its locked gates and historical evidence.
Its hosted-only browser policy cannot be bypassed by running another profile.
Public and generated-synthetic inputs remain the data boundary; no patient
records or private clinical material are needed for this continuation.

To roll back, revert the bounded rcagent Gitlink/navigation increment and, if
needed, the isolated Mermaid workspace commits. Preserve the original bundle,
prior receipts and existing contribution branches. Never remove a local
submodule directory until its uncommitted work has been checked and preserved.

### Receiving pin refresh

The [source evidence history](https://github.com/edithatogo/mermaid/tree/59baaad3910778091ea6f05c932940df7a129e67/conductor/acceptance/20261231)
is retained inside the pinned source. The final pin's
[successful hosted qualification](./mermaid-conductor-hosted-20261231/52976203004/README.md)
is archived here in rcagent. The
[previous local receiving record](./mermaid-conductor-receiving-20261231/previous/0bc01776347881aeb676cdcae65990bca40575bd/receipt.json)
remains bound to `0bc01776347881aeb676cdcae65990bca40575bd`, and the
[prior hosted receiving result](./mermaid-conductor-receiving-20261231/hosted/52968529432/installation.json)
remains bound to `356c24b51a60ecf613c4005831618efa8d7b3bda`. Neither is
relabelled as a hosted rcagent result for the current PR head.
