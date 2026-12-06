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

## Strict typing receiving correction — 6 December 2026

Published raster-boundary head `cfb325e9cb7a21a7b9ebe4ba1645c43f6a93bf34` received
[Quality run 47593030613](https://github.com/edithatogo/rcagent/actions/runs/47593030613).
All four platform jobs failed at basedpyright with the same single
`reportPrivateUsage` diagnostic: the regression file imported the private
`_channel` implementation from the package root. The required aggregate
failed and complete-matrix coverage was skipped. Pytest did not run in
that workflow. The [privacy run](https://github.com/edithatogo/rcagent/actions/runs/47593030626)
and the separate CodeQL, OpenGrep/Qodana, synthetic-input, dependency,
Mermaid and skill-conformance checks passed on that earlier head only.

Keep the new regression cases rather than remove them or suppress the
diagnostic. Extract the pure affine-coordinate and raster-sampling functions
into the private implementation module `adapters/ctg_evidence/_sampling.py`
with typed, non-underscore function names `paper_to_scan` and
`sample_channel`. Reuse these functions for production and direct helper
tests. The function bodies are unchanged except for the coordinate helper
name; the model-channel validator, declared package export list, external
receipt formats, saved fixtures, dependency lock and admission gates are
unchanged. The existing coverage-input rule admits Python files in this
exact adapter directory, so no validator or workflow edit is needed.

A local isolated Python 3.13.5 replay of the exact proposed sampling module
(Git blob `79480faa349ae2bd1454bdeafd13ee3dc12a9283`) ran the seven
boundary cases with an extracted calibration carrier, plus one test of
1,000 deterministic affine-coordinate pairs. The first replay passed seven
boundary cases and failed the extra floating-point test due to exact
equality between differently rounded sums. With an explicit 1e-12 relative
and absolute tolerance in the replay oracle, all eight tests passed.
No production behaviour was changed to obtain that result. This is a
bounded local replay, not the locked repository suite, strict typing
execution or an independent review panel.

The local Git CLI still cannot resolve GitHub; the native locked suite,
basedpyright and pre-push scanner were not available in this environment.
Publish only the focused candidate through the connector with exact head
and tree checks. Fresh hosted Quality, privacy and independent review
remain required. The offline security jobs remain without execution
evidence. No gate waiver, policy/image pin change, clinical interpretation,
real records or trial is authorised. Revert this commit if needed; no
history rewrite. Track 12, Track 13, Track 14 and shared issue #180 retain
their respective ownership.
