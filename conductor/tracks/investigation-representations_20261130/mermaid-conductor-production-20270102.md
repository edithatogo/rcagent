# Mermaid Conductor production qualification and receiving — 2 January 2027

## Observed Carepath receiving closeout — 2 January 2027

[rcagent PR #383](https://github.com/edithatogo/rcagent/pull/383) was normally
squash-merged at **05:47:05 UTC** as
`fba5fb4e60b7c90e3e8930f888af702acb4606a8`. Its tree
`5a770708326744bfa4066c8f48e97899a0c74ba6` exactly matches qualified head
`af9f5a596a7eb2241ae95be00aba543762f11d0e` and actual hosted checkout
`82a8b7665c67b22c4d9d0d11a666d677efd75514`. The sole squash parent is
`5acd825ce8f3bd702ac6377c339f01e5023e13fd`. The completed receiving branch
was absent after merge; automatic deletion was enabled. The workspace pin is
`33247f05f47633f23fcce7fa0c489fc497085911`. Pedigree, clinical and investigation
implementation bytes, workflows and acceptance thresholds remain unchanged.

All **24 applicable checks succeeded**, with two existing guarded skips.
The [Quality run](https://github.com/edithatogo/rcagent/actions/runs/53253662516)
passed all four platform suites, the unchanged 90% combined coverage floor
(**95.38741848868432%**), 24/24 real mutation kills and actual CPU/memory
measurement. [Pinned receiving](https://github.com/edithatogo/rcagent/actions/runs/53253662502)
passed T01-01–04 through nine sequential commands. The
[extension run](https://github.com/edithatogo/rcagent/actions/runs/53253662458)
passed 477 pedigree and 693 investigation Node cases, plus 183 pedigree and
519 investigation Chromium cases with no skipped, flaky or unexpected outcomes.
Security, privacy and dependency workflows passed; Qodana retains its advisory
scope. Existing platform warnings and failed local attempts remain recorded.

The [compact receiving record](./mermaid-conductor-receiving-20270102.json)
binds exact run/artifact identities, independent verification, branch pruning
and the [previous workspace metadata](./mermaid-conductor-receiving-20270102/history/workspace-before-closeout.json).
The pending receiving statements later in this document describe historical
preparation checkpoints; this observed closeout supersedes their receiving
state without changing their original execution results.

## Current standards-based production request — 2 January 2027

The existing `usecase-beta` UML subset in
[Mermaid PR #7](https://github.com/edithatogo/mermaid/pull/7) remains **in progress**.
Isolated source `cd257fdd7440ca86484ccd8a1bacdfb578d943fd` corrects the T01-06
workflow preparation to execute its unchanged canonical context request.
[Native run 53254146028](https://github.com/edithatogo/mermaid/actions/runs/53254146028)
contains fresh passing T01-06 and T02-09–12 receipts. Its full result remains
**failed: 34/36 tasks passed**. T03-09 lacks its declared diagram test and
changeset outputs; T03-10 is blocked by T03-09 and its missing/invalid bundle
manifest. The receipt records those exact diagnostics and the failed artifact.

A separate actual prerequisite chain on the same isolated source passes
T01-01–04, T04-01–02 and T04-07: 15 canonical commands, 50 current bindings
and real Chrome for Testing 159.0.8154.6 smoke execution. The existing
`python3 scripts/conductor-agent-worker.py` worker is configured in deferred
mode; preflight invokes no synthesis worker. This is **readiness only**, with
no T04-08 invocation or provider response inferred.

The [scoped checkpoint](./mermaid-conductor-receiving-20270102.json) identifies
source identities, task receipts and their limits. Integrate the context repair
through the active Usecase owner, refresh changed input bindings and complete
T03-09–10 and T04-08–09 with actual production/provider/archive evidence.
Neither the isolated repair nor its task passes are received into rcagent's
workspace pin by this closeout. Historical Carepath and pedigree acceptance
does not transfer to the current standards-based request. Earlier failed and
successful receipts retain their original source identities.

## Historical Carepath checkpoint and exact identities

All **39 installed Conductor tasks** passed actual native GitHub Actions
[53237700558](https://github.com/edithatogo/mermaid/actions/runs/53237700558)
at `7357825e557dcfb0445a6efb1bbdde52b21d5253`. The run executed 114 commands and recorded 3,222 file
bindings. It preserves the original 30 infrastructure tasks and completes all
nine production/provider tasks for that Carepath checkpoint. T04-10–12 remain overlay-only rows
in the unchanged 42-task programme.

Mermaid [PR #6](https://github.com/edithatogo/mermaid/pull/6) merged on
2 January 2027 at 03:07:03 UTC as `33247f05f47633f23fcce7fa0c489fc497085911`. Its tree is
`6ac1a547a00f4aaf12c661c28f4b67f6f8c109eb`, exactly the qualified source tree. The ordered parents preserve
the received base and qualified source; 23 history anchors, including the
native context, grammar, layout, quality and archive commits, were verified.
The [independent source receiving receipt](./mermaid-conductor-production-20270102/source-receiving/independent-verification.json)
checks the actual Git objects and live PR/API identities. Mermaid's source
branch was unprotected. rcagent receiving independently retains its strict
required checks, no bypass and squash-only policy.

The rcagent receiving candidate incorporates master `4531d71676ba3725297b7332cdabbc31e09f7857`, preserving PRs #376–381, including the received pedigree 0.3.2 follow-through.
The received workspace catalogue SHA-256 is `b33fb4cb13931e56b633deae0265f0e4c8a877b15ad8cd3b76d3d9676bd8991b`; nested Conductor
remains `6e8f9a860bcdd6a2c423473c12e745200688c633` at its canonical remote.
Fresh local receiving passed on rcagent `97aad11eb3afa12f4b0fab4246acfbdda7577f52`: the exact pin, tree, catalogue and nested remote matched; installed doctor and sequential T01-01–04 passed. The [original local receipt](./mermaid-conductor-production-20270102/local/installation.json) and [raw command receipt](./mermaid-conductor-production-20270102/local/installed-command.json) retain the actual execution identities. Repository/full validation, hosted rcagent qualification and protected merge remain pending.

## Task acceptance and diagram scope

| Task | Contract | Accepted evidence |
| --- | --- | --- |
| T02-09 | Real diagram tokens and lexer | Passed in native run 53237700558 |
| T02-10 | Real diagram CST parser and visitor | Passed in native run 53237700558 |
| T02-11 | Production DB and parser helper binding | Passed in native run 53237700558 |
| T02-12 | Qualify real diagram grammar and DB | Passed in native run 53237700558 |
| T03-09 | Real carepath renderer and registration | Passed in native run 53237700558 |
| T03-10 | Real baseline/candidate build and browser qualification | Passed in native run 53237700558 |
| T04-07 | Verify provider and browser preflight | Passed in native run 53237700558 |
| T04-08 | Run provider-backed sequential synthesis | Passed in native run 53237700558 |
| T04-09 | Archive and publish acceptance evidence | Passed in native run 53237700558 |

The implementation uses Carepath, a project-defined pathway grammar with
SVG and Graphics-ARIA rendering, schema-bound validation and real Chromium
qualification. It does not claim a separate clinical notation standard or
pedigree compliance. The existing pedigree and clinical implementations in
rcagent remain unchanged, including PR #380's contract completion and the
received PR #381 pedigree 0.3.2 follow-through. Independent Mermaid Usecase
PR #7 remains separate work.

The [original native acceptance](./mermaid-conductor-production-20270102/final-replay/task-acceptance.json)
identifies each accepted task and its actual source. The [independent panel](./mermaid-conductor-production-20270102/final-replay/independent-panel.json)
and [native verification](./mermaid-conductor-production-20270102/final-replay/independent-native-verification.json)
bind all 39 fresh receipts, 114 command invocations, 3,222 file bindings and
56 byte-preserved prior provider files. Dependency/generated-input captured
hashes remain distinguished from independently available raw bytes.

## Provider execution, sequential gates and retained failures

Actual provider-backed quality5 synthesis ran in
[53233919341](https://github.com/edithatogo/mermaid/actions/runs/53233919341)
through the authorised existing conversation provider `/root/quality5_provider`,
using the original five-attempt quality budget. Its checkpoint is
`11c7e48ecb8a6888e2685cc33a0e6db92f089cb7`. The immutable model revision
was unavailable and is recorded as null. The actual provider envelope is
`a2690c3e211e270f3315b4320745fdff75b9bf26d0987c6b380dc6a961bf28fa`;
the archived transport proposal is
`25a21d8db2b10f748b7653de15ebbcf0dfaed2b572ccf2dd8c2bd599ea743231`;
its canonical semantic proposal is
`826e5b3258e5f0271af68e6c5d32c35207322d3f23b1100d2abe4c2fb39c70a9`.

The [ten ordered controller gate reports](./mermaid-conductor-production-20270102/quality5/controller-gate-report.json)
retain the actual synthesis outcome. The final record replay invoked neither
the provider nor the controller; it independently reran the 39 task contracts,
including the separate six-gate T04-08 sequence. Source history and durable
evidence packages retain failed attempts, quality4 acceptance, the formatter
failure and its test-first repair, and successful quality5/final receipts.
No acceptance threshold was relaxed.

The [previous complete integration record](./mermaid-conductor-production-20270102/history/previous-integration-record.json)
and [previous workspace metadata](./mermaid-conductor-production-20270102/history/previous-metadata-workspace.json)
retain the original authorisation, historical `model_execution: false` and
provider/production flags. The original 37 PR #359 history files remain exact.
Current provider execution is recorded separately in the machine evidence.

## Measured grammar, browser and bundle gates

| Native observation | Run | Maximum parse time | Corpus and limit |
| --- | --- | ---: | --- |
| T02-12 production qualification | 53233919341 | 7.142048 ms | 1,000 valid + 1,000 mutations; exclusive 15 ms |
| Controller quality5 | 53233919341 | 7.859523 ms | 1,000 valid + 1,000 mutations; exclusive 15 ms |
| T04-08 six-gate replay | 53233919341 | 6.508777 ms | 1,000 valid + 1,000 mutations; exclusive 15 ms |
| Fresh final T02-12 qualification | 53237700558 | 7.811761 ms | 1,000 valid + 1,000 mutations; exclusive 15 ms |
| Fresh final T04-08 six-gate replay | 53237700558 | 7.578507 ms | 1,000 valid + 1,000 mutations; exclusive 15 ms |

The separate reports retain their seeds, timestamps, parser identity, raw
hashes and finite-corpus scope. The final replay's controller measurements
are preserved earlier quality5 evidence, not a new controller run.

Each recorded Chromium matrix uses Chromium 159.0.8154.6 and 64 cells,
checks exact labels, and reports 14 rendered security cases plus two
configuration checks. The recorded matrices have zero axe violations and
minimum computed contrast 10.177451. Axe color contrast remains incomplete;
the separate computed-contrast gate supplies the reported measurement.
Geometry, grammar and security checks are finite rather than universal
guarantees. Isolation schedules execute inside one V8 isolate, with
synchronous calls serial rather than parallel CPU execution. The task runs
retain 42 intentional filtered-skip invocations.

The independently reconstructed eager bundle closure is 755,325 bytes,
**+498 bytes** against the original programme baseline and **+251 bytes**
against the controller baseline, both below the unchanged exclusive
500-byte limit. Carepath remains lazy-loaded. The [bounded bundle summary](./mermaid-conductor-production-20270102/final-replay/bundle-review-summary.json)
binds the complete 9,056,104-byte independent report by SHA-256
`808770da018cac812542d891fa6542cef5767f87facea39b6eeac84b11c7d6ef`.
Actual ordinary source CI, including all eight E2E shards, passed before
source merge; its original job receipts remain in the evidence directory.

## Receiving requirements and evidence retention

Fresh local receiving verified the exact Gitlink, tree, catalogue and
nested remote, then passed installed doctor and T01-01→02→03→04. Existing
repository/full validation uses Python 3.14.11 and uv 0.13.8, keeping the
90% coverage floor with branch measurement enabled, Hypothesis deadlines
and all other thresholds.
Local receipt state is tracked in
[machine qualification](./mermaid-conductor-production-20270102/source-qualification.json).
The exact hosted installation workflow remains unchanged.

Fresh rcagent hosted receiving must pass `dependency-review`,
`validate (ubuntu-latest)`, `validate (macos-latest)` and
`validate (windows-latest)` against the actual strict current PR head/base,
plus **Pinned workspace installation and T01-04**. Historical passes do not
transfer to this receiving head. The hosted receiving/merge fields are
pending until actual observation; no future merge is claimed in these records.

The [evidence index](./mermaid-conductor-production-20270102/evidence-index.json)
binds retained original ZIPs and independent reviews to persistent Library
identities. Final replay original artifact 18441188091 contains 389 members
and 5,263,612 bytes; SHA-256
`b37f10d10991174d3161c38cca67243c831d1c99cc4e87543e20e7d909d3ba87`.
The full replay evidence package is
`libfile_fde3_f-6c75854ce7908191aba8bdef41ce55f2_605af75a60648191a02355f2b028b722`,
SHA-256 `dadd62712efe0f8c32bc866f3e4e63ba5e8287654c8c112399bb58bdf4d3b400`.
The source-merge receipt, complete native evidence and original failed
attempt packages remain separately attributable. Track18 stays in progress.

The received source history also has a verified bounded Git bundle, `mermaid-conductor-received-20270102.bundle`, with sole prerequisite `a025d67d334c79c22b48913ea8fbdddfd414093f`. Its 3,073,528 bytes have SHA-256 `4b97ad3e43fe9d4005ebf8388394139e8b2b993851f0d5acabd14e23810d2d79`; the evidence index retains its persistent Library identity.

## Retained local validation attempts

The first full command at `d31bdf61024b7165e21c4092069a8d9d92d0c8a4` passed lint, formatting, both type checkers, the zero-debt typing baseline, security, Vulture, gremlin scan, governance and the regression benchmark. Pytest collected 9,097 tests and reported two AcciMap failure markers and one clock-review failure marker. The owned run was interrupted with exit 130 at 41% for diagnosis; the executor closed it before detailed failure traces or coverage were emitted. It is an incomplete, unqualified attempt.

The exact three properties were mapped from collection and rerun twice with unchanged coverage and Hypothesis settings. All three passed both alone and after full 9,097-test collection. The unchanged global 90% coverage floor correctly rejected those partial runs at 3.62% and 21.17%. These diagnostics establish no full-suite pass or causal explanation, and no Python implementation, test or threshold change was made. The [retained attempt package](./mermaid-conductor-production-20270102/local-validation/durable-package.json) binds the raw logs, collection mapping, coverage files and prior Hypothesis data. Complete full validation on the reconciled frozen candidate remains pending; hosted qualification and protected receiving remain pending independently.
