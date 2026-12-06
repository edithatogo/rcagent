# CTG raster boundary review continuation — 6 December 2026

Track 13 assurance / Track 12 scientific ownership; existing draft
[PR #230](https://github.com/edithatogo/rcagent/pull/230), [Track 13 issue #125](https://github.com/edithatogo/rcagent/issues/125).
Starting head `1a295307835268656cc7a03e29837ba7515bb40e`, receiving master `c1284ddeda295b4fa389251c0bfc7d440a8ed9d7`.
The task remains in progress; no integration, release, model execution, real
record admission or clinical interpretation is authorised by this increment.

## Findings and changes

The two outstanding review threads concern raster indices and numeric booleans.
For an exact affine map over a rectangle the extrema are at the corners, so
the first review's claim about an interior skew extremum is not established
for accepted calibration. Nevertheless, the internal raster helper can raise
on out-of-range coordinates or silently alias another row. A flattened index
range check alone would not exclude the latter. Check rounded column and row
against the raster dimensions before reading bytes. If any sampled point in a
column is outside, discard partial runs and return an ambiguous sample, not
missing or observed. The existing public calibration and extraction gates remain.

The second review is already addressed by `_number` calling `_finite`,
which explicitly excludes bool before converting to float. Add rehashed
receipt rejection cases for boolean speed and pixel scale without duplicating
the guard. Retain all existing receipt and fixture bytes, schema identity,
calibration rules, source/clock binding and dependencies.

## Evidence and limitations

Local Git checkout was unavailable: GitHub DNS failed and no authorised
remote desktop device was connected. Python 3.13.5 executed the exact four
retrieved source-function blocks in an isolated synthetic replay, using a
minimal calibration carrier. Their source fingerprints matched the retrieved
blocks. This is not the full repository suite or an independent agent panel.

Before the change, three of six direct helper cases raised ValueError;
the extra cross-row alias case falsely reported an observed sample. After
the change, all seven cases passed, including valid observed/missing
controls and rejection at each raster edge. Both original boolean controls
already rejected the inputs. The added repository tests exercise the same
helper and rehashed public receipt path; fresh normal CI and independent
engineering review remain required on the proposed revision.

The previous [Quality run](https://github.com/edithatogo/rcagent/actions/runs/47522464382)
and [privacy run](https://github.com/edithatogo/rcagent/actions/runs/47522464369)
passed on the starting head only. Both offline-security jobs remained queued
at read-back, with no executed steps. Shared
[restoration issue #180](https://github.com/edithatogo/repository-standards/issues/180)
retains ownership of the isolated runner/image/policy qualification. No
scanner registry, workflow, runner entitlement, coverage floor or policy
guard is altered by this increment. The preceding receiving receipt and its
coverage gaps remain intact.

Only synthetic source/test additions and this reconciliation note are
proposed. Rollback is a normal revert of this focused commit; no history
rewrite. Current-head CI and the required agent review panel must precede
acceptance; the draft remains held.
