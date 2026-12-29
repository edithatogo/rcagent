# Diagram receiving continuation — 29 December 2026

Later dated continuation: [completed merges and the A2 comparison checkpoint](./receiving-followthrough-20261229.md).
The observations below retain their original time and source context.

PR/check snapshot observed at **11:56 AEST on 29 December 2026** (01:56 UTC).
Later publication events are individually timed below. The
[machine-readable receipt](./receiving-20261229.json) records exact identities,
observed check states and the input-receipt hashes.

The 28 December JSON source inventory remains byte-for-byte unchanged. The
[earlier submission ledger](./upstream-submissions-20261228.md) and
[improvement assessment](./diagram-improvements-20261228.md) retain their original
historical content, with dated navigation links added. Stored prior-file hashes
identify their `8433f12` versions before those additions. The source inventory
stays pinned to its original revision; current receiving state is recorded here.

## Current disposition

| Contribution | Current recorded result | Remaining boundary |
| --- | --- | --- |
| [rcagent #333](https://github.com/edithatogo/rcagent/pull/333) | Merged with the Causal Loop layout repair and 519 passing hosted browser cases | Specific synthetic cases and CSS presentations; broader legibility and operational qualification are separate |
| [rcagent #336](https://github.com/edithatogo/rcagent/pull/336) | Reconciled onto current master, published at `089ee618`, clean and mergeable; three original correction files; new receiving browser passed 519 cases | All 21 applicable checks passed; two scoped out; ready for review and unmerged |
| [rcagent #337](https://github.com/edithatogo/rcagent/pull/337) | Prior head `8433f12` has 21 successful and two scoped-out checks | This next receipt update requires its own checks |
| [rcagent #340](https://github.com/edithatogo/rcagent/pull/340) | Barrier-assurance companion submitted at `d0c7792`; 33 focused cases and three-role source review passed | Draft pending fresh hosted receiving; synthetic source-formatting scope |
| [Mermaid #9577](https://github.com/mermaid-js/mermaid/pull/9577) | Ready for review at unchanged `78ec258`; actual Argos addition inspected and explained | Argos approval, current human-vetting label, maintainer scope/attribution and unconfirmed nightly images remain open |
| [Mermaid #9576](https://github.com/mermaid-js/mermaid/pull/9576), [Domain Storytelling author #2](https://github.com/bsydow/mermaid/pull/2), [BPMN author #3](https://github.com/filipsajdak/mermaid/pull/3) | Open and ready for review at their previously recorded heads | Maintainer/author receiving and release are not inferred |

## Causal Loop failure resolved through the existing owner

[PR #333](https://github.com/edithatogo/rcagent/pull/333) was received at merge
commit `60329026ac84cfcb56123b0a6032178fdf6070fd`. Its final head was
`e06346292fce26eafd4bd2ccc29e4fab9989cb42`.

The intervening [layout correction](https://github.com/edithatogo/rcagent/commit/9b14b39136edcae96a7ef3bbeffd4504548bab01)
reserves clearance for node heights, edge-label widths and loop annotations.
The following commit updates the expected qualification count to 173 cases per
presentation project, 519 total. The [final hosted browser job](https://github.com/edithatogo/rcagent/actions/runs/52335670540/job/161866252896)
records **519 passing cases, zero skipped, zero unexpected and zero flaky**.

These are Chromium wide, narrow and 200% **CSS presentation** checks, not native
browser-zoom qualification. The log receipt is 86,250 bytes, SHA-256
`62c1fe3462ff9192258574250b3ac5461a1bf10f16ff25e4027e341ce6b7bcba`.

Inspected master `ca9f5168495c86b457549d9cbc28ee1b1d24065b` contains the exact
received Causal Loop renderer blob
`5abc00e7a24c5360c436a99889a24ba2c2b1830c`; its [later hosted browser job](https://github.com/edithatogo/rcagent/actions/runs/52411955429/job/162129688448)
also passed.

The six collisions recorded in #336's older 513-pass/six-failure run therefore
have a received correction. Preserve that failed run as history. Repeating the
old repair or continuing to describe the corrected master as having those six
failures would be inaccurate. Other dense-label holds retain their own scope.

## Decision-display reconciliation published

Master still carried the old identifier-derived sequence and the unsupported
claim that declared compartments prevented retrospective leakage. The semantic
correction remained necessary after #333 merged.

[PR #336](https://github.com/edithatogo/rcagent/pull/336) was already retargeted to
`master`, but its old unsquashed #333 parent caused a twenty-path comparison
and a dirty merge state. The published reconciliation is:

- Head: [`089ee61857cbeaa9c3aa0dcc39e318c2c2f3f4dd`](https://github.com/edithatogo/rcagent/commit/089ee61857cbeaa9c3aa0dcc39e318c2c2f3f4dd).
- Parents: original PR head `d8601908edce737414f0dba5fbfcdd3ad18dffcc` and
  current master `ca9f5168495c86b457549d9cbc28ee1b1d24065b`.
- Tree: `80462c7fe0cdb697727c643b930c4fdee630b16c`.
- Publication used an expected-head lease without force.
- The remote comparison against master contains exactly the three original
  corrected blobs below; the PR is clean and mergeable.

| File | Git blob |
| --- | --- |
| `tools/investigation_decision_display.py` | `ba246e6b20bc16785a281fdb1c7fedfcc726b70c` |
| `tests/test_investigation_decision_display.py` | `2d48453e5d0e462644aed88eb7c9940e34de0f2a` |
| `packages/mermaid-investigation-diagrams/examples/canonical/decision_display.json` | `dc02f2e11d0ea764fdcecf73049c339bde441c20` |

No implementation byte changed from the original #336 contribution. The
reconciliation retains current master's Causal Loop fix and independent
decision-model work.

### Local validation and source preservation

The locked Python 3.12.16 environment completed the three focused regression
tests, scoped Ruff checking/formatting, ty and basedpyright with no diagnostics.
Exact replay passed. Canonical record, method specification, worksheet and
record/input identities remain unchanged; only the declared presentation and
unsupported claims are corrected.

The regenerated view fingerprint remains
`sha256:0d3803f1dbea8a7a55c4c3e51f21c6154b228b43cee51219668677768d5f44e8`.
The preserved record fingerprint is
`sha256:1eb3d081a7363f4fabaf9f4d11d8473b499628dfa2cb378852f2c3b3707de781`.

The earlier default-interpreter dependency attempt selected Python 3.15.1 and
started building NumPy from source; it was interrupted with exit 130 before
tests. The explicit Python 3.12 locked installation completed without changing
the lockfile. That interrupted attempt is retained rather than presented as a
successful install.

A three-role agent panel reviewed the exact source:

| Role | Reviewer | Disposition |
| --- | --- | --- |
| Acceptance | `rcagent_receiving` | No blocking source finding; three-file scope and current-master/CLD preservation verified |
| Evidence integrity | `upstream_receiving` | No blocker; source/spec/worksheet identities and complete envelope/replay boundary preserved |
| Safety/privacy | `barrier_contract` | No blocker; synthetic inputs, uncertainty and authority retained; no manufactured chronology or admission |

This is agent engineering agreement. The agents share tools and session
context, their exact model revision was not exposed, and the result is not
independent human review or clinical validation.

The original 11:56 AEST check snapshot (eleven successful, six running, two
scoped out and one neutral) is retained in the JSON history. At **12:09:37 AEST**,
the new-head inventory has **eighteen successful, two scoped-out and one running
check**. All four Python/platform validators have passed. Combined matrix branch
coverage is running; coverage publication and the final Ubuntu aggregate follow
that gate. [Quality run 52428917276](https://github.com/edithatogo/rcagent/actions/runs/52428917276)
therefore remains open at this cutoff.

The [new receiving browser job](https://github.com/edithatogo/rcagent/actions/runs/52428917286/job/162183657678)
has now passed **519 cases, zero skipped, zero unexpected and zero flaky**.
Its actual checkout is `refs/pull/336/merge` at
`4f5427ec4c00acceaceed93d3cca9294cba0cc9b`. GitHub commit metadata confirms that
this executed merge and PR head `089ee618` share tree
`80462c7fe0cdb697727c643b930c4fdee630b16c`. This ties the new result to the actual
merge checkout, rather than assuming a head-only checkout or transferring an
older browser pass.

The decoded job log reports uploaded artifact `18105709083`, 70,192,842 bytes,
with uploader-reported SHA-256
`86cb5dd62920a6f44b0c9545663333dbd219ea63d019861524d486924d0809be`.
The artifact was not downloaded in this continuation; the count and checkout
observations came from the job log. The previous 513-pass/six-failure result and
#333's earlier 519-case result remain separate historical receipts.

### Final decision receiving and readiness

At **12:10:54 AEST**, all receiving jobs had completed: **21 successful and two
conditionally skipped checks**, with no pending or failed check run. This includes
all Python/platform validators, the combined matrix branch-coverage gate,
verified coverage publication and the final Ubuntu aggregate. The new 519-case
browser result above remains bound to the same executed tree.

The contribution was then marked **ready for review** at unchanged head
`089ee61857cbeaa9c3aa0dcc39e318c2c2f3f4dd`. It remains open and unmerged.
The intermediate snapshots above are retained as history; their then-pending
states are superseded by this final receiving observation.

## Bowtie readiness after actual visual inspection

[Mermaid #9577](https://github.com/mermaid-js/mermaid/pull/9577) remains at
`78ec258df5e6ba323a45c84e532cd20f3903edcc` and is now **ready for review**
(`draft=false`). The current required CI run completed successfully, with
thirty successful check runs, seven scoped-out checks and one neutral check.

The actual [Argos build 11385](https://app.argos-ci.com/mermaid/mermaid/builds/11385)
and its [added image](https://app.argos-ci.com/mermaid/mermaid/builds/11385/683806841)
were inspected. Counts are **one added, zero changed and 1,370 unchanged**.
The addition is the newly registered Bowtie notification fixture, which had no
baseline image. In the inspected 2,760 × 606 image, its six typed boxes, full
labels, title and connectors are legible without visible clipping or overlap.
Hazard context is above the top event, and the two path orders match the pinned
fixture. No existing screenshot changed.

The [pinned upstream instructions](https://github.com/mermaid-js/mermaid/blob/78ec258df5e6ba323a45c84e532cd20f3903edcc/AGENTS.md)
require opening Argos, inspecting and explaining added/changed images, and
reporting their counts before marking ready. They leave Argos approval to a
maintainer; prior approval is not a readiness prerequisite. The inspected and
explained addition satisfies that contribution-readiness step.

The separate `argos/mermaid` status still reports failure with one addition
awaiting a decision. No image was approved or rejected by this work. The fresh
PR read also shows **`vetting: needs human`**; this upstream human-vetting state
remains open and must not be treated as acceptance or bypassed.

Three Bowtie nightly fixtures remain outside the observed PR-tier screenshots:
`independent-paths.mmd`, `label-syntax.mmd` and
`label-syntax-compat.mmd`. The inspected theme-gallery artifact contains no
Bowtie image. No additional three-fixture image run is claimed here.
Maintainer scope and Apache-attribution decisions, image approval and release
remain separate from ready status.

The existing [umbrella proposal #8839](https://github.com/mermaid-js/mermaid/issues/8839)
and [Bowtie proposal #8841](https://github.com/mermaid-js/mermaid/issues/8841)
were updated in place with the dated receiving result at 01:58:58 UTC and
01:59:00 UTC respectively. Their historical bodies were preserved. The updates
record ready status, the exact CI and image counts, current human vetting and
remaining maintainer decisions.

## Other contributions and the next bounded view

The community listing remains ready at `075d589df8ade82c2d1591198bf044a769e9ef9c`.
The Domain Storytelling and BPMN author follow-ups remain ready at
`7987e4edac91d6d5f33a6080f9d17690159b7a2d` and
`e73b6b9237784553d6dd6b712acf31858b147e6d`, respectively.
Their previous local 39-case and 146-case passes retain the recorded prepare
failure and full-project qualification limits. No new author-branch test run,
human review, merge or native-v13 migration is inferred.

## A1 barrier assurance companion submitted

[PR #340](https://github.com/edithatogo/rcagent/pull/340) now submits the first
recommended companion view under existing **IR06 / [#168](https://github.com/edithatogo/rcagent/issues/168)
and [#169](https://github.com/edithatogo/rcagent/issues/169)**. Head
`d0c7792641d48cfbc8e438c0ce4ac083a03369b6` is based on inspected master
`ca9f5168495c86b457549d9cbc28ee1b1d24065b`. Its five-path diff contains the four
reviewed implementation files and the coordinator's existing Conductor plan entry.
Every uploaded Git blob was verified before the branch and PR were created.

The formatter replays one existing Bow-Tie or Swiss Cheese view, then emits a
Markdown matrix. It presents barrier identities and repeated placements,
individual assessments and counterevidence, full selected statement text with
source context, and action implementation/effectiveness/ownership separately.
The exact canonical record, method specification and barrier bindings remain in
a literal JSON appendix. Current profiles do not supply structured presence,
use/bypass, degradation, assessment dates or barrier owners; the matrix states
those gaps without deriving values from other fields.

The [generated synthetic SRE example](https://github.com/edithatogo/rcagent/blob/d0c7792641d48cfbc8e438c0ce4ac083a03369b6/packages/mermaid-investigation-diagrams/examples/barrier-assurance-sre.md)
contains three selected barrier identities, five placements and twelve selected
source statements. Counts do not establish independent protection. Conflicting
placement claims and withdrawn or excluded evidence remain visible.

Local validation passed **33 focused pytest cases**, Ruff check/format, ty and
basedpyright with zero diagnostics. The example exactly matches the CLI output
from the unchanged SRE fixture. The [contract](https://github.com/edithatogo/rcagent/blob/d0c7792641d48cfbc8e438c0ce4ac083a03369b6/conductor/tracks/investigation-representations_20261130/ir06-barrier-assurance-20261229.md)
preserves the earlier test-reader/style failures and their corrections.

The three-role review found no blocker: integration-owner acceptance,
`upstream_receiving` evidence integrity, and `rcagent_receiving` safety/privacy.
All four frozen source identities and the unchanged fixture were independently
matched; the two separate reviewers also checked the source appendix against
that fixture. This is agent engineering review with shared-context limitations.

At the publication observation, #340 is draft, mergeable and unmerged. Fresh
hosted checks remain separate from local qualification. No new schema, diagram
engine, dependency, workflow, real-case admission or clinical/operational
qualification is introduced by this source-only formatter.

The complete external v12 package remains twelve types. Remaining native work
comprises **nine other specialist ports**, plus the existing Domain Storytelling
and BPMN owners' migrations. No native acceptance, clinical qualification,
real-case processing, model execution or release follows from this continuation.

## Recording-PR boundary

[PR #337](https://github.com/edithatogo/rcagent/pull/337)'s prior head
`8433f12e6fd5568d63ed58f4f5facad734850763` completed **21 successful and two
scoped-out checks**, including [quality](https://github.com/edithatogo/rcagent/actions/runs/52311095387)
and [hosted browser qualification](https://github.com/edithatogo/rcagent/actions/runs/52311095083/job/161783859945).
Those results belong to that exact head.

This new dated record is identified by its containing Git commit. Its
publication, new-head checks and receiving state must be recorded separately;
the preceding passes cannot be transferred to a later receipt-update commit.

### Current-master integration of the recording PR

The receiving update reconciles prior head `8433f12` with current master
`ca9f516`. A normal local merge-tree completed without conflicts at
`79675ebc31578e943ce007b31daab4f6ea37d99a`, retaining all current-master changes
and exactly the seven existing documentation paths from #337. Independent
integration review confirmed that the three navigation overlays lose no newer
master content. Adding the two dated receiving files produces nine documentation
paths against the inspected master. The historical JSON inventory remains
byte-identical.

The unchanged Quality and Mermaid workflows use the default pull-request event
checkout. Earlier check results retain their original run and merge context;
this reconciliation requires new checks on its own event checkout. The new
commit's parents preserve both the old receiving head and inspected master.
