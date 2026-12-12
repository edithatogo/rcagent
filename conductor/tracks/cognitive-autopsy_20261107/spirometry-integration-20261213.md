# Spirometry integration continuation — 13 December 2026

## Scope and authority

This is a pre-publication integration receipt for the owner's instruction to
complete the remaining work on [PR #231](https://github.com/edithatogo/rcagent/pull/231):
resolve current conflicts, validate the combined branch, use the ordinary
protected merge path and verify the receiving branch. The owner's existing
squash auto-merge setting was observed and retained. No new workflow route,
runner label, protection exception or security waiver is authorised or applied.

The adapter remains version `0.1.2`, synthetic and template-driven. Its ADR was
published before implementation. Test technical validity, automated reference
patterns and clinician interpretation remain separate. This continuation does
not qualify a model, patient-data workflow, clinical interpretation or the
parent Track 12 study.

## Exact integration inputs

| Input | Identity |
|---|---|
| Published spirometry parent | `a984afc00d8d05ee30468b4108b08d605ce40bde` |
| Receiving master, verified from its branch ref | `a9a322a0938d5f2f84b132163681f1fb37efecaa` |
| Receiving tree | `ce1d4e63fb41d4be7deeac86439872d072aa23ab` |
| Historical spirometry source/test manifest, 21 files | `605dd52dc3014c94a9360c9b15aeed21c94680f8751156037e3681b401da1137` |
| Native production/frozen-input manifest, nine files | `d68e86580fd9063b07f6e92eb8df8daf1afc9ede0b97331774f44cfd9b3d7483` |

The PR API still reported base `bcb0771` during initial inspection; the direct
master ref and fetched Git history agreed on `a9a322a`. The latter includes the
CXR adapter, timeline/process QA work, selector regressions and metamorphic
boundaries that caused the current conflicts. Earlier successful CI runs do not
validate this new combination.

## Resolution and independent review

Eleven conflicted paths were reconciled. Packaging includes `tools` and the
three evidence adapters, without packaging unrelated client adapters. The CXR,
observation-chart and spirometry extras and their pinned dependencies all remain.
All 51 external lock records equal the union of the two parents; the base runtime
dependency list remains empty.

Ruff, formatting, ty, strict basedpyright, Bandit, Vulture and coverage retain all
three adapter scopes. The validation driver runs each intended gate once. The
coverage input validator still requires exactly four nonempty branch databases,
and the coverage floor remains 90%. Both adapter families' positive and negative
path cases survive; the rejection fixtures create foreign, traversal and suffix
paths so a missing file cannot mask an incorrect scope check. No typing allowance,
ignore, test skip, coverage exclusion or security exception was added.

Independent source review found no integration defect. At the frozen resolution
snapshot, all 30 spirometry-only files and 38 receiving-only files matched their
owning parent, while 80 protected skill, native-study, governance and workflow
files matched receiving master. Subsequent changes only update the current
Conductor handoff and this receipt; historical delivery and failure receipts are
unchanged. Independent manifest verification also confirmed all 21 spirometry
source/test entries and all nine native production/archive entries.

## Validation

The locked Python 3.15.2 environment resolves 52 packages. Repository validation
passes. All eleven pre-pytest gates in `tools.full_validation` pass, including
zero-error typing, the unchanged zero-debt/security checks and all seven
regression benchmark cases. The full command returns exit 1: **5,301 tests pass,
52 fail and 11 retain their existing skips**; branch-enabled coverage is
**94.40%**, above the unchanged 90% floor. All 52 failures are in four existing
socket-dependent modules that are byte-identical to both parents.

| Integrated test group | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Spirometry | 349 | 0 | 0 |
| CXR | 272 | 0 | 0 |
| Native PDF | 44 | 0 | 0 |
| Validation, coverage and security contracts | 98 | 0 | 0 |

Validation results and exact log identities are recorded in the accompanying
[structured receipt](./spirometry-integration-20261213.json). Local full-suite
acceptance is distinct from the exact-head hosted matrix. A Unix-domain socket
probe in this workspace raises `PermissionError: [Errno 1] Operation not permitted`;
no tests or controls are weakened to accommodate that restriction.

The [PR checks](https://github.com/edithatogo/rcagent/pull/231/checks) and PR merge
metadata establish the published head's result. After normal integration, the
receiving commit's `push` workflows establish post-merge acceptance. This source
receipt intentionally does not predict those future commit IDs or claim their
checks have passed before execution.

## Remaining offline-security dependency

[repository-standards #180](https://github.com/edithatogo/repository-standards/issues/180)
remains the existing owner of generic isolated-runner qualification and exact
consumer execution. Its 12 December reconciliation leaves those gates open; the
[image handoff](https://github.com/edithatogo/repository-standards/issues/180#issuecomment-7523324469)
does not qualify image export, release or runner registration.

The unchanged caller is pinned to reusable workflow `36362fa872e4ce747266a6e795fcefa3dd343f67`.
It selects `self-hosted / linux / x64 / ai-security-offline` regardless of
`enforce_ai: false`. Before this publication, both source-head offline jobs were
queued with no assigned runner. No connected host was available in this session.
A queued job is unexecuted and is never counted as a pass. Current protection
requiredness is not inferred from the historical CXR receipt; the ordinary
protected merge path must enforce the repository's current requirements.

Source integration does not close this infrastructure dependency. It also does
not admit real patient input, bundle GLI tables or SpiroLLM weights, qualify
arbitrary vendor layouts, or change the portable Markdown skill.
