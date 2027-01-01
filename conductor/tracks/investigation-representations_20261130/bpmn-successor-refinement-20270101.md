# BPMN successor refinement — 1 January 2027

## Outcome

The bounded membership refinement is implemented, locally verified and published
in [Mermaid fork PR #3](https://github.com/edithatogo/mermaid/pull/3). The eight-file
change is based on the existing successor branch, with no competing first-party
port. This PR is a review surface in the owner's fork; it does not establish
upstream submission or acceptance.

Creating the intended PR against
`akdkara/mermaid-bpmn:feature/7699_bpmn-diagram` returned HTTP 403,
`Resource not accessible by integration`. No alternate credential or upstream
write path was attempted. The owner decisions in
[Mermaid issue #9252](https://github.com/mermaid-js/mermaid/issues/9252), including
profile acceptance and layout/first-party receiving, remain open. Historical
`filipsajdak/mermaid#3` remains closed and unmerged.

The [machine receipt](./bpmn-successor-refinement-20270101.json) binds the source,
checks, failed attempts, review artifacts and publication state. Earlier
[31 December evidence](./upstream-receiving-20261231.md) is preserved.

## Implemented behavior

`parseBpmn` accepts a `multipleEventTriggers` map of complete member lists keyed by event id.
Valid lists are copied into the model as `triggerMembers`.

| Endpoint case | Result |
| --- | --- |
| Explicit message event with the correct role | Existing acceptance retained |
| Valid complete multiple members containing a message | Accepted under the existing role and connection rules |
| Valid complete members without a message | `BPMN_CONNECTION` error |
| Unspecified members | Bare syntax accepted with a ranged `BPMN_INCOMPLETE` warning |
| Invalid supplied members | Primary diagnostics retained; no authoritative members or derivative membership diagnostics |
| Wrong role or plain event | Existing endpoint error retained |

The profile supports message, timer, conditional, signal, error and escalation.
It requires at least two definitions and permits repeated kinds, because two
distinct definitions can both be messages. It checks map/list shape, event ids,
element kind, member kind, event position and placement. Independent pool,
sequence and non-event endpoint checks remain active. A different endpoint
with genuinely omitted membership still receives its warning.

This is a proposed parser API profile, with no new diagram grammar or
front-matter option. Ordinary rendering does not supply member lists and
retains unverified-member warnings. Definition identities/payloads and compound
link/cancel/terminate/compensation behavior remain outside this profile; that
does not classify all such combinations as invalid BPMN. No full BPMN execution
or conformance is claimed. Reference:
[BPMN 2.0.2, sections 10.5.1–10.5.5](https://www.omg.org/spec/BPMN/2.0.2/PDF).

## Source identity

| Item | Revision |
| --- | --- |
| Successor base | `68735c78030b67558df8571f0ee45d884a07be7c` |
| Final local commit | `be7b95c11b03ba8019345c7fe24dfdfc27256053` |
| Published head | `0d033e02aeaac5fac2769a43eb5bbaab89993e4b` |
| Identical local and published Git tree | `13a9f224c097084279ecb904a2d2ee7090d5401b` |
| Canonical files-map SHA-256 | `b667f6822e0dcd454822362e9884ec8d8caa8af1bbc382df90bd64bd26fea012` |

The files-map digest hashes compact key-sorted JSON mapping each of the eight
paths to its SHA-256. It is not the byte hash of the enclosing manifest. The
published branch contains the original refinement and subsequent review fixes;
the final tree was read back through GitHub and matches the checked local tree.

## Verification and review

Node 26.15.1 and pnpm 12.26.0 executed **329 passing tests**: 220 BPMN package
tests plus 109 conformance tests, including 78 new membership cases. There were
no failures or skips in the final focused run. Scoped ESLint, changed-file
formatting, package types and normal pre-commit hooks passed.

The corrected source passed **73 of 73 workspace TypeScript projects** in
238.3 seconds with one worker. The final type-only return-annotation cleanup
also passed the final package check. Spelling, Knip, dependency/license checks
and the unchanged structural-audit gate passed. Non-failing advisory hints are
retained in the evidence.

All ten generated-file component checks passed through unchanged entry points
using Node's `--import tsx`; the environment blocks the tsx CLI's Unix IPC
socket. These checks preceded the final diagnostic correction; their generator,
schema, grammar and manifest inputs are unchanged. The complete static wrapper
is not claimed as passed. The targeted golden selection was one pass and 1,077
filtered skips, not a complete golden-suite pass.

The [automated review finding](https://github.com/edithatogo/mermaid/pull/3#discussion_r5116622821)
exposed invalid declarations being treated as complete membership or incorrectly
reported as absent. Seventeen additional public-parser regressions reproduced
15 failures before the correction. Internal invalid-state handling now prevents
those derivative diagnostics without hiding independent connection errors.
The final structural audit also caught a private named type in the helper's
exported signature; an inline structural annotation fixed it without changing
runtime behavior or loosening a gate.

Earlier approvals are superseded and preserved. The final three roles are root
acceptance, evidence integrity and scope/safety/privacy. The correction author
and separate scope reviewer are identified in the receipt. These agents share
model/context limits; the evidence reviewer authored 72 new tests and root
authored six. Agent agreement is not human independence or maintainer approval.

Original regression failures, lint findings, wrapper launch failures, worker
SIGKILLs, an interrupted typecheck attempt and the structural failure remain
available alongside successful reruns. No failed attempt is rewritten as a pass.

## Hosted and rcagent receiving checkpoint

Hosted qualification of the final source remains pending. Current runs are:

- [Dependency Review](https://github.com/edithatogo/mermaid/actions/runs/53142398776): `success`.
- [CI](https://github.com/edithatogo/mermaid/actions/runs/53142398708): `pending`.
- [Review PR](https://github.com/edithatogo/mermaid/actions/runs/53142395985): `startup_failure`.
- [Apply labels to PR](https://github.com/edithatogo/mermaid/actions/runs/53142397053): `startup_failure`.

The fork PR remains draft under the repository's rule to mark work ready only
after CI is green. No runner, workflow, protection or approval requirement was
changed to obtain acceptance.

This rcagent increment changes five Track 18 documentation files. It preserves
the shared workspace/T02 lane, pedigree/clinical work, runtime/security changes,
workflows, dependency locks, Gitlinks and earlier receipts. This is a
prepublication checkpoint: the receiving PR and final delivery receipt record
its actual required checks and merge outcome. Upstream profile acceptance,
layout decisions and hosted qualification remain separate open steps.
