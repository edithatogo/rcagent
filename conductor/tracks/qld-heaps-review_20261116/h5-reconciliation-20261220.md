# H5 delivered-source reconciliation — 20 December 2026

## Observed scope and qualification

This reconciles stale H5 navigation against delivered source. It does not perform
a new merge, integration or receiving qualification. Current implementation
handoff and receiving remain with the existing integration agents.

[PR #154](https://github.com/edithatogo/rcagent/pull/154) merged source
`460e1ce3167f1d20d48543ce54364a3b2fa56a0e` as
`9a1308ca6245f9669e5c75cbd7f7dc95a50b0bc6` at `2026-11-30T13:12:27Z`.
The [1 December reconciliation](../../reconciliation/20261201-timeline.md) and
dated track-index update already record that delivery. Statements that H5 is next
were stale in the plan, metadata, delivery plan and introductory index status at
inspected base `d67809c75f63098746b282b7cbc45c784ffc74ee`.

The [H5 harness](../../../tests/test_heaps_h5_qualification.py) independently
reconstructs 38 frozen variants across 25 acceptance cases. It calls public
`assemble_packet` and real `python -m tools.heaps` subprocesses. Its 15 test
functions contain 149 assertions. The final-source Python 3.15.2 log records
**125 passing H5 cases**, within **3,578 passing repository tests**.

Controls cover dispositions and retained states; complete source/artifact
inventory; object-key versus array-order identity; source mutation; stale
decisions; missing participation, dates and templates; conflicting accounts;
unsupported recommendations; unproven effectiveness; deterministic API/CLI
replay; and detached manifest/decision/status rejection. The existing
[protocol](../../../evaluation/heaps/h5-qualification-protocol.md) supplies
the reproduction commands and bounded scope.

## Exact source and historical merge evidence

| Final-source observation | Result |
| --- | --- |
| [Quality 46426009055](https://github.com/edithatogo/rcagent/actions/runs/46426009055) | All nine jobs succeeded, including Python/platform, aggregation, mutation, profiling and prose checks |
| [Python 3.15.2 job 141873006628](https://github.com/edithatogo/rcagent/actions/runs/46426009055/job/141873006628) | 3,578 passed; 125 H5 cases; 95% displayed coverage |
| [Combined coverage job 141876405735](https://github.com/edithatogo/rcagent/actions/runs/46426009055/job/141876405735) | Four matrix artifacts; 95% displayed coverage; existing 90% floor passed |
| [Dependency Review 46426008964](https://github.com/edithatogo/rcagent/actions/runs/46426008964) | Success |
| [Privacy and secrets 46426009124](https://github.com/edithatogo/rcagent/actions/runs/46426009124) | Success |
| [Codecov patch](https://app.codecov.io/gh/edithatogo/rcagent/pull/154) | Exact final-source commit status success |
| [Offline AI security 46426009947](https://github.com/edithatogo/rcagent/actions/runs/46426009947) | Cancelled; no completed scan |

**Timing qualification:** the Python result is timestamped
`2026-11-30T13:15:04.0077809Z` and combined coverage
`2026-11-30T13:18:22.3125203Z`, after the recorded merge. This evidence does not
establish that final-source checks passed before merge. Earlier successful PR
description results at `fe8bd8610f836151ac500dd7849c8042e6348b4d` must not be
relabelled as final-source execution.

Historical merge-commit runs report success for
[Quality 46426065140](https://github.com/edithatogo/rcagent/actions/runs/46426065140),
[Agent Skill Conformance 46426065080](https://github.com/edithatogo/rcagent/actions/runs/46426065080)
and [Privacy and secrets 46426065060](https://github.com/edithatogo/rcagent/actions/runs/46426065060).
Offline AI run 46426065634 was cancelled. These are historical returned states,
not a new receiving run. Rounded coverage displays are not exact percentages.

## Identity continuity and held claims

Before H6 edits, the inspected base's H5 harness, protocol, frozen oracle,
`tools/heaps.py` and `tools/heaps_validation.py` had identical Git blob identities
to final H5 source. Full Git/SHA-256 identities and individual job IDs are in the
[machine receipt](./h5-reconciliation-20261220.json). Changed production source
requires its own regression results; historical results do not qualify it.

Earlier assertion disagreement, formatting failures, review repairs and local
socket-restricted failures remain in PR #154 and earlier receipts. Queued or
cancelled offline scans are not successful security execution. This receipt
supplies the missing current-state handoff without rewriting historical results.

H5 has delivered public-interface qualification for bounded synthetic engineering.
Source hashes establish identity, not truth, reviewer authority or exact-span
qualification. Current authorised CHHHS/QHEPS instruments, local conformity,
data/use authority, accountable local review, clinical effectiveness and
operational acceptance remain unestablished. H6 synthetic preparation may
progress within those limits. No fresh tests, clinical data, model runs,
submission or deployment were performed for this reconciliation.
