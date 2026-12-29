# Diagram merge receipts and next companion — 29 December 2026

This dated continuation follows [the earlier receiving record](./receiving-20261229.md).
The earlier records retain their original observations and failed attempts.
The associated [JSON receipt](./receiving-followthrough-20261229.json) identifies
the source revisions, final merge events and subsequent receiving evidence.

## Merged implementation

| Contribution | Reviewed source head | Received merge |
| --- | --- | --- |
| [Decision-display correction #336](https://github.com/edithatogo/rcagent/pull/336) | `089ee61857cbeaa9c3aa0dcc39e318c2c2f3f4dd` | `674eed5e6c73b203bf99b7bbcd28d3a30a777069` |
| [A1 barrier assurance #340](https://github.com/edithatogo/rcagent/pull/340) | `d0c7792641d48cfbc8e438c0ce4ac083a03369b6` | `f6780564d736e8beefffc2154a48aac18e4ed5e6` |
| [Conductor and upstream ledger #337](https://github.com/edithatogo/rcagent/pull/337) | `b070bb2fc2375cf134bb124864ae1e8cadf1cced`, subsequently reconciled as `afbe42214cf386392ef445f4c1ab87fe4d4bdfde` | `28a710b21b0e7782e4d9eec4018178c931ff5ef0` |

GitHub records the three merges on 29 December at 13:02:01, 13:02:20 and
13:04:11 AEST respectively. The integration owner submitted the first two
ordinary expected-head squash merges under the existing repository authority.
The third merge was independently observed: GitHub identifies `edithatogo` as
its actor but does not establish which client performed it. This receipt does
not attribute that action to the integration agent.

The #337 update is a two-parent base merge of `b070bb2` and `f678056`. Its tree,
`e2373c4cfe01f8a6153825d75b40d5492a4752b4`, is identical to the received
`28a710b` tree. Against its new base, it changes exactly the same nine reviewed
documentation paths with identical blobs. It adds no implementation change.
The combined master also retains the exact three decision-correction blobs and
four A1 implementation/documentation blobs recorded in the earlier receipt.
The 28 December JSON inventory remains byte-identical.

## Receiving evidence and its scope

The reviewed heads of #336 and #340 each completed 21 successful checks and
two conditionally skipped checks. Their existing Mermaid browser suites each
passed 519 cases with zero skips, unexpected results or flaky cases. The final
pre-reconciliation ledger head `b070bb2` likewise completed 21 successful and
two skipped checks, including its own 519-case browser result.

Those results belong to their recorded trees. The later `afbe422` and combined
master `28a710b` have separate hosted receiving. The JSON receipt records the
subsequent observation; the earlier ledger results are not reassigned to a
changed tree. The browser evidence remains Chromium wide, narrow and 200% CSS
presentation of the existing synthetic diagram fixtures. It does not qualify
the new Markdown companion's visual layout, native browser zoom, source truth
or clinical/organisational use.

### Current-conformance lookup remains unsuccessful

On the combined master, [Agent Skill Conformance run 52438019103](https://github.com/edithatogo/rcagent/actions/runs/52438019103)
failed to establish current upstream conformance. Its downloaded receipt reports
`upstream_drift.status = upstream_unavailable` and `HTTP Error 403: rate limit exceeded`
at 13:07:32 AEST. `current_conformance` remains false.

That same receipt records successful local validation, the pinned official
validator at `69ef37e9424c0a7ea9dd2293b559e43ec8176379`, and a complete passing
project profile with no diagnostics. The job's later contract-test step passed
8,740 cases, with 20 skips and one warning. Those successes do not replace the
failed live lookup. The 721-byte receipt archive and its extracted JSON are
hash-bound in the associated receiving evidence. No retry, gate change or
substituted connector-based conformance claim was made by this continuation.

## Upstream contributions remain submitted

The 13:05 AEST observation confirms these four contributions are open and ready
for review, at the same submitted source heads:

| Contribution | Source head | Remaining receiving |
| --- | --- | --- |
| [Mermaid Bowtie #9577](https://github.com/mermaid-js/mermaid/pull/9577) | `78ec258df5e6ba323a45c84e532cd20f3903edcc` | Maintainer review, Argos approval, scope and attribution |
| [Mermaid community listing #9576](https://github.com/mermaid-js/mermaid/pull/9576) | `075d589df8ade82c2d1591198bf044a769e9ef9c` | Maintainer receiving |
| [Domain Storytelling author #2](https://github.com/bsydow/mermaid/pull/2) | `7987e4edac91d6d5f33a6080f9d17690159b7a2d` | Author receiving |
| [BPMN author #3](https://github.com/filipsajdak/mermaid/pull/3) | `e73b6b9237784553d6dd6b712acf31858b147e6d` | Author receiving |

The earlier contributor inspection of Argos build 11385 found one added
Bowtie image, zero changed and 1,370 unchanged. That inspection is recorded in
the preceding receipt; it is not a new image run or maintainer approval. The
three nightly Bowtie fixtures were not photographed by that PR run. No upstream
merge, release or full native-port completion is inferred.

## Next bounded view: A2 change analysis

The next IR05 / [#167](https://github.com/edithatogo/rcagent/issues/167) increment
is the [explicit change-analysis companion](./ir05-change-analysis-20261229.md).
It uses one replay-valid SEIPS view and a fingerprint-bound, separately
attributed selection. The supplied incident role and prior/typical/designed
baseline roles remain distinct from the original `as_done` / `as_imagined`
viewpoints. Placement pairing and assessment references are explicit.

Missing sides remain unresolved, empty assessments remain unassessed, and
multiple baselines and attributed disagreement are retained. Source recording
timestamps and optional D2 clocks retain their original meanings; this SEIPS
profile supplies no structured snapshot observation-window field. The formatter
does not calculate differences, significance, causal effects or temporal order.

The source contract records local validation, and the generated example retains
the selected comparison and complete source context. The later agent-panel
findings are recorded below and in the associated JSON receipt. Publication and
current-head hosted receiving are separate
events and must be observed before claiming that A2 is received. IR05's wider
method criteria and issue #167 remain open. The next ranked candidate after this
bounded source view is A3's versioned HFMEA decision-path record under IR09 /
[#170](https://github.com/edithatogo/rcagent/issues/170), with its existing scoring
and authority boundaries intact.

At the frozen source checkpoint, 63 focused cases and Ruff/ty/strict basedpyright
passed. The subsequently captured frozen rerun again passed all 63 cases and
static checks, with unchanged hashes. The five-file freeze manifest SHA-256 is
`700113aea9be6b26c4f5f7739791b6e3b58adad723666cc0ae5f7b6c69b9fc38`.
The initial diagnostics remain explicitly recorded as prior tool observations;
their original raw logs were not saved and were not reconstructed.

Three-role engineering review found no blocker in the frozen five-file source:
root integration acceptance, evidence integrity by `receiving_current`, and
method/source semantics by `change_semantics`. Review shares the available agent
context and does not confer clinical or organisational authority. Root also
exercised the existing 2006 profile with two explicitly paired `as_done`
snapshots and a declared prior baseline, retaining the original viewpoints and
exact appendix. An initial acceptance assertion expected unescaped punctuation;
correcting that assertion required no source change. The 2.0 example remains
byte-exact after copying the frozen source onto master `28a710b`.
