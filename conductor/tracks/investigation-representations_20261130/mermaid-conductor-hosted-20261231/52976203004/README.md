# Final installed Mermaid workspace qualification

The genuine hosted checkout at Mermaid commit
`59baaad3910778091ea6f05c932940df7a129e67`, tree
`bc06468ad85255ab4834004a2f2f3b400799f0a0`, passed all 30 provider-independent
infrastructure task contracts and the full isolated harness with actual Chromium.
This directory preserves that result in the receiving rcagent repository.

## Observed results

| Gate | Result | Evidence |
| --- | --- | --- |
| Installed acceptance | Pass; all 30 tasks and final source/receipt freshness | [Run 52976203004](https://github.com/edithatogo/mermaid/actions/runs/52976203004), [acceptance.json](./runner-evidence/acceptance.json) |
| Full harness | 88 passed, 0 failed, 0 skipped, 0 todo; actual Chromium executed | [harness-tests.json](./runner-evidence/harness-tests.json) |
| Python and independent Node provenance tests | 57 and 9 passed respectively | `runner-evidence/` process logs |
| Mermaid release build and built-package TypeScript checks | Pass | Acceptance workflow and retained build/type logs |
| Upstream unit workflow | Pass, including California-timezone Gantt and out-of-tree TypeScript build | [Run 52976203017](https://github.com/edithatogo/mermaid/actions/runs/52976203017) |
| Full lint and Docker lint | Pass, including schema, cycles, docs and test inventory | [Run 52976203007](https://github.com/edithatogo/mermaid/actions/runs/52976203007) |

[workflow-jobs.json](./workflow-jobs.json) retains the actual run identity,
source commit, conclusions and step results fetched from GitHub. The upstream
unit workflow's conditional Codecov upload was skipped on this branch; all of
its test and build steps passed. The dedicated harness had no skipped cases.

## Artifact integrity and reproduction

The acceptance artifact is
`installed-mermaid-conductor-59baaad3910778091ea6f05c932940df7a129e67`,
artifact ID `18334566863`, job ID `164023968528`, with 103,429 ZIP bytes and
SHA-256 `4d4f811cf1606d2766bc626541130b9e646ec15257a36b7c4b2472f3b5db7e00`.

All 84 file members are retained. [artifact-origin.json](./artifact-origin.json)
maps each original member to its stored path, original byte length and hash.
JSON reports and task receipts retain their original bytes. Each `.log.json`
file is a reversible UTF-8 envelope: encode its `text` field as UTF-8 to recover
the original bytes, then compare `originalBytes` and `originalSha256`.
[sha256.json](./sha256.json) inventories every retained file in this directory
except itself, including these explanatory records.

The workflow also verified all 364 acceptance-evidence files and 37 validation
files already present in the pinned workspace. That history includes failed
local and hosted attempts; the final successful result does not erase them.

## Acceptance scope

The qualified tasks are T01-01–08, T02-01–08, T03-01–08 and T04-01–06.
The 42-task original plan has 39 installed-profile tasks. Six production
diagram implementation/qualification tasks and three provider-dependent tasks
remain open. The three portable-overlay-only tasks do not apply here.
No production diagram acceptance or provider invocation is claimed.

These are archived results from the identified hosted checkout. They must not
be copied into a new checkout as fresh runtime receipts. The receiving rcagent
checkout has its own local doctor and T01-01–04 evidence; its current published
head must also pass the pinned-workspace check and protected repository checks
in [PR #353](https://github.com/edithatogo/rcagent/pull/353).
