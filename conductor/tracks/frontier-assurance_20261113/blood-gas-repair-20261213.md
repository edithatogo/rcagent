# Blood-gas review and integration repair — 13 December 2026

## Scope and source identity

The continuation repairs current [PR #233](https://github.com/edithatogo/rcagent/pull/233)
after its 6 December source changes and reconciles it with master
`04e4238af2fc7028cd081f28d506cd769b5dec94`. The starting head was
`cf24a9e8dfd9e1512f61c8a9825021ac3015e165`; that history is preserved.

The reviewed repair is local commit `34ec8f0c646499c26ccff8b78fd1b5f154cfc50e`
and remote commit `be63f98439cb52c01773f0801ae44ccb9c4c91ca`. Both have tree
`0b662ab4990d405e7869ff29f2677687b0c6fc3d` and retain the starting head and
current master as ordered merge parents. The GitHub connector recreated the
commit because the local GitHub CLI has no push credential; tree equality was
verified before publishing. This receiving record is a separate documentation
change. Its current hosted result belongs to the PR's exact-head receiving
section, rather than being inferred from an earlier successful run.

The [machine-readable record](./blood-gas-repair-20261213.json) accompanies this
note. The [2 December receipt](./blood-gas-hosted-20261202.md) remains historical;
its results do not qualify the 6 December head or this repaired head.

## Failures and repairs

[Quality run 47625651158](https://github.com/edithatogo/rcagent/actions/runs/47625651158)
failed before pytest because `tools/coverage_inputs.py` and
`tools/full_validation.py` lacked final newlines. Separately,
[conformance run 47625651223](https://github.com/edithatogo/rcagent/actions/runs/47625651223)
reported 4,727 passed, 18 skipped and one failed: coverage admission wrongly
accepted `adapters/other_adapter`. These executions checked GitHub merge
`39d8c269a0b58d7e8247a8e871fc0989ddc07ad6` for the starting head.

The repaired integration restores both final newlines and explicitly lists
`blood_gas_evidence`, `cxr_evidence` and `obs_chart_evidence` in packaging,
coverage, lint, typing, security and dead-code scopes. It retains all current
master extras and pins. Regenerating the lock adds only the blood-gas extra's
references to existing Pillow and jsonschema dependencies; it changes no
dependency versions or resolution markers. The negative cases reject unrelated,
similarly named and nested adapter directories, and a missing source file still
fails even when its directory is admitted. Windows path separators remain
supported. All four coverage databases and the 90% floor remain required.

Commit `b47a9ead17a94fa2e2b818fc7da9a5509aeb391b` introduced cached schema loading
after the earlier review. Its shared schema root was then mutated to select
`$ref` for each validation call. An interleaved call could therefore switch a
validator to the wrong definition. The new regression deliberately interleaves
Context validation after selection of PhysiologicalConsistencyCheck and before
its validator construction. It failed on the original implementation. Copying
the cached schema root per call fixes the race while keeping definitions cached
and read-only. The regression also retains rejection of the wrong object type.

The previous subprocess cleanup repair is retained. A new regression kills a
real child process, injects the process-exit race at `kill()` return, and verifies
that the original timeout error survives. Existing timeout, output-size and
nonzero-exit tests remain enabled.

## Original review-thread disposition

| Review comment | Disposition and evidence |
| --- | --- |
| [Schema caching](https://github.com/edithatogo/rcagent/pull/233#discussion_r4761982485) | Caching is retained; the newly discovered shared-root race is repaired and covered by a before/after regression. |
| [Process cleanup](https://github.com/edithatogo/rcagent/pull/233#discussion_r4761982492) | Existing exception handling is retained and its process-exit race is covered by a real-child regression. |
| [Delta-ratio denominator](https://github.com/edithatogo/rcagent/pull/233#discussion_r4761982462) | No formula change is warranted. A reference greater than the upper bicarbonate bound also exceeds its value, so the denominator is positive. A reference equal to the value cannot pass the guard. Below/equal/above upper-bound probes confirm the boundary. The comment's HH interval objection retracts itself. |
| [Delta after failed checks](https://github.com/edithatogo/rcagent/pull/233#discussion_r4761982503) | No ordering change is warranted. Delta calculation directly requires consistent HH and usable AG results before producing derived values. Existing pH/K corruption regressions require empty derived values. |
| [Coordinate metadata](https://github.com/edithatogo/rcagent/pull/233#discussion_r4761982500) | The comment retracts its objection: deterministic receipt replay compares the reconstructed metadata and rejects tampering. |

## Observed local validation

The tested working tree was recorded in the source commit above. Runtime:
Python 3.15.2 and uv 0.13.13, with locked validation, lint, test, assurance and
blood-gas extras.

| Check | Result |
| --- | --- |
| `uv run python -m tools.validate_repository` | Passed |
| Adapter, imaging, CLI and three shared-gate test files | 239 passed |
| Schema interleaving regression before repair | Failed as expected |
| Schema interleaving regression after repair | Passed |
| `uv run python -m tools.full_validation` | Exit 1: 5,073 passed, 52 failed, 12 skipped; 94.40% coverage with branches enabled |
| Gates preceding the full pytest run | Ruff, formatting, ty, strict basedpyright, zero-debt baseline, Bandit, Vulture, mutation configuration, repository governance and seven deterministic benchmarks passed |
| Built wheel | Exactly the three declared adapter packages; blood-gas JSON schema retained |
| Installed-wheel receipt replay outside the checkout | Passed; no values admitted |

The 52 failures are socket/session tests in `test_prospective_primary_session`,
`test_prospective_server_session`, `test_prospective_study_controller` and
`test_unix_http_capture`. This environment rejects local socket creation with
`PermissionError: [Errno 1] Operation not permitted`, causing transport/session
failures. This is a failed local full gate, not a pass. No tests, gates, baseline
rules or coverage thresholds were disabled. The full log hash is retained in
the JSON record. Hosted runners must supply actual execution evidence.

Earlier repair attempts also caught and corrected one stale error-message
assertion and a partially unknown generic subprocess type in the new test.
The final focused run and strict typing result above include those corrections.

Three bounded agent reviews found no remaining issue in their respective
schema/process, integration and mathematical scopes. The integration review
compared 117 selected existing adapter, test, workflow and portable-skill files
with master and found them unchanged. The mathematical reviewer executed 17
existing regression-function invocations and three adjacent-float probes. Those
direct assertions are distinct from pytest and from clinical validation.

## Offline security remains unexecuted

The latest observed starting-head jobs are now **cancelled without execution**,
superseding the 2 December queued observation:

- PR [run 47625651684 / job 146006403671](https://github.com/edithatogo/rcagent/actions/runs/47625651684/job/146006403671).
- Push [run 47625647387 / job 146006391110](https://github.com/edithatogo/rcagent/actions/runs/47625647387/job/146006391110).

Both observations have runner ID zero, no steps and no artifacts. The cause of
cancellation was not established. The current caller still pins reusable
workflow `36362fa872e4ce747266a6e795fcefa3dd343f67`, selecting policy
`f332dbd32c0e404a3d402346b6139ab8aca47213`. Its `enforce_ai: false` input does
not bypass allocation of the isolated runner or its image preflight.

[Repository-standards #180](https://github.com/edithatogo/repository-standards/issues/180)
remains the existing infrastructure dependency. Its image/runner/consumer
qualification is still open. The newer inspected hosted routes are explicitly
restricted to Dapane or Aegis; they do not establish an authorised rcagent
fallback. No connected dedicated host was available in this session. No runner,
credential, workflow, permission or gate was changed.

The inspected active master [ruleset 21834601](https://github.com/edithatogo/rcagent/rules/21834601)
requires dependency-review and the three platform validation contexts; it does
not list Offline AI. Classic branch protection returned HTTP 403 to the
integration, so complete GitHub-enforced requiredness remains unverified. An
unexecuted security check is not evidence of a successful scan, regardless of
requiredness.

## Receiving boundary

The PR records later hosted checks against their actual head and merge/tree
identities. Existing receiving ownership is retained; this record does not
authorise an automatic merge. CTG #230 and spirometry #231 remain separate
lanes. Their future shared-file reconciliation must preserve all admitted
adapter scopes; this repair incorporates only already merged CXR and
observation-chart work.

Numeric observations remain review candidates, `timeline.admitted_values` is
empty, and clock disagreement never proves clock skew. The implementation does
not acquire clinical qualification, broad vendor-layout qualification, full D3
recipient admission or Checkpoint B acceptance from these engineering checks.

## Authorised receiving update — 13 December 2026

The user subsequently instructed completion and merge. That instruction
supersedes the earlier draft-only receiving hold above. The bounded synthetic
software implementation and engineering validation are complete; actual merge
and postmerge observations belong to the [PR #233 receiving record](https://github.com/edithatogo/rcagent/pull/233).
This update does not predeclare a merge that has not yet occurred.

[Quality run 49038385825](https://github.com/edithatogo/rcagent/actions/runs/49038385825)
passed all nine jobs at source head `35059d36024224cf5689f8354df1b55491c24054`.
Its actual checkout was `da45853797892930654ced7832e517f819c8b0d6`, combining that
head with master `a9a322a0938d5f2f84b132163681f1fb37efecaa`; tested tree
`6e703b46043e79e4bbc836e98e6f949b6a47e135`.

| Environment | Observed tests | Coverage with branches enabled |
| --- | --- | --- |
| Linux, Python 3.15.2 | 5,152 passed, 1 skipped | 95.12%; 90% floor passed |
| Linux, Python 3.11 | 5,152 passed, 1 skipped | 95.12%; 90% floor passed |
| macOS | 5,135 passed, 18 skipped | 94.55%; 90% floor passed |
| Windows | 4,870 passed, 283 skipped | Existing combined-floor deferral retained |
| Combined matrix | All four databases validated | 95% rounded report; 90% floor passed |

Mutation killed 24/24 with no excluded verdicts and 16 baseline tests passed.
Profiling completed 300 synthetic round trips. Codecov patch coverage passed at
94.89% against 90%. [Conformance](https://github.com/edithatogo/rcagent/actions/runs/49038385772)
and the dependency, privacy, synthetic-properties, Mermaid, OpenGrep and CodeQL
checks passed. All five original review threads are resolved. The machine-readable
record preserves run and artifact identities, including combined artifact
`16643509380` and its reported archive digest.

A fresh inspection of ruleset `21834601` found the strict up-to-date requirement
enabled. Required contexts are `dependency-review`, `validate (ubuntu-latest)`,
`validate (macos-latest)` and `validate (windows-latest)`. Branch metadata reports
classic status enforcement off with an empty context list; the full classic
protection endpoint remains inaccessible. Offline AI is absent from the observed
required set. Its pending jobs are unexecuted, not failed scans or completed
scans; infrastructure qualification remains with repository-standards #180.

The branch is updated to include the current master for ordinary protected
merge eligibility. Before these receiving-document edits, that update produces
exactly the previously tested tree `6e703b46043e79e4bbc836e98e6f949b6a47e135`.
The receiving changes add no adapter behavior, dependency, workflow or gate
modification. Fresh required checks on the updated head and normal merge
enforcement remain applicable. The earlier local socket failures and all
clinical/model qualification boundaries remain separate observations.

Master advanced again during receiving: spirometry PR #231 merged as
`c5aa918912353a476fd2daf427d228a2004a2940`. The final branch update includes that
revision and reconciles its shared files additively. All four adapter subtrees
are explicitly packaged, measured and checked. The spirometry extra, test
PDFium dependency, native-document regressions and its own implementation and
receipts are retained. The lock diff from this new master adds only blood-gas
metadata, with no dependency-version changes. Fresh final-head validation is
required; the earlier nine-job success is not relabelled as a result for this
subsequent integration.

This integration exposed a blood-gas test import that relied on the former
non-package test layout. Master now supplies test-package initializers. The
unqualified fixture import failed both ty and pytest collection; it is now
qualified through `tests.test_blood_gas_evidence`. The focused blood-gas,
spirometry, shared-gate and native-document selection passes 638 tests. The
rebuilt wheel contains exactly the four declared adapter packages and retains
the blood-gas schema. At published integration head
`9774631cdc43885df64915faf608d35beac54022`, independent review found 141 selected
master files unchanged and the blood-gas runtime byte-identical to validated
head `35059d36024224cf5689f8354df1b55491c24054`.

The final local full gate after spirometry integration reports 5,448 passed,
52 failed and 11 skipped, with 94.43% coverage with branches enabled. All
52 failures remain in the four socket/session modules listed above; this is
still a failed local execution. Every preceding quality gate passed. The JSON
retains the final log hash separately from the earlier local attempt.

## Generic timestamp role review repair

A subsequent [review finding](https://github.com/edithatogo/rcagent/pull/233#discussion_r4901240757)
identified a parser defect: the generic `Timestamp:` label retained its colon
in the parsed role. That falsely withheld otherwise eligible candidate time
binding. Eight positive regression cases reproduced six failures and two
existing passes before the repair. The parser now selects the first word of
the validated header before its colon, preserving the original timestamp
characters and the existing clock guards.

All 154 blood-gas tests pass after the repair, including 14 additional cases.
They cover label spacing and case under declared analysis and collection
roles, receipt replay, unknown and uncalibrated clocks, ineligible event roles,
and explicit printed-role conflicts. Admitted values remain empty and source
review remains required. Schema shape is unchanged. Independent diff review
found no required correction. All non-pytest full-validation checks passed
before the next master integration; the machine-readable record retains the
log hash.

Master then advanced through document-timeline PR #265 as
`5759167dfb2c7c2e01ffce479dd17872debe2965`. The branch includes that revision.
Read-only integration review verified that all 67 incoming paths match master
and that the merge changes no blood-gas runtime, dependency or quality-gate
file. The combined blood-gas and new document-workflow selection passes all
325 tests. All non-pytest full-validation checks also pass after this integration,
with their separate log hash retained in the machine-readable receipt. The
timestamp repair itself changes adapter behaviour, so earlier hosted results
are predecessor evidence. Fresh final-head checks and actual merge observations
remain in the PR receiving record.
