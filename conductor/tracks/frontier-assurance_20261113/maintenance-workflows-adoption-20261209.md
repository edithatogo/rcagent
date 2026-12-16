# Bounded maintenance workflow adoption — 9 December 2026

Refs [Track 13 / #125](https://github.com/edithatogo/rcagent/issues/125),
[PR #240](https://github.com/edithatogo/rcagent/pull/240), existing task
FA-MC01, central [#192](https://github.com/edithatogo/repository-standards/issues/192),
[#285](https://github.com/edithatogo/repository-standards/pull/285),
[#286](https://github.com/edithatogo/repository-standards/pull/286) and
[#389](https://github.com/edithatogo/repository-standards/pull/389).
The owner requested adoption of the Colab and agentic self-maintenance
workflows. Apply Ponytail's reuse-first boundary. Keep the existing PR lane;
do not introduce another scheduler service, agent runtime, or central policy
implementation. Shared Track 13 plan/metadata and the active scientific PR
paths remain with their current owners; this dated record reserves only the
maintenance continuation's unique paths.

## Exact source and receiving scope

Observed central master source `32e2544bd6097713662168dd97ba19c784e5bde0`; rcagent master
`01fdbfbdea95e68ad1d5358164fdc224ac25a11f`, previous #240 head `2c5c688310cc5227e85230204efdf17797fa8bd3`.
All 22 other open PR file lists were inspected; none intersects these six
paths. The existing 2 December receipt remains byte-identical. A normal
ancestry-preserving branch synchronisation uses the old #240 head and current
master as parents; the final diff against master contains only:

| Path | Git blob |
| --- | --- |
| .github/workflows/merge-conflict-reconcile.yml | ae3624c988617428042085213833459399f9d81e |
| .github/workflows/colab-qualification-preflight.yml | 1f7d3a1b542c39c83793f4a4f1f23c259ed1f8ac |
| .github/workflows/pr-integration-plan.yml | 5e898b0252b2ab9cd770a3bb210c8cd74f6ad5d1 |
| tests/test_maintenance_workflows.py | 0fce35dfb7f1adf7b8b04a0d98c95a0d99f48860 |
| conductor/tracks/frontier-assurance_20261113/merge-conflict-detector-adoption-20261202.md | 5a270e78f141cda16364515192c2ed65d899121e |
| This adoption receipt | Bound by the receiving commit |

Earlier three-role review belongs to the original two-file head, not the
new candidate. Fresh independent review and hosted gates remain required.
No source change to the #256–259 stack, master, central repository, existing
quality/security workflows, dependency lock or protected settings is included.

## Credential-free Colab preflight

The central workflow blob `fc0b09836d0131fe118deb372e1b187e8bda1786`
is reused with only repository and branch guards adapted to rcagent/master.
It runs a manual first-attempt-only job only when the repository variable
`COLAB_PREFLIGHT_ENABLED` is exactly `true`; no PR or schedule trigger.
It verifies public Liquid fork revision
`43b8ae016f57a61779b6a6916c8625f49efa9f3c` and invokes the same three fixed
credential-free fake-boundary suites using Python 3.12, a cleared process
environment and bounded timeouts. No variable was set, dispatch made, package
installed, Google login attempted, allocation requested, or live workload run.
Egress audit is not network isolation. The existing central
[Colab contract](https://github.com/edithatogo/repository-standards/blob/32e2544bd6097713662168dd97ba19c784e5bde0/docs/optional-colab-qualification.md)
retains the live-consumer holds: exact admitted CLI/API and dependency closure,
credential scope, protected environment, independent resource/spend limit,
bounded public/synthetic payload, exact owned-runtime teardown and verified
release. No clinical or private records in remote execution.

## Deterministic-first maintenance

Keep the reviewed central P8 observer pin
`815472862ddc38564816363f1d7d98a9a83306dd` and matching checkout input.
Change only its workflow-run types from requested/completed to completed,
following central #285 (central caller blob
`163982fc9723bd5b70ecd9bc48452bbf900d5440`). Retain PR lifecycle,
master pushes, daily catch-up, manual dispatch, loop guards, read-only
permissions and no triggering-run artifacts or untrusted PR execution.
Actual wakeup savings need a receiving observation; no estimated savings
presented as measured.

Adapt the central integration-plan workflow
(`055b592a37855995789daeb528558b1ba2732053`) to checkout **only** the
immutable central source. Reuse `scripts/pr_integration_plan.py`
(blob `27a07585bd9fcea7e7665154285a973b78ffa24e`) and its tests
(blob `e8fe87cdbfae7e1fdeeffbb76e0b677860b60124`).
Trusted master push, manual dispatch and six-hour schedule; one serial
read-only job. Bound provider data at 101 observed rows and 4 MiB plus
one byte so the existing planner rejects overflow rather than silently
truncating. Only publish the validated numeric PR identifiers, exact
base/head hashes, fixed dispositions and receipt; no raw provider prose,
source code, private data, arbitrary commands or raw logs. The central
planner marks drafts, non-default-target stacks, cross-repository PRs,
explicit holds and adverse review states held; a clean observation is
only a candidate for inspection. No OIDC/attestation-write job in this
advisory consumer, and no claim of signed or acceptance-grade evidence.

The existing F03/F06 deterministic proposals and qualified fallback
lanes remain the future agentic executor. Do not copy the central
repository-specific CI-recovery script or its actions:write capability:
it allowlists central workflow IDs and exact main revisions. A generic
bounded consumer requires a reviewed central adapter. The unreceived
documentation-alignment increment central #393 and specialist model
studies are not an admitted rcagent model runtime. Residual issues may
be handed off through existing evidence/proposal contracts; no model,
token, live retry, source mutation, PR merge or automatic policy
acceptance is authorised by this candidate.

## Local execution and limits

Actual isolated Python 3.13.5, pytest 9.0.2, PyYAML 6.0.3. Original
json_shapes.py matched Git blob `28e4f7f93deb7ebbdd806e9d37c547d385f99740`.
Before changes, the three new contract tests failed (two missing
workflows and the original duplicate wakeup); after changes all three
passed. RED log SHA-256
`66d63c2370540fb0cf442d274f536033d3318f896c2417a3d90f5b31d1f83164`;
GREEN log SHA-256
`6affff3fa6ce0c6f95578cfcdc5fb8f6e18696d0b51309940bab380bda460a3e`.
All four shell blocks passed actual `bash -n`. Original central planner
and test file locally reconstructed with exact Git blob checks; all 11
original unittest cases passed. Planner test log SHA-256
`f9d70f64059b001b182a8445fdde92ea0fba5d6c49d0ed0b0a767532181ab04a`.
No live provider observation was executed. All four local workflow/test
candidate blobs match those created remotely.

Full locked checkout, pinned Ruff/typing/Actionlint/Zizmor and hosted
native Quality still required; local tools/checkout unavailable. Run the
existing repository gates without exclusions, then review exact head
and verify receiving-master ordinary checks and actual advisory observer
and planner runs. Colab dispatch is separate and opt-in. Offline security
still depends on central [#180](https://github.com/edithatogo/repository-standards/issues/180#issuecomment-7523324469);
keep its existing runner and residual-risk gates. Do not infer activation,
clinical applicability, model qualification, source/issue writes or
operational acceptance from these local tests. Roll back by reverting
only this bounded maintenance increment; retain historical receipts.

## 2026-12-16 observer wakeup correction

This FA-MC01 continuation changes only the conflict observer caller, its
existing contract test and this receipt. It follows the central caller's
completed-native-CI pattern. The observer now subscribes explicitly to
`Quality` and `Pull request integration plan`; it no longer subscribes to
every workflow or directly to `pull_request_target`. Both names match
the current native workflow definitions. Master pushes, daily catch-up
and manual dispatch remain available. PR metadata-only changes without
a subsequent native run are picked up by catch-up or manual observation.

Keep the existing immutable central revision and matching input,
read-only permissions, serial concurrency and observer loop guard. This
change reduces redundant observer wakeups; receiving run volume and
useful outcomes still need measurement after integration. It does not
qualify an agent runtime or repair the unavailable offline runner.

The existing contract test now rejects direct PR triggers, wildcard,
empty, duplicate, unknown and observer-self subscriptions. It also
requires the native Quality wakeup. Directly invoking all three existing
test functions with their normal Python assertions failed on the old
caller and passed on the new caller. This ran on CPython 3.12.16 and
3.13.5; the latter used PyYAML 6.0.2. The local environment has no pytest,
so this was a focused assertion run, not the locked pytest/full-validation
suite. RED log SHA-256
`5cc31c188c476783f21f351518259b129f11cfc0e69e929e92cc1070c0e74cee`;
GREEN log SHA-256
`2405a947b605c3860fc4ed0567659d47ea9f8ac885ac64a53818c55af80f2299`.

Existing open PRs were checked for path overlap before editing; none
owned these three paths. Required native checks, current-head review
and receiving-master observation remain integration gates. No hosted
success, runner restoration or completed autonomous repair is claimed
by this local receipt.
