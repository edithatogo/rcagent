# Mermaid Conductor development workspace — 31 December 2026

## Authority and scope

The owner asked to incorporate the earlier Mermaid Conductor plan into rcagent
as a submodule, then implement as much as possible. This continuation belongs
to Track 18's existing repository engineering scope and catalogue
[#162](https://github.com/edithatogo/rcagent/issues/162). It carries the original
monorepo plan alongside the existing rcagent diagram profile.

The inspected rcagent base is
`29c4ad9fc9bceddf047137f60a7f3b2ea0bd7068`. The current authorisation covers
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
[`c5437a2f5f0f4b075f5b4d91d2c4ed223e590021`](https://github.com/edithatogo/mermaid/commit/c5437a2f5f0f4b075f5b4d91d2c4ed223e590021)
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

## Recorded implementation and remaining work

The [workspace acceptance record](https://github.com/edithatogo/mermaid/blob/356c24b51a60ecf613c4005831618efa8d7b3bda/conductor/acceptance/20261231/README.md)
retains the recorded **25 passing local task receipts**. Its
[machine summary](https://github.com/edithatogo/mermaid/blob/356c24b51a60ecf613c4005831618efa8d7b3bda/conductor/acceptance/20261231/acceptance.json),
[freshness check](https://github.com/edithatogo/mermaid/blob/356c24b51a60ecf613c4005831618efa8d7b3bda/conductor/acceptance/20261231/task-status.json),
[installed doctor](https://github.com/edithatogo/mermaid/blob/356c24b51a60ecf613c4005831618efa8d7b3bda/conductor/acceptance/20261231/installed-doctor.json)
and individual `task-receipts/` belong to the genuine implementation checkout.
They are archived evidence; a receiving checkout must produce its own runtime
receipts. The separate [rcagent receiving record](./mermaid-conductor-receiving-20261231/receipt.json)
now verifies the exact Gitlink, nested official Conductor pin, clean workspace,
installed doctor and fresh T01-01–04 prerequisite chain. It does not rerun all
25 implementation-checkpoint tasks. Full Mermaid hosted acceptance and
rcagent's hosted receiving checks remain pending.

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
that failed receipt; T02-06 remains blocked. Three browser tasks remain pending,
and the local harness's three skipped browser cases do not count as passes.
The current catalogue SHA-256 is
`0df67de80148ad60fdd06356995e462240cb12f8e7560d9b135c5b8e034dccb4`;
the recovered bundle's older catalogue hash remains separately recorded.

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
is the subsequent actual hosted attempt; its result remains a separate checkpoint.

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

The [current workspace evidence](https://github.com/edithatogo/mermaid/tree/c5437a2f5f0f4b075f5b4d91d2c4ed223e590021/conductor/acceptance/20261231) belongs to `c5437a2f5f0f4b075f5b4d91d2c4ed223e590021`. The new local receiving receipt covers only the installed doctor and T01-01–04. The broader task counts above retain their original checkpoint. The [previous local receiving record](./mermaid-conductor-receiving-20261231/previous/356c24b51a60ecf613c4005831618efa8d7b3bda/receipt.json) and [actual prior hosted receiving result](./mermaid-conductor-receiving-20261231/hosted/52968529432/installation.json) remain bound to `356c24b51a60ecf613c4005831618efa8d7b3bda`. Hosted qualification of the new pin is separate.
