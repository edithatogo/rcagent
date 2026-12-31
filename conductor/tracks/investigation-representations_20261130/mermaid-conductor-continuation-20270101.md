# Mermaid Conductor shared tooling continuation — 1 January 2027

## Authority and bounded context

The owner requested continued implementation of the incorporated four-track
Mermaid Conductor plan. This is a continuation of Track 18 and
[#162](https://github.com/edithatogo/rcagent/issues/162). The original context
snapshot and historical source-bound receipts remain unchanged.

The initially inspected rcagent base was
`0be97cb2920a62fafadd5177636b02d819fea073`, which preserves the completed
submodule integration in [PR #353](https://github.com/edithatogo/rcagent/pull/353)
and upstream receiving metadata from PR #356. The starting Mermaid Gitlink is
`59baaad3910778091ea6f05c932940df7a129e67` on
`conductor/mermaid-plan-20261231`. It carries the complete original 42-task
catalogue and has 30 qualified installed-profile tasks. Nine applicable tasks
remain open; three tasks apply only to the portable overlay.

Before this continuation's receiving changes, the working branch advanced to
`f23e79cf4125299d46cc20ca82b006f78dcf1f0c`, preserving the received native
pedigree implementation from PR #355. Its clinical package, diagram workflow
and owned programme records are unchanged by this continuation.

Publication also integrates master
`fb1fc72c2ec00486279bd853d747bda2dffded71`, which received the pedigree
qualification/catalogue documentation in PR #358. Those received clinical
records are preserved. The local receiving receipt retains `f23e79cf…` as
the base actually inspected; the new publication requires fresh current-head
hosted checks after this integration.

## Ownership and fit

This leaf owns two repairs in the separately versioned Mermaid workspace,
their focused regression tests and generated task instructions, the existing
hosted acceptance workflow, and rcagent's Gitlink and receiving evidence.
It reuses the existing task verifier, Playwright harness, Python standard
library, installed doctor and receiving workflow. No dependency is added.

The received native pedigree implementation in
[PR #355](https://github.com/edithatogo/rcagent/pull/355) and the standards
contracts in [PR #357](https://github.com/edithatogo/rcagent/pull/357) have
separate owners. This continuation does not duplicate their renderers,
notation profiles, requirement catalogue or clinical acceptance claims.
Ordinary clinical pathways retain the native/profile-first route in the
clinical programme. The original `carepath` is an example specification,
not an authorised new production language.

## Implementation contracts

| Gap | Bounded repair | Required evidence |
| --- | --- | --- |
| Preflight can miss the browser used by the harness, including Playwright's managed headless shell | Share the actual Playwright launch helper; preserve canonical and legacy executable overrides; retain bounded launch, smoke page and cleanup | Failing then passing override/probe regressions, existing runtime regressions, actual Chromium smoke through the same helper in hosted CI |
| T03-10 hardcodes runtime paths that do not match generated track IDs | Bind the manifest's exact `bundle.baseline` as a receipt input and `bundle.candidate` as a receipt output | Failing then passing missing/malformed/moved/changed-artifact regressions and fresh receipt checks; no inferred paths or copied aliases |
| Task instructions omit dynamic artifact ownership | Render the declared manifest and its input/output roles in generated task pages | Focused failing then passing page regression and complete generated-page consistency check |
| Hosted receiving checks the pin but can overlook stale recorded tree or catalogue identities | Compare the recorded tree and catalogue SHA-256 with the actual checked-out source and retain both in the installation report | Run the actual receiving script with deliberately stale metadata before and after the repair, then qualify the correct new record in hosted receiving |
| The fit-gap status predates completed receiving and the Python runtime migration | Correct the current summary while preserving historical checkpoints | Exact links to prior source qualification and rcagent receiving; current Python declaration and matrix |

The optional task field `bundleManifest` is a purpose-specific reference to
an already declared input. It is not a new task templating system. Both
artifact paths must be normalized workspace-relative paths to regular files;
missing artifacts, escaped paths, symlinks and stale content fail closed.
Task contract, input, read-context, output and dependency freshness remain
required. A successful synthetic receipt regression does not accept T03-10's
absent production artifacts.

The browser-only hosted probe calls the same helper as full preflight without
inventing provider configuration. Full T04-07 readiness still requires a real,
explicitly configured worker or provider/model. This continuation makes no
provider calls and does not qualify T04-07–09.

## Verification and receiving

Retain focused red/green logs and the current local checks under a new dated
acceptance directory in the source workspace. Verify the complete Python
suite, independent provenance tests, harness types/formatting, task catalogue
and generated pages. Use the existing hosted Chromium, build, unit and lint
workflows for the exact newly published source. Preserve all historical
failure logs and evidence inventories without rewriting their source identity.

Advance `.agents/workspaces/mermaid-conductor` only after exact-source hosted
qualification. Run the existing installed doctor and T01-01–04 chain in the
receiving checkout. The new rcagent head requires its own required checks and
hosted submodule receiving before normal protected merge. A source-59 pass
cannot serve as a pass for the new source, or for another rcagent head.

## Acceptance boundary and rollback

The target is more reliable shared tooling within the existing installed
profile. T02-09–12 and T03-09–10 still require a concrete production language,
independent semantic examples and actual before/after build artifacts.
T04-07–09 additionally require explicit worker/provider configuration. The
clinical programme retains its separate notation and clinical review gates.

If a new qualification fails, retain its evidence, repair the actual cause,
and rerun the affected gates without weakening thresholds or skipping cases.
The previously qualified source remains available at the starting Gitlink.
Rollback is a reviewed pin change with its corresponding record, preserving
both sets of evidence. No release, deployment or provider execution is included.

## Current result

The shared tooling is implemented and qualified at
[`a025d67d334c79c22b48913ea8fbdddfd414093f`](https://github.com/edithatogo/mermaid/commit/a025d67d334c79c22b48913ea8fbdddfd414093f),
tree `47aa42d99b33a59e5c69bc780a72eb08d49b1699`. The current catalogue SHA-256
is `1a9a55fa0c3d90254a617e055334f761cef85c4f7b11579462cd8c43fd583a26`.

| Gate | Observed result | Evidence |
| --- | --- | --- |
| Installed infrastructure | All 30 task contracts passed and remained fresh | [Acceptance run 52989122917](https://github.com/edithatogo/mermaid/actions/runs/52989122917) |
| Real Chromium harness | 95 tests passed; zero failures, skips or todos | [Original harness report](./mermaid-conductor-hosted-20270101/52989122917/runner-evidence/harness-tests.json) |
| Actual preflight browser | `smoke_pass` through the shared launch helper | [Original browser report](./mermaid-conductor-hosted-20270101/52989122917/runner-evidence/browser-preflight.json) |
| Python and independent Node provenance | 70 Python tests and nine Node tests passed | [Retained artifact](./mermaid-conductor-hosted-20270101/52989122917/README.md) |
| Mermaid build and built-package types | Passed | Acceptance run 52989122917 |
| Full lint, docs, schema synchronization, cycles and Docker lint | Passed | [Lint run 52989123009](https://github.com/edithatogo/mermaid/actions/runs/52989123009) |
| Upstream units, California-timezone Gantt and out-of-tree TypeScript | Passed; branch-conditioned Codecov upload skipped | [Unit run 52989122979](https://github.com/edithatogo/mermaid/actions/runs/52989122979) |
| Fresh local installation receiving | Clean workspace and nested Conductor, installed doctor and T01-01–04 passed | [Actual local receipt](./mermaid-conductor-receiving-20270101/local/receipt.json) |
| Receiving metadata regressions | The actual script now rejects both deliberately stale tree and catalogue identities | [Red/green evidence](./mermaid-conductor-receiving-20270101/regressions/README.md) |

The hosted artifact retains all **86 original members** with original-byte
hashes and reversible log envelopes. Its ZIP SHA-256 is
`803df537113cfaea88672705d3e9e542bac9bd3adeb3b6de5a74922515dfd9f0`.
Source-local regressions and independent review remain in the pinned
workspace's `conductor/acceptance/20270101/`; the older evidence directories
and inventories remain unchanged. The first local receiving-helper attempt
stopped because two checks reused a log filename. Its failure is retained;
the subsequent attempt used unique labels and freshly executed the full chain.

This increment keeps **30 of 39 installed-profile tasks qualified** within the
original **42-task plan**. It does not convert the six production tasks, three
provider tasks or three overlay-only tasks into installed acceptance. Browser
readiness alone does not complete T04-07.

The integration branch is `feat/conductor-readiness-20270101`. Its current
published head must pass the repository's required checks and the hosted
**Pinned workspace installation and T01-04** check before normal protected
receiving. The committed records establish the source qualification and local
receiving described above; the branch's actual current-head checks establish
hosted receiving. The preserved
[final PR #353 artifact](./mermaid-conductor-receiving-20270101/prior-hosted/52980008297/README.md)
remains evidence for source59 and its original rcagent revisions.
